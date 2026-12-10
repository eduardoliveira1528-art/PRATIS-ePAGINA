"""Efeitos especiais dos monstros.

Cada criatura recebe partículas próprias presas ao corpo (locators nos ossos):

* aura constante (chamas, geada, névoa sombria, gotas de sangue ou veneno, runas, folhas...);
* rajada no ataque (quando v.attack_time sobe);
* nos chefes, explosões do elemento quando rugem (sp:poder == 2) e conjuram (sp:poder == 3).

As partículas são desenhadas aqui (atlas original) e ligadas por controladores de animação,
então rodam só no cliente, sem custo para o servidor.
"""

import json
import math
import os
import random

from PIL import Image, ImageDraw

NS = "sp"
T = 16          # tamanho de cada desenho no atlas
TILES = ["chama", "brasa", "floco", "cristal", "fumaca", "gota", "runa", "faisca",
         "bolha", "folha", "esporo", "alma", "pena", "poeira", "anel", "estrela"]

# cores (r, g, b) de cada variante
CORES = {
    "fogo": (1.0, 0.55, 0.15), "ouro": (1.0, 0.82, 0.35), "gelo": (0.75, 0.9, 1.0), "sombra": (0.12, 0.08, 0.16),
    "roxo": (0.45, 0.2, 0.6), "sangue": (0.6, 0.03, 0.05), "veneno": (0.45, 0.85, 0.2), "agua": (0.35, 0.6, 0.95),
    "runa": (0.35, 0.95, 1.0), "alma": (0.55, 0.85, 1.0), "alma_verde": (0.5, 1.0, 0.7), "branco": (0.95, 0.95, 1.0),
    "folha": (0.35, 0.65, 0.2), "terra": (0.55, 0.45, 0.32), "pedra": (0.55, 0.55, 0.58), "pena": (0.62, 0.52, 0.4),
    "cinza": (0.4, 0.4, 0.42), "podre": (0.4, 0.5, 0.25),
}

# ---------------------------------------------------------------------------
# Quem tem o quê.  (tipo, cor, ponto)   pontos: cabeca, corpo, pes, mao_r, mao_l, cauda, arma
# ---------------------------------------------------------------------------

