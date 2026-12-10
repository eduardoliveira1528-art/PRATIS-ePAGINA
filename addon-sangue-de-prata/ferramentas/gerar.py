# -*- coding: utf-8 -*-
"""Gera os pacotes do addon "Sangue de Prata — Caçadores de Monstros".

Uso:  python3 ferramentas/gerar.py
Saída: SangueDePrata_BP/, SangueDePrata_RP/, dist/*.mcpack e dist/SangueDePrata.mcaddon
"""
import json
import os
import shutil
import sys
import zipfile

from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

from dados import (NS, ESCOLAS, CATEGORIAS, RUNAS, MONSTROS, AO_ACERTAR, ROUBO_VIDA, VILAS,  # noqa: E402
                   ELIXIRES, BOMBAS, TROFEUS, RITUAIS, LOJA)
import modelos  # noqa: E402
import icones  # noqa: E402
import npcs  # noqa: E402
import biomas  # noqa: E402
import efeitos  # noqa: E402
import ilustracoes  # noqa: E402
biomas_mod = biomas
import veiculos  # noqa: E402
import povo  # noqa: E402
import armaduras3d  # noqa: E402
import personagens3d  # noqa: E402
import espadas3d  # noqa: E402
import dragoes  # noqa: E402
import criaturas  # noqa: E402
from vanilla import VANILLA, ICONES_BLOCOS  # noqa: E402
from historia import MUNDO, NACOES, REINOS, CAPITULOS, FINAIS, PERSONAGENS  # noqa: E402
from icones import desenhar, sombrear  # noqa: E402

RAIZ = os.path.dirname(AQUI)
BP = os.path.join(RAIZ, "SangueDePrata_BP")
RP = os.path.join(RAIZ, "SangueDePrata_RP")
DIST = os.path.join(RAIZ, "dist")
PREV = os.path.join(RAIZ, "previews")

VERSAO = [1, 6, 0]
MIN_ENGINE = [1, 21, 100]
UUID_BP = "8a036640-e27a-4f4a-8b6b-53c90d22d468"
UUID_BP_DADOS = "7f1f4a2a-5e61-4cb9-b869-f080381affb4"
UUID_BP_SCRIPT = "c745220e-86ff-48d9-b7b1-064b415711d0"
UUID_RP = "0fae4e91-8419-4643-8cc8-fc0f085249bf"
UUID_RP_REC = "432f1e0d-d838-4c69-91f0-54a0b7d0bf96"

FMT_ITEM = "1.21.40"
FMT_ENT = "1.20.80"
FMT_BLOCO = "1.20.80"

LANG = []          # linhas do arquivo .lang
ITEM_TEX = {}      # item_texture.json
TERRAIN_TEX = {}   # terrain_texture.json
NOMES_ITENS = {}   # id -> nome (para o script)


# ---------------------------------------------------------------------------
# utilidades
# ---------------------------------------------------------------------------

def escrever(caminho, dados):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        if isinstance(dados, (dict, list)):
            json.dump(dados, f, ensure_ascii=False, indent=2)
        else:
            f.write(dados)


def salvar_png(img, caminho):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    img.save(caminho)


def limpar():
    for p in (BP, RP):
        if os.path.exists(p):
            shutil.rmtree(p)
    # dist e previews guardam também o livro, o mundo de teste e as imagens das construções
    for pasta in (DIST, PREV):
        os.makedirs(pasta, exist_ok=True)
        for nome in os.listdir(pasta):
            alvo = os.path.join(pasta, nome)
            if os.path.isfile(alvo) and (nome.endswith(".mcpack") or nome.endswith(".mcaddon") or pasta == PREV):
                os.remove(alvo)


# ---------------------------------------------------------------------------
# Manifestos
# ---------------------------------------------------------------------------

def manifestos():
    desc = ("Bruxos caçadores de monstros: 8 escolas com fortalezas, vilarejos, 27 monstros (4 chefes), runas, elixires, "
            "óleos, bombas, contratos e chefes.")
    escrever(os.path.join(BP, "manifest.json"), {
        "format_version": 2,
        "header": {
            "name": "Sangue de Prata — Caçadores de Monstros (Comportamento)",
            "description": desc,
            "uuid": UUID_BP, "version": VERSAO, "min_engine_version": MIN_ENGINE,
        },
        "modules": [
            {"type": "data", "uuid": UUID_BP_DADOS, "version": VERSAO},
            {"type": "script", "language": "javascript", "uuid": UUID_BP_SCRIPT,
             "entry": "scripts/main.js", "version": VERSAO},
        ],
        "dependencies": [
            {"uuid": UUID_RP, "version": VERSAO},
            {"module_name": "@minecraft/server", "version": "1.16.0"},
            {"module_name": "@minecraft/server-ui", "version": "1.3.0"},
        ],
        "metadata": {"authors": ["Sangue de Prata"], "product_type": "addon"},
    })
    escrever(os.path.join(RP, "manifest.json"), {
        "format_version": 2,
        "header": {
            "name": "Sangue de Prata — Caçadores de Monstros (Recursos)",
            "description": desc,
            "uuid": UUID_RP, "version": VERSAO, "min_engine_version": MIN_ENGINE,
        },
        "modules": [{"type": "resources", "uuid": UUID_RP_REC, "version": VERSAO}],
        "dependencies": [{"uuid": UUID_BP, "version": VERSAO}],
        "metadata": {"authors": ["Sangue de Prata"], "product_type": "addon"},
    })


def icone_pacote():
    img = Image.new("RGBA", (128, 128), (18, 20, 28, 255))
    px = img.load()
    for y in range(128):
        for x in range(128):
            d = ((x - 64) ** 2 + (y - 64) ** 2) ** 0.5
            if d < 60:
                f = 1.0 - d / 90
                px[x, y] = (int(40 * f + 18), int(44 * f + 20), int(70 * f + 28), 255)
            if 57 < d < 61:
                px[x, y] = (190, 196, 210, 255)
    esp = desenhar("espada", {"1": "#e6ebf2", "2": "#9aa3b2", "3": "#6b7280", "4": "#ffffff", "5": "#7a1f1f"})
    esp = esp.resize((88, 88), Image.NEAREST)
    img.alpha_composite(esp, (20, 20))
    for ex in (40, 80):
        for dx in range(6):
            for dy in range(3):
                px[ex + dx - 3, 100 + dy] = (255, 200, 40, 255)
    salvar_png(img, os.path.join(BP, "pack_icon.png"))
    salvar_png(img, os.path.join(RP, "pack_icon.png"))


# ---------------------------------------------------------------------------
# Itens
# ---------------------------------------------------------------------------

def registrar_item(iid, nome, icone_img, componentes, categoria="items", grupo=None, desc=None):
    chave = f"{NS}_{iid}"
    salvar_png(icone_img, os.path.join(RP, "textures", "items", NS, iid + ".png"))
    ITEM_TEX[chave] = {"textures": f"textures/items/{NS}/{iid}"}
    NOMES_ITENS[f"{NS}:{iid}"] = nome
    comps = {
        "minecraft:icon": {"textures": {"default": chave}},
        "minecraft:display_name": {"value": nome},
    }
    comps.update(componentes)
    descricao = {"identifier": f"{NS}:{iid}", "menu_category": {"category": categoria}}
    if grupo:
        descricao["menu_category"]["group"] = grupo
    escrever(os.path.join(BP, "items", f"{iid}.json"), {
        "format_version": FMT_ITEM,
        "minecraft:item": {"description": descricao, "components": comps},
    })


def item_simples(iid, nome, img, stack=64, cat="items", extra=None, grupo=None):
    comps = {"minecraft:max_stack_size": {"value": stack}}
    if extra:
        comps.update(extra)
    registrar_item(iid, nome, img, comps, cat, grupo)


CORES_CAT = {
    "necrofago": "#c9bc9a", "espectro": "#8fb3ff", "amaldicoado": "#6b4f3a", "hibrido": "#e0a82e",
    "draconico": "#5f8f2e", "insetoide": "#7a4f9c", "ogroide": "#8a6a4a", "elemental": "#ff8a2a",
    "vampirico": "#a01025", "fera": "#d9d4c8",
}
MASCARA_CAT = {
    "necrofago": "presa", "espectro": "orbe", "amaldicoado": "pelo", "hibrido": "pena",
    "draconico": "escama", "insetoide": "quitina", "ogroide": "couro", "elemental": "orbe",
    "vampirico": "gota", "fera": "garra",
}


def cores_de(base, extra=None):
    d = {"1": base, "2": sombrear(base, 0.75), "3": sombrear(base, 0.55), "4": sombrear(base, 1.35),
         "5": sombrear(base, 0.6)}
    if extra:
        d.update(extra)
    return d


def gerar_itens():
    # materiais
    item_simples("prata_bruta", "Prata Bruta", desenhar("bruto", cores_de("#b9c0cc", {"2": "#6f6a62", "4": "#ffffff"})),
                 cat="items")
    item_simples("lingote_prata", "Lingote de Prata", desenhar("lingote", cores_de("#d8dee8", {"4": "#ffffff", "2": "#9aa3b2"})))
    item_simples("florim", "Florim", desenhar("moeda", cores_de("#e8c24a", {"2": "#9a7420", "3": "#b88a1e", "4": "#fff0a0"})))
    item_simples("mutageno", "Mutágeno Ancestral", desenhar("mutageno", cores_de("#9b4dff", {"3": "#ffffff", "4": "#e0c0ff"})),
                 extra={"minecraft:glint": {"value": True}})

    # partes de monstros
    for cid, cat in CATEGORIAS.items():
        item_simples(cat["parte"], cat["parte_nome"], desenhar(MASCARA_CAT[cid], cores_de(CORES_CAT[cid])))

    # elixires (bebíveis)
    for e in ELIXIRES:
        img = desenhar("frasco", {"1": e["cor"], "2": "#c9e4ee", "3": sombrear(e["cor"], 0.6),
                                  "4": "#e8f6fb", "5": "#7a5230"})
        registrar_item(e["id"], e["nome"], img, {
            "minecraft:max_stack_size": {"value": 16},
            "minecraft:food": {"can_always_eat": True, "nutrition": 0, "saturation_modifier": 0,
                               "using_converts_to": "minecraft:glass_bottle"},
            "minecraft:use_animation": "drink",
            "minecraft:use_modifiers": {"use_duration": 1.2, "movement_modifier": 0.35},
            "minecraft:glint": {"value": e["id"] in ("elixir_mutacao",)},
        }, "items", "itemGroup.name.potion")

    # óleos de lâmina
    for cid, cat in CATEGORIAS.items():
        nome = f"Óleo contra {cat['nome']}"
        img = desenhar("oleo", {"1": CORES_CAT[cid], "2": sombrear(CORES_CAT[cid], 0.8), "3": sombrear(CORES_CAT[cid], 0.5),
                                "4": "#d8e2e8", "5": "#6b4a2a"})
        item_simples(f"oleo_{cid}", nome, img, stack=16)

    # bombas arremessáveis
    for b in BOMBAS:
        img = desenhar("bomba", {"1": b["cor"], "2": "#8a6a3a", "3": sombrear(b["cor"], 0.6), "4": sombrear(b["cor"], 1.4),
                                 "5": "#ffcc33"})
        registrar_item(b["id"], b["nome"], img, {
            "minecraft:max_stack_size": {"value": 16},
            "minecraft:throwable": {"do_swing_animation": True, "launch_power_scale": 1.0, "max_launch_power": 1.0},
            "minecraft:projectile": {"projectile_entity": f"{NS}:projetil_{b['id']}", "minimum_critical_power": 1.0},
        }, "equipment")

    # troféus (mão secundária)
    for tid, t in TROFEUS.items():
        img = desenhar("trofeu", cores_de(t["cor"], {"2": "#6b4a2a", "3": "#3d2a18", "4": "#c9a26b", "5": "#ffffff"}))
        item_simples(tid, t["nome"], img, stack=1, extra={"minecraft:allow_off_hand": {"value": True}, "minecraft:glint": {"value": True}})

    # rituais de invocação de chefes
    for rid, r in RITUAIS.items():
        img = desenhar("ritual", cores_de(r["cor"], {"2": "#5a4630", "3": "#33261a", "4": "#ffffff"}))
        item_simples(rid, r["nome"], img, stack=1, extra={"minecraft:glint": {"value": True}})

    # ferramentas do caçador
    item_simples("diario", "Diário do Caçador", desenhar("livro", {"1": "#6b3f22", "2": "#3b2213", "3": "#d8dee8",
                                                                   "4": "#e8dcc0", "5": "#c9a26b"}),
                 stack=1, cat="equipment")
    item_simples("livro_cacador", "Livro do Caçador", desenhar("livro", {"1": "#2a2f3a", "2": "#14171e", "3": "#c9ced6",
                                                                        "4": "#d8cfb8", "5": "#9fb3c8"}),
                 stack=1, cat="equipment", extra={"minecraft:glint": {"value": True}})
    # caminhos de magia
    item_simples("grimorio_violeta", "Grimório da Lua Violeta", desenhar("livro", {"1": "#6a3fb0", "2": "#2e1a52", "3": "#e0c8ff",
                                                                                  "4": "#f0e6ff", "5": "#ffd86b"}),
                 stack=1, cat="equipment", extra={"minecraft:glint": {"value": True}})
    item_simples("tomo_sombrio", "Tomo das Sombras", desenhar("livro", {"1": "#2a1018", "2": "#0c0508", "3": "#a01828",
                                                                        "4": "#3a2a2e", "5": "#c8b8a0"}),
                 stack=1, cat="equipment", extra={"minecraft:glint": {"value": True}})
    item_simples("apito", "Apito do Caçador", desenhar("apito", {"1": "#c9ced6", "2": "#4a4f5a", "3": "#7a5232",
                                                                  "4": "#1a1c22"}), stack=1, cat="equipment")
    item_simples("gravura_runas", "Gravura de Runas", desenhar("runa", {"1": "#6a6d74", "2": "#3d3f45", "3": "#4fe3ff"}),
                 stack=1, cat="equipment", extra={"minecraft:glint": {"value": True}})
    # itens do modo história
    item_simples("atlas", "Atlas e Crônicas de Ermeria", desenhar("atlas", {"1": "#5a2a1a", "2": "#2a140c", "3": "#c9a26b",
                                                                           "4": "#e8dcc0", "5": "#6a8a4a"}),
                 stack=1, cat="equipment", extra={"minecraft:glint": {"value": True}})
    for n in NACOES:
        c1, c2 = n["cores"]
        item_simples(f"selo_{n['id']}", f"Selo de {n['nome'].split(' de ', 1)[-1]}",
                     desenhar("selo", {"1": c1, "2": c2, "3": "#ffffff", "4": "#3a1010", "5": "#d8cfb8"}), stack=1,
                     cat="items", extra={"minecraft:glint": {"value": True}})
    item_simples("coracao_brasas", "Coração de Brasas", desenhar("coracao", {"1": "#e04010", "2": "#3a0a04", "3": "#ffd040",
                                                                           "4": "#ffffff"}),
                 stack=1, cat="items", extra={"minecraft:glint": {"value": True}})
    for esc in ESCOLAS:
        c1, c2, c3 = esc["cores"]
        img = desenhar("colar", {"1": c3, "2": "#9aa3b2", "3": c2, "4": "#e8eef6", "5": "#c9ced6"})
        item_simples(f"colar_{esc['id']}", f"Colar da {esc['nome']}", img, stack=1, cat="equipment",
                     extra={"minecraft:allow_off_hand": {"value": True}, "minecraft:glint": {"value": True}})

    gerar_armas()
    gerar_armaduras()


