#!/usr/bin/env python3
"""Mundo de Ermeria montado bloco por bloco: um continente original cercado de mar.

O relevo segue o mapa do próprio add-on (rede.js): as quatro nações, as capitais, as oito
fortalezas, a Academia, os vilarejos e as estradas ficam onde o jogo espera. Cada região tem
o seu terreno (montanhas geladas ao norte, dunas e cânions ao sul, pântanos e costa a oeste,
bosques e charnecas a leste), com rios, lagos, árvores, ruínas, covis e marcos feitos aqui.
As construções vivas (cidades, fortalezas, vilarejos, Academia) continuam sendo erguidas pelos
scripts do add-on quando o jogador chega perto: o terreno delas já vem aplainado.

Fora do continente o mundo é um mar plano infinito (gerador plano com camadas de água).

Uso: python3 ferramentas/mundo_ermeria.py   (rode depois de ferramentas/gerar.py)
"""
import json
import math
import os
import struct
import subprocess
import sys
import time
import zipfile
import zlib
from multiprocessing import get_context

import numpy as np
from PIL import Image, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
import leveldb_bedrock as LDB  # noqa: E402
import mundo as MUNDO  # noqa: E402

SAIDA = os.path.join(RAIZ, "dist", "SangueDePrata_Ermeria.mcworld")
TMP = os.path.join(RAIZ, "dist", "livro", "_ermeria")
PREV = os.path.join(RAIZ, "previews", "mundo")
NOME = "Sangue de Prata - Ermeria"
MARCA = 10528  # functionCommandLimit: o script reconhece este mundo por ela
RAIO_VILAS = 1560

# ---------------------------------------------------------------------------
# Geometria do mundo
# ---------------------------------------------------------------------------

META = 1792  # meia largura da área montada (blocos)
N = 2 * META
X0 = -META
MAR = 62  # nível do mar
FUNDO = 40  # fundo do mar aberto (igual às camadas do gerador plano)
COSTA_MIN = 1640  # raio mínimo da costa (os vilarejos ficam a até 1560)
SEMENTE = 1528

CAMADAS_PLANAS = ('{"biome_id":0,"block_layers":[{"block_name":"minecraft:bedrock","count":1},'
                  '{"block_name":"minecraft:stone","count":101},{"block_name":"minecraft:sand","count":3},'
                  '{"block_name":"minecraft:water","count":22}],"encoding_version":6,'
                  '"structure_options":null,"world_version":"version.post_1_18"}')

# ---------------------------------------------------------------------------
# Blocos
# ---------------------------------------------------------------------------

_ESTADOS = json.load(open(os.path.join(AQUI, "blocos_bedrock.json")))
VERSAO_BLOCO = (1 << 24) | (21 << 16) | (100 << 8)
_PADRAO = {"pillar_axis": "y", "persistent_bit": True, "update_bit": False, "upper_block_bit": False,
           "hanging": False, "torch_facing_direction": "top", "wall_post_bit": True, "growth": 0,
           "wall_connection_type_east": "none", "wall_connection_type_north": "none",
           "wall_connection_type_south": "none", "wall_connection_type_west": "none",
           "minecraft:vertical_half": "bottom", "extinguished": True, "covered_bit": False, "height": 0,
           "infiniburn_bit": False, "deprecated": 0, "age": 0, "liquid_depth": 0, "facing_direction": 1}

NBTS = []
_IDX = {}


def _nbt_estado(nome, estados):
    d = {}
    for k, v in estados.items():
        d[k] = LDB.Byte(1 if v else 0) if isinstance(v, bool) else v
    return LDB.nbt({"name": nome, "states": d, "version": LDB.Int(VERSAO_BLOCO)})


def B(nome, **estados):
    """Id global de um bloco (com estados validados contra a lista da 1.21.100)."""
    curto = nome.replace("minecraft:", "")
    if curto not in _ESTADOS:
        raise KeyError("bloco desconhecido na 1.21.100: " + nome)
    props = _ESTADOS[curto]
    est = {}
    for k, vals in props.items():
        v = estados.pop(k, _PADRAO.get(k, vals[0]))
        if v not in vals:
            v = vals[0] if _PADRAO.get(k) not in vals else _PADRAO[k]
        est[k] = v
    if estados:
        raise KeyError("estados inválidos para %s: %s" % (nome, estados))
    chave = (curto, tuple(sorted(est.items())))
    if chave not in _IDX:
        _IDX[chave] = len(NBTS)
        NBTS.append(_nbt_estado("minecraft:" + curto, est))
    return _IDX[chave]


AR = B("air")
PEDRA, DEEP, BEDROCK = B("stone"), B("deepslate"), B("bedrock")
GRAMA, TERRA, TERRA_G, PODZOL = B("grass_block"), B("dirt"), B("coarse_dirt"), B("podzol")
AREIA, AREIA_V, ARENITO, ARENITO_V = B("sand"), B("red_sand"), B("sandstone"), B("red_sandstone")
CASCALHO, ARGILA, LAMA, MUSGO = B("gravel"), B("clay"), B("mud"), B("moss_block")
NEVE, GELO_C, GELO, AGUA = B("snow"), B("packed_ice"), B("ice"), B("water")
NEVE_CAM = B("snow_layer", height=0)
CAMINHO = B("grass_path")
TUFO, ANDES, GRANITO, DIORITO, CALCITA = B("tuff"), B("andesite"), B("granite"), B("diorite"), B("calcite")
TERRACOTAS = [B("hardened_clay"), B("orange_terracotta"), B("yellow_terracotta"), B("brown_terracotta"),
              B("red_terracotta"), B("white_terracotta"), B("light_gray_terracotta")]
MINERIOS = [(B("coal_ore"), B("deepslate_coal_ore"), 22, 40, 130, 7), (B("iron_ore"), B("deepslate_iron_ore"), 14, -40, 70, 5),
            (B("copper_ore"), B("deepslate_copper_ore"), 10, 0, 90, 6), (B("gold_ore"), B("deepslate_gold_ore"), 4, -60, 30, 4),
            (B("redstone_ore"), B("deepslate_redstone_ore"), 5, -60, 10, 4), (B("lapis_ore"), B("deepslate_lapis_ore"), 3, -50, 30, 4),
            (B("diamond_ore"), B("deepslate_diamond_ore"), 2, -60, -10, 3), (B("emerald_ore"), B("deepslate_emerald_ore"), 2, 70, 200, 1)]

# ---------------------------------------------------------------------------
# Regiões (as 14 de biomas.py)
# ---------------------------------------------------------------------------

#                id                 vanilla          num  base  colina montanha terraço duna
REGIOES = [
    ("campos_ermeria", "plains", 1, 69, 4, 0, 0, 0),
    ("bosque_prata", "birch_forest", 27, 73, 9, 6, 0, 0),
    ("mata_antiga", "forest", 4, 71, 8, 2, 0, 0),
    ("floresta_sombria", "roofed_forest", 29, 67, 5, 0, 0, 0),
    ("taiga_cinzenta", "taiga", 5, 74, 10, 10, 0, 0),
    ("pinhal_geada", "cold_taiga", 30, 84, 14, 28, 0, 0),
    ("charneca_uivante", "extreme_hills", 3, 86, 12, 52, 0.25, 0),
    ("pantano_brumas", "swampland", 6, 62.7, 1.6, 0, 0, 0),
    ("terras_rubras", "savanna", 35, 73, 6, 12, 0.5, 0),
    ("dunas_ocre", "desert", 2, 69, 3, 4, 0, 7),
    ("ermos_gelados", "ice_plains", 12, 96, 14, 120, 0, 0),
    ("selva_esmeralda", "jungle", 21, 71, 10, 16, 0, 0),
    ("canions_ferrugem", "mesa", 37, 82, 6, 34, 1.0, 0),
    ("rio_ermeria", "river", 7, 62, 0, 0, 0, 0),
]
RID = {r[0]: i for i, r in enumerate(REGIOES)}
PRAIA_ID, OCEANO_ID = 16, 0
NUM_BIOMA = np.array([r[2] for r in REGIOES] + [PRAIA_ID, OCEANO_ID], dtype=np.int32)
R_PRAIA, R_OCEANO = len(REGIOES), len(REGIOES) + 1

# ---------------------------------------------------------------------------
# Ruído (numpy puro)
# ---------------------------------------------------------------------------

_rng_global = np.random.default_rng(SEMENTE)


def _suave(t):
    return t * t * (3 - 2 * t)


def ruido(celula, semente, n=N):
    """Ruído de valor suave na grade inteira (n x n), valores em [-1, 1]."""
    rng = np.random.default_rng(semente)
    m = n // celula + 3
    g = rng.uniform(-1, 1, (m, m)).astype(np.float32)
    p = np.arange(n, dtype=np.float32) / celula
    i = p.astype(np.int32)
    f = _suave(p - i).astype(np.float32)
    linhas = g[:, i] * (1 - f) + g[:, i + 1] * f  # (m, n) ao longo de x
    return (linhas[i, :] * (1 - f)[:, None] + linhas[i + 1, :] * f[:, None]).T  # [x, z]


def fbm(celula, semente, oitavas=4, n=N):
    t = np.zeros((n, n), np.float32)
    a, s = 1.0, 0.0
    for o in range(oitavas):
        c = max(2, celula >> o)
        t += a * ruido(c, semente + o * 7919, n)
        s += a
        a *= 0.5
    return t / s


_FBM_BORDA = None


def fbm_local(x0, x1, z0, z1):
    """Ruído de borda (em [-1, 1]) recortado da grade inteira, calculado uma vez só."""
    global _FBM_BORDA
    if _FBM_BORDA is None:
        _FBM_BORDA = fbm(36, 44, 3)
    return _FBM_BORDA[x0:x1, z0:z1]


def borrar(a, r):
    """Borrão de caixa separável (3 passadas ~ gaussiano) com borda replicada."""
    a = a.astype(np.float32)
    for _ in range(3):
        for eixo in (0, 1):
            p = np.pad(a, [((r + 1, r) if e == eixo else (0, 0)) for e in (0, 1)], mode="edge")
            c = np.cumsum(p, axis=eixo, dtype=np.float64)
            if eixo == 0:
                a = ((c[2 * r + 1:, :] - c[:-2 * r - 1, :]) / (2 * r + 1)).astype(np.float32)
            else:
                a = ((c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)).astype(np.float32)
    return a


def semente_de(texto):
    """Semente estável (o hash() do Python muda a cada execução)."""
    return zlib.crc32(texto.encode("utf-8")) & 0xFFFF


# ---------------------------------------------------------------------------
# Rede do add-on (posições exatas do jogo)
# ---------------------------------------------------------------------------


def rede():
    os.makedirs(TMP, exist_ok=True)
    dados = open(os.path.join(RAIZ, "SangueDePrata_BP", "scripts", "dados.js"), encoding="utf-8").read()
    open(os.path.join(TMP, "dados.mjs"), "w", encoding="utf-8").write(dados)
    src = open(os.path.join(RAIZ, "src", "scripts", "rede.js"), encoding="utf-8").read().replace('"./dados.js"', '"./dados.mjs"')
    open(os.path.join(TMP, "rede.mjs"), "w", encoding="utf-8").write(src)
    calc = """
import * as R from "./rede.mjs"; import fs from "fs";
const spawn = { x: 0, z: 0 }; const L = %d; R.definirLimiteVilas(%d);
const ligs = new Map(); const vilas = [];
const c0 = R.celulaDe(-L, -L), c1 = R.celulaDe(L, L);
for (let i = c0.cx; i <= c1.cx; i++) for (let j = c0.cz; j <= c1.cz; j++) {
  for (const l of R.ligacoesPerto(i, j, spawn)) ligs.set(l.chave, l);
  const v = R.vilaValida(i, j, spawn); if (v) vilas.push({ ...v, regiao: R.regiaoDe(v.x, v.z, spawn) });
}
const r = [], p = [];
for (const l of ligs.values()) for (const arr of R.rasterizar(l.pts, spawn).values()) for (const [x, z, t] of arr) (t === "r" ? r : p).push(x, z);
const forts = R.fortalezas(spawn).map((f) => ({ ...f, meio: R.meioFortaleza(f.id) }));
fs.writeFileSync(process.argv[2], JSON.stringify({ r, p, vilas, forts, caps: R.capitais(spawn), academia: R.posAcademia(spawn),
  meio: { vila: R.MEIO_VILA, cidade: R.MEIO_CIDADE, academia: R.MEIO_ACADEMIA, praca: R.RAIO_PRACA } }));
""" % (META, RAIO_VILAS)
    open(os.path.join(TMP, "calc.mjs"), "w").write(calc)
    saida = os.path.join(TMP, "rede.json")
    subprocess.run(["node", os.path.join(TMP, "calc.mjs"), saida], check=True)
    return json.load(open(saida))


# ---------------------------------------------------------------------------
# Terreno
# ---------------------------------------------------------------------------


class Terreno:
    pass


def _costa(theta):
    """Raio da costa por ângulo: cabos e baías, sempre além de COSTA_MIN."""
    rng = np.random.default_rng(SEMENTE + 5)
    r = np.zeros_like(theta)
    for k, a in ((2, 30), (3, 26), (5, 22), (7, 16), (11, 12), (17, 8), (23, 6)):
        r += a * np.sin(k * theta + rng.uniform(0, 2 * np.pi))
    r = (r - r.min()) / (r.max() - r.min())
    return COSTA_MIN + 20 + r * 60  # até ~1740: sobra mar para chegar ao fundo plano antes da borda


def _linha(pts, passo=3.0):
    """Polilinha densa a partir de pontos de controle."""
    out = []
    for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
        L = math.hypot(bx - ax, bz - az)
        n = max(1, int(L / passo))
        for i in range(n):
            t = i / n
            out.append((ax + (bx - ax) * t, az + (bz - az) * t))
    out.append(pts[-1])
    return np.array(out, np.float32)


def _meandro(pts, amp, onda, sem):
    """Desloca a linha para os lados com ondas suaves (curvas de rio)."""
    d = np.zeros(len(pts), np.float32)
    seg = np.diff(pts, axis=0)
    s = np.concatenate([[0], np.cumsum(np.hypot(seg[:, 0], seg[:, 1]))])
    rng = np.random.default_rng(sem)
    for k in range(3):
        lam = onda / (k + 1) * rng.uniform(0.8, 1.2)
        d += amp / (k + 1.5) * np.sin(2 * np.pi * s / lam + rng.uniform(0, 6.28))
    ten = np.minimum(1, np.minimum(s / 80, (s[-1] - s) / 80))
    tang = np.gradient(pts, axis=0)
    tang /= np.maximum(1e-6, np.hypot(tang[:, 0], tang[:, 1]))[:, None]
    nrm = np.stack([-tang[:, 1], tang[:, 0]], 1)
    return pts + nrm * (d * ten)[:, None], s


# rios de Ermeria (pontos de controle; a largura cresce rio abaixo)
RIOS = [
    ("Rio Prateado", [(-380, -1380), (-300, -1000), (-420, -620), (-300, -330), (-560, -120), (-900, -240),
                      (-1180, -60), (-1340, 200), (-1520, 300), (-1800, 360)], 5, 15),
    ("Rio Uivante", [(620, -1180), (760, -820), (1060, -560), (1240, -240), (1480, -380), (1800, -330)], 4, 12),
    ("Rio Dourado", [(160, 260), (40, 420), (-120, 800), (-420, 1060), (-620, 1300), (-760, 1800)], 4, 11),
    ("Rio das Sombras", [(1160, 360), (1300, 640), (1420, 900), (1800, 1060)], 3, 9),
]

LAGOS = [  # nome, x, z, raio x, raio z, gelado
    ("Lago Espelho", 980, -120, 70, 46, False),
    ("Lago Gélido", -620, -1180, 90, 60, True),
    ("Oásis de Âmbar", 520, 1080, 30, 24, False),
    ("Poço das Brumas", -1060, 520, 60, 50, False),
    ("Lagoa Esmeralda", 1060, 1000, 40, 36, False),
]


def _dist_linha(X0_, Z0_, pts, raio):
    """Distância de cada coluna (na janela) à polilinha + índice do segmento mais próximo.

    Cada segmento só é medido numa janelinha em volta dele (raio = alcance do vale)."""
    d = np.full(X0_.shape, 1e9, np.float32)
    idx = np.zeros(X0_.shape, np.int32)
    bx0, bz0 = X0_[0, 0], Z0_[0, 0]
    nx, nz = X0_.shape
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        i0 = int(max(0, min(ax, bx) - raio - bx0)); i1 = int(min(nx, max(ax, bx) + raio - bx0 + 1))
        j0 = int(max(0, min(az, bz) - raio - bz0)); j1 = int(min(nz, max(az, bz) + raio - bz0 + 1))
        if i0 >= i1 or j0 >= j1:
            continue
        xx, zz = X0_[i0:i1, j0:j1], Z0_[i0:i1, j0:j1]
        vx, vz = bx - ax, bz - az
        L2 = vx * vx + vz * vz + 1e-9
        t = np.clip(((xx - ax) * vx + (zz - az) * vz) / L2, 0, 1)
        dd = np.hypot(xx - (ax + t * vx), zz - (az + t * vz))
        dj = d[i0:i1, j0:j1]
        m = dd < dj
        dj[m] = dd[m]
        idx[i0:i1, j0:j1][m] = i
    return d, idx