FX = {
    "carnical": {"aura": [("gota", "sangue", "cabeca"), ("fumaca", "podre", "corpo")],
                 "ataque": [("respingo", "sangue", "cabeca")]},
    "afogador": {"aura": [("gota", "agua", "cabeca"), ("gota", "agua", "corpo"), ("bolha", "agua", "cabeca")],
                 "ataque": [("respingo", "agua", "mao_r")]},
    "devorador_tumulos": {"aura": [("fumaca", "podre", "pes"), ("esporo", "veneno", "corpo")],
                          "ataque": [("respingo", "veneno", "cabeca")]},
    "espectro": {"aura": [("alma", "alma", "corpo"), ("fumaca", "sombra", "pes")],
                 "ataque": [("explosao", "alma", "mao_r")]},
    "dama_meio_dia": {"aura": [("brilho", "ouro", "corpo"), ("poeira", "ouro", "pes")],
                      "ataque": [("faiscas", "ouro", "arma")]},
    "banshee": {"aura": [("alma", "branco", "cabeca"), ("floco", "gelo", "corpo")],
                "ataque": [("grito", "branco", "cabeca")]},
    "lobisomem": {"aura": [("bafo", "branco", "cabeca"), ("fumaca", "sombra", "pes")],
                  "ataque": [("respingo", "sangue", "mao_r")]},
    "harpia": {"aura": [("pena", "pena", "corpo")], "ataque": [("penas", "pena", "corpo")]},
    "sereia": {"aura": [("gota", "agua", "corpo"), ("bolha", "agua", "cabeca")],
               "ataque": [("respingo", "agua", "mao_r")]},
    "aranha_cripta": {"aura": [("gota", "veneno", "cabeca")], "ataque": [("respingo", "veneno", "cabeca")]},
    "escorpiao_gigante": {"aura": [("gota", "veneno", "cauda"), ("poeira", "terra", "pes")],
                          "ataque": [("respingo", "veneno", "cauda")]},
    "goblin_toca": {"aura": [("poeira", "terra", "pes")], "ataque": [("faiscas", "ouro", "mao_r")]},
    "troll_pedra": {"aura": [("poeira", "pedra", "pes")], "ataque": [("estilhaco", "pedra", "mao_r")]},
    "ciclope": {"aura": [("poeira", "terra", "pes")], "ataque": [("estilhaco", "terra", "mao_r")]},
    "golem_runas": {"aura": [("runa", "runa", "corpo"), ("runa", "runa", "mao_r"), ("runa", "runa", "mao_l")],
                    "ataque": [("explosao", "runa", "mao_r")]},
    "elemental_fogo": {"aura": [("chama", "fogo", "cabeca"), ("chama", "fogo", "mao_r"), ("chama", "fogo", "mao_l"),
                                ("brasa", "fogo", "corpo")],
                       "ataque": [("explosao", "fogo", "mao_r")]},
    "elemental_gelo": {"aura": [("floco", "gelo", "corpo"), ("nevoa", "gelo", "pes"), ("floco", "gelo", "mao_r")],
                       "ataque": [("estilhaco", "gelo", "mao_r")]},
    "morcego_vampiro": {"aura": [("gota", "sangue", "cabeca")], "ataque": [("respingo", "sangue", "cabeca")]},
    "vampiro": {"aura": [("fumaca", "sombra", "pes"), ("gota", "sangue", "cabeca")],
                "ataque": [("respingo", "sangue", "mao_r")]},
    "lobo_sombrio": {"aura": [("fumaca", "sombra", "corpo"), ("bafo", "branco", "cabeca")],
                     "ataque": [("explosao", "sombra", "cabeca")]},
    "cavaleiro_gelido": {"aura": [("floco", "gelo", "corpo"), ("nevoa", "gelo", "pes"), ("floco", "gelo", "arma")],
                         "ataque": [("estilhaco", "gelo", "arma")]},
    "guardiao_bosque": {"aura": [("folha", "folha", "cabeca"), ("esporo", "alma_verde", "corpo")],
                        "ataque": [("folhas", "folha", "mao_r")]},
    "vampiro_ancestral": {"aura": [("fumaca", "sombra", "pes"), ("gota", "sangue", "cabeca"),
                                   ("fumaca", "roxo", "corpo")],
                          "ataque": [("respingo", "sangue", "mao_r")]},
    "rainha_cripta": {"aura": [("gota", "veneno", "cabeca"), ("fumaca", "roxo", "corpo")],
                      "ataque": [("respingo", "veneno", "cabeca")]},
    "rei_espectro": {"aura": [("floco", "gelo", "cabeca"), ("alma", "alma", "corpo"), ("nevoa", "gelo", "pes")],
                     "ataque": [("estilhaco", "gelo", "mao_r")]},
    "renegado": {"aura": [("brasa", "fogo", "mao_l")], "ataque": [("faiscas", "ouro", "mao_r")]},
    "dragao_anciao": {"aura": [("fumaca", "cinza", "cabeca"), ("brasa", "fogo", "cabeca")],
                      "ataque": [("explosao", "fogo", "cabeca")]},
    "serpe": {"aura": [("gota", "veneno", "cauda"), ("gota", "veneno", "cabeca")],
              "ataque": [("respingo", "veneno", "cabeca")]},
    "basilisco": {"aura": [("fumaca", "podre", "cabeca"), ("esporo", "veneno", "corpo")],
                  "ataque": [("explosao", "veneno", "cabeca")]},
    "grifo": {"aura": [("pena", "pena", "corpo")], "ataque": [("penas", "pena", "corpo")]},
}

# elemento usado nas explosões de rugido e conjuração dos chefes
ELEMENTO_CHEFE = {"dragao_anciao": "fogo", "guardiao_bosque": "folha", "vampiro_ancestral": "sangue",
                  "rainha_cripta": "veneno", "rei_espectro": "gelo", "renegado": "fogo"}

# partículas disparadas pelos scripts (impactos, estouro do carniçal)
SCRIPT = [("onda", "pedra"), ("onda", "fogo"), ("onda", "gelo"), ("onda", "folha"), ("onda", "runa"),
          ("respingo", "veneno"), ("respingo", "sangue"), ("nuvem", "veneno")]

