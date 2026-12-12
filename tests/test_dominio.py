"""Logica del modulo dominio Windows (PowerShell simulato)."""
import json
import threading
import pytest

from umt.windows import dominio as D


class PSFinto:
    """Registra gli script e risponde come farebbe Windows."""
    def __init__(self, guasti=()):
        self.script = []
        self.guasti = guasti

    def __call__(self, s, timeout=600):
        self.script.append(s)
        for g in self.guasti:
            if g in s:
                raise D.ErroreDominio(f"guasto simulato: {g}")
        if "DirectorySearcher" in s:
            return "S-1-5-21-111-222-333-1105"
        if "NTAccount(" in s:
            return "S-1-5-21-999-888-777-1001"
        if "Resolve-DnsName" in s:
            return "dc01.studio.local"
        if "reg.exe export" in s:
            return r"C:\ProgramData\UniversalMigrationTool\backup-profili\x"
        return "ok"


STATO = D.StatoPC(nome="PC-MARIO", in_dominio=False, dominio="WORKGROUP", admin=True, utente="PC-MARIO\\tecnico")
PROFILO = D.ProfiloWin(sid="S-1-5-21-1-2-3-1001", percorso=r"C:\Users\mario", account="PC-MARIO\\mario")


def titoli(passi):
    return [p.titolo for p in passi]


def test_sid_entra():
    assert D.sid_da_object_id("73d664e4-0886-4a73-b745-c694da45ddb4") == \
        "S-1-12-1-1943430372-1249052806-2496021943-3034400218"


def test_escape():
    assert D.ps_str("a'b$c") == "'a''b$c'"
    assert D.ldap_escape("m*(x)") == r"m\2a\28x\29"


def test_locale_verso_ad():
    ps = PSFinto()
    r = D.Richiesta(D.AD, dominio="studio.local", admin_utente="admin", admin_password="P'a$$w0rd",
                    profilo=PROFILO, account_dest="mario.rossi")
    assert D.valida(r, STATO) == []
    passi = D.pianifica(r, STATO, ps)
    assert titoli(passi) == [
        "Punto di ripristino di Windows", "Verifica del dominio", "Ricerca di mario.rossi nel dominio",
        "Unione al dominio studio.local", "Controlli di sicurezza", "Backup del registro dei profili",
        "Permessi sulla cartella", "Permessi sul registro dell'utente", "Associazione del profilo",
        "Disattivazione del vecchio account", "Schermata di accesso"]
    eventi = []
    assert D.esegui(passi, lambda i, p: eventi.append((i, p.esito)))
    assert all(p.esito == "ok" for p in passi)
    s = "\n".join(ps.script)
    nuovo = "S-1-5-21-111-222-333-1105"
    assert "'P''a$$w0rd'" in s                               # password protetta dagli apici
    assert "'STUDIO\\admin'" in s or "'studio.local\\admin'" in s
    assert f"'{nuovo}'" in ps.script[-3]                     # associazione al SID del dominio
    assert "'STUDIO\\mario.rossi'" in ps.script[-1]          # schermata di accesso
    assert "Add-Computer" in ps.script[3]
    assert "UnjoinDomainCredential" not in ps.script[3]


def test_cambio_dominio_con_credenziali_vecchie():
    stato = D.StatoPC(nome="PC1", in_dominio=True, dominio="vecchio.local", admin=True)
    r = D.Richiesta(D.AD, dominio="nuovo.local", admin_utente="adm", admin_password="x" * 8,
                    vecchio_admin_utente="oldadm", vecchio_admin_password="y" * 8)
    ps = PSFinto()
    D.esegui(D.pianifica(r, stato, ps))
    join = next(x for x in ps.script if "Add-Computer" in x)
    assert "UnjoinDomainCredential" in join and "'vecchio.local\\oldadm'" in join


def test_entra_con_object_id():
    r = D.Richiesta(D.ENTRA, profilo=PROFILO, account_dest="mario@ditta.it",
                    entra_object_id="73d664e4-0886-4a73-b745-c694da45ddb4", punto_ripristino=False)
    assert D.valida(r, STATO) == []
    ps = PSFinto()
    passi = D.pianifica(r, STATO, ps)
    assert passi[0].titolo == "Account di destinazione"
    assert passi[1].titolo == "Unione a Microsoft Entra ID"
    D.esegui(passi)
    assert "AzureAdJoined" in ps.script[0]
    assert "'AzureAD\\mario@ditta.it'" in ps.script[-1]
    assert "S-1-12-1-1943430372" in ps.script[-3]


def test_entra_senza_object_id_non_valido():
    r = D.Richiesta(D.ENTRA, profilo=PROFILO, account_dest="mario@ditta.it")
    assert any("Object ID" in e for e in D.valida(r, STATO))