# dano do aço, dano da prata e formato da lâmina de cada escola
ESPADAS_ESCOLA = {
    "lobo": (8, 6, "espada"), "gato": (7, 5, "espada3"), "grifo": (7, 6, "espada"), "urso": (9, 7, "espada2"),
    "vibora": (7, 5, "espada3"), "manticora": (7, 6, "espada"), "garca": (8, 6, "espada3"), "lince": (8, 6, "espada2"),
}


def espada(iid, nome, dano, dur, lamina, guarda, cabo, reparo, forma="espada"):
    img = desenhar(forma, {"1": lamina, "2": sombrear(lamina, 0.7), "3": guarda, "4": sombrear(lamina, 1.25),
                              "5": cabo})
    registrar_item(iid, nome, img, {
        "minecraft:max_stack_size": {"value": 1},
        "minecraft:hand_equipped": {"value": True},
        "minecraft:damage": {"value": dano},
        "minecraft:durability": {"max_durability": dur},
        "minecraft:enchantable": {"slot": "sword", "value": 14},
        "minecraft:can_destroy_in_creative": {"value": False},
        "minecraft:repairable": {"repair_items": [{"items": [reparo], "repair_amount": "context.other->query.max_durability * 0.25"}]},
        "minecraft:tags": {"tags": ["minecraft:is_sword", "sp:espada"] + (["sp:prata"] if "prata" in iid else [])},
    }, "equipment", "itemGroup.name.sword")


def espada_3d(iid, esc_id, cores):
    """Modelo 3D da espada na mão (attachable), no lugar do desenho plano."""
    prata = "prata" in iid
    g = espadas3d.construir(f"geometry.sp.{iid}", esc_id, prata)
    escrever(os.path.join(RP, "models", "entity", f"{iid}.geo.json"), g.json())
    salvar_png(espadas3d.pintar(g, cores, prata), os.path.join(RP, "textures", "models", "espadas", f"{iid}.png"))
    escrever(os.path.join(RP, "attachables", f"{iid}.json"), {
        "format_version": "1.10.0",
        "minecraft:attachable": {"description": {
            "identifier": f"sp:{iid}",
            "materials": {"default": "entity_alphatest", "enchanted": "entity_alphatest_glint"},
            "textures": {"default": f"textures/models/espadas/{iid}", "enchanted": "textures/misc/enchanted_item_glint"},
            "geometry": {"default": g.ident},
            "animations": {"primeira": "animation.sp.espada.primeira", "terceira": "animation.sp.espada.terceira",
                           "ctrl": "controller.animation.sp.espada"},
            "scripts": {"animate": ["ctrl"]},
            "render_controllers": ["controller.render.item_default"],
        }},
    })


def gerar_armas():
    escrever(os.path.join(RP, "animations", "sp_espada.animation.json"),
             {"format_version": "1.8.0", "animations": espadas3d.animacoes()})
    escrever(os.path.join(RP, "animation_controllers", "sp_espada.animation_controllers.json"),
             {"format_version": "1.10.0", "animation_controllers": espadas3d.controlador()})
    espada("espada_aco", "Espada de Aço do Caçador", 7, 750, "#aeb6c2", "#4a4a52", "#5b3a22", "minecraft:iron_ingot")
    espada("espada_prata", "Espada de Prata do Caçador", 5, 600, "#e6ebf2", "#8a8f99", "#3a2a40", "sp:lingote_prata")
    espada_3d("espada_aco", "padrao", ("#3a2a1a", "#5b3a22", "#8a8f99"))
    espada_3d("espada_prata", "padrao", ("#2a1a30", "#3a2a40", "#c9a26b"))
    for esc in ESCOLAS:
        c1, c2, c3 = esc["cores"]
        aco, prata, forma = ESPADAS_ESCOLA[esc["id"]]
        nome_curto = esc["nome"].replace("Escola ", "")
        espada(f"espada_aco_{esc['id']}", f"Espada de Aço {nome_curto}", aco, 1200, "#a8b0bc", c3, c2,
               "minecraft:iron_ingot", forma)
        espada(f"espada_prata_{esc['id']}", f"Espada de Prata {nome_curto}", prata, 1000, "#eef2f8", c3, c2,
               "sp:lingote_prata", forma)
        espada_3d(f"espada_aco_{esc['id']}", esc["id"], esc["cores"])
        espada_3d(f"espada_prata_{esc['id']}", esc["id"], esc["cores"])


PECAS = [
    ("capacete", "Capacete", "slot.armor.head", "armor_head", "geometry.player.armor.helmet",
     "variable.helmet_layer_visible = 0.0;", 0, 1),
    ("peitoral", "Peitoral", "slot.armor.chest", "armor_torso", "geometry.player.armor.chestplate",
     "variable.chest_layer_visible = 0.0;", 1, 1),
    ("calcas", "Calças", "slot.armor.legs", "armor_legs", "geometry.player.armor.leggings",
     "variable.leg_layer_visible = 0.0;", 2, 2),
    ("botas", "Botas", "slot.armor.feet", "armor_feet", "geometry.player.armor.boots",
     "variable.boot_layer_visible = 0.0;", 3, 1),
]


def gerar_armaduras():
    for esc in ESCOLAS:
        c1, c2, c3 = esc["cores"]
        for camada in (1, 2):
            salvar_png(npcs.sombrio(npcs.camada_armadura(esc["cores"], camada, pesada=esc["id"] == "urso"), 0.6),
                       os.path.join(RP, "textures", "models", "armor", f"sp_{esc['id']}_{camada}.png"))
        # roupas 3D da escola (casaco, capuz, ombreiras, botas) com o olhar de mutação no capuz
        pecas3d = armaduras3d.gerar(esc["id"], esc["cores"])
        for peca3d, (m3, img3) in pecas3d.items():
            escrever(os.path.join(RP, "models", "entity", f"armadura_{esc['id']}_{peca3d}.geo.json"), m3.geometria_json())
            salvar_png(img3, os.path.join(RP, "textures", "models", "armor", f"sp3d_{esc['id']}_{peca3d}.png"))
        for peca, nome, slot, ench, geo, setup, idx, camada in PECAS:
            iid = f"{peca}_{esc['id']}"
            img = desenhar(peca, {"1": c2, "2": c1, "3": c3, "4": sombrear(c2, 1.4)})
            dur = {"capacete": 300, "peitoral": 440, "calcas": 410, "botas": 360}[peca]
            if esc["id"] == "urso":
                dur = int(dur * 1.3)
            registrar_item(iid, f"{nome} da {esc['nome']}", img, {
                "minecraft:max_stack_size": {"value": 1},
                "minecraft:wearable": {"slot": slot, "protection": esc["protecao"][idx]},
                "minecraft:durability": {"max_durability": dur},
                "minecraft:enchantable": {"slot": ench, "value": 12},
                "minecraft:repairable": {"repair_items": [{"items": ["minecraft:iron_ingot", "minecraft:leather"],
                                                           "repair_amount": "context.other->query.max_durability * 0.25"}]},
                "minecraft:tags": {"tags": ["minecraft:is_armor", f"sp:armadura_{esc['id']}"]},
            }, "equipment")
            escrever(os.path.join(RP, "attachables", f"{iid}.json"), {
                "format_version": "1.10.0",
                "minecraft:attachable": {
                    "description": {
                        "identifier": f"{NS}:{iid}",
                        "materials": {"default": "armor", "enchanted": "armor_enchanted"},
                        "textures": {"default": f"textures/models/armor/sp3d_{esc['id']}_{peca}",
                                     "enchanted": "textures/misc/enchanted_item_glint"},
                        "geometry": {"default": f"geometry.sp.arm_{esc['id']}_{peca}"},
                        "scripts": {"parent_setup": setup},
                        "render_controllers": ["controller.render.armor"],
                    }
                },
            })


# ---------------------------------------------------------------------------
# Blocos
# ---------------------------------------------------------------------------