# ossos candidatos para cada ponto (o primeiro que existir no modelo)
PONTOS = {
    "cabeca": ["cabeca"],
    "corpo": ["torso", "corpo", "quadril"],
    "pes": ["raiz"],
    "mao_r": ["mao_r", "garra_pinca_r", "mao_f_r", "antebraco_r", "cabeca"],
    "mao_l": ["mao_l", "garra_pinca_l", "mao_f_l", "antebraco_l", "cabeca"],
    "cauda": ["cauda9", "cauda8", "cauda7", "cauda6", "cauda5", "cauda4", "cabeca"],
    "arma": ["espada", "foice", "mao_r"],
}


# ---------------------------------------------------------------------------
# Atlas
# ---------------------------------------------------------------------------

def desenhar_atlas():
    img = Image.new("RGBA", (T * len(TILES), T), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rnd = random.Random(11)

    def ox(nome):
        return TILES.index(nome) * T

    def blob(x0, potencia=1.4, ruido=0.2, escala=1.0):
        m = Image.new("L", (T, T), 0)
        for y in range(T):
            for x in range(T):
                dx, dy = (x - 7.5) / (7.5 * escala), (y - 7.5) / (7.5 * escala)
                r = math.sqrt(dx * dx + dy * dy)
                v = max(0.0, 1 - r) ** potencia * (1 - ruido + ruido * rnd.random())
                m.putpixel((x, y), min(255, int(v * 330)))
        img.paste(Image.new("RGBA", (T, T), (255, 255, 255, 255)), (x0, 0), m)

    # chama: língua de fogo (branca, tingida pela partícula)
    x0 = ox("chama")
    m = Image.new("L", (T, T), 0)
    for y in range(T):
        for x in range(T):
            t = y / (T - 1)                       # 0 topo, 1 base
            larg = 1.2 + 6.0 * math.sin(min(1, t * 1.15) * math.pi * 0.62)
            dx = abs(x - 7.5 - math.sin(t * 5) * 0.8)
            if dx < larg:
                v = (1 - dx / larg) ** 0.6 * (0.55 + 0.45 * t)
                m.putpixel((x, y), min(255, int(v * 300)))
    img.paste(Image.new("RGBA", (T, T), (255, 255, 255, 255)), (x0, 0), m)
    # brasa: ponto quente
    for r, a in ((3, 110), (2, 255)):
        x0 = ox("brasa")
        d.ellipse([x0 + 8 - r, 8 - r, x0 + 8 + r - 1, 8 + r - 1], fill=(255, 255, 255, a))
    # floco de neve
    x0 = ox("floco")
    for k in range(3):
        a = k * math.pi / 3
        dx, dy = math.cos(a) * 6, math.sin(a) * 6
        d.line([(x0 + 7.5 - dx, 7.5 - dy), (x0 + 7.5 + dx, 7.5 + dy)], fill=(255, 255, 255, 255), width=1)
    d.point((x0 + 7, 7), fill=(255, 255, 255, 255))
    # cristal: losango facetado
    x0 = ox("cristal")
    d.polygon([(x0 + 8, 1), (x0 + 12, 8), (x0 + 8, 15), (x0 + 4, 8)], fill=(255, 255, 255, 235))
    d.polygon([(x0 + 8, 1), (x0 + 8, 15), (x0 + 4, 8)], fill=(200, 210, 220, 235))
    # fumaça
    blob(ox("fumaca"), 1.1, 0.35)
    # gota
    x0 = ox("gota")
    d.ellipse([x0 + 5, 7, x0 + 10, 13], fill=(255, 255, 255, 255))
    d.polygon([(x0 + 7.5, 2), (x0 + 10, 9), (x0 + 5, 9)], fill=(255, 255, 255, 255))
    d.point((x0 + 6, 9), fill=(255, 255, 255, 140))
    # runa: glifo angular
    x0 = ox("runa")
    for seg in [((4, 2), (4, 14)), ((4, 4), (11, 8)), ((11, 8), (4, 12)), ((8, 2), (12, 2))]:
        d.line([(x0 + seg[0][0], seg[0][1]), (x0 + seg[1][0], seg[1][1])], fill=(255, 255, 255, 255), width=1)
    # faísca: estrela de 4 pontas
    x0 = ox("faisca")
    d.polygon([(x0 + 8, 1), (x0 + 9, 7), (x0 + 15, 8), (x0 + 9, 9), (x0 + 8, 15), (x0 + 7, 9), (x0 + 1, 8),
               (x0 + 7, 7)], fill=(255, 255, 255, 255))
    # bolha: anel
    x0 = ox("bolha")
    d.ellipse([x0 + 3, 3, x0 + 12, 12], outline=(255, 255, 255, 230))
    d.point((x0 + 5, 5), fill=(255, 255, 255, 255))
    # folha
    x0 = ox("folha")
    d.polygon([(x0 + 2, 13), (x0 + 6, 4), (x0 + 13, 2), (x0 + 11, 9)], fill=(255, 255, 255, 255))
    d.line([(x0 + 2, 13), (x0 + 12, 3)], fill=(200, 200, 200, 255))
    # esporo: bolinha difusa
    blob(ox("esporo"), 2.2, 0.1, 0.6)
    # alma: chama fantasma alongada
    x0 = ox("alma")
    m = Image.new("L", (T, T), 0)
    for y in range(T):
        for x in range(T):
            dx = (x - 7.5) / 4.0
            dy = (y - 9.5) / 6.0
            r = math.sqrt(dx * dx + dy * dy)
            if y < 9:
                r = math.sqrt(dx * dx * (1 + (9 - y) * 0.25) + dy * dy)
            v = max(0.0, 1 - r) ** 1.2
            m.putpixel((x, y), min(255, int(v * 320)))
    img.paste(Image.new("RGBA", (T, T), (255, 255, 255, 255)), (x0, 0), m)
    # pena
    x0 = ox("pena")
    for i in range(10):
        y = 3 + i
        w = 3.2 * math.sin((i + 1) / 11 * math.pi)
        d.line([(x0 + 8 - w, y + 1), (x0 + 8 + w, y - 1)], fill=(255, 255, 255, 240))
    d.line([(x0 + 8, 2), (x0 + 8, 14)], fill=(190, 190, 190, 255))
    # poeira: grão
    blob(ox("poeira"), 1.6, 0.5, 0.7)
    # anel (onda de choque / grito)
    x0 = ox("anel")
    d.ellipse([x0 + 1, 1, x0 + 14, 14], outline=(255, 255, 255, 255), width=2)
    # estrela/brilho suave
    blob(ox("estrela"), 2.5, 0.0)
    x0 = ox("estrela")
    d.line([(x0 + 8, 2), (x0 + 8, 14)], fill=(255, 255, 255, 200))
    d.line([(x0 + 2, 8), (x0 + 14, 8)], fill=(255, 255, 255, 200))
    return img


# ---------------------------------------------------------------------------
# Partículas
# ---------------------------------------------------------------------------

def _uv(tile):
    return {"texture_width": T * len(TILES), "texture_height": T, "uv": [TILES.index(tile) * T, 0],
            "uv_size": [T, T]}


def _cor(cor, alfa="1", escurece=0.0):
    """Cor que escurece e some ao longo da vida."""
    r, g, b = CORES[cor]
    vida = "(v.particle_age / v.particle_lifetime)"
    if escurece:
        return [f"{r} * (1 - {escurece} * {vida})", f"{g} * (1 - {escurece} * {vida})",
                f"{b} * (1 - {escurece} * {vida})", alfa]
    return [r, g, b, alfa]


SUMIR = "math.clamp((1 - v.particle_age / v.particle_lifetime) * 2.5, 0, 1)"
PISCA = "math.clamp(math.sin(v.particle_age / v.particle_lifetime * 180) * 1.6, 0, 1)"

# tipo -> (tile, material, iluminada, contínuo?, parâmetros)
TIPOS = {
    # auras (contínuas)
    "chama": dict(tile="chama", mat="blend", luz=False, taxa=14, vida=0.7, tam=(0.22, 0.3), caixa=0.25,
                  vel=0.6, acel=[0, 1.6, 0], arrasto=1.5, alfa=SUMIR, escurece=0.5),
    "brasa": dict(tile="brasa", mat="blend", luz=False, taxa=6, vida=1.4, tam=(0.05, 0.05), caixa=0.5,
                  vel=0.8, acel=["math.sin(v.particle_age*300)*0.6", 1.2, "math.cos(v.particle_age*300)*0.6"],
                  arrasto=1, alfa=PISCA),
    "floco": dict(tile="floco", mat="alpha", luz=True, taxa=5, vida=2.0, tam=(0.08, 0.08), caixa=0.5,
                  vel=0.2, acel=["math.sin(v.particle_age*120)*0.3", -0.5, 0], arrasto=1.2, alfa=SUMIR, gira=True),
    "fumaca": dict(tile="fumaca", mat="alpha", luz=True, taxa=5, vida=1.8, tam=(0.35, 0.6), caixa=0.4,
                   vel=0.15, acel=[0, 0.5, 0], arrasto=1.0, alfa=f"{PISCA} * 0.55", cresce=True),
    "nevoa": dict(tile="fumaca", mat="blend", luz=True, taxa=4, vida=2.4, tam=(0.6, 1.0), caixa=0.7,
                  vel=0.2, acel=[0, -0.05, 0], arrasto=0.8, alfa=f"{PISCA} * 0.35", cresce=True),
    "gota": dict(tile="gota", mat="alpha", luz=True, taxa=2, vida=1.0, tam=(0.06, 0.08), caixa=0.25,
                 vel=0.0, acel=[0, -9, 0], arrasto=0.2, alfa=1),
    "bolha": dict(tile="bolha", mat="alpha", luz=True, taxa=2, vida=1.6, tam=(0.07, 0.07), caixa=0.3,
                  vel=0.2, acel=["math.sin(v.particle_age*200)*0.3", 0.6, 0], arrasto=1.0, alfa=SUMIR),
    "alma": dict(tile="alma", mat="blend", luz=False, taxa=5, vida=1.6, tam=(0.16, 0.22), caixa=0.4,
                 vel=0.3, acel=["math.sin(v.particle_age*160+v.particle_random_1*360)*0.5", 0.9, 0], arrasto=1.2,
                 alfa=f"{PISCA} * 0.85"),
    "brilho": dict(tile="estrela", mat="blend", luz=False, taxa=6, vida=1.2, tam=(0.1, 0.1), caixa=0.6,
                   vel=0.3, acel=[0, 0.3, 0], arrasto=1.0, alfa=PISCA),
    "poeira": dict(tile="poeira", mat="alpha", luz=True, taxa=3, vida=1.0, tam=(0.12, 0.18), caixa=0.6,
                   vel=0.6, acel=[0, 0.4, 0], arrasto=2.0, alfa=f"{SUMIR} * 0.7", cresce=True, chao=True),
    "esporo": dict(tile="esporo", mat="blend", luz=False, taxa=4, vida=2.2, tam=(0.06, 0.06), caixa=0.6,
                   vel=0.2, acel=["math.sin(v.particle_age*100+v.particle_random_1*360)*0.3", 0.25, 0],
                   arrasto=1.0, alfa=PISCA),
    "runa": dict(tile="runa", mat="blend", luz=False, taxa=3, vida=1.6, tam=(0.14, 0.14), caixa=0.35,
                 vel=0.15, acel=[0, 0.5, 0], arrasto=1.0, alfa=PISCA),
    "folha": dict(tile="folha", mat="alpha", luz=True, taxa=2, vida=3.0, tam=(0.1, 0.1), caixa=0.8,
                  vel=0.1, acel=["math.sin(v.particle_age*110)*0.8", -0.4, "math.cos(v.particle_age*90)*0.6"],
                  arrasto=1.2, alfa=SUMIR, gira=True),
    "pena": dict(tile="pena", mat="alpha", luz=True, taxa=1, vida=3.0, tam=(0.12, 0.12), caixa=0.5,
                 vel=0.1, acel=["math.sin(v.particle_age*90)*0.6", -0.35, "math.cos(v.particle_age*80)*0.5"],
                 arrasto=1.2, alfa=SUMIR, gira=True),
    "bafo": dict(tile="fumaca", mat="blend", luz=True, taxa=2, vida=1.0, tam=(0.15, 0.25), caixa=0.1,
                 vel=0.4, acel=[0, 0.3, 0], arrasto=1.5, alfa=f"{PISCA} * 0.4", cresce=True),
    # rajadas (uma vez, no ataque / poder)
    "respingo": dict(tile="gota", mat="alpha", luz=True, rajada=14, vida=0.8, tam=(0.07, 0.09), caixa=0.2,
                     vel=3.5, acel=[0, -12, 0], arrasto=0.5, alfa=1),
    "explosao": dict(tile="estrela", mat="blend", luz=False, rajada=22, vida=0.6, tam=(0.2, 0.3), caixa=0.2,
                     vel=4.0, acel=[0, 0, 0], arrasto=4.0, alfa=SUMIR, cresce=True),
    "faiscas": dict(tile="faisca", mat="blend", luz=False, rajada=16, vida=0.45, tam=(0.08, 0.08), caixa=0.15,
                    vel=5.0, acel=[0, -6, 0], arrasto=2.0, alfa=SUMIR),
    "estilhaco": dict(tile="cristal", mat="alpha", luz=True, rajada=16, vida=0.9, tam=(0.1, 0.14), caixa=0.25,
                      vel=4.5, acel=[0, -14, 0], arrasto=0.8, alfa=SUMIR, gira=True),
    "grito": dict(tile="anel", mat="blend", luz=False, rajada=4, vida=0.8, tam=(0.4, 0.4), caixa=0.05,
                  vel=1.5, acel=[0, 0, 0], arrasto=0.5, alfa=SUMIR, cresce=True, cresce_muito=True),
    "penas": dict(tile="pena", mat="alpha", luz=True, rajada=10, vida=1.6, tam=(0.12, 0.12), caixa=0.4,
                  vel=2.5, acel=[0, -1.5, 0], arrasto=2.0, alfa=SUMIR, gira=True),
    "folhas": dict(tile="folha", mat="alpha", luz=True, rajada=14, vida=1.6, tam=(0.12, 0.12), caixa=0.4,
                   vel=3.0, acel=[0, -2.0, 0], arrasto=2.0, alfa=SUMIR, gira=True),
    # explosão grande dos chefes (rugido / conjuração)
    "onda": dict(tile="estrela", mat="blend", luz=False, rajada=60, vida=1.2, tam=(0.3, 0.45), caixa=0.5,
                 vel=9.0, acel=[0, 1.0, 0], arrasto=3.0, alfa=SUMIR, cresce=True, plano=True),
    # nuvem que dura um pouco (disparada pelo script)
    "nuvem": dict(tile="fumaca", mat="alpha", luz=True, taxa=18, vida=1.4, tam=(0.5, 0.9), caixa=1.4,
                  vel=0.3, acel=[0, 0.25, 0], arrasto=1.0, alfa=f"{PISCA} * 0.6", cresce=True, chao=True,
                  uma_vez=1.0),
    "coluna": dict(tile="estrela", mat="blend", luz=False, taxa=40, vida=1.0, tam=(0.15, 0.25), caixa=1.6,
                   vel=1.0, acel=[0, 5.0, 0], arrasto=1.0, alfa=PISCA, chao=True),
}


def particula(tipo, cor):
    p = TIPOS[tipo]
    comps = {}
    if p.get("rajada"):
        comps["minecraft:emitter_rate_instant"] = {"num_particles": p["rajada"]}
        comps["minecraft:emitter_lifetime_once"] = {"active_time": 0.1}
    else:
        comps["minecraft:emitter_rate_steady"] = {"spawn_rate": p["taxa"],
                                                  "max_particles": int(p["taxa"] * p["vida"] * 1.5) + 4}
        if p.get("uma_vez"):
            comps["minecraft:emitter_lifetime_once"] = {"active_time": p["uma_vez"]}
        else:
            comps["minecraft:emitter_lifetime_expression"] = {"activation_expression": 1,
                                                              "expiration_expression": 0}
    c = p["caixa"]
    if p.get("plano"):
        comps["minecraft:emitter_shape_disc"] = {"offset": [0, 0.2, 0], "radius": c, "plane_normal": "y",
                                                 "direction": "outwards"}
    elif p.get("chao"):
        comps["minecraft:emitter_shape_disc"] = {"offset": [0, 0.05, 0], "radius": c, "plane_normal": "y",
                                                 "direction": "outwards"}
    else:
        comps["minecraft:emitter_shape_sphere"] = {"radius": c, "direction": "outwards"}
    comps["minecraft:particle_lifetime_expression"] = {"max_lifetime": f"{p['vida']} * (0.7 + v.particle_random_1 * 0.6)"}
    comps["minecraft:particle_initial_speed"] = f"{p['vel']} * (0.6 + v.particle_random_2 * 0.8)"
    comps["minecraft:particle_motion_dynamic"] = {"linear_acceleration": p["acel"],
                                                  "linear_drag_coefficient": p["arrasto"]}
    if p.get("gira"):
        comps["minecraft:particle_initial_spin"] = {"rotation": "math.random(0, 360)",
                                                    "rotation_rate": "math.random(-200, 200)"}
    a, b = p["tam"]
    base = f"({a} + v.particle_random_3 * {b - a})"
    if p.get("cresce_muito"):
        tam = f"{base} * (1 + v.particle_age / v.particle_lifetime * 6)"
    elif p.get("cresce"):
        tam = f"{base} * (1 + v.particle_age / v.particle_lifetime * 1.2)"
    else:
        tam = base
    comps["minecraft:particle_appearance_billboard"] = {
        "size": [tam, tam], "facing_camera_mode": "lookat_xyz" if p.get("cresce_muito") else "rotate_xyz",
        "uv": _uv(p["tile"]),
    }
    comps["minecraft:particle_appearance_tinting"] = {"color": _cor(cor, str(p["alfa"]), p.get("escurece", 0.0))}
    if p["luz"]:
        comps["minecraft:particle_appearance_lighting"] = {}
    return {
        "format_version": "1.10.0",
        "particle_effect": {
            "description": {
                "identifier": f"{NS}:fx_{tipo}_{cor}",
                "basic_render_parameters": {"material": "particles_blend" if p["mat"] == "blend" else "particles_alpha",
                                            "texture": "textures/particle/sp_efeitos"},
            },
            "components": comps,
        },
    }


# ---------------------------------------------------------------------------
# Locators nos modelos
# ---------------------------------------------------------------------------

def _centro_osso(osso):
    cubos = osso.get("cubes") or []
    if not cubos:
        return list(osso.get("pivot", [0, 0, 0]))
    mn = [1e9] * 3
    mx = [-1e9] * 3
    for c in cubos:
        o, s = c["origin"], c["size"]
        for i in range(3):
            mn[i] = min(mn[i], o[i])
            mx[i] = max(mx[i], o[i] + s[i])
    return [round((mn[i] + mx[i]) / 2, 3) for i in range(3)]


def _ponta_osso(osso):
    """Ponto mais distante do pivô (ponta da cauda, da arma, da mão)."""
    cubos = osso.get("cubes") or []
    piv = osso.get("pivot", [0, 0, 0])
    melhor, dm = list(piv), -1
    for c in cubos:
        o, s = c["origin"], c["size"]
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    p = [o[0] + s[0] * dx, o[1] + s[1] * dy, o[2] + s[2] * dz]
                    d = sum((p[i] - piv[i]) ** 2 for i in range(3))
                    if d > dm:
                        melhor, dm = p, d
    return [round(v, 3) for v in melhor]


def por_locators(caminho_geo, pontos_usados):
    """Acrescenta locators fx_* nos ossos do modelo. Devolve o conjunto de pontos criados."""
    with open(caminho_geo, encoding="utf-8") as f:
        geo = json.load(f)
    g = geo["minecraft:geometry"][0]
    ossos = {b["name"]: b for b in g["bones"]}
    criados = set()
    for ponto in pontos_usados:
        for nome in PONTOS[ponto]:
            if nome in ossos:
                b = ossos[nome]
                if ponto == "pes":
                    pos = [0, 0, 0]
                elif ponto in ("cauda", "arma"):
                    pos = _ponta_osso(b)
                else:
                    pos = _centro_osso(b)
                b.setdefault("locators", {})[f"fx_{ponto}"] = pos
                criados.add(ponto)
                break
    with open(caminho_geo, "w", encoding="utf-8") as f:
        json.dump(geo, f, ensure_ascii=False, indent=2)
    return criados


# ---------------------------------------------------------------------------
# Geração
# ---------------------------------------------------------------------------

def _escrever(caminho, dados):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)


