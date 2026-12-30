"""Filmato promozionale: le sei inquadrature in Blender (modulo Python `bpy`, Cycles).
Uso: python film.py --scena 1..6 --tex CARTELLA --out CARTELLA [--da F --a F --passo N --res 1600x670 --campioni 12] [--blend FILE] [--lingua it|en]
I fotogrammi sono numerati da 0 dentro ogni scena, 24 al secondo."""
import argparse, math, os, random
import bpy
from mathutils import Euler, Matrix, Vector

A = argparse.ArgumentParser()
A.add_argument("--scena", type=int, required=True); A.add_argument("--tex", required=True); A.add_argument("--out", required=True)
A.add_argument("--da", type=int, default=0); A.add_argument("--a", type=int, default=-1); A.add_argument("--passo", type=int, default=1)
A.add_argument("--res", default="1600x670"); A.add_argument("--campioni", type=int, default=12); A.add_argument("--blend"); A.add_argument("--lingua", default="it")
A = A.parse_args()
FPS = 24
DURATE = {1: 5.5, 2: 6.0, 3: 7.5, 4: 6.5, 5: 7.5, 6: 8.5}
DUR = DURATE[A.scena]; N = round(DUR * FPS)
BLU, GIALLO = (.028, .105, .82), (.92, .58, .06)
R = random.Random(A.scena * 7)

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"

# ---------------------------------------------------------------- strumenti
def fluido(x): x = min(max(x, 0), 1); return x * x * x * (x * (6 * x - 15) + 10)
def esce(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def entra(x): x = min(max(x, 0), 1); return x ** 3
def molla(x):
    x = min(max(x, 0), 1); return 1 + 2.4 * (x - 1) ** 3 + 1.4 * (x - 1) ** 2
def tra(t, a, b): return (t - a) / (b - a)
def mix(a, b, x): return Vector(a).lerp(Vector(b), x)

def mat(nome, colore=(.8, .8, .8), ruvido=.5, metallo=0., luce=None, forza=0., vernice=0., vetro=0., immagine=None, sup=None, monitor=False):
    m = bpy.data.materials.new(nome); m.use_nodes = True
    n = m.node_tree.nodes; b = n["Principled BSDF"]; col = lambda c: (*c, 1)
    b.inputs["Base Color"].default_value = col(colore); b.inputs["Roughness"].default_value = ruvido
    b.inputs["Metallic"].default_value = metallo; b.inputs["Coat Weight"].default_value = vernice
    b.inputs["Transmission Weight"].default_value = vetro
    if luce: b.inputs["Emission Color"].default_value = col(luce)
    b.inputs["Emission Strength"].default_value = forza
    if immagine:
        i = n.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(os.path.join(os.path.abspath(A.tex), immagine), check_existing=True)
        if not monitor: m.node_tree.links.new(i.outputs[0], b.inputs["Base Color"])
        if forza: m.node_tree.links.new(i.outputs[0], b.inputs["Emission Color"])
    if sup == "legno":
        w = n.new("ShaderNodeTexNoise"); w.inputs["Scale"].default_value = 3; w.inputs["Detail"].default_value = 8
        c = n.new("ShaderNodeTexCoord"); p = n.new("ShaderNodeMapping"); p.inputs["Scale"].default_value = (.35, 7, 7)
        r = n.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position = .3; r.color_ramp.elements[1].position = .72
        r.color_ramp.elements[0].color = col(tuple(v * .45 for v in colore)); r.color_ramp.elements[1].color = col(colore)
        L = m.node_tree.links.new
        L(c.outputs["Object"], p.inputs[0]); L(p.outputs[0], w.inputs["Vector"]); L(w.outputs[0], r.inputs[0]); L(r.outputs[0], b.inputs["Base Color"])
    return m

def metti(o, padre=None, m=None):
    S.collection.objects.link(o)
    if padre: o.parent = padre
    if m: o.data.materials.append(m)
    return o

def mesh(nome, v, f, m=None, padre=None, smusso=0., seg=3, liscio=False):
    d = bpy.data.meshes.new(nome); d.from_pydata(v, [], f); d.update()
    o = metti(bpy.data.objects.new(nome, d), padre, m)
    if smusso:
        k = o.modifiers.new("smusso", "BEVEL"); k.width = smusso; k.segments = seg; k.limit_method = "ANGLE"
    if smusso or liscio:
        for p in d.polygons: p.use_smooth = True
        if smusso: k.harden_normals = True
    return o

def scatola(dim, pos=(0, 0, 0), m=None, padre=None, smusso=.02, seg=3, nome="scatola", stringi=1.):
    x, y, z = (q / 2 for q in dim); s = stringi  # stringi: il lato dietro (+y) più piccolo
    v = [(-x, -y, -z), (x, -y, -z), (x * s, y, -z * s), (-x * s, y, -z * s), (-x, -y, z), (x, -y, z), (x * s, y, z * s), (-x * s, y, z * s)]
    o = mesh(nome, v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, padre, smusso, seg)
    o.location = pos; return o

def piano(w, h, pos, m, padre=None, curva=0., nome="piano"):
    """Rettangolo verticale rivolto verso -y, con coordinate d'immagine."""
    k = 12 if curva else 1; v, f, uv = [], [], []
    for j in range(k + 1):
        for i in range(k + 1):
            a, b = i / k - .5, j / k - .5
            v.append((a * w, curva * 4 * (a * a + b * b) , b * h)); uv.append((a + .5, b + .5))
    for j in range(k):
        for i in range(k): q = j * (k + 1) + i; f.append((q, q + 1, q + k + 2, q + k + 1))
    o = mesh(nome, v, f, m, padre, liscio=bool(curva)); u = o.data.uv_layers.new()
    for l in o.data.loops: u.data[l.index].uv = uv[l.vertex_index]
    o.location = pos; return o

def sagoma(punti, sp, m, padre=None, smusso=.01, pos=(0, 0, 0), nome="sagoma"):
    """Poligono sul piano xz estruso lungo y."""
    n = len(punti)
    v = [(x, -sp / 2, z) for x, z in punti] + [(x, sp / 2, z) for x, z in punti]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i + n, (i + 1) % n + n, (i + 1) % n, i) for i in range(n)]
    o = mesh(nome, v, f, m, padre, smusso, 2); o.location = pos; return o

