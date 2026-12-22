"""Account e dominio su Windows, in stile «User Profile Wizard».

Cosa sa fare:
* unire il PC a un dominio Active Directory (anche passando da un dominio all'altro);
* unirlo a Microsoft Entra ID (pacchetto di provisioning .ppkg oppure procedura guidata
  di Windows);
* toglierlo dal dominio e riportarlo in un gruppo di lavoro;
* **riassegnare un profilo** a un altro account: l'utente ritrova scrivania, programmi,
  impostazioni e file esattamente com'erano, ma accede con il nuovo account
  (locale → dominio, dominio → dominio, dominio → locale, locale → Entra ID…).

Come funziona la riassegnazione:
1. backup della chiave di registro ProfileList (si può annullare tutto);
2. il nuovo account riceve il controllo completo sulla cartella del profilo;
3. il nuovo account riceve il controllo completo su NTUSER.DAT e UsrClass.dat;
4. in ProfileList la cartella viene associata al SID del nuovo account.
Al riavvio, quando il nuovo account accede, Windows usa il vecchio profilo.

Tutti i comandi passano da PowerShell. Le password viaggiano sullo standard input
e mai sulla riga di comando, quindi non compaiono nell'elenco dei processi né nei log.
"""
from __future__ import annotations
from ..i18n import _

import datetime as dt
import base64
import json
import re
import struct
import subprocess
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

CHIAVE_PROFILI = r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\ProfileList"
PS_PROFILI = r"HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\ProfileList"
CARTELLA_BACKUP = Path(r"C:\ProgramData\UniversalMigrationTool\backup-profili")


class ErroreDominio(Exception):
    pass


# ---------------------------------------------------------------------------
# Strumenti
# ---------------------------------------------------------------------------
def ps_str(s: str) -> str:
    """Stringa PowerShell tra apici singoli: nessuna espansione di $variabili."""
    return "'" + str(s).replace("'", "''") + "'"


def ldap_escape(s: str) -> str:
    return (s.replace("\\", r"\5c").replace("*", r"\2a").replace("(", r"\28")
             .replace(")", r"\29").replace("\x00", r"\00"))


def sid_da_object_id(object_id: str) -> str:
    """SID di un utente Microsoft Entra ID a partire dal suo Object ID (portale Entra › Utenti)."""
    b = uuid.UUID(object_id.strip()).bytes_le
    return "S-1-12-1-" + "-".join(str(x) for x in struct.unpack("<IIII", b))


SID_RE = re.compile(r"^S-1-\d+(-\d+)+$", re.I)


def dividi_account(account: str, dominio_predefinito: str = "") -> tuple[str, str]:
    """'DOM\\mario' -> ('DOM','mario'); 'mario@dom.it' -> ('dom.it','mario'); 'mario' -> (predef,'mario')."""
    a = account.strip()
    if "\\" in a:
        d, u = a.split("\\", 1)
        return d, u
    if "@" in a and not a.lower().startswith("azuread"):
        u, d = a.split("@", 1)
        return d, u
    return dominio_predefinito, a


AVVIO_PS = ("$s=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String([Console]::In.ReadToEnd()));"
            "& ([scriptblock]::Create($s))")


def _ambiente_ps() -> dict:
    """Ambiente per Windows PowerShell 5.1: senza il PSModulePath di PowerShell 7 (se il
    programma è avviato da pwsh), che impedisce di caricare i moduli di sistema."""
    import os
    env = dict(os.environ)
    env.pop("PSModulePath", None)
    return env


class EsecutorePS:
    """Esegue script PowerShell; sostituibile nei test."""

    def __call__(self, script: str, timeout: int = 600) -> str:
        pre = "$ErrorActionPreference='Stop'\n[Console]::OutputEncoding=[Text.Encoding]::UTF8\n"
        # Lo script arriva intero su stdin (in base64, così password e accenti non passano
        # dalla riga di comando né dalla codifica della console): «-Command -» da solo
        # esegue riga per riga e salta in silenzio i blocchi su più righe.
        dati = base64.b64encode((pre + script).encode("utf-8")).decode("ascii")
        try:
            r = subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                 "-Command", AVVIO_PS],
                input=dati, capture_output=True, timeout=timeout, env=_ambiente_ps(),
                encoding="utf-8", errors="replace",
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except FileNotFoundError as e:
            raise ErroreDominio(_("PowerShell non trovato: questa funzione è solo per Windows.")) from e
        except subprocess.TimeoutExpired as e:
            raise ErroreDominio(_("Il comando non ha risposto in tempo.")) from e
        if r.returncode != 0:
            err = (r.stderr or r.stdout).strip()
            # messaggio leggibile: prima riga utile dell'errore PowerShell
            righe = [x for x in err.splitlines() if x.strip() and not x.startswith(("At line", "+ ", "    + "))]
            raise ErroreDominio(righe[0] if righe else _(f"Errore PowerShell ({r.returncode})"))
        return r.stdout.strip()


