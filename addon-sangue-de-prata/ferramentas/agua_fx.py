"""Efeitos de água e natureza (originais): espuma na praia, cristas de onda, rastro de nado e de barco,
respingo de mergulho, anéis na água, peixes saltando e folhas caindo.

Gera RP/textures/particle/sp_agua.png e RP/particles/agua_*.particle.json.
O script agua.js decide onde e quando cada um aparece.
"""
import json
import os
import random

from PIL import Image

T = 16
TILES = ["espuma", "quadrado", "anel", "folha", "gota", "espuma2"]
TEX = "textures/particle/sp_agua"


def _atlas():
    img = Image.new("RGBA", (T * len(TILES), T), (0, 0, 0, 0))
    px = img.load()
    rnd = random.Random(7)

    def ox(n):
        return TILES.index(n) * T

    # espuma: aglomerado de pixels brancos irregular, mais denso no meio
    for nome, dens in (("espuma", 0.75), ("espuma2", 0.5)):
        x0 = ox(nome)
        for y in range(T):
            for x in range(T):
                d = ((x - 7.5) ** 2 + (y - 7.5) ** 2) ** 0.5 / 8
                if rnd.random() < dens * max(0.0, 1 - d) ** 0.7:
                    a = 255 if d < .55 else 200
                    px[x0 + x, y] = (255, 255, 255, a)
    # quadrado sólido (bloquinho de água/espuma)
    x0 = ox("quadrado")
    for y in range(3, 13):
        for x in range(3, 13):
            borda = x in (3, 12) or y in (3, 12)
            px[x0 + x, y] = (235, 248, 255, 255) if borda else (255, 255, 255, 255)
    # anel pixelado
    x0 = ox("anel")
    for y in range(T):
        for x in range(T):
            d = ((x - 7.5) ** 2 + (y - 7.5) ** 2) ** 0.5
            if 5.6 <= d <= 7.4:
                px[x0 + x, y] = (255, 255, 255, 255)
    # folha (branca, tingida pelo script com a cor da árvore)
    x0 = ox("folha")
    for y in range(T):
        for x in range(T):
            u, v = (x - 7.5) / 6.5, (y - 7.5) / 3.6
            r = ((u + v * 0.6) ** 2 + (v - u * 0.6) ** 2 * 0.0)
            if (x - 7.5) ** 2 / 36 + ((y - 7.5) - (x - 7.5) * 0.5) ** 2 / 9 <= 1:
                tom = 255 if (x + y) % 5 else 205
                px[x0 + x, y] = (tom, tom, tom, 255)
    for k in range(4, 12):  # nervura
        px[x0 + k, int(7.5 + (k - 7.5) * 0.5)] = (190, 190, 190, 255)
    # gota
    x0 = ox("gota")
    for y in range(4, 13):
        for x in range(5, 11):
            if (x - 7.5) ** 2 / 7 + (y - 9) ** 2 / 14 <= 1:
                px[x0 + x, y] = (255, 255, 255, 255)
    return img


def _uv(tile):
    return {"texture_width": T * len(TILES), "texture_height": T, "uv": [TILES.index(tile) * T, 0], "uv_size": [T, T]}


VIDA = "(v.particle_age / v.particle_lifetime)"
SOME = f"math.clamp((1 - {VIDA}) * 2.2, 0, 1)"
SURGE_SOME = f"math.clamp(math.sin({VIDA} * 180) * 1.8, 0, 1)"


def _p(ident, comps, mat="particles_alpha"):
    return {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": "sp:" + ident, "basic_render_parameters": {"material": mat, "texture": TEX}},
        "components": comps}}


def _plano(tam, tile, cor, alfa, cresce=0.0, gira=False):
    t = f"({tam[0]} + v.particle_random_3 * {tam[1] - tam[0]})"
    if cresce:
        t = f"{t} * (1 + {VIDA} * {cresce})"
    c = {"minecraft:particle_appearance_billboard": {"size": [t, t], "facing_camera_mode": "emitter_transform_xz",
                                                     "uv": _uv(tile)},
         "minecraft:particle_appearance_tinting": {"color": cor + [alfa]},
         "minecraft:particle_appearance_lighting": {}}
    if gira:
        c["minecraft:particle_initial_spin"] = {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-20, 20)"}
    return c


AGUA_CLARA = [0.82, 0.95, 1.0]
BRANCO = [1.0, 1.0, 1.0]