def gerar_blocos():
    salvar_png(icones.bloco_minerio(), os.path.join(RP, "textures", "blocks", NS, "minerio_prata.png"))
    salvar_png(icones.bloco_bancada("topo"), os.path.join(RP, "textures", "blocks", NS, "bancada_topo.png"))
    salvar_png(icones.bloco_bancada("lado"), os.path.join(RP, "textures", "blocks", NS, "bancada_lado.png"))
    TERRAIN_TEX["sp_minerio_prata"] = {"textures": "textures/blocks/sp/minerio_prata"}
    TERRAIN_TEX["sp_bancada_topo"] = {"textures": "textures/blocks/sp/bancada_topo"}
    TERRAIN_TEX["sp_bancada_lado"] = {"textures": "textures/blocks/sp/bancada_lado"}

    escrever(os.path.join(BP, "blocks", "minerio_prata.json"), {
        "format_version": FMT_BLOCO,
        "minecraft:block": {
            "description": {"identifier": "sp:minerio_prata",
                            "menu_category": {"category": "nature", "group": "itemGroup.name.ore"}},
            "components": {
                "minecraft:display_name": "Minério de Prata",
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 3.0},
                "minecraft:destructible_by_explosion": {"explosion_resistance": 3},
                "minecraft:loot": "loot_tables/blocks/minerio_prata.json",
                "minecraft:map_color": "#9aa3b2",
                "minecraft:material_instances": {"*": {"texture": "sp_minerio_prata", "render_method": "opaque"}},
            },
        },
    })
    escrever(os.path.join(BP, "blocks", "bancada_alquimia.json"), {
        "format_version": FMT_BLOCO,
        "minecraft:block": {
            "description": {"identifier": "sp:bancada_alquimia",
                            "menu_category": {"category": "items"}},
            "components": {
                "minecraft:display_name": "Bancada de Alquimia",
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 2.0},
                "minecraft:destructible_by_explosion": {"explosion_resistance": 3},
                "minecraft:crafting_table": {"crafting_tags": ["sp_alquimia"], "table_name": "Bancada de Alquimia"},
                "minecraft:map_color": "#6b4a2a",
                "minecraft:material_instances": {
                    "*": {"texture": "sp_bancada_lado", "render_method": "opaque"},
                    "up": {"texture": "sp_bancada_topo", "render_method": "opaque"},
                },
            },
        },
    })
    escrever(os.path.join(BP, "loot_tables", "blocks", "minerio_prata.json"), {
        "pools": [{"rolls": 1, "entries": [{"type": "item", "name": "sp:prata_bruta", "weight": 1,
                                            "functions": [{"function": "set_count", "count": {"min": 1, "max": 2}}]}]}]
    })
    escrever(os.path.join(RP, "blocks.json"), {
        "format_version": [1, 1, 0],
        "sp:minerio_prata": {"sound": "stone"},
        "sp:bancada_alquimia": {"sound": "wood"},
    })
    # geração do minério no mundo
    escrever(os.path.join(BP, "features", "minerio_prata_feature.json"), {
        "format_version": "1.13.0",
        "minecraft:ore_feature": {
            "description": {"identifier": "sp:minerio_prata_feature"},
            "count": 6,
            "replace_rules": [{"places_block": "sp:minerio_prata",
                               "may_replace": ["minecraft:stone", "minecraft:granite", "minecraft:diorite",
                                               "minecraft:andesite", "minecraft:deepslate", "minecraft:tuff"]}],
        },
    })
    escrever(os.path.join(BP, "feature_rules", "minerio_prata_regra.json"), {
        "format_version": "1.13.0",
        "minecraft:feature_rules": {
            "description": {"identifier": "sp:minerio_prata_regra", "places_feature": "sp:minerio_prata_feature"},
            "conditions": {
                "placement_pass": "underground_pass",
                "minecraft:biome_filter": [{"test": "has_biome_tag", "operator": "==", "value": "overworld"}],
            },
            "distribution": {
                "iterations": 8,
                "coordinate_eval_order": "zyx",
                "x": {"distribution": "uniform", "extent": [0, 16]},
                "y": {"distribution": "uniform", "extent": [-48, 48]},
                "z": {"distribution": "uniform", "extent": [0, 16]},
            },
        },
    })


# ---------------------------------------------------------------------------
# Receitas
# ---------------------------------------------------------------------------

def _k(item):
    if item.startswith("tag:"):
        return {"tag": item[4:]}
    return {"item": item}


def receita_shaped(rid, padrao, chave, resultado, qtd=1, tags=("crafting_table",)):
    escrever(os.path.join(BP, "recipes", f"{rid}.json"), {
        "format_version": "1.20.30",
        "minecraft:recipe_shaped": {
            "description": {"identifier": f"sp:{rid}"},
            "tags": list(tags),
            "pattern": padrao,
            "key": {k: _k(v) for k, v in chave.items()},
            "result": {"item": resultado, "count": qtd},
            "unlock": [_k(list(chave.values())[0])],
        },
    })


def receita_shapeless(rid, ingredientes, resultado, qtd=1, tags=("crafting_table",)):
    escrever(os.path.join(BP, "recipes", f"{rid}.json"), {
        "format_version": "1.20.30",
        "minecraft:recipe_shapeless": {
            "description": {"identifier": f"sp:{rid}"},
            "tags": list(tags),
            "ingredients": [_k(i) for i in ingredientes],
            "result": {"item": resultado, "count": qtd},
            "unlock": [_k(ingredientes[-1])],
        },
    })


RECEITAS_TXT = []  # para o README


def gerar_receitas():
    ALQ = ("sp_alquimia",)
    escrever(os.path.join(BP, "recipes", "fundir_prata.json"), {
        "format_version": "1.20.10",
        "minecraft:recipe_furnace": {
            "description": {"identifier": "sp:fundir_prata"},
            "tags": ["furnace", "blast_furnace"],
            "input": "sp:prata_bruta",
            "output": "sp:lingote_prata",
        },
    })
    RECEITAS_TXT.append(("Lingote de Prata", "Fornalha: Prata Bruta"))
    receita_shaped("bancada_alquimia", ["GBG", "PPP", "P P"],
                   {"G": "minecraft:glass_bottle", "B": "minecraft:brewing_stand", "P": "tag:minecraft:planks"},
                   "sp:bancada_alquimia")
    RECEITAS_TXT.append(("Bancada de Alquimia", "Garrafa + Suporte de Poções + Garrafa / 3 Tábuas / Tábua _ Tábua"))
    receita_shapeless("diario", ["minecraft:book", "minecraft:feather", "minecraft:ink_sac"], "sp:diario")
    receita_shapeless("apito", ["minecraft:iron_nugget", "minecraft:iron_nugget", "minecraft:string"], "sp:apito")
    receita_shapeless("livro_cacador", ["minecraft:book", "minecraft:iron_nugget"], "sp:livro_cacador")
    RECEITAS_TXT.append(("Diário do Caçador", "Livro + Pena + Bolsa de Tinta"))
    receita_shaped("gravura_runas", [" A ", "ASA", " A "], {"A": "minecraft:amethyst_shard", "S": "sp:lingote_prata"},
                   "sp:gravura_runas")
    RECEITAS_TXT.append(("Gravura de Runas", "Lingote de Prata cercado por 4 Fragmentos de Ametista (em cruz)"))
    receita_shaped("tomo_sombrio", [" N ", "OLO", " B "], {"N": "minecraft:nether_wart", "O": "minecraft:crying_obsidian",
                                                          "L": "minecraft:book", "B": "minecraft:bone"}, "sp:tomo_sombrio")
    RECEITAS_TXT.append(("Tomo das Sombras", "Livro entre 2 Obsidianas Chorosas, Fungo do Nether em cima e Osso embaixo"))
    receita_shaped("espada_aco", ["  I", " I ", "S  "], {"I": "minecraft:iron_ingot", "S": "minecraft:stick"},
                   "sp:espada_aco")
    receita_shaped("espada_prata", ["  I", " I ", "S  "], {"I": "sp:lingote_prata", "S": "minecraft:stick"},
                   "sp:espada_prata")
    RECEITAS_TXT.append(("Espadas do Caçador", "Diagonal: 2 Lingotes (Ferro ou Prata) + Graveto"))

    for esc in ESCOLAS:
        e = esc["emblema"]
        i = esc["id"]
        receita_shapeless(f"espada_aco_{i}", ["sp:espada_aco", e, e, "minecraft:diamond"], f"sp:espada_aco_{i}")
        receita_shapeless(f"espada_prata_{i}", ["sp:espada_prata", e, e, "sp:lingote_prata", "sp:lingote_prata"],
                          f"sp:espada_prata_{i}")
        chave = {"I": "minecraft:iron_ingot", "L": "minecraft:leather", "E": e}
        receita_shaped(f"capacete_{i}", ["IEI", "L L"], chave, f"sp:capacete_{i}")
        receita_shaped(f"peitoral_{i}", ["L L", "IEI", "ILI"], chave, f"sp:peitoral_{i}")
        receita_shaped(f"calcas_{i}", ["IEI", "L L", "L L"], chave, f"sp:calcas_{i}")
        receita_shaped(f"botas_{i}", ["I I", "E E"], {"I": "minecraft:iron_ingot", "E": e}, f"sp:botas_{i}")
        receita_shaped(f"colar_{i}", [" C ", "SES", " S "],
                       {"C": "minecraft:chain", "S": "sp:lingote_prata", "E": e}, f"sp:colar_{i}")
    RECEITAS_TXT.append(("Equipamento de escola", "Usa o emblema da escola (ver tabela das escolas) + ferro/couro"))

    for el in ELIXIRES:
        receita_shapeless(el["id"], ["minecraft:glass_bottle"] + el["receita"], f"sp:{el['id']}", tags=ALQ)
    for cid, cat in CATEGORIAS.items():
        receita_shapeless(f"oleo_{cid}", ["minecraft:glass_bottle", f"sp:{cat['parte']}", "minecraft:bone_meal"],
                          f"sp:oleo_{cid}", tags=ALQ)
    for b in BOMBAS:
        receita_shapeless(b["id"], b["receita"], f"sp:{b['id']}", qtd=b["qtd"], tags=ALQ)
    for rid, r in RITUAIS.items():
        receita_shapeless(rid, r["receita"], f"sp:{rid}", tags=ALQ)


# ---------------------------------------------------------------------------
# Monstros
# ---------------------------------------------------------------------------

SONS = {
    "zombie": ("mob.zombie.say", "mob.zombie.hurt", "mob.zombie.death", "mob.zombie.step"),
    "drowned": ("mob.drowned.say", "mob.drowned.hurt", "mob.drowned.death", "mob.drowned.step"),
    "witch": ("mob.witch.ambient", "mob.witch.hurt", "mob.witch.death", None),
    "vex": ("mob.vex.ambient", "mob.vex.hurt", "mob.vex.death", None),
    "ghast": ("mob.ghast.moan", "mob.ghast.scream", "mob.ghast.death", None),
    "wolf": ("mob.wolf.growl", "mob.wolf.hurt", "mob.wolf.death", "mob.wolf.step"),
    "phantom": ("mob.phantom.idle", "mob.phantom.hurt", "mob.phantom.death", None),
    "parrot": ("mob.parrot.idle", "mob.parrot.hurt", "mob.parrot.death", None),
    "hoglin": ("mob.hoglin.ambient", "mob.hoglin.hurt", "mob.hoglin.death", "mob.hoglin.step"),
    "spider": ("mob.spider.say", "mob.spider.say", "mob.spider.death", "mob.spider.step"),
    "vindicator": ("mob.vindicator.idle", "mob.vindicator.hurt", "mob.vindicator.death", None),
    "ravager": ("mob.ravager.ambient", "mob.ravager.hurt", "mob.ravager.death", "mob.ravager.step"),
    "irongolem": (None, "mob.irongolem.hit", "mob.irongolem.death", "mob.irongolem.walk"),
    "blaze": ("mob.blaze.breathe", "mob.blaze.hit", "mob.blaze.death", None),
    "bat": ("mob.bat.idle", "mob.bat.hurt", "mob.bat.death", None),
    "evoker": ("mob.evocation_illager.ambient", "mob.evocation_illager.hurt", "mob.evocation_illager.death", None),
    "enderdragon": ("mob.enderdragon.growl", "mob.enderdragon.hit", "mob.enderdragon.death", None),
}

BIOMAS_PT = {
    "forest": "florestas", "plains": "planícies", "swamp": "pântanos", "taiga": "taigas", "river": "rios",
    "mangrove_swamp": "manguezais", "roofed": "florestas escuras", "savanna": "savanas", "cold": "terras frias",
    "frozen": "terras congeladas", "mountains": "montanhas", "extreme_hills": "colinas", "stone_beach": "costões",
    "beach": "praias", "ocean": "oceanos", "jungle": "selvas", "mesa": "badlands", "desert": "desertos",
    "birch": "bosques de bétulas", "nether": "o Nether", "overworld": "cavernas",
}

ANIM = {}