# ---------------------------------------------------------------------------
# Lettura dello stato
# ---------------------------------------------------------------------------
@dataclass
class StatoPC:
    nome: str = ""
    in_dominio: bool = False
    dominio: str = ""
    entra: bool = False
    admin: bool = False
    utente: str = ""
    suffisso_dns: str = ""          # dominio suggerito dalla rete (es. studio.local)

    @property
    def descrizione(self) -> str:
        if self.entra and self.in_dominio:
            return _(f"dominio {self.dominio} + Microsoft Entra ID (ibrido)")
        if self.entra:
            return "Microsoft Entra ID"
        if self.in_dominio:
            return _(f"dominio {self.dominio}")
        return _(f"gruppo di lavoro {self.dominio or 'WORKGROUP'}")


@dataclass
class ProfiloWin:
    sid: str
    percorso: str
    caricato: bool = False
    account: str = ""
    ultimo_uso: str = ""

    @property
    def etichetta(self) -> str:
        chi = self.account or _(f"(account sconosciuto {self.sid})")
        return f"{chi} – {self.percorso}" + (_("  [IN USO]") if self.caricato else "")


SCRIPT_STATO = r"""
$cs = Get-CimInstance Win32_ComputerSystem
$ds = ''
try { $ds = (& dsregcmd /status) -join "`n" } catch {}
$id = [Security.Principal.WindowsIdentity]::GetCurrent()
$suf = ''
try { $suf = (Get-DnsClient | Where-Object { $_.ConnectionSpecificSuffix } | Select-Object -First 1).ConnectionSpecificSuffix } catch {}
if (-not $suf) { try { $suf = (Get-DnsClientGlobalSetting).SuffixSearchList | Select-Object -First 1 } catch {} }
[pscustomobject]@{
  suffisso_dns = [string]$suf
  nome = $cs.Name; in_dominio = [bool]$cs.PartOfDomain; dominio = $cs.Domain
  entra = [bool]($ds -match 'AzureAdJoined\s*:\s*YES')
  admin = ([Security.Principal.WindowsPrincipal]$id).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
  utente = $id.Name } | ConvertTo-Json -Compress
"""

SCRIPT_PROFILI = r"""
@(Get-CimInstance Win32_UserProfile | Where-Object { -not $_.Special -and $_.LocalPath } | ForEach-Object {
  $n = ''
  try { $n = (New-Object Security.Principal.SecurityIdentifier($_.SID)).Translate([Security.Principal.NTAccount]).Value } catch {}
  [pscustomobject]@{ sid = $_.SID; percorso = $_.LocalPath; caricato = [bool]$_.Loaded; account = $n
                     ultimo_uso = if ($_.LastUseTime) { $_.LastUseTime.ToString('yyyy-MM-dd') } else { '' } }
}) | ConvertTo-Json -Compress
"""


def leggi_stato(ps: Callable = None) -> StatoPC:
    ps = ps or EsecutorePS()
    d = json.loads(ps(SCRIPT_STATO) or "{}")
    return StatoPC(**{k: d.get(k, v) for k, v in StatoPC().__dict__.items()})


def elenca_profili(ps: Callable = None) -> list[ProfiloWin]:
    ps = ps or EsecutorePS()
    out = ps(SCRIPT_PROFILI) or "[]"
    d = json.loads(out)
    if isinstance(d, dict):
        d = [d]
    return sorted((ProfiloWin(**x) for x in d), key=lambda p: p.percorso.lower())


# ---------------------------------------------------------------------------
# Script delle singole operazioni
# ---------------------------------------------------------------------------
def _cred(var: str, utente: str, password: str, dominio: str = "") -> str:
    if dominio and "\\" not in utente and "@" not in utente:
        utente = f"{dominio}\\{utente}"
    return (f"${var} = New-Object System.Management.Automation.PSCredential({ps_str(utente)}, "
            f"(ConvertTo-SecureString {ps_str(password)} -AsPlainText -Force))\n")


def script_verifica_dns(dominio: str) -> str:
    return (f"$r = Resolve-DnsName -Type SRV -Name ('_ldap._tcp.dc._msdcs.' + {ps_str(dominio)}) -ErrorAction SilentlyContinue\n"
            "if (-not $r) { throw 'Il PC non trova i server del dominio: imposta come DNS della scheda di rete "
            "l''indirizzo del server di dominio e riprova.' }\n"
            "($r | Where-Object { $_.Type -eq 'SRV' } | Select-Object -First 1).NameTarget")


