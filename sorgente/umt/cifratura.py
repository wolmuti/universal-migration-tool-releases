"""Cifratura del pacchetto con password.

* Chiave: scrypt (N=2^17, r=8, p=1) dalla password + sale casuale di 16 byte.
* Contenuto: AES-256-GCM a blocchi da 1 MB. Ogni blocco è autenticato e l'ultimo è
  marcato: un file manomesso o troncato viene riconosciuto.
* Nomi: nel pacchetto cifrato i file hanno nomi casuali. I nomi veri sono nel
  manifest, anch'esso cifrato, quindi chi trova il disco non vede nemmeno come
  si chiamano i documenti.

Senza la password i dati non si possono recuperare in alcun modo.
"""
from __future__ import annotations
from .i18n import _

import base64
import hashlib
import hmac
import json
import os
import struct
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag

MAGIA = b"PSG1"
BLOCCO = 1024 * 1024
TAG = 16
FILE_PARAMETRI = "cifratura.json"
TOKEN_VERIFICA = b"umt-ok"
LUNGHEZZA_MINIMA = 8


class PasswordErrata(Exception):
    pass


class FileDanneggiato(Exception):
    pass


def _deriva(password: str, sale: bytes, n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(password.encode("utf-8"), salt=sale, n=n, r=r, p=p,
                          maxmem=256 * 1024 * 1024, dklen=64)


class Cifratore:
    def __init__(self, chiave: bytes, chiave_nomi: bytes, parametri: dict):
        self._aes = AESGCM(chiave)
        self._nomi = chiave_nomi
        self.parametri = parametri

    # ---- creazione / apertura ---------------------------------------------------
    @classmethod
    def nuovo(cls, password: str, n: int = 2 ** 17) -> "Cifratore":
        if len(password) < LUNGHEZZA_MINIMA:
            raise ValueError(_(f"La password deve avere almeno {LUNGHEZZA_MINIMA} caratteri."))
        sale = os.urandom(16)
        k = _deriva(password, sale, n, 8, 1)
        c = cls(k[:32], k[32:], {"versione": 1, "algoritmo": "AES-256-GCM", "kdf": "scrypt",
                                 "n": n, "r": 8, "p": 1, "sale": base64.b64encode(sale).decode()})
        c.parametri["verifica"] = base64.b64encode(c.cifra_bytes(TOKEN_VERIFICA)).decode()
        return c

    @classmethod
    def apri(cls, parametri: dict, password: str) -> "Cifratore":
        sale = base64.b64decode(parametri["sale"])
        k = _deriva(password, sale, parametri["n"], parametri["r"], parametri["p"])
        c = cls(k[:32], k[32:], parametri)
        try:
            ok = c.decifra_bytes(base64.b64decode(parametri["verifica"])) == TOKEN_VERIFICA
        except FileDanneggiato:
            ok = False
        if not ok:
            raise PasswordErrata(_("Password errata."))
        return c

    def salva_parametri(self, cartella: Path) -> None:
        (Path(cartella) / FILE_PARAMETRI).write_text(json.dumps(self.parametri, indent=2), encoding="utf-8")

    @staticmethod
    def leggi_parametri(cartella: Path) -> dict | None:
        f = Path(cartella) / FILE_PARAMETRI
        return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None

    # ---- nomi ----------------------------------------------------------------------
    def nome_opaco(self, percorso_relativo: str) -> str:
        return hmac.new(self._nomi, percorso_relativo.encode("utf-8"), hashlib.sha256).hexdigest()[:24]

    # ---- flussi --------------------------------------------------------------------
    def cifra_flusso(self, fi, fo, avanza=None, controlla=None) -> None:
        prefisso = os.urandom(8)
        fo.write(MAGIA + prefisso)
        i = 0
        blocco = fi.read(BLOCCO)
        while True:
            if controlla:
                controlla()
            prossimo = fi.read(BLOCCO) if len(blocco) == BLOCCO else b""
            ultimo = not prossimo
            nonce = prefisso + struct.pack(">I", i)
            fo.write(self._aes.encrypt(nonce, blocco, b"L" if ultimo else b"M"))
            if avanza:
                avanza(len(blocco))
            if ultimo:
                return
            blocco, i = prossimo, i + 1

    def decifra_flusso(self, fi, fo, avanza=None, controlla=None) -> None:
        testa = fi.read(12)
        if len(testa) != 12 or testa[:4] != MAGIA:
            raise FileDanneggiato(_("Formato non riconosciuto"))
        prefisso, i = testa[4:], 0
        dato = fi.read(BLOCCO + TAG)
        while True:
            if controlla:
                controlla()
            prossimo = fi.read(BLOCCO + TAG) if len(dato) == BLOCCO + TAG else b""
            ultimo = not prossimo
            try:
                chiaro = self._aes.decrypt(prefisso + struct.pack(">I", i), dato, b"L" if ultimo else b"M")
            except InvalidTag as e:
                raise FileDanneggiato(_("File danneggiato o modificato")) from e
            fo.write(chiaro)
            if avanza:
                avanza(len(chiaro))
            if ultimo:
                return
            dato, i = prossimo, i + 1

    def cifra_bytes(self, dati: bytes) -> bytes:
        import io
        out = io.BytesIO()
        self.cifra_flusso(io.BytesIO(dati), out)
        return out.getvalue()

    def decifra_bytes(self, dati: bytes) -> bytes:
        import io
        out = io.BytesIO()
        self.decifra_flusso(io.BytesIO(dati), out)
        return out.getvalue()


def dimensione_chiaro(dimensione_cifrata: int) -> int:
    """Dimensione originale di un file cifrato (per le barre di avanzamento)."""
    corpo = dimensione_cifrata - 12
    blocchi = max(1, -(-corpo // (BLOCCO + TAG)))
    return corpo - blocchi * TAG
