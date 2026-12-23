"""Tempi del tutorial: dal copione (.md) e dalle registrazioni della voce ricava, scena per scena, quando cade ogni
parola, i sottotitoli e quanto parla Wolmuti (30 valori al secondo).

Uso: python tools/video/tempi.py <copione.md> <cartella voce> <uscita.json> [voce.wav]

La cartella della voce contiene scena-01.m4a, scena-02.m4a… (va bene qualsiasi formato che ffmpeg legge: m4a, mp3,
wav). Se una scena non ha la registrazione, i tempi si stimano dal numero di parole (bozza): la bocca si muove lo
stesso, ma è un'imitazione. Con voce.wav scrive anche la traccia della voce già al suo posto nel video.
Accanto a una registrazione può esserci scena-NN.json con i tempi veri delle parole ([{"w", "t0", "t1"}], in secondi
dall'inizio del file, come li dà una sintesi vocale): le parole del copione si allineano a quelle e i tempi non si
stimano più dalla lunghezza.
"""
import difflib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

FPS = 30
SR = 16000          # analisi della voce
OUT_SR = 48000      # traccia della voce per il montaggio
LEAD, TAIL = float(os.environ.get("LEAD", 0.7)), float(os.environ.get("TAIL", 1.1))   # silenzio prima e dopo la voce di ogni scena
FINALE = float(os.environ.get("FINALE", 5))   # l'ultima scena resta ferma: ci sta la schermata finale di YouTube
PAUSA, FINE_FRASE = 0.30, 0.55  # stime per la bozza: «/» e punto
VOCALI = re.compile(r"[aeiouàèéìòóù]+", re.I)


def parse(md: str) -> list[dict]:
    scenes = []
    for block in re.split(r"^## ", md, flags=re.M)[1:]:
        head, *lines = block.splitlines()
        m = re.match(r"Scena (\d+) — (.+?)(?: \(≈.*\))?$", head.strip())
        if not m:
            continue
        text = " ".join(line[1:].strip() for line in lines if line.startswith(">"))
        scenes.append({"n": int(m.group(1)), "title": m.group(2), "text": text})
    return scenes


def tokens(text: str) -> list[dict]:
    """Parole con: enfasi (*…*), pausa dopo («/»), fine frase dopo."""
    dentro = False
    words = []
    for raw in text.split():
        if raw == "/":
            if words:
                words[-1]["pause"] = True
            continue
        if raw in ("—", "–"):
            if words:
                words[-1]["pause"] = True
                words[-1]["w"] += " —"
            continue
        clean = raw.replace("*", "")
        emph = dentro or "*" in raw  # il risalto vale per tutte le parole tra i due asterischi
        dentro ^= raw.count("*") % 2 == 1
        words.append({"w": clean, "e": emph, "pause": False, "end": bool(re.search(r"[.?!…:]»?$", clean))})
    return words


def weight(w: str) -> float:
    """Durata relativa di una parola detta (sillabe stimate dalle vocali)."""
    syl = max(1, len(VOCALI.findall(w)))
    return 0.08 + 0.15 * syl


def subtitles(words: list[dict]) -> list[list[int]]:
    """Gruppi di parole da mostrare insieme: si chiude a fine frase o oltre ~62 caratteri a una pausa."""
    groups, cur, n = [], [], 0
    for i, w in enumerate(words):
        cur.append(i)
        n += len(w["w"]) + 1
        if w["end"] or (w["pause"] and n > 34) or n > 62:
            groups.append(cur)
            cur, n = [], 0
    if cur:
        groups.append(cur)
    return groups


def load_audio(path: Path, sr: int) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, "<f4").astype(float)