def script_sid_ldap(dominio: str, utente_admin: str, password: str, sam: str) -> str:
    if "\\" not in utente_admin and "@" not in utente_admin:
        utente_admin = f"{dominio}\\{utente_admin}"
    return (f"$de = New-Object DirectoryServices.DirectoryEntry(('LDAP://' + {ps_str(dominio)}), "
            f"{ps_str(utente_admin)}, {ps_str(password)})\n"
            "$s = New-Object DirectoryServices.DirectorySearcher($de)\n"
            f"$s.Filter = '(&(objectCategory=person)(objectClass=user)(sAMAccountName=' + {ps_str(ldap_escape(sam))} + '))'\n"
            "[void]$s.PropertiesToLoad.Add('objectsid')\n"
            "$r = $s.FindOne()\n"
            f"if (-not $r) {{ throw ('Utente ' + {ps_str(sam)} + ' non trovato nel dominio') }}\n"
            "(New-Object Security.Principal.SecurityIdentifier($r.Properties['objectsid'][0], 0)).Value")


def script_verifica_credenziali(dominio: str, utente: str, password: str) -> str:
    """Controlla subito che dominio e credenziali funzionino (prima di toccare il PC)."""
    if "\\" not in utente and "@" not in utente:
        utente = f"{dominio}\\{utente}"
    return (script_verifica_dns(dominio) + "\n"
            f"$de = New-Object DirectoryServices.DirectoryEntry(('LDAP://' + {ps_str(dominio)}), "
            f"{ps_str(utente)}, {ps_str(password)})\n"
            "try { [void]$de.NativeObject } catch { throw 'Nome utente o password del dominio non corretti.' }\n'ok'")


def profilo_suggerito(profili: list, stato: "StatoPC"):
    """Il profilo che con ogni probabilità va trasferito: non in uso, non quello del tecnico,
    preferibilmente locale, usato più di recente."""
    io = (stato.utente or "").lower()
    cand = [p for p in profili if not p.caricato and p.account.lower() != io]
    if not cand:
        return None
    locali = [p for p in cand if stato.nome and p.account.upper().startswith(stato.nome.upper() + "\\")]
    return max(locali or cand, key=lambda p: p.ultimo_uso or "")


def nome_utente(p) -> str:
    """'PC\\mario' → 'mario'; senza account: nome della cartella senza suffisso '.DOMINIO'."""
    if p.account:
        return p.account.split("\\")[-1]
    return re.sub(r"\.[^.]+$", "", p.percorso.replace("/", "\\").rstrip("\\").split("\\")[-1]) or ""


def script_sid_account(account: str) -> str:
    return (f"(New-Object Security.Principal.NTAccount({ps_str(account)}))"
            ".Translate([Security.Principal.SecurityIdentifier]).Value")


def script_join_ad(dominio: str, cred_utente: str, cred_pw: str, ou: str = "",
                   vecchio: tuple[str, str] | None = None, vecchio_dominio: str = "") -> str:
    s = _cred("c", cred_utente, cred_pw, dominio)
    s += f"$a = @{{ DomainName = {ps_str(dominio)}; Credential = $c; Force = $true }}\n"
    if ou:
        s += f"$a.OUPath = {ps_str(ou)}\n"
    if vecchio:
        s += _cred("cv", vecchio[0], vecchio[1], vecchio_dominio)
        s += "$a.UnjoinDomainCredential = $cv\n"
    s += "Add-Computer @a\n'ok'"
    return s


def script_esci_dominio(cred_utente: str, cred_pw: str, dominio: str, gruppo: str = "WORKGROUP") -> str:
    s = ""
    if cred_utente:
        s += _cred("c", cred_utente, cred_pw, dominio)
        s += f"Remove-Computer -UnjoinDomainCredential $c -WorkgroupName {ps_str(gruppo)} -Force\n"
    else:   # senza credenziali: l'account computer resta nel dominio (da cancellare a mano)
        s += f"Remove-Computer -WorkgroupName {ps_str(gruppo)} -Force\n"
    return s + "'ok'"


def script_ppkg(percorso: str) -> str:
    return (f"Install-ProvisioningPackage -PackagePath {ps_str(percorso)} -ForceInstall -QuietInstall | Out-Null\n'ok'")


SCRIPT_VERIFICA_ENTRA = (r"$ds = (& dsregcmd /status) -join ""`n""" "\n"
                         r"if ($ds -notmatch 'AzureAdJoined\s*:\s*YES') { throw 'Il PC non risulta ancora unito a Microsoft Entra ID.' }" "\n'ok'")


def script_punto_ripristino() -> str:
    return ("Enable-ComputerRestore -Drive $env:SystemDrive -ErrorAction SilentlyContinue\n"
            "Checkpoint-Computer -Description 'Universal Migration Tool - prima della migrazione del profilo' "
            "-RestorePointType MODIFY_SETTINGS\n'ok'")