def animacoes():
    d = "q.modified_distance_moved * 38.17"
    s = "q.modified_move_speed"
    A = {
        "animation.sp.look": {"loop": True, "bones": {"head": {"rotation": ["q.target_x_rotation", "q.target_y_rotation", 0]}}},
        "animation.sp.biped.walk": {"loop": True, "bones": {
            "leg_r": {"rotation": [f"math.cos({d}) * 40 * {s}", 0, 0]},
            "leg_l": {"rotation": [f"-math.cos({d}) * 40 * {s}", 0, 0]},
            "arm_r": {"rotation": [f"-math.cos({d}) * 30 * {s}", 0, 0]},
            "arm_l": {"rotation": [f"math.cos({d}) * 30 * {s}", 0, 0]},
        }},
        "animation.sp.biped.idle": {"loop": True, "bones": {
            "arm_r": {"rotation": [0, 0, "math.sin(q.life_time * 60) * 3 + 3"]},
            "arm_l": {"rotation": [0, 0, "-math.sin(q.life_time * 60) * 3 - 3"]},
        }},
        "animation.sp.biped.attack": {"loop": True, "bones": {
            "arm_r": {"rotation": ["math.sin(v.attack_time * 180.0) * -90.0", 0, 0]},
            "arm_l": {"rotation": ["math.sin(v.attack_time * 180.0) * -60.0", 0, 0]},
        }},
        "animation.sp.quad.walk": {"loop": True, "bones": {
            "leg_fr": {"rotation": [f"math.cos({d}) * 35 * {s}", 0, 0]},
            "leg_bl": {"rotation": [f"math.cos({d}) * 35 * {s}", 0, 0]},
            "leg_fl": {"rotation": [f"-math.cos({d}) * 35 * {s}", 0, 0]},
            "leg_br": {"rotation": [f"-math.cos({d}) * 35 * {s}", 0, 0]},
        }},
        "animation.sp.quad.attack": {"loop": True, "bones": {
            "head": {"rotation": ["math.sin(v.attack_time * 180.0) * 30.0", 0, 0]},
        }},
        "animation.sp.float": {"loop": True, "bones": {
            "root": {"position": [0, "math.sin(q.life_time * 120) * 1.5 + 1", 0]},
            "arm_r": {"rotation": ["math.sin(q.life_time * 90) * 10 - 15", 0, 0]},
            "arm_l": {"rotation": ["-math.sin(q.life_time * 90) * 10 - 15", 0, 0]},
        }},
        "animation.sp.wings.h": {"loop": True, "bones": {
            "wing_r": {"rotation": [0, 0, "math.sin(q.life_time * 540) * 35"]},
            "wing_l": {"rotation": [0, 0, "-math.sin(q.life_time * 540) * 35"]},
        }},
        "animation.sp.wings.v": {"loop": True, "bones": {
            "wing_r": {"rotation": [0, "math.sin(q.life_time * 450) * 30 - 15", 0]},
            "wing_l": {"rotation": [0, "-math.sin(q.life_time * 450) * 30 + 15", 0]},
        }},
        # chefes: rugido da troca de fase (poder 2) e conjuração (poder 3)
        "animation.sp.chefe.ruge": {"loop": True, "bones": {
            "head": {"rotation": [-28, "math.sin(q.life_time * 900) * 4", 0]},
            "arm_r": {"rotation": [-35, 0, 55]}, "arm_l": {"rotation": [-35, 0, -55]},
            "body": {"rotation": [-8, 0, 0]},
        }},
        "animation.sp.chefe.conjura": {"loop": True, "bones": {
            "arm_r": {"rotation": ["-150 + math.sin(q.life_time * 720) * 8", 0, 18]},
            "arm_l": {"rotation": ["-150 - math.sin(q.life_time * 720) * 8", 0, -18]},
            "head": {"rotation": [-12, 0, 0]},
        }},
        "animation.sp.tail": {"loop": True, "bones": {
            "tail": {"rotation": [0, "math.sin(q.life_time * 120) * 12", 0]},
        }},
    }
    bones_arach = {}
    for i in range(4):
        for lado, sinal in (("r", 1), ("l", -1)):
            fase = 0 if (i % 2 == 0) == (lado == "r") else 180
            bones_arach[f"leg{i}_{lado}"] = {"rotation": [
                0, f"math.cos({d} + {fase}) * 22 * {s} * {sinal}", f"math.max(0, math.sin({d} + {fase})) * 14 * {s} * {sinal}"]}
    A["animation.sp.arach.walk"] = {"loop": True, "bones": bones_arach}
    escrever(os.path.join(RP, "animations", "sp.animation.json"), {"format_version": "1.8.0", "animations": A})


# NPCs levam dano de monstros e do ambiente, mas não do jogador (nem de queda, sufocamento ou afogamento);
# os NPCs importantes não morrem: o script os faz recuar e se recuperar quando a vida chega à metade.
SENSOR_NPC = {"triggers": [
    {"on_damage": {"filters": {"test": "is_family", "subject": "other", "value": "player"}}, "deals_damage": False},
    {"cause": "fall", "deals_damage": False},
    {"cause": "suffocation", "deals_damage": False},
    {"cause": "drowning", "deals_damage": False},
]}


def filtro_alvos():
    return {"any_of": [
        {"test": "is_family", "subject": "other", "value": "player"},
        {"test": "is_family", "subject": "other", "value": "sp_npc"},
        {"test": "is_family", "subject": "other", "value": "villager"},
        {"test": "is_family", "subject": "other", "value": "wandering_trader"},
        {"test": "is_family", "subject": "other", "value": "irongolem"},
    ]}


# chefes maiores (o modelo e a caixa de colisão crescem juntos)
ESCALA_CHEFE = {"dragao_anciao": 2.4, "rainha_cripta": 1.7, "guardiao_bosque": 1.6, "rei_espectro": 1.5,
                "vampiro_ancestral": 1.4, "renegado": 1.3, "cavaleiro_gelido": 1.25}


def entidade_bp(mon):
    mid = mon["id"]
    cat = mon["cat"]
    chefe = mon.get("chefe", False)
    voa = mon.get("voa", False)
    anfibio = mon.get("anfibio", False)
    fam = ["monster", "mob", "sp_monstro", f"sp_{cat}", f"sp_{mid}"]
    if cat in ("necrofago", "espectro", "vampirico"):
        fam.append("undead")
    if chefe:
        fam.append("sp_chefe")
    if mon.get("habilidade"):
        fam.append("sp_hab")
    w, h = mon["caixa"]
    c = {
        "minecraft:type_family": {"family": fam},
        "minecraft:health": {"value": mon["vida"], "max": mon["vida"]},
        "minecraft:attack": {"damage": mon["dano"]},
        "minecraft:collision_box": {"width": w, "height": h},
        "minecraft:scale": {"value": ESCALA_CHEFE.get(mid, 1.0)},
        "minecraft:movement": {"value": mon["vel"]},
        "minecraft:physics": {},
        "minecraft:pushable": {"is_pushable": not chefe, "is_pushable_by_piston": True},
        "minecraft:nameable": {},
        "minecraft:jump.static": {},
        "minecraft:follow_range": {"value": 48 if chefe else 32, "max": 64},
        "minecraft:loot": {"table": f"loot_tables/entities/sp/{mid}.json"},
        "minecraft:experience_reward": {"on_death": f"query.last_hit_by_player ? {max(5, mon['florins'] * 2)} : 0"},
        "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": anfibio or voa,
                                 "breathes_air": True},
        "minecraft:conditional_bandwidth_optimization": {},
        "minecraft:behavior.hurt_by_target": {"priority": 1},
        "minecraft:behavior.nearest_attackable_target": {
            "priority": 2, "must_see": not chefe, "reselect_targets": True,
            "within_radius": 40 if chefe else 24,
            "entity_types": [{"filters": filtro_alvos(), "max_dist": 40 if chefe else 24}],
        },
        "minecraft:behavior.look_at_player": {"priority": 7, "look_distance": 8, "probability": 0.02},
        "minecraft:behavior.random_look_around": {"priority": 8},
    }
    if mon.get("kb"):
        c["minecraft:knockback_resistance"] = {"value": mon["kb"]}
    if mon.get("fogo"):
        c["minecraft:fire_immune"] = {}
    else:
        c["minecraft:hurt_on_condition"] = {"damage_conditions": [{
            "filters": {"test": "in_lava", "subject": "self", "operator": "==", "value": True},
            "cause": "lava", "damage_per_tick": 4}]}
    if mon.get("queima_sol"):
        c["minecraft:burns_in_daylight"] = {}
    if chefe:
        c["minecraft:boss"] = {"should_darken_sky": False, "hud_range": 60}
        c["minecraft:persistent"] = {}
    else:
        c["minecraft:despawn"] = {"despawn_from_distance": {}}

    # navegação
    if voa:
        c["minecraft:navigation.hover"] = {"can_path_over_water": True, "can_sink": False, "can_pass_doors": False,
                                           "can_path_from_air": True, "avoid_water": True, "avoid_damage_blocks": True,
                                           "avoid_sun": False}
        c["minecraft:movement.hover"] = {}
        c["minecraft:flying_speed"] = {"value": 0.10 if not chefe else 0.12}
        c["minecraft:can_fly"] = {}
        c["minecraft:behavior.random_hover"] = {"priority": 6, "xz_dist": 8, "y_dist": 4, "y_offset": -1,
                                                "interval": 1, "hover_height": [1, 4]}
    elif anfibio:
        c["minecraft:navigation.generic"] = {"is_amphibious": True, "can_path_over_water": True, "can_swim": True,
                                             "can_walk": True, "can_breach": True, "avoid_damage_blocks": True}
        c["minecraft:movement.amphibious"] = {"max_turn": 15}
        c["minecraft:underwater_movement"] = {"value": 0.08}
        c["minecraft:behavior.random_stroll"] = {"priority": 6, "speed_multiplier": 1.0}
    else:
        nav = "minecraft:navigation.climb" if mon.get("escala_paredes") else "minecraft:navigation.walk"
        c[nav] = {"can_path_over_water": True, "avoid_water": True, "avoid_damage_blocks": True}
        c["minecraft:movement.basic"] = {}
        if mon.get("escala_paredes"):
            c["minecraft:can_climb"] = {}
        c["minecraft:behavior.float"] = {"priority": 0}
        c["minecraft:behavior.random_stroll"] = {"priority": 6, "speed_multiplier": 1.0}

    # ataque
    if mon.get("atira"):
        c["minecraft:shooter"] = {"def": "minecraft:small_fireball"}
        c["minecraft:behavior.ranged_attack"] = {"priority": 3, "attack_interval_min": 2.0, "attack_interval_max": 4.0,
                                                 "attack_radius": 14.0, "speed_multiplier": 1.0}
    else:
        c["minecraft:behavior.melee_attack"] = {"priority": 3, "speed_multiplier": 1.25, "track_target": True,
                                                "require_complete_path": False}

    desc = {"identifier": f"sp:{mid}", "is_spawnable": True, "is_summonable": True, "is_experimental": False}
    if chefe:
        # fase da luta (0-3) e poder em uso (0 = nenhum), lidos pelas animações do cliente
        desc["properties"] = {"sp:fase": {"type": "int", "range": [0, 3], "default": 0, "client_sync": True},
                              "sp:poder": {"type": "int", "range": [0, 7], "default": 0, "client_sync": True}}
    escrever(os.path.join(BP, "entities", f"{mid}.json"), {
        "format_version": FMT_ENT,
        "minecraft:entity": {
            "description": desc,
            "components": c,
        },
    })


def loot_monstro(mon):
    cat = CATEGORIAS[mon["cat"]]
    pools = [{
        "rolls": 1,
        "entries": [{"type": "item", "name": f"sp:{cat['parte']}", "weight": 1,
                     "functions": [{"function": "set_count", "count": {"min": 1 if mon.get("chefe") else 0,
                                                                     "max": 4 if mon.get("chefe") else 2}},
                                   {"function": "looting_enchant", "count": {"min": 0, "max": 1}}]}],
    }]
    if mon.get("chefe"):
        pools.append({"rolls": 1, "entries": [{"type": "item", "name": f"sp:{mon['trofeu']}", "weight": 1}]})
        pools.append({"rolls": 1, "entries": [{"type": "item", "name": "sp:mutageno", "weight": 1,
                                               "functions": [{"function": "set_count", "count": {"min": 1, "max": 2}}]}]})
    else:
        pools.append({"rolls": 1, "conditions": [{"condition": "killed_by_player"},
                                                 {"condition": "random_chance_with_looting", "chance": 0.02,
                                                  "looting_multiplier": 0.01}],
                      "entries": [{"type": "item", "name": "sp:mutageno", "weight": 1}]})
    escrever(os.path.join(BP, "loot_tables", "entities", "sp", f"{mon['id']}.json"), {"pools": pools})


def spawn_monstro(mon):
    sp = mon.get("spawn")
    if not sp:
        return
    cond = {
        "minecraft:weight": {"default": sp["peso"]},
        "minecraft:herd": {"min_size": sp["grupo"][0], "max_size": sp["grupo"][1]},
        "minecraft:density_limit": {"surface": 4, "underground": 4} if not sp.get("subterraneo") else {"underground": 5},
        "minecraft:difficulty_filter": {"min": "easy", "max": "hard"},
    }
    if sp.get("subterraneo"):
        cond["minecraft:spawns_underground"] = {}
        cond["minecraft:height_filter"] = {"min": -60, "max": 40}
    else:
        cond["minecraft:spawns_on_surface"] = {}
        if sp.get("nether"):
            cond["minecraft:spawns_underground"] = {}
    if "luz_max" in sp:
        cond["minecraft:brightness_filter"] = {"min": 0, "max": sp["luz_max"], "adjust_for_weather": True}
    elif sp.get("luz_min"):
        cond["minecraft:brightness_filter"] = {"min": sp["luz_min"], "max": 15, "adjust_for_weather": False}
    biomas = sp["biomas"]
    regioes = biomas_mod.regioes_do_monstro(mon["id"])
    if regioes and not sp.get("subterraneo"):
        biomas = regioes + [b for b in biomas if b in biomas_mod.TAGS_MANTIDAS and b != "overworld"]
    if len(biomas) == 1:
        cond["minecraft:biome_filter"] = {"test": "has_biome_tag", "operator": "==", "value": biomas[0]}
    else:
        cond["minecraft:biome_filter"] = {"any_of": [{"test": "has_biome_tag", "operator": "==", "value": b} for b in biomas]}
    escrever(os.path.join(BP, "spawn_rules", f"{mon['id']}.json"), {
        "format_version": "1.8.0",
        "minecraft:spawn_rules": {
            "description": {"identifier": f"sp:{mon['id']}", "population_control": "monster"},
            "conditions": [cond],
        },
    })


