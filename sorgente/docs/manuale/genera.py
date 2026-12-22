"""Crea i manuali PDF in italiano e inglese.
Uso: python docs/manuale/genera.py CARTELLA_SCHERMATE CARTELLA_USCITA
(le schermate si fanno con tools/schermate.py, una cartella it/ e una en/)"""
import sys
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer, Image,
                                PageBreak, Table, TableStyle, KeepTogether)

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from umt import __version__

F = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("S", F + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("SB", F + "DejaVuSans-Bold.ttf"))
BLU = colors.HexColor("#2457e6")
st = {
    "t": ParagraphStyle("t", fontName="SB", fontSize=24, leading=29, textColor=colors.HexColor("#1b2333")),
    "st": ParagraphStyle("st", fontName="S", fontSize=12.5, leading=17, textColor=colors.HexColor("#5b6578")),
    "h1": ParagraphStyle("h1", fontName="SB", fontSize=15.5, leading=20, spaceBefore=10, spaceAfter=6, textColor=BLU, keepWithNext=1),
    "h2": ParagraphStyle("h2", fontName="SB", fontSize=12, leading=16, spaceBefore=8, spaceAfter=3),
    "p": ParagraphStyle("p", fontName="S", fontSize=10.3, leading=14.6, spaceAfter=5),
    "li": ParagraphStyle("li", fontName="S", fontSize=10.3, leading=14.6, leftIndent=12, bulletIndent=2, spaceAfter=2),
    "cap": ParagraphStyle("cap", fontName="S", fontSize=8.6, leading=11, textColor=colors.HexColor("#5b6578"), spaceAfter=8),
    "box": ParagraphStyle("box", fontName="S", fontSize=9.8, leading=13.6),
}