def script_crea_locale(nome: str, password: str, admin: bool) -> str:
    s = (f"if (-not (Get-LocalUser -Name {ps_str(nome)} -ErrorAction SilentlyContinue)) {{\n"
         f"  New-LocalUser -Name {ps_str(nome)} -Password (ConvertTo-SecureString {ps_str(password)} -AsPlainText -Force) "
         f"-PasswordNeverExpires | Out-Null\n"
         f"  Add-LocalGroupMember -SID 'S-1-5-32-545' -Member {ps_str(nome)} -ErrorAction SilentlyContinue\n")
    if admin:
        s += f"  Add-LocalGroupMember -SID 'S-1-5-32-544' -Member {ps_str(nome)}\n"
    return s + "}\n'ok'"


def script_controlli(sid_vecchio: str, sid_nuovo: str, percorso: str) -> str:
    return (f"$old = {ps_str(sid_vecchio)}; $new = {ps_str(sid_nuovo)}; $p = {ps_str(percorso)}\n"
            "if ($old -eq $new) { throw 'Il profilo appartiene già a questo account.' }\n"
            "if (-not (Test-Path -LiteralPath $p)) { throw ('Cartella del profilo non trovata: ' + $p) }\n"
            "if (Test-Path ('Registry::HKEY_USERS\\' + $old)) { throw 'Il profilo di origine è in uso: "
            "disconnetti quell''utente (o riavvia) e accedi con un altro amministratore.' }\n"
            "if (Test-Path ('Registry::HKEY_USERS\\' + $new)) { throw 'L''account di destinazione è connesso: "
            "disconnettilo prima di procedere.' }\n"
            "$me = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value\n"
            "if ($me -eq $old -or $me -eq $new) { throw 'Non puoi migrare il profilo con cui sei connesso: "
            "accedi con un altro account amministratore.' }\n'ok'")


def script_backup(sid_vecchio: str, sid_nuovo: str, percorso: str, cartella: str) -> str:
    giornale = json.dumps({"sid_vecchio": sid_vecchio, "sid_nuovo": sid_nuovo, "percorso": percorso,
                           "data": dt.datetime.now().isoformat(timespec="seconds")})
    return (f"$bk = {ps_str(cartella)}\n"
            "New-Item -ItemType Directory -Force -Path $bk | Out-Null\n"
            f"& reg.exe export {ps_str(CHIAVE_PROFILI)} (Join-Path $bk 'ProfileList.reg') /y | Out-Null\n"
            "if ($LASTEXITCODE) { throw 'Backup del registro non riuscito' }\n"
            f"$g = {ps_str(giornale)} | ConvertFrom-Json\n"
            f"$k = {ps_str(PS_PROFILI + '\\' + sid_nuovo)}\n"
            "if (Test-Path $k) { $g | Add-Member NoteProperty percorso_precedente_nuovo (Get-ItemProperty $k).ProfileImagePath }\n"
            "$g | ConvertTo-Json | Set-Content -Encoding UTF8 (Join-Path $bk 'giornale.json')\n$bk")


def script_permessi_cartella(sid_nuovo: str, percorso: str) -> str:
    return (f"$p = {ps_str(percorso)}; $g = '*' + {ps_str(sid_nuovo)} + ':(OI)(CI)F'\n"
            "& icacls.exe $p /grant $g /T /C /Q | Out-Null\n"
            "if ($LASTEXITCODE -gt 1) { throw ('icacls ha restituito ' + $LASTEXITCODE) }\n"
            f"& icacls.exe $p /setowner ('*' + {ps_str(sid_nuovo)}) /C /Q | Out-Null\n"
            # i file del registro dell'utente hanno spesso permessi propri (non ereditati):
            # senza il nuovo account Windows non li apre e crea un profilo temporaneo
            f"$id = New-Object Security.Principal.SecurityIdentifier({ps_str(sid_nuovo)})\n"
            "$hive = @(Get-ChildItem -LiteralPath $p -Force -File -Filter 'ntuser*') + "
            "@(Get-ChildItem -LiteralPath (Join-Path $p 'AppData\\Local\\Microsoft\\Windows') -Force -File "
            "-Filter 'UsrClass*' -ErrorAction SilentlyContinue)\n"
            "foreach ($f in $hive) {\n"
            "  & icacls.exe $f.FullName /grant ('*' + $id.Value + ':F') /C /Q | Out-Null\n"
            "  $ok = [IO.File]::GetAccessControl($f.FullName).GetAccessRules($true, $true, [Security.Principal.SecurityIdentifier]) | Where-Object { $_.IdentityReference -eq $id }\n"
            "  if (-not $ok) { throw ('Permessi non assegnati a ' + $f.FullName) }\n"
            "}\n'ok'")


