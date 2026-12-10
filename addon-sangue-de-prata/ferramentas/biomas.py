"""Biomas de Ermeria.

Cada bioma vanilla de terra firme é trocado (minecraft:replace_biomes) por um bioma próprio
de Ermeria. O relevo, o clima e as tags de cada bioma substituído são mantidos: as montanhas
continuam montanhas, e as regras de criaturas, árvores e estruturas que dependem de tags
seguem funcionando. O que muda é o visual e a decoração:

* céu, névoa colorida (de longe o mundo ganha um "tom" de cada região), cor da água,
  da grama e das folhas;
* superfície com manchas próprias (podzol, terra grossa, lama, cascalho, areia vermelha...);
* decoração em cima da vegetação vanilla: flores, pedregulhos, troncos caídos, cogumelos,
  arbustos, pilares de arenito, blocos de gelo;
* partículas de ambiente (folhas caindo, vaga-lumes, pólen, névoa rasteira, poeira, neve,
  esporos), emitidas por um marcador invisível que nasce perto do jogador em cada bioma.

Tudo usa só blocos vanilla e desenhos originais.
"""

import json
import math
import os
import random

from PIL import Image, ImageDraw

from biomas_vanilla import VANILLA

NS = "sp"
FMT_BIOMA = "1.21.110"
FMT_CLIENTE = "1.21.60"
FMT_FEATURE = "1.13.0"

# ---------------------------------------------------------------------------
# Partículas de ambiente
# ---------------------------------------------------------------------------

# tile do atlas (16x16 cada, 8 por linha), se é iluminada pelo mundo, se só nasce à noite
PARTICULAS = {
    "folhas_prata": {"tile": 0, "luz": True, "noite": None},
    "folhas_ouro": {"tile": 1, "luz": True, "noite": None},
    "vagalumes": {"tile": 2, "luz": False, "noite": True},
    "polen": {"tile": 3, "luz": True, "noite": False},
    "nevoa": {"tile": 4, "luz": True, "noite": None},
    "poeira": {"tile": 5, "luz": True, "noite": None},
    "neve": {"tile": 6, "luz": True, "noite": None},
    "esporos": {"tile": 7, "luz": False, "noite": None},
}

NOMES_PART = {"folhas_prata": "folhas prateadas", "folhas_ouro": "folhas douradas", "vagalumes": "vaga-lumes",
              "polen": "pólen", "nevoa": "névoa rasteira", "poeira": "poeira ao vento", "neve": "neve fina",
              "esporos": "esporos"}

# ---------------------------------------------------------------------------
# Biomas
# ---------------------------------------------------------------------------
# decor: (tipo, parâmetros, tentativas por chunk, chance 1/n)

COARSE = {"name": "minecraft:dirt", "states": {"dirt_type": "coarse"}}