# ---------------------------------------------------------------- testi
T = {
"it": dict(
 titolo="Universal Migration Tool", sotto="Manuale d'uso · versione {v} BETA",
 piede="Universal Migration Tool {v} BETA · wolmuti.com · pagina {p}",
 avviso="<b>Versione beta.</b> Il programma è gratuito e fornito «così com'è», senza garanzie. "
        "Prima di usarlo fai sempre un backup completo dei dati: wolmuti non risponde di perdite di dati, "
        "danni o interruzioni (vedi le Condizioni d'uso accettate al primo avvio). "
        "Gli eseguibili di questa beta <b>non sono ancora firmati digitalmente</b>: la firma per Windows e la "
        "firma con notarizzazione per macOS arriveranno con la versione definitiva.",
 sezioni=[
  ("1. A cosa serve", [
   "p:Universal Migration Tool trasferisce i dati di un utente dal computer vecchio a quello nuovo, tra "
   "Windows, macOS e Linux in tutte le direzioni: file personali, preferiti e profili dei browser, posta, "
   "sfondo e font, programmi (con installazione automatica sul nuovo PC) e le loro impostazioni.",
   "p:Su Windows può copiare anche l'<b>intero profilo utente</b> (la cartella C:\\Users\\nome con AppData, "
   "NTUSER.DAT e tutto il resto) e associarlo sul nuovo PC a un account locale, di dominio Active Directory "
   "o Entra ID, come fanno gli strumenti di «profile migration».",
   "p:Se il vecchio PC non si avvia più, puoi collegarne il disco al nuovo computer e prendere i dati da lì.",
   "p:I file originali non vengono mai modificati né sovrascritti: in caso di conflitto il file importato "
   "viene rinominato «(migrato)» e le configurazioni sostituite restano come copia .bak-umt-…"]),
  ("2. Download e avvio", [
   "p:Scarica il programma per il tuo sistema da <b>wolmuti.com</b> (pagina Universal Migration Tool). "
   "Non serve installarlo.",
   "li:<b>Windows</b>: estrai lo zip e avvia UniversalMigrationTool.exe. Se compare «Windows ha protetto il PC» "
   "(SmartScreen) scegli <i>Ulteriori informazioni › Esegui comunque</i>: succede perché la beta non è firmata. "
   "Per il profilo completo e il dominio avvialo come amministratore (tasto destro › Esegui come amministratore).",
   "li:<b>macOS</b>: estrai lo zip, sposta l'app in Applicazioni, poi tasto destro (o Ctrl+clic) › Apri › Apri. "
   "Se macOS lo blocca: Impostazioni di Sistema › Privacy e sicurezza › «Apri comunque». "
   "Per leggere tutte le cartelle concedi l'«Accesso completo al disco».",
   "li:<b>Linux</b>: rendi eseguibile il file (chmod +x UniversalMigrationTool) e avvialo.",
   "p:Al primo avvio vengono mostrate le Condizioni d'uso della beta: vanno lette e accettate (anche le "
   "clausole specifiche). Puoi rileggerle in qualunque momento dal menu «?».",
   "img:01_condizioni|Condizioni d'uso al primo avvio",
   "img:02_benvenuto|La schermata iniziale"]),
  ("3. Sul computer vecchio: raccogliere i dati", [
   "p:Scegli <b>① Questo è il computer VECCHIO</b>. Il programma analizza l'utente e mostra tutto quello che si "
   "può portare, già selezionato. Togli la spunta a ciò che non serve; nell'elenco «Programmi» scegli uno a "
   "uno quelli da reinstallare. Il campo di ricerca filtra l'elenco.",
   "img:03_scelta|Scelta di cosa trasferire",
   "p:«Intero profilo utente Windows» è spento in partenza: accendilo solo se il nuovo PC è Windows e vuoi "
   "portare tutto (AppData compresa). Le cartelle temporanee e le cache non vengono copiate.",
   "p:Poi scegli dove salvare il pacchetto (disco esterno o cartella di rete) e, consigliato, una password: il "
   "pacchetto viene cifrato con AES-256. <b>Senza la password non si può aprire</b>: non c'è modo di recuperarla.",
   "img:04_destinazione|Destinazione e password",
   "p:Prima di partire viene mostrata l'anteprima di cosa verrà copiato e dello spazio necessario.",
   "img:05_anteprima_export|Anteprima della raccolta",
   "p:Se un file non si può copiare (in uso, permessi, disco danneggiato) il programma chiede cosa fare: "
   "<i>Riprova</i>, <i>Ignora</i>, <i>Ignora tutti</i> oppure <i>Annulla</i>. Alla fine trovi il riepilogo e "
   "l'elenco dei file saltati.",
   "img:06_errore_copia|Un file non copiabile: decidi tu"]),
  ("4. Il vecchio PC non si avvia più: dati dal disco", [
   "p:Togli il disco dal vecchio computer e collegalo al nuovo (box USB o adattatore SATA/NVMe), oppure "
   "avvia il vecchio PC da una chiavetta Linux. Poi scegli <b>③ Il vecchio PC non si avvia più</b> e indica "
   "il disco (o direttamente la cartella dell'utente). Il programma riconosce dischi Windows, macOS e Linux, "
   "elenca gli utenti e legge il registro di Windows direttamente dai file (programmi installati, cartelle "
   "spostate, sfondo, sessioni PuTTY, SID del profilo).",
   "p:Se il disco è collegato al computer di destinazione, alla fine puoi premere <b>Importa subito su questo "
   "computer</b> senza passare da un altro disco.",
   "p:Dischi cifrati con BitLocker o FileVault vanno prima sbloccati con la chiave di ripristino. "
   "Con dischi danneggiati conviene prima fare una copia con uno strumento di recupero."]),
  ("5. Sul computer nuovo: importare", [
   "p:Collega il disco con il pacchetto, avvia il programma e scegli <b>② Questo è il computer NUOVO</b>. "
   "Seleziona il pacchetto e inserisci la password.",
   "img:11_pacchetto|Scelta del pacchetto",
   "p:Puoi ancora scegliere cosa importare. Le cartelle vengono adattate al nuovo sistema (Desktop ↔ Scrivania, "
   "nomi di file non validi corretti, collegamenti convertiti) e, per i programmi, viene proposto l'equivalente "
   "del nuovo sistema e installato con winget, Homebrew o Flatpak.",
   "img:12_scelta_import|Cosa importare",
   "img:13_anteprima_import|Anteprima dell'importazione",
   "img:14_fine_import|Fine: riepilogo e cose da completare a mano"]),
  ("6. Profilo completo, account e dominio (Windows)", [
   "p:Dopo aver importato un profilo completo, premi <b>Associa il profilo a un account…</b> (oppure usa "
   "<b>④ Account e dominio di questo PC</b>). Il profilo copiato compare in cima all'elenco, già selezionato. "
   "Scegli cosa fare:",
   "li:assegnarlo a un account di dominio Active Directory o Entra ID, unendo il PC al dominio se serve "
   "(basta indicare il nome del dominio: il resto lo trova il programma);",
   "li:assegnarlo a un nuovo account locale;",
   "li:assegnarlo a un account già presente su questo PC.",
   "img:09_dominio|Account e dominio",
   "p:Il programma aggiorna i permessi della cartella e del registro dell'utente (NTUSER.DAT, UsrClass.dat) e "
   "la voce ProfileList di Windows, dopo aver salvato una copia di sicurezza e, se lo vuoi, un punto di "
   "ripristino. Prima viene mostrato il piano completo delle operazioni.",
   "img:10_dominio_anteprima|Il piano prima di eseguire",
   "p:Serve essere amministratori. L'utente di destinazione non deve essere connesso. Dopo l'operazione riavvia "
   "il PC e accedi con il nuovo account: troverai desktop, documenti e programmi come prima. "
   "Consiglio: prova prima su una macchina di test o una VM."]),
  ("7. Riga di comando", [
   "p:Per i tecnici e gli script: <b>UniversalMigrationTool scansiona</b>, <b>esporta CARTELLA</b> "
   "(opzioni --moduli cartelle,browser,…  --tutto  --password-env VARIABILE  --da-disco PERCORSO --utente NOME) "
   "e <b>importa PACCHETTO</b> (--password-env, --sottocartella). La password si passa solo tramite una "
   "variabile d'ambiente, mai sulla riga di comando."]),
  ("8. Assistenza, feedback e statistiche", [
   "p:Il pulsante <b>Assistenza e feedback</b> (e il menu «?») invia una segnalazione, un'idea o un problema a "
   "support@wolmuti.com, se vuoi con il registro tecnico allegato. Senza connessione puoi salvarla come file "
   "o inviarla con il tuo programma di posta.",
   "img:08_feedback|Assistenza e feedback",
   "p:Il programma invia a wolmuti.com solo dati anonimi: l'installazione (versione, sistema, lingua, paese) e, "
   "se lo consenti, un segnale giornaliero d'uso. Non vengono mai inviati nomi, file o contenuti. Puoi "
   "disattivare tutto dal menu «?». All'avvio controlla anche se c'è una nuova versione.",
   "p:Problemi frequenti: <b>file in uso</b> → chiudi il programma che lo usa e premi Riprova; "
   "<b>Firefox/Thunderbird</b> → chiudili prima di raccogliere i dati; <b>password del pacchetto dimenticata</b> → "
   "non è recuperabile, rifai la raccolta; <b>password dei browser Chrome/Edge</b> → sono cifrate dal sistema: "
   "esportale dal browser e reimportale."]),
 ]),
"en": dict(
 titolo="Universal Migration Tool", sotto="User guide · version {v} BETA",
 piede="Universal Migration Tool {v} BETA · wolmuti.com · page {p}",
 avviso="<b>Beta version.</b> The program is free and provided “as is”, without warranty. "
        "Always make a full backup before using it: wolmuti is not liable for data loss, damage or downtime "
        "(see the Terms of use accepted at first start). "
        "The executables of this beta are <b>not yet digitally signed</b>: Windows code signing and macOS "
        "signing with notarization will come with the final release.",
 sezioni=[
  ("1. What it does", [
   "p:Universal Migration Tool moves a user's data from the old computer to the new one, between Windows, "
   "macOS and Linux in every direction: personal files, browser bookmarks and profiles, email, wallpaper and "
   "fonts, programs (installed automatically on the new PC) and their settings.",
   "p:On Windows it can also copy the <b>whole user profile</b> (the C:\\Users\\name folder with AppData, "
   "NTUSER.DAT and everything else) and assign it on the new PC to a local, Active Directory or Entra ID "
   "account, like “profile migration” tools do.",
   "p:If the old PC no longer starts, connect its disk to the new computer and take the data from there.",
   "p:Original files are never changed or overwritten: on a conflict the imported file is renamed "
   "“(migrated)” and replaced settings are kept as a .bak-umt-… copy."]),
  ("2. Download and start", [
   "p:Download the program for your system from <b>wolmuti.com</b> (Universal Migration Tool page). "
   "No installation is needed.",
   "li:<b>Windows</b>: extract the zip and run UniversalMigrationTool.exe. If “Windows protected your PC” "
   "(SmartScreen) appears, choose <i>More info › Run anyway</i>: it happens because the beta is unsigned. "
   "For the whole profile and domain features run it as administrator (right click › Run as administrator).",
   "li:<b>macOS</b>: extract the zip, move the app to Applications, then right click (or Ctrl+click) › Open › Open. "
   "If macOS blocks it: System Settings › Privacy &amp; Security › “Open Anyway”. "
   "Grant “Full Disk Access” so it can read every folder.",
   "li:<b>Linux</b>: make the file executable (chmod +x UniversalMigrationTool) and run it.",
   "p:At first start the beta Terms of use are shown: read and accept them (including the specific clauses). "
   "You can read them again at any time from the “?” menu.",
   "img:01_condizioni|Terms of use at first start",
   "img:02_benvenuto|The start screen"]),
  ("3. On the old computer: collect the data", [
   "p:Choose <b>① This is the OLD computer</b>. The program scans the user and shows everything that can be "
   "moved, already selected. Untick what you don't need; under “Programs” pick the ones to reinstall one by "
   "one. The search box filters the list.",
   "img:03_scelta|Choosing what to transfer",
   "p:“Whole Windows user profile” is off by default: turn it on only if the new PC runs Windows and you want "
   "to bring everything (AppData included). Temporary folders and caches are not copied.",
   "p:Then choose where to save the package (external disk or network folder) and, recommended, a password: "
   "the package is encrypted with AES-256. <b>It cannot be opened without the password</b>, which cannot be "
   "recovered.",
   "img:04_destinazione|Destination and password",
   "p:Before starting you see a preview of what will be copied and the space needed.",
   "img:05_anteprima_export|Collection preview",
   "p:If a file cannot be copied (in use, permissions, damaged disk) the program asks what to do: "
   "<i>Retry</i>, <i>Ignore</i>, <i>Ignore all</i> or <i>Cancel</i>. At the end you get a summary and the list "
   "of skipped files.",
   "img:06_errore_copia|A file that can't be copied: you decide"]),
  ("4. The old PC won't start: data from its disk", [
   "p:Remove the disk from the old computer and connect it to the new one (USB enclosure or SATA/NVMe "
   "adapter), or boot the old PC from a Linux USB stick. Then choose <b>③ The old PC no longer starts</b> and "
   "select the disk (or the user folder directly). Windows, macOS and Linux disks are recognised, users are "
   "listed and the Windows registry is read straight from the files (installed programs, redirected folders, "
   "wallpaper, PuTTY sessions, profile SID).",
   "p:If the disk is connected to the destination computer, at the end you can press <b>Import now on this "
   "computer</b> without going through another disk.",
   "p:BitLocker or FileVault disks must be unlocked first with the recovery key. With damaged disks, make an "
   "image with a recovery tool first."]),
  ("5. On the new computer: import", [
   "p:Connect the disk with the package, start the program and choose <b>② This is the NEW computer</b>. "
   "Select the package and enter the password.",
   "img:11_pacchetto|Choosing the package",
   "p:You can still choose what to import. Folders are adapted to the new system (Desktop names, invalid file "
   "names fixed, shortcuts converted) and for programs the equivalent for the new system is proposed and "
   "installed with winget, Homebrew or Flatpak.",
   "img:12_scelta_import|What to import",
   "img:13_anteprima_import|Import preview",
   "img:14_fine_import|Done: summary and things to finish by hand"]),
  ("6. Whole profile, accounts and domain (Windows)", [
   "p:After importing a whole profile press <b>Associate the profile with an account…</b> (or use "
   "<b>④ Accounts and domain of this PC</b>). The copied profile is at the top of the list, already selected. "
   "Choose what to do:",
   "li:assign it to an Active Directory or Entra ID account, joining the PC to the domain if needed "
   "(just enter the domain name: the program finds the rest);",
   "li:assign it to a new local account;",
   "li:assign it to an account that already exists on this PC.",
   "img:09_dominio|Account and domain",
   "p:The program updates the permissions of the folder and of the user's registry (NTUSER.DAT, UsrClass.dat) "
   "and Windows' ProfileList entry, after saving a backup and, if you want, a restore point. The full plan "
   "of operations is shown first.",
   "img:10_dominio_anteprima|The plan before running",
   "p:Administrator rights are needed and the destination user must not be signed in. Afterwards restart the PC "
   "and sign in with the new account: desktop, documents and programs are as before. Tip: try it first on a "
   "test machine or VM."]),
  ("7. Command line", [
   "p:For technicians and scripts: <b>UniversalMigrationTool scansiona</b> (scan), <b>esporta FOLDER</b> "
   "(export; options --moduli cartelle,browser,…  --tutto  --password-env VARIABLE  --da-disco PATH --utente NAME) "
   "and <b>importa PACKAGE</b> (import; --password-env, --sottocartella). The password is passed only through "
   "an environment variable, never on the command line."]),
  ("8. Support, feedback and statistics", [
   "p:The <b>Support &amp; feedback</b> button (and the “?” menu) sends a report, an idea or a problem to "
   "support@wolmuti.com, optionally with the technical log. Offline you can save it as a file or send it with "
   "your email program.",
   "img:08_feedback|Support and feedback",
   "p:The program sends wolmuti.com anonymous data only: the installation (version, system, language, country) "
   "and, if you allow it, a daily usage signal. Names, files or contents are never sent. You can turn it all "
   "off from the “?” menu. At start it also checks for a new version.",
   "p:Common problems: <b>file in use</b> → close the program using it and press Retry; "
   "<b>Firefox/Thunderbird</b> → close them before collecting; <b>forgotten package password</b> → cannot be "
   "recovered, collect again; <b>Chrome/Edge passwords</b> → they are encrypted by the system: export them "
   "from the browser and import them again."]),
 ]),
}