def script_permessi_registro(sid_vecchio: str, sid_nuovo: str, percorso: str) -> str:
    """Carica NTUSER.DAT e UsrClass.dat, dà controllo completo al nuovo SID anche sulle
    chiavi con ereditarietà bloccata (dove il vecchio SID aveva permessi espliciti)."""
    return (f"$old = New-Object Security.Principal.SecurityIdentifier({ps_str(sid_vecchio)})\n"
            f"$new = New-Object Security.Principal.SecurityIdentifier({ps_str(sid_nuovo)})\n"
            f"$p = {ps_str(percorso)}\n"
            r"""
$RR = [Security.AccessControl.RegistryRights]
$diritti = $RR::ChangePermissions -bor $RR::ReadPermissions -bor $RR::ReadKey
function Concedi($k, $radice) {
  try {
    $acl = $k.GetAccessControl()
    $ha_old = $acl.GetAccessRules($true, $false, [Security.Principal.SecurityIdentifier]) | Where-Object { $_.IdentityReference -eq $old }
    if ($radice -or $acl.AreAccessRulesProtected -or $ha_old) {
      $acl.AddAccessRule((New-Object Security.AccessControl.RegistryAccessRule($new, 'FullControl', 'ContainerInherit', 'None', 'Allow')))
      $k.SetAccessControl($acl)
    }
  } catch {}
  foreach ($n in $k.GetSubKeyNames()) {
    try { $s = $k.OpenSubKey($n, [Microsoft.Win32.RegistryKeyPermissionCheck]::ReadWriteSubTree, $diritti)
          if ($s) { Concedi $s $false; $s.Close() } } catch {}
  }
}
$alveari = @(@{ f = (Join-Path $p 'NTUSER.DAT'); k = 'UmtNT' },
             @{ f = (Join-Path $p 'AppData\Local\Microsoft\Windows\UsrClass.dat'); k = 'UmtUC' })
foreach ($h in $alveari) {
  if (-not (Test-Path -LiteralPath $h.f)) { continue }
  $nome = [IO.Path]::Combine('HKU', $h.k)
  & reg.exe load $nome $h.f | Out-Null
  if ($LASTEXITCODE) { throw ('Impossibile caricare ' + $h.f + ': il profilo è in uso?') }
  try {
    $r = [Microsoft.Win32.Registry]::Users.OpenSubKey($h.k, [Microsoft.Win32.RegistryKeyPermissionCheck]::ReadWriteSubTree, $diritti)
    Concedi $r $true; $r.Close()
  } finally {
    $r = $null; [GC]::Collect(); [GC]::WaitForPendingFinalizers()
    # se il registro resta caricato Windows non riesce ad aprire il profilo quando l utente accede
    for ($i = 0; $i -lt 10; $i++) {
      & reg.exe unload $nome 2>$null | Out-Null
      if (-not $LASTEXITCODE) { break }
      Start-Sleep -Milliseconds 500; [GC]::Collect(); [GC]::WaitForPendingFinalizers()
    }
    if ($LASTEXITCODE) { throw ('Impossibile chiudere ' + $h.f + ': riavvia il PC prima di accedere con il nuovo account') }
  }
}
'ok'""")


def script_associa(sid_vecchio: str, sid_nuovo: str, percorso: str) -> str:
    return (f"$pl = {ps_str(PS_PROFILI)}; $old = {ps_str(sid_vecchio)}; $new = {ps_str(sid_nuovo)}\n"
            f"$p = {ps_str(percorso)}\n"
            r"""
$ko = Join-Path $pl $old; $kn = Join-Path $pl $new
# la voce del vecchio SID si sposta solo se descrive proprio questa cartella
# (un profilo copiato da un altro PC, o la copia di un profilo ancora in uso qui, la lasciano stare)
$sposta = (Test-Path $ko) -and ((Get-ItemProperty $ko).ProfileImagePath -eq $p)
if (Test-Path $kn) { Remove-Item $kn -Recurse -Force }
if ($sposta) { Copy-Item $ko $kn } else { New-Item $kn | Out-Null }
$s = New-Object Security.Principal.SecurityIdentifier($new)
$b = New-Object byte[] ($s.BinaryLength); $s.GetBinaryForm($b, 0)
New-ItemProperty $kn -Name Sid -Value $b -PropertyType Binary -Force | Out-Null
New-ItemProperty $kn -Name ProfileImagePath -Value $p -PropertyType ExpandString -Force | Out-Null
New-ItemProperty $kn -Name Flags -Value 0 -PropertyType DWord -Force | Out-Null
New-ItemProperty $kn -Name State -Value 0 -PropertyType DWord -Force | Out-Null
Remove-ItemProperty $kn -Name Guid -ErrorAction SilentlyContinue
if ($sposta) { Remove-Item $ko -Recurse -Force }
'ok'""")


def script_disattiva_locale(sid: str) -> str:
    return (f"$u = Get-LocalUser -SID {ps_str(sid)} -ErrorAction SilentlyContinue\n"
            "if ($u) { Disable-LocalUser -SID $u.SID; 'disattivato' } else { 'non locale' }")