BIOMAS = [
    {
        "id": "campos_ermeria", "nome": "Campos de Ermeria",
        "alvos": ["plains", "sunflower_plains"],
        "ceu": "#8CC3F2", "nevoa": "#F0E2B6", "nevoa_dist": (-70, 380), "agua": "#3E9BD6",
        "grama": "#A9C45A", "folhagem": "#8DB04A", "musica": "meadow",
        "amb": ["polen", "vagalumes"],
        "ajustes": [],
        "decor": [
            ("flores", ["minecraft:dandelion", "minecraft:poppy", "minecraft:oxeye_daisy",
                        "minecraft:cornflower", "minecraft:azure_bluet"], 3, 1),
            ("tapete", "minecraft:wildflowers", 2, 1),
            ("pedregulho", ["minecraft:cobblestone", "minecraft:mossy_cobblestone"], 1, 6),
            ("feno", "minecraft:hay_block", 1, 14),
        ],
    },
    {
        "id": "bosque_prata", "nome": "Bosque de Prata",
        "alvos": ["birch_forest", "birch_forest_hills", "birch_forest_mutated"],
        "ceu": "#A9C8E8", "nevoa": "#DCE5EE", "nevoa_dist": (-60, 300), "agua": "#5BA4C9",
        "grama": "#AFC6A2", "folhagem": "#C6D6C0", "musica": "birch_forest",
        "amb": ["folhas_prata"],
        "ajustes": [],
        "decor": [
            ("flores", ["minecraft:lily_of_the_valley", "minecraft:oxeye_daisy", "minecraft:azure_bluet",
                        "minecraft:white_tulip"], 3, 1),
            ("tapete", "minecraft:leaf_litter", 3, 1),
            ("tronco", "minecraft:birch_log", 1, 3),
            ("pedregulho", ["minecraft:mossy_cobblestone", "minecraft:diorite"], 1, 5),
        ],
    },
    {
        "id": "mata_antiga", "nome": "Mata Antiga",
        "alvos": ["forest", "forest_hills"],
        "ceu": "#87B5E6", "nevoa": "#C8D8AE", "nevoa_dist": (-50, 280), "agua": "#2F7FB8",
        "grama": "#6E9A3A", "folhagem": "#4E7F2A", "musica": "forest",
        "amb": ["folhas_ouro", "vagalumes"],
        "ajustes": [("minecraft:podzol", 0.08, (0.35, 1.0)), ("minecraft:moss_block", 0.11, (0.55, 1.0))],
        "decor": [
            ("tronco", "minecraft:oak_log", 2, 2),
            ("planta", ["minecraft:fern", "minecraft:brown_mushroom", "minecraft:red_mushroom"], 3, 1),
            ("tapete", "minecraft:leaf_litter", 3, 1),
            ("pedregulho", ["minecraft:mossy_cobblestone", "minecraft:cobblestone", "minecraft:moss_block"], 1, 4),
        ],
    },
    {
        "id": "floresta_sombria", "nome": "Floresta Sombria",
        "alvos": ["roofed_forest", "roofed_forest_mutated"],
        "ceu": "#6C7A88", "nevoa": "#3F4A45", "nevoa_dist": (-12, 88), "agua": "#2E4F4A",
        "grama": "#4F6B3A", "folhagem": "#3C5530", "musica": "roofed_forest",
        "amb": ["nevoa", "esporos"], "som": "ambient.cave",
        "ajustes": [("minecraft:podzol", 0.09, (0.2, 1.0)), ("minecraft:moss_block", 0.13, (0.5, 1.0))],
        "decor": [
            ("planta", ["minecraft:brown_mushroom", "minecraft:red_mushroom", "minecraft:fern"], 4, 1),
            ("tapete", "minecraft:moss_carpet", 2, 1),
            ("teia", "minecraft:web", 1, 3),
            ("pilar", "minecraft:mossy_cobblestone", 1, 5),
            ("tronco", "minecraft:dark_oak_log", 1, 3),
        ],
    },
    {
        "id": "taiga_cinzenta", "nome": "Taiga Cinzenta",
        "alvos": ["taiga", "taiga_hills", "taiga_mutated", "mega_taiga", "mega_taiga_hills", "redwood_taiga_mutated"],
        "ceu": "#9DB2C6", "nevoa": "#B7C1C7", "nevoa_dist": (-40, 240), "agua": "#3D6E8F",
        "grama": "#7E8F68", "folhagem": "#5E7454", "musica": "mega_taiga",
        "amb": ["nevoa"],
        "ajustes": [("minecraft:podzol", 0.07, (0.15, 1.0)), (COARSE, 0.1, (0.5, 1.0))],
        "decor": [
            ("arbusto", "minecraft:sweet_berry_bush", 1, 2),
            ("tronco", "minecraft:spruce_log", 1, 2),
            ("planta", ["minecraft:fern", "minecraft:brown_mushroom"], 3, 1),
            ("pedregulho", ["minecraft:mossy_cobblestone", "minecraft:andesite", "minecraft:cobblestone"], 1, 3),
        ],
    },
    {
        "id": "pinhal_geada", "nome": "Pinhal da Geada",
        "alvos": ["cold_taiga", "cold_taiga_hills"],
        "ceu": "#B4C8DC", "nevoa": "#DCE6F0", "nevoa_dist": (-50, 220), "agua": "#3A6F9E",
        "grama": "#7FA090", "folhagem": "#5F806E", "musica": "grove",
        "amb": ["neve"],
        "ajustes": [],
        "decor": [
            ("tronco", "minecraft:spruce_log", 1, 3),
            ("pedregulho", ["minecraft:packed_ice", "minecraft:andesite", "minecraft:cobblestone"], 1, 4),
        ],
    },
    {
        "id": "charneca_uivante", "nome": "Charneca Uivante",
        "alvos": ["extreme_hills", "extreme_hills_edge", "extreme_hills_mutated", "extreme_hills_plus_trees",
                  "extreme_hills_plus_trees_mutated"],
        "ceu": "#93A8BF", "nevoa": "#B9B4A6", "nevoa_dist": (-50, 300), "agua": "#3F6C8C",
        "grama": "#8C9A5E", "folhagem": "#6C7F48", "musica": "stony_peaks",
        "amb": ["poeira"],
        "ajustes": [(COARSE, 0.09, (0.3, 1.0)), ("minecraft:gravel", 0.13, (0.62, 1.0))],
        "decor": [
            ("flores", ["minecraft:allium", "minecraft:azure_bluet", "minecraft:cornflower"], 2, 1),
            ("pedregulho", ["minecraft:stone", "minecraft:andesite", "minecraft:mossy_cobblestone"], 2, 2),
        ],
    },
    {
        "id": "pantano_brumas", "nome": "Pântano das Brumas",
        "alvos": ["swampland", "mangrove_swamp"],
        "ceu": "#7E8F86", "nevoa": "#6E7E69", "nevoa_dist": (-10, 76), "agua": "#3B4F3A", "agua_opac": 0.85,
        "grama": "#5E6E3A", "folhagem": "#4D5E2E", "musica": "swampland",
        "amb": ["nevoa", "vagalumes"], "som": "ambient.cave",
        "ajustes": [("minecraft:mud", 0.1, (0.3, 1.0))],
        "decor": [
            ("planta", ["minecraft:firefly_bush", "minecraft:blue_orchid", "minecraft:brown_mushroom",
                        "minecraft:red_mushroom"], 3, 1),
            ("tapete", "minecraft:moss_carpet", 2, 1),
            ("tronco", "minecraft:oak_log", 1, 2),
        ],
    },
    {
        "id": "terras_rubras", "nome": "Terras Rubras",
        "alvos": ["savanna", "savanna_plateau"],
        "ceu": "#A9C4E0", "nevoa": "#E6C49C", "nevoa_dist": (-80, 360), "agua": "#3E8FB5",
        "grama": "#B8A04A", "folhagem": "#9C8A3E", "musica": "mesa",
        "amb": ["poeira"],
        "ajustes": [(COARSE, 0.08, (0.3, 1.0)), ("minecraft:red_sand", 0.12, (0.6, 1.0))],
        "decor": [
            ("planta", ["minecraft:short_dry_grass", "minecraft:bush"], 3, 1),
            ("pedregulho", ["minecraft:red_sandstone", "minecraft:cobblestone"], 1, 4),
        ],
    },
    {
        "id": "dunas_ocre", "nome": "Dunas de Ocre",
        "alvos": ["desert", "desert_hills"],
        "ceu": "#BCD3E8", "nevoa": "#EAD3A2", "nevoa_dist": (-90, 320), "agua": "#3EA0B0",
        "grama": "#BFB76A", "folhagem": "#AEA74F", "musica": "desert",
        "amb": ["poeira"],
        "ajustes": [],
        "decor": [
            ("pilar", "minecraft:sandstone", 1, 4),
            ("planta", ["minecraft:short_dry_grass"], 2, 1),
        ],
    },
    {
        "id": "ermos_gelados", "nome": "Ermos Gelados",
        "alvos": ["ice_plains", "ice_mountains"],
        "ceu": "#C3D3E6", "nevoa": "#E4EDF6", "nevoa_dist": (-70, 260), "agua": "#3F76B0",
        "grama": "#86A89A", "folhagem": "#6E9284", "musica": "snowy_slopes",
        "amb": ["neve"],
        "ajustes": [],
        "decor": [
            ("pedregulho", ["minecraft:packed_ice", "minecraft:blue_ice", "minecraft:snow"], 1, 3),
        ],
    },
    {
        "id": "selva_esmeralda", "nome": "Selva Esmeralda",
        "alvos": ["jungle", "jungle_hills", "jungle_edge", "jungle_mutated", "jungle_edge_mutated"],
        "ceu": "#79B8E8", "nevoa": "#A3D6AC", "nevoa_dist": (-40, 230), "agua": "#2FA0A0",
        "grama": "#3FA64A", "folhagem": "#2E9440", "musica": "jungle",
        "amb": ["polen", "vagalumes"],
        "ajustes": [("minecraft:moss_block", 0.1, (0.5, 1.0))],
        "decor": [
            ("planta", ["minecraft:fern", "minecraft:blue_orchid", "minecraft:firefly_bush"], 3, 1),
            ("tapete", "minecraft:moss_carpet", 2, 1),
            ("pedregulho", ["minecraft:mossy_cobblestone", "minecraft:moss_block"], 1, 4),
        ],
    },
    {
        "id": "canions_ferrugem", "nome": "Cânions de Ferrugem",
        "alvos": ["mesa", "mesa_bryce", "mesa_plateau", "mesa_plateau_stone", "mesa_plateau_mutated",
                  "mesa_plateau_stone_mutated"],
        "ceu": "#C4B6A4", "nevoa": "#D39B6C", "nevoa_dist": (-80, 300), "agua": "#4A8FA0",
        "grama": "#A08A4A", "folhagem": "#8A7A3E", "musica": "mesa",
        "amb": ["poeira"],
        "ajustes": [],
        "decor": [
            ("planta", ["minecraft:short_dry_grass"], 2, 1),
            ("pedregulho", ["minecraft:red_sandstone", "minecraft:terracotta"], 1, 4),
        ],
    },
    {
        "id": "rio_ermeria", "nome": "Rio de Ermeria",
        "alvos": ["river"],
        "ceu": "#8EC0EE", "nevoa": "#CFE0E6", "nevoa_dist": (-40, 320), "agua": "#2F8F9A",
        "grama": "#80A856", "folhagem": "#6A9442", "musica": None,
        "amb": [],
        "ajustes": [],
        "decor": [],
    },
]

