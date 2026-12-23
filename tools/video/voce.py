"""Divide una registrazione unica della voce nelle scene del copione.

La voce si genera in una volta sola (un'unica lettura ha lo stesso tono dall'inizio alla fine) mettendo una pausa tra
una scena e l'altra; ElevenLabs restituisce anche i tempi delle parole. Qui il file si taglia nei silenzi tra le scene.

Uso: python tools/video/voce.py <copione.md> <registrazione.mp3> <parole.json> <cartella voce>
parole.json = [{"text"|"w", "start"|"t0", "end"|"t1"}, …]. Scrive scena-NN.wav e scena-NN.json per tempi.py.
"""
import json
import re
import sys
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tempi import OUT_SR, load_audio, parse, tokens  # noqa: E402


def lettere(w: str) -> str:
    return re.sub(r"[^\w]", "", w.lower().replace("wolmuti.com", "wolmuti").replace("wolmooti", "wolmuti"))


def silenzio(x, t0, t1):
    """Centro del tratto più silenzioso tra due istanti."""
    hop = OUT_SR // 100
    a, b = int(max(0, t0) * 100), int(t1 * 100)
    rms = [float(np.sqrt(np.mean(x[i * hop:(i + 1) * hop] ** 2) + 1e-12)) for i in range(a, b)]
    k = 15
    if len(rms) <= k:
        return (t0 + t1) / 2
    medie = np.convolve(rms, np.ones(k) / k, "valid")
    return (a + int(np.argmin(medie)) + k / 2) / 100


def main():
    md, audio, parole, out = map(Path, sys.argv[1:5])
    scene = parse(md.read_text(encoding="utf-8"))
    dette = [{"w": p.get("text", p.get("w")), "t0": p.get("start", p.get("t0")), "t1": p.get("end", p.get("t1"))}
             for p in json.loads(parole.read_text(encoding="utf-8"))]
    dette = [p for p in dette if lettere(p["w"]) and not p["w"].startswith("[")]
    x = load_audio(audio, OUT_SR)
    gruppi, i = [], 0
    for s in scene:
        attese = [lettere(w["w"]) for w in tokens(s["text"]) if lettere(w["w"])]
        ini = i
        for a in attese:
            if lettere(dette[i]["w"]) != a:
                sys.exit(f"scena {s['n']}: nel copione «{a}», nella voce «{dette[i]['w']}»")
            i += 1
            if a == "wolmuti" and i + 1 < len(dette) and lettere(dette[i]["w"]) in ("punto", "dot"):
                i += 2                                  # «wolmuti punto/dot com» = wolmuti.com
        gruppi.append(dette[ini:i])
    if i != len(dette):
        sys.exit(f"parole in più nella voce: {[p['w'] for p in dette[i:]]}")
    tagli = [0.0] + [silenzio(x, a[-1]["t0"] + 0.15, b[0]["t0"] + 0.1) for a, b in zip(gruppi, gruppi[1:])]
    tagli.append(len(x) / OUT_SR)
    out.mkdir(parents=True, exist_ok=True)
    for s, g, a, b in zip(scene, gruppi, tagli, tagli[1:]):
        nome = out / f"scena-{s['n']:02d}"
        pcm = (np.clip(x[int(a * OUT_SR):int(b * OUT_SR)], -1, 1) * 32767).astype("<i2").tobytes()
        with wave.open(str(nome) + ".wav", "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(OUT_SR); w.writeframes(pcm)
        nome.with_suffix(".json").write_text(json.dumps(
            [{"w": p["w"], "t0": round(p["t0"] - a, 3), "t1": round(p["t1"] - a, 3)} for p in g], ensure_ascii=False))
        print(f"scena {s['n']}: {a:.2f}–{b:.2f}")


if __name__ == "__main__":
    main()