def script_accesso_predefinito(account: str) -> str:
    return (r"$k = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Authentication\LogonUI'" "\n"
            f"Set-ItemProperty $k -Name LastLoggedOnSAMUser -Value {ps_str(account)}\n"
            f"Set-ItemProperty $k -Name LastLoggedOnUser -Value {ps_str(account)}\n"
            "Remove-ItemProperty $k -Name LastLoggedOnDisplayName,LastLoggedOnUserSID -ErrorAction SilentlyContinue\n'ok'")


def script_ripristino(cartella: str) -> str:
    return (f"$bk = {ps_str(cartella)}\n"
            "$g = Get-Content -Raw (Join-Path $bk 'giornale.json') | ConvertFrom-Json\n"
            f"$kn = Join-Path {ps_str(PS_PROFILI)} $g.sid_nuovo\n"
            "if (Test-Path ('Registry::HKEY_USERS\\' + $g.sid_nuovo)) { throw 'Il nuovo account è connesso: disconnettilo.' }\n"
            "if (Test-Path $kn) { Remove-Item $kn -Recurse -Force }\n"
            "& reg.exe import (Join-Path $bk 'ProfileList.reg') 2>&1 | Out-Null\n"
            "if ($LASTEXITCODE) { throw 'Ripristino del registro non riuscito' }\n"
            "$u = Get-LocalUser -SID $g.sid_vecchio -ErrorAction SilentlyContinue\n"
            "if ($u) { Enable-LocalUser -SID $u.SID }\n'ok'")


# ---------------------------------------------------------------------------
# Pianificazione
# ---------------------------------------------------------------------------
AD, ENTRA, ESCI, SOLO_PROFILO, LOCALE = "ad", "entra", "esci", "profilo", "locale"
SID_SCONOSCIUTO = "S-1-0-0"   # profilo copiato senza SID: nessun permesso da trasferire


@dataclass
class Richiesta:
    operazione: str                         # AD | ENTRA | ESCI | SOLO_PROFILO
    dominio: str = ""                       # AD: nome DNS del dominio (es. studio.local)
    ou: str = ""
    admin_utente: str = ""                  # credenziali con diritto di join/uscita
    admin_password: str = ""
    vecchio_admin_utente: str = ""          # cambio dominio: credenziali del dominio attuale
    vecchio_admin_password: str = ""
    ppkg: str = ""                          # Entra: pacchetto di provisioning (facoltativo)
    profilo: ProfiloWin | None = None       # profilo da riassegnare (None = solo dominio)
    account_dest: str = ""                  # DOM\mario | AzureAD\mario@ditta.it | mario
    entra_object_id: str = ""
    sid_dest: str = ""                      # già noto (es. profilo esistente o SID incollato)
    password_locale: str = ""               # ESCI: password del nuovo account locale
    locale_admin: bool = False
    disattiva_vecchio: bool = True
    accesso_predefinito: bool = True
    punto_ripristino: bool = True


@dataclass
class Passo:
    titolo: str
    descrizione: str
    fn: Callable[[dict], str]
    critico: bool = True
    esito: str = ""          # "", "ok", "avviso", "errore", "saltato"
    messaggio: str = ""


def account_accesso(r: Richiesta, stato: StatoPC) -> str:
    """Nome da digitare nella schermata di accesso."""
    a = r.account_dest.strip()
    if r.operazione == ENTRA and not a.lower().startswith("azuread\\"):
        return "AzureAD\\" + a
    if r.operazione == AD and "\\" not in a:
        d, u = dividi_account(a, r.dominio.split(".")[0].upper())
        return f"{d}\\{u}"
    if r.operazione in (ESCI, LOCALE) and "\\" not in a:
        return f"{stato.nome}\\{a}" if stato.nome else a
    return a


def valida(r: Richiesta, stato: StatoPC) -> list[str]:
    err = []
    if not stato.admin:
        err.append(_("Universal Migration Tool deve essere avviato come amministratore."))
    if r.operazione == AD:
        if not r.dominio.strip():
            err.append(_("Indica il nome del dominio (es. studio.local)."))
        if not r.admin_utente or not r.admin_password:
            err.append(_("Servono utente e password di un account autorizzato ad aggiungere PC al dominio."))
        if stato.in_dominio and stato.dominio.lower() == r.dominio.strip().lower():
            err.append(_(f"Il PC è già nel dominio {stato.dominio}."))
    if r.operazione == ESCI and not stato.in_dominio:
        err.append(_("Il PC non è in un dominio Active Directory."))
    if r.profilo:
        if r.profilo.caricato:
            err.append(_("Il profilo scelto è in uso: disconnetti quell'utente o riavvia, "
                       "poi accedi con un altro amministratore."))
        if not r.account_dest.strip() and not r.sid_dest:
            err.append(_("Indica l'account che dovrà usare il profilo."))
        if r.operazione == ENTRA and not r.sid_dest:
            if not r.entra_object_id.strip():
                err.append(_("Per Entra ID serve l'Object ID dell'utente (portale Entra › Utenti › "
                           "Panoramica), oppure scegli un profilo già creato da quell'utente."))
            else:
                try:
                    sid_da_object_id(r.entra_object_id)
                except ValueError:
                    err.append(_("L'Object ID non è valido (formato xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx)."))
        if r.operazione in (ESCI, LOCALE) and not r.password_locale:
            err.append(_("Scegli una password per il nuovo account locale."))
        if r.sid_dest and not SID_RE.match(r.sid_dest):
            err.append(_("Il SID indicato non è valido."))
    elif r.operazione == SOLO_PROFILO:
        err.append(_("Scegli il profilo da riassegnare."))
    return err


