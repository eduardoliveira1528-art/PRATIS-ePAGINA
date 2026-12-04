#!/usr/bin/env python3
"""Espadas 3D na mão (attachables): cada escola tem lâmina, guarda e punho próprios.

O osso da espada fica preso à mão pelo "binding" do jogo (q.item_slot_to_bone_name), como o tridente
do próprio Minecraft, com o mesmo pivô e as mesmas animações dele; o punho da espada fica no ponto da
haste em que a mão segura o tridente.
"""
import math

from PIL import Image

from modelos import hex_rgb

PUNHO = [0.0, 13.5, 0.0]  # centro do punho: o ponto da haste do tridente vanilla que fica na mão
PIVO = [0.0, 24.0, 0.0]   # mesmo pivô do osso do tridente (as animações dele valem para a espada)

# formato de cada escola: comprimento e largura da lâmina, guarda, pomo, curvatura
FORMA = {
    "padrao": {"L": 15, "larg": 1.4, "guarda": "reta", "glarg": 5.5, "pomo": "redondo", "curva": 0},
    "lobo": {"L": 15.5, "larg": 1.5, "guarda": "reta", "glarg": 6, "pomo": "lobo", "curva": 0},
    "gato": {"L": 15, "larg": 1.2, "guarda": "disco", "glarg": 3, "pomo": "redondo", "curva": 5, "punho": 5.5},
    "grifo": {"L": 16, "larg": 1.4, "guarda": "asas", "glarg": 7, "pomo": "gema", "curva": 0},
    "urso": {"L": 15, "larg": 2.0, "guarda": "pesada", "glarg": 6.5, "pomo": "pesado", "curva": 0},
    "vibora": {"L": 15.5, "larg": 1.1, "guarda": "serpente", "glarg": 6, "pomo": "gema", "curva": 0},
    "manticora": {"L": 14.5, "larg": 1.5, "guarda": "reta", "glarg": 5, "pomo": "redondo", "curva": 14},
    "garca": {"L": 17, "larg": 1.1, "guarda": "anel", "glarg": 4, "pomo": "redondo", "curva": 0, "punho": 6},
    "lince": {"L": 14, "larg": 1.4, "guarda": "gancho", "glarg": 6, "pomo": "gema", "curva": 0},
}


class _Geo:
    def __init__(self, ident):
        self.ident = ident
        self.cubos = []

    def cubo(self, o, s, papel, rot=None, piv=None, inflate=0.0):
        c = {"origin": [round(v, 3) for v in o], "size": [round(v, 3) for v in s], "papel": papel}
        if rot:
            c["rotation"] = rot
            c["pivot"] = piv
        if inflate:
            c["inflate"] = inflate
        self.cubos.append(c)
        return c

    def empacotar(self, largura=32):
        x = y = linha = 0
        for c in sorted(self.cubos, key=lambda c: -(math.ceil(c["size"][1]) + math.ceil(c["size"][2]))):
            w, h, d = (math.ceil(v) for v in c["size"])
            rw, rh = 2 * (w + d), h + d
            if x + rw > largura:
                x, y, linha = 0, y + linha, 0
            c["uv"] = [x, y]
            c["_r"] = (w, h, d)
            x += rw
            linha = max(linha, rh)
        alt = 16
        while alt < y + linha:
            alt *= 2
        self.tw, self.th = largura, alt

    def json(self):
        cubes = []
        for c in self.cubos:
            j = {k: v for k, v in c.items() if not k.startswith("_") and k != "papel"}
            cubes.append(j)
        return {"format_version": "1.16.0", "minecraft:geometry": [{
            "description": {"identifier": self.ident, "texture_width": self.tw, "texture_height": self.th,
                            "visible_bounds_width": 3, "visible_bounds_height": 3, "visible_bounds_offset": [0, 1, 0]},
            "bones": [{"name": "espada", "binding": "q.item_slot_to_bone_name(c.item_slot)", "pivot": PIVO, "cubes": cubes}],
        }]}