def particulas():
    out = {}
    # espuma parada na beira d'água: bolinhas que surgem, flutuam e somem
    out["agua_espuma"] = _p("agua_espuma", {
        "minecraft:emitter_rate_instant": {"num_particles": "3 + math.random(0, 3)"},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_disc": {"radius": 0.55, "plane_normal": "y", "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "1.6 + v.particle_random_1 * 1.4"},
        "minecraft:particle_initial_speed": 0.08,
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 0.6},
        **_plano((0.18, 0.4), "espuma", BRANCO, SURGE_SOME, gira=True),
    })
    # crista de onda: fileira de bloquinhos claros que corre até a praia (variable.dx / variable.dz = direção)
    out["agua_crista"] = _p("agua_crista", {
        "minecraft:emitter_rate_instant": {"num_particles": 14},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_box": {"half_dimensions": [1.8, 0, 1.8], "direction": [0, 0, 0]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "1.8 + v.particle_random_1 * 0.6"},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_motion_parametric": {"relative_position": [
            f"variable.dx * {VIDA} * 3.2", "math.sin(" + VIDA + " * 180) * 0.12", f"variable.dz * {VIDA} * 3.2"]},
        **_plano((0.22, 0.42), "quadrado", AGUA_CLARA, SURGE_SOME),
    }, "particles_blend")
    # rastro (nado, barco): espuma que se abre para os lados e some
    out["agua_rastro"] = _p("agua_rastro", {
        "minecraft:emitter_rate_instant": {"num_particles": 6},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_disc": {"radius": 0.35, "plane_normal": "y", "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "1.2 + v.particle_random_1"},
        "minecraft:particle_initial_speed": "0.6 + v.particle_random_2 * 0.5",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 2.2},
        **_plano((0.25, 0.45), "espuma2", BRANCO, f"{SOME} * 0.95", cresce=0.6, gira=True),
    })
    # mergulho: coluna de gotas + coroa de espuma
    out["agua_mergulho"] = _p("agua_mergulho", {
        "minecraft:emitter_rate_instant": {"num_particles": 34},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_disc": {"radius": 0.5, "plane_normal": "y", "direction": [
            "math.random(-0.35, 0.35)", 1, "math.random(-0.35, 0.35)"]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "0.7 + v.particle_random_1 * 0.6"},
        "minecraft:particle_initial_speed": "variable.forca * (4 + v.particle_random_2 * 4)",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -16, 0], "linear_drag_coefficient": 0.6},
        "minecraft:particle_appearance_billboard": {"size": ["0.12 + v.particle_random_3 * 0.12"] * 2,
                                                    "facing_camera_mode": "rotate_xyz", "uv": _uv("quadrado")},
        "minecraft:particle_appearance_tinting": {"color": AGUA_CLARA + ["1"]},
        "minecraft:particle_appearance_lighting": {},
    })
    # anel que se abre na superfície (chuva, peixe, pedra)
    out["agua_anel"] = _p("agua_anel", {
        "minecraft:emitter_rate_instant": {"num_particles": 1},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_point": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": 1.1},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_motion_dynamic": {},
        **_plano((0.4, 0.5), "anel", BRANCO, f"{SOME} * 0.9", cresce="variable.tam * 3"),
    })
    # folha caindo, com cor da árvore (variable.r, variable.g, variable.b)
    out["folha_caindo"] = _p("folha_caindo", {
        "minecraft:emitter_rate_instant": {"num_particles": 1},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_point": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "6 + v.particle_random_1 * 3"},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [
            "math.sin(v.particle_age * 140 + v.particle_random_2 * 360) * 1.4 + 0.4", -0.9,
            "math.cos(v.particle_age * 95 + v.particle_random_2 * 360) * 1.1"], "linear_drag_coefficient": 1.6},
        "minecraft:particle_motion_collision": {"collision_radius": 0.05, "coefficient_of_restitution": 0,
                                                "collision_drag": 10},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-160, 160)"},
        "minecraft:particle_appearance_billboard": {"size": ["0.12 + v.particle_random_3 * 0.05"] * 2,
                                                    "facing_camera_mode": "rotate_xyz", "uv": _uv("folha")},
        "minecraft:particle_appearance_tinting": {"color": ["variable.r", "variable.g", "variable.b",
                                                            "math.clamp((v.particle_lifetime - v.particle_age) * 2, 0, 1)"]},
        "minecraft:particle_appearance_lighting": {},
    })
    # gotinhas que o peixe espalha ao saltar
    out["agua_gotas"] = _p("agua_gotas", {
        "minecraft:emitter_rate_instant": {"num_particles": 12},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_sphere": {"radius": 0.25, "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "0.6 + v.particle_random_1 * 0.4"},
        "minecraft:particle_initial_speed": "2 + v.particle_random_2 * 2",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -14, 0], "linear_drag_coefficient": 0.4},
        "minecraft:particle_appearance_billboard": {"size": ["0.07 + v.particle_random_3 * 0.05"] * 2,
                                                    "facing_camera_mode": "rotate_xyz", "uv": _uv("gota")},
        "minecraft:particle_appearance_tinting": {"color": AGUA_CLARA + ["1"]},
        "minecraft:particle_appearance_lighting": {},
    })
    return out


def gerar(RP):
    os.makedirs(os.path.join(RP, "textures", "particle"), exist_ok=True)
    _atlas().save(os.path.join(RP, TEX + ".png"))
    os.makedirs(os.path.join(RP, "particles"), exist_ok=True)
    ps = particulas()
    for nome, dados in ps.items():
        with open(os.path.join(RP, "particles", nome + ".particle.json"), "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)
    return len(ps)
