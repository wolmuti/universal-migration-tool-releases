"""Battute della voce (CoachD): (inizio e fine nella traccia voce/<lingua>.mp3, istante nel filmato, sottotitolo).
Sottotitolo None = continua quello precedente."""
PARLATO = {
 "it": [
  (.16, 1.76, 1.2, "Dentro il tuo vecchio computer c'è un pezzo della tua vita."), (2.17, 3.58, 3.15, None),
  (4.12, 4.8, 5.7, "Le foto. I documenti. La posta."), (5.17, 5.9, 6.75, None), (6.27, 6.87, 7.85, None), (7.31, 8.37, 8.8, "Anni di lavoro e di ricordi."), (8.68, 9.57, 10.15, None),
  (10.02, 11.38, 11.85, "Scegli cosa portare con te."), (11.67, 13.36, 13.7, "Lo raccogliamo in un unico pacchetto, che puoi cifrare con una password."), (13.55, 15.1, 15.95, None),
  (15.4, 16.89, 19.1, "E lo porti dove vuoi tu."), (17.12, 17.72, 20.78, "Windows. Mac. Linux."), (17.79, 18.27, 21.75, None), (18.34, 19.08, 22.5, None), (19.15, 20.28, 23.5, "In ogni direzione."),
  (20.55, 21.61, 25.9, "Sul nuovo computer, ogni cosa ritrova il suo posto."), (21.78, 23.42, 27.3, None), (23.65, 25.07, 30.1, "Senza sovrascrivere nulla."),
  (25.38, 27.08, 33.9, ""), (27.22, 28.77, 35.95, "Versione beta: fai sempre un backup prima di usarla  ·  Licenza GPL v3"), (29.03, 30.97, 38.1, None)],
 "en": [
  (.1, 1.68, 1.3, "Inside your old computer there's a piece of your life."), (2.02, 3.35, 3.2, None),
  (3.86, 4.91, 5.65, "Your photos. Your documents. Your mail."), (5.13, 6.16, 6.8, None), (6.2, 7.0, 7.95, None), (7.29, 8.38, 8.95, "Years of work and memories."), (8.46, 9.35, 10.25, None),
  (9.82, 11.12, 11.85, "Choose what to bring with you."), (11.24, 13.0, 13.6, "It all goes into a single package, that you can encrypt with a password."), (13.03, 14.62, 15.75, None),
  (14.9, 16.78, 18.85, "And you take it wherever you want."), (17.03, 17.74, 20.8, "Windows. Mac. Linux."), (17.78, 18.3, 21.77, None), (18.35, 18.96, 22.5, None), (19.02, 20.25, 23.5, "In every direction."),
  (20.62, 21.75, 25.9, "On your new computer, everything finds its place again."), (21.82, 23.55, 27.3, None), (23.64, 25.15, 30.1, "Without overwriting anything."),
  (25.55, 27.42, 33.9, ""), (27.57, 29.07, 36.0, "Beta version: always make a backup before using it  ·  GPL v3 license"), (29.19, 31.12, 38.1, None)]}


def sottotitoli(lingua):
    out = []
    for a, b, t, s in PARLATO[lingua]:
        fine = t + b - a + .3
        if s is None: out[-1][1] = fine
        else: out.append([t - .08, fine, s])
    for p, q in zip(out, out[1:]): p[1] = min(p[1], q[0])
    out[-1][1] = 41.0
    return [x for x in out if x[2]]