def construir(ident, esc_id, prata):
    F = FORMA.get(esc_id, FORMA["padrao"])
    g = _Geo(ident)
    px, py, pz = PUNHO
    gp = F.get("punho", 4.5)
    # punho, pomo e guarda (o punho vai de py - gp/2 a py + gp/2)
    y0 = py - gp / 2
    yg = py + gp / 2
    g.cubo([-0.5, y0, -0.5], [1, gp, 1], "cabo")
    pom = F["pomo"]
    if pom == "pesado":
        g.cubo([-1, y0 - 1.6, -1], [2, 1.6, 2], "pomo")
    elif pom == "lobo":
        g.cubo([-0.9, y0 - 1.5, -0.9], [1.8, 1.5, 1.8], "pomo")
        g.cubo([-0.4, y0 - 2.1, -0.4], [0.8, 0.6, 0.8], "gema")
    elif pom == "gema":
        g.cubo([-0.8, y0 - 1.4, -0.8], [1.6, 1.4, 1.6], "pomo")
        g.cubo([-0.45, y0 - 1.1, -0.95], [0.9, 0.8, 1.9], "gema")
    else:
        g.cubo([-0.75, y0 - 1.3, -0.75], [1.5, 1.3, 1.5], "pomo")
    gl = F["glarg"]
    tipo = F["guarda"]
    if tipo == "disco":
        g.cubo([-gl / 2, yg, -gl / 2], [gl, 0.8, gl], "guarda")
    elif tipo == "anel":
        g.cubo([-gl / 2, yg, -0.6], [gl, 0.9, 1.2], "guarda")
        g.cubo([-gl / 2, yg - 2.2, -0.3], [0.6, 2.2, 0.6], "guarda")  # aro que protege os dedos
        g.cubo([-gl / 2, yg - 2.6, -0.3], [gl / 2 + 0.3, 0.6, 0.6], "guarda")
    else:
        alt = 1.2 if tipo == "pesada" else 0.9
        prof = 1.6 if tipo == "pesada" else 1.2
        g.cubo([-gl / 2, yg, -prof / 2], [gl, alt, prof], "guarda")
        if tipo == "asas":
            for s in (-1, 1):
                g.cubo([s * gl / 2 - (0.9 if s > 0 else 0), yg + 0.5, -0.5], [0.9, 2.2, 1], "guarda",
                       rot=[0, 0, -25 * s], piv=[s * gl / 2, yg + 0.5, 0])
        elif tipo == "serpente":
            for s in (-1, 1):
                g.cubo([s * gl / 2 - (0.8 if s > 0 else 0), yg - 1.6, -0.4], [0.8, 1.8, 0.8], "guarda")
                g.cubo([s * gl / 2 - (0.8 if s > 0 else 0) - s * 0.6, yg - 2.0, -0.4], [0.8, 0.6, 0.8], "gema")
        elif tipo == "gancho":
            g.cubo([gl / 2 - 0.8, yg - 1.8, -0.4], [0.8, 1.8, 0.8], "guarda")
            g.cubo([-gl / 2, yg + 0.8, -0.4], [0.8, 1.6, 0.8], "guarda")
        g.cubo([-0.6, yg - 0.1, -prof / 2 - 0.15], [1.2, alt + 0.2, prof + 0.3], "gema")  # pedra no centro da guarda
    # lâmina: segmentos (a curvatura gira cada segmento um pouco mais)
    L, la = F["L"], F["larg"]
    esp = 0.45
    yb = yg + (1.2 if tipo == "pesada" else 0.9)
    n = 5
    seg = L * 0.82 / n
    curva = F["curva"]
    x0 = 0.0
    y = yb
    ang = 0.0
    pontos = []
    for k in range(n):
        piv = [x0, y, 0]
        r = [0, 0, -ang] if ang else None
        g.cubo([x0 - la / 2, y, -esp / 2], [la, seg + 0.05, esp], "lamina", rot=r, piv=piv)
        if k == 0:
            g.cubo([x0 - 0.2, y, -esp / 2 - 0.05], [0.4, seg * 2, esp + 0.1], "runa")  # gravura no meio da lâmina
        pontos.append((x0, y, ang))
        # avança na direção atual
        rad = math.radians(ang)
        x0 += math.sin(rad) * seg
        y += math.cos(rad) * seg
        ang += curva / n
    # ponta
    piv = [x0, y, 0]
    r = [0, 0, -ang] if ang else None
    pl = L * 0.18
    g.cubo([x0 - la * 0.35, y, -esp / 2], [la * 0.7, pl * 0.6, esp], "lamina", rot=r, piv=piv)
    g.cubo([x0 - la * 0.15, y + pl * 0.6, -esp / 2], [la * 0.3, pl * 0.4, esp], "lamina", rot=r, piv=piv)
    g.empacotar()
    g.prata = prata
    return g