def cliente_monstro(mon, geo):
    mid = mon["id"]
    rig = mon["rig"]
    anims = {"look": "animation.sp.look"}
    animate = ["look"]
    novo = mon["id"] in criaturas.ESPECIES
    if rig == "dragao":
        anims, animate = dragoes.cliente(mon)
    elif novo:
        anims, animate = criaturas.cliente(mon)
    elif rig == "biped":
        anims.update(walk="animation.sp.biped.walk", attack="animation.sp.biped.attack", idle="animation.sp.biped.idle")
        animate += ["walk", "attack", "idle"]
    elif rig == "quad":
        anims.update(walk="animation.sp.quad.walk", attack="animation.sp.quad.attack")
        animate += ["walk", "attack"]
    elif rig == "arach":
        anims.update(walk="animation.sp.arach.walk", attack="animation.sp.quad.attack")
        animate += ["walk", "attack"]
    elif rig == "specter":
        anims.update(float="animation.sp.float", attack="animation.sp.biped.attack")
        animate += ["float", "attack"]
    if mon.get("voa") and rig != "specter" and not novo:
        if rig == "biped":
            anims["float"] = "animation.sp.float"
            animate.append("float")
    P = mon.get("P", {}) if rig != "dragao" and not novo else {}
    if P.get("wings"):
        if rig == "quad":
            anims["wings"] = "animation.sp.wings.h"
        else:
            anims["wings"] = "animation.sp.wings.v"
        animate.append("wings")
    if P.get("tail") or P.get("cauda"):
        anims["tail"] = "animation.sp.tail"
        animate.append("tail")
    if mon.get("chefe") and rig != "dragao" and not novo:
        anims.update(ruge="animation.sp.chefe.ruge", conjura="animation.sp.chefe.conjura")
        animate += [{"ruge": "q.property('sp:poder') == 2"}, {"conjura": "q.property('sp:poder') == 3"}]
    alfa = mon.get("alfa", 255) < 255
    escrever(os.path.join(RP, "entity", f"{mid}.entity.json"), {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": f"sp:{mid}",
                "materials": {"default": "entity_alphablend" if alfa else "entity_alphatest"},
                "textures": {"default": f"textures/entity/sp/{mid}"},
                "geometry": {"default": geo},
                "animations": anims,
                "scripts": {"animate": animate},
                "render_controllers": ["controller.render.sp.padrao"],
                "spawn_egg": {"base_color": mon["cores"][0], "overlay_color": mon["cores"][3]},
            }
        },
    })


def gerar_monstros():
    animacoes()
    escrever(os.path.join(RP, "render_controllers", "sp.render_controllers.json"), {
        "format_version": "1.8.0",
        "render_controllers": {
            "controller.render.sp.padrao": {
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.default"}],
                "textures": ["Texture.default"],
            }
        },
    })
    sons = {}
    anim_drag, ctrl_drag, anim_cri = {}, {}, {}
    for mon in MONSTROS:
        if mon["rig"] == "dragao":
            # dracônicos articulados (pescoço, mandíbula, cauda e asas em vários ossos)
            m, img = dragoes.gerar(mon)
            npcs.sombrio(img, 0.45, len(mon["id"]))
            anim_drag.update(dragoes.animacoes(mon))
            if dragoes.ESPECIES[mon["id"]]["asas"]:
                ctrl_drag.update(dragoes.controlador(mon)[0])
            salvar_png(dragoes.preview(m, img, az=30, el=20, alvo_px=300), os.path.join(PREV, f"{mon['id']}.png"))
        elif mon["id"] in criaturas.ESPECIES:
            # criaturas articuladas (esqueleto próprio por espécie, trapos, cabelos e chamas recortados)
            m, img = criaturas.gerar(mon)
            npcs.sombrio(img, 0.5, len(mon["id"]))
            anim_cri.update(criaturas.animacoes(mon, m))
            salvar_png(criaturas.preview(m, img), os.path.join(PREV, f"{mon['id']}.png"))
        else:
            m, img = modelos.gerar_monstro(mon)
            npcs.sombrio(img, 0.8, len(mon["id"]))
            salvar_png(modelos.preview(m, img, 4), os.path.join(PREV, f"{mon['id']}.png"))
        escrever(os.path.join(RP, "models", "entity", f"{mon['id']}.geo.json"), m.geometria_json())
        salvar_png(img, os.path.join(RP, "textures", "entity", "sp", f"{mon['id']}.png"))
        entidade_bp(mon)
        loot_monstro(mon)
        spawn_monstro(mon)
        cliente_monstro(mon, m.ident)
        LANG.append(f"entity.sp:{mon['id']}.name={mon['nome']}")
        LANG.append(f"item.spawn_egg.entity.sp:{mon['id']}.name=Invocar {mon['nome']}")
        amb, hurt, death, step = SONS[mon["som"]]
        ev = {}
        if amb:
            ev["ambient"] = amb
        ev["hurt"] = hurt
        ev["death"] = death
        if step:
            ev["step"] = {"sound": step, "volume": 0.4, "pitch": 1.0}
        pitch = [0.6, 0.75] if mon.get("chefe") or mon["vida"] >= 80 else ([1.2, 1.4] if mon["vida"] <= 16 else [0.85, 1.05])
        sons[f"sp:{mon['id']}"] = {"volume": 1.0, "pitch": pitch, "events": ev}

    escrever(os.path.join(RP, "animations", "sp_dragoes.animation.json"), {"format_version": "1.8.0", "animations": anim_drag})
    escrever(os.path.join(RP, "animations", "sp_criaturas.animation.json"), {"format_version": "1.8.0", "animations": anim_cri})
    escrever(os.path.join(RP, "animation_controllers", "sp_dragoes.animation_controllers.json"),
             {"format_version": "1.10.0", "animation_controllers": ctrl_drag})

    # projéteis (bombas)
    escrever(os.path.join(RP, "models", "entity", "bomba.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.sp.bomba", "texture_width": 16, "texture_height": 16,
                            "visible_bounds_width": 1, "visible_bounds_height": 1, "visible_bounds_offset": [0, 0.25, 0]},
            "bones": [{"name": "root", "pivot": [0, 2, 0], "cubes": [
                {"origin": [-2, 0, -2], "size": [4, 4, 4], "uv": [0, 0]},
                {"origin": [-0.5, 4, -0.5], "size": [1, 2, 1], "uv": [0, 8]}]}],
        }],
    })
    escrever(os.path.join(RP, "animations", "sp_bomba.animation.json"), {
        "format_version": "1.8.0",
        "animations": {"animation.sp.bomba.gira": {"loop": True, "bones": {
            "root": {"rotation": ["q.life_time * 720", "q.life_time * 360", 0]}}}},
    })
    for b in BOMBAS:
        eid = f"projetil_{b['id']}"
        salvar_png(icones.textura_bomba_entidade(b["cor"]), os.path.join(RP, "textures", "entity", "sp", f"{eid}.png"))
        escrever(os.path.join(BP, "entities", f"{eid}.json"), {
            "format_version": FMT_ENT,
            "minecraft:entity": {
                "description": {"identifier": f"sp:{eid}", "is_spawnable": False, "is_summonable": True,
                                "is_experimental": False, "runtime_identifier": "minecraft:snowball"},
                "components": {
                    "minecraft:collision_box": {"width": 0.25, "height": 0.25},
                    "minecraft:projectile": {
                        "on_hit": {"impact_damage": {"damage": 0, "knockback": False}, "remove_on_hit": {}},
                        "power": 1.3, "gravity": 0.05, "angle_offset": 0.0, "offset": [0, -0.1, 0]},
                    "minecraft:physics": {},
                    "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": True},
                    "minecraft:type_family": {"family": ["sp_bomba"]},
                },
            },
        })
        escrever(os.path.join(RP, "entity", f"{eid}.entity.json"), {
            "format_version": "1.10.0",
            "minecraft:client_entity": {
                "description": {
                    "identifier": f"sp:{eid}",
                    "materials": {"default": "entity_alphatest"},
                    "textures": {"default": f"textures/entity/sp/{eid}"},
                    "geometry": {"default": "geometry.sp.bomba"},
                    "animations": {"gira": "animation.sp.bomba.gira"},
                    "scripts": {"animate": ["gira"]},
                    "render_controllers": ["controller.render.sp.padrao"],
                }
            },
        })
        LANG.append(f"entity.sp:{eid}.name={b['nome']}")
    escrever(os.path.join(RP, "sounds.json"), {"entity_sounds": {"entities": sons}})


# ---------------------------------------------------------------------------
# Dados para o script
# ---------------------------------------------------------------------------

def habitat(mon):
    sp = mon.get("spawn")
    if mon.get("local"):
        return mon["local"]
    if not sp:
        return "Invocado por ritual (" + NOMES_ITENS.get("sp:" + mon.get("ritual", ""), "?") + ")"
    lista = sp["biomas"]
    regioes = biomas_mod.regioes_do_monstro(mon["id"])
    if regioes and not sp.get("subterraneo"):
        lista = regioes + [b for b in lista if b in biomas_mod.TAGS_MANTIDAS and b != "overworld"]
    nomes = [biomas_mod.nome_regiao(b) or BIOMAS_PT.get(b, b) for b in lista]
    if sp.get("subterraneo"):
        lugar = "cavernas e subterrâneos"
        if sp["biomas"] != ["overworld"]:
            lugar += " (" + ", ".join(nomes) + ")"
    else:
        lugar = ", ".join(nomes)
    quando = ""
    if "luz_max" in sp and sp["luz_max"] <= 7:
        quando = " — à noite ou no escuro"
    elif sp.get("luz_min", 0) >= 11:
        quando = " — de dia, sob o sol"
    return lugar[0].upper() + lugar[1:] + quando


# ---------------------------------------------------------------------------
# NPCs: bruxos, mestres das escolas e mercador
# ---------------------------------------------------------------------------

def mul_hex(c, f):
    r, g, b = modelos.hex_rgb(c)
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(v * f))) for v in (r, g, b))


def _npc_bp(eid, familias, vida, guerreiro, variantes, espada, parado=False):
    c = {
        "minecraft:type_family": {"family": ["sp_npc"] + familias},
        "minecraft:health": {"value": vida, "max": vida},
        "minecraft:collision_box": {"width": 0.6, "height": 1.8},
        "minecraft:movement": {"value": 0.0 if parado else 0.3},
        "minecraft:navigation.walk": {"can_path_over_water": True, "avoid_water": True, "avoid_damage_blocks": True,
                                      "can_open_doors": True},
        "minecraft:movement.basic": {},
        "minecraft:jump.static": {},
        "minecraft:physics": {},
        "minecraft:pushable": {"is_pushable": not parado, "is_pushable_by_piston": False},
        "minecraft:persistent": {},
        "minecraft:nameable": {"always_show": True, "allow_name_tag_renaming": False},
        "minecraft:damage_sensor": SENSOR_NPC,
        "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True, "breathes_air": True},
        "minecraft:conditional_bandwidth_optimization": {},
        "minecraft:behavior.float": {"priority": 0},
        "minecraft:behavior.look_at_player": {"priority": 4, "look_distance": 10, "probability": 0.6},
        "minecraft:behavior.random_look_around": {"priority": 8},
        "minecraft:interact": {"interactions": [{
            "on_interact": {"filters": {"test": "is_family", "subject": "other", "value": "player"},
                            "event": "sp:conversar", "target": "self"},
            "interact_text": "Conversar", "swing": True}]},
    }
    if espada:
        c["minecraft:equipment"] = {"table": f"loot_tables/entities/sp/equip_{eid}.json",
                                    "slot_drop_chance": [{"slot": "slot.weapon.mainhand", "drop_chance": 0.0}]}
        escrever(os.path.join(BP, "loot_tables", "entities", "sp", f"equip_{eid}.json"),
                 {"pools": [{"rolls": 1, "entries": [{"type": "item", "name": espada, "weight": 1}]}]})
    if guerreiro:
        c["minecraft:attack"] = {"damage": 8}
        c["minecraft:behavior.nearest_attackable_target"] = {
            "priority": 1, "must_see": True, "reselect_targets": True, "within_radius": 16,
            "entity_types": [{"filters": {"all_of": [
                {"test": "is_family", "subject": "other", "value": "monster"},
                {"test": "is_family", "subject": "other", "operator": "!=", "value": "creeper"}]}, "max_dist": 16}]}
        c["minecraft:behavior.melee_attack"] = {"priority": 2, "speed_multiplier": 1.2, "track_target": True}
        c["minecraft:behavior.random_stroll"] = {"priority": 6, "speed_multiplier": 0.6, "xz_dist": 6}
    grupos = {"sp_conversa": {"minecraft:mark_variant": {"value": 1}}}
    eventos = {"sp:conversar": {"add": {"component_groups": ["sp_conversa"]}}}
    if variantes > 1:
        for i in range(variantes):
            grupos[f"v{i}"] = {"minecraft:variant": {"value": i}}
        eventos["minecraft:entity_spawned"] = {"randomize": [{"weight": 1, "add": {"component_groups": [f"v{i}"]}}
                                                             for i in range(variantes)]}
    escrever(os.path.join(BP, "entities", f"{eid}.json"), {
        "format_version": FMT_ENT,
        "minecraft:entity": {
            "description": {"identifier": f"sp:{eid}", "is_spawnable": True, "is_summonable": True,
                            "is_experimental": False},
            "component_groups": grupos, "components": c, "events": eventos,
        },
    })


