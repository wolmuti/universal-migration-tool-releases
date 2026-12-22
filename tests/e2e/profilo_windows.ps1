# Prova reale su Windows del profilo completo:
# crea l'utente «umtsrc» con un vero profilo, lo esporta leggendo C:\ come disco esterno,
# lo importa, lo associa al nuovo utente «umtdst» e controlla che Windows lo usi davvero.
$ErrorActionPreference = 'Stop'
function Passo($t) { Write-Host "`n=== $t ===" }
$pw = ([Guid]::NewGuid().ToString('N').Substring(0, 16)) + 'Aa1!'
$env:PW = 'Prova-cifratura-2026!'
$sec = ConvertTo-SecureString $pw -AsPlainText -Force
Passo 'Utenti locali di prova'
New-LocalUser -Name umtsrc -Password $sec -PasswordNeverExpires | Out-Null
New-LocalUser -Name umtdst -Password $sec -PasswordNeverExpires | Out-Null
Add-LocalGroupMember -SID 'S-1-5-32-545' -Member umtsrc, umtdst
$sidSrc = (Get-LocalUser umtsrc).SID.Value
$sidDst = (Get-LocalUser umtdst).SID.Value
Add-Type -TypeDefinition @"
using System; using System.Runtime.InteropServices; using System.Text;
public static class UE {
  [DllImport("userenv.dll", CharSet = CharSet.Unicode)]
  public static extern int CreateProfile(string sid, string name, StringBuilder path, uint len);
}
"@
$sb = New-Object System.Text.StringBuilder 260
$hr = [UE]::CreateProfile($sidSrc, 'umtsrc', $sb, 260)
if ($hr -ne 0) { throw "CreateProfile: $hr" }
$src = $sb.ToString()
Write-Host "Profilo di origine: $src ($sidSrc)"
New-Item -Force -ItemType File "$src\Desktop\documento profilo.txt" -Value 'profilo' | Out-Null
New-Item -Force -ItemType File "$src\AppData\Roaming\ProgrammaProva\impostazioni.ini" -Value 'x=1' | Out-Null
New-Item -Force -ItemType File "$src\AppData\Local\Temp\da-non-copiare.tmp" -Value 'tmp' | Out-Null
# segno nel registro dell'utente: dovrà ritrovarlo umtdst come proprio HKCU
& reg.exe load HKU\UmtSrc "$src\NTUSER.DAT" | Out-Null
& reg.exe add HKU\UmtSrc\Software\UMTProva /v Segno /d migrato-ok /f | Out-Null
[GC]::Collect(); & reg.exe unload HKU\UmtSrc | Out-Null

Passo 'Esportazione del profilo completo (C:\ letto come disco esterno)'
$pkg = Join-Path $env:RUNNER_TEMP 'pkg-profilo'
python -m umt esporta $pkg --da-disco C:\ --utente umtsrc --moduli profilo --tutto --password-env PW
if ($LASTEXITCODE) { throw 'esportazione non riuscita' }

Passo 'Importazione su questo PC'
python -m umt importa $pkg --password-env PW
if ($LASTEXITCODE) { throw 'importazione non riuscita' }
$dest = 'C:\Users\umtsrc.migrato'
if (-not (Test-Path "$dest\Desktop\documento profilo.txt")) { throw 'file del desktop mancante' }
if (-not (Test-Path "$dest\AppData\Roaming\ProgrammaProva\impostazioni.ini")) { throw 'AppData mancante' }
if (Test-Path "$dest\AppData\Local\Temp\da-non-copiare.tmp") { throw 'la cartella Temp non doveva essere copiata' }
if (-not (Test-Path "$dest\NTUSER.DAT")) { throw 'NTUSER.DAT mancante' }

Passo 'Associazione del profilo a umtdst (procedura Account e dominio)'
python tests\e2e\riassegna.py umtdst $sidSrc $dest
if ($LASTEXITCODE) { throw 'riassegnazione non riuscita' }

Passo 'Controlli'
$k = "HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\ProfileList\$sidDst"
$img = (Get-ItemProperty $k).ProfileImagePath
Write-Host "ProfileList[$sidDst] = $img"
if ($img -ne $dest) { throw "ProfileList punta a $img" }
$acl = (Get-Acl $dest).Access | Where-Object { $_.IdentityReference -like '*umtdst' }
if (-not $acl) { throw 'umtdst non ha permessi sulla cartella' }
& reg.exe load HKU\UmtProva "$dest\NTUSER.DAT" | Out-Null
try {
  $r = Get-Acl Registry::HKEY_USERS\UmtProva
  if (-not ($r.Access | Where-Object { $_.IdentityReference -like '*umtdst' })) { throw 'umtdst non ha permessi su NTUSER.DAT' }
} finally { [GC]::Collect(); & reg.exe unload HKU\UmtProva | Out-Null }

Passo 'Accesso reale come umtdst: Windows deve caricare il profilo migrato'
$cred = New-Object System.Management.Automation.PSCredential("$env:COMPUTERNAME\umtdst", $sec)
$out = 'C:\Users\Public\umt-prova.txt'
$cmd = "(Get-ItemProperty HKCU:\Software\UMTProva).Segno + '|' + (Get-ItemProperty 'HKCU:\Volatile Environment').USERPROFILE | Set-Content $out"
Start-Process -FilePath powershell.exe -ArgumentList '-NoProfile', '-Command', $cmd -Credential $cred -LoadUserProfile -Wait -WorkingDirectory C:\
$r = (Get-Content $out -Raw).Trim()
Write-Host "umtdst vede: $r"
if ($r -notlike 'migrato-ok|*') { throw "il registro migrato non è stato caricato ($r)" }
$prof = Get-CimInstance Win32_UserProfile | Where-Object SID -eq $sidDst
Write-Host "Win32_UserProfile: $($prof.LocalPath)"
if ($prof.LocalPath -ne $dest) { throw "profilo in uso: $($prof.LocalPath)" }
Write-Host "`nPROFILO COMPLETO: TUTTO OK"