def pintar(g, cores, prata):
    c1, c2, c3 = (hex_rgb(c) for c in cores)
    img = Image.new("RGBA", (g.tw, g.th), (0, 0, 0, 0))
    px = img.load()
    lam = (232, 238, 246) if prata else (164, 172, 186)
    pal = {
        "lamina": lam, "runa": c3 if not prata else (120, 200, 230), "cabo": tuple(int(v * 0.8) for v in c2),
        "pomo": (200, 168, 90) if prata else (150, 150, 158), "guarda": c3 if sum(c3) > 200 else (150, 150, 158),
        "gema": c3,
    }

    def m(c, f):
        return tuple(max(0, min(255, int(v * f))) for v in c[:3])

    for c in g.cubos:
        w, h, d = c["_r"]
        u, v = c["uv"]
        faces = {"leste": (u, v + d, d, h, 0.85), "norte": (u + d, v + d, w, h, 1.0), "oeste": (u + d + w, v + d, d, h, 0.85),
                 "sul": (u + 2 * d + w, v + d, w, h, 0.92), "cima": (u + d, v, w, d, 1.1), "baixo": (u + d + w, v, w, d, 0.7)}
        base = pal[c["papel"]]
        for nome, (x0, y0, fw, fh, s) in faces.items():
            for j in range(fh):
                for i in range(fw):
                    k = m(base, s)
                    p = c["papel"]
                    if p == "lamina" and nome in ("norte", "sul"):
                        k = m(base, s * (1.18 if i == 0 else 0.9 if i == fw - 1 else 1.0))  # gume brilhante
                    elif p == "cabo":
                        k = m(base, s * (1.0 if j % 2 else 0.6))  # couro enrolado
                    elif p == "runa":
                        k = m(base, s * (1.2 if j % 3 == 0 else 0.75))
                    elif p == "gema" and i == 0 and j == 0:
                        k = (255, 255, 255)
                    if 0 <= x0 + i < g.tw and 0 <= y0 + j < g.th:
                        px[x0 + i, y0 + j] = k + (255,)
    return img


def animacoes():
    """Segurar em 1ª e 3ª pessoa: os mesmos números do tridente vanilla (o punho fica onde a mão segura a haste)."""
    return {
        "animation.sp.espada.primeira": {"loop": True, "bones": {"espada": {
            "position": [-7.0, -3.0, -2.0], "rotation": [152.0, -9.0, 25.0]}}},
        "animation.sp.espada.terceira": {"loop": True, "bones": {"espada": {
            "position": [1.5, -2.5, -10.5], "rotation": [97.0, -1.5, -49.0]}}},
    }


def controlador():
    return {"controller.animation.sp.espada": {
        "initial_state": "primeira",
        "states": {
            "primeira": {"animations": ["primeira"], "transitions": [{"terceira": "!c.is_first_person"}]},
            "terceira": {"animations": ["terceira"], "transitions": [{"primeira": "c.is_first_person"}]},
        }}}