def terreno(R):
    t0 = time.time()
    T = Terreno()
    coord = np.arange(N, dtype=np.float32) + X0 + 0.5
    X = np.repeat(coord[:, None], N, 1)  # [x, z]
    Z = np.repeat(coord[None, :], N, 0)
    raio = np.hypot(X, Z)
    teta = np.arctan2(Z, X)

    # deformação das fronteiras (orgânicas, mas perto das do jogo)
    wt = teta + 0.10 * fbm(420, 11, 3)
    wr = raio + 120 * fbm(300, 12, 3)
    # nação: 0 tharnvale (leste), 1 solcardia (sul), 2 brumaria (oeste), 3 valmora (norte)
    ang = np.mod(wt + np.pi / 4, 2 * np.pi)
    nacao = (ang // (np.pi / 2)).astype(np.int8)
    ruido_reg = fbm(140, 13, 3)
    # distância angular até a diagonal mais próxima (fronteira entre nações)
    diag = np.abs(np.mod(wt, np.pi / 2) - np.pi / 4)  # 0 na diagonal

    reg = np.full((N, N), RID["campos_ermeria"], np.int8)

    def faixa(mask, rid):
        reg[mask] = RID[rid]

    rr = wr + 70 * ruido_reg
    leste, sul, oeste, norte = (nacao == 0), (nacao == 1), (nacao == 2), (nacao == 3)
    # Tharnvale (leste)
    faixa(leste & (rr >= 230), "mata_antiga")
    faixa(leste & (rr >= 560) & (teta < 0.05), "bosque_prata")
    faixa(leste & (rr >= 1140), "floresta_sombria")
    faixa(leste & (rr >= 380) & (rr < 1140) & (ruido_reg > 0.32), "campos_ermeria")
    # Valmora (norte)
    faixa(norte & (rr >= 230), "taiga_cinzenta")
    faixa(norte & (rr >= 640), "pinhal_geada")
    faixa(norte & (rr >= 1080), "ermos_gelados")
    # Solcárdia (sul)
    faixa(sul & (rr >= 230), "terras_rubras")
    faixa(sul & (rr >= 720), "dunas_ocre")
    faixa(sul & (rr >= 1240), "canions_ferrugem")
    # Brumária (oeste)
    faixa(oeste & (rr >= 260), "mata_antiga")
    faixa(oeste & (rr >= 480), "pantano_brumas")
    faixa(oeste & (rr >= 480) & (ruido_reg > 0.38), "floresta_sombria")
    # fronteiras: charneca entre Valmora e Tharnvale, selva entre Solcárdia e Tharnvale,
    # bosque de prata entre Valmora e Brumária, cânions entre Solcárdia e Brumária
    nordeste = (np.abs(wt + np.pi / 4) < 0.30 + 0.12 * ruido_reg) & (rr > 420)
    faixa(nordeste, "charneca_uivante")
    sudeste = (np.abs(wt - np.pi / 4) < 0.26 + 0.12 * ruido_reg) & (rr > 560)
    faixa(sudeste, "selva_esmeralda")
    noroeste = (np.abs(np.abs(wt) - 3 * np.pi / 4) < 0.16 + 0.1 * ruido_reg) & (wt < 0) & (rr > 360) & (rr < 1000)
    faixa(noroeste, "bosque_prata")
    sudoeste = (np.abs(wt - 3 * np.pi / 4) < 0.14 + 0.1 * ruido_reg) & (rr > 1000)
    faixa(sudoeste, "canions_ferrugem")
    del ruido_reg, diag, ang

    # parâmetros de relevo por região, misturados suavemente
    P = np.array([r[3:8] for r in REGIOES], np.float32)
    base = borrar(P[reg, 0], 36)
    colina = borrar(P[reg, 1], 36)
    montanha = borrar(P[reg, 2], 48)
    terraco = borrar(P[reg, 3], 30)
    duna = borrar(P[reg, 4], 30)
    print("  regiões", round(time.time() - t0, 1))

    h = base + colina * fbm(160, 21, 4)
    crista = 1 - np.abs(fbm(260, 22, 5))
    h += montanha * (crista ** 2.2) * (0.55 + 0.45 * (fbm(500, 23, 2) + 1) / 2)
    h += montanha * 0.18 * fbm(60, 24, 3)
    if True:  # dunas: cristas alongadas e deformadas
        dz = Z + 40 * fbm(200, 25, 2)
        dx = X + 30 * fbm(180, 26, 2)
        h += duna * (0.5 + 0.5 * np.sin(dz / 23 + dx / 61)) ** 2 + duna * 0.3 * fbm(40, 27, 2)
    # terraços (savanas e cânions)
    deg = np.floor(h / 7) * 7 + 7 * _suave(np.clip((h - np.floor(h / 7) * 7) / 7 * 3 - 1.6, 0, 1))
    h = h * (1 - terraco) + deg * terraco
    # cânions: fendas secas nos ermos do sul
    fenda = np.abs(fbm(220, 28, 3))
    corte = (fenda < 0.06) * (reg == RID["canions_ferrugem"])
    h = np.where(corte, np.minimum(h, 66 + fenda * 120), h)
    del crista, fenda, deg
    print("  relevo", round(time.time() - t0, 1))

    # pântano: poças rasas
    pant = borrar((reg == RID["pantano_brumas"]).astype(np.float32), 10)
    h = h - pant * np.clip(fbm(26, 29, 2) * 4, 0, 2.2)

    # costa: o continente afunda no mar até o fundo plano
    rc = _costa(teta + 0.03 * fbm(90, 30, 2))
    dentro = rc + 18 * fbm(40, 31, 3) - raio  # >0 em terra
    perto = np.clip(dentro / 90, 0, 1)
    h = MAR + 1.5 + (h - MAR - 1.5) * _suave(perto)
    mar = dentro < 0
    prof = np.clip(-dentro * 0.45 + 3, 3, MAR - FUNDO)
    h = np.where(mar, MAR - prof, h)
    # arquipélago gelado nos cantos do norte: ilhas altas, de paredões, separadas por fiordes
    T.ilha = np.zeros((N, N), bool)
    for cx, cz, sem in ((-1430, -1430, 51), (1430, -1430, 52)):
        i0, i1 = int(cx - X0 - 360), int(cx - X0 + 361)
        j0, j1 = int(cz - X0 - 360), int(cz - X0 + 361)
        i0, j0, i1, j1 = max(40, i0), max(40, j0), min(N - 40, i1), min(N - 40, j1)
        sx, sz = slice(i0, i1), slice(j0, j1)
        dc = np.hypot(X[sx, sz] - cx, Z[sx, sz] - cz) / 340
        ruido_i = fbm(80, sem, 3, n=N)[sx, sz]
        fiorde = np.abs(fbm(46, sem + 9, 3, n=N)[sx, sz])
        v = ruido_i + 0.42 * (1 - dc) - 0.22 - 0.35 * np.clip(0.08 - fiorde, 0, 1) * 4
        v = np.where(dc < 1, v, -1)
        v = np.where(dentro[sx, sz] < -35, v, -1)  # canal entre o continente e as ilhas
        hn = MAR - 8 + v * 170
        terra = hn >= MAR
        h[sx, sz] = np.where(v > -0.5, np.maximum(np.minimum(hn, 200), h[sx, sz]), h[sx, sz])
        mar[sx, sz] &= ~terra
        dentro[sx, sz] = np.where(terra, 22, dentro[sx, sz])
        reg[sx, sz] = np.where(terra, np.where(hn > MAR + 34, RID["ermos_gelados"], RID["pinhal_geada"]), reg[sx, sz])
        T.ilha[sx, sz] |= terra
    T.dentro = dentro
    print("  costa e arquipélago", round(time.time() - t0, 1))

    # rios
    T.rio = np.zeros((N, N), bool)
    T.rios = []
    tremor = fbm(30, 32, 2)
    for nome, pts, w0, w1 in RIOS:
        linha, s = _meandro(_linha(pts, 4.0), 46, 520, semente_de(nome))
        T.rios.append((nome, linha))
        largura = w0 + (w1 - w0) * (s / s[-1])
        x0 = int(max(0, linha[:, 0].min() - 120 - X0)), int(min(N, linha[:, 0].max() + 120 - X0))
        z0 = int(max(0, linha[:, 1].min() - 120 - X0)), int(min(N, linha[:, 1].max() + 120 - X0))
        sx, sz = slice(*x0), slice(*z0)
        d, idx = _dist_linha(X[sx, sz], Z[sx, sz], linha, 150)
        w = largura[np.minimum(idx, len(largura) - 1)] + 1.6 * tremor[sx, sz]
        hv = h[sx, sz]
        vale = 26 + 0.6 * np.clip(hv - MAR, 0, 120)
        k = _suave(np.clip((d - w) / vale, 0, 1))
        alvo = MAR + 2 + (hv - MAR - 2) * k
        hv = np.where(d < w + vale, np.minimum(hv, alvo), hv)
        leito = d < w
        hv = np.where(leito, np.minimum(hv, MAR - 1.5 - 3.5 * (1 - d / np.maximum(w, 1))), hv)
        h[sx, sz] = hv
        T.rio[sx, sz] |= leito & (dentro[sx, sz] > 0)
        reg[sx, sz] = np.where(leito & (dentro[sx, sz] > 0), RID["rio_ermeria"], reg[sx, sz])
    # lagos
    T.gelado = np.zeros((N, N), bool)
    for nome, lx, lz, ax, az, gel in LAGOS:
        e = ((X - lx) / ax) ** 2 + ((Z - lz) / az) ** 2 + 0.25 * fbm(24, semente_de(nome), 2)
        lago = e < 1
        h = np.where(e < 2.2, np.minimum(h, MAR + 1 + (h - MAR - 1) * _suave(np.clip((e - 1) / 1.2, 0, 1))), h)
        h = np.where(lago, np.minimum(h, MAR - 1 - 6 * (1 - e)), h)
        if gel:
            T.gelado |= lago
    del tremor
    print("  rios e lagos", round(time.time() - t0, 1))

    # Vale do Uivo: região própria da Escola do Lobo. Morro rochoso com o Bastião no topo, vale de
    # pinheiros nevados em volta, lago glacial e um anel de serras com um único desfiladeiro de entrada.
    lobo = next(f for f in R["forts"] if f["id"] == "lobo")
    lx, lz = int(lobo["x"] - X0), int(lobo["z"] - X0)
    RV = 380
    x0, x1, z0, z1 = max(0, lx - RV), min(N, lx + RV + 1), max(0, lz - RV), min(N, lz + RV + 1)
    sx, sz = slice(x0, x1), slice(z0, z1)
    dx_, dz_ = np.meshgrid(np.arange(x0, x1) - lx, np.arange(z0, z1) - lz, indexing="ij")
    torto = fbm(70, 41, 3)[sx, sz]
    d = np.hypot(dx_, dz_) * (1 + 0.16 * torto)
    ang = np.arctan2(dz_, dx_)
    hv = h[sx, sz]
    F = float(np.clip(np.median(hv[d < 60]), 84, 100))
    rocha = fbm(22, 42, 3)[sx, sz]
    crista = 1 - np.abs(fbm(60, 43, 4)[sx, sz])
    # entrada: o desfiladeiro aponta para o centro do continente, por onde chega a estrada
    a_ent = math.atan2(-lz + META, -lx + META)
    dif = np.abs(np.mod(ang - a_ent + np.pi, 2 * np.pi) - np.pi)
    passo = _suave(np.clip(1 - dif / 0.32, 0, 1))
    # mais dois desfiladeiros, ligando o vale às terras vizinhas
    for extra in (2.1, -2.3):
        dif2 = np.abs(np.mod(ang - a_ent - extra + np.pi, 2 * np.pi) - np.pi)
        passo = np.maximum(passo, _suave(np.clip(1 - dif2 / 0.22, 0, 1)))
    fundo = F - 12 + 3 * rocha
    morro = F - 12 + 12 * _suave(np.clip((112 - d) / 34, 0, 1)) + np.clip(rocha, 0, 1) * 7 * (d > 80) * (d < 110)
    serra = fundo + (58 + 34 * crista) * _suave(np.clip((d - 165) / 85, 0, 1)) * _suave(np.clip((330 - d) / 70, 0, 1))
    serra = serra * (1 - passo) + (fundo - 2 + 6 * rocha) * passo
    alvo = np.maximum(morro, serra)
    # lago glacial do lado oposto à entrada
    lgx, lgz = 135 * math.cos(a_ent + np.pi), 135 * math.sin(a_ent + np.pi)
    el = np.hypot(dx_ - lgx, dz_ - lgz) / 26 + 0.18 * torto
    alvo = np.where(el < 1.9, np.minimum(alvo, F - 13 + 9 * _suave(np.clip((el - 1) / 0.9, 0, 1))), alvo)
    lago = el < 1
    alvo = np.where(lago, np.minimum(alvo, F - 15 - 5 * (1 - el)), alvo)
    w = _suave(np.clip((RV - 20 - d) / 70, 0, 1))
    h[sx, sz] = hv * (1 - w) + alvo * w
    # o lago fica acima do mar: guardo a cota para a água
    T.lago_uivo = (sx, sz, lago & (w > .99), int(F - 13))
    rv = reg[sx, sz]
    reg[sx, sz] = np.where(w > 0.5, np.where((d > 175) & (passo < .5), RID["charneca_uivante"], RID["pinhal_geada"]), rv)
    del torto, rocha, crista, dif, passo, fundo, morro, serra, alvo, el
    print("  Vale do Uivo: topo", F, round(time.time() - t0, 1))

    # áreas planas das construções do add-on (o script ergue tudo em cima)
    T.reservado = np.zeros((N, N), bool)
    sitios = [(0, 0, R["meio"]["praca"] + 10, "praca")]
    sitios += [(f["x"], f["z"], f["meio"], "fort") for f in R["forts"]]
    sitios += [(c["x"], c["z"], R["meio"]["cidade"], "cidade") for c in R["caps"]]
    sitios += [(R["academia"]["x"], R["academia"]["z"], R["meio"]["academia"], "academia")]
    sitios += [(v["x"], v["z"], R["meio"]["vila"], "vila") for v in R["vilas"]]
    T.sitios = sitios
    for sx_, sz_, meio, tipo in sitios:
        borda = 34 if tipo in ("cidade", "fort") else 26
        a = int(sx_ - X0), int(sz_ - X0)
        m = meio + 4 + borda
        x0, x1 = max(0, a[0] - m), min(N, a[0] + m + 1)
        z0, z1 = max(0, a[1] - m), min(N, a[1] + m + 1)
        if x0 >= x1 or z0 >= z1:
            continue
        janela = h[x0:x1, z0:z1]
        cx_, cz_ = np.meshgrid(np.arange(x0, x1) - a[0], np.arange(z0, z1) - a[1], indexing="ij")
        dq = np.maximum(np.abs(cx_), np.abs(cz_))
        if tipo == "fort" and abs(sx_ - lobo["x"]) < 1 and abs(sz_ - lobo["z"]) < 1:
            # o Bastião é octogonal e já vem pronto: núcleo redondo e justo, o morro faz o resto
            meio = 44
            dq = np.hypot(cx_, cz_)
        nucleo = dq <= meio + 4
        nivel = float(np.median(janela[nucleo]))
        nivel = max(MAR + 2, min(nivel, 118 if tipo == "fort" else 104))
        # borda orgânica: quadrado de cantos redondos + ruído, para não ficar um "quadradão" no relevo
        dr = (np.abs(cx_) ** 4 + np.abs(cz_) ** 4) ** 0.25 / 1.19
        dr = np.maximum(dr, dq) + (borda * 0.45) * (1 + fbm_local(x0, x1, z0, z1))
        k = _suave(np.clip((dr - meio - 4 - borda * 0.45) / (borda * 1.6), 0, 1))
        k = np.where(nucleo, 0, k)
        h[x0:x1, z0:z1] = nivel + (janela - nivel) * k
        T.reservado[x0:x1, z0:z1] |= dq <= meio + 6
        # sítio sobre rio/lago: aterra
        T.rio[x0:x1, z0:z1] &= ~nucleo
        T.gelado[x0:x1, z0:z1] &= ~nucleo
    print("  sítios", round(time.time() - t0, 1))

    # estradas: aplaina um pouco o leito
    T.estrada = np.zeros((N, N), bool)
    rx = np.array(R["r"][0::2], np.int32) - X0
    rz = np.array(R["r"][1::2], np.int32) - X0
    ok = (rx >= 0) & (rx < N) & (rz >= 0) & (rz < N)
    T.estrada[rx[ok], rz[ok]] = True
    larga = borrar(T.estrada.astype(np.float32), 3) > 0.02
    hs = borrar(h, 6)
    h = np.where(larga & ~T.rio & ~T.reservado, h * 0.35 + hs * 0.65, h)
    T.poste = np.zeros((N, N), bool)
    px = np.array(R["p"][0::2], np.int32) - X0
    pz = np.array(R["p"][1::2], np.int32) - X0
    ok = (px >= 0) & (px < N) & (pz >= 0) & (pz < N)
    T.poste[px[ok], pz[ok]] = True

    T.h = np.clip(np.round(h), -50, 300).astype(np.int16)
    T.agua = (T.h < MAR)
    # nível da água por coluna (o mar e os rios em MAR; o lago glacial do Vale do Uivo mais alto)
    T.nivel = np.full((N, N), MAR, np.int16)
    lsx, lsz, lmask, lniv = T.lago_uivo
    T.nivel[lsx, lsz][lmask] = lniv
    T.agua[lsx, lsz] |= lmask & (T.h[lsx, lsz] < lniv)
    T.mar = mar
    T.praia = (~mar) & (dentro < 26 + 10 * fbm(50, 33, 2)) & (T.h <= MAR + 3) & (reg != RID["ermos_gelados"])
    T.reg = reg
    bio = np.where(T.mar, R_OCEANO, np.where(T.praia & ~T.rio, R_PRAIA, reg))
    T.bioma = NUM_BIOMA[bio].astype(np.int32)
    T.ruido = fbm(18, 40, 2)
    T.ruido2 = fbm(70, 41, 3)
    T.X, T.Z = X, Z
    print("  terreno pronto", round(time.time() - t0, 1))
    return T


# ---------------------------------------------------------------------------
# Superfície por coluna
# ---------------------------------------------------------------------------


def superficie(T):
    """Bloco do topo e das camadas logo abaixo para cada coluna."""
    reg, h, r1, r2 = T.reg, T.h, T.ruido, T.ruido2
    topo = np.full(h.shape, GRAMA, np.int32)
    sub = np.full(h.shape, TERRA, np.int32)
    prof = np.full(h.shape, 3, np.int8)
    inclin = np.zeros(h.shape, np.float32)
    hf = h.astype(np.float32)
    inclin[1:-1, 1:-1] = np.maximum(np.abs(hf[2:, 1:-1] - hf[:-2, 1:-1]), np.abs(hf[1:-1, 2:] - hf[1:-1, :-2])) / 2

    def em(nome):
        return reg == RID[nome]

    m = em("floresta_sombria")
    topo[m & (r1 > 0.25)] = PODZOL
    topo[m & (r1 < -0.35)] = TERRA_G
    topo[m & (r2 > 0.45)] = MUSGO
    m = em("taiga_cinzenta")
    topo[m & (r1 > 0.3)] = PODZOL
    topo[m & (r1 < -0.4)] = TERRA_G
    m = em("pinhal_geada") | em("ermos_gelados")
    topo[m] = GRAMA
    m = em("ermos_gelados")
    topo[m & (h > 104)] = NEVE
    topo[m & (r2 > 0.35)] = NEVE
    m = em("charneca_uivante")
    topo[m & (r1 > 0.35)] = TERRA_G
    topo[m & (r1 < -0.45)] = CASCALHO
    m = em("pantano_brumas")
    topo[m & (r1 > 0.45)] = LAMA
    sub[m] = LAMA
    m = em("terras_rubras")
    topo[m & (r1 > 0.42)] = TERRA_G
    topo[m & (r2 < -0.5)] = AREIA_V
    m = em("dunas_ocre")
    topo[m] = AREIA
    sub[m] = AREIA
    prof[m] = 4
    m = em("canions_ferrugem")
    topo[m] = AREIA_V
    sub[m] = TERRACOTAS[0]
    prof[m] = 2
    m = em("selva_esmeralda")
    topo[m & (r1 > 0.45)] = PODZOL
    # encostas íngremes viram rocha
    rocha = inclin > 2.2
    pedra_mon = np.where(reg == RID["charneca_uivante"], ANDES, np.where(reg == RID["ermos_gelados"], PEDRA, PEDRA))
    topo = np.where(rocha & (reg != RID["dunas_ocre"]) & (reg != RID["canions_ferrugem"]), pedra_mon, topo)
    topo = np.where(rocha & (reg == RID["ermos_gelados"]) & (h > 120), NEVE, topo)
    sub = np.where(rocha & (reg != RID["canions_ferrugem"]), PEDRA, sub)
    # cumes muito altos: pedra e neve
    alto = h > 150
    topo = np.where(alto, np.where(r1 > -0.1, NEVE, PEDRA), topo)
    # praias e fundos
    topo = np.where(T.praia, AREIA, topo)
    sub = np.where(T.praia, AREIA, sub)
    sub = np.where(T.praia & (reg == RID["dunas_ocre"]), ARENITO, sub)
    fundo = T.agua
    leito = np.where(r1 > 0.3, ARGILA, np.where(r1 < -0.3, CASCALHO, AREIA))
    leito = np.where(reg == RID["pantano_brumas"], LAMA, leito)
    topo = np.where(fundo & ~T.mar, leito, topo)
    topo = np.where(T.mar, AREIA, topo)
    sub = np.where(fundo, AREIA, sub)
    # estradas (o script também refaz as dele ao passar)
    est = T.estrada & ~fundo
    topo = np.where(est, np.where(r1 > 0.55, CASCALHO, CAMINHO), topo)
    prof[T.mar] = 2  # 3 camadas de areia no fundo, igual ao mar plano em volta
    T.topo, T.sub, T.prof = topo, sub, prof
    T.neve = (reg == RID["pinhal_geada"]) | (reg == RID["ermos_gelados"]) | (h > 140)


# ---------------------------------------------------------------------------
# Árvores, plantas e marcos
# ---------------------------------------------------------------------------

F = {}  # atalhos de blocos de árvores


def _folhas(n):
    return B(n + "_leaves", persistent_bit=True)


def _arvores_blocos():
    for t in ("oak", "birch", "spruce", "dark_oak", "acacia", "jungle", "mangrove"):
        F[t] = (B(t + "_log"), _folhas(t))
    F["azalea"] = B("azalea_leaves", persistent_bit=True)


_arvores_blocos()


def _bola(cx, cy, cz, r, folha, rng, falha=0.12):
    out = []
    ri = int(math.ceil(r))
    for dx in range(-ri, ri + 1):
        for dy in range(-ri, ri + 1):
            for dz in range(-ri, ri + 1):
                d = math.sqrt(dx * dx + dy * dy * 1.4 + dz * dz)
                if d <= r and not (d > r - 1 and rng.random() < falha):
                    out.append((cx + dx, cy + dy, cz + dz, folha))
    return out


def arvore(tipo, rng):
    """Lista de (dx, dy, dz, bloco) a partir da base do tronco (dy=0 é o primeiro bloco acima do chão)."""
    b = []
    if tipo in ("carvalho", "carvalho_grande", "carvalho_pantano"):
        tr, fo = F["oak"]
        grande = tipo == "carvalho_grande"
        alt = rng.integers(9, 13) if grande else rng.integers(5, 8)
        b += [(0, y, 0, tr) for y in range(alt)]
        if tipo == "carvalho_pantano":
            b += _bola(0, alt - 1, 0, 3.4, fo, rng, 0.3)
            b = [p for p in b if p[1] >= alt - 2]
            b += [(0, y, 0, tr) for y in range(alt)]
            return b
        if grande:
            for _ in range(rng.integers(3, 5)):
                a = rng.uniform(0, 6.28)
                y0 = rng.integers(alt // 2, alt - 1)
                comp = rng.integers(3, 5)
                for i in range(1, comp + 1):
                    b.append((int(round(math.cos(a) * i)), y0 + i // 2, int(round(math.sin(a) * i)), tr))
                ex, ez = int(round(math.cos(a) * comp)), int(round(math.sin(a) * comp))
                b += _bola(ex, y0 + comp // 2 + 1, ez, 2.6, fo, rng)
            b += _bola(0, alt, 0, 3.2, fo, rng)
        else:
            b += _bola(0, alt - 1, 0, 2.6, fo, rng)
    elif tipo == "betula":
        tr, fo = F["birch"]
        alt = rng.integers(7, 11)
        b += [(0, y, 0, tr) for y in range(alt)]
        for y in range(alt - 4, alt + 2):
            r = 2.2 if y < alt else 1.2
            b += [p for p in _bola(0, y, 0, r, fo, rng, 0.25) if p[1] == y]
    elif tipo in ("abeto", "abeto_neve"):
        tr, fo = F["spruce"]
        alt = rng.integers(9, 17)
        b += [(0, y, 0, tr) for y in range(alt)]
        y = alt + 1
        r = 0.6
        while y > 2:
            for dx in range(-3, 4):
                for dz in range(-3, 4):
                    if dx * dx + dz * dz <= r * r + 0.3 and (dx or dz or y >= alt):
                        b.append((dx, y, dz, fo))
            y -= 1
            r = r + 0.55 if (alt + 1 - y) % 3 else max(0.6, r - 1.1)
            r = min(r, 3.2)
    elif tipo == "carvalho_escuro":
        tr, fo = F["dark_oak"]
        alt = rng.integers(6, 9)
        for dx in (0, 1):
            for dz in (0, 1):
                b += [(dx, y, dz, tr) for y in range(alt)]
        for y in range(alt - 2, alt + 2):
            r = 4.6 if y < alt else 3.2
            for dx in range(-5, 7):
                for dz in range(-5, 7):
                    if (dx - 0.5) ** 2 + (dz - 0.5) ** 2 <= r * r and rng.random() > 0.08:
                        b.append((dx, y, dz, fo))
    elif tipo == "acacia":
        tr, fo = F["acacia"]
        alt = rng.integers(4, 6)
        a = rng.uniform(0, 6.28)
        x = z = 0
        for y in range(alt + 2):
            if y >= 2:
                x, z = int(round(math.cos(a) * (y - 1))), int(round(math.sin(a) * (y - 1)))
            b.append((x, y, z, tr))
        for dx in range(-3, 4):
            for dz in range(-3, 4):
                if abs(dx) + abs(dz) <= 4:
                    b.append((x + dx, alt + 2, z + dz, fo))
                if abs(dx) + abs(dz) <= 1:
                    b.append((x + dx, alt + 3, z + dz, fo))
    elif tipo == "selva":
        tr, fo = F["jungle"]
        alt = rng.integers(14, 22)
        for dx in (0, 1):
            for dz in (0, 1):
                b += [(dx, y, dz, tr) for y in range(alt)]
        b += _bola(0, alt, 0, 4.2, fo, rng)
        for _ in range(3):
            a = rng.uniform(0, 6.28)
            y0 = rng.integers(alt // 2, alt - 3)
            ex, ez = int(round(math.cos(a) * 3)), int(round(math.sin(a) * 3))
            b += [(int(round(math.cos(a) * i)), y0, int(round(math.sin(a) * i)), tr) for i in range(1, 4)]
            b += _bola(ex, y0 + 1, ez, 2.2, fo, rng)
    elif tipo == "arbusto_selva":
        tr, fo = F["jungle"]
        b.append((0, 0, 0, tr))
        b += _bola(0, 1, 0, 2.0, fo, rng, 0.3)
    elif tipo == "mangue":
        tr, fo = F["mangrove"]
        raiz = B("mangrove_roots")
        alt = rng.integers(7, 11)
        b += [(0, y, 0, tr) for y in range(2, alt)]
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            b += [(dx, 0, dz, raiz), (dx, 1, dz, raiz), (0, 1, 0, raiz), (0, 0, 0, raiz)]
        b += _bola(0, alt, 0, 3.3, fo, rng, 0.25)
    elif tipo == "morta":
        tr = F["dark_oak"][0] if rng.random() < 0.5 else F["oak"][0]
        alt = rng.integers(4, 8)
        b += [(0, y, 0, tr) for y in range(alt)]
        for _ in range(rng.integers(1, 3)):
            a = rng.uniform(0, 6.28)
            y0 = rng.integers(2, alt)
            b += [(int(round(math.cos(a) * i)), y0 + i // 2, int(round(math.sin(a) * i)), tr) for i in range(1, 3)]
    elif tipo == "palmeira":
        tr, fo = F["jungle"]
        alt = rng.integers(6, 9)
        a = rng.uniform(0, 6.28)
        x = z = 0
        for y in range(alt):
            if y > alt // 2:
                x, z = int(round(math.cos(a) * (y - alt // 2) * 0.5)), int(round(math.sin(a) * (y - alt // 2) * 0.5))
            b.append((x, y, z, tr))
        b.append((x, alt, z, fo))
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for i in (1, 2, 3):
                b.append((x + dx * i, alt - (1 if i == 3 else 0), z + dz * i, fo))
        for dx, dz in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            b.append((x + dx, alt, z + dz, fo))
    elif tipo == "cacto":
        c = B("cactus")
        b += [(0, y, 0, c) for y in range(rng.integers(1, 4))]
    elif tipo == "rocha":
        pedra = [B("cobblestone"), B("mossy_cobblestone"), ANDES, TUFO][rng.integers(0, 4)]
        b += _bola(0, 0, 0, rng.uniform(1.3, 2.4), pedra, rng, 0.35)
    return b


# densidade de árvores por região: (tipo, peso, espaçamento médio)
FLORA = {
    "campos_ermeria": ([("carvalho", 6), ("carvalho_grande", 1), ("rocha", 1)], 34),
    "bosque_prata": ([("betula", 9), ("carvalho", 1)], 5),
    "mata_antiga": ([("carvalho", 6), ("carvalho_grande", 3), ("betula", 1)], 5),
    "floresta_sombria": ([("carvalho_escuro", 8), ("morta", 1), ("carvalho_grande", 1)], 5),
    "taiga_cinzenta": ([("abeto", 9), ("rocha", 1)], 5),
    "pinhal_geada": ([("abeto_neve", 9), ("rocha", 1)], 7),
    "charneca_uivante": ([("abeto", 3), ("morta", 2), ("rocha", 5), ("carvalho", 1)], 22),
    "pantano_brumas": ([("carvalho_pantano", 5), ("mangue", 3), ("morta", 1)], 10),
    "terras_rubras": ([("acacia", 6), ("morta", 1)], 26),
    "dunas_ocre": ([("cacto", 8), ("morta", 1)], 22),
    "ermos_gelados": ([("abeto_neve", 2), ("rocha", 3)], 46),
    "selva_esmeralda": ([("selva", 4), ("arbusto_selva", 5), ("carvalho_grande", 1)], 4),
    "canions_ferrugem": ([("cacto", 3), ("morta", 2)], 40),
    "rio_ermeria": ([], 99),
}

PLANTAS = {  # (bloco, chance por coluna)
    "campos_ermeria": [("short_grass", 0.32), ("tall_grass", 0.04), ("dandelion", 0.02), ("poppy", 0.02), ("cornflower", 0.012),
                       ("oxeye_daisy", 0.012), ("azure_bluet", 0.01)],
    "bosque_prata": [("short_grass", 0.22), ("lily_of_the_valley", 0.03), ("oxeye_daisy", 0.02), ("fern", 0.04), ("bush", 0.02)],
    "mata_antiga": [("short_grass", 0.24), ("fern", 0.06), ("leaf_litter", 0.06), ("bush", 0.03), ("red_mushroom", 0.004),
                    ("poppy", 0.01), ("firefly_bush", 0.008)],
    "floresta_sombria": [("short_grass", 0.08), ("brown_mushroom", 0.025), ("red_mushroom", 0.012), ("fern", 0.05),
                         ("leaf_litter", 0.08), ("web", 0.004)],
    "taiga_cinzenta": [("fern", 0.12), ("large_fern", 0.03), ("sweet_berry_bush", 0.015), ("short_grass", 0.08),
                       ("brown_mushroom", 0.006)],
    "pinhal_geada": [("fern", 0.05), ("sweet_berry_bush", 0.008)],
    "charneca_uivante": [("short_grass", 0.18), ("short_dry_grass", 0.05), ("allium", 0.006), ("bush", 0.02)],
    "pantano_brumas": [("short_grass", 0.14), ("blue_orchid", 0.02), ("fern", 0.03), ("brown_mushroom", 0.01),
                       ("firefly_bush", 0.02)],
    "terras_rubras": [("short_grass", 0.16), ("tall_dry_grass", 0.06), ("short_dry_grass", 0.1), ("tall_grass", 0.03)],
    "dunas_ocre": [("deadbush", 0.012), ("short_dry_grass", 0.01)],
    "ermos_gelados": [],
    "selva_esmeralda": [("short_grass", 0.3), ("fern", 0.12), ("large_fern", 0.05), ("bush", 0.04), ("tall_grass", 0.05)],
    "canions_ferrugem": [("deadbush", 0.015)],
    "rio_ermeria": [],
}

DUPLAS = {"tall_grass", "large_fern", "sunflower", "lilac", "rose_bush", "peony"}


def _planta_ids():
    out = {}
    for lst in PLANTAS.values():
        for nome, _ in lst:
            if nome in out:
                continue
            if nome in DUPLAS:
                out[nome] = (B(nome, upper_block_bit=False), B(nome, upper_block_bit=True))
            elif nome == "sweet_berry_bush":
                out[nome] = (B(nome, growth=3), None)
            elif nome == "leaf_litter":
                out[nome] = (B(nome, growth=2), None)
            else:
                out[nome] = (B(nome), None)
    return out


PLANTA_ID = _planta_ids()
VITORIA = B("waterlily")


def plantas(T):
    """Camada de plantas: até 2 blocos acima do chão por coluna."""
    rng = np.random.default_rng(SEMENTE + 77)
    p1 = np.zeros(T.h.shape, np.int32)
    p2 = np.zeros(T.h.shape, np.int32)
    u = rng.random(T.h.shape, dtype=np.float32)
    terra = ~T.agua & ~T.estrada & ~T.reservado & ~T.praia
    terra &= np.isin(T.topo, [GRAMA, PODZOL, TERRA_G, MUSGO, LAMA, AREIA, AREIA_V])
    for rnome, lst in PLANTAS.items():
        m = terra & (T.reg == RID[rnome])
        acum = 0.0
        for nome, ch in lst:
            sel = m & (u >= acum) & (u < acum + ch)
            if nome in ("deadbush", "short_dry_grass") and rnome in ("dunas_ocre", "canions_ferrugem"):
                pass
            elif nome not in ("deadbush",):
                sel &= np.isin(T.topo, [GRAMA, PODZOL, TERRA_G, MUSGO, LAMA])
            a, bb = PLANTA_ID[nome]
            p1[sel] = a
            if bb is not None:
                p2[sel] = bb
            acum += ch
    # vitórias-régias no pântano e nos lagos calmos
    agua_rasa = T.agua & ~T.mar & ~T.gelado & (T.h >= MAR - 3)
    lirio = agua_rasa & (((T.reg == RID["pantano_brumas"]) & (u < 0.12)) | (u < 0.015)) & ~T.rio
    T.lirio = lirio
    p1[T.neve & terra & (p1 == 0)] = NEVE_CAM
    p1[T.neve & (T.topo == PEDRA) & ~T.agua & (u < 0.6)] = NEVE_CAM
    T.p1, T.p2 = p1, p2


def _candidatos(T, espacamento, sem):
    """Pontos espalhados (um por célula, com sorteio) em toda a grade."""
    cel = espacamento
    gx = np.arange(0, N, cel)
    rng = np.random.default_rng(sem)
    xs, zs = np.meshgrid(gx, gx, indexing="ij")
    xs = (xs + rng.integers(0, cel, xs.shape)).clip(0, N - 1).ravel()
    zs = (zs + rng.integers(0, cel, zs.shape)).clip(0, N - 1).ravel()
    return xs, zs


def arvores(T):
    """Posições e formas das árvores (lista por chunk)."""
    rng = np.random.default_rng(SEMENTE + 99)
    lista = []
    livre = ~T.agua & ~T.estrada & ~T.reservado & ~T.praia & ~T.rio
    perto_estrada = borrar(T.estrada.astype(np.float32), 2) > 0.01
    perto_res = borrar(T.reservado.astype(np.float32), 3) > 0.01
    livre &= ~perto_estrada & ~perto_res
    adensar = T.ruido2  # clareiras e bosques
    for rnome, (tipos, esp) in FLORA.items():
        if not tipos:
            continue
        xs, zs = _candidatos(T, esp, semente_de(rnome))
        ok = (T.reg[xs, zs] == RID[rnome]) & livre[xs, zs]
        dens = adensar[xs, zs]
        ok &= rng.random(len(xs)) < np.clip(0.55 + dens, 0.12, 1)
        xs, zs = xs[ok], zs[ok]
        pesos = np.array([p for _, p in tipos], float)
        esc = rng.choice(len(tipos), size=len(xs), p=pesos / pesos.sum())
        for x, z, e in zip(xs, zs, esc):
            tipo = tipos[e][0]
            if tipo == "cacto" and T.topo[x, z] not in (AREIA, AREIA_V):
                continue
            if tipo != "cacto" and T.topo[x, z] in (AREIA, AREIA_V) and rnome not in ("dunas_ocre", "canions_ferrugem"):
                continue
            lista.append((int(x), int(z), tipo, int(rng.integers(0, 1 << 30))))
    # palmeiras no oásis
    for nome, lx, lz, ax, az, gel in LAGOS:
        if nome.startswith("Oásis"):
            for k in range(12):
                a = k / 12 * 6.28
                x = int(lx + math.cos(a) * (ax + 4) - X0)
                z = int(lz + math.sin(a) * (az + 4) - X0)
                if not T.agua[x, z]:
                    lista.append((x, z, "palmeira", k * 31337))
    return lista


# ---------------------------------------------------------------------------
# Marcos de Ermeria (construções originais feitas aqui)
# ---------------------------------------------------------------------------


class Obra:
    def __init__(self, nome, x, z, y):
        self.nome, self.x, self.z, self.y = nome, x, z, y
        self.b = []

    def p(self, dx, dy, dz, bloco):
        self.b.append((self.x + dx, self.y + dy, self.z + dz, bloco))

    def caixa(self, x0, y0, z0, x1, y1, z1, bloco, oco=False):
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    if oco and x0 < x < x1 and z0 < z < z1 and y0 <= y:
                        continue
                    self.p(x, y, z, bloco)


TIJOLOS = None


def _tijolos(rng):
    global TIJOLOS
    if TIJOLOS is None:
        TIJOLOS = [B("stone_bricks"), B("mossy_stone_bricks"), B("cracked_stone_bricks"), B("cobblestone"), B("mossy_cobblestone")]
    return TIJOLOS[rng.choice(5, p=[0.4, 0.25, 0.15, 0.1, 0.1])]


def ruina_torre(o, rng):
    r = rng.integers(3, 5)
    alt = rng.integers(6, 15)
    for y in range(-2, alt):
        for a in range(0, 360, 8):
            x = int(round(math.cos(math.radians(a)) * r))
            z = int(round(math.sin(math.radians(a)) * r))
            topo_irregular = alt - int(4 * (0.5 + 0.5 * math.sin(math.radians(a) * 2 + r)))
            if y < topo_irregular and not (y in (0, 1) and abs(x) <= 0 and z == -r):
                o.p(x, y, z, _tijolos(rng))
    for _ in range(rng.integers(6, 14)):  # pedras caídas
        a = rng.uniform(0, 6.28)
        d = rng.uniform(r + 1, r + 5)
        o.p(int(math.cos(a) * d), 0, int(math.sin(a) * d), _tijolos(rng))
    o.caixa(-r + 1, -1, -r + 1, r - 1, -1, r - 1, B("cobblestone"))


def ruina_muralha(o, rng):
    comp = rng.integers(14, 26)
    ang = rng.uniform(0, 3.14)
    ux, uz = math.cos(ang), math.sin(ang)
    for i in range(comp):
        alt = int(2 + 3 * abs(math.sin(i * 0.45 + rng.uniform(0, 0.4))))
        for y in range(-1, alt):
            o.p(int(round(ux * i)), y, int(round(uz * i)), _tijolos(rng))
            if rng.random() < 0.7:
                o.p(int(round(ux * i - uz)), y, int(round(uz * i + ux)), _tijolos(rng))


def menires(o, rng):
    n = rng.integers(7, 11)
    raio = rng.integers(6, 9)
    pedra = [B("cobblestone"), B("mossy_cobblestone"), ANDES, TUFO, B("polished_andesite")]
    for k in range(n):
        a = k / n * 6.28
        x, z = int(round(math.cos(a) * raio)), int(round(math.sin(a) * raio))
        for y in range(-1, rng.integers(2, 6)):
            o.p(x, y, z, pedra[rng.integers(0, len(pedra))])
    o.p(0, -1, 0, B("chiseled_stone_bricks"))
    o.p(0, 0, 0, B("chiseled_stone_bricks"))
    o.p(0, 1, 0, B("amethyst_block"))


def covil(o, rng, dir_):
    """Boca de caverna aberta no morro, com ossos e teias."""
    dx, dz = dir_
    teia, osso = B("web"), B("bone_block")
    for i in range(0, 16):
        larg = 2 + (1 if 4 < i < 12 else 0)
        alt = 3 + (1 if 5 < i < 12 else 0)
        for s in range(-larg, larg + 1):
            for y in range(0, alt):
                x = dx * i + (-dz) * s
                z = dz * i + dx * s
                o.p(x, y, z, AR)
        if i > 3 and rng.random() < 0.5:
            s = rng.integers(-larg, larg + 1)
            o.p(dx * i - dz * s, alt - 1, dz * i + dx * s, teia)
        if i > 6 and rng.random() < 0.4:
            s = rng.integers(-larg, larg + 1)
            o.p(dx * i - dz * s, 0, dz * i + dx * s, osso)
    o.p(dx * 14, 0, dz * 14, B("skeleton_skull", facing_direction=1))
    o.covil = True


def acampamento(o, rng):
    o.p(0, 0, 0, B("campfire", extinguished=True))
    tronco = B("spruce_log", pillar_axis="x")
    tronco_z = B("spruce_log", pillar_axis="z")
    o.p(-1, 0, 3, tronco)
    o.p(0, 0, 3, tronco)
    o.p(1, 0, 3, tronco)
    o.p(3, 0, -1, tronco_z)
    o.p(3, 0, 0, tronco_z)
    o.p(-3, 0, 0, B("hay_block"))
    o.p(-3, 1, 0, B("hay_block"))
    la = B("brown_wool")
    for x in range(-2, 3):  # barraca de lona
        for y in range(0, 3):
            o.p(x, y, -3 - y, la)
            o.p(x, y, -7 + y, la)


def naufragio(o, rng):
    tab = B("spruce_planks")
    tronco = B("spruce_log", pillar_axis="x")
    comp = rng.integers(14, 20)
    for i in range(comp):
        larg = 2 if 2 < i < comp - 3 else 1
        quebrado = rng.random() < 0.18
        for s in (-larg, larg):
            for y in range(0, 3):
                if not (quebrado and y == 2):
                    o.p(i, y - 1, s, tab)
        for s in range(-larg + 1, larg):
            o.p(i, -1, s, tab)
    for y in range(0, rng.integers(4, 8)):
        o.p(comp // 2, y, 0, B("spruce_log"))
    o.p(comp // 2 - 1, 5, 0, tronco)
    o.p(comp // 2 + 1, 5, 0, tronco)


def torre_vigia(o, rng):
    madeira = B("spruce_log")
    tab = B("spruce_planks")
    cerca = B("spruce_fence")
    for dx, dz in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
        for y in range(-1, 9):
            o.p(dx, y, dz, madeira)
    o.caixa(-2, 9, -2, 2, 9, 2, tab)
    for x in range(-2, 3):
        for z in range(-2, 3):
            if abs(x) == 2 or abs(z) == 2:
                o.p(x, 10, z, cerca)
    o.p(0, 10, 0, B("lantern"))
    escada = B("ladder", facing_direction=3)  # virada para o sul, presa no tronco central
    for y in range(-1, 10):
        o.p(0, y, 0, madeira)
    for y in range(0, 10):
        o.p(0, y, 1, escada)


def ponte(o, rng, comp, eixo):
    tab = B("oak_planks")
    cerca = B("oak_fence")
    for i in range(-comp, comp + 1):
        for s in (-1, 0, 1):
            x, z = (i, s) if eixo == "x" else (s, i)
            o.p(x, 0, z, tab)
        for s in (-2, 2):
            x, z = (i, s) if eixo == "x" else (s, i)
            o.p(x, 1, z, cerca)
            if i % 4 == 0:
                for y in range(-6, 0):
                    o.p(x, y, z, B("oak_log"))


def ninho_dragao(o, rng):
    """Cratera queimada no pico mais alto dos Ermos: ninho do Dragão Ancião."""
    basalto, negra, magma, osso = B("basalt"), B("blackstone"), B("magma"), B("bone_block")
    for dx in range(-14, 15):
        for dz in range(-14, 15):
            d = math.hypot(dx, dz)
            if d <= 14:
                prof = int(3 * (1 - d / 14) ** 0.5)
                for y in range(-prof - 2, -prof + 1):
                    o.p(dx, y, dz, negra if rng.random() < 0.7 else basalto)
                for y in range(-prof + 1, 5):
                    o.p(dx, y, dz, AR)
                if d < 6 and rng.random() < 0.12:
                    o.p(dx, -prof, dz, magma)
                if 11 < d and rng.random() < 0.5:
                    for y in range(-prof + 1, -prof + 1 + rng.integers(1, 4)):
                        o.p(dx, y, dz, basalto)
    for k in range(9):  # costelas de um dragão antigo
        a = k / 9 * 3.14
        for y in range(0, 6):
            o.p(int(math.cos(a) * 9), y - 2, int(math.sin(a) * 4) - 2, osso)


def cripta(o, rng):
    """Mausoléu em ruínas na Floresta Sombria: a Rainha da Cripta dorme embaixo."""
    tij = [B("deepslate_bricks"), B("cracked_deepslate_bricks"), B("deepslate_tiles"), B("mossy_stone_bricks")]
    for x in range(-6, 7):
        for z in range(-8, 9):
            borda = abs(x) == 6 or abs(z) == 8
            for y in range(-1, 7 if borda else 0):
                if borda and z == -8 and abs(x) <= 1 and 0 <= y <= 2:
                    continue
                if borda and y > 3 and rng.random() < 0.3:
                    continue
                o.p(x, y, z, tij[rng.integers(0, 4)])
    for y in range(0, 4):
        for x in (-2, 2):
            o.p(x, y, -9, B("polished_deepslate"))
    for z in range(-5, 6, 3):  # túmulos
        o.caixa(-3, 0, z, -2, 0, z + 1, B("polished_deepslate"))
        o.caixa(2, 0, z, 3, 0, z + 1, B("polished_deepslate"))
    for x in range(-1, 2):  # escada para baixo
        for i in range(0, 6):
            o.p(x, -1 - i, 4 + i, AR)
            o.p(x, -2 - i, 4 + i, B("deepslate_tiles"))
    o.p(0, 1, 6, B("soul_lantern"))
    o.p(-5, 1, -7, B("web"))
    o.p(5, 2, 7, B("web"))


def arvore_mae(o, rng):
    """A Árvore-Mãe da Mata Antiga, morada do Guardião do Bosque."""
    tr, fo = F["oak"]
    alt = 30
    for y in range(-2, alt):
        r = 3.2 if y < 4 else 2.4 if y < 18 else 1.6
        for dx in range(-4, 5):
            for dz in range(-4, 5):
                if dx * dx + dz * dz <= r * r:
                    o.p(dx, y, dz, tr)
    for k in range(7):  # raízes
        a = k / 7 * 6.28
        for i in range(3, 9):
            o.p(int(math.cos(a) * i), -int(i / 4), int(math.sin(a) * i), tr)
    for k in range(9):  # galhos e copa
        a = k / 9 * 6.28 + rng.uniform(-0.2, 0.2)
        y0 = rng.integers(16, 27)
        for i in range(1, 10):
            o.p(int(round(math.cos(a) * i)), y0 + i // 2, int(round(math.sin(a) * i)), tr)
        for p in _bola(int(math.cos(a) * 9), y0 + 6, int(math.sin(a) * 9), 4.5, fo, rng, 0.2):
            o.p(*p)
    for p in _bola(0, alt + 2, 0, 7, fo, rng, 0.15):
        o.p(*p)
    luz = B("shroomlight")
    for _ in range(14):
        o.p(int(rng.integers(-9, 10)), int(rng.integers(alt - 4, alt + 6)), int(rng.integers(-9, 10)), luz)


def trono_gelado(o, rng):
    """Ruína do Trono Gelado nos Ermos: corte do Rei Espectro."""
    gelo_a = B("blue_ice")
    tij = [B("stone_bricks"), B("cracked_stone_bricks"), B("packed_ice")]
    for x in range(-9, 10):
        for z in range(-9, 10):
            o.p(x, -1, z, tij[rng.integers(0, 3)])
    for k in range(8):
        a = k / 8 * 6.28
        x, z = int(math.cos(a) * 8), int(math.sin(a) * 8)
        for y in range(0, rng.integers(3, 11)):
            o.p(x, y, z, gelo_a if y % 3 == 2 else tij[0])
    o.caixa(-1, 0, 5, 1, 0, 7, gelo_a)
    o.caixa(-1, 1, 7, 1, 4, 7, gelo_a)
    o.p(-1, 1, 6, gelo_a)
    o.p(1, 1, 6, gelo_a)
    o.p(0, 5, 7, B("soul_lantern"))


def cidadela_rubra(o, rng):
    """Ruínas da Cidadela Rubra nos cânions: refúgio do Renegado."""
    tij = [B("red_sandstone"), B("cut_red_sandstone"), B("smooth_red_sandstone"), TERRACOTAS[4]]
    for x in range(-12, 13):
        for z in range(-12, 13):
            borda = max(abs(x), abs(z)) == 12
            if borda:
                for y in range(-1, rng.integers(2, 9)):
                    o.p(x, y, z, tij[rng.integers(0, 4)])
            o.p(x, -1, z, tij[1])
    for dx, dz in ((-12, -12), (12, -12), (-12, 12), (12, 12)):
        for y in range(0, rng.integers(9, 15)):
            for a in (-1, 0, 1):
                o.p(dx + a, y, dz, tij[rng.integers(0, 4)])
                o.p(dx, y, dz + a, tij[rng.integers(0, 4)])
    for z in range(-12, -9):
        for x in (-1, 0, 1):
            for y in range(0, 3):
                o.p(x, y, z, AR)
    o.p(0, 0, 0, B("campfire", extinguished=False))


def santuario_sangue(o, rng):
    """Santuário de pedra negra com vitrais vermelhos: covil do Vampiro Ancestral."""
    negra, polida = B("blackstone"), B("polished_blackstone_bricks")
    vidro = B("red_stained_glass")
    for x in range(-5, 6):
        for z in range(-7, 8):
            o.p(x, -1, z, polida)
            borda = abs(x) == 5 or abs(z) == 7
            if borda:
                for y in range(0, 8):
                    if z == -7 and abs(x) <= 1 and y < 3:
                        continue
                    o.p(x, y, z, vidro if (y in (3, 4) and (x + z) % 3 == 0) else (negra if rng.random() < 0.4 else polida))
    for y in range(8, 13):
        r = 12 - y
        for x in range(-r, r + 1):
            for z in range(-7, 8):
                if abs(x) == r:
                    o.p(x, y, z, polida)
    o.caixa(-1, 0, 4, 1, 1, 5, B("crying_obsidian"))
    o.p(0, 2, 5, B("soul_lantern"))


def arena_cavaleiro(o, rng):
    """Arena de duelo ao relento no Pinhal: onde o Cavaleiro Gélido espera."""
    for x in range(-11, 12):
        for z in range(-11, 12):
            d = math.hypot(x, z)
            if d <= 11:
                o.p(x, -1, z, B("polished_andesite") if d < 10 else B("stone_bricks"))
                for y in range(0, 4):
                    o.p(x, y, z, AR)
                if 10 <= d and (int(math.degrees(math.atan2(z, x))) // 15) % 2 == 0:
                    for y in range(0, 2):
                        o.p(x, y, z, B("stone_brick_wall"))
    for k in range(4):
        a = k / 4 * 6.28 + 0.78
        x, z = int(math.cos(a) * 11), int(math.sin(a) * 11)
        for y in range(0, 5):
            o.p(x, y, z, B("stone_bricks"))
        o.p(x, 5, z, B("soul_lantern"))


def bastiao_nevoa(o, rng):
    """Bastião da Névoa: a escola dos caçadores no alto da Charneca (projeto original).

    Muralha octogonal com seis torres redondas, portão com grade, torre de menagem de
    três andares (salão, biblioteca e laboratório, dormitório), torre de vigia alta,
    pátio de treino com pista de postes e bonecos, forja, estábulo, poço, horta e um
    trecho de muralha desabado no oeste.
    """
    W = 36  # raio da muralha (métrica octogonal)
    oct_ = lambda x, z: max(abs(x), abs(z), (abs(x) + abs(z)) / 1.35)
    pedra = lambda: _tijolos(rng)
    escura = lambda: B("deepslate_tiles") if rng.random() < .7 else B("cobbled_deepslate")
    ang = lambda x, z: (math.degrees(math.atan2(z, x)) + 360) % 360
    ruina = lambda x, z: 150 <= ang(x, z) <= 210  # trecho oeste desabado
    tabua, cerca = B("spruce_planks"), B("spruce_fence")
    laje_alta = B("spruce_slab", **{"minecraft:vertical_half": "top"})
    lant, lant_pend, corrente = B("lantern"), B("lantern", hanging=True), B("chain")

    # --- chão, alicerce e limpeza ---------------------------------------
    for x in range(-W - 2, W + 3):
        for z in range(-W - 2, W + 3):
            d = oct_(x, z)
            if d > W + 1.5:
                continue
            for y in range(0, 26):
                o.p(x, y, z, AR)
            r = rng.random()
            o.p(x, -1, z, B("coarse_dirt") if r < .35 else B("packed_mud") if r < .55 else B("gravel") if r < .7 else B("moss_block") if r < .78 else B("cobblestone"))
            if d >= W - 3:
                for y in range(-16, -1):
                    o.p(x, y, z, pedra())

    # --- muralha com adarve e ameias -------------------------------------
    for x in range(-W - 1, W + 2):
        for z in range(-W - 1, W + 2):
            d = oct_(x, z)
            if not (W - 2.2 <= d <= W + 0.6):
                continue
            alt = 10
            if ruina(x, z):
                alt = int(rng.integers(1, 7))
            for y in range(0, alt):
                o.p(x, y, z, pedra())
            if alt == 10:
                o.p(x, 9, z, B("stone_brick_slab") if d < W - 1.2 else pedra())
                if d > W - 0.6 and (x + z) % 3 != 0:
                    o.p(x, 10, z, pedra())
                    o.p(x, 11, z, B("stone_brick_wall") if (x * 7 + z) % 5 == 0 else AR)
    # entulho do trecho desabado
    for _ in range(90):
        a = math.radians(rng.uniform(150, 210))
        rr = rng.uniform(W - 9, W + 5)
        x, z = int(math.cos(a) * rr), int(math.sin(a) * rr)
        o.p(x, 0, z, B("mossy_cobblestone") if rng.random() < .6 else B("cracked_stone_bricks"))
        if rng.random() < .3:
            o.p(x, 1, z, B("cobblestone"))

    # --- portão (sul) -----------------------------------------------------
    for x in range(-4, 5):
        for z in range(W - 4, W + 2):
            for y in range(0, 6):
                if abs(x) <= 2 and not (y == 5 and abs(x) == 2):
                    o.p(x, y, z, AR)
            o.p(x, -1, z, B("cobblestone"))
    for x in range(-2, 3):
        o.p(x, 4, W - 1, B("iron_bars"))  # grade meio levantada
        o.p(x, 5, W - 1, B("iron_bars"))
    for y in range(6, 13):  # casa do portão
        for x in range(-6, 7):
            for z in range(W - 4, W + 2):
                borda = abs(x) == 6 or z in (W - 4, W + 1) or y in (6, 12)
                if borda:
                    o.p(x, y, z, pedra())
                elif y < 12:
                    o.p(x, y, z, AR)
    for x in range(-6, 7, 2):
        o.p(x, 13, W + 1, pedra())
    o.p(0, 9, W + 1, B("glass_pane"))
    o.p(0, 11, W - 1, lant_pend)

    # --- poterna nordeste e caminho até a estrada (que chega pelo norte) -----
    for x in range(19, 24):
        for z in range(-31, -22):
            if W - 3 <= oct_(x, z) <= W + 1:
                for y in range(0, 5):
                    o.p(x, y, z, AR)
    for k in range(0, 41):
        t = k / 40
        cx_, cz_ = int(round(21 * t)), int(round(-67 + (67 - 27) * t))
        for a in (-1, 0, 1):
            o.p(cx_ + a, -1, cz_, B("cobblestone") if (k + a) % 4 else B("gravel"))
            for y in range(0, 3):
                o.p(cx_ + a, y, cz_, AR)
    for x, z in ((19, -32), (23, -32)):
        o.p(x, 0, z, B("cobblestone_wall"))
        o.p(x, 1, z, lant)

    # --- torres -------------------------------------------------------------
    def torre(cx, cz, r, alt, telhado=True, quebrada=False):
        topo = alt
        for x in range(-r - 1, r + 2):
            for z in range(-r - 1, r + 2):
                d = math.hypot(x, z)
                if d > r + .5:
                    continue
                for y in range(-16, -1):
                    o.p(cx + x, y, cz + z, pedra())
                h = int(rng.integers(2, alt // 2)) if quebrada and rng.random() < .8 else alt
                for y in range(0, h):
                    if d > r - .6:
                        fenda = y % 5 == 2 and (x == 0 or z == 0) and not quebrada
                        o.p(cx + x, y, cz + z, AR if fenda else pedra())
                    elif y % 5 == 4 and not quebrada:
                        o.p(cx + x, y, cz + z, tabua)
                    else:
                        o.p(cx + x, y, cz + z, AR)
                if not quebrada and d > r - .6 and (x + z) % 2 == 0:
                    o.p(cx + x, topo, cz + z, pedra())
        if quebrada:
            return
        for y in range(0, topo):  # escada de mão
            o.p(cx + r - 1, y, cz, B("ladder", facing_direction=4))
        o.p(cx, topo - 2, cz, lant_pend)
        if telhado:
            k = 0
            rr = r + 1.2
            while rr > 0.4:
                for x in range(-r - 2, r + 3):
                    for z in range(-r - 2, r + 3):
                        if math.hypot(x, z) <= rr:
                            o.p(cx + x, topo + 1 + k, cz + z, escura())
                rr -= 0.75
                k += 1
            o.p(cx, topo + 1 + k, cz, B("lightning_rod"))

    for i in range(8):
        a = math.radians(22.5 + i * 45)
        rr = W - 1
        x, z = int(round(math.cos(a) * rr * 0.93)), int(round(math.sin(a) * rr * 0.93))
        if 150 <= math.degrees(a) <= 210:
            torre(x, z, 5, 16, quebrada=True)
        elif 60 < math.degrees(a) < 120:
            continue  # o lado sul tem as torres do portão
        else:
            torre(x, z, 5, 16)
    torre(-9, W - 1, 4, 15)
    torre(9, W - 1, 4, 15)

    # --- torre de menagem (norte) ----------------------------------------
    x0, x1, z0, z1 = -15, 15, -30, -12
    for y in range(-16, 21):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                parede = x in (x0, x1) or z in (z0, z1)
                if y < 0:
                    if parede:
                        o.p(x, y, z, pedra())
                    continue
                if parede:
                    janela = (y % 7 in (2, 3)) and ((x - x0) % 5 == 2 or (z - z0) % 5 == 2) and not (x in (x0, x1) and z in (z0, z1))
                    o.p(x, y, z, B("glass_pane") if janela else pedra())
                elif y in (6, 13):
                    o.p(x, y, z, tabua)
                else:
                    o.p(x, y, z, AR)
    for x in range(x0 - 1, x1 + 2, 5):  # contrafortes
        for y in range(0, 12 - abs(x) // 6):
            o.p(x, y, z1 + 1, pedra())
            o.p(x, y, z0 - 1, pedra())
    for y in range(0, 5):  # porta principal
        for x in range(-2, 3):
            if not (y == 4 and abs(x) == 2):
                o.p(x, y, z1, AR)
    o.p(0, 5, z1 + 1, lant)
    # telhado em duas águas (cumeeira no eixo x)
    meio_z = (z0 + z1) / 2
    for k in range(0, 11):
        for x in range(x0 - 1, x1 + 2):
            for z in (int(z1 + 1 - k), int(z0 - 1 + k)):
                if z1 + 1 - k < meio_z - .5:
                    continue
                sul = z > meio_z
                o.p(x, 21 + k, z, B("deepslate_tile_stairs", weirdo_direction=3 if sul else 2))
                if x in (x0 - 1, x1 + 1):
                    for y in range(21, 21 + k):
                        o.p(x, y, z, pedra())
        if z1 + 1 - k - (z0 - 1 + k) <= 1:
            for x in range(x0 - 1, x1 + 2):
                o.p(x, 21 + k, int(math.floor(meio_z)), escura())
                o.p(x, 21 + k, int(math.ceil(meio_z)), escura())
            break
    # salão (térreo): mesas longas, bancos, lareira, lustres, tapete
    for tx in (-8, 8):
        for z in range(-26, -15):
            o.p(tx, 0, z, cerca)
            o.p(tx, 1, z, laje_alta)
            o.p(tx - 1, 0, z, B("spruce_stairs", weirdo_direction=0))
            o.p(tx + 1, 0, z, B("spruce_stairs", weirdo_direction=1))
    for z in range(-28, -12):
        o.p(0, 0, z, B("red_carpet"))
    for x in range(-3, 4):  # lareira e chaminé
        for y in range(0, 5):
            o.p(x, y, z0 + 1, B("brick_block") if abs(x) == 3 or y == 4 else AR)
        o.p(x, -1, z0 + 1, B("brick_block"))
    o.p(0, 0, z0 + 1, B("campfire", extinguished=False))
    for y in range(5, 33):
        for x in (-1, 0, 1):
            o.p(x, y, z0, B("brick_block"))
        o.p(0, y, z0, AR if y < 32 else B("brick_block"))
    for cx in (-8, 8):
        for cz in (-24, -18):
            o.p(cx, 5, cz, corrente)
            o.p(cx, 4, cz, lant_pend)
    # primeiro andar: biblioteca a oeste, laboratório a leste
    for z in range(z0 + 1, z1):
        for y in (7, 8, 9):
            o.p(x0 + 1, y, z, B("bookshelf"))
    for x in range(x0 + 1, -2):
        for y in (7, 8, 9):
            o.p(x, y, z0 + 1, B("bookshelf"))
    o.p(-8, 7, -21, B("lectern", **{"minecraft:cardinal_direction": "south"}))
    for x in (-10, -6):
        o.p(x, 7, -17, cerca)
        o.p(x, 8, -17, laje_alta)
    for i, (x, z) in enumerate([(12, -28), (13, -28), (13, -26), (13, -24), (12, -20), (13, -18)]):
        o.p(x, 7, z, [B("brewing_stand"), B("cauldron"), B("barrel"), B("brewing_stand"), B("cauldron"), B("barrel")][i])
    for x in range(4, 12):
        o.p(x, 7, -22, cerca)
        o.p(x, 8, -22, laje_alta)
    o.p(6, 9, -22, B("flower_pot"))
    o.p(9, 9, -22, B("brewing_stand"))
    o.p(0, 12, -21, lant_pend)
    # segundo andar: dormitório com catres
    for i, x in enumerate(range(x0 + 2, x1 - 1, 3)):
        for z in (z0 + 2, z1 - 3):
            o.p(x, 14, z, B("white_wool") if i % 2 else B("red_wool"))
            o.p(x, 14, z + 1, B("white_wool"))
            o.p(x + 1, 14, z, B("barrel"))
    o.p(0, 19, -21, lant_pend)
    for y in range(0, 14):  # escadas de mão entre os andares
        o.p(x1 - 1, y, z1 - 1, B("ladder", facing_direction=4))
    # torre de vigia alta no canto nordeste da menagem
    torre(x1, z0, 4, 32)

    # --- pátio de treino (sudeste): pista de postes e bonecos ---------------
    for i in range(12):
        x = 10 + (i % 4) * 3
        z = 6 + (i // 4) * 4 + (1 if i % 2 else 0)
        h = int(rng.integers(1, 5))
        for y in range(0, h):
            o.p(x, y, z, B("stripped_spruce_log"))
    for k, (x, z) in enumerate([(26, 4), (26, 9), (26, 14), (22, 18)]):  # bonecos de palha
        o.p(x, 0, z, cerca)
        o.p(x, 1, z, B("hay_block"))
        o.p(x, 2, z, B("carved_pumpkin", **{"minecraft:cardinal_direction": "west"}))
    for x in range(8, 24, 5):  # pêndulos de treino
        o.p(x, 6, 22, B("spruce_log", pillar_axis="x"))
        for y in range(3, 6):
            o.p(x, y, 22, corrente)
        o.p(x, 2, 22, B("hay_block"))
    for z in (2, 22):
        for y in range(0, 6):
            o.p(7, y, z, B("spruce_log"))
            o.p(24, y, z, B("spruce_log"))
    for x in range(7, 25):
        o.p(x, 6, 2, B("spruce_log", pillar_axis="x"))
        o.p(x, 6, 22, B("spruce_log", pillar_axis="x"))
    for z in range(-8, 0, 3):  # alvos de arco na muralha leste
        o.p(30, 2, z, B("target"))

    # --- forja (sudoeste) ---------------------------------------------------
    for x in range(-26, -14):
        for z in range(8, 18):
            if x in (-26, -15) and z in (8, 17):
                for y in range(0, 5):
                    o.p(x, y, z, B("spruce_log"))
            o.p(x, 5, z, B("spruce_slab"))
            o.p(x, -1, z, B("cobblestone"))
    o.p(-24, 0, 10, B("anvil", **{"minecraft:cardinal_direction": "east"}))
    o.p(-25, 0, 13, B("blast_furnace", **{"minecraft:cardinal_direction": "east"}))
    o.p(-25, 1, 13, B("blast_furnace", **{"minecraft:cardinal_direction": "east"}))
    o.p(-20, 0, 15, B("grindstone", attachment="standing", direction=0))
    o.p(-18, 0, 10, B("smithing_table"))
    o.p(-22, 0, 16, B("campfire", extinguished=False))
    o.p(-20, 4, 12, lant_pend)

    # --- estábulo (oeste, junto à muralha) ----------------------------------
    for x in range(-30, -22):
        for z in range(-8, 4):
            borda = x in (-30, -23) or z in (-8, 3)
            if borda and not (x == -23 and z in (-3, -2)):
                o.p(x, 0, z, cerca)
            if (z + 8) % 4 == 0 and x == -29:
                o.p(x, 0, z, B("hay_block"))
                o.p(x, 1, z, B("hay_block"))
            o.p(x, 4, z, B("spruce_slab"))
    for x, z in ((-30, -8), (-30, 3), (-23, -8), (-23, 3)):
        for y in range(0, 4):
            o.p(x, y, z, B("spruce_log"))

    # --- poço, horta e caminhos --------------------------------------------
    for x in range(-2, 3):
        for z in range(-2, 3):
            borda = max(abs(x), abs(z)) == 2
            o.p(x, 0, z, B("cobblestone_wall") if borda else B("water"))
            o.p(x, -1, z, B("cobblestone") if borda else B("water"))
            o.p(x, -2, z, B("cobblestone") if borda else B("water"))
    for x, z in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
        for y in range(1, 4):
            o.p(x, y, z, cerca)
    for x in range(-2, 3):
        for z in range(-2, 3):
            o.p(x, 4, z, B("spruce_slab"))
    o.p(0, 3, 0, lant_pend)
    flores = [B("azure_bluet"), B("cornflower"), B("oxeye_daisy")]
    for x in range(14, 27):
        for z in range(-10, -3):
            o.p(x, -1, z, B("moss_block"))
            if (x + z) % 2 == 0:
                o.p(x, 0, z, flores[(x * 3 + z) % 3])
    for z in range(-11, W - 4):  # caminho do portão até a menagem
        for x in range(-2, 3):
            if abs(x) == 2 and rng.random() < .3:
                continue
            o.p(x, -1, z, B("cobblestone") if rng.random() < .7 else B("polished_andesite"))
    for x, z in ((-4, 8), (4, 8), (-4, 20), (4, 20), (-4, -6), (4, -6)):  # postes de luz
        o.p(x, 0, z, cerca)
        o.p(x, 1, z, cerca)
        o.p(x, 2, z, lant)


class Girada:
    """Obra vista num referencial (u, v): v cresce do mar para a terra, u corre ao longo da costa."""

    def __init__(self, o, d):
        self.o, self.d = o, d  # d = (dx, dz) apontando para a terra

    def p(self, u, y, v, b):
        dx, dz = self.d
        self.o.p(u * -dz + v * dx, y, u * dx + v * dz, b)


def porto_livre(g, rng):
    """Porto Livre de Maréval: cidade mercante murada com canais, cais, farol, mercado e catedral (original).

    Referencial: v = 0 é o cais (mar em v < 0), terra até v = 88; u de -48 a 48.
    Escadas e blocos com direção são evitados para a rotação não os entortar.
    """
    U, V = 48, 88
    pedra = lambda: _tijolos(rng)
    rua = lambda: B("polished_andesite") if rng.random() < .55 else B("stone_bricks") if rng.random() < .7 else B("andesite")
    lant = B("lantern")
    canais = ((-24, -20), (20, 24))
    ruas_v = (20, 21, 22, 44, 45, 46, 66, 67, 68)
    no_canal = lambda u: any(a <= u <= b for a, b in canais)

    # chão, ruas e limpeza
    for u in range(-U - 2, U + 3):
        for v in range(0, V + 3):
            for y in range(0, 30):
                g.p(u, y, v, AR)
            for y in range(-8, -1):
                g.p(u, y, v, B("stone"))
            g.p(u, -1, v, rua())
    # canais até o mar
    for a, b in canais:
        for u in range(a, b + 1):
            for v in range(-2, 72):
                borda = u in (a, b)
                for y in range(-7, 0):
                    g.p(u, y, v, pedra() if borda and y < -1 else (B("water") if y <= -2 else AR))
                if borda and v >= 0:
                    g.p(u, -1, v, pedra())
                    g.p(u, 0, v, B("stone_brick_wall") if v % 6 else lant)
                if not borda:
                    g.p(u, -1, v, AR)
                    g.p(u, -8, v, B("gravel"))
        # pontes nas ruas transversais
        for v0 in (20, 44, 66):
            for u in range(a, b + 1):
                for dv in range(0, 3):
                    g.p(u, -1, v0 + dv, B("stone_bricks"))
                g.p(u, 0, v0 - 1, B("stone_brick_wall"))
                g.p(u, 0, v0 + 3, B("stone_brick_wall"))
    # cais com frades de amarração e lanternas
    for u in range(-U, U + 1):
        for y in range(-7, 0):
            g.p(u, y, 0, pedra())
        if u % 6 == 0 and not no_canal(u):
            g.p(u, 0, 0, B("polished_andesite_wall") if "polished_andesite_wall" in _ESTADOS else B("cobblestone_wall"))
        if u % 12 == 3 and not no_canal(u):
            g.p(u, 0, 1, B("cobblestone_wall"))
            g.p(u, 1, 1, lant)

    # muralha nos três lados de terra, com torres e portão no fundo
    for u in range(-U - 2, U + 3):
        for v in range(0, V + 3):
            borda = abs(u) >= U or v >= V
            if not borda:
                continue
            for y in range(-6, 10):
                g.p(u, y, v, pedra())
            if (u + v) % 2 == 0 and (abs(u) == U + 2 or v == V + 2):
                g.p(u, 10, v, pedra())
    for u in range(-3, 4):  # portão
        for v in range(V, V + 3):
            for y in range(0, 6):
                g.p(u, y, v, AR)
            g.p(u, -1, v, B("cobblestone"))
    for u in range(-3, 4):
        g.p(u, 5, V, B("iron_bars"))

    def torre(cu, cv, r, alt, topo=B("deepslate_tiles")):
        for du in range(-r, r + 1):
            for dv in range(-r, r + 1):
                d = math.hypot(du, dv)
                if d > r + .4:
                    continue
                for y in range(-7, alt):
                    g.p(cu + du, y, cv + dv, pedra() if d > r - 1 or y < 0 else AR)
                if d > r - 1 and (du + dv) % 2 == 0:
                    g.p(cu + du, alt, cv + dv, pedra())
        rr, k = r + .5, 0
        while rr > .3:
            for du in range(-r - 1, r + 2):
                for dv in range(-r - 1, r + 2):
                    if math.hypot(du, dv) <= rr:
                        g.p(cu + du, alt + 1 + k, cv + dv, topo)
            rr -= .7
            k += 1
    for cu, cv in ((-U - 1, 0), (U + 1, 0), (-U - 1, V + 1), (U + 1, V + 1), (-6, V + 1), (6, V + 1), (-U - 1, 44), (U + 1, 44)):
        torre(cu, cv, 4, 14)

    # casas geminadas: fachadas coloridas, enxaimel, telhados em empena e janelas
    rebocos = [B("white_terracotta"), B("yellow_terracotta"), B("light_blue_terracotta"), B("calcite"), B("pink_terracotta"),
               B("orange_terracotta"), B("light_gray_terracotta")]
    telhas = [B("deepslate_tiles"), B("brick_block"), B("dark_oak_planks"), B("mud_bricks")]

    def casa(u0, v0, w, d, frente):
        """Casa estreita de w x d (u x v), com a frente voltada para v-(frente=-1) ou v+(frente=1)."""
        andares = int(rng.integers(2, 5))
        h = andares * 4
        reb, tel = rebocos[rng.integers(0, len(rebocos))], telhas[rng.integers(0, len(telhas))]
        viga = B("spruce_log") if rng.random() < .5 else B("dark_oak_log")
        for du in range(w):
            for dv in range(d):
                u, v = u0 + du, v0 + dv
                g.p(u, -1, v, B("spruce_planks"))
                borda = du in (0, w - 1) or dv in (0, d - 1)
                for y in range(0, h):
                    if not borda:
                        g.p(u, y, v, B("spruce_planks") if y % 4 == 3 else AR)
                        continue
                    canto = du in (0, w - 1) and dv in (0, d - 1)
                    piso = y % 4 == 3
                    janela = (y % 4 in (1, 2)) and not canto and ((du % 2 == 1 and dv in (0, d - 1)) or (dv % 3 == 1 and du in (0, w - 1)))
                    if y < 4 and rng.random() < .5 and not janela:
                        g.p(u, y, v, pedra())
                    else:
                        g.p(u, y, v, viga if canto or piso else (B("glass_pane") if janela else reb))
        # porta
        vf = v0 if frente < 0 else v0 + d - 1
        um = u0 + w // 2
        g.p(um, 0, vf, AR)
        g.p(um, 1, vf, AR)
        g.p(um, 2, vf + frente, lant)
        # empena ao longo de v (cumeeira em u = meio)
        meia = w // 2
        for k in range(0, meia + 2):
            for dv in range(-1, d + 1):
                for du in (k - 1, w - k):
                    if 0 <= du + 1 <= w + 1 or True:
                        g.p(u0 + du, h + k, v0 + dv, tel)
            for du in range(k, w - k):
                for dv in (0, d - 1):
                    g.p(u0 + du, h + k, v0 + dv, reb)
            if k >= w - k - 1:
                break
        # chaminé
        if rng.random() < .6:
            for y in range(h, h + meia + 3):
                g.p(u0 + 1, y, v0 + d // 2, B("brick_block"))

    def quarteirao(ua, ub, va, vb):
        """Enche um quarteirão com duas fileiras de casas de costas uma para a outra."""
        meio = (va + vb) // 2
        for linha, (v0, d, frente) in enumerate(((va, meio - va, -1), (meio + 1, vb - meio, 1))):
            u = ua
            while u + 4 <= ub:
                w = int(rng.integers(5, 8))
                if u + w - 1 > ub:
                    w = ub - u + 1
                if w < 4:
                    break
                casa(u, v0, w, d, frente)
                u += w

    zonas = []
    for ua, ub in ((-45, -27), (-17, -4), (4, 17), (27, 45)):
        for va, vb in ((4, 17), (25, 41), (49, 63), (71, 85)):
            zonas.append((ua, ub, va, vb))
    especiais = {(-17, -4, 25, 41), (4, 17, 25, 41), (27, 45, 49, 63), (27, 45, 71, 85), (-45, -27, 4, 17)}
    for z_ in zonas:
        if z_ not in especiais:
            quarteirao(*z_)

    # praça do mercado com chafariz e barracas
    for u in range(-17, 18):
        for v in range(25, 42):
            g.p(u, -1, v, B("polished_andesite") if (u + v) % 2 else B("stone_bricks"))
    for u in range(-3, 4):
        for v in range(30, 37):
            borda = max(abs(u), abs(v - 33)) == 3
            g.p(u, 0, v, B("stone_brick_wall") if borda else B("water"))
            g.p(u, -1, v, B("stone_bricks") if borda else B("water"))
    for y in range(0, 4):
        g.p(0, y, 33, B("chiseled_stone_bricks"))
    g.p(0, 4, 33, B("water"))
    cores = [B("red_wool"), B("yellow_wool"), B("blue_wool"), B("green_wool"), B("white_wool"), B("purple_wool")]
    for k, (u, v) in enumerate([(-14, 27), (-14, 33), (-14, 38), (10, 27), (10, 33), (10, 38)]):
        for du, dv in ((0, 0), (3, 0), (0, 2), (3, 2)):
            for y in range(0, 3):
                g.p(u + du, y, v + dv, B("spruce_fence"))
        for du in range(0, 4):
            for dv in range(0, 3):
                g.p(u + du, 3, v + dv, cores[k % len(cores)])
        g.p(u + 1, 0, v + 1, B("barrel"))
        g.p(u + 2, 0, v + 1, B("hay_block") if k % 2 else B("melon_block") if "melon_block" in _ESTADOS else B("pumpkin"))

    # armazéns do porto (quarteirão oeste do cais)
    for u in range(-45, -26):
        for v in range(4, 18):
            borda = u in (-45, -27) or v in (4, 17)
            for y in range(0, 8):
                g.p(u, y, v, (B("spruce_planks") if y > 3 else pedra()) if borda else AR)
            g.p(u, 8, v, B("dark_oak_planks"))
    for u in range(-41, -30, 4):
        for y in range(0, 4):
            g.p(u, y, 4, AR)
    for k in range(14):
        g.p(-44 + k, 0, 5 + k % 3, B("barrel"))
        if k % 3 == 0:
            g.p(-44 + k, 1, 5, B("barrel"))

    # catedral (leste): nave, transepto, torre com agulha e rosácea
    for u in range(29, 44):
        for v in range(50, 85):
            borda = u in (29, 43) or v in (50, 84)
            for y in range(-1, 15):
                if y == -1:
                    g.p(u, y, v, B("polished_andesite"))
                elif borda:
                    vitral = (y in range(4, 11)) and ((v % 4 == 2 and u in (29, 43)) or (u % 4 == 0 and v == 84))
                    g.p(u, y, v, B("purple_stained_glass_pane") if vitral else B("stone_bricks"))
                else:
                    g.p(u, y, v, AR)
            for k in range(0, 9):
                if 29 + k <= 43 - k:
                    g.p(29 + k, 15 + k, v, B("deepslate_tiles"))
                    g.p(43 - k, 15 + k, v, B("deepslate_tiles"))
            if v in (50, 84):
                for k in range(0, 8):
                    for u2 in range(30 + k, 43 - k):
                        g.p(u2, 15 + k, v, B("stone_bricks"))
    for v in range(52, 83, 4):
        for u in (32, 40):
            for y in range(0, 14):
                g.p(u, y, v, B("quartz_pillar") if "quartz_pillar" in _ESTADOS else B("stone_bricks"))
    for v in range(54, 80):
        g.p(36, -1, v, B("red_carpet") if False else B("polished_diorite"))
        g.p(36, 0, v, B("red_carpet"))
    for y in range(0, 4):
        for u in range(35, 38):
            g.p(u, y, 50, AR)
    for y in range(9, 14):  # rosácea
        for u in range(33, 40):
            if math.hypot(u - 36, y - 11) <= 2.6:
                g.p(u, y, 50, B("red_stained_glass_pane") if (u + y) % 2 else B("yellow_stained_glass_pane"))
    torre(36, 47, 4, 30, B("deepslate_tiles"))
    for y in range(31, 44):
        g.p(36, y, 47, B("deepslate_tiles"))
    g.p(36, 44, 47, B("lightning_rod"))
    g.p(36, 26, 47, B("bell") if "bell" in _ESTADOS else lant)

    # farol na ponta do molhe leste
    for v in range(-34, 1):
        for u in range(33, 36):
            g.p(u, -1, v, B("stone_bricks"))
            for y in range(-12, -1):
                g.p(u, y, v, pedra())
        if v % 5 == 0:
            g.p(33, 0, v, B("cobblestone_wall"))
            g.p(35, 0, v, B("cobblestone_wall"))
    for du in range(-4, 5):
        for dv in range(-4, 5):
            d = math.hypot(du, dv)
            if d > 4.4:
                continue
            for y in range(-12, 26):
                if y < 0 or d > 3.4:
                    faixa = (y // 4) % 2
                    g.p(34 + du, y, -38 + dv, B("white_concrete") if faixa else B("red_concrete"))
                else:
                    g.p(34 + du, y, -38 + dv, AR)
    for du in range(-2, 3):
        for dv in range(-2, 3):
            g.p(34 + du, 26, -38 + dv, B("stone_bricks"))
    g.p(34, 27, -38, B("sea_lantern"))
    g.p(34, 28, -38, B("glowstone"))
    for du, dv in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
        g.p(34 + du, 27, -38 + dv, B("iron_bars"))
    for du in range(-3, 4):
        for dv in range(-3, 4):
            if math.hypot(du, dv) <= 3:
                g.p(34 + du, 29, -38 + dv, B("deepslate_tiles"))
    for v in range(-37, -33):
        g.p(34, 0, v, AR)
        g.p(34, 1, v, AR)

    # trapiches de madeira e navios mercantes atracados
    def navio(cu, cv, comp):
        for dv in range(comp):
            larg = 2 if 2 <= dv <= comp - 3 else 1 if dv in (1, comp - 2) else 0
            for du in range(-larg, larg + 1):
                g.p(cu + du, -2, cv - dv, B("dark_oak_planks"))
                if abs(du) == larg:
                    g.p(cu + du, -1, cv - dv, B("spruce_planks"))
                    g.p(cu + du, 0, cv - dv, B("spruce_fence"))
                else:
                    g.p(cu + du, -1, cv - dv, B("spruce_planks"))
        for mastro, alt in ((comp // 3, 12), (2 * comp // 3, 10)):
            for y in range(0, alt):
                g.p(cu, y, cv - mastro, B("spruce_log"))
            for y in range(3, alt - 1):
                for du in range(-3, 4):
                    g.p(cu + du, y, cv - mastro + 1, B("white_wool"))
        g.p(cu, 1, cv - 1, B("barrel"))
    for cu in (-36, -10, 8):
        for v in range(-22, 1):
            for du in (-1, 0, 1):
                g.p(cu + du, -1, v, B("spruce_planks"))
            if v % 4 == 0:
                for y in range(-8, -1):
                    g.p(cu - 1, y, v, B("spruce_log"))
                    g.p(cu + 1, y, v, B("spruce_log"))
        navio(cu + 5, -3, 16)
    # postes de luz pelas avenidas
    for v in range(6, V - 2, 8):
        for u in (-3, 3):
            g.p(u, 0, v, B("spruce_fence"))
            g.p(u, 1, v, B("spruce_fence"))
            g.p(u, 2, v, lant)


# ---------------------------------------------------------------------------
# Regiões temáticas: norte em guerra, ducado do vinho, arquipélago gelado
# ---------------------------------------------------------------------------

def _folhas(nome="oak_leaves"):
    return B(nome, persistent_bit=True)


def _tora(nome, eixo):
    return B(nome, pillar_axis=eixo)


def _casa_queimada(o, rng, cx, cz):
    w, d = int(rng.integers(5, 8)), int(rng.integers(6, 9))
    pedras = [B("cobblestone"), B("blackstone"), B("cobbled_deepslate"), B("mossy_cobblestone")]
    for dx in range(w):
        for dz in range(d):
            borda = dx in (0, w - 1) or dz in (0, d - 1)
            o.p(cx + dx, -1, cz + dz, B("coarse_dirt") if rng.random() < .5 else B("podzol"))
            if borda:
                canto = dx in (0, w - 1) and dz in (0, d - 1)
                alt = int(rng.integers(3, 6)) if canto else int(rng.integers(0, 4))
                for y in range(alt):
                    if canto:
                        o.p(cx + dx, y, cz + dz, _tora("stripped_dark_oak_log" if rng.random() < .5 else "dark_oak_log", "y"))
                    else:
                        o.p(cx + dx, y, cz + dz, pedras[int(rng.integers(0, 4))] if y < 2 else B("dark_oak_planks"))
            elif rng.random() < .08:
                o.p(cx + dx, 0, cz + dz, B("coal_block"))
    # vigas do telhado caídas
    for k in range(int(rng.integers(1, 3))):
        z_ = cz + int(rng.integers(1, d - 1))
        for dx in range(1, w - 1):
            o.p(cx + dx, 0 if dx < w // 2 else 1, z_, _tora("dark_oak_log", "x"))
    if rng.random() < .6:
        o.p(cx + w // 2, 0, cz + d // 2, B("campfire"))  # ainda fumegando


def aldeia_queimada(o, rng):
    """Vilarejo destruído pela guerra: casas sem telhado, vigas caídas, fogo que ainda fumega."""
    for dx in range(-20, 21):
        for dz in range(-20, 21):
            if math.hypot(dx, dz) < 20 and rng.random() < .35:
                o.p(dx, -1, dz, B("coarse_dirt") if rng.random() < .6 else B("gravel"))
    for k in range(int(rng.integers(4, 7))):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(4, 13)
        _casa_queimada(o, rng, int(math.cos(a) * r) - 3, int(math.sin(a) * r) - 3)
    # poço
    for dx in range(-1, 2):
        for dz in range(-1, 2):
            o.p(dx, 0, dz, B("water") if dx == dz == 0 else B("mossy_cobblestone"))
    # carroça virada
    for dx in range(3):
        o.p(14 + dx, 0, 2, B("barrel"))
    o.p(14, 1, 2, B("spruce_fence"))
    o.p(17, 0, 3, B("dark_oak_planks"))
    for k in range(6):
        o.p(int(rng.integers(-16, 17)), 0, int(rng.integers(-16, 17)), B("bone_block") if k % 2 else B("web"))


def forca(o, rng):
    """Forca de madeira escura na beira do caminho, com correntes balançando."""
    for dx in range(-2, 3):
        for dz in range(-1, 2):
            o.p(dx, 1, dz, B("spruce_planks"))
            if abs(dx) == 2 and abs(dz) == 1:
                o.p(dx, 0, dz, B("spruce_fence"))
    for dx in (-2, 2):
        for y in range(2, 7):
            o.p(dx, y, 0, _tora("dark_oak_log", "y"))
    for dx in range(-2, 3):
        o.p(dx, 7, 0, _tora("dark_oak_log", "x"))
    for dx in (-1, 1):
        o.p(dx, 6, 0, B("chain"))
        o.p(dx, 5, 0, B("chain"))
    o.p(0, 0, -2, B("spruce_planks"))
    o.p(0, 1, -2, B("air"))
    o.p(3, 0, 1, B("bone_block"))


def _tenda(o, cx, cz, comp, lona, eixo_x=True):
    for k in range(comp):
        for i, (lado, y) in enumerate(((2, 0), (1, 1), (0, 2))):
            for sgn in ((1, -1) if lado else (1,)):
                a, b_ = (k, sgn * lado) if eixo_x else (sgn * lado, k)
                o.p(cx + a, y, cz + b_, lona)
    for a in range(comp):
        x_, z_ = (cx + a, cz) if eixo_x else (cx, cz + a)
        o.p(x_, -1, z_, B("spruce_planks"))
    # entrada aberta numa ponta
    x_, z_ = (cx, cz) if eixo_x else (cx, cz)
    o.p(x_, 0, z_, B("air"))
    o.p(x_, 1, z_, B("air"))


def acampamento(o, rng):
    """Acampamento militar: paliçada, tendas listradas, tenda de comando, forja, alvos e torre de vigia."""
    R = 20
    for a in range(360):
        t = math.radians(a)
        if 80 < a < 100:  # portão ao sul
            continue
        x, z = int(round(math.cos(t) * R)), int(round(math.sin(t) * R))
        for y in range(0, 3):
            o.p(x, y, z, _tora("spruce_log", "y"))
        o.p(x, 3, z, B("spruce_fence"))
    lonas = [B("blue_wool"), B("white_wool"), B("light_gray_wool")]
    k = 0
    for cx, cz in ((-13, -8), (-13, 2), (-13, 10), (8, -12), (8, 6), (8, 12)):
        _tenda(o, cx, cz, 5, lonas[k % 3], eixo_x=True)
        k += 1
    # tenda de comando
    for cz in (-5, -4):
        pass
    _tenda(o, -3, -12, 7, B("red_wool"), eixo_x=True)
    o.p(0, 0, -12, B("crafting_table"))
    o.p(1, 0, -12, B("barrel"))
    # fogueira central com bancos de tora
    o.p(0, 0, 0, B("campfire"))
    for dx, dz in ((2, 0), (-2, 0), (0, 2)):
        o.p(dx, 0, dz, _tora("spruce_log", "x" if dz else "z"))
    # forja
    o.p(-6, 0, 14, B("anvil"))
    o.p(-7, 0, 14, B("blast_furnace") if "blast_furnace" in _ESTADOS else B("furnace"))
    o.p(-8, 0, 14, B("barrel"))
    # alvos e bonecos de treino
    for dx in (12, 15):
        o.p(dx, 0, -2, B("spruce_fence"))
        o.p(dx, 1, -2, B("hay_block"))
        o.p(dx, 2, -2, B("target"))
    # torre de vigia de madeira
    for y in range(0, 9):
        for dx, dz in ((14, 13), (16, 13), (14, 15), (16, 15)):
            o.p(dx, y, dz, _tora("spruce_log", "y"))
    for dx in range(13, 18):
        for dz in range(12, 17):
            o.p(dx, 9, dz, B("spruce_planks"))
            if dx in (13, 17) or dz in (12, 16):
                o.p(dx, 10, dz, B("spruce_fence"))
    o.p(14, 10, 12, B("lantern"))
    for y in range(0, 10):
        o.p(15, y, 13, _tora("spruce_log", "y"))
        o.p(15, y, 14, B("ladder", facing_direction=3))
    for k in range(8):
        o.p(int(rng.integers(-15, 15)), 0, int(rng.integers(-15, 15)), B("hay_block") if k % 2 else B("barrel"))


def campo_batalha(o, rng):
    """Campo de uma batalha antiga: trincheiras, estacas, ossadas e armas largadas."""
    for dx in range(-18, 19):
        for dz in range(-18, 19):
            if math.hypot(dx, dz) > 18:
                continue
            r = rng.random()
            o.p(dx, -1, dz, B("coarse_dirt") if r < .4 else B("gravel") if r < .55 else B("podzol") if r < .7 else B("dirt"))
    for k in range(3):  # trincheiras
        z0 = -10 + k * 9
        for dx in range(-14, 15):
            if rng.random() < .85:
                o.p(dx, -1, z0, B("air"))
                o.p(dx, -2, z0, B("mud") if "mud" in _ESTADOS else B("dirt"))
        for dx in range(-14, 15, 2):
            o.p(dx, 0, z0 - 1, B("spruce_fence"))
    for k in range(18):
        x, z = int(rng.integers(-16, 17)), int(rng.integers(-16, 17))
        r = rng.random()
        o.p(x, 0, z, B("bone_block") if r < .35 else B("spruce_fence") if r < .7 else B("iron_bars") if r < .85 else B("web"))


def quinta_vinho(o, rng):
    """Quinta do ducado do vinho: casa clara de telhado de barro, parreiras em fileiras, ciprestes e lagar."""
    # parreiras: fileiras de cercas com folhas e cachos (arbustos de frutinhas)
    for fila in range(-20, 21, 3):
        for dx in range(4, 24):
            o.p(dx, -1, fila, B("coarse_dirt") if dx % 5 else B("dirt"))
            o.p(dx, 0, fila, B("oak_fence") if dx % 4 == 0 else B("sweet_berry_bush", growth=3) if rng.random() < .5 else _folhas())
            o.p(dx, 1, fila, _folhas() if rng.random() < .8 else B("air"))
            o.p(dx, -1, fila + 1, B("grass_path") if "grass_path" in _ESTADOS else B("dirt"))
    # casa da quinta
    w, d, h = 11, 9, 5
    x0, z0 = -20, -6
    for dx in range(w):
        for dz in range(d):
            borda = dx in (0, w - 1) or dz in (0, d - 1)
            o.p(x0 + dx, -1, z0 + dz, B("spruce_planks"))
            for y in range(h):
                if borda:
                    canto = dx in (0, w - 1) and dz in (0, d - 1)
                    jan = y in (1, 2) and not canto and (dx % 3 == 1 or dz % 3 == 1)
                    o.p(x0 + dx, y, z0 + dz, _tora("stripped_oak_log" if "stripped_oak_log" in _ESTADOS else "oak_log", "y")
                        if canto else (B("glass_pane") if jan else B("calcite") if y < 3 else B("white_terracotta")))
                else:
                    o.p(x0 + dx, y, z0 + dz, B("air"))
    for k in range(0, 6):  # telhado de barro em degraus
        for dx in range(-1 + k, w + 1 - k):
            for dz in range(-1, d + 1):
                o.p(x0 + dx, h + k, z0 + dz, B("orange_terracotta") if k % 2 == 0 else B("brick_block"))
        if -1 + k >= w + 1 - k - 1:
            break
    o.p(x0 + w // 2, 0, z0 + d - 1, B("air"))
    o.p(x0 + w // 2, 1, z0 + d - 1, B("air"))
    # barris de vinho e lagar
    for dz in range(-4, 5, 2):
        o.p(-6, 0, z0 + 10 + dz, B("barrel"))
        o.p(-6, 1, z0 + 10 + dz, B("barrel"))
    o.p(-4, 0, z0 + 12, B("cauldron"))
    # ciprestes ao longo do caminho
    for dz in range(-22, 23, 5):
        x = -2
        o.p(x, 0, dz, _tora("spruce_log", "y"))
        for y in range(1, 8):
            o.p(x, y, dz, _folhas("spruce_leaves"))
            if 2 <= y <= 5:
                for dx2, dz2 in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if rng.random() < .6:
                        o.p(x + dx2, y, dz + dz2, _folhas("spruce_leaves"))
    for k in range(10):
        o.p(int(rng.integers(-24, -8)), 0, int(rng.integers(6, 22)),
            [B("poppy"), B("allium"), B("cornflower"), B("oxeye_daisy")][k % 4])


def castelo_claro(o, rng):
    """Castelo claro do sul: muralha branca, torres redondas de telhado azul e um jardim no pátio."""
    W = 16
    branco = lambda: B("calcite") if rng.random() < .6 else B("smooth_quartz")
    for dx in range(-W, W + 1):
        for dz in range(-W, W + 1):
            o.p(dx, -1, dz, B("grass_block") if abs(dx) < W and abs(dz) < W else branco())
            if max(abs(dx), abs(dz)) == W:
                for y in range(0, 8):
                    o.p(dx, y, dz, branco())
                if (dx + dz) % 2 == 0:
                    o.p(dx, 8, dz, branco())
    for y in range(0, 5):
        for dx in range(-2, 3):
            o.p(dx, y, W, B("air"))
    for dx in range(-2, 3):
        o.p(dx, 5, W, B("iron_bars"))

    def torre(cx, cz, r, alt):
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                d = math.hypot(dx, dz)
                if d > r + .3:
                    continue
                for y in range(-1, alt):
                    o.p(cx + dx, y, cz + dz, branco() if d > r - 1 or y < 0 else B("air"))
                if d > r - 1 and y % 5 == 2:
                    pass
        rr, k = r + .6, 0
        while rr > .3:
            for dx in range(-r - 1, r + 2):
                for dz in range(-r - 1, r + 2):
                    if math.hypot(dx, dz) <= rr:
                        o.p(cx + dx, alt + k, cz + dz, B("light_blue_concrete") if k % 2 else B("blue_concrete"))
            rr -= .5
            k += 1
        o.p(cx, alt + k, cz, B("gold_block"))
    for cx, cz in ((-W, -W), (W, -W), (-W, W), (W, W)):
        torre(cx, cz, 3, 14)
    # torre de menagem
    for dx in range(-6, 7):
        for dz in range(-12, -1):
            borda = abs(dx) == 6 or dz in (-12, -2)
            for y in range(0, 16):
                if borda:
                    jan = y % 5 in (2, 3) and (dx % 3 == 0 or dz % 3 == 0) and not (abs(dx) == 6 and dz in (-12, -2))
                    o.p(dx, y, dz, B("glass_pane") if jan else branco())
                elif y % 5 == 4:
                    o.p(dx, y, dz, B("oak_planks"))
                else:
                    o.p(dx, y, dz, B("air"))
    torre(0, -7, 4, 22)
    o.p(0, 0, -2, B("air"))
    o.p(0, 1, -2, B("air"))
    # jardim com fonte
    for dx in range(-2, 3):
        for dz in range(5, 10):
            o.p(dx, 0, dz, B("water") if abs(dx) < 2 and 5 < dz < 9 else B("smooth_quartz"))
    for k in range(30):
        x, z = int(rng.integers(-14, 15)), int(rng.integers(0, 14))
        if abs(x) > 3:
            o.p(x, 0, z, [B("poppy"), B("allium"), B("cornflower"), B("oxeye_daisy"), B("rose_bush") if "rose_bush" in _ESTADOS else B("poppy")][k % 5])


def salao_nordico(o, rng):
    """Povoado do arquipélago: salão longo de turfa, casinhas, varais de peixe e um drakkar no cais."""
    L, Wd = 9, 4
    for dx in range(-L, L + 1):
        for dz in range(-Wd, Wd + 1):
            borda = abs(dx) == L or abs(dz) == Wd
            o.p(dx, -1, dz, B("spruce_planks"))
            for y in range(0, 4):
                o.p(dx, y, dz, (_tora("spruce_log", "y") if abs(dx) == L and abs(dz) == Wd else B("spruce_planks"))
                    if borda else B("air"))
    for k in range(0, Wd + 2):  # telhado de turfa
        for dx in range(-L - 1, L + 2):
            for sgn in (1, -1):
                o.p(dx, 4 + k, sgn * (Wd + 1 - k), B("moss_block") if k < Wd else B("spruce_planks"))
    for dz in range(-Wd + 1, Wd):
        for k in range(0, Wd + 1 - abs(dz)):
            o.p(L, 4 + k, dz, B("spruce_planks"))
            o.p(-L, 4 + k, dz, B("spruce_planks"))
    for sgn in (1, -1):  # cabeças de dragão na cumeeira
        o.p(sgn * (L + 1), 4 + Wd + 1, 0, _tora("spruce_log", "x"))
        o.p(sgn * (L + 2), 4 + Wd + 2, 0, _tora("spruce_log", "y"))
    for y in range(0, 2):
        o.p(L, y, 0, B("air"))
    o.p(0, -1, 0, B("cobblestone"))
    o.p(0, 0, 0, B("campfire"))
    for dx in range(-6, 7, 3):
        o.p(dx, 0, 2, B("spruce_planks"))
        o.p(dx, 0, -2, B("spruce_planks"))
    # casinhas
    for cx, cz in ((-14, 9), (2, 11), (14, -9)):
        for dx in range(-2, 3):
            for dz in range(-2, 3):
                borda = abs(dx) == 2 or abs(dz) == 2
                for y in range(0, 3):
                    o.p(cx + dx, y, cz + dz, B("spruce_planks") if borda else B("air"))
                o.p(cx + dx, 3, cz + dz, B("moss_block"))
        o.p(cx, 0, cz + 2, B("air"))
        o.p(cx, 1, cz + 2, B("air"))
    # varais de peixe e pedras rúnicas
    for dz in (-8, -11):
        for dx in range(-6, 1):
            o.p(dx, 0 if dx in (-6, 0) else 2, dz, B("spruce_fence"))
            if dx in (-6, 0):
                o.p(dx, 1, dz, B("spruce_fence"))
                o.p(dx, 2, dz, B("spruce_fence"))
    for cx, cz in ((-12, -4), (12, 5)):
        for y in range(0, 3):
            o.p(cx, y, cz, B("chiseled_stone_bricks") if y == 1 else B("cobblestone"))
    for k in range(20):
        o.p(int(rng.integers(-18, 19)), 0, int(rng.integers(-14, 15)), B("snow_layer", height=0))


def drakkar(o, cx, cz, comp=17, ao_longo_x=True):
    """Barco-dragão de madeira escura com vela listrada (ancorado na água, y = nível do mar)."""
    def p(a, y, b_, blk):
        o.p(cx + a, y, cz + b_, blk) if ao_longo_x else o.p(cx + b_, y, cz + a, blk)
    for a in range(comp):
        meio = comp // 2
        larg = 2 if abs(a - meio) < meio - 2 else 1 if abs(a - meio) < meio else 0
        for b_ in range(-larg, larg + 1):
            p(a, -1, b_, B("dark_oak_planks"))
            p(a, 0, b_, B("dark_oak_planks") if abs(b_) == larg else B("air"))
        if larg == 2 and a % 2 == 0:
            for sgn in (1, -1):
                p(a, 1, sgn * 2, B("red_wool") if a % 4 == 0 else B("white_wool"))  # escudos na amurada
    p(-1, 1, 0, B("dark_oak_planks"))
    p(-1, 2, 0, B("dark_oak_planks"))
    p(-2, 3, 0, B("dark_oak_planks"))
    p(comp, 1, 0, B("dark_oak_planks"))
    p(comp, 2, 0, B("dark_oak_planks"))
    m = comp // 2
    for y in range(0, 10):
        p(m, y, 0, _tora("spruce_log", "y"))
    for y in range(4, 9):
        for b_ in range(-3, 4):
            p(m + 1, y, b_, B("red_wool") if (b_ + 10) % 2 else B("white_wool"))


def arrabaldes(g, rng):
    """Fora das muralhas do Porto Livre: bairro pobre de barracos, estrada de chegada, hortas e um estaleiro."""
    # estrada do portão para o interior
    for v in range(90, 126):
        for u in range(-2, 3):
            g.p(u, -1, v, B("gravel") if rng.random() < .5 else B("coarse_dirt"))
    madeiras = [B("spruce_planks"), B("oak_planks"), B("dark_oak_planks"), B("stripped_spruce_log", pillar_axis="y")
                if "stripped_spruce_log" in _ESTADOS else B("spruce_planks")]
    tetos = [B("moss_block"), B("hay_block"), B("spruce_planks"), B("mud_bricks")]

    def barraco(u0, v0):
        w, d, h = int(rng.integers(3, 6)), int(rng.integers(3, 6)), int(rng.integers(3, 5))
        m = madeiras[int(rng.integers(0, len(madeiras)))]
        t = tetos[int(rng.integers(0, len(tetos)))]
        for du in range(w):
            for dv in range(d):
                borda = du in (0, w - 1) or dv in (0, d - 1)
                for y in range(h):
                    g.p(u0 + du, y, v0 + dv, (m if rng.random() < .9 else B("cobblestone")) if borda else AR)
                g.p(u0 + du, h, v0 + dv, t)
        g.p(u0 + w // 2, 0, v0, AR)
        g.p(u0 + w // 2, 1, v0, AR)
        if rng.random() < .5:
            g.p(u0 - 1, 0, v0 + 1, B("barrel"))
        if rng.random() < .3:
            g.p(u0 + w, 0, v0, B("composter") if "composter" in _ESTADOS else B("barrel"))

    for lado in (-1, 1):
        for v in range(6, 120, 8):
            for k in range(3):
                u = lado * (56 + k * 8 + int(rng.integers(0, 3)))
                if rng.random() < .8:
                    barraco(u, v + int(rng.integers(0, 3)))
        # hortas
        for v in range(100, 122):
            for du in range(8, 22):
                u = lado * du
                g.p(u, -1, v, B("farmland") if v % 3 else B("water"))
                if v % 3:
                    g.p(u, 0, v, B("wheat", growth=7) if "wheat" in _ESTADOS else B("short_grass"))
    # estaleiro na praia ao norte da cidade: casco em construção sobre a rampa
    for v in range(-12, 8):
        for u in range(58, 74):
            g.p(u, -1, v, B("spruce_planks") if v >= 0 else B("stone_bricks"))
    for v in range(-8, 6):
        larg = 2 if -6 < v < 4 else 1
        for u in range(66 - larg, 67 + larg):
            g.p(u, 0, v, B("spruce_planks") if abs(u - 66) == larg or v in (-8, 5) else AR)
        if v % 2 == 0:
            for y in range(1, 3):
                g.p(66 - larg, y, v, B("spruce_fence"))
                g.p(66 + larg, y, v, B("spruce_fence"))
    for y in range(0, 7):
        g.p(60, y, -4, B("spruce_log"))
        g.p(72, y, -4, B("spruce_log"))
    for u in range(60, 73):
        g.p(u, 7, -4, B("spruce_planks"))
    g.p(66, 6, -4, B("chain"))
    for k in range(10):
        g.p(59 + k, 0, 7, B("spruce_log", pillar_axis="x") if k % 3 else B("barrel"))


MARCOS_CHEFE = [  # nome, construtor, região onde procurar, preferência (alto/baixo)
    ("Ninho do Dragão Ancião", ninho_dragao, "ermos_gelados", "alto"),
    ("Cripta da Rainha", cripta, "floresta_sombria", "baixo"),
    ("Árvore-Mãe do Guardião", arvore_mae, "mata_antiga", "baixo"),
    ("Trono Gelado do Rei Espectro", trono_gelado, "ermos_gelados", "medio"),
    ("Santuário do Vampiro Ancestral", santuario_sangue, "floresta_sombria", "medio"),
    ("Cidadela Rubra do Renegado", cidadela_rubra, "canions_ferrugem", "medio"),
    ("Arena do Cavaleiro Gélido", arena_cavaleiro, "pinhal_geada", "medio"),
]


def marcos(T):
    """Escolhe lugares e monta os marcos. Devolve a lista de obras."""
    rng = np.random.default_rng(SEMENTE + 123)
    obras = []
    ocupado = borrar((T.reservado | T.estrada).astype(np.float32), 6) > 0.005
    usados = []

    def livre(x, z, raio):
        if x - raio < 0 or z - raio < 0 or x + raio >= N or z + raio >= N:
            return False
        if ocupado[x - raio:x + raio + 1:4, z - raio:z + raio + 1:4].any():
            return False
        if T.agua[x - raio:x + raio + 1:3, z - raio:z + raio + 1:3].mean() > 0.05:
            return False
        return all(math.hypot(x - a, z - b) > raio + r + 40 for a, b, r in usados)

    def nivel_medio(x, z, raio):
        return int(np.median(T.h[x - raio:x + raio + 1, z - raio:z + raio + 1]))

    def nivelar(x, z, raio, y):
        """Aplaina o chão sob a obra."""
        sl = (slice(x - raio, x + raio + 1), slice(z - raio, z + raio + 1))
        T.h[sl] = y - 1
        T.p1[sl] = 0
        T.p2[sl] = 0
        T.sem_arvore[sl] = True

    def nivelar_suave(x, z, raio, y, borda=14):
        """Aplaina com uma rampa de borda irregular em volta (sem degrau quadrado)."""
        R_ = raio + borda
        x0, x1, z0, z1 = max(0, x - R_), min(N, x + R_ + 1), max(0, z - R_), min(N, z + R_ + 1)
        dx_, dz_ = np.meshgrid(np.arange(x0, x1) - x, np.arange(z0, z1) - z, indexing="ij")
        d = np.hypot(dx_, dz_) + 3 * fbm_local(x0, x1, z0, z1)
        k = _suave(np.clip((d - raio) / borda, 0, 1))
        hh = T.h[x0:x1, z0:z1].astype(np.float32)
        novo = np.round((y - 1) + (hh - (y - 1)) * k).astype(np.int16)
        agua = T.agua[x0:x1, z0:z1]
        T.h[x0:x1, z0:z1] = np.where(agua, T.h[x0:x1, z0:z1], novo)
        nucleo = d <= raio + 1
        T.p1[x0:x1, z0:z1][nucleo] = 0
        T.p2[x0:x1, z0:z1][nucleo] = 0
        T.sem_arvore[x0:x1, z0:z1] |= d <= raio + 3

    longe = [(c["x"] - X0, c["z"] - X0) for c in G["R"]["caps"]] + [(f["x"] - X0, f["z"] - X0) for f in G["R"]["forts"]]
    longe.append((G["R"]["academia"]["x"] - X0, G["R"]["academia"]["z"] - X0))

    # Bastião da Névoa = Escola do Lobo: fica no lugar que o add-on reserva para a fortaleza do Lobo
    # (o script reconhece o mundo de Ermeria e usa o Bastião em vez de erguer a montanha)
    lobo = next(f for f in G["R"]["forts"] if f["id"] == "lobo")
    x, z = int(lobo["x"] - X0), int(lobo["z"] - X0)
    y = int(np.median(T.h[x - 30:x + 31, z - 30:z + 31])) + 1
    nivelar(x, z, 40, y)
    o = Obra("Bastião do Uivo Cinzento", x, z, y)
    bastiao_nevoa(o, rng)
    obras.append(o)
    usados.append((x, z, 70))
    print("Bastião do Uivo Cinzento (Escola do Lobo) em", x + X0, y, z + X0)

    # Porto Livre de Maréval: litoral reto, com terra firme atrás e mar aberto na frente
    melhor = None
    xs, zs = np.nonzero(T.praia[::12, ::12])
    for x, z in zip(xs * 12, zs * 12):
        x, z = int(x), int(z)
        if T.reg[x, z] in (RID["ermos_gelados"], RID["pantano_brumas"]) or x < 160 or z < 160 or x > N - 160 or z > N - 160:
            continue
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ok, alt, falhas = True, [], 0
            for u in range(-50, 51, 10):
                for v in (8, 30, 60, 88):
                    px, pz = x + u * -d[1] + v * d[0], z + u * d[0] + v * d[1]
                    if T.reservado[px, pz]:
                        ok = False
                    falhas += bool(T.mar[px, pz] or T.agua[px, pz])
                    alt.append(T.h[px, pz])
                px, pz = x - 40 * d[0], z - 40 * d[1]
                falhas += 3 * (not T.mar[x + u * -d[1] - 40 * d[0], z + u * d[0] - 40 * d[1]])
            if not ok or falhas > 10 or not T.mar[x - 25 * d[0], z - 25 * d[1]]:
                continue
            nota = float(np.std(alt)) + max(0, float(np.mean(alt)) - MAR - 6) + 4 * falhas
            if melhor is None or nota < melhor[0]:
                melhor = (nota, x, z, d)
    if melhor:
        _, x, z, d = melhor
        y = MAR + 2
        # chão da cidade e dos arrabaldes; em volta, rampa irregular até o terreno natural
        for u in range(-104, 105):
            for v in range(-2, 150):
                px, pz = x + u * -d[1] + v * d[0], z + u * d[0] + v * d[1]
                if not (0 <= px < N and 0 <= pz < N):
                    continue
                fora = max(abs(u) - 80, v - 124, 0)
                if fora == 0:
                    T.h[px, pz] = y - 1
                    T.p1[px, pz] = 0
                    T.p2[px, pz] = 0
                    T.agua[px, pz] = False
                    T.mar[px, pz] = False
                    if abs(u) <= 52 and v <= 93:
                        T.sem_arvore[px, pz] = True
                        T.praia[px, pz] = False
                    else:
                        T.sem_arvore[px, pz] |= rng.random() < .85
                elif not T.mar[px, pz]:
                    k = _suave(min(1.0, (fora + 4 * fbm_local(px, px + 1, pz, pz + 1)[0, 0]) / 24))
                    T.h[px, pz] = int(round((y - 1) + (T.h[px, pz] - (y - 1)) * max(0.0, k)))
        # bacia do porto: o mar chega até o cais
        for u in range(-52, 53):
            for v in range(-45, -2):
                px, pz = x + u * -d[1] + v * d[0], z + u * d[0] + v * d[1]
                fundo_ = MAR - 6 + min(0, v + 45) * 0 - (2 if v < -20 else 0)
                if T.h[px, pz] > fundo_:
                    T.h[px, pz] = fundo_
                T.mar[px, pz] = True
                T.agua[px, pz] = True
                T.praia[px, pz] = False
                T.p1[px, pz] = 0
                T.p2[px, pz] = 0
                T.sem_arvore[px, pz] = True
        o = Obra("Porto Livre de Maréval", x, z, y)
        porto_livre(Girada(o, d), rng)
        arrabaldes(Girada(o, d), rng)
        obras.append(o)
        usados.append((x + 44 * d[0], z + 44 * d[1], 75))
        print("Porto Livre de Maréval em", x + X0, y, z + X0, "terra para", d)
    else:
        print("AVISO: litoral sem lugar para o Porto Livre")

    # chefes (bem longe das cidades, fortalezas e da Academia)
    for nome, fn, rnome, pref in MARCOS_CHEFE:
        xs, zs = np.nonzero((T.reg == RID[rnome])[::8, ::8])
        xs, zs = xs * 8, zs * 8
        alt = T.h[xs, zs].astype(float)
        if pref == "alto":
            ordem = np.argsort(-alt)
        elif pref == "baixo":
            ordem = np.argsort(np.abs(alt - 70) + rng.random(len(alt)) * 30)
        else:
            ordem = rng.permutation(len(xs))
        for i in ordem[:4000]:
            x, z = int(xs[i]), int(zs[i])
            if min(math.hypot(x - a, z - b_) for a, b_ in longe) < 240:
                continue
            if livre(x, z, 16):
                y = nivel_medio(x, z, 10) + (0 if pref == "alto" else 1)
                if pref != "alto":
                    nivelar(x, z, 13, y)
                o = Obra(nome, x, z, y)
                fn(o, rng)
                o.chefe = True
                obras.append(o)
                usados.append((x, z, 16))
                break

    # ruínas, menires, acampamentos, torres, covis e naufrágios
    planos = [("Ruína", ruina_torre, 26, None, 5), ("Muralha antiga", ruina_muralha, 16, None, 13),
              ("Círculo de pedras", menires, 14, ("campos_ermeria", "charneca_uivante", "bosque_prata", "terras_rubras"), 9),
              ("Acampamento abandonado", acampamento, 18, None, 8),
              ("Torre de vigia", torre_vigia, 12, None, 3)]
    for nome, fn, qtd, regs, raio in planos:
        n = 0
        tent = 0
        while n < qtd and tent < 6000:
            tent += 1
            x, z = int(rng.integers(200, N - 200)), int(rng.integers(200, N - 200))
            if T.dentro[x, z] < 40:
                continue
            if regs and REGIOES[T.reg[x, z]][0] not in regs:
                continue
            if T.reg[x, z] == RID["rio_ermeria"] or not livre(x, z, raio + 2):
                continue
            y = nivel_medio(x, z, raio) + 1
            nivelar(x, z, raio, y)
            o = Obra(nome, x, z, y)
            fn(o, rng)
            obras.append(o)
            usados.append((x, z, raio))
            n += 1
    # regiões temáticas: o norte em guerra e o ducado do vinho no sul
    zw = lambda z: z + X0
    norte = lambda x, z: zw(z) < -250 and T.reg[x, z] != RID["ermos_gelados"]
    sul = lambda x, z: zw(z) > 450
    temas = [("Aldeia queimada", aldeia_queimada, 12, norte, 20), ("Forca", forca, 10, norte, 4),
             ("Acampamento militar", acampamento, 7, norte, 22), ("Campo de batalha", campo_batalha, 6, norte, 18),
             ("Quinta do vinho", quinta_vinho, 10, sul, 26), ("Castelo claro", castelo_claro, 4, sul, 22)]
    for nome, fn, qtd, onde, raio in temas:
        n = tent = 0
        while n < qtd and tent < 8000:
            tent += 1
            x, z = int(rng.integers(200, N - 200)), int(rng.integers(200, N - 200))
            if T.dentro[x, z] < 40 or not onde(x, z) or T.reg[x, z] == RID["rio_ermeria"]:
                continue
            if not livre(x, z, raio + 2):
                continue
            jan = T.h[x - raio:x + raio + 1:3, z - raio:z + raio + 1:3]
            if jan.max() - jan.min() > 14:  # nada de equilibrar obra em penhasco
                continue
            y = nivel_medio(x, z, raio) + 1
            nivelar_suave(x, z, raio, y)
            o = Obra(nome, x, z, y)
            fn(o, rng)
            obras.append(o)
            usados.append((x, z, raio))
            n += 1
        print("  %s: %d" % (nome, n))
    # arquipélago gelado: povoados nórdicos com drakkar no cais
    n = tent = 0
    motivo = {"ilha": 0, "cais": 0}
    while n < 6 and tent < 30000:
        tent += 1
        x, z = int(rng.integers(60, N - 60)), int(rng.integers(60, N - 60))
        if not T.ilha[x, z] or T.agua[x, z]:
            continue
        motivo["ilha"] += 1
        jan = T.h[x - 14:x + 15:3, z - 14:z + 15:3]
        if jan.max() - jan.min() > 40 or T.agua[x - 14:x + 15:3, z - 14:z + 15:3].mean() > 0.15:
            motivo["relevo"] = motivo.get("relevo", 0) + 1
            continue
        if any(math.hypot(x - a, z - b) < max(70, r + 30) for a, b, r in usados):
            motivo["perto"] = motivo.get("perto", 0) + 1
            continue
        # cais: água por perto em alguma direção
        cais = None
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for dist_ in range(20, 70, 3):
                px, pz = x + dx * dist_, z + dz * dist_
                if T.agua[px, pz] and T.h[px, pz] < MAR - 3:
                    cais = (dx, dz, dist_)
                    break
            if cais:
                break
        if not cais:
            motivo["cais"] += 1
            continue
        y = nivel_medio(x, z, 18) + 1
        nivelar_suave(x, z, 20, y)
        o = Obra("Povoado do Fiorde", x, z, y)
        salao_nordico(o, rng)
        obras.append(o)
        dx, dz, dist_ = cais
        b = Obra("Drakkar", x + dx * (dist_ + 4), z + dz * (dist_ + 4), MAR + 1)
        drakkar(b, 0, 0, 17, ao_longo_x=(dx == 0))
        obras.append(b)
        # rampa escavada na encosta, do povoado até a beira d'água
        terra_ate = next((k for k in range(16, dist_ + 1) if T.agua[x + dx * k, z + dz * k]), dist_)
        for k in range(16, terra_ate):
            alvo = int(round((y - 1) - ((y - 1) - (MAR + 1)) * (k - 16) / max(1, terra_ate - 16)))
            for w_ in (-1, 0, 1):
                px, pz = x + dx * k + (w_ if dx == 0 else 0), z + dz * k + (w_ if dz == 0 else 0)
                T.h[px, pz] = alvo
                T.p1[px, pz] = 0
                T.p2[px, pz] = 0
                T.sem_arvore[px, pz] = True
        # trapiche até o barco
        t = Obra("Trapiche", x, z, MAR + 1)
        for k in range(terra_ate, dist_ + 3):
            for w_ in (-1, 0, 1):
                t.p(dx * k + (w_ if dx == 0 else 0), 0, dz * k + (w_ if dz == 0 else 0), B("spruce_planks"))
            if k % 4 == 0:
                for yy in range(-6, 0):
                    t.p(dx * k + (1 if dx == 0 else 0), yy, dz * k + (1 if dz == 0 else 0), _tora("spruce_log", "y"))
        obras.append(t)
        usados.append((x, z, 30))
        n += 1
        print("  Povoado do Fiorde em", x + X0, y, z + X0)

    print("  arquipélago:", motivo, int(T.ilha.sum()))
    # covis: encostas íngremes viradas para fora
    n = tent = 0
    while n < 14 and tent < 20000:
        tent += 1
        x, z = int(rng.integers(100, N - 100)), int(rng.integers(100, N - 100))
        if T.reg[x, z] not in (RID["charneca_uivante"], RID["ermos_gelados"], RID["pinhal_geada"], RID["canions_ferrugem"],
                               RID["taiga_cinzenta"], RID["floresta_sombria"]):
            continue
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b_ = int(T.h[x, z]), int(T.h[x + dx * 14, z + dz * 14])
            if b_ - a >= 10 and livre(x, z, 4) and not T.agua[x, z]:
                o = Obra("Covil", x, z, a + 1)
                covil(o, rng, (dx, dz))
                obras.append(o)
                usados.append((x, z, 6))
                n += 1
                break
    # naufrágios: na areia da praia
    n = tent = 0
    while n < 5 and tent < 20000:
        tent += 1
        x, z = int(rng.integers(40, N - 40)), int(rng.integers(40, N - 40))
        if T.praia[x, z] and not T.agua[x, z] and 2 < T.dentro[x, z] < 14 and livre(x, z, 4):
            o = Obra("Naufrágio", x, z, int(T.h[x, z]) + 1)
            naufragio(o, rng)
            obras.append(o)
            usados.append((x, z, 10))
            n += 1
    # pontes onde as estradas cruzam rios
    cruz = T.estrada & T.agua & ~T.mar & ~T.gelado
    vistos = np.zeros_like(cruz)
    xs, zs = np.nonzero(cruz)
    for x, z in zip(xs, zs):
        if vistos[max(0, x - 12):x + 13, max(0, z - 12):z + 13].any():
            continue
        vistos[x, z] = True
        janela = T.estrada[max(0, x - 8):x + 9, max(0, z - 8):z + 9]
        ex = np.nonzero(janela.any(axis=1))[0]
        ez = np.nonzero(janela.any(axis=0))[0]
        eixo = "x" if (ex.max() - ex.min()) >= (ez.max() - ez.min()) else "z"
        comp = 1
        while comp < 24:
            if eixo == "x":
                if not (T.agua[min(N - 1, x + comp), z] or T.agua[max(0, x - comp), z]):
                    break
            else:
                if not (T.agua[x, min(N - 1, z + comp)] or T.agua[x, max(0, z - comp)]):
                    break
            comp += 1
        o = Obra("Ponte", int(x), int(z), MAR + 2)
        ponte(o, rng, comp + 2, eixo)
        obras.append(o)
    return obras


# ---------------------------------------------------------------------------
# Montagem dos chunks
# ---------------------------------------------------------------------------

G = {}  # dados compartilhados com os processos filhos


def _por_chunk(itens):
    d = {}
    for it in itens:
        d.setdefault((it[0] >> 4, it[2] >> 4), []).append(it)
    return d


VARIANTES = 40  # formas diferentes de cada tipo de árvore
ALCANCE = 12  # quanto uma árvore pode passar do tronco para os lados


def modelos_arvores():
    """Cada tipo de árvore em VARIANTES formas, como matrizes (k, 4): dx, dy, dz, bloco."""
    tipos = {t for lst, _ in FLORA.values() for t, _ in lst} | {"palmeira"}
    out = {}
    for t in sorted(tipos):
        vs = []
        for v in range(VARIANTES):
            bl = arvore(t, np.random.default_rng(semente_de(t) * 1000 + v))
            a = np.array(bl, np.int32).reshape(-1, 4)
            a[:, 0:3] = np.clip(a[:, 0:3], -ALCANCE, 64)
            vs.append(a)
        out[t] = vs
    return out


def preparar_blocos(T, lista_arv, obras):
    """Árvores (por chunk, pelo alcance da copa) e blocos de obras e postes por chunk."""
    arv = {}
    for x, z, tipo, s_ in lista_arv:
        if T.sem_arvore[x, z]:
            continue
        y0 = int(T.h[x, z]) + 1
        item = (x, y0, z, tipo, s_ % VARIANTES)
        for ckx in range((x - ALCANCE) >> 4, ((x + ALCANCE) >> 4) + 1):
            for ckz in range((z - ALCANCE) >> 4, ((z + ALCANCE) >> 4) + 1):
                arv.setdefault((ckx, ckz), []).append(item)
    blocos = []
    for o in obras:
        for x, y, z, b in o.b:
            blocos.append((int(x), int(y), int(z), b))
    # postes das estradas (iguais aos do script)
    cerca, lanterna = B("spruce_fence"), B("lantern")
    xs, zs = np.nonzero(T.poste & ~T.agua)
    for x, z in zip(xs, zs):
        y = int(T.h[x, z]) + 1
        blocos += [(int(x), y, int(z), cerca), (int(x), y + 1, int(z), cerca), (int(x), y + 2, int(z), lanterna)]
    return arv, _por_chunk(blocos)


def _minerios(cx, cz, rng):
    out = []
    for normal, profundo, por_chunk, y0, y1, tam in MINERIOS:
        for _ in range(rng.poisson(por_chunk / 4)):
            x, y, z = rng.integers(0, 16), rng.integers(y0, y1), rng.integers(0, 16)
            for _ in range(rng.integers(1, tam + 1)):
                out.append((x, y, z, profundo if y < 0 else normal))
                x = min(15, max(0, x + rng.integers(-1, 2)))
                y += rng.integers(-1, 2)
                z = min(15, max(0, z + rng.integers(-1, 2)))
    return out


def coluna_chunk(ck):
    """Matriz (16, 16, 384) [x, z, y+64] de ids globais do chunk, ou None se for mar aberto."""
    cx, cz = ck
    T = G["T"]
    ix, iz = cx - X0 // 16, cz - X0 // 16  # chunk na grade (coluna = chunk*16 - X0)
    x0, z0 = ix * 16, iz * 16
    sl = (slice(x0, x0 + 16), slice(z0, z0 + 16))
    obras = G["blocos"].get((ix, iz), [])
    arvs = G["arvores_ck"].get((ix, iz), [])
    if not obras and not arvs and G["mar_aberto"][ix, iz]:
        return None
    h = T.h[sl].astype(np.int32)
    Y = np.arange(-64, 320, dtype=np.int32)
    hh = h[:, :, None]
    prof = T.prof[sl].astype(np.int32)[:, :, None]
    col = np.broadcast_to(np.where(Y < 0, DEEP, PEDRA).astype(np.uint16), (16, 16, 384)).copy()
    col[:, :, 0] = BEDROCK
    sub = (Y > hh - 1 - prof) & (Y < hh)
    col = np.where(sub, T.sub[sl][:, :, None].astype(np.uint16), col)
    # camadas coloridas dos cânions
    can = (T.reg[sl] == RID["canions_ferrugem"])[:, :, None]
    if can.any():
        banda = np.array(TERRACOTAS, np.uint16)[(Y // 3) % len(TERRACOTAS)]  # camadas iguais em todo o cânion
        col = np.where(can & (Y < hh - 1) & (Y > hh - 40) & (Y > 50), banda[None, None, :], col)
    col = np.where(Y == hh, T.topo[sl][:, :, None].astype(np.uint16), col)
    col = np.where(Y > hh, np.uint16(AR), col)
    col = np.where((Y > hh) & (Y <= T.nivel[sl][:, :, None]), np.uint16(AGUA), col)
    col = np.where(T.gelado[sl][:, :, None] & (Y == MAR) & (Y > hh), np.uint16(GELO), col)
    col = np.ascontiguousarray(col, dtype=np.uint16)
    # plantas
    p1, p2 = T.p1[sl], T.p2[sl]
    xs, zs = np.nonzero((p1 > 0) & (h >= MAR) & (h < 318))
    col[xs, zs, h[xs, zs] + 1 + 64] = p1[xs, zs]
    xs, zs = np.nonzero((p2 > 0) & (h >= MAR) & (h < 317))
    col[xs, zs, h[xs, zs] + 2 + 64] = p2[xs, zs]
    xs, zs = np.nonzero(T.lirio[sl])
    col[xs, zs, MAR + 1 + 64] = VITORIA
    # minérios (só dentro da pedra, longe da superfície)
    rng = np.random.default_rng(((cx * 73856093) ^ (cz * 19349663)) & 0x7FFFFFFF)
    for x, y, z, b in _minerios(cx, cz, rng):
        yi = y + 64
        if 1 <= yi < 384 and col[x, z, yi] in (PEDRA, DEEP) and y < h[x, z] - 4:
            col[x, z, yi] = b
    # árvores: só ocupam ar, plantas e neve; tronco passa por folhas, folha não apaga tronco
    livre, folha = G["livre"], G["eh_folha"]
    for x, y0, z, tipo, v in arvs:
        m = G["modelos"][tipo][v]
        lx = m[:, 0] + x - x0
        lz = m[:, 2] + z - z0
        yi = m[:, 1] + y0 + 64
        ok = (lx >= 0) & (lx < 16) & (lz >= 0) & (lz < 16) & (yi >= 0) & (yi < 384)
        if not ok.any():
            continue
        lx, lz, yi, b = lx[ok], lz[ok], yi[ok], m[ok, 3].astype(np.uint16)
        atual = col[lx, lz, yi]
        pode = livre[atual] | (~folha[b] & folha[atual])
        col[lx[pode], lz[pode], yi[pode]] = b[pode]
    # obras e postes mandam em tudo (inclusive o ar que escava covis)
    for x, y, z, b in obras:
        yi = y + 64
        if 0 <= yi < 384:
            col[x - x0, z - z0, yi] = b
    # neve sobre as copas nos lugares frios
    if T.neve[sl].any():
        ocupado = col != AR
        topo_idx = 383 - np.argmax(ocupado[:, :, ::-1], axis=2)
        xs, zs = np.nonzero(T.neve[sl])
        t = topo_idx[xs, zs]
        k = (t < 383) & folha[col[xs, zs, t]]
        col[xs[k], zs[k], t[k] + 1] = NEVE_CAM
    return col


def montar_chunk(ck):
    """Devolve [(chave, valor), ...] já ordenados de um chunk (ou None se for mar aberto)."""
    col = coluna_chunk(ck)
    if col is None:
        return None
    cx, cz = ck
    T = G["T"]
    ix, iz = cx - X0 // 16, cz - X0 // 16
    sl = (slice(ix * 16, ix * 16 + 16), slice(iz * 16, iz * 16 + 16))
    out = []
    ocupado = col != AR
    alturas = np.where(ocupado.any(axis=2), 384 - np.argmax(ocupado[:, :, ::-1], axis=2), 0)
    out.append((LDB.chave_chunk(cx, cz, LDB.TAG_DATA3D), LDB.data3d(alturas, T.bioma[sl])))
    out.append((LDB.chave_chunk(cx, cz, LDB.TAG_VERSAO), bytes([40])))
    for s in range(24):
        bloco = col[:, :, s * 16:(s + 1) * 16]
        if s > 0 and not bloco.any():
            continue
        u, inv = np.unique(bloco, return_inverse=True)
        pal = [G["nbts"][i] for i in u]
        out.append((LDB.chave_chunk(cx, cz, LDB.TAG_SUBCHUNK, bytes([(s - 4) & 0xFF])),
                    LDB.subchunk(s - 4, inv.reshape(16, 16, 16), pal)))
    out.append((LDB.chave_chunk(cx, cz, LDB.TAG_FINALIZADO), struct.pack("<i", 2)))
    out.sort(key=lambda kv: kv[0])
    return out


def mar_aberto(T):
    """Chunks iguais ao mar do gerador plano (não precisam ser gravados)."""
    nc = N // 16
    m = (T.mar & (T.h == FUNDO)).reshape(nc, 16, nc, 16).all(axis=(1, 3))
    return m


# ---------------------------------------------------------------------------
# Prévias
# ---------------------------------------------------------------------------

COR_REG = {
    "campos_ermeria": (124, 170, 76), "bosque_prata": (150, 186, 120), "mata_antiga": (70, 128, 52), "floresta_sombria": (40, 74, 40),
    "taiga_cinzenta": (78, 110, 84), "pinhal_geada": (176, 196, 190), "charneca_uivante": (126, 130, 98),
    "pantano_brumas": (82, 100, 64), "terras_rubras": (170, 160, 82), "dunas_ocre": (222, 196, 132), "ermos_gelados": (232, 238, 244),
    "selva_esmeralda": (50, 140, 60), "canions_ferrugem": (186, 98, 52), "rio_ermeria": (60, 110, 180),
}


def previa(T, R, obras):
    os.makedirs(PREV, exist_ok=True)
    esc = 4
    n = N // esc
    h = T.h[::esc, ::esc].astype(np.float32)
    cor = np.array([COR_REG[r[0]] for r in REGIOES] + [(220, 206, 150), (40, 70, 120)], np.float32)
    reg = T.reg[::esc, ::esc]
    img = cor[reg].copy()
    img[T.praia[::esc, ::esc]] = (226, 212, 160)
    img[T.topo[::esc, ::esc] == NEVE] = (240, 244, 248)
    pedra = np.isin(T.topo[::esc, ::esc], [PEDRA, ANDES])
    img[pedra] = img[pedra] * 0.4 + np.array([130, 130, 130]) * 0.6
    # floresta mais escura onde há árvores
    arv = np.zeros((n, n), np.float32)
    for x, z, tipo, _ in G["arvores"]:
        if tipo not in ("rocha", "cacto"):
            arv[min(n - 1, x // esc), min(n - 1, z // esc)] += 1
    arv = np.clip(borrar(arv, 1) * 3, 0, 1)
    img *= (1 - 0.28 * arv)[:, :, None]
    # sombreamento do relevo
    gx = np.zeros_like(h)
    gx[1:-1, 1:-1] = (h[2:, 1:-1] - h[:-2, 1:-1]) + (h[1:-1, 2:] - h[1:-1, :-2])
    luz = np.clip(1 - gx * 0.045, 0.55, 1.35)
    img *= luz[:, :, None]
    alt = np.clip((h - 64) / 160, 0, 1)
    img = img * (1 - 0.25 * alt[:, :, None]) + 255 * 0.25 * alt[:, :, None]
    # água
    ag = T.agua[::esc, ::esc]
    prof = np.clip((MAR - h) / 22, 0, 1)
    agua_c = np.array([70, 130, 190]) * (1 - prof[:, :, None]) + np.array([24, 52, 98]) * prof[:, :, None]
    img = np.where(ag[:, :, None], agua_c, img)
    img[T.gelado[::esc, ::esc]] = (200, 226, 240)
    est = T.estrada[::esc, ::esc] | T.estrada[1::esc, ::esc] | T.estrada[::esc, 1::esc]
    img[est[:n, :n]] = (150, 112, 70)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8).transpose(1, 0, 2))  # x para a direita, z para baixo
    d = ImageDraw.Draw(im)
    try:
        fonte = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 13)
        fonte_p = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", 11)
    except Exception:
        fonte = fonte_p = ImageFont.load_default()

    def P(x, z):
        return ((x - X0) / esc, (z - X0) / esc)

    for v in R["vilas"]:
        x, z = P(v["x"], v["z"])
        d.rectangle([x - 3, z - 3, x + 3, z + 3], fill=(120, 70, 40), outline=(40, 20, 10))
    for f in R["forts"]:
        x, z = P(f["x"], f["z"])
        d.rectangle([x - 5, z - 5, x + 5, z + 5], fill=(90, 90, 100), outline=(20, 20, 20))
        d.text((x + 7, z - 6), "Fortaleza " + f["id"].capitalize(), fill=(20, 16, 10), font=fonte_p)
    nomes_cap = {"solcardia": "Solcárdia", "brumaria": "Brumária", "valmora": "Valmora", "tharnvale": "Tharnvale"}
    for c in R["caps"]:
        x, z = P(c["x"], c["z"])
        d.rectangle([x - 11, z - 11, x + 11, z + 11], fill=(170, 40, 40), outline=(40, 0, 0), width=2)
        d.text((x + 14, z - 8), nomes_cap.get(c["id"], c["id"]), fill=(60, 0, 0), font=fonte)
    a = R["academia"]
    x, z = P(a["x"], a["z"])
    d.ellipse([x - 7, z - 7, x + 7, z + 7], fill=(120, 60, 170), outline=(30, 0, 50))
    d.text((x + 9, z - 7), "Torre dos Magos", fill=(50, 10, 80), font=fonte_p)
    x, z = P(0, 0)
    d.ellipse([x - 6, z - 6, x + 6, z + 6], fill=(240, 220, 120), outline=(60, 40, 0))
    d.text((x + 8, z + 2), "Encruzilhada", fill=(20, 16, 10), font=fonte)
    for o in obras:
        x, z = P(o.x + X0, o.z + X0)
        if o.nome == "Porto Livre de Maréval":
            previa_perto(o.x + X0, o.z + X0, 110, os.path.join(PREV, "_ermeria_porto.png"), escala=3)
        if o.nome == "Bastião do Uivo Cinzento":
            previa_perto(o.x + X0, o.z + X0, 52, os.path.join(PREV, "_ermeria_bastiao.png"), escala=6)
        if getattr(o, "chefe", False):
            d.polygon([(x, z - 8), (x + 7, z + 5), (x - 7, z + 5)], fill=(200, 30, 30), outline=(30, 0, 0))
            d.text((x + 9, z - 2), o.nome, fill=(110, 0, 0), font=fonte_p)
        elif o.nome == "Covil":
            d.ellipse([x - 3, z - 3, x + 3, z + 3], fill=(20, 20, 20))
        elif o.nome == "Ponte":
            pass
        else:
            d.ellipse([x - 2, z - 2, x + 2, z + 2], fill=(90, 80, 70))
    for nome, linha in T.rios:
        meio = linha[len(linha) // 2]
        x, z = P(meio[0], meio[1])
        d.text((x + 6, z), nome, fill=(10, 40, 100), font=fonte_p)
    for nome, lx, lz, *_ in LAGOS:
        x, z = P(lx, lz)
        d.text((x - 20, z - 6), nome, fill=(10, 40, 100), font=fonte_p)
    im.save(os.path.join(PREV, "_ermeria_mapa.png"))
    return im


def previa_perto(cx, cz, raio, arq, escala=3):
    """Vista de cima, bloco a bloco, de um pedaço do mundo (cor do bloco mais alto de cada coluna)."""
    x0, z0 = cx - raio, cz - raio  # coordenadas do mundo
    lado = 2 * raio
    tab = G["cores"]
    tela = np.zeros((lado, lado, 3), np.float32)
    alt = np.zeros((lado, lado), np.float32)
    for ckx in range(x0 >> 4, ((x0 + lado - 1) >> 4) + 1):
        for ckz in range(z0 >> 4, ((z0 + lado - 1) >> 4) + 1):
            col = coluna_chunk((ckx, ckz))
            if col is None:
                continue
            oc = col != AR
            ys = 383 - np.argmax(oc[:, :, ::-1], axis=2)
            ids = np.take_along_axis(col, ys[:, :, None], 2)[:, :, 0]
            for i in range(16):
                for j in range(16):
                    gx, gz = ckx * 16 + i - x0, ckz * 16 + j - z0
                    if 0 <= gx < lado and 0 <= gz < lado:
                        tela[gx, gz] = tab.get(int(ids[i, j]), (255, 0, 255))
                        alt[gx, gz] = ys[i, j]
    sh = np.ones_like(alt)
    sh[1:, 1:] = np.clip(1 + (alt[1:, 1:] - alt[:-1, :-1]) * 0.09, 0.6, 1.4)
    tela *= sh[:, :, None]
    im = Image.fromarray(np.clip(tela, 0, 255).astype(np.uint8).transpose(1, 0, 2)).resize((lado * escala, lado * escala), Image.NEAREST)
    im.save(arq)
    return im


def cores_blocos():
    """Cor média aproximada de cada bloco do topo (para as prévias)."""
    nomes = {}
    for (curto, est), i in _IDX.items():
        nomes[i] = curto
    base = {"grass_block": (110, 160, 70), "dirt": (134, 96, 67), "coarse_dirt": (119, 85, 59), "podzol": (91, 63, 24),
            "sand": (219, 207, 163), "red_sand": (190, 102, 33), "gravel": (131, 127, 126), "clay": (160, 166, 179),
            "mud": (60, 57, 61), "moss_block": (89, 109, 45), "snow": (249, 254, 254), "snow_layer": (249, 254, 254),
            "packed_ice": (141, 180, 250), "ice": (145, 183, 253), "water": (48, 92, 180), "grass_path": (148, 122, 65),
            "stone": (125, 125, 125), "andesite": (136, 136, 136), "tuff": (108, 109, 102), "waterlily": (32, 128, 48),
            "cactus": (88, 130, 44), "deadbush": (110, 80, 40), "web": (220, 220, 220)}
    out = {}
    for i, n in nomes.items():
        if n in base:
            c = base[n]
        elif "leaves" in n:
            c = {"birch_leaves": (128, 167, 85), "spruce_leaves": (60, 96, 60), "dark_oak_leaves": (44, 84, 30),
                 "acacia_leaves": (110, 140, 40), "jungle_leaves": (48, 140, 40), "mangrove_leaves": (60, 110, 40)}.get(n, (60, 120, 40))
        elif "log" in n or "planks" in n or "fence" in n:
            c = (102, 81, 50)
        elif "terracotta" in n or n == "hardened_clay":
            c = {"orange_terracotta": (161, 83, 37), "yellow_terracotta": (186, 133, 35), "brown_terracotta": (77, 51, 35),
                 "red_terracotta": (143, 61, 46), "white_terracotta": (209, 178, 161), "light_gray_terracotta": (135, 107, 98)}.get(n, (152, 94, 67))
        elif "brick" in n or "cobble" in n or "stone" in n:
            c = (115, 115, 112)
        elif "blackstone" in n or "basalt" in n or "deepslate" in n:
            c = (45, 40, 45)
        elif "sandstone" in n:
            c = (180, 100, 40) if "red" in n else (216, 203, 155)
        elif "grass" in n or "fern" in n or "bush" in n:
            c = (90, 150, 60)
        elif n in ("poppy", "red_tulip", "rose_bush"):
            c = (200, 40, 40)
        elif n in ("dandelion", "sunflower"):
            c = (240, 210, 40)
        elif n in ("cornflower", "blue_orchid", "azure_bluet"):
            c = (90, 120, 220)
        else:
            c = (160, 150, 140)
        out[i] = c
    return out


# ---------------------------------------------------------------------------
# level.dat e empacotamento
# ---------------------------------------------------------------------------


def level_dat_ermeria():
    """Mesmo level.dat do mundo de teste, com gerador plano (mar sem fim) e a marca de Ermeria."""
    return MUNDO.level_dat(nome=NOME, gerador=2, camadas=CAMADAS_PLANAS,
                           extras={"functioncommandlimit": MUNDO.Int(MARCA), "spawnradius": MUNDO.Int(0)})


def empacotar(pasta_db):
    BP, RP = MUNDO.BP, MUNDO.RP
    with zipfile.ZipFile(SAIDA, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("level.dat", level_dat_ermeria())
        z.writestr("levelname.txt", NOME)
        icone = os.path.join(PREV, "_ermeria_icone.jpg")
        if os.path.exists(icone):
            z.write(icone, "world_icon.jpeg")
        z.writestr("world_behavior_packs.json", json.dumps([MUNDO.manifesto(BP)], indent=2))
        z.writestr("world_resource_packs.json", json.dumps([MUNDO.manifesto(RP)], indent=2))
        for a in sorted(os.listdir(pasta_db)):
            z.write(os.path.join(pasta_db, a), "db/" + a, compress_type=zipfile.ZIP_STORED if a.endswith(".ldb") else zipfile.ZIP_DEFLATED)
        for pasta, destino in ((BP, "behavior_packs/SangueDePrata_BP"), (RP, "resource_packs/SangueDePrata_RP")):
            for base, _, arquivos in os.walk(pasta):
                for a in sorted(arquivos):
                    cam = os.path.join(base, a)
                    z.write(cam, os.path.join(destino, os.path.relpath(cam, pasta)))


def _trabalho(ck):
    return ck, montar_chunk(ck)


def main():
    t0 = time.time()
    print("Rede do add-on…")
    R = rede()
    print("  vilarejos:", len(R["vilas"]), "colunas de estrada:", len(R["r"]) // 2)
    print("Terreno…")
    T = terreno(R)
    superficie(T)
    T.sem_arvore = np.zeros(T.h.shape, bool)
    plantas(T)
    print("Árvores e marcos…", round(time.time() - t0, 1))
    G["R"] = R
    lista = arvores(T)
    obras = marcos(T)
    print("  árvores:", len(lista), "marcos:", len(obras), round(time.time() - t0, 1))
    modelos = modelos_arvores()
    arv_ck, blocos = preparar_blocos(T, lista, obras)
    n = len(NBTS)
    eh_folha = np.zeros(n, bool)
    for t in F:
        eh_folha[F[t][1] if isinstance(F[t], tuple) else F[t]] = True
    livre = np.zeros(n, bool)
    livre[[AR, NEVE_CAM, VITORIA]] = True
    for a, b in PLANTA_ID.values():
        livre[a] = True
        if b:
            livre[b] = True
    G.update(T=T, blocos=blocos, arvores_ck=arv_ck, arvores=lista, modelos=modelos, mar_aberto=mar_aberto(T),
             nbts=NBTS, eh_folha=eh_folha, livre=livre)
    G["cores"] = cores_blocos()
    previa(T, R, obras)
    print("Prévia do mapa:", os.path.join(PREV, "_ermeria_mapa.png"), round(time.time() - t0, 1))
    for nome, (x, z) in {"encruzilhada": (0, 0), "costa_oeste": (-1600, 260), "ermos": (-150, -1300),
                         "canions": (-900, 1350), "academia": (R["academia"]["x"], R["academia"]["z"])}.items():
        previa_perto(x, z, 96, os.path.join(PREV, "_ermeria_%s.png" % nome))
    for o in obras:
        if getattr(o, "chefe", False):
            previa_perto(o.x + X0, o.z + X0, 40, os.path.join(PREV, "_ermeria_chefe_%s.png" % semente_de(o.nome)))

    nc = N // 16
    cks = [(i + X0 // 16, j + X0 // 16) for i in range(nc) for j in range(nc)]
    cks.sort(key=lambda c: struct.pack("<ii", c[0], c[1]))
    pasta = os.path.join(TMP, "db")
    banco = LDB.Banco(pasta)
    feitos = 0
    with get_context("fork").Pool(os.cpu_count() or 2) as pool:  # os filhos herdam G
        for ck, kv in pool.imap(_trabalho, cks, chunksize=24):
            if kv:
                for k, v in kv:
                    banco.put(k, v)
                feitos += 1
                if feitos % 5000 == 0:
                    print("  chunks:", feitos, round(time.time() - t0, 1))
    tam = banco.terminar()
    print("Chunks gravados:", feitos, "de", len(cks), "| banco: %.1f MB" % (tam / 1e6), round(time.time() - t0, 1))
    icone(R)
    empacotar(pasta)
    print("Mundo:", SAIDA, "%.1f MB" % (os.path.getsize(SAIDA) / 1e6), round(time.time() - t0, 1))
    # pacote único: o add-on (BP + RP) e o mundo de Ermeria num só .mcaddon
    completo = os.path.join(os.path.dirname(SAIDA), "SangueDePrata_Completo.mcaddon")
    with zipfile.ZipFile(completo, "w", zipfile.ZIP_STORED) as z:
        for nome in ("SangueDePrata_BP.mcpack", "SangueDePrata_RP.mcpack", os.path.basename(SAIDA)):
            z.write(os.path.join(os.path.dirname(SAIDA), nome), nome)
    print("Pacote completo:", completo, "%.1f MB" % (os.path.getsize(completo) / 1e6))


def icone(R):
    im = Image.open(os.path.join(PREV, "_ermeria_mapa.png")).convert("RGB")
    lado = min(im.size)
    im.crop((0, 0, lado, lado)).resize((450, 450)).save(os.path.join(PREV, "_ermeria_icone.jpg"), quality=88)


if __name__ == "__main__":
    main()