def _npc_rp(eid, skins, ovo, p3d=None):
    """p3d = (tipo, esc_id, cores): personagem com modelo 3D próprio (peças em volume sobre o corpo)."""
    texturas = {}
    geo = "geometry.humanoid.custom"
    andar = "animation.sp.h.walk"
    m = None
    if p3d:
        tipo, esc_id, cores = p3d
        m = personagens3d.construir(tipo, eid, esc_id)
        escrever(os.path.join(RP, "models", "entity", f"pers_{eid}.geo.json"), m.geometria_json())
        geo = m.ident
        if m.veste:
            andar = "animation.sp.h.walk_veste"
    for i, img in enumerate(skins):
        npcs.sombrio(img, 0.5, i + len(eid))
        if m is not None:
            img = personagens3d.pintar(m, img, tipo, cores, esc_id, seed=i + len(eid))
        salvar_png(img, os.path.join(RP, "textures", "entity", "sp", "npc", f"{eid}_{i}.png"))
        texturas[f"v{i}"] = f"textures/entity/sp/npc/{eid}_{i}"
    escrever(os.path.join(RP, "entity", f"{eid}.entity.json"), {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": f"sp:{eid}",
                "materials": {"default": "entity_alphatest"},
                "textures": texturas,
                "geometry": {"default": geo},
                "animations": {"look": "animation.sp.h.look", "walk": andar,
                               "attack": "animation.sp.h.attack", "idle": "animation.sp.h.idle"},
                "scripts": {"animate": ["look", "walk", "attack", "idle"]},
                "render_controllers": [f"controller.render.sp.npc{len(skins)}"],
                "enable_attachables": True,
                "spawn_egg": {"base_color": ovo[0], "overlay_color": ovo[1]},
            }
        },
    })


def gerar_npcs():
    d = "q.modified_distance_moved * 38.17"
    s = "q.modified_move_speed"
    escrever(os.path.join(RP, "animations", "sp_humano.animation.json"), {"format_version": "1.8.0", "animations": {
        "animation.sp.h.look": {"loop": True, "bones": {"head": {"rotation": ["q.target_x_rotation", "q.target_y_rotation", 0]}}},
        "animation.sp.h.walk": {"loop": True, "bones": {
            "rightLeg": {"rotation": [f"math.cos({d}) * 40 * {s}", 0, 0]},
            "leftLeg": {"rotation": [f"-math.cos({d}) * 40 * {s}", 0, 0]},
            "rightArm": {"rotation": [f"-math.cos({d}) * 35 * {s}", 0, 0]},
            "leftArm": {"rotation": [f"math.cos({d}) * 35 * {s}", 0, 0]}}},
        "animation.sp.h.walk_veste": {"loop": True, "bones": {
            "rightLeg": {"rotation": [f"math.cos({d}) * 16 * {s}", 0, 0]},
            "leftLeg": {"rotation": [f"-math.cos({d}) * 16 * {s}", 0, 0]},
            "rightArm": {"rotation": [f"-math.cos({d}) * 22 * {s}", 0, 0]},
            "leftArm": {"rotation": [f"math.cos({d}) * 22 * {s}", 0, 0]}}},
        "animation.sp.h.attack": {"loop": True, "bones": {
            "rightArm": {"rotation": ["math.sin(v.attack_time * 180.0) * -100.0", 0, 0]}}},
        "animation.sp.h.idle": {"loop": True, "bones": {
            "rightArm": {"rotation": [0, 0, "math.sin(q.life_time * 60) * 3 + 3"]},
            "leftArm": {"rotation": [0, 0, "-math.sin(q.life_time * 60) * 3 - 3"]}}},
    }})
    rcs = {}
    for n in (1, 2, 3):
        rcs[f"controller.render.sp.npc{n}"] = {
            "arrays": {"textures": {"Array.pele": [f"Texture.v{i}" for i in range(n)]}},
            "geometry": "Geometry.default",
            "materials": [{"*": "Material.default"}],
            "textures": ["Array.pele[query.variant]"],
        }
    escrever(os.path.join(RP, "render_controllers", "sp_npc.render_controllers.json"),
             {"format_version": "1.8.0", "render_controllers": rcs})

    for k, esc in enumerate(ESCOLAS):
        i = esc["id"]
        skins = [npcs.skin_bruxo(esc["cores"], k * 10 + v, esc["cabelos"][v], barba=(v == 1), cicatriz=(v == 2))
                 for v in range(3)]
        _npc_bp(f"bruxo_{i}", ["sp_bruxo", f"sp_escola_{i}"], 60, True, 3, f"sp:espada_aco_{i}")
        _npc_rp(f"bruxo_{i}", skins, (esc["cores"][1], esc["cores"][2]), ("bruxo", i, esc["cores"]))
        LANG.append(f"entity.sp:bruxo_{i}.name=Bruxo da {esc['nome']}")
        LANG.append(f"item.spawn_egg.entity.sp:bruxo_{i}.name=Invocar Bruxo da {esc['nome']}")
        mestre = [npcs.skin_bruxo(esc["cores"], k * 10 + 7, "#c8c8c4", mestre=True, cicatriz=True)]
        _npc_bp(f"mestre_{i}", ["sp_mestre", f"sp_escola_{i}"], 100, False, 1, f"sp:espada_prata_{i}", parado=True)
        _npc_rp(f"mestre_{i}", mestre, (esc["cores"][0], "#e8e8e8"), ("mestre", i, esc["cores"]))
        LANG.append(f"entity.sp:mestre_{i}.name={esc['mestre']}")
        LANG.append(f"item.spawn_egg.entity.sp:mestre_{i}.name=Invocar {esc['mestre']}")

    merc = [npcs.skin_bruxo(("#3a2a1a", "#6b5a3a", "#c9a26b"), 90 + v, ["#3a2a1a", "#8a6a3a"][v], barba=True, mercador=True)
            for v in range(2)]
    _npc_bp("mercador", ["sp_mercador"], 40, False, 2, None, parado=True)
    _npc_rp("mercador", merc, ("#6b5a3a", "#e8c24a"), ("mercador", None, ("#3a2a1a", "#6b5a3a", "#c9a26b")))
    LANG.append("entity.sp:mercador.name=Mercador Ambulante")
    LANG.append("item.spawn_egg.entity.sp:mercador.name=Invocar Mercador")

    # Academia da Lua Violeta: magas e arquimaga
    magas = [npcs.skin_maga(("#2a1a3a", "#4a2a6a", "#b48cff"), 120 + v, c, o)
             for v, (c, o) in enumerate([("#c83a2a", (90, 160, 90)), ("#1a1a1a", (120, 80, 190)), ("#e8d8a8", (70, 120, 200))])]
    _npc_bp("maga", ["sp_maga", "sp_academia"], 80, False, 3, None)
    _npc_rp("maga", magas, ("#4a2a6a", "#b48cff"), ("maga", None, ("#2a1a3a", "#4a2a6a", "#b48cff")))
    LANG.append("entity.sp:maga.name=Maga da Academia")
    LANG.append("item.spawn_egg.entity.sp:maga.name=Invocar Maga da Academia")
    arq = [npcs.skin_maga(("#1a1028", "#2e1a44", "#e0c060"), 140, "#d8d8e0", (160, 120, 255), arquimaga=True)]
    _npc_bp("arquimaga", ["sp_arquimaga", "sp_academia"], 120, False, 1, None, parado=True)
    _npc_rp("arquimaga", arq, ("#2e1a44", "#e0c060"), ("arquimaga", None, ("#1a1028", "#2e1a44", "#e0c060")))
    LANG.append("entity.sp:arquimaga.name=Arquimaga Isolde Vaelmar")
    LANG.append("item.spawn_egg.entity.sp:arquimaga.name=Invocar Arquimaga")
    # Nações: governantes (um por nação) e guardas da capital
    cab_gov = {"solcardia": "#1a1410", "brumaria": "#5a4a3a", "valmora": "#c8c8c4", "tharnvale": "#b05a2a"}
    for k, n in enumerate(NACOES):
        c1, c2 = n["cores"]
        cores = (c1, mul_hex(c1, 1.3), c2)
        if n["titulo"] in ("Rainha", "Imperatriz"):
            img = npcs.skin_maga((c1, mul_hex(c1, 1.25), c2), 200 + k, cab_gov[n["id"]], (80, 120, 90))
        else:
            img = npcs.skin_bruxo(cores, 200 + k, cab_gov[n["id"]], mestre=True, barba=True)
        npcs.manto(img, c1, seed=k)
        npcs.coroar(img, modelos.hex_rgb(c2) if n["id"] != "solcardia" else (200, 30, 30), seed=k)
        _npc_bp(f"rei_{n['id']}", ["sp_rei", f"sp_nacao_{n['id']}"], 200, False, 1, None, parado=True)
        realeza = "rainha" if n["titulo"] in ("Rainha", "Imperatriz") else "rei"
        _npc_rp(f"rei_{n['id']}", [img], (c1, c2), (realeza, None, (c1, mul_hex(c1, 1.3), c2)))
        LANG.append(f"entity.sp:rei_{n['id']}.name={n['governante']}")
        LANG.append(f"item.spawn_egg.entity.sp:rei_{n['id']}.name=Invocar {n['governante']}")
        guardas = []
        for v in range(2):
            g = npcs.skin_bruxo(cores, 220 + k * 3 + v, ["#3a2a1a", "#8a6a3a"][v], barba=(v == 1), cicatriz=(v == 0))
            npcs.tabardo(g, c1, c2, seed=v)
            npcs.elmo(g, (150, 156, 166), modelos.hex_rgb(c2), seed=v)
            guardas.append(g)
        _npc_bp(f"guarda_{n['id']}", ["sp_guarda", f"sp_nacao_{n['id']}"], 80, True, 2, "minecraft:iron_sword")
        _npc_rp(f"guarda_{n['id']}", guardas, (c2, c1), ("guarda", None, (c1, mul_hex(c1, 1.3), c2)))
        LANG.append(f"entity.sp:guarda_{n['id']}.name=Guarda de {n['capital']}")
        LANG.append(f"item.spawn_egg.entity.sp:guarda_{n['id']}.name=Invocar Guarda de {n['capital']}")
    # Elowen, a menina do Sangue da Aurora
    elo = [npcs.skin_maga(("#2a3a2a", "#4a5a44", "#9ad08a"), 260, "#b8b8bc", (70, 170, 90))]
    _npc_bp("elowen", ["sp_elowen", "sp_historia"], 100, False, 1, None)
    _npc_rp("elowen", elo, ("#4a5a44", "#b8b8bc"), ("elowen", None, ("#2a3a2a", "#4a5a44", "#9ad08a")))
    LANG.append("entity.sp:elowen.name=Elowen de Brumária")
    LANG.append("item.spawn_egg.entity.sp:elowen.name=Invocar Elowen")
    # Quadro de avisos (contratos) — bloco interativo
    salvar_png(icones.bloco_quadro(), os.path.join(RP, "textures", "blocks", NS, "quadro_avisos.png"))
    TERRAIN_TEX["sp_quadro_avisos"] = {"textures": "textures/blocks/sp/quadro_avisos"}
    escrever(os.path.join(BP, "blocks", "quadro_avisos.json"), {
        "format_version": "1.21.40",
        "minecraft:block": {
            "description": {"identifier": "sp:quadro_avisos", "menu_category": {"category": "items"}},
            "components": {
                "minecraft:display_name": "Quadro de Avisos",
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 1.5},
                "minecraft:destructible_by_explosion": {"explosion_resistance": 3},
                "minecraft:map_color": "#6b4a2a",
                "minecraft:custom_components": ["sp:quadro"],
                "minecraft:material_instances": {"*": {"texture": "sp_quadro_avisos", "render_method": "opaque"}},
            },
        },
    })
    receita_shaped("quadro_avisos", ["AAA", "PPP", "S S"],
                   {"A": "minecraft:paper", "P": "tag:minecraft:planks", "S": "minecraft:stick"}, "sp:quadro_avisos")