def tubo(punti, r, m, padre=None, chiuso=False, nome="tubo"):
    c = bpy.data.curves.new(nome, "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 4; c.use_fill_caps = True
    s = c.splines.new("POLY"); s.points.add(len(punti) - 1); s.use_cyclic_u = chiuso; s.use_smooth = True
    for p, q in zip(s.points, punti): p.co = (*q, 1)
    return metti(bpy.data.objects.new(nome, c), padre, m)

def cilindro(r, h, pos, m, padre=None, asse="z", n=48, smusso=0., r2=None):
    r2 = r if r2 is None else r2; v = []
    for z, rr in ((-h / 2, r), (h / 2, r2)):
        for i in range(n):
            a = i / n * math.tau; p = (rr * math.cos(a), rr * math.sin(a), z)
            v.append(p if asse == "z" else (p[0], p[2], p[1]) if asse == "y" else (p[2], p[0], p[1]))
    f = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)] + [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    o = mesh("cilindro", v, f, m, padre, smusso, 3)
    if not smusso:
        for p in list(o.data.polygons)[:n]: p.use_smooth = True
    o.location = pos; return o

def sfera(r, pos, m, padre=None, scala=(1, 1, 1), n=24):
    v, f = [], []
    for j in range(n // 2 + 1):
        for i in range(n):
            a, b = i / n * math.tau, j / (n // 2) * math.pi
            v.append((r * math.cos(a) * math.sin(b) * scala[0], r * math.sin(a) * math.sin(b) * scala[1], r * math.cos(b) * scala[2]))
    for j in range(n // 2):
        for i in range(n): f.append((j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n))
    o = mesh("sfera", v, f, m, padre, liscio=True); o.location = pos; return o

_font = {}
def testo(s, dim, pos, m, peso="Bold", padre=None, sp=0., smusso=0., allinea="CENTER"):
    if peso not in _font: _font[peso] = bpy.data.fonts.load(f"/usr/share/fonts/opentype/inter/Inter-{peso}.otf")
    c = bpy.data.curves.new("testo", "FONT"); c.body = s; c.size = dim; c.font = _font[peso]
    c.align_x = allinea; c.align_y = "CENTER"; c.extrude = sp; c.bevel_depth = smusso; c.bevel_resolution = 2
    o = metti(bpy.data.objects.new("testo " + s[:12], c), padre, m); o.location = pos; o.rotation_euler = (math.pi / 2, 0, 0); return o

def vuoto(pos=(0, 0, 0), padre=None):
    o = metti(bpy.data.objects.new("gruppo", None), padre); o.location = pos; return o

def luce(tipo, pos, verso, forza, colore=(1, 1, 1), dim=1., dim2=None, cono=60):
    l = bpy.data.lights.new("luce", tipo); l.energy = forza; l.color = colore
    if tipo == "AREA":
        l.size = dim
        if dim2: l.shape = "RECTANGLE"; l.size_y = dim2
    elif tipo == "SUN": l.angle = dim
    else: l.shadow_soft_size = dim
    if tipo == "SPOT": l.spot_size = math.radians(cono); l.spot_blend = .8
    o = metti(bpy.data.objects.new("luce", l)); o.location = pos
    o.rotation_euler = (Vector(verso) - Vector(pos)).to_track_quat("-Z", "Y").to_euler(); return o

def mondo(colore, forza):
    w = bpy.data.worlds.new("mondo"); w.use_nodes = True; S.world = w
    b = w.node_tree.nodes["Background"]; b.inputs[0].default_value = (*colore, 1); b.inputs[1].default_value = forza

ANIM = []   # (oggetto, funzione(t) -> (pos, rot, scala)), None = invariato
def anima(o, fn): ANIM.append((o, fn))
VALORI = []  # (socket o proprietà, nome, funzione(t))
def valore(blocco, nome, fn): VALORI.append((blocco, nome, fn))
def emissione(m): return m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]

def camera(chiavi, lente=40, diaframma=2.0, mano=1.):
    """chiavi: (t, occhio, bersaglio, fuoco o None)"""
    c = bpy.data.cameras.new("camera"); c.lens = lente; c.dof.use_dof = True; c.dof.aperture_fstop = diaframma
    o = metti(bpy.data.objects.new("camera", c)); S.camera = o; c.clip_end = 500
    def stato(t):
        for a, b in zip(chiavi, chiavi[1:]):
            if t <= b[0] or b is chiavi[-1]:
                x = fluido(tra(t, a[0], b[0])) if len(chiavi) > 2 else .5 * tra(t, a[0], b[0]) + .5 * fluido(tra(t, a[0], b[0]))
                occ, ber = mix(a[1], b[1], x), mix(a[2], b[2], x)
                fa = a[3] or (Vector(a[1]) - Vector(a[2])).length; fb = b[3] or (Vector(b[1]) - Vector(b[2])).length
                d = (occ - ber).length * .0035 * mano
                ber = ber + Vector((math.sin(t * 1.1) + .5 * math.sin(t * 2.3 + 1), 0, math.sin(t * .9 + 2) + .4 * math.sin(t * 2.7))) * d
                return occ, ber, fa + (fb - fa) * x
    def posa(t):
        occ, ber, _ = stato(t); return occ, (ber - occ).to_track_quat("-Z", "Y").to_euler(), None
    anima(o, posa); valore(c.dof, "focus_distance", lambda t: stato(t)[2]); return o

# ---------------------------------------------------------------- oggetti: i "ricordi"
MAT = {}
def materiali_ricordi(luminosi=.0):
    e = dict(forza=luminosi)
    MAT.update(bianco=mat("bianco", (.86, .87, .9), .35, luce=(.8, .87, 1), **e), blu=mat("blu", BLU, .28, vernice=.5, luce=BLU, forza=luminosi * 2),
               giallo=mat("giallo", GIALLO, .3, vernice=.5, luce=GIALLO, forza=luminosi * 1.5), ambra=mat("ambra", (.75, .4, .03), .35, vernice=.3, luce=(.75, .4, .03), forza=luminosi * 1.2),
               rosso=mat("rosso", (.75, .07, .05), .3), verde=mat("verde", (.03, .5, .28), .28, vernice=.5, luce=(.03, .5, .28), forza=luminosi * 2),
               doc=mat("doc", ruvido=.45, immagine="documento.png", forza=.12 + luminosi),
               **{f"foto{i}": mat(f"foto{i}", ruvido=.2, immagine=f"foto{i}.png", forza=.25 + luminosi * 1.5) for i in (1, 2, 3, 4)})

def ricordo(tipo, n=1):
    g = vuoto()
    if tipo == "foto":
        scatola((1.0, .03, .86), (0, 0, 0), MAT["bianco"], g, .012); piano(.9, .66, (0, -.0165, .05), MAT[f"foto{n}"], g)
    elif tipo == "doc":
        scatola((.72, .03, .96), (0, 0, 0), MAT["bianco"], g, .012); piano(.7, .93, (0, -.0165, 0), MAT["doc"], g)
    elif tipo == "cartella":
        scatola((.96, .05, .68), (0, .06, 0), MAT["ambra"], g, .03); scatola((.4, .05, .16), (-.26, .06, .35), MAT["ambra"], g, .03)
        scatola((.8, .015, .6), (.02, .02, .06), MAT["bianco"], g, .005)
        q = scatola((.96, .05, .6), (0, -.05, -.05), MAT["giallo"], g, .03); q.rotation_euler = (.14, 0, 0)
    elif tipo == "posta":
        scatola((1.0, .06, .66), (0, 0, 0), MAT["bianco"], g, .03)
        sagoma([(-.47, .31), (0, -.06), (.47, .31)][::1], .03, MAT["blu"], g, .008, (0, -.034, 0))
        sfera(.075, (0, -.055, -.03), MAT["rosso"], g, (1, .35, 1))
    elif tipo == "stella":
        p = [((.5 if i % 2 == 0 else .23) * math.sin(i * math.pi / 5), (.5 if i % 2 == 0 else .23) * math.cos(i * math.pi / 5)) for i in range(10)]
        sagoma(p, .16, MAT["giallo"], g, .04)
    elif tipo == "ruota":
        p = []
        for i in range(10):
            for da, r in ((-.2, .37), (-.13, .48), (.13, .48), (.2, .37)):
                a = (i + da * 1.15) / 10 * math.tau; p.append((r * math.sin(a), r * math.cos(a)))
        sagoma(p, .16, MAT["blu"], g, .02); cilindro(.19, .2, (0, 0, 0), MAT["bianco"], g, "y", smusso=.02)
    elif tipo == "nota":
        for x in (-.22, .22):
            sfera(.15, (x - .1, 0, -.32), MAT["verde"], g, (1.15, .7, .8)); cilindro(.028, .72, (x + .05, 0, .02), MAT["verde"], g)
        sagoma([(-.198, .24), (.298, .32), (.298, .46), (-.198, .38)], .07, MAT["verde"], g, .015)
    return g

def pulviscolo(n, zona, r, colore=(1, .85, .6), forza=3., vel=.12):
    m = mat("pulviscolo", colore, luce=colore, forza=forza)
    base = sfera(1, (0, 0, -999), m, n=8)
    for _ in range(n):
        o = metti(bpy.data.objects.new("polvere", base.data)); p = Vector([R.uniform(*z) for z in zona])
        f, s = R.uniform(0, 6), r * R.uniform(.25, .85); d = Vector((R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(-.4, 1))) * vel
        anima(o, lambda t, p=p, f=f, s=s, d=d: (p + d * t + Vector((math.sin(t * .7 + f), 0, math.cos(t * .5 + f))) * vel * .5, None, (s,) * 3))

def pc_vecchio(schermo):
    pla = mat("plastica", (.5, .43, .3), .48); scu = mat("cornice", (.3, .26, .19), .5); nero = mat("nero", (.012, .012, .014), .3)
    vtr = mat("vetro", (.02, .02, .02), .05, vetro=0)
    scatola((2.7, 2.1, .46), (0, .1, .25), pla, smusso=.05); scatola((.72, .03, .07), (.75, -.955, .31), nero, smusso=.005)
    scatola((.72, .02, .012), (.75, -.975, .31), scu, smusso=0); scatola((2.5, .02, .012), (0, -.955, .13), scu, smusso=0)
    for i in range(9): scatola((.02, .02, .16), (-1.2 + i * .05, -.955, .3), nero, smusso=0)
    verde = mat("spia", (0, .4, .05), luce=(.05, 1, .15), forza=6); sfera(.02, (.2, -.96, .31), verde)
    cilindro(.045, .04, (.3, -.96, .31), scu, asse="y", smusso=.008)
    cilindro(.55, .14, (0, .05, .55), pla, smusso=.03); 
    z = 1.62
    for dx, dz, w, h in ((0, .8, 2.36, .24), (0, -.8, 2.36, .36), (-1.03, 0, .3, 1.5), (1.03, 0, .3, 1.5)):  # cornice
        scatola((w, .3, h), (dx, -.78 + (.012 if dx else 0), z + dz), pla, smusso=.045)
    scatola((2.3, 1.7, 1.86), (0, .22, z - .02), pla, smusso=.08, stringi=.72)
    for dx, dz, w, h in ((0, .66, 1.82, .08), (0, -.6, 1.82, .08), (-.86, 0, .08, 1.36), (.86, 0, .08, 1.36)):
        scatola((w, .1, h), (dx, -.86 + (.01 if dx else 0), z + dz), scu, smusso=.02)
    piano(1.74, 1.3, (0, -.82, z + .03), schermo, curva=.035)
    scatola((.34, .01, .05), (0, -.935, z - .84), scu, smusso=0); sfera(.018, (.86, -.94, z - .84), verde)
    # tastiera e mouse
    t = vuoto((-.25, -1.75, .06)); scatola((2.2, .78, .09), (0, 0, 0), pla, t, .03); t.rotation_euler = (.05, 0, .04)
    for r in range(5):
        for c in range(17):
            if r == 0 and 3 < c < 11: continue
            scatola((.108, .11, .06), (-.98 + c * .122, -.27 + r * .13, .07), pla if 1 < c < 14 else scu, t, .014, 2)
    scatola((.86, .11, .06), (-.13, -.27, .07), pla, t, .014, 2)
    m = vuoto((1.35, -1.75, .08)); m.rotation_euler = (0, 0, -.12); scatola((.28, .46, .16), (0, 0, 0), pla, m, .07, 5); scatola((.008, .2, .01), (0, -.13, .078), scu, m, 0)
    tubo([(1.33, -1.5, .06), (1.36, -1.1, .03), (1.55, -.6, .03), (1.5, .4, .03)], .012, scu)
    return z

def stanza_vecchia():
    """Studio in penombra: scrivania, lampada, libri, finestra con la luna."""
    scatola((14, 5, .2), (0, .3, -.1), mat("legno", (.2, .085, .035), .32, vernice=.25, sup="legno"), smusso=.03)
    piano(30, 14, (0, 3.6, 3), mat("parete", (.055, .06, .085), .9))
    r = random.Random(3); x = -4.4
    for i in range(9):
        w, h = r.uniform(.14, .26), r.uniform(.9, 1.35); c = r.choice([(.28, .05, .04), (.05, .1, .2), (.3, .2, .08), (.06, .16, .1), (.2, .18, .15)])
        b = scatola((w, .8, h), (x + w / 2, 1.2, h / 2), mat("libro", c, .6), smusso=.015); scatola((w * 1.01, .01, .04), (x + w / 2, .795, h * .8), mat("oro", (.7, .45, .1), .3, 1), smusso=0); x += w + .01
    # tazza, cornice, lampada
    tz = mat("tazza", (.5, .12, .07), .2, vernice=.6); cilindro(.2, .42, (-2.05, -1.25, .22), tz, smusso=.02); cilindro(.17, .01, (-2.05, -1.25, .432), mat("caffe", (.03, .012, .005), .05))
    tubo([(-2.05 - .2 - .13 * math.sin(a), -1.25, .22 + .13 * math.cos(a)) for a in [i * math.pi / 12 for i in range(13)]], .028, tz)
    q = vuoto((2.75, .2, .5)); q.rotation_euler = (-.14, 0, -.35); scatola((1.02, .05, .8), (0, 0, 0), mat("noce", (.12, .045, .02), .3), q, .02); piano(.88, .66, (0, -.028, 0), mat("ricordo", immagine="foto1.png", ruvido=.15), q)
    ott = mat("ottone", (.5, .3, .1), .25, 1)
    cilindro(.36, .06, (-3.0, .3, .03), ott, smusso=.02); cilindro(.03, 2.3, (-3.0, .3, 1.15), ott)
    cilindro(.7, .7, (-3.0, .3, 2.45), mat("paralume", (.75, .45, .2), .8, luce=(1, .48, .15), forza=1.6), r2=.42)

def lampada():
    luce("POINT", (-3, -.1, 1.95), (0, 0, 0), 120, (1, .5, .2), .25); luce("POINT", (-3, .9, 3.3), (0, 0, 0), 150, (1, .46, .17), .3)

def pacchetto(padre, forza_led):
    """Il pacchetto: scatola scura con profili luminosi, coperchio e lucchetto."""
    corpo = mat("corpo", (.05, .065, .125), .26, .8, vernice=.4); led = mat("led", (.1, .3, 1), luce=(.09, .28, 1), forza=forza_led)
    dentro = mat("dentro", (.02, .06, .3), .5, luce=(.06, .2, 1), forza=forza_led * .35); acc = mat("acciaio", (.6, .63, .7), .18, 1)
    g = vuoto(padre=padre); w, d, h, s = 2.2, 1.7, 1.2, .1
    scatola((w, d, s), (0, 0, s / 2), corpo, g, .03); scatola((w - .25, d - .25, .02), (0, 0, s + .02), dentro, g, 0)
    for dx in (-1, 1): scatola((s, d, h), (dx * (w - s) / 2, 0, h / 2), corpo, g, .03)
    for dy in (-1, 1): scatola((w, s, h), (0, dy * (d - s) / 2, h / 2), corpo, g, .03)
    for z in (.24, h - .12):
        k = .012; tubo([(-w / 2 - k, -d / 2 - k, z), (w / 2 + k, -d / 2 - k, z), (w / 2 + k, d / 2 + k, z), (-w / 2 - k, d / 2 + k, z)], .016, led, g, True)
    for dx in (-1, 1):
        for dy in (-1, 1): scatola((.16, .16, h * .98), (dx * (w / 2 - .06), dy * (d / 2 - .06), h / 2), acc, g, .04)
    cop = vuoto((0, d / 2, h), g); scatola((w + .06, d + .06, .16), (0, -d / 2, .09), corpo, cop, .04)
    tubo([(x * (w / 2 - .2), -d / 2 + y * (d / 2 - .2), .175) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], .014, led, cop, True)
    testo("WMT", .5, (0, -d / 2, .176), led, "Bold", cop, .004).rotation_euler = (0, 0, 0)
    # lucchetto
    l = vuoto((0, -d / 2 - .1, h * .5), g); scatola((.56, .2, .46), (0, 0, 0), mat("ottone2", (.95, .55, .12), .2, 1), l, .06, 5)
    cilindro(.06, .03, (0, -.1, .04), corpo, l, "y"); scatola((.045, .03, .14), (0, -.1, -.05), corpo, l, .01)
    arco = vuoto((0, 0, .2), l); tubo([(-.17, 0, -.1)] + [(-.17 * math.cos(a), 0, .16 + .17 * math.sin(a)) for a in [i * math.pi / 16 for i in range(17)]] + [(.17, 0, -.1)], .042, acc, arco)
    return g, cop, l, arco, led, dentro

TIPI = [("foto", 1), ("foto", 2), ("doc", 1), ("foto", 4), ("posta", 1), ("cartella", 1), ("nota", 1), ("foto", 3), ("stella", 1), ("doc", 1), ("ruota", 1), ("cartella", 1), ("posta", 1), ("foto", 2), ("nota", 1), ("stella", 1)]

# ---------------------------------------------------------------- scene
def scena1():
    mondo((.02, .035, .08), .35)
    sch = mat("schermo", ruvido=.12, immagine="vecchio.png", forza=1.); stanza_vecchia(); z = pc_vecchio(sch)
    acceso = lambda t: 0 if t < .9 else (1.5 * (.35 + .65 * (math.sin(t * 60) > -.2)) if t < 1.25 else .82 + .035 * math.sin(t * 31)) * min(1, (t - .85) * 2)
    valore(emissione(sch), "default_value", acceso)
    a = luce("AREA", (0, -1.1, z), (0, -6, z - .6), 0, (.5, .85, 1), 1.5, 1.1); valore(a.data, "energy", lambda t: 28 * acceso(t))
    lampada(); luce("AREA", (5.5, -2.5, 4.5), (0, 0, 1.2), 230, (.32, .48, 1), 1.6, 3); luce("AREA", (-4.5, -4.5, 3.2), (0, -.6, 1.3), 130, (1, .58, .28), 1.4)
    luce("AREA", (-2, 3, 5), (0, 0, 1.5), 60, (.4, .5, 1), 3)
    pulviscolo(70, ((-3.5, 3.5), (-5, .6), (.2, 3.6)), .0085, forza=.7)
    camera([(0, (2.9, -8.6, 2.5), (-.25, 0, 1.35), None), (DUR, (.75, -4.6, 1.95), (0, -.5, 1.52), None)], 42, 1.1)

def scena2():
    mondo((.02, .035, .09), .4); materiali_ricordi(.06)
    sch = mat("schermo", ruvido=.12, immagine="vecchio.png", forza=1.2); stanza_vecchia(); z = pc_vecchio(sch)
    valore(emissione(sch), "default_value", lambda t: 1 + .9 * fluido(tra(t, .1, .9)))
    a = luce("AREA", (0, -1.1, z), (0, -6, z), 0, (.45, .72, 1), 1.6, 1.2); valore(a.data, "energy", lambda t: 30 + 170 * fluido(tra(t, .1, 1.)))
    lampada(); luce("AREA", (5.5, -3, 5), (0, -2.5, 2), 190, (.5, .62, 1), 2.5, 3)
    luce("AREA", (-4, -7, 4), (0, -2.5, 2), 150, (1, .8, .62), 3)
    fine = [(-1.75, -4.1, 2.35), (1.5, -3.6, 2.75), (.55, -4.6, 1.35), (-.65, -3.4, 3.1), (2.35, -3.9, 1.75), (-2.65, -3.2, 1.55), (-.75, -4.5, 1.55),
            (3.1, -2.5, 2.9), (.45, -3.2, 2.45), (-3.3, -2.3, 2.9), (1.35, -2.7, 1.2), (-1.5, -2.4, 1.05), (.6, -2.6, 3.5), (-2.2, -2.2, 3.6), (3.3, -2.8, 1.1), (2.0, -2.2, 3.55)]
    # foto (0,7 s), documenti (1,6 s), posta (2,4 s), tutto il resto dopo
    inizi = {0: .45, 1: .65, 3: .9, 2: 1.4, 9: 1.65, 4: 2.2, 12: 2.45}
    k = 2.6
    for i, (tp, n) in enumerate(TIPI):
        g = ricordo(tp, n); t0 = inizi.get(i)
        if t0 is None: t0 = k; k += .13
        p0 = Vector((R.uniform(-.5, .5), -.85, z + R.uniform(-.3, .35))); p2 = Vector(fine[i]); p2.z = 2.1 + (p2.z - 2.15) * .72; p1 = Vector((p0.x * 1.5, -2.6, p0.z + .25))
        gira = Vector((R.uniform(-.25, .25), R.uniform(-.2, .2), R.uniform(-.4, .4))); f = R.uniform(0, 6)
        def fn(t, p0=p0, p1=p1, p2=p2, t0=t0, gira=gira, f=f):
            x = esce(tra(t, t0, t0 + 1.9)); q = p0.lerp(p1, x).lerp(p1.lerp(p2, x), x)
            q = q + Vector((math.sin(t * .9 + f) * .06, 0, math.cos(t * 1.1 + f) * .07)) * x
            r = (gira.x + (1 - x) * 2.5 * gira.y * 6 + .12 * math.sin(t + f), gira.y + (1 - x) * 3 * gira.x, gira.z + (1 - x) * 5 * gira.z + .18 * math.sin(t * .8 + f))
            return q, r, (max(1e-4, .72 * esce(tra(t, t0, t0 + .9))),) * 3
        anima(g, fn)
    pulviscolo(80, ((-3.5, 3.5), (-6, -.9), (.3, 3.9)), .011, (.5, .75, 1), 1.6, .3)
    camera([(0, (.55, -4.3, 1.9), (0, -.5, 1.6), None), (DUR, (-1.0, -9.3, 2.35), (.1, -2.2, 2.05), 5.4)], 38, 1.6)

def studio(col=(.014, .018, .034), ruvido=.16):
    p = scatola((120, 120, .1), (0, 20, -.05), mat("pavimento", col, ruvido, .3, vernice=.2), smusso=0); return p

def scena3():
    mondo((.012, .02, .06), .5); materiali_ricordi(.05); studio()
    CH, LK = 3.75, 4.85  # chiusura del coperchio e scatto del lucchetto ("cifrare" a 4,95 s)
    b = vuoto(); g, cop, luc, arco, led, dentro = pacchetto(b, 5)
    anima(b, lambda t: ((0, 0, .03 * fluido(tra(t, LK, LK + .1)) * math.exp(-max(0, t - LK) * 5)), (0, 0, -.5 + .5 * fluido(tra(t, 0, 4.6))), None))
    anima(cop, lambda t: (None, (-1.95 * (1 - (entra(tra(t, CH - .55, CH)) if t < CH else 1 - .035 * math.sin(min(1, (t - CH) * 5) * math.pi))), 0, 0), None))
    anima(luc, lambda t: (mix((0, -3.2, 1.6), (0, -.95, .6), fluido(tra(t, 3.7, 4.6))), (0, 0, 3.4 * (1 - fluido(tra(t, 3.7, 4.6)))), (max(1e-4, esce(tra(t, 3.6, 4.1))),) * 3))
    anima(arco, lambda t: ((0, 0, .2 + .13 * (1 - entra(tra(t, LK - .16, LK)))), None, None))
    lampo = lambda t: math.exp(-(t - LK) * 2.2) if t >= LK else 0
    valore(emissione(led), "default_value", lambda t: 1.2 + 1.2 * fluido(tra(t, 0, 3)) + 22 * lampo(t) + (1.6 if t > LK else 0))
    valore(emissione(dentro), "default_value", lambda t: 1 + 7 * fluido(tra(t, .3, 3)))
    # onda di luce sul pavimento quando si chiude
    onda = mat("onda", (0, 0, 0), luce=(.1, .32, 1), forza=0); an = tubo([(math.cos(i / 96 * math.tau), math.sin(i / 96 * math.tau), 0) for i in range(96)], .012, onda, None, True)
    anima(an, lambda t: ((0, 0, .02), None, (max(.01, 1.2 + 9 * esce(tra(t, LK, LK + 1.8))),) * 3)); valore(emissione(onda), "default_value", lambda t: 16 * max(0, 1 - (t - LK) / 1.6) ** 2 if t >= LK else 0)
    for i, (tp, n) in enumerate(TIPI):
        o = ricordo(tp, n); t0 = -.7 + i * .165; ang, r0, z0 = i * 2.4, R.uniform(2.3, 3.4), R.uniform(2.1, 3.3); gz = R.uniform(-2, 2)
        def fn(t, t0=t0, ang=ang, r0=r0, z0=z0, gz=gz):
            x = min(max(tra(t, t0, t0 + 2.0), 0), 1); y = fluido(x) * .55 + x * x * .45
            r = r0 * (1 - y) ** .8; a = ang + 4.2 * y + .15 * t; z = z0 + (.45 - z0) * y ** 2.2 + .7 * math.sin(math.pi * y) * .4
            s = .6 * (1 - .62 * entra(tra(y, .45, 1)))
            return Vector((r * math.cos(a), r * math.sin(a) * .9, z)), (.3 * math.sin(t + ang) + 2 * y, gz * y, a * .4 + gz * .3), (s if x < 1 else 1e-4,) * 3
        anima(o, fn)
    luce("AREA", (-5, -4, 6), (0, 0, .8), 620, (.75, .84, 1), 2.5); luce("AREA", (6, 3, 4), (0, 0, .8), 700, (.12, .28, 1), 1.2, 5); luce("AREA", (-5, 5, 3), (0, 0, 1), 420, (.25, .4, 1), 1, 5).visible_glossy = False
    luce("AREA", (3.5, -6, 2.2), (0, 0, .7), 130, (1, .75, .5), 2)
    p = luce("POINT", (0, 0, .7), (0, 0, 5), 0, (.1, .3, 1), .3); valore(p.data, "energy", lambda t: 25 + 140 * fluido(tra(t, .3, 3)))
    pulviscolo(80, ((-4, 4), (-5, 4), (.1, 4.5)), .011, (.2, .42, 1), 2.2, .2)
    camera([(0, (4.6, -9.2, 4.6), (0, 0, 1.75), None), (3.7, (1.9, -7.2, 3.1), (0, 0, 1.05), None), (DUR, (-.75, -4.7, 1.25), (0, -.4, .72), 3.75)], 42, 2.0)

def scena4():
    mondo((.008, .014, .045), .6); studio((.01, .014, .03), .12)
    posti = [(1.75, 14, "Windows", (.05, .3, 1)), (2.75, 28, "macOS", (.62, .36, 1)), (3.5, 42, "Linux", (1, .5, .06))]
    ch = [(0, 0), (1.75, 14), (2.75, 28), (3.5, 42), (4.6, 64), (6.5, 112)]
    def y(t):  # interpolazione morbida (Catmull-Rom non uniforme)
        i = max(0, min(len(ch) - 2, sum(t >= c[0] for c in ch) - 1)); (a, ya), (b, yb) = ch[i], ch[i + 1]
        def m(j):
            if j == 0: return 5.
            if j == len(ch) - 1: return (ch[-1][1] - ch[-2][1]) / (ch[-1][0] - ch[-2][0])
            return (ch[j + 1][1] - ch[j - 1][1]) / (ch[j + 1][0] - ch[j - 1][0])
        h = b - a; x = min(max((t - a) / h, 0), 1)
        return (2 * x ** 3 - 3 * x * x + 1) * ya + (x ** 3 - 2 * x * x + x) * h * m(i) + (3 * x * x - 2 * x ** 3) * yb + (x ** 3 - x * x) * h * m(i + 1)
    b = vuoto(); g, cop, luc, arco, led, _ = pacchetto(b, 3.2); luc.hide_render = False
    # coperchio e lucchetto chiusi, arco abbassato
    luc.location = (0, -.95, .6); arco.location = (0, 0, .2)
    anima(b, lambda t: ((.12 * math.sin(t * 1.6), y(t), 1.15 + .12 * math.sin(t * 2.1)), (.05 * math.sin(t * 1.3), .1 * math.sin(t * 1.6 + 1), .16 * math.sin(t * .9)), (.8,) * 3))
    fari = luce("POINT", (0, 0, 0), (0, 1, 0), 260, (.15, .35, 1), .3); anima(fari, lambda t: ((0, y(t) - 1.6, .5), None, None))
    luce_sopra = luce("AREA", (0, 0, 5), (0, 0, 0), 420, (.7, .8, 1), 2.5); anima(luce_sopra, lambda t: ((1.5, y(t) - 3.5, 4.5), (.55, .25, 0), None))
    scia = mat("scia", (0, 0, 0), luce=(.08, .3, 1), forza=2.6)
    for dx in (-.75, .75):
        c = cilindro(.02, 1, (0, 0, 0), scia, None, "y", 8); anima(c, lambda t, dx=dx: ((dx, y(t) - .8 - .5 * (y(t) * .16 + .2), .95), None, (1, y(t) * .16 + .2, 1)))
    for tp, py, nome, col in posti:
        w, h, r = 3.5, 3.75, .55; pts = []
        for cx, cz, a0 in ((w - r, h - r, 0), (-w + r, h - r, 1), (-w + r, .1 + r, 2), (w - r, .1 + r, 3)):
            pts += [(cx + r * math.cos((a0 + k / 8) * math.pi / 2), py, cz + r * math.sin((a0 + k / 8) * math.pi / 2)) for k in range(9)]
        m = mat(nome, (0, 0, 0), luce=col, forza=2); tubo(pts, .055, m, None, True); tubo([(x * 1.09, py + .25, (z - 1.9) * 1.07 + 1.96) for x, _, z in pts], .018, m, None, True)
        acceso = lambda t, tp=tp: 1.9 + 13 * math.exp(-((t - tp) / .28) ** 2)
        valore(emissione(m), "default_value", acceso)
        mt = mat("t" + nome, (.9, .92, 1), .3, luce=tuple(.55 + .45 * c for c in col), forza=2.4); valore(emissione(mt), "default_value", lambda t, tp=tp: 2.2 + 5 * math.exp(-((t - tp + .25) / .4) ** 2))
        testo(nome, 1.05, (0, py, h + .78), mt, "Bold", None, .06, .01)
        for s in (-1, 1): luce("AREA", (s * 3.2, py - .4, 2.4), (0, py - 2, 1), 130, col, .3, 4)
    # righe di luce che scorrono
    ml = [mat("riga", (0, 0, 0), luce=c, forza=f) for c, f in (((.08, .26, 1), 2.4), ((.4, .62, 1), 1.8), ((.05, .14, .8), 2.2))]
    for _ in range(210):
        a = R.uniform(-.15, math.pi + .15); d = R.uniform(5.2, 15); L = R.uniform(1.5, 9)
        c = cilindro(R.uniform(.008, .025), L, (d * math.cos(a), R.uniform(2, 190), max(.03, d * math.sin(a) * .8)), R.choice(ml), None, "y", 6)
    fine = mat("fine", (1, 1, 1), luce=(.55, .75, 1), forza=9); pf = sfera(1, (0, 0, 0), fine); anima(pf, lambda t: ((0, y(t) + 60, 3.4), None, (max(1e-3, .25 + 1.2 * fluido(tra(t, 3.6, 5.4)) + 24 * entra(tra(t, 5.2, 6.6))),) * 3))
    c = camera([(0, (0, 0, 0), (0, 1, 0), None), (DUR, (0, 0, 0), (0, 1, 0), None)], 26, 2.4); ANIM[:] = [x for x in ANIM if x[0] != c]; VALORI[:] = [x for x in VALORI if x[1] != "focus_distance"]
    def posa(t):
        k = fluido(tra(t, 0, 3)); occ = Vector((2.7 - 2.5 * k, y(t) - 6.4 + .3 * k, 1.7 + .8 * k)); ber = Vector((0, y(t) + 2 + 4 * k, 2.15 + .3 * k))
        occ += Vector((math.sin(t * 13) * .012, 0, math.sin(t * 17) * .012)) * k
        return occ, (ber - occ).to_track_quat("-Z", "Y").to_euler(), None
    anima(c, posa); valore(c.data.dof, "focus_distance", lambda t: 5.6); valore(c.data, "lens", lambda t: 27 - 7 * fluido(tra(t, 4, 6.4)))

def scena5():
    mondo((.55, .72, 1), .38); materiali_ricordi(.0)
    scatola((16, 6, .2), (0, .6, -.1), mat("rovere", (.62, .44, .28), .4, sup="legno"), smusso=.03); piano(40, 18, (0, 5, 4), mat("pareteB", (.72, .78, .88), .9))
    al = mat("alluminio", (.62, .65, .7), .28, 1); nero = mat("nero", (.01, .01, .013), .25); tas = mat("tasti", (.02, .02, .025), .45)
    scatola((3.5, 2.3, .09), (0, -.9, .07), al, smusso=.035, seg=5); scatola((3.05, 1.05, .01), (0, -.5, .112), mat("pozzo", (.3, .32, .35), .4, 1), smusso=.004); scatola((1.2, .72, .006), (0, -1.52, .116), mat("tocco", (.5, .53, .58), .3, 1), smusso=.003)
    for r in range(5):
        for c in range(14):
            if r == 0 and 3 < c < 9: continue
            scatola((.185, .17, .03), (-1.38 + c * .2123, -.89 + r * .195, .125), tas, smusso=.012, seg=2)
    scatola((.98, .17, .03), (-1.38 + 6 * .2123, -.89, .125), tas, smusso=.012, seg=2)
    st = vuoto((0, .26, .12)); st.rotation_euler = (-.24, 0, 0); W, H = 3.3, 2.06
    scatola((3.5, .07, 2.26), (0, .035, 1.13), al, st, .035, 5); scatola((3.42, .01, 2.18), (0, -.003, 1.13), nero, st, .004)
    sf = mat("sfondo", (0, 0, 0), ruvido=.15, immagine="nuovo.png", forza=1.5, monitor=True); piano(W, H, (0, -.0095, 1.14), sf, st)
    ma = mat("finestra", (0, 0, 0), ruvido=.15, immagine="app.png", forza=1.9, monitor=True); fw = 1.56; ap = piano(fw * 1880 / 1504, fw, (0, 0, 0), ma, st); T_APP = 3.45
    omb = mat("ombraF", (.02, .04, .12), .8); os_ = scatola((fw * 1880 / 1504 + .02, .001, fw + .02), (0, 0, 0), omb, st, 0)
    pos_app = Vector((.5, -.03, 1.27))
    anima(ap, lambda t: (pos_app, None, (max(1e-4, molla(tra(t, T_APP, T_APP + .5))) if t > T_APP else 1e-4,) * 3))
    anima(os_, lambda t: (pos_app + Vector((0, .004, 0)), None, (max(1e-4, molla(tra(t, T_APP, T_APP + .5))) if t > T_APP else 1e-4,) * 3))
    M = Matrix.Translation((0, .26, .12)) @ Euler((-.24, 0, 0)).to_matrix().to_4x4()
    # ogni ricordo vola nella sua casella sulla scrivania del nuovo computer
    griglia = [(-1.43 + c * .29, 1.92 - r * .33) for r in range(6) for c in range(2)] + [(-.85 + c * .3, .27) for c in range(4)]
    for i, (tp, n) in enumerate(TIPI):
        o = ricordo(tp, n); x, z = griglia[i]; arr = M @ Vector((x, -.03, z)); t0 = -.75 + i * .2
        p0 = Vector((R.uniform(-5.4, -2.5) if i % 2 else R.uniform(2.6, 5.4), R.uniform(-5.2, -3), R.uniform(1.4, 4.2))); p1 = Vector((x + R.uniform(-1, 1), -2.4, 3.1)); g0 = [R.uniform(-3, 3) for _ in range(3)]
        def fn(t, p0=p0, p1=p1, arr=arr, t0=t0, g0=g0):
            u = min(max(tra(t, t0, t0 + 1.7), 0), 1); e = fluido(u) * .6 + (1 - (1 - u) ** 2) * .4
            q = p0.lerp(p1, e).lerp(p1.lerp(arr, e), e); s = .62 + (.235 - .62) * e
            botta = 1 + .35 * math.sin(min(1, max(0, t - t0 - 1.65) * 4) * math.pi); f = (1 - e) ** 1.2
            return q, (g0[0] * f - .24 * e, g0[1] * f * .5, g0[2] * f), (s * botta, max(.03, s * (1 - e) + .03), s * botta)
        anima(o, fn)
    # arredi
    v = mat("vaso", (.85, .86, .88), .35, vernice=.4); cilindro(.36, .62, (3.15, .75, .31), v, smusso=.03, r2=.44); cilindro(.4, .02, (3.15, .75, .6), mat("terra", (.05, .03, .02), .9)); fo = mat("foglia", (.05, .26, .09), .4, vernice=.2)
    for i in range(15):
        a = i * 2.4; l = .9 + .07 * (i % 6); inc = .35 + .05 * (i % 7); vv, ff = [], []
        for k in range(9):
            q = k / 8; rr = l * q * math.sin(inc + q * .9); zz = l * q * math.cos(inc * .6 + q * .8) * 1.5; ww = .15 * math.sin(math.pi * q ** .8) + .008
            for sg in (-1, 0, 1): vv.append((rr * math.cos(a) - sg * ww * math.sin(a), rr * math.sin(a) + sg * ww * math.cos(a), zz + abs(sg) * .03))
        for k in range(8): ff += [(3 * k, 3 * k + 1, 3 * k + 4, 3 * k + 3), (3 * k + 1, 3 * k + 2, 3 * k + 5, 3 * k + 4)]
        mesh("foglia", vv, ff, fo, liscio=True).location = (3.15, .75, .6)
    tz = mat("tazzaB", BLU, .25, vernice=.6); cilindro(.21, .42, (-2.75, -.7, .21), tz, smusso=.02); cilindro(.18, .01, (-2.75, -.7, .422), mat("caffe", (.05, .02, .008), .05))
    tubo([(-2.75 - .2 - .13 * math.sin(a), -.7, .21 + .13 * math.cos(a)) for a in [i * math.pi / 12 for i in range(13)]], .028, tz)
    # sole dalla finestra: le stecche proiettano ombre sulla parete
    luce("SUN", (-6, -6, 7), (0, 1.2, .6), 4.6, (1, .83, .62), .015)
    te = mat("telaio", (.8, .8, .8)); d = (Vector((0, 1.2, .6)) - Vector((-6, -6, 7))).normalized(); q = d.to_track_quat("-Z", "Y").to_euler()
    tl = vuoto(Vector((1.2, 5, 4.2)) - d * 14); tl.rotation_euler = q
    for x in (-3.4, -1.2, 1., 3.2): scatola((.22, 12, .05), (x, 0, 0), te, tl, 0)
    for yy in (-2.4, 0, 2.4): scatola((9, .16, .05), (0, yy, 0), te, tl, 0)
    luce("AREA", (-5, -4, 5), (0, 0, .8), 260, (.95, .97, 1), 4); luce("AREA", (5, -2, 4), (0, 0, 1), 120, (.7, .82, 1), 3)
    pulviscolo(30, ((-4, 4), (-4, 1), (.4, 4)), .008, (1, .95, .8), 1.2, .15)
    camera([(0, (-2.7, -7.6, 3.1), (.1, 0, 1.2), None), (4.1, (-.35, -5.0, 1.95), (.05, .1, 1.24), None), (DUR, (.5, -3.55, 1.75), (.34, .1, 1.36), None)], 40, 2.4)

def scena6():
    mondo((.012, .022, .07), .5); studio((.012, .018, .045), .14)
    piano(120, 50, (0, 26, 20), mat("fondo", (.01, .02, .08), .9))
    b = vuoto(); g, cop, luc, arco, led, _ = pacchetto(b, 3.2); luc.location = (0, -.95, .6); arco.location = (0, 0, .2)
    anima(b, lambda t: ((0, 1.4, 2.72 + .07 * math.sin(t * 1.3) + 3 * (1 - esce(tra(t, -.3, 1.3)))), (.16, .0, -.55 + .16 * t + 3.2 * (1 - esce(tra(t, -.3, 2.)))), (.92,) * 3))
    bi = mat("titolo", (.92, .94, 1), .22, .25, vernice=.5, luce=(.7, .82, 1), forza=.35); valore(emissione(bi), "default_value", lambda t: .3 + 2.5 * math.exp(-((t - 1.35) / .35) ** 2))
    # il titolo arriva lettera per lettera
    frase = "Wolmuti Migration Tool"; dim = 1.02; prova = testo(frase, dim, (0, 0, 0), bi, "Bold"); bpy.context.view_layer.update(); larg = prova.dimensions.x
    pos = []
    def largo(t): prova.data.body = t + "|"; bpy.context.view_layer.update(); return prova.dimensions.x
    for i in range(len(frase)): pos.append(largo(frase[:i + 1]) - largo(frase[i]))   # crenatura compresa (W-o)
    bpy.data.objects.remove(prova); x0 = -larg / 2
    for i, c in enumerate(frase):
        if c == " ": continue
        o = testo(c, dim, (0, 0, 0), bi, "Bold", None, .07, .012, "LEFT"); o.data.align_y = "BOTTOM_BASELINE"; x = x0 + pos[i] - pos[0]; t0 = .35 + i * .03
        anima(o, lambda t, x=x, t0=t0: ((x, -.0 - 4.5 * (1 - esce(tra(t, t0, t0 + .8))), 1.02), (math.pi / 2, 0, -1.1 * (1 - esce(tra(t, t0, t0 + .8)))), (max(1e-4, esce(tra(t, t0, t0 + .5))),) * 3))
    def compare(o, t0, su=.25): p = o.location.copy(); anima(o, lambda t: (p - Vector((0, 0, su * (1 - esce(tra(t, t0, t0 + .7))))), None, (max(1e-4, esce(tra(t, t0, t0 + .6))),) * 3))
    chiaro = mat("chiaro", (.75, .82, 1), .4, luce=(.62, .74, 1), forza=.9); gi = mat("gialloT", GIALLO, .3, luce=(1, .62, .08), forza=1.5)
    compare(testo("Free and open source  ·  Windows, Mac and Linux" if A.lingua == "en" else "Gratuito e open source  ·  Windows, Mac e Linux", .34, (0, -.35, .7), chiaro, "Medium"), 1.9)
    s = testo("wolmuti.com", .62, (0, -.75, .1), gi, "Bold", None, .025, .006); s.location.z = .3; compare(s, 3.55, .1)
    # BETA
    bt = vuoto((larg / 2 - .38, 0, 2.06)); compare(bt, 2.4); scatola((1.02, .08, .36), (0, 0, 0), mat("badge", GIALLO, .3, luce=(1, .6, .08), forza=.5), bt, .06, 5); testo("BETA", .25, (0, -.05, 0), mat("scuroT", (.01, .015, .04), .5), "Bold", bt, .004)
    luce("AREA", (-6, -7, 6), (0, 0, 1.3), 900, (.8, .88, 1), 3); luce("AREA", (7, 4, 5), (0, 1, 2), 900, (.12, .3, 1), 1.2, 6); luce("AREA", (-7, 4, 4), (0, 1, 2), 700, (.25, .3, 1), 1.2, 6)
    sp = luce("SPOT", (0, 12, 4), (0, 0, 1.8), 2500, (.15, .35, 1), 1.2, cono=70)
    lama = luce("AREA", (0, -4, 2), (0, 0, 1.2), 90, (1, 1, 1), .3, 3); anima(lama, lambda t: ((-9 + 4.2 * t, -3.2, 2), None, None))
    pulviscolo(130, ((-8, 8), (1.2, 9), (.05, 6)), .02, (.16, .38, 1), 2, .15)
    camera([(0, (-1.6, -9.6, 1.35), (0, 0, 1.95), None), (DUR, (0, -11.7, 1.75), (0, 0, 2.0), None)], 36, 3.2, .5)

{1: scena1, 2: scena2, 3: scena3, 4: scena4, 5: scena5, 6: scena6}[A.scena]()

# ---------------------------------------------------------------- chiavi di animazione (una per fotogramma) e resa
for f in range(-1, N + 1):
    t = f / FPS
    for o, fn in ANIM:
        p, r, s = fn(t)
        if p is not None: o.location = p; o.keyframe_insert("location", frame=f)
        if r is not None:
            e = Euler(r) if not isinstance(r, Euler) else r
            if f > -1: e.make_compatible(o.rotation_euler)
            o.rotation_euler = e; o.keyframe_insert("rotation_euler", frame=f)
        if s is not None: o.scale = s; o.keyframe_insert("scale", frame=f)
    for b, n, fn in VALORI: setattr(b, n, fn(t)); b.keyframe_insert(n, frame=f)

S.render.engine = "CYCLES"; S.render.fps = FPS; S.frame_start, S.frame_end = 0, N - 1
c = S.cycles; c.device = "CPU"; c.samples = A.campioni; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.use_denoising = True
c.denoiser = "OPENIMAGEDENOISE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"; c.denoising_prefilter = "FAST"
c.max_bounces = 5; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transmission_bounces = 2; c.caustics_reflective = c.caustics_refractive = False
c.sample_clamp_indirect = 4; c.sample_clamp_direct = 30; c.use_light_tree = False
S.render.use_persistent_data = True; S.render.use_motion_blur = A.scena not in (1, 6); S.render.motion_blur_shutter = .5
S.render.resolution_x, S.render.resolution_y = map(int, A.res.split("x"))
S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.view_settings.exposure = {1: .35, 5: -.1}.get(A.scena, .15)
S.render.image_settings.file_format = "PNG"; S.render.image_settings.compression = 15
if A.blend: bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.blend), compress=True)
os.makedirs(A.out, exist_ok=True)
for f in range(A.da, N if A.a < 0 else min(A.a + 1, N), A.passo):
    p = os.path.join(os.path.abspath(A.out), f"s{A.scena}_{f:04d}.png")
    if os.path.exists(p): continue
    S.frame_set(f); S.render.filepath = p + ".tmp.png"; bpy.ops.render.render(write_still=True); os.replace(p + ".tmp.png", p)
