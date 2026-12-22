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
& reg.exe unload HKU\UmtSrc | Out-Null
if ($LASTEXITCODE) { throw 'reg unload non riuscito (origine)' }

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
# controllo in un processo separato: i suoi handle si chiudono all'uscita e il registro si può scaricare
$acl = powershell.exe -NoProfile -Command "(Get-Acl Registry::HKEY_USERS\UmtProva).Access | % { `$_.IdentityReference.Value }"
& reg.exe unload HKU\UmtProva | Out-Null
if ($LASTEXITCODE) { throw 'reg unload non riuscito' }
if (-not ($acl -like '*umtdst')) { throw "umtdst non ha permessi su NTUSER.DAT: $acl" }
if (-not (Test-Path "HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\ProfileList\$sidSrc")) { throw 'la voce del profilo originale di umtsrc è stata tolta' }

Passo 'Accesso reale come umtdst: Windows deve caricare il profilo migrato'
$cred = New-Object System.Management.Automation.PSCredential("$env:COMPUTERNAME\umtdst", $sec)
# LogonUser + LoadUserProfile: è quello che fa Windows all'accesso dell'utente
Add-Type -TypeDefinition @"
using System; using System.Runtime.InteropServices;
public static class Accesso {
  [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
  public struct PROFILEINFO { public int dwSize; public int dwFlags; public string lpUserName; public string lpProfilePath;
    public string lpDefaultPath; public string lpServerName; public string lpPolicyPath; public IntPtr hProfile; }
  [DllImport("advapi32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
  public static extern bool LogonUser(string u, string d, string p, int type, int prov, out IntPtr tok);
  [DllImport("userenv.dll", SetLastError = true, CharSet = CharSet.Unicode)]
  public static extern bool LoadUserProfile(IntPtr tok, ref PROFILEINFO pi);
  [DllImport("userenv.dll", SetLastError = true)]
  public static extern bool UnloadUserProfile(IntPtr tok, IntPtr prof);
}
"@
$tok = [IntPtr]::Zero
if (-not [Accesso]::LogonUser('umtdst', '.', $pw, 2, 0, [ref]$tok)) { throw "LogonUser: $([Runtime.InteropServices.Marshal]::GetLastWin32Error())" }
$pi = New-Object Accesso+PROFILEINFO
$pi.dwSize = [Runtime.InteropServices.Marshal]::SizeOf($pi); $pi.dwFlags = 1; $pi.lpUserName = 'umtdst'
if (-not [Accesso]::LoadUserProfile($tok, [ref]$pi)) { throw "LoadUserProfile: $([Runtime.InteropServices.Marshal]::GetLastWin32Error())" }
try {
  $segno = (Get-ItemProperty "Registry::HKEY_USERS\$sidDst\Software\UMTProva" -ErrorAction SilentlyContinue).Segno
  $prof = Get-CimInstance Win32_UserProfile | Where-Object SID -eq $sidDst
  Write-Host "Registro caricato per umtdst: Segno=$segno · profilo in uso: $($prof.LocalPath) · caricato=$($prof.Loaded)"
} finally { [void][Accesso]::UnloadUserProfile($tok, $pi.hProfile) }
if ($segno -ne 'migrato-ok') {
  Get-WinEvent -LogName Application -MaxEvents 30 | Where-Object ProviderName -like '*User Profile*' | Select-Object -First 4 | Format-List Id, Message
  Write-Host '--- diagnostica ---'
  & icacls.exe $dest
  & icacls.exe "$dest\NTUSER.DAT"
  & icacls.exe "$dest\AppData\Local\Microsoft\Windows\UsrClass.dat"
  Get-ChildItem -Force $dest | Format-Table Name, Attributes, Length
  Get-ItemProperty "HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\ProfileList\$sidDst" | Format-List
  $o = 'C:\Users\Public\umt-leggi.txt'
  $c = "try { [IO.File]::Open('$dest\NTUSER.DAT','Open','ReadWrite','None').Close(); 'apertura NTUSER.DAT come umtdst: ok' } catch { 'apertura NTUSER.DAT come umtdst: ' + `$_.Exception.Message } | Set-Content $o"
  Start-Process powershell.exe -ArgumentList '-NoProfile', '-Command', $c -Credential $cred -Wait -WorkingDirectory C:\
  Get-Content $o
  & reg.exe load HKU\Diag "$dest\NTUSER.DAT"
  powershell.exe -NoProfile -Command "(Get-Acl Registry::HKEY_USERS\Diag).Sddl; (Get-Acl Registry::HKEY_USERS\Diag).Owner"
  & reg.exe unload HKU\Diag
  throw 'il registro migrato non è stato caricato'
}
if ($prof.LocalPath -ne $dest) { throw "profilo in uso: $($prof.LocalPath)" }
Write-Host "`nPROFILO COMPLETO: TUTTO OK"
