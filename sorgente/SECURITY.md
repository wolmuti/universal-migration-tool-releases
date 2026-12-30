# Sicurezza / Security

## Segnalare una vulnerabilità

Se trovi un problema di sicurezza in Wolmuti Migration Tool **non aprire una segnalazione pubblica**.
Scrivi a **support@wolmuti.com** con oggetto «Sicurezza – Wolmuti Migration Tool», indicando versione,
sistema operativo e come riprodurre il problema. Rispondiamo appena possibile e ti diciamo che cosa
faremo. Con un problema grave sospendiamo il download finché non è corretto e, se è sfruttato
attivamente, lo segnaliamo come previsto dal Cyber Resilience Act.

## Reporting a vulnerability

Please do **not** open a public issue. Email **support@wolmuti.com** with the subject
"Security – Wolmuti Migration Tool", the version, the operating system and the steps to reproduce.

## Versioni coperte / Supported versions

Si corregge l'ultima versione pubblicata su wolmuti.com. / Fixes go into the latest release on wolmuti.com.

## Controlli automatici / Automated checks

A ogni compilazione: test, ricerca di vulnerabilità nei componenti (pip-audit), analisi del codice
(bandit), ricerca di password o chiavi dimenticate (gitleaks) e controllo antivirus (ClamAV) dei file
da pubblicare. I componenti si ricontrollano ogni settimana.