def pianifica(r: Richiesta, stato: StatoPC, ps: Callable = None,
              cartella_backup: Path = CARTELLA_BACKUP) -> list[Passo]:
    ps = ps or EsecutorePS()
    passi: list[Passo] = []
    dom = r.dominio.strip()
    acc = account_accesso(r, stato) if (r.profilo or r.account_dest) else ""

    if r.punto_ripristino:
        passi.append(Passo(_("Punto di ripristino di Windows"),
                           _("Crea un punto di ripristino del sistema (se è attivo)."),
                           lambda st: ps(script_punto_ripristino()), critico=False))

    # --- SID dell'account di destinazione -----------------------------------------
    def fissa_sid(valore):
        def f(st):
            st["sid"] = valore if isinstance(valore, str) else valore(st)
            return st["sid"]
        return f

    if r.profilo:
        if r.sid_dest:
            passi.append(Passo(_("Account di destinazione"), _(f"Uso il SID indicato: {r.sid_dest}"),
                               fissa_sid(r.sid_dest)))
        elif r.operazione == AD:
            _dom, sam = dividi_account(r.account_dest, dom)
            passi.append(Passo(_("Verifica del dominio"), _(f"Cerco i server di {dom} nel DNS."),
                               lambda st: "Server: " + ps(script_verifica_dns(dom))))
            passi.append(Passo(_(f"Ricerca di {sam} nel dominio"),
                               _(f"Leggo il SID dell'utente {sam} da {dom} (LDAP)."),
                               fissa_sid(lambda st: ps(script_sid_ldap(dom, r.admin_utente, r.admin_password, sam)))))
        elif r.operazione == ENTRA:
            sid = sid_da_object_id(r.entra_object_id)
            passi.append(Passo(_("Account di destinazione"),
                               _(f"SID Entra ID calcolato dall'Object ID: {sid}"), fissa_sid(sid)))
        elif r.operazione in (ESCI, LOCALE):
            _dom, nome = dividi_account(r.account_dest)
            passi.append(Passo(_(f"Account locale «{nome}»"),
                               _("Crea l'account locale (se non esiste)")
                               + (_(" con diritti di amministratore.") if r.locale_admin else "."),
                               lambda st: ps(script_crea_locale(nome, r.password_locale, r.locale_admin))))
            passi.append(Passo(_("SID dell'account locale"), _("Legge il SID del nuovo account."),
                               fissa_sid(lambda st: ps(script_sid_account(nome)))))
        else:
            passi.append(Passo(_("Account di destinazione"), _(f"Cerco l'account {r.account_dest}."),
                               fissa_sid(lambda st: ps(script_sid_account(r.account_dest.strip())))))

    # --- unione al dominio / Entra -------------------------------------------------
    if r.operazione == AD:
        if not r.profilo:
            passi.append(Passo(_("Verifica del dominio"), _(f"Cerco i server di {dom} nel DNS."),
                               lambda st: "Server: " + ps(script_verifica_dns(dom))))
        vecchio = ((r.vecchio_admin_utente, r.vecchio_admin_password)
                   if stato.in_dominio and r.vecchio_admin_utente else None)
        desc = _(f"Il computer {stato.nome} entra nel dominio {dom}")
        desc += f" (OU: {r.ou})" if r.ou else ""
        desc += _(f", lasciando {stato.dominio}.") if stato.in_dominio else "."
        passi.append(Passo(_(f"Unione al dominio {dom}"), desc,
                           lambda st: ps(script_join_ad(dom, r.admin_utente, r.admin_password, r.ou,
                                                        vecchio, stato.dominio))))
    elif r.operazione == ENTRA:
        if r.ppkg:
            passi.append(Passo(_("Unione a Microsoft Entra ID"),
                               _(f"Installa il pacchetto di provisioning {Path(r.ppkg).name}."),
                               lambda st: ps(script_ppkg(r.ppkg))))
        else:
            passi.append(Passo(_("Unione a Microsoft Entra ID"),
                               _("Verifica che il PC sia stato unito con Impostazioni › Account › "
                               "Accedi all'azienda o all'istituto di istruzione › Connetti › "
                               "«Unisci questo dispositivo a Microsoft Entra ID»."),
                               lambda st: ps(SCRIPT_VERIFICA_ENTRA)))

    # --- riassegnazione del profilo -------------------------------------------------
    if r.profilo:
        p = r.profilo
        if not p.sid:                       # profilo copiato da un altro PC senza SID noto
            p = ProfiloWin(SID_SCONOSCIUTO, p.percorso, p.caricato, p.account)
        bk = str(cartella_backup / dt.datetime.now().strftime("%Y%m%d-%H%M%S"))
        passi += [
            Passo(_("Controlli di sicurezza"), _("Verifica che nessuno dei due account sia connesso."),
                  lambda st: ps(script_controlli(p.sid, st["sid"], p.percorso))),
            Passo(_("Backup del registro dei profili"), _(f"Salva una copia in {bk} (serve per annullare)."),
                  lambda st: st.__setitem__("backup", ps(script_backup(p.sid, st["sid"], p.percorso, bk)))
                  or st["backup"]),
            Passo(_("Permessi sulla cartella"), _(f"Dà a {acc} il controllo completo di {p.percorso}."),
                  lambda st: ps(script_permessi_cartella(st["sid"], p.percorso), timeout=3600)),
            Passo(_("Permessi sul registro dell'utente"), _("Aggiorna NTUSER.DAT e UsrClass.dat."),
                  lambda st: ps(script_permessi_registro(p.sid, st["sid"], p.percorso), timeout=1800)),
            Passo(_("Associazione del profilo"),
                  _(f"Da ora {p.percorso} appartiene a {acc} (prima: {p.account or p.sid})."),
                  lambda st: ps(script_associa(p.sid, st["sid"], p.percorso))),
        ]
        if r.disattiva_vecchio:
            passi.append(Passo(_("Disattivazione del vecchio account"),
                               _(f"Disattiva {p.account or p.sid} se è un account locale."),
                               lambda st: ps(script_disattiva_locale(p.sid)), critico=False))
        if r.accesso_predefinito:
            passi.append(Passo(_("Schermata di accesso"), _(f"Propone {acc} come utente al prossimo avvio."),
                               lambda st: ps(script_accesso_predefinito(acc)), critico=False))

    if r.operazione == ESCI:
        passi.append(Passo(_(f"Uscita dal dominio {stato.dominio}"),
                           _("Il computer torna nel gruppo di lavoro WORKGROUP")
                           + ("." if r.admin_utente else
                              _(" (senza credenziali: cancella poi l'account computer dal server).")),
                           lambda st: ps(script_esci_dominio(r.admin_utente, r.admin_password, stato.dominio))))
    return passi