SUFIXOS = {
    "sunflower_plains": "girassois", "birch_forest_hills": "colinas", "birch_forest_mutated": "alto",
    "forest_hills": "colinas", "roofed_forest_mutated": "funda", "taiga_hills": "colinas", "taiga_mutated": "alta",
    "mega_taiga": "ancia", "mega_taiga_hills": "ancia_colinas", "redwood_taiga_mutated": "gigante",
    "cold_taiga_hills": "colinas", "extreme_hills_edge": "borda", "extreme_hills_mutated": "penhascos",
    "extreme_hills_plus_trees": "arvoredo", "extreme_hills_plus_trees_mutated": "arvoredo_alto",
    "mangrove_swamp": "mangue", "savanna_plateau": "planalto", "desert_hills": "colinas", "ice_mountains": "montes",
    "jungle_hills": "colinas", "jungle_edge": "borda", "jungle_mutated": "funda", "jungle_edge_mutated": "borda_funda",
    "mesa_bryce": "agulhas", "mesa_plateau": "planalto", "mesa_plateau_stone": "planalto_pedra",
    "mesa_plateau_mutated": "planalto_alto", "mesa_plateau_stone_mutated": "planalto_pedra_alto",
}


# monstros que nascem em cada região (os outros lugares do mundo seguem as regras antigas)
MONSTROS_REGIAO = {'campos_ermeria': ['dama_meio_dia', 'carnical'], 'bosque_prata': ['espectro', 'goblin_toca'], 'mata_antiga': ['lobisomem', 'goblin_toca'], 'floresta_sombria': ['vampiro', 'morcego_vampiro', 'devorador_tumulos'], 'taiga_cinzenta': ['lobo_sombrio', 'lobisomem'], 'pinhal_geada': ['banshee', 'lobo_sombrio'], 'charneca_uivante': ['grifo', 'harpia', 'troll_pedra'], 'pantano_brumas': ['afogador', 'devorador_tumulos', 'carnical'], 'terras_rubras': ['serpe', 'carnical'], 'dunas_ocre': ['escorpiao_gigante', 'basilisco'], 'ermos_gelados': ['elemental_gelo', 'ciclope'], 'selva_esmeralda': ['basilisco', 'morcego_vampiro'], 'canions_ferrugem': ['escorpiao_gigante', 'harpia'], 'rio_ermeria': ['afogador', 'troll_pedra']}

# tags de lugares que não foram substituídos e continuam valendo para quem já nascia lá
TAGS_MANTIDAS = {"mountains", "beach", "stone_beach", "ocean", "nether", "overworld"}


# No mundo de Ermeria montado bloco por bloco cada região guarda o número de um bioma vanilla
# (o arquivo do mundo não sabe guardar biomas de add-on). Estes biomas vanilla, que o gerador
# normal já não cria (replace_biomes), ganham a cara e os monstros da região correspondente.
# região: (bioma vanilla, tags que precisa ter, tags que não pode ter)
ALIAS_VANILLA = {
    "campos_ermeria": ("plains", ["plains"], []),
    "bosque_prata": ("birch_forest", ["birch"], []),
    "mata_antiga": ("forest", ["oak_forest"], []),
    "floresta_sombria": ("roofed_forest", ["roofed"], []),
    "taiga_cinzenta": ("taiga", ["taiga"], ["cold", "mega"]),
    "pinhal_geada": ("cold_taiga", ["taiga", "cold"], []),
    "charneca_uivante": ("extreme_hills", ["extreme_hills"], []),
    "pantano_brumas": ("swampland", ["swamp"], []),
    "terras_rubras": ("savanna", ["savanna"], []),
    "dunas_ocre": ("desert", ["desert"], []),
    "ermos_gelados": ("ice_plains", ["ice_plains"], []),
    "selva_esmeralda": ("jungle", ["jungle"], []),
    "canions_ferrugem": ("mesa", ["mesa"], []),
    "rio_ermeria": ("river", ["river"], ["frozen"]),
}


def _teste(tag, igual=True):
    return {"test": "has_biome_tag", "operator": "==" if igual else "!=", "value": tag}


def filtro_biomas(tags):
    """Filtro de bioma para uma lista de tags; as tags sp_<região> valem também no bioma vanilla da região."""
    conds = []
    for t in tags:
        conds.append(_teste(t))
        reg = t[3:] if t.startswith("sp_") else None
        if reg in ALIAS_VANILLA:
            _, sim, nao = ALIAS_VANILLA[reg]
            partes = [_teste(x) for x in sim] + [_teste(x, False) for x in nao]
            conds.append(partes[0] if len(partes) == 1 else {"all_of": partes})
    return conds[0] if len(conds) == 1 else {"any_of": conds}


def regioes_do_monstro(mid):
    return [f"sp_{r}" for r, ms in MONSTROS_REGIAO.items() if mid in ms]


def nome_regiao(tag):
    for b in BIOMAS:
        if f"sp_{b['id']}" == tag:
            return b["nome"]
    return None


def variantes(b):
    """Um bioma de Ermeria para cada bioma vanilla substituído (mesmo relevo e mesmas tags)."""
    usados = set()
    out = []
    for i, alvo in enumerate(b["alvos"]):
        nome = b["id"] if i == 0 else f"{b['id']}_{SUFIXOS.get(alvo, alvo)}"
        while nome in usados:
            nome += "_b"
        usados.add(nome)
        out.append((nome, alvo))
    return out


# ---------------------------------------------------------------------------
# utilidades
# ---------------------------------------------------------------------------