N_DESTINOS = 16


def gerar_povo():
    """Moradores de Ermeria: um só tipo de entidade com 10 ofícios x 4 aparências, rotina guiada por script."""
    m, imgs = povo.gerar()
    escrever(os.path.join(RP, "models", "entity", "povo.geo.json"), m.geometria_json())
    texturas = {}
    for i, img in enumerate(imgs):
        salvar_png(img, os.path.join(RP, "textures", "entity", "sp", "povo", f"povo_{i}.png"))
        texturas[f"t{i}"] = f"textures/entity/sp/povo/povo_{i}"
    escrever(os.path.join(RP, "animations", "sp_povo.animation.json"),
             {"format_version": "1.8.0", "animations": povo.animacoes()})
    escrever(os.path.join(RP, "animation_controllers", "sp_povo.animation_controllers.json"),
             {"format_version": "1.10.0", "animation_controllers": povo.controlador()})
    vis = povo.visibilidade()
    escrever(os.path.join(RP, "render_controllers", "sp_povo.render_controllers.json"), {
        "format_version": "1.8.0", "render_controllers": {"controller.render.sp.povo": {
            "arrays": {"textures": {"Array.pele": [f"Texture.t{i}" for i in range(len(imgs))]}},
            "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
            "textures": ["Array.pele[v.idx]"],
            "part_visibility": [{"*": True}] + [{osso: e} for osso, e in sorted(vis.items())]}}})
    anims = {k.split(".")[-1]: k for k in povo.animacoes()}
    anims["ctrl"] = "controller.animation.sp.povo"
    escrever(os.path.join(RP, "entity", "aldeao.entity.json"), {
        "format_version": "1.10.0",
        "minecraft:client_entity": {"description": {
            "identifier": "sp:aldeao",
            "materials": {"default": "entity_alphatest"},
            "textures": texturas,
            "geometry": {"default": "geometry.sp.povo"},
            "animations": anims,
            "scripts": {
                "pre_animation": ["v.idx = q.skin_id * 4 + q.variant;", "v.acao = q.property('sp:acao');"],
                "animate": ["base", {"olhar": "v.acao != 6 && v.acao != 1"}, "ctrl"],
            },
            "render_controllers": ["controller.render.sp.povo"],
            "spawn_egg": {"base_color": "#8a6a44", "overlay_color": "#d8ccb0"},
        }},
    })
    # marcadores de destino invisíveis (o morador caminha até o seu com move_to_block)
    salvar_png(Image.new("RGBA", (16, 16), (0, 0, 0, 0)), os.path.join(RP, "textures", "blocks", NS, "vazio.png"))
    TERRAIN_TEX["sp_vazio"] = {"textures": "textures/blocks/sp/vazio"}
    for k in range(N_DESTINOS):
        escrever(os.path.join(BP, "blocks", f"destino_{k}.json"), {
            "format_version": "1.21.40",
            "minecraft:block": {
                "description": {"identifier": f"sp:destino_{k}", "menu_category": {"category": "none"}},
                "components": {
                    "minecraft:collision_box": False,
                    "minecraft:selection_box": False,
                    "minecraft:light_dampening": 0,
                    "minecraft:destructible_by_mining": {"seconds_to_destroy": 0},
                    "minecraft:destructible_by_explosion": False,
                    "minecraft:loot": "loot_tables/blocks/sp/vazio.json",
                    "minecraft:material_instances": {"*": {"texture": "sp_vazio", "render_method": "alpha_test",
                                                           "ambient_occlusion": False, "face_dimming": False}},
                },
            },
        })
    escrever(os.path.join(BP, "loot_tables", "blocks", "sp", "vazio.json"), {"pools": []})
    ofi = povo.OFICIOS
    todos_ir = [f"ir_{k}" for k in range(N_DESTINOS)]
    grupos = {
        "passear": {"minecraft:behavior.random_stroll": {"priority": 7, "speed_multiplier": 0.55, "xz_dist": 6, "y_dist": 2, "interval": 80}},
        "parado": {"minecraft:behavior.random_look_around": {"priority": 9}},
        "acordado": {
            "minecraft:behavior.look_at_player": {"priority": 5, "look_distance": 7, "probability": 0.35, "angle_of_view_horizontal": 300},
            "minecraft:behavior.random_look_around": {"priority": 8},
        },
        "crianca": {"minecraft:scale": {"value": 0.58}, "minecraft:is_baby": {},
                    "minecraft:collision_box": {"width": 0.4, "height": 1.0}},
    }
    for k in range(N_DESTINOS):
        grupos[f"ir_{k}"] = {"minecraft:behavior.move_to_block": {
            "priority": 3, "tick_interval": 10, "start_chance": 1.0, "search_range": 40, "search_height": 12,
            "goal_radius": 1.1, "speed_multiplier": 0.7, "target_selection_method": "nearest",
            "target_blocks": [f"sp:destino_{k}"], "on_reach": [{"event": "sp:chegou", "target": "self"}]}}
    for p in range(len(ofi)):
        grupos[f"p{p}"] = {"minecraft:skin_id": {"value": p}}
    for v in range(povo.N_VAR):
        grupos[f"v{v}"] = {"minecraft:variant": {"value": v}}
    todos_p = [f"p{p}" for p in range(len(ofi))]
    todos_v = [f"v{v}" for v in range(povo.N_VAR)]
    eventos = {
        "minecraft:entity_spawned": {"sequence": [
            {"randomize": [{"weight": 3 if p == 0 else 1, "add": {"component_groups": [f"p{p}"]}} for p in range(len(ofi) - 1)]},
            {"randomize": [{"weight": 1, "add": {"component_groups": [f"v{v}"]}} for v in range(povo.N_VAR)]},
            {"add": {"component_groups": ["passear", "acordado"]}},
        ]},
        "sp:passear": {"remove": {"component_groups": ["parado"] + todos_ir}, "add": {"component_groups": ["passear", "acordado"]}},
        "sp:parar": {"remove": {"component_groups": ["passear"] + todos_ir}, "add": {"component_groups": ["parado", "acordado"]}},
        "sp:chegou": {"remove": {"component_groups": ["passear"] + todos_ir}, "add": {"component_groups": ["parado", "acordado"]}},
        "sp:dormir": {"remove": {"component_groups": ["passear", "acordado"] + todos_ir}, "add": {"component_groups": ["parado"]}},
    }
    for k in range(N_DESTINOS):
        eventos[f"sp:ir_{k}"] = {"remove": {"component_groups": ["passear", "parado"] + [g for g in todos_ir if g != f"ir_{k}"]},
                                 "add": {"component_groups": [f"ir_{k}", "acordado"]}}
    for p in range(len(ofi)):
        ad = [f"p{p}"] + (["crianca"] if ofi[p] == "crianca" else [])
        eventos[f"sp:prof_{p}"] = {"remove": {"component_groups": todos_p + ["crianca"]}, "add": {"component_groups": ad}}
    for v in range(povo.N_VAR):
        eventos[f"sp:var_{v}"] = {"remove": {"component_groups": todos_v}, "add": {"component_groups": [f"v{v}"]}}
    comp = {
        "minecraft:type_family": {"family": ["sp_npc", "sp_aldeao", "mob"]},
        "minecraft:health": {"value": 20, "max": 20},
        "minecraft:collision_box": {"width": 0.6, "height": 1.8},
        "minecraft:movement": {"value": 0.5},
        "minecraft:movement.basic": {},
        "minecraft:jump.static": {},
        "minecraft:navigation.walk": {"can_path_over_water": False, "avoid_water": True, "avoid_damage_blocks": True,
                                      "can_open_doors": True, "can_pass_doors": True, "can_walk": True},
        "minecraft:annotation.open_door": {},
        "minecraft:follow_range": {"value": 48, "max": 48},
        "minecraft:physics": {},
        "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
        "minecraft:persistent": {},
        "minecraft:nameable": {"always_show": False, "allow_name_tag_renaming": False},
        "minecraft:damage_sensor": SENSOR_NPC,
        "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True, "breathes_air": True},
        "minecraft:conditional_bandwidth_optimization": {},
        "minecraft:behavior.float": {"priority": 0},
        "minecraft:behavior.avoid_mob_type": {"priority": 1, "max_dist": 10, "walk_speed_multiplier": 0.8, "sprint_speed_multiplier": 1.1,
                                              "entity_types": [{"filters": {"test": "is_family", "subject": "other", "value": "monster"},
                                                                "max_dist": 10, "walk_speed_multiplier": 0.8, "sprint_speed_multiplier": 1.1}]},
        "minecraft:interact": {"interactions": [{
            "on_interact": {"filters": {"test": "is_family", "subject": "other", "value": "player"}, "event": "sp:parar", "target": "self"},
            "interact_text": "Conversar", "swing": False}]},
    }
    escrever(os.path.join(BP, "entities", "aldeao.json"), {
        "format_version": FMT_ENT,
        "minecraft:entity": {
            "description": {"identifier": "sp:aldeao", "is_spawnable": True, "is_summonable": True, "is_experimental": False,
                            "properties": {"sp:acao": {"type": "int", "range": [0, 7], "default": 0, "client_sync": True}}},
            "component_groups": grupos, "components": comp, "events": eventos,
        },
    })
    LANG.append("entity.sp:aldeao.name=Morador de Ermeria")
    LANG.append("item.spawn_egg.entity.sp:aldeao.name=Invocar Morador")
    for k in range(N_DESTINOS):
        LANG.append(f"tile.sp:destino_{k}.name=Marco de Caminho")

def gerar_veiculos():
    """Carroça de lona puxada por cavalo: montável (condutor + passageiro), com baú e 4 aparências."""
    m, imgs = veiculos.gerar()
    escrever(os.path.join(RP, "models", "entity", "carroca.geo.json"), m.geometria_json())
    texturas = {}
    for i, img in enumerate(imgs):
        salvar_png(img, os.path.join(RP, "textures", "entity", "sp", f"carroca_{i}.png"))
        texturas[f"v{i}"] = f"textures/entity/sp/carroca_{i}"
    escrever(os.path.join(RP, "animations", "sp_carroca.animation.json"),
             {"format_version": "1.8.0", "animations": veiculos.animacoes()})
    escrever(os.path.join(RP, "render_controllers", "sp_variantes.render_controllers.json"), {
        "format_version": "1.8.0", "render_controllers": {"controller.render.sp.var4": {
            "arrays": {"textures": {"Array.pele": [f"Texture.v{i}" for i in range(4)]}},
            "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
            "textures": ["Array.pele[query.variant]"]}}})
    escrever(os.path.join(RP, "entity", "carroca.entity.json"), {
        "format_version": "1.10.0",
        "minecraft:client_entity": {"description": {
            "identifier": "sp:carroca",
            "materials": {"default": "entity_alphatest"},
            "textures": texturas,
            "geometry": {"default": "geometry.sp.carroca"},
            "animations": {"andar": "animation.sp.carroca.andar", "vida": "animation.sp.carroca.vida"},
            "scripts": {"animate": ["andar", "vida"]},
            "render_controllers": ["controller.render.sp.var4"],
            "spawn_egg": {"base_color": "#7a5232", "overlay_color": "#e0d4b0"},
        }},
    })
    grupos = {f"v{i}": {"minecraft:variant": {"value": i}} for i in range(4)}
    escrever(os.path.join(BP, "entities", "carroca.json"), {
        "format_version": FMT_ENT,
        "minecraft:entity": {
            "description": {"identifier": "sp:carroca", "is_spawnable": True, "is_summonable": True, "is_experimental": False},
            "component_groups": grupos,
            "components": {
                "minecraft:type_family": {"family": ["sp_carroca", "inanimate"]},
                "minecraft:health": {"value": 40, "max": 40},
                "minecraft:collision_box": {"width": 1.4, "height": 1.6},
                "minecraft:physics": {},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": True},
                "minecraft:persistent": {},
                "minecraft:movement": {"value": 0.27},
                "minecraft:movement.basic": {},
                "minecraft:jump.static": {},
                "minecraft:navigation.walk": {"avoid_water": True},
                "minecraft:input_ground_controlled": {},
                "minecraft:is_tamed": {},
                "minecraft:is_chested": {},
                "minecraft:rideable": {
                    "seat_count": 2, "family_types": ["player"], "interact_text": "Conduzir a carroça", "pull_in_entities": False,
                    "seats": [
                        {"position": [0.0, 1.05, 0.45], "min_rider_count": 0, "max_rider_count": 2},
                        {"position": [0.0, 0.85, -0.7], "min_rider_count": 1, "max_rider_count": 2, "rotate_rider_by": 180},
                    ]},
                "minecraft:inventory": {"container_type": "horse", "inventory_size": 16},
                "minecraft:damage_sensor": {"triggers": [
                    {"cause": "fall", "deals_damage": False}, {"cause": "drowning", "deals_damage": False},
                    {"cause": "suffocation", "deals_damage": False}]},
                "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True, "breathes_air": True},
                "minecraft:nameable": {},
                "minecraft:loot": {"table": "loot_tables/entities/sp/carroca.json"},
                "minecraft:ambient_sound_interval": {"value": 14, "range": 16, "event_name": "ambient"},
                "minecraft:conditional_bandwidth_optimization": {},
            },
            "events": {"minecraft:entity_spawned": {"randomize": [{"weight": 1, "add": {"component_groups": [f"v{i}"]}} for i in range(4)]}},
        },
    })
    escrever(os.path.join(BP, "loot_tables", "entities", "sp", "carroca.json"), {"pools": [
        {"rolls": 1, "entries": [{"type": "item", "name": "minecraft:spawn_egg", "weight": 1,
                                  "functions": [{"function": "set_actor_id", "id": "sp:carroca"}]}]},
        {"rolls": 2, "entries": [{"type": "item", "name": "minecraft:oak_planks", "weight": 1,
                                  "functions": [{"function": "set_count", "count": {"min": 1, "max": 3}}]}]}]})
    receita_shaped("carroca", ["L C", "PPP", "P P"],
                   {"L": "minecraft:lead", "C": "minecraft:chest", "P": "tag:minecraft:planks"}, "sp:carroca_spawn_egg")
    LANG.append("entity.sp:carroca.name=Carroça")
    LANG.append("item.spawn_egg.entity.sp:carroca.name=Carroça de Lona (com cavalo)")
    # sons: passos de cavalo e rangido de madeira
    arq = os.path.join(RP, "sounds.json")
    sons = json.load(open(arq, encoding="utf-8")) if os.path.exists(arq) else {"entity_sounds": {"entities": {}}}
    sons.setdefault("entity_sounds", {}).setdefault("entities", {})["sp:carroca"] = {
        "volume": 1.0, "pitch": [0.9, 1.05],
        "events": {"ambient": "mob.horse.breathe", "hurt": {"sound": "random.wood_click", "pitch": 0.6},
                   "death": "mob.horse.death", "step": {"sound": "mob.horse.wood", "volume": 0.55}}}
    escrever(arq, sons)