def envelope(x: np.ndarray) -> np.ndarray:
    hop = SR // FPS
    n = len(x) // hop
    rms = np.sqrt(np.mean(x[: n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms)
    top = np.percentile(db, 95)
    return np.clip((db - (top - 30)) / 30, 0, 1)   # 0 = silenzio, 1 = voce piena


def trim(x: np.ndarray) -> tuple[float, float]:
    """Inizio e fine (in secondi) della voce, togliendo il silenzio e il rumore ai lati e lasciando 0,15 s."""
    env = envelope(x)
    on = np.nonzero(env > 0.35)[0]
    if not len(on):
        return 0.0, len(x) / SR
    hop = SR // FPS
    a = max(0, on[0] * hop - int(0.15 * SR))
    b = min(len(x), (on[-1] + 1) * hop + int(0.25 * SR))
    return a / SR, b / SR


def norm(w: str) -> str:
    return re.sub(r"[^\w']", "", w.lower())


def time_words_from_json(words, spoken, offset):
    """Allinea le parole del copione a quelle dette (che possono essere scritte diversamente: «Job» → «Giob»,
    gli indirizzi IP in lettere); le parole senza corrispondenza prendono un tempo intermedio tra le vicine."""
    a = [norm(w["w"]) for w in words]
    b = [norm(w["w"]) for w in spoken]
    times = [None] * len(words)
    for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            times[blk.a + k] = max(0.0, spoken[blk.b + k]["t0"] - offset)
    known = [i for i, t in enumerate(times) if t is not None]
    if not known:
        return None
    for i in range(len(times)):
        if times[i] is None:
            prev = max((k for k in known if k < i), default=None)
            nxt = min((k for k in known if k > i), default=None)
            if prev is None:
                times[i] = times[nxt]
            elif nxt is None:
                times[i] = times[prev] + 0.3 * (i - prev)
            else:
                times[i] = times[prev] + (times[nxt] - times[prev]) * (i - prev) / (nxt - prev)
    return times


def time_words_from_voice(words, env):
    """Distribuisce le parole sul tempo in cui si sente la voce, in proporzione alla loro lunghezza."""
    speech = (env > 0.35).astype(float)
    # le pause brevi dentro una parola contano come voce
    k = np.ones(5) / 5
    speech = (np.convolve(speech, k, "same") > 0.2).astype(float)
    cum = np.concatenate([[0], np.cumsum(speech)])
    total = cum[-1] or 1
    ws = np.array([weight(w["w"]) for w in words])
    starts = np.concatenate([[0], np.cumsum(ws)[:-1]]) / ws.sum() * total
    frames = np.searchsorted(cum, starts, side="right") - 1
    return [float(f) / FPS for f in frames]


def estimate(words):
    t, out = 0.0, []
    for w in words:
        out.append(t)
        t += weight(w["w"])
        if w["end"]:
            t += FINE_FRASE
        elif w["pause"]:
            t += PAUSA
    return out, t


def fake_mouth(words, times, dur):
    """Bocca per la bozza senza voce: un'apertura per sillaba stimata."""
    n = int(np.ceil(dur * FPS))
    m = np.zeros(n)
    for w, t in zip(words, times):
        syl = max(1, len(VOCALI.findall(w["w"])))
        d = weight(w["w"])
        for s in range(syl):
            c = t + (s + 0.5) * d / syl
            f = np.arange(n) / FPS
            m = np.maximum(m, (0.55 + 0.35 * ((s * 7 + len(w["w"])) % 3) / 2) * np.exp(-((f - c) / (d / syl / 2.6)) ** 2))
    return m


def main():
    md, voice_dir, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    voice_out = Path(sys.argv[4]) if len(sys.argv) > 4 else None
    scenes = parse(md.read_text(encoding="utf-8"))
    start, result, tracks, synth = 0.0, [], [], False
    for sc in scenes:
        words = tokens(sc["text"])
        files = sorted(voice_dir.glob(f"scena-{sc['n']:02d}.*")) if voice_dir.is_dir() else []
        files = [f for f in files if f.suffix != ".json"]
        if files:
            raw = load_audio(files[0], SR)
            a, b = trim(raw)
            x = raw[int(a * SR): int(b * SR)]
            env = envelope(x)
            js = files[0].with_suffix(".json")
            synth = synth or js.exists()
            times = time_words_from_json(words, json.loads(js.read_text(encoding="utf-8")), a) if js.exists() else None
            if times is None:
                times = time_words_from_voice(words, env)
            speech = len(x) / SR
            mouth = env
            tracks.append((start + LEAD, files[0], a, b))
        else:
            times, speech = estimate(words)
            mouth = fake_mouth(words, times, speech)
        dur = LEAD + speech + TAIL + (FINALE if sc is scenes[-1] else 0)
        groups = subtitles(words)
        subs = []
        for g in groups:
            t0 = LEAD + times[g[0]]
            nxt = groups.index(g) + 1
            t1 = LEAD + (times[groups[nxt][0]] if nxt < len(groups) else speech + 0.3)
            html = " ".join(f"<em>{words[i]['w']}</em>" if words[i]["e"] else words[i]["w"] for i in g)
            subs.append({"t0": round(t0, 3), "t1": round(t1, 3), "html": html})
        result.append({
            "n": sc["n"], "title": sc["title"], "start": round(start, 3), "dur": round(dur, 3),
            "voice": bool(files), "words": [{"w": w["w"], "t": round(LEAD + t, 3)} for w, t in zip(words, times)],
            "subs": subs, "lead": LEAD,
            "mouth": [round(float(v), 2) for v in mouth],
        })
        start += dur
    data = {"duration": round(start, 3), "fps": FPS, "voce_ai": synth, "scenes": result}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    print(f"{len(result)} scene, {start / 60:.1f} minuti, voce registrata in {sum(s['voice'] for s in result)} scene")
    righe = []
    ora = lambda x: f"{int(x // 3600):02d}:{int(x // 60 % 60):02d}:{int(x % 60):02d},{int(round(x % 1 * 1000)) % 1000:03d}"
    for s in result:
        for u in s["subs"]:
            testo = re.sub(r"</?em>", "", u["html"])
            righe.append(f"{len(righe) + 1}\n{ora(s['start'] + u['t0'])} --> {ora(s['start'] + u['t1'] - 0.01)}\n{testo}\n")
    out.with_name("sottotitoli.srt").write_text("\n".join(righe), encoding="utf-8")
    if voice_out:
        track = np.zeros(int(start * OUT_SR) + OUT_SR)
        for at, f, a, b in tracks:
            x = load_audio(f, OUT_SR)[int(a * OUT_SR): int(b * OUT_SR)]   # qualità piena, non quella dell'analisi
            i = int(at * OUT_SR)
            track[i: i + len(x)] += x[: len(track) - i]
        pcm = (np.clip(track, -1, 1) * 32767).astype("<i2").tobytes()
        import wave
        with wave.open(str(voice_out), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(OUT_SR)
            w.writeframes(pcm)


if __name__ == "__main__":
    main()