def esegui(passi: list[Passo], aggiorna: Callable[[int, Passo], None] | None = None,
           annulla=None) -> bool:
    """Esegue i passi in ordine; si ferma al primo errore su un passo critico."""
    st: dict = {}
    tutto_ok = True
    for i, p in enumerate(passi):
        if annulla is not None and annulla.is_set():
            p.esito, p.messaggio = "saltato", _("Annullato")
            continue
        if not tutto_ok:
            p.esito, p.messaggio = "saltato", _("Non eseguito per l'errore precedente")
            if aggiorna:
                aggiorna(i, p)
            continue
        p.esito = "in corso"
        if aggiorna:
            aggiorna(i, p)
        try:
            p.messaggio = str(p.fn(st) or "")
            p.esito = "ok"
        except Exception as e:
            p.messaggio = str(e)
            p.esito = "errore" if p.critico else "avviso"
            tutto_ok = tutto_ok and not p.critico
        if aggiorna:
            aggiorna(i, p)
    return tutto_ok


def ripristina(cartella: str, ps: Callable = None) -> str:
    return (ps or EsecutorePS())(script_ripristino(cartella))


def backup_disponibili(base: Path = CARTELLA_BACKUP) -> list[Path]:
    if not base.is_dir():
        return []
    return sorted((d for d in base.iterdir() if (d / "giornale.json").is_file()), reverse=True)


def riavvia() -> None:
    subprocess.run(["shutdown", "/r", "/t", "10", "/c", _("Universal Migration Tool: riavvio per completare la migrazione")])


def e_amministratore() -> bool:
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def riavvia_come_admin(argomenti: str = "--dominio") -> bool:
    """Riapre Universal Migration Tool con i privilegi di amministratore (finestra UAC)."""
    import sys
    import ctypes
    if getattr(sys, "frozen", False):
        exe, par = sys.executable, argomenti
    else:
        exe = sys.executable.replace("python.exe", "pythonw.exe")
        par = f"-m umt {argomenti}"
    return ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, par, None, 1) > 32
