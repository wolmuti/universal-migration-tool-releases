"""Battute della voce (CoachD): (inizio e fine nella traccia voce/<lingua>.mp3, istante nel filmato, sottotitolo).
Sottotitolo None = continua quello precedente."""
PARLATO = {
 "it": [
  (0, 2.032, 1.0, "Dentro il tuo vecchio computer c'è un pezzo della tua vita."), (2.937, 4.505, 3.35, None),
  (5.77, 7.57, 5.6, "Le foto. I documenti. La posta."), (7.999, 8.928, 7.6, None), (9.601, 10.809, 8.8, "Anni di lavoro e di ricordi."), (11.297, 12.434, 10.1, None),
  (13.711, 15.557, 11.75, "Scegli cosa portare con te."), (16.335, 18.495, 13.75, "Lo raccogliamo in un unico pacchetto, che puoi cifrare con una password."), (18.983, 21.119, 16.0, None),
  (22.361, 23.963, 19.0, "E lo porti dove vuoi tu."), (24.741, 25.566, 20.8, "Windows. Mac. Linux."), (26.343, 26.936, 21.75, None), (27.713, 28.549, 22.5, None), (29.223, 30.546, 23.6, "In ogni direzione."),
  (31.812, 33.298, 25.75, "Sul nuovo computer, ogni cosa ritrova il suo posto."), (33.971, 34.877, 27.4, None), (35.55, 37.176, 28.4, None), (37.954, 40.369, 30.25, "Senza sovrascrivere nulla."),
  (41.611, 44.049, 33.3, ""), (44.827, 46.835, 35.9, "Versione beta: fai sempre un backup prima di usarla  ·  Licenza GPL v3"), (47.509, 50.434, 38.05, None)],
 "en": [
  (0, 1.73, 1.3, "Inside your old computer there's a piece of your life."), (2.299, 3.541, 3.4, None),
  (4.795, 5.724, 5.7, "Your photos. Your documents. Your mail."), (5.863, 6.873, 6.85, None), (7.07, 7.732, 8.05, None), (8.046, 9.137, 9.0, "Years of work and memories."), (9.706, 10.658, 10.25, None),
  (12.028, 13.746, 11.7, "Choose what to bring with you."), (14.42, 16.799, 13.5, "It all goes into a single package, that you can encrypt with a password."), (17.473, 20.201, 15.95, None),
  (21.455, 23.487, 18.9, "And you take it wherever you want."), (23.974, 24.822, 21.02, "Windows. Mac. Linux."), (25.054, 25.716, 21.95, None), (26.076, 26.877, 22.7, None), (27.306, 28.653, 23.7, "In every direction."),
  (30.023, 31.3, 25.9, "On your new computer, everything finds its place again."), (31.729, 34.133, 27.4, None), (34.492, 36.338, 30.15, "Without overwriting anything."),
  (37.848, 39.543, 33.9, ""), (39.705, 41.122, 35.9, "Beta version: always make a backup before using it  ·  GPL v3 license"), (41.795, 44.396, 37.9, None)]}


def sottotitoli(lingua):
    out = []
    for a, b, t, s in PARLATO[lingua]:
        fine = t + b - a + .3
        if s is None: out[-1][1] = fine
        else: out.append([t - .08, fine, s])
    for p, q in zip(out, out[1:]): p[1] = min(p[1], q[0])
    out[-1][1] = 41.0
    return [x for x in out if x[2]]