def gerar(RP, monstros):
    """Pós-processa os modelos e entidades cliente já escritos em RP. Devolve contagens."""
    os.makedirs(os.path.join(RP, "textures", "particle"), exist_ok=True)
    desenhar_atlas().save(os.path.join(RP, "textures", "particle", "sp_efeitos.png"))
    particulas = set()
    controles = {}
    n = 0
    for mon in monstros:
        mid = mon["id"]
        fx = FX.get(mid)
        if not fx:
            continue
        ent = os.path.join(RP, "entity", f"{mid}.entity.json")
        with open(ent, encoding="utf-8") as f:
            cli = json.load(f)
        desc = cli["minecraft:client_entity"]["description"]
        geo_id = desc["geometry"]["default"].split(".")[-1]
        geo = os.path.join(RP, "models", "entity", f"{geo_id}.geo.json")
        chefe = mid in ELEMENTO_CHEFE
        usados = {p for _, _, p in fx["aura"] + fx["ataque"]} | ({"pes", "cabeca"} if chefe else set())
        criados = por_locators(geo, usados)
        efeitos = {}

        def efeito(tipo, cor, ponto):
            pid = f"fx_{tipo}_{cor}"
            particulas.add((tipo, cor))
            efeitos[pid] = f"{NS}:{pid}"
            e = {"effect": pid}
            if ponto in criados:
                e["locator"] = f"fx_{ponto}"
            return e

        aura = [efeito(*a) for a in fx["aura"]]
        ataque = [efeito(*a) for a in fx["ataque"]]
        estados_aura = {"default": {"particle_effects": aura}}
        estados_ataque = {
            "default": {"transitions": [{"golpe": "v.attack_time > 0.05"}]},
            "golpe": {"particle_effects": ataque, "transitions": [{"default": "v.attack_time <= 0.05"}],
                      "blend_transition": 0.1},
        }
        ctl = {f"controller.animation.sp.fx.{mid}.aura": {"initial_state": "default", "states": estados_aura},
               f"controller.animation.sp.fx.{mid}.ataque": {"initial_state": "default", "states": estados_ataque}}
        nomes = {"fx_aura": f"controller.animation.sp.fx.{mid}.aura",
                 "fx_ataque": f"controller.animation.sp.fx.{mid}.ataque"}
        if chefe:
            el = ELEMENTO_CHEFE[mid]
            ctl[f"controller.animation.sp.fx.{mid}.poder"] = {"initial_state": "default", "states": {
                "default": {"transitions": [{"ruge": "q.property('sp:poder') == 2"},
                                            {"conjura": "q.property('sp:poder') == 3"}]},
                "ruge": {"particle_effects": [efeito("onda", el, "pes"), efeito("explosao", el, "cabeca")],
                         "transitions": [{"default": "q.property('sp:poder') != 2"}]},
                "conjura": {"particle_effects": [efeito("coluna", el, "pes")],
                            "transitions": [{"default": "q.property('sp:poder') != 3"}]},
            }}
            nomes["fx_poder"] = f"controller.animation.sp.fx.{mid}.poder"
        controles.update(ctl)
        desc.setdefault("particle_effects", {}).update(efeitos)
        desc.setdefault("animations", {}).update(nomes)
        desc.setdefault("scripts", {}).setdefault("animate", []).extend(nomes.keys())
        _escrever(ent, cli)
        n += 1
    particulas.update(SCRIPT)
    for tipo, cor in sorted(particulas):
        _escrever(os.path.join(RP, "particles", f"fx_{tipo}_{cor}.particle.json"), particula(tipo, cor))
    _escrever(os.path.join(RP, "animation_controllers", "sp_efeitos.animation_controllers.json"),
              {"format_version": "1.10.0", "animation_controllers": controles})
    return {"monstros": n, "particulas": len(particulas)}


def folha_atlas(caminho):
    img = desenhar_atlas()
    fundo = Image.new("RGBA", img.size, (30, 34, 44, 255))
    fundo.alpha_composite(img)
    fundo.resize((img.width * 4, img.height * 4), Image.NEAREST).save(caminho)