def receitas_para_livro():
    """Lê as receitas geradas e devolve uma lista simples para o Livro do Caçador."""
    out = []
    pasta = os.path.join(BP, "recipes")
    for nome in sorted(os.listdir(pasta)):
        j = json.load(open(os.path.join(pasta, nome), encoding="utf-8"))
        tipo = [k for k in j if k.startswith("minecraft:recipe")][0]
        r = j[tipo]

        def iid(v):
            if isinstance(v, str):
                return v
            return v.get("item") or v.get("tag")
        if tipo == "minecraft:recipe_furnace":
            out.append({"res": r["output"], "n": 1, "tipo": "forno", "ing": [r["input"]]})
            continue
        bancada = "alquimia" if "sp_alquimia" in r["tags"] else "mesa"
        res = r["result"]["item"]
        n = r["result"].get("count", 1)
        if tipo == "minecraft:recipe_shaped":
            out.append({"res": res, "n": n, "tipo": "formato", "bancada": bancada,
                        "padrao": r["pattern"], "chave": {k: iid(v) for k, v in r["key"].items()}})
        else:
            out.append({"res": res, "n": n, "tipo": "livre", "bancada": bancada, "ing": [iid(v) for v in r["ingredients"]]})
    return out


def icones_para_livro():
    ic = {f"{NS}:{k[len(NS) + 1:]}": v["textures"] for k, v in ITEM_TEX.items()}
    ic.update(ICONES_BLOCOS)
    ic.update({k: v[1] for k, v in VANILLA.items()})
    return ic


def dados_script():
    monstros = {}
    for mon in MONSTROS:
        cat = CATEGORIAS[mon["cat"]]
        monstros[f"sp:{mon['id']}"] = {
            "id": mon["id"], "nome": mon["nome"], "cat": mon["cat"], "chefe": bool(mon.get("chefe")),
            "florins": mon["florins"], "lore": mon["lore"], "vida": mon["vida"], "dano": mon["dano"],
            "bomba": mon.get("bomba", cat["bomba"]), "runa": mon.get("runa", cat["runa"]),
            "habitat": habitat(mon), "ritual": mon.get("ritual"),
        }
    dados = {
        "escolas": {e["id"]: {k: v for k, v in e.items() if k not in ("protecao",)} for e in ESCOLAS},
        "ordemEscolas": [e["id"] for e in ESCOLAS],
        "categorias": CATEGORIAS,
        "runas": RUNAS,
        "monstros": monstros,
        "aoAcertar": {f"sp:{k}": v for k, v in AO_ACERTAR.items()},
        "rouboVida": {f"sp:{k}": v for k, v in ROUBO_VIDA.items()},
        "elixires": {f"sp:{e['id']}": {"nome": e["nome"], "efeitos": e["efeitos"], "tox": e["tox"],
                                       "especial": e.get("especial"), "desc": e["desc"]} for e in ELIXIRES},
        "bombas": {f"sp:projetil_{b['id']}": {"id": b["id"], "nome": b["nome"]} for b in BOMBAS},
        "trofeus": {f"sp:{k}": v for k, v in TROFEUS.items()},
        "rituais": {f"sp:{k}": {"nome": v["nome"], "chefe": f"sp:{v['chefe']}"} for k, v in RITUAIS.items()},
        "loja": [{"item": i, "qtd": q, "preco": p} for i, q, p in LOJA],
        "partes": {f"sp:{c['parte']}": cid for cid, c in CATEGORIAS.items()},
        "nomes": NOMES_ITENS,
        "vilas": VILAS,
        "receitas": receitas_para_livro(),
        "icones": icones_para_livro(),
        "vanilla": {k: v[0] for k, v in VANILLA.items()},
        "nacoes": {n["id"]: {k: v for k, v in n.items() if k != "materiais"} | {"materiais": n["materiais"]} for n in NACOES},
        "ordemNacoes": [n["id"] for n in NACOES],
        "reinos": {r["id"]: r for r in REINOS},
        "historia": {"mundo": MUNDO, "capitulos": CAPITULOS, "finais": FINAIS, "personagens": PERSONAGENS},
    }
    js = ("// Arquivo gerado automaticamente por ferramentas/gerar.py — não edite à mão.\n"
          "export const DADOS = " + json.dumps(dados, ensure_ascii=False, indent=1) + ";\n")
    escrever(os.path.join(BP, "scripts", "dados.js"), js)


def gerar_nevoas():
    """Névoa de cada reino além do véu (aplicada com /fog pelo script)."""
    for r in REINOS:
        escrever(os.path.join(RP, "fogs", f"reino_{r['id']}.json"), {
            "format_version": "1.16.100",
            "minecraft:fog_settings": {
                "description": {"identifier": f"sp:reino_{r['id']}"},
                "distance": {
                    "air": {"fog_start": r["inicio"], "fog_end": r["fim"], "fog_color": r["nevoa"],
                            "render_distance_type": "fixed"},
                    "weather": {"fog_start": r["inicio"], "fog_end": r["fim"] * 0.8, "fog_color": r["nevoa"],
                                "render_distance_type": "fixed"},
                },
            },
        })


def copiar_scripts():
    src = os.path.join(RAIZ, "src", "scripts")
    for nome in os.listdir(src):
        if nome.endswith(".js"):
            shutil.copy(os.path.join(src, nome), os.path.join(BP, "scripts", nome))


def textos():
    cab = ["pack.name=Sangue de Prata — Caçadores de Monstros",
           "pack.description=Addon de caçadores de monstros: escolas, runas, alquimia e bestiário."]
    for lingua in ("pt_BR", "en_US"):
        escrever(os.path.join(RP, "texts", f"{lingua}.lang"), "\n".join(cab + LANG) + "\n")
        escrever(os.path.join(BP, "texts", f"{lingua}.lang"), "\n".join(cab) + "\n")
    escrever(os.path.join(RP, "texts", "languages.json"), ["pt_BR", "en_US"])
    escrever(os.path.join(BP, "texts", "languages.json"), ["pt_BR", "en_US"])
    escrever(os.path.join(RP, "textures", "item_texture.json"),
             {"resource_pack_name": "sangue_de_prata", "texture_name": "atlas.items", "texture_data": ITEM_TEX})
    escrever(os.path.join(RP, "textures", "terrain_texture.json"),
             {"resource_pack_name": "sangue_de_prata", "texture_name": "atlas.terrain", "padding": 8,
              "num_mip_levels": 4, "texture_data": TERRAIN_TEX})


def empacotar():
    os.makedirs(DIST, exist_ok=True)

    def zipar(pasta, destino, prefixo=""):
        with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
            for base, _, arquivos in os.walk(pasta):
                for a in sorted(arquivos):
                    cam = os.path.join(base, a)
                    rel = os.path.relpath(cam, pasta)
                    z.write(cam, os.path.join(prefixo, rel))

    zipar(BP, os.path.join(DIST, "SangueDePrata_BP.mcpack"))
    zipar(RP, os.path.join(DIST, "SangueDePrata_RP.mcpack"))
    with zipfile.ZipFile(os.path.join(DIST, "SangueDePrata.mcaddon"), "w", zipfile.ZIP_DEFLATED) as z:
        for pasta, nome in ((BP, "SangueDePrata_BP"), (RP, "SangueDePrata_RP")):
            for base, _, arquivos in os.walk(pasta):
                for a in sorted(arquivos):
                    cam = os.path.join(base, a)
                    z.write(cam, os.path.join(nome, os.path.relpath(cam, pasta)))


def folha_previews():
    """Junta as pré-visualizações em uma única imagem para o README."""
    imgs = []
    for mon in MONSTROS:
        im = Image.open(os.path.join(PREV, f"{mon['id']}.png"))
        im.thumbnail((240, 200), Image.NEAREST)
        imgs.append(im)
    col = 4
    lw, lh = 250, 210
    linhas = (len(imgs) + col - 1) // col
    folha = Image.new("RGBA", (col * lw, linhas * lh), (24, 26, 34, 255))
    for i, im in enumerate(imgs):
        x = (i % col) * lw + (lw - im.width) // 2
        y = (i // col) * lh + (lh - im.height) // 2
        folha.alpha_composite(im, (x, y))
    folha.save(os.path.join(PREV, "_bestiario.png"))
    # itens
    ic = sorted(os.listdir(os.path.join(RP, "textures", "items", NS)))
    col = 16
    folha = Image.new("RGBA", (col * 36, ((len(ic) + col - 1) // col) * 36), (40, 42, 52, 255))
    for i, nome in enumerate(ic):
        im = Image.open(os.path.join(RP, "textures", "items", NS, nome)).resize((32, 32), Image.NEAREST)
        folha.alpha_composite(im, ((i % col) * 36 + 2, (i // col) * 36 + 2))
    folha.save(os.path.join(PREV, "_itens.png"))


def main():
    limpar()
    manifestos()
    icone_pacote()
    gerar_itens()
    gerar_blocos()
    gerar_receitas()
    gerar_monstros()
    info_fx = efeitos.gerar(RP, MONSTROS)
    gerar_npcs()
    gerar_veiculos()
    gerar_povo()
    gerar_nevoas()
    info = biomas.gerar(BP, RP, FMT_ENT)
    biomas.mapa_cores(os.path.join(PREV, "_biomas.png"))
    biomas.cenas(os.path.join(PREV, "_biomas_cenas.png"))
    dados_script()
    copiar_scripts()
    textos()
    folha_previews()
    n_ilus = ilustracoes.gerar(RP, BP, MONSTROS)
    ilustracoes.folha(RP, os.path.join(PREV, "_ilustracoes.png"),
                      ["abertura", "cap_runas", "cap_alquimia", "m_dragao_anciao", "m_troll_pedra", "s_vampiro",
                       "m_elemental_fogo", "m_banshee", "e_lobo"])
    empacotar()
    print("Itens:", len(NOMES_ITENS), "| Monstros:", len(MONSTROS), "| Biomas:", info, "| Efeitos:", info_fx, "| Ilustrações:", n_ilus)
    print("Pacotes em", DIST)


if __name__ == "__main__":
    main()
