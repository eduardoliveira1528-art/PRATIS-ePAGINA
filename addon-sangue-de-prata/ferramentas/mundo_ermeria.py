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
    T.dentro = dentro
    print("  costa", round(time.time() - t0, 1))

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
        nucleo = dq <= meio + 4
        nivel = float(np.median(janela[nucleo]))
        nivel = max(MAR + 2, min(nivel, 118 if tipo == "fort" else 104))
        k = _suave(np.clip((dq - meio - 4) / borda, 0, 1))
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

    longe = [(c["x"] - X0, c["z"] - X0) for c in G["R"]["caps"]] + [(f["x"] - X0, f["z"] - X0) for f in G["R"]["forts"]]
    longe.append((G["R"]["academia"]["x"] - X0, G["R"]["academia"]["z"] - X0))

    # Bastião da Névoa: platô alto e plano da Charneca (ou do Pinhal), com bastante espaço
    xs, zs = np.nonzero(np.isin(T.reg, [RID["charneca_uivante"], RID["pinhal_geada"]])[::8, ::8])
    xs, zs = xs * 8, zs * 8
    nota = []
    for x, z in zip(xs, zs):
        x, z = int(x), int(z)
        if x < 60 or z < 60 or x >= N - 60 or z >= N - 60:
            continue
        bloco = T.h[x - 40:x + 41:4, z - 40:z + 41:4].astype(float)
        nota.append((bloco.std() * 2.2 - bloco.mean(), x, z))
    nota.sort()
    for _, x, z in nota[:3000]:
        if min(math.hypot(x - a, z - b_) for a, b_ in longe) < 200 or not livre(x, z, 44):
            continue
        y = int(np.percentile(T.h[x - 36:x + 37, z - 36:z + 37], 60)) + 1
        nivelar(x, z, 38, y)
        o = Obra("Bastião da Névoa", x, z, y)
        bastiao_nevoa(o, rng)
        obras.append(o)
        usados.append((x, z, 44))
        print("Bastião da Névoa em", x + X0, y, z + X0)
        break
    else:
        print("AVISO: nenhum lugar livre para o Bastião da Névoa")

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
    col = np.where((Y > hh) & (Y <= MAR), np.uint16(AGUA), col)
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
        if o.nome == "Bastião da Névoa":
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


def icone(R):
    im = Image.open(os.path.join(PREV, "_ermeria_mapa.png")).convert("RGB")
    lado = min(im.size)
    im.crop((0, 0, lado, lado)).resize((450, 450)).save(os.path.join(PREV, "_ermeria_icone.jpg"), quality=88)


if __name__ == "__main__":
    main()