def test_dominio_verso_locale():
    stato = D.StatoPC(nome="PC-STUDIO", in_dominio=True, dominio="studio.local", admin=True)
    prof = D.ProfiloWin(sid="S-1-5-21-111-222-333-1105", percorso=r"C:\Users\mario", account="STUDIO\\mario")
    r = D.Richiesta(D.ESCI, admin_utente="adm", admin_password="segreta1", profilo=prof,
                    account_dest="mario", password_locale="NuovaPass1", locale_admin=True)
    assert D.valida(r, stato) == []
    ps = PSFinto()
    passi = D.pianifica(r, stato, ps)
    t = titoli(passi)
    assert t[1] == "Account locale «mario»" and t[2] == "SID dell'account locale"
    assert t[-1] == "Uscita dal dominio studio.local"         # si esce dal dominio per ultimo
    D.esegui(passi)
    assert "S-1-5-32-544" in ps.script[1]                      # amministratore
    assert "Remove-Computer" in ps.script[-1]
    assert "'PC-STUDIO\\mario'" in next(x for x in ps.script if "LastLoggedOnSAMUser" in x)


def test_errore_critico_ferma_tutto():
    ps = PSFinto(guasti=["icacls"])
    r = D.Richiesta(D.SOLO_PROFILO, profilo=PROFILO, account_dest="STUDIO\\mario", punto_ripristino=False)
    passi = D.pianifica(r, STATO, ps)
    assert D.esegui(passi) is False
    stati = {p.titolo: p.esito for p in passi}
    assert stati["Permessi sulla cartella"] == "errore"
    assert stati["Associazione del profilo"] == "saltato"       # il registro non viene toccato
    assert not any("Copy-Item" in x for x in ps.script)


def test_errore_non_critico_prosegue():
    ps = PSFinto(guasti=["Checkpoint-Computer"])
    r = D.Richiesta(D.SOLO_PROFILO, profilo=PROFILO, account_dest="STUDIO\\mario")
    passi = D.pianifica(r, STATO, ps)
    assert D.esegui(passi) is True
    assert passi[0].esito == "avviso" and passi[-1].esito == "ok"


def test_validazioni():
    err = D.valida(D.Richiesta(D.AD, profilo=D.ProfiloWin("S-1-5-21-1", "C:\\x", caricato=True)),
                   D.StatoPC(admin=False))
    testo = " ".join(err)
    assert "amministratore" in testo and "dominio" in testo and "in uso" in testo


def test_elenco_profili():
    out = json.dumps([{"sid": "S-1-5-21-1-1001", "percorso": "C:\\Users\\b", "caricato": False,
                       "account": "PC\\b", "ultimo_uso": "2026-12-01"},
                      {"sid": "S-1-5-21-1-1002", "percorso": "C:\\Users\\a", "caricato": True,
                       "account": "", "ultimo_uso": ""}])
    profili = D.elenca_profili(lambda s, timeout=0: out)
    assert [p.percorso for p in profili] == ["C:\\Users\\a", "C:\\Users\\b"]
    assert "[IN USO]" in profili[0].etichetta and "sconosciuto" in profili[0].etichetta


def test_script_validi_powershell_sintassi_base():
    # parentesi graffe e tonde bilanciate in tutti gli script generati
    r = D.Richiesta(D.AD, dominio="d.local", admin_utente="a", admin_password="p{a}ss",
                    profilo=PROFILO, account_dest="m", ou="OU=PC,DC=d,DC=local")
    ps = PSFinto()
    D.esegui(D.pianifica(r, STATO, ps))
    for s in ps.script + [D.script_ripristino("C:\\bk"), D.SCRIPT_STATO, D.SCRIPT_PROFILI]:
        senza_stringhe = __import__("re").sub(r"'(?:[^']|'')*'", "''", s)
        for a, b in ("{}", "()"):
            assert senza_stringhe.count(a) == senza_stringhe.count(b), s


def test_compilazione_automatica():
    stato = D.StatoPC(nome="PC-MARIO", utente="PC-MARIO\\tecnico", admin=True)
    prof = [D.ProfiloWin("S-1", "C:\\Users\\tecnico", True, "PC-MARIO\\tecnico", "2026-12-11"),
            D.ProfiloWin("S-2", "C:\\Users\\vecchio", False, "PC-MARIO\\vecchio", "2025-01-01"),
            D.ProfiloWin("S-3", "C:\\Users\\mario", False, "PC-MARIO\\mario", "2026-12-10"),
            D.ProfiloWin("S-4", "C:\\Users\\anna.STUDIO", False, "", "2026-12-11")]
    p = D.profilo_suggerito(prof, stato)
    assert p.sid == "S-3"                                   # locale, non in uso, più recente
    assert D.nome_utente(p) == "mario" and D.nome_utente(prof[3]) == "anna"
    s = D.script_verifica_credenziali("studio.local", "admin", "p'w")
    assert "'studio.local\\admin'" in s and "'p''w'" in s and "Resolve-DnsName" in s