def crea(lingua, schermate: Path, uscita: Path):
    t = T[lingua]
    v = __version__
    def piede(c, doc):
        c.saveState(); c.setFont("S", 8); c.setFillColor(colors.HexColor("#8a93a5"))
        c.drawCentredString(A4[0] / 2, 12 * mm, t["piede"].format(v=v, p=doc.page)); c.restoreState()
    doc = BaseDocTemplate(str(uscita), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                          topMargin=18 * mm, bottomMargin=20 * mm, title=f"{t['titolo']} – {t['sotto'].format(v=v)}",
                          author="wolmuti")
    doc.addPageTemplates([PageTemplate(frames=[Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height)],
                                       onPage=piede)])
    s = [Spacer(1, 30 * mm), Paragraph(t["titolo"], st["t"]), Spacer(1, 3 * mm),
         Paragraph(t["sotto"].format(v=v), st["st"]), Spacer(1, 10 * mm)]
    box = Table([[Paragraph(t["avviso"], st["box"])]], colWidths=[doc.width])
    box.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fff4e0")),
                             ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#e0a040")),
                             ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                             ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    s += [box, Spacer(1, 8 * mm)]
    img0 = schermate / "02_benvenuto.png"
    s.append(Image(str(img0), width=doc.width, height=doc.width * 720 / 940))
    s.append(PageBreak())
    for titolo, righe in t["sezioni"]:
        s.append(Paragraph(titolo, st["h1"]))
        for r in righe:
            tipo, testo = r.split(":", 1)
            if tipo == "p":
                s.append(Paragraph(testo, st["p"]))
            elif tipo == "li":
                s.append(Paragraph(testo, st["li"], bulletText="•"))
            elif tipo == "img":
                nome, cap = testo.split("|")
                f = schermate / f"{nome}.png"
                if not f.exists():
                    continue
                from PIL import Image as PI
                w, h = PI.open(f).size
                lw = min(doc.width * 0.82, w * 0.55)
                s.append(KeepTogether([Spacer(1, 2 * mm), Image(str(f), width=lw, height=lw * h / w),
                                       Paragraph(cap, st["cap"])]))
    doc.build(s)


if __name__ == "__main__":
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    v = __version__
    crea("it", src / "it", out / f"UniversalMigrationTool_{v}_Manuale_IT.pdf")
    crea("en", src / "en", out / f"UniversalMigrationTool_{v}_Manual_EN.pdf")
    print("ok")