def _escrever(caminho, dados):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)


def _hex(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _mix_hex(a, b, t):
    ra, rb = _hex(a), _hex(b)
    return "#%02X%02X%02X" % tuple(round(x + (y - x) * t) for x, y in zip(ra, rb))


SOLO = ["minecraft:grass_block", "minecraft:dirt", "minecraft:podzol", "minecraft:coarse_dirt",
        "minecraft:moss_block", "minecraft:mud", "minecraft:sand", "minecraft:red_sand", "minecraft:gravel",
        "minecraft:stone", "minecraft:snow", "minecraft:packed_ice", "minecraft:terracotta",
        "minecraft:hardened_clay", "minecraft:mycelium", "minecraft:rooted_dirt"]
LIVRE = ["minecraft:air", "minecraft:short_grass", "minecraft:snow_layer"]


# ---------------------------------------------------------------------------
# Decoração (features + feature rules)
# ---------------------------------------------------------------------------

class Decor:
    def __init__(self, BP):
        self.BP = BP
        self.feitas = set()

    def feature(self, ident, corpo, tipo):
        if ident in self.feitas:
            return ident
        self.feitas.add(ident)
        corpo = dict(corpo)
        corpo["description"] = {"identifier": f"{NS}:{ident}"}
        # a descrição vem primeiro no arquivo
        corpo = {"description": corpo.pop("description"), **corpo}
        _escrever(os.path.join(self.BP, "features", f"{ident}.json"), {"format_version": FMT_FEATURE, tipo: corpo})
        return ident

    def bloco(self, nome, estados=None, sobre=None, substitui=None, sobrevive=True):
        chave = nome.split(":")[1] + ("_" + "_".join(f"{v}" for v in estados.values()) if estados else "")
        ident = f"bl_{chave}" + ("_solto" if not sobrevive else "")
        pb = {"name": nome}
        if estados:
            pb["states"] = estados
        return self.feature(ident, {
            "places_block": pb,
            "enforce_survivability_rules": sobrevive,
            "enforce_placement_rules": False,
            "may_replace": substitui or LIVRE,
            "may_attach_to": {"bottom": sobre or SOLO},
        }, "minecraft:single_block_feature")

    def aleatorio(self, ident, feats):
        return self.feature(ident, {"features": [[f"{NS}:{f}", 1] for f in feats]},
                            "minecraft:weighted_random_feature")

    def espalhar(self, ident, feat, it, xz, y, ordem="zxy", dist="triangle"):
        return self.feature(ident, {
            "iterations": it,
            "x": {"distribution": dist, "extent": list(xz)},
            "y": y if not isinstance(y, (list, tuple)) else {"distribution": dist, "extent": list(y)},
            "z": {"distribution": dist, "extent": list(xz)},
            "coordinate_eval_order": ordem,
            "places_feature": f"{NS}:{feat}",
        }, "minecraft:scatter_feature")

    def regra(self, ident, feat, tag, tentativas, chance):
        dist = {
            "iterations": tentativas,
            "x": {"distribution": "uniform", "extent": [0, 16]},
            "y": "query.heightmap(variable.worldx, variable.worldz)",
            "z": {"distribution": "uniform", "extent": [0, 16]},
        }
        if chance > 1:
            dist["scatter_chance"] = {"numerator": 1, "denominator": chance}
        _escrever(os.path.join(self.BP, "feature_rules", f"{ident}.json"), {
            "format_version": FMT_FEATURE,
            "minecraft:feature_rules": {
                "description": {"identifier": f"{NS}:{ident}", "places_feature": f"{NS}:{feat}"},
                "conditions": {
                    "placement_pass": "after_surface_pass",
                    "minecraft:biome_filter": [{"test": "has_biome_tag", "operator": "==", "value": tag}],
                },
                "distribution": dist,
            },
        })

    # --- tipos de decoração --------------------------------------------------

    def montar(self, bid, tag, n, tipo, p, tentativas, chance):
        base = f"{bid}_{n}_{tipo}"
        if tipo in ("flores", "planta"):
            folhas = []
            for nome in p:
                estados = {"growth": 3} if nome == "minecraft:sweet_berry_bush" else None
                folhas.append(self.bloco(nome, estados))
            mix = self.aleatorio(f"{base}_mix", folhas)
            raio = 5 if tipo == "flores" else 6
            feat = self.espalhar(f"{base}_mancha", mix, 14 if tipo == "flores" else 8, (-raio, raio), (-2, 2))
        elif tipo == "arbusto":
            b = self.bloco(p, {"growth": 3})
            feat = self.espalhar(f"{base}_mancha", b, 6, (-4, 4), (-2, 2))
        elif tipo == "tapete":
            if p == "minecraft:moss_carpet":
                mix = self.bloco(p)
            else:
                folhas = [self.bloco(p, {"growth": g, "minecraft:cardinal_direction": d})
                          for g, d in ((1, "north"), (2, "east"), (3, "south"), (0, "west"))]
                mix = self.aleatorio(f"{base}_mix", folhas)
            feat = self.espalhar(f"{base}_mancha", mix, 16, (-5, 5), (-2, 2))
        elif tipo == "feno":
            feat = self.bloco(p, {"pillar_axis": "y"}, sobre=["minecraft:grass_block", "minecraft:dirt"],
                              sobrevive=False)
        elif tipo == "teia":
            b = self.bloco(p, sobre=SOLO + ["minecraft:dark_oak_log", "minecraft:mossy_cobblestone"],
                           sobrevive=False)
            feat = self.espalhar(f"{base}_mancha", b, 3, (-3, 3), (0, 3), dist="uniform")
        elif tipo == "pedregulho":
            pedras = [self.bloco(nome, sobre=SOLO + p, substitui=LIVRE + ["minecraft:fern", "minecraft:leaf_litter"],
                                 sobrevive=False) for nome in p]
            mix = self.aleatorio(f"{base}_mix", pedras)
            feat = self.espalhar(f"{base}_monte", mix, 16, (-1, 1), (0, 2), ordem="yzx", dist="uniform")
        elif tipo == "pilar":
            b = self.bloco(p, sobre=SOLO + [p], sobrevive=False)
            feat = self.feature(f"{base}_coluna", {
                "iterations": 4,
                "x": 0, "z": 0,
                "y": {"distribution": "fixed_grid", "extent": [0, 3]},
                "coordinate_eval_order": "yzx",
                "places_feature": f"{NS}:{b}",
            }, "minecraft:scatter_feature")
        elif tipo == "tronco":
            eixo = random.Random(bid + str(n)).choice(["x", "z"])
            b = self.bloco(p, {"pillar_axis": eixo}, sobre=SOLO + [p], sobrevive=False,
                           substitui=LIVRE + ["minecraft:fern", "minecraft:leaf_litter"])
            grade = {"distribution": "fixed_grid", "extent": [0, 4]}
            feat = self.feature(f"{base}_caido", {
                "iterations": 4,
                "x": grade if eixo == "x" else 0,
                "y": 0,
                "z": grade if eixo == "z" else 0,
                "coordinate_eval_order": "xzy",
                "places_feature": f"{NS}:{b}",
            }, "minecraft:scatter_feature")
        else:
            raise ValueError(tipo)
        self.regra(f"{base}_regra", feat, tag, tentativas, chance)


# ---------------------------------------------------------------------------
# Geração
# ---------------------------------------------------------------------------

def _bioma_bp(BP, b, nome, alvo):
    v = VANILLA[alvo]
    construtor = dict(v["construtor"])
    tags = list(v["tags"]) + ["sp_ermeria", f"sp_{b['id']}"]
    comps = {
        "minecraft:climate": v["clima"],
        "minecraft:overworld_height": {"noise_type": v["altura"]},
        "minecraft:surface_builder": {"builder": construtor},
        "minecraft:replace_biomes": {"replacements": [{
            "dimension": "minecraft:overworld", "targets": [f"minecraft:{alvo}"],
            "amount": 1.0, "noise_frequency_scale": 1,
        }]},
        "minecraft:tags": {"tags": tags},
    }
    if b["ajustes"] and construtor["type"] == "minecraft:overworld" and construtor["top_material"] == "minecraft:grass_block":
        comps["minecraft:surface_material_adjustments"] = {"adjustments": [
            {"materials": {"top_material": mat}, "noise_frequency_scale": freq, "noise_range": list(faixa)}
            for mat, freq, faixa in b["ajustes"]
        ]}
    _escrever(os.path.join(BP, "biomes", f"{nome}.biome.json"), {
        "format_version": FMT_BIOMA,
        "minecraft:biome": {"description": {"identifier": f"{NS}:{nome}"}, "components": comps},
    })


def _bioma_rp(RP, b, nome, ident=None):
    comps = {
        "minecraft:sky_color": {"sky_color": b["ceu"]},
        "minecraft:fog_appearance": {"fog_identifier": f"{NS}:nevoa_{b['id']}"},
        "minecraft:water_appearance": {"surface_color": b["agua"], "surface_opacity": b.get("agua_opac", 0.65)},
        "minecraft:grass_appearance": {"color": b["grama"]},
        "minecraft:foliage_appearance": {"color": b["folhagem"]},
        "minecraft:ambient_sounds": {
            "underwater_addition": {"asset": "ambient.underwater.additions", "chance": 0.01},
            "underwater_loop": "ambient.underwater.loop",
        },
    }
    if b["musica"]:
        comps["minecraft:biome_music"] = {"music_definition": b["musica"], "volume_multiplier": 0.8}
    _escrever(os.path.join(RP, "biomes", f"{nome}.client_biome.json"), {
        "format_version": FMT_CLIENTE,
        "minecraft:client_biome": {"description": {"identifier": ident or f"{NS}:{nome}"}, "components": comps},
    })


def _nevoa(RP, b):
    ini, fim = b["nevoa_dist"]
    agua = _mix_hex(b["agua"], "#0B1E2E", 0.35)
    _escrever(os.path.join(RP, "fogs", f"nevoa_{b['id']}.json"), {
        "format_version": "1.16.100",
        "minecraft:fog_settings": {
            "description": {"identifier": f"{NS}:nevoa_{b['id']}"},
            "distance": {
                "air": {"fog_start": ini, "fog_end": fim, "fog_color": b["nevoa"], "render_distance_type": "fixed"},
                "weather": {"fog_start": min(ini, 0), "fog_end": max(40, fim * 0.25),
                            "fog_color": _mix_hex(b["nevoa"], "#6F7680", 0.5), "render_distance_type": "fixed"},
                "water": {"fog_start": 0, "fog_end": 56, "fog_color": agua, "render_distance_type": "fixed"},
            },
        },
    })


# --- partículas -------------------------------------------------------------

def _desenhar_atlas():
    S = 16
    img = Image.new("RGBA", (S * 8, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def folha(ox, cor, veia):
        pts = []
        for i in range(24):
            a = i / 24 * 2 * math.pi
            x = math.cos(a) * 3.6
            y = math.sin(a) * 6.6
            # bico pontudo em cima, haste embaixo
            if math.sin(a) < 0:
                x *= 0.6 + 0.4 * (1 + math.sin(a))
            pts.append((ox + 8 + x * math.cos(0.6) - y * math.sin(0.6), 8 + x * math.sin(0.6) + y * math.cos(0.6)))
        d.polygon(pts, fill=cor)
        d.line([(ox + 8 - 4.2, 8 + 5.3), (ox + 8 + 3.6, 8 - 4.6)], fill=veia, width=1)

    folha(0, (226, 232, 238, 255), (168, 178, 190, 255))
    folha(16, (214, 156, 64, 255), (150, 92, 36, 255))
    # vaga-lume: miolo claro com halo
    for r, a in ((7, 40), (5, 90), (3, 180), (2, 255)):
        d.ellipse([32 + 8 - r, 8 - r, 32 + 8 + r - 1, 8 + r - 1], fill=(255, 255, 255, a))
    # pólen: grão pequeno
    for r, a in ((3, 120), (2, 255)):
        d.ellipse([48 + 8 - r, 8 - r, 48 + 8 + r - 1, 8 + r - 1], fill=(255, 255, 255, a))
    # névoa: nuvem macia
    rnd = random.Random(7)
    neb = Image.new("L", (S, S), 0)
    for y in range(S):
        for x in range(S):
            dx, dy = (x - 7.5) / 7.5, (y - 7.5) / 7.5
            r = math.sqrt(dx * dx + dy * dy)
            v = max(0.0, 1 - r) ** 1.2 * (0.85 + 0.15 * rnd.random())
            neb.putpixel((x, y), min(255, int(v * 300)))
    img.paste(Image.new("RGBA", (S, S), (255, 255, 255, 255)), (64, 0), neb)
    # poeira: grão irregular
    d.polygon([(80 + 7, 6), (80 + 10, 7), (80 + 9, 10), (80 + 6, 10)], fill=(255, 255, 255, 230))
    # neve: floco em cruz
    cx = 96 + 8
    for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2), (1, 1), (-1, -1),
                   (1, -1), (-1, 1)):
        d.point((cx + dx - 1, 8 + dy - 1), fill=(255, 255, 255, 255 if abs(dx) + abs(dy) < 3 else 170))
    # esporo: anel brilhante
    d.ellipse([112 + 4, 4, 112 + 11, 11], outline=(255, 255, 255, 220))
    d.ellipse([112 + 6, 6, 112 + 9, 9], fill=(255, 255, 255, 255))
    return img


def _particula(tipo):
    cfg = PARTICULAS[tipo]
    t = cfg["tile"]
    uv = {"texture_width": 128, "texture_height": 16, "uv": [t * 16, 0], "uv_size": [16, 16]}
    comps = {
        "minecraft:emitter_lifetime_once": {"active_time": 2.4},
        "minecraft:emitter_shape_box": {"offset": [0, 5, 0], "half_dimensions": [14, 5, 14], "direction": [0, -1, 0]},
    }
    cor = [1, 1, 1, 1]
    tam = [0.09, 0.09]
    face = "rotate_xyz"
    vida = 6
    taxa = 5
    if tipo in ("folhas_prata", "folhas_ouro"):
        comps["minecraft:emitter_shape_box"] = {"offset": [0, 9, 0], "half_dimensions": [14, 4, 14],
                                                 "direction": [0, -1, 0]}
        comps["minecraft:particle_initial_speed"] = 0.4
        comps["minecraft:particle_initial_spin"] = {"rotation": "math.random(0, 360)",
                                                    "rotation_rate": "math.random(-120, 120)"}
        comps["minecraft:particle_motion_dynamic"] = {
            "linear_acceleration": ["math.sin(v.particle_age * 110 + v.particle_random_1 * 360) * 1.4", -0.35,
                                    "math.cos(v.particle_age * 80 + v.particle_random_2 * 360) * 1.1"],
            "linear_drag_coefficient": 1.2,
        }
        comps["minecraft:particle_expire_if_in_blocks"] = ["minecraft:grass_block", "minecraft:dirt",
                                                           "minecraft:podzol", "minecraft:water",
                                                           "minecraft:stone", "minecraft:moss_block"]
        tam = ["0.07 + v.particle_random_3 * 0.04", "0.07 + v.particle_random_3 * 0.04"]
        vida, taxa = 9, 4
    elif tipo == "vagalumes":
        comps["minecraft:emitter_shape_box"] = {"offset": [0, 2, 0], "half_dimensions": [14, 2, 14]}
        comps["minecraft:particle_initial_speed"] = 0.2
        comps["minecraft:particle_motion_dynamic"] = {
            "linear_acceleration": ["math.sin(v.particle_age * 70 + v.particle_random_1 * 360) * 0.6",
                                    "math.sin(v.particle_age * 50 + v.particle_random_2 * 360) * 0.35",
                                    "math.cos(v.particle_age * 60 + v.particle_random_3 * 360) * 0.6"],
            "linear_drag_coefficient": 1.5,
        }
        cor = [0.85, 1.0, 0.35, "math.clamp(0.25 + 0.75 * math.sin(v.particle_age * 160 + v.particle_random_4 * 360), 0, 1)"]
        tam = [0.06, 0.06]
        vida, taxa = 7, 3
    elif tipo == "polen":
        comps["minecraft:emitter_shape_box"] = {"offset": [0, 2.5, 0], "half_dimensions": [14, 2.5, 14]}
        comps["minecraft:particle_initial_speed"] = 0.1
        comps["minecraft:particle_motion_dynamic"] = {
            "linear_acceleration": ["0.25 + math.sin(v.particle_age * 90 + v.particle_random_1 * 360) * 0.2",
                                    "math.sin(v.particle_age * 60 + v.particle_random_2 * 360) * 0.12",
                                    "math.cos(v.particle_age * 70) * 0.2"],
            "linear_drag_coefficient": 1.0,
        }
        cor = [1.0, 0.95, 0.6, 0.9]
        tam = [0.035, 0.035]
        vida, taxa = 7, 6
    elif tipo == "nevoa":
        comps["minecraft:emitter_shape_box"] = {"offset": [0, 0.6, 0], "half_dimensions": [14, 0.6, 14]}
        comps["minecraft:particle_initial_speed"] = 0.05
        comps["minecraft:particle_motion_dynamic"] = {"linear_acceleration": [0.08, 0.01, 0.05],
                                                      "linear_drag_coefficient": 0.6}
        cor = [0.86, 0.9, 0.88, "math.sin(v.particle_age / v.particle_lifetime * 180) * 0.32"]
        tam = ["1.6 + v.particle_random_1 * 1.2", "0.9 + v.particle_random_1 * 0.6"]
        face = "lookat_y"
        vida, taxa = 10, 3
    elif tipo == "poeira":
        comps["minecraft:emitter_shape_box"] = {"offset": [-6, 2, 0], "half_dimensions": [10, 2, 14]}
        comps["minecraft:particle_initial_speed"] = 1.6
        comps["minecraft:emitter_shape_box"]["direction"] = [1, 0.05, 0.25]
        comps["minecraft:particle_motion_dynamic"] = {
            "linear_acceleration": [0.6, "math.sin(v.particle_age * 120 + v.particle_random_1 * 360) * 0.25", 0.1],
            "linear_drag_coefficient": 0.5,
        }
        comps["minecraft:particle_initial_spin"] = {"rotation": "math.random(0, 360)", "rotation_rate": 90}
        cor = [0.86, 0.74, 0.56, 0.85]
        tam = [0.04, 0.04]
        vida, taxa = 5, 8
    elif tipo == "neve":
        comps["minecraft:emitter_shape_box"] = {"offset": [0, 9, 0], "half_dimensions": [14, 3, 14]}
        comps["minecraft:particle_initial_speed"] = 0.3
        comps["minecraft:emitter_shape_box"]["direction"] = [0.2, -1, 0.1]
        comps["minecraft:particle_motion_dynamic"] = {
            "linear_acceleration": ["math.sin(v.particle_age * 90 + v.particle_random_1 * 360) * 0.4 + 0.2", -0.6,
                                    "math.cos(v.particle_age * 70 + v.particle_random_2 * 360) * 0.4"],
            "linear_drag_coefficient": 1.0,
        }
        comps["minecraft:particle_expire_if_in_blocks"] = ["minecraft:snow", "minecraft:snow_layer",
                                                           "minecraft:grass_block", "minecraft:packed_ice",
                                                           "minecraft:water"]
        tam = [0.05, 0.05]
        vida, taxa = 9, 10
    elif tipo == "esporos":
        comps["minecraft:emitter_shape_box"] = {"offset": [0, 1.5, 0], "half_dimensions": [12, 1.5, 12]}
        comps["minecraft:particle_initial_speed"] = 0.15
        comps["minecraft:particle_motion_dynamic"] = {
            "linear_acceleration": ["math.sin(v.particle_age * 80 + v.particle_random_1 * 360) * 0.2", 0.12,
                                    "math.cos(v.particle_age * 80 + v.particle_random_2 * 360) * 0.2"],
            "linear_drag_coefficient": 1.0,
        }
        cor = [0.72, 0.55, 1.0, "math.sin(v.particle_age / v.particle_lifetime * 180) * 0.9"]
        tam = [0.05, 0.05]
        vida, taxa = 8, 4
    comps["minecraft:emitter_rate_steady"] = {"spawn_rate": taxa, "max_particles": taxa * vida + 10}
    comps["minecraft:particle_lifetime_expression"] = {"max_lifetime": f"{vida * 0.7} + v.particle_random_4 * {vida * 0.3}"}
    comps["minecraft:particle_appearance_billboard"] = {"size": tam, "facing_camera_mode": face, "uv": uv}
    comps["minecraft:particle_appearance_tinting"] = {"color": cor}
    if cfg["luz"]:
        comps["minecraft:particle_appearance_lighting"] = {}
    material = "particles_blend" if tipo in ("vagalumes", "nevoa", "esporos", "polen") else "particles_alpha"
    return {
        "format_version": "1.10.0",
        "particle_effect": {
            "description": {"identifier": f"{NS}:amb_{tipo}",
                            "basic_render_parameters": {"material": material,
                                                        "texture": "textures/particle/sp_ambiente"}},
            "components": comps,
        },
    }


def _emissor(BP, RP, tipo, tags, fmt_ent, sons):
    eid = f"{NS}:amb_{tipo}"
    cmds = [f"particle {eid} ~ ~ ~"]
    eventos = {
        "sp:emitir": {"randomize": [
            {"weight": 22, "queue_command": {"command": cmds}},
            {"weight": 1, "add": {"component_groups": ["sp:sumir"]}},
        ]},
    }
    if sons:
        eventos["sp:emitir"]["randomize"].insert(1, {"weight": 1, "queue_command": {
            "command": cmds + [f"playsound {sons} @a[r=20] ~ ~ ~ 0.35 0.8"]}})
    _escrever(os.path.join(BP, "entities", f"amb_{tipo}.json"), {
        "format_version": fmt_ent,
        "minecraft:entity": {
            "description": {"identifier": eid, "is_spawnable": False, "is_summonable": True},
            "component_groups": {"sp:sumir": {"minecraft:instant_despawn": {}}},
            "components": {
                "minecraft:type_family": {"family": ["sp_ambiente", "inanimate"]},
                "minecraft:collision_box": {"width": 0.01, "height": 0.01},
                "minecraft:physics": {"has_gravity": False, "has_collision": False},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": False}]},
                "minecraft:despawn": {"despawn_from_distance": {"min_distance": 40, "max_distance": 72}},
                "minecraft:timer": {"looping": True, "time": 2.2, "randomInterval": False,
                                    "time_down_event": {"event": "sp:emitir"}},
                "minecraft:conditional_bandwidth_optimization": {},
            },
            "events": eventos,
        },
    })
    _escrever(os.path.join(RP, "entity", f"amb_{tipo}.entity.json"), {
        "format_version": "1.10.0",
        "minecraft:client_entity": {"description": {
            "identifier": eid, "materials": {"default": "entity_alphatest"},
            "textures": {}, "geometry": {}, "render_controllers": [],
        }},
    })
    noite = PARTICULAS[tipo]["noite"]
    luz = {"min": 0, "max": 15}
    if noite is True:
        luz = {"min": 0, "max": 7}
    elif noite is False:
        luz = {"min": 10, "max": 15}
    filtro = filtro_biomas(tags)
    _escrever(os.path.join(BP, "spawn_rules", f"amb_{tipo}.json"), {
        "format_version": "1.8.0",
        "minecraft:spawn_rules": {
            "description": {"identifier": eid, "population_control": "ambient"},
            "conditions": [{
                "minecraft:spawns_on_surface": {},
                "minecraft:brightness_filter": dict(luz, adjust_for_weather=False),
                "minecraft:weight": {"default": 60},
                "minecraft:density_limit": {"surface": 3},
                "minecraft:herd": {"min_size": 1, "max_size": 1},
                "minecraft:biome_filter": filtro,
            }],
        },
    })


def gerar(BP, RP, fmt_ent="1.20.80"):
    """Escreve biomas, névoas, decoração e partículas. Devolve a lista de nomes para o README/livro."""
    decor = Decor(BP)
    amb_tags = {}
    sons = {}
    total = 0
    for b in BIOMAS:
        for nome, alvo in variantes(b):
            _bioma_bp(BP, b, nome, alvo)
            _bioma_rp(RP, b, nome)
            total += 1
        _nevoa(RP, b)
        if b["id"] in ALIAS_VANILLA:  # mesma cara no bioma vanilla usado pelo mundo de Ermeria
            vn = ALIAS_VANILLA[b["id"]][0]
            _bioma_rp(RP, b, vn, "minecraft:" + vn)
        tag = f"sp_{b['id']}"
        for n, (tipo, p, tentativas, chance) in enumerate(b["decor"]):
            decor.montar(b["id"], tag, n, tipo, p, tentativas, chance)
        for a in b["amb"]:
            amb_tags.setdefault(a, []).append(tag)
            if b.get("som") and a in ("nevoa",):
                sons[a] = b["som"]
    os.makedirs(os.path.join(RP, "textures", "particle"), exist_ok=True)
    _desenhar_atlas().save(os.path.join(RP, "textures", "particle", "sp_ambiente.png"))
    for tipo, tags in amb_tags.items():
        _escrever(os.path.join(RP, "particles", f"amb_{tipo}.particle.json"), _particula(tipo))
        _emissor(BP, RP, tipo, tags, fmt_ent, sons.get(tipo))
    return {"biomas": len(BIOMAS), "variantes": total, "features": len(decor.feitas),
            "particulas": len(amb_tags)}


def mapa_cores(caminho):
    """Desenha uma 'paleta' com céu, névoa, grama, folhas e água de cada bioma (para o README)."""
    from PIL import ImageFont
    larg, alt = 720, 46 * len(BIOMAS) + 20
    img = Image.new("RGB", (larg, alt), (28, 30, 38))
    d = ImageDraw.Draw(img)
    try:
        fonte = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
    except OSError:
        fonte = ImageFont.load_default()
    for i, b in enumerate(BIOMAS):
        y = 10 + i * 46
        # céu → névoa em degradê, chão com grama e água
        for x in range(300):
            t = x / 299
            c = _hex(_mix_hex(b["ceu"], b["nevoa"], t))
            d.line([(x + 10, y), (x + 10, y + 24)], fill=c)
        d.rectangle([10, y + 24, 210, y + 38], fill=_hex(b["grama"]))
        d.rectangle([210, y + 24, 310, y + 38], fill=_hex(b["agua"]))
        for k in range(10):
            d.ellipse([20 + k * 19, y + 14, 34 + k * 19, y + 28], fill=_hex(b["folhagem"]))
        d.text((326, y + 4), b["nome"], fill=(236, 232, 220), font=fonte)
        amb = ", ".join(NOMES_PART[a] for a in b["amb"]) or "—"
        d.text((326, y + 22), f"partículas: {amb}", fill=(160, 166, 180), font=fonte)
    img.save(caminho)


def cena(b, W=360, H=170, seed=None):
    """Paisagem simplificada de um bioma (dict com ceu, nevoa, nevoa_dist, grama, folhagem, agua, amb)."""
    rnd = random.Random(seed or b["id"])
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    ini, fim = b["nevoa_dist"]
    nev = _hex(b["nevoa"])

    def nevoar(c, dist):
        f = max(0.0, min(1.0, (dist - ini) / (fim - ini)))
        return tuple(round(x + (y - x) * f) for x, y in zip(c, nev))

    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=nevoar(_hex(b["ceu"]), 40 + (fim - 40) * min(1, t * 1.8)))
    # camadas de relevo, da mais longe para a mais perto
    montanha = any(k in b["id"] for k in ("charneca", "canions", "ermos", "pinhal"))
    for camada, dist in enumerate((fim * 0.9, fim * 0.6, fim * 0.35, fim * 0.15, 14)):
        base = 70 + camada * 20
        amp = (34 if montanha else 16) * (1.2 - camada * 0.15)
        fase = rnd.random() * 10
        pts = [(0, H)]
        for x in range(0, W + 1, 4):
            yy = base - amp * (0.6 * math.sin(x / 47 + fase) + 0.4 * math.sin(x / 19 + fase * 2))
            pts.append((x, yy))
        pts.append((W, H))
        chao = _hex(b["grama"]) if camada >= 2 else _mix_hex(b["grama"], "#5A5E66", 0.35 if montanha else 0.1)
        if b["id"] in ("dunas_ocre",):
            chao = _hex("#D8C27E")
        if b["id"] in ("canions_ferrugem",):
            chao = _hex(["#B5653A", "#C9814E", "#A85A33", "#C77A45", "#B86B3E"][camada])
        if b["id"] in ("ermos_gelados", "pinhal_geada"):
            chao = _hex("#E6EEF4") if camada != 4 else _hex("#D8E3EC")
        d.polygon(pts, fill=nevoar(chao if isinstance(chao, tuple) else _hex(chao), dist))
        # árvores
        dens = {"mata_antiga": 9, "bosque_prata": 9, "floresta_sombria": 12, "taiga_cinzenta": 9,
                "pinhal_geada": 7, "selva_esmeralda": 12, "pantano_brumas": 5, "campos_ermeria": 1,
                "terras_rubras": 2, "charneca_uivante": 2}.get(b["id"], 0)
        if camada >= 1:
            esc = 0.35 + camada * 0.3
            for _ in range(int(dens * (1 + camada * 0.4))):
                x = rnd.uniform(0, W)
                yy = base - amp * (0.6 * math.sin(x / 47 + fase) + 0.4 * math.sin(x / 19 + fase * 2)) + 2
                folha_c = _hex(b["folhagem"])
                tronco = (90, 70, 50) if b["id"] != "bosque_prata" else (225, 225, 220)
                h = 18 * esc
                d.rectangle([x - 1 * esc, yy - h * 0.5, x + 1 * esc, yy], fill=nevoar(tronco, dist))
                if "taiga" in b["id"] or "pinhal" in b["id"]:
                    d.polygon([(x - 6 * esc, yy - h * 0.35), (x, yy - h * 1.35), (x + 6 * esc, yy - h * 0.35)],
                              fill=nevoar(folha_c, dist))
                else:
                    r = 6 * esc
                    d.ellipse([x - r, yy - h * 0.5 - r * 1.4, x + r, yy - h * 0.5 + r * 0.4],
                              fill=nevoar(folha_c, dist))
        if camada == 2 and b["id"] in ("pantano_brumas", "rio_ermeria", "campos_ermeria", "selva_esmeralda"):
            y0 = base + 8
            d.rectangle([W * 0.15, y0, W * 0.75, y0 + 10], fill=nevoar(_hex(b["agua"]), dist))
    # partículas desenhadas por cima
    cores = {"folhas_prata": (230, 236, 240), "folhas_ouro": (220, 160, 70), "vagalumes": (220, 255, 120),
             "polen": (255, 245, 170), "poeira": (220, 190, 140), "neve": (255, 255, 255),
             "esporos": (190, 150, 255), "nevoa": None}
    for a in b["amb"]:
        if a == "nevoa":
            camada_n = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dn = ImageDraw.Draw(camada_n)
            for _ in range(18):
                x, y = rnd.uniform(-40, W), rnd.uniform(H * 0.6, H * 0.95)
                dn.ellipse([x, y, x + rnd.uniform(60, 120), y + rnd.uniform(10, 22)], fill=(225, 230, 228, 46))
            img = Image.alpha_composite(img.convert("RGBA"), camada_n).convert("RGB")
            d = ImageDraw.Draw(img)
            continue
        for _ in range(26):
            x, y = rnd.uniform(0, W), rnd.uniform(H * 0.2, H)
            r = 1.6 if a != "folhas_prata" and a != "folhas_ouro" else 2.2
            d.ellipse([x - r, y - r, x + r, y + r], fill=cores[a])
    return img


def cenas(caminho):
    """Paisagem simplificada de cada bioma: o relevo some na névoa colorida conforme a distância."""
    from PIL import ImageFont
    W, H, col = 360, 170, 2
    linhas = (len(BIOMAS) + col - 1) // col
    folha = Image.new("RGB", (W * col + 10 * (col + 1), (H + 26) * linhas + 10), (24, 26, 34))
    try:
        fonte = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
    except OSError:
        fonte = ImageFont.load_default()
    for i, b in enumerate(BIOMAS):
        img = cena(b, W, H)
        ox = 10 + (i % col) * (W + 10)
        oy = 10 + (i // col) * (H + 26)
        folha.paste(img, (ox, oy))
        ImageDraw.Draw(folha).text((ox + 2, oy + H + 4), b["nome"], fill=(236, 232, 220), font=fonte)
    folha.save(caminho)
