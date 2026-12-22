"""Associa un profilo copiato a un account con la stessa procedura della finestra
«Account e dominio» (PowerShell vero). Uso: riassegna.py ACCOUNT SID_VECCHIO CARTELLA"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from umt.windows import dominio as D

account, sid, cartella = sys.argv[1:4]
stato = D.leggi_stato()
print("Stato:", stato)
r = D.Richiesta(D.SOLO_PROFILO, profilo=D.ProfiloWin(sid, cartella), account_dest=account,
                punto_ripristino=False, disattiva_vecchio=False)
err = D.valida(r, stato)
if err:
    print("Validazione:", err); sys.exit(2)
passi = D.pianifica(r, stato, cartella_backup=Path(cartella).parent / "umt-backup")
ok = D.esegui(passi, lambda i, p: print(f"[{p.esito or '...'}] {p.titolo} {p.messaggio[:200]}") if p.esito != "in corso" else None)
sys.exit(0 if ok else 1)
