// Rede de estradas e posições planejadas (cálculo puro, sem acesso ao mundo).
// Tudo aqui é determinístico: dado o ponto inicial do mundo, a rede é sempre a mesma.
import { DADOS } from "./dados.js";

export const CELULA = 288; // um vilarejo possível a cada 288 x 288 blocos
export const CHANCE_VILA = 0.6;
export const DIST_SPAWN_MIN = 90;
export const DIST_FORTALEZA = 650;
export const MEIO_VILA = 32; // meia largura da área ocupada por um vilarejo
export const MEIO_FORT = 24; // meia largura da área ocupada por uma fortaleza
export const MEIO_MONTANHA = 64; // a fortaleza do Lobo fica numa montanha bem maior

/** Meia largura da área de uma fortaleza (a do Lobo inclui a montanha). */
export function meioFortaleza(id) {
  return DADOS.escolas[id] && DADOS.escolas[id].fortaleza.montanha ? MEIO_MONTANHA : MEIO_FORT;
}
export const RAIO_PRACA = 5;

// No mundo de Ermeria pronto (continente cercado de mar) só há vilarejos dentro deste raio.
let LIMITE_VILAS = 0;
export function definirLimiteVilas(raio) {
  LIMITE_VILAS = raio;
  cacheValida.clear();
}
/** Este é o mundo de Ermeria montado bloco por bloco? */
export function mundoErmeria() {
  return LIMITE_VILAS > 0;
}

export function hash(a, b) {
  let h = (a * 374761393 + b * 668265263) ^ 0x5bd1e995;
  h = (h ^ (h >>> 13)) * 1274126177; // mesma fórmula das versões anteriores (mantém os vilarejos no lugar)
  return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
}

/** Centro do vilarejo candidato de uma célula da grade (ou undefined). */
export function candidato(cx, cz) {
  if (hash(cx, cz) > CHANCE_VILA) return undefined;
  const ox = Math.floor(hash(cx + 101, cz - 37) * (CELULA - 120)) + 60;
  const oz = Math.floor(hash(cx - 53, cz + 211) * (CELULA - 120)) + 60;
  return { x: cx * CELULA + ox, z: cz * CELULA + oz };
}

/** Centro planejado da fortaleza de uma escola: anel ao redor do início do mundo. */
export function posFortaleza(id, spawn) {
  const i = DADOS.ordemEscolas.indexOf(id);
  const ang = (i / DADOS.ordemEscolas.length) * Math.PI * 2 + 0.4;
  return { x: Math.round(spawn.x + Math.cos(ang) * DIST_FORTALEZA), z: Math.round(spawn.z + Math.sin(ang) * DIST_FORTALEZA) };
}

export const MEIO_ACADEMIA = 26;

/** Academia da Lua Violeta: entre as estradas do Lobo e do Gato, mais longe do início. */
export function posAcademia(spawn) {
  const ang = 0.4 + Math.PI / 8;
  return { x: Math.round(spawn.x + Math.cos(ang) * 1000), z: Math.round(spawn.z + Math.sin(ang) * 1000) };
}

export function entradaAcademia(a) {
  return { x: a.x, z: a.z - MEIO_ACADEMIA - 3 };
}

// ---------------------------------------------------------------------------
// Nações e capitais
// ---------------------------------------------------------------------------

export const DIST_CAPITAL = 1500;
export const MEIO_CIDADE = 46;

function anguloNacao(k) {
  return 0.4 + (3 * Math.PI) / 8 + (k * Math.PI) / 2;
}

/** Centro planejado da capital de uma nação. */
export function posCapital(id, spawn) {
  const k = DADOS.ordemNacoes.indexOf(id);
  const ang = anguloNacao(k);
  return { x: Math.round(spawn.x + Math.cos(ang) * DIST_CAPITAL), z: Math.round(spawn.z + Math.sin(ang) * DIST_CAPITAL) };
}

const cacheCapitais = new Map();
export function capitais(spawn) {
  const k = `${spawn.x},${spawn.z}`;
  let l = cacheCapitais.get(k);
  if (!l) {
    l = DADOS.ordemNacoes.map((id) => ({ id, ...posCapital(id, spawn) }));
    if (cacheCapitais.size > 8) cacheCapitais.clear();
    cacheCapitais.set(k, l);
  }
  return l;
}

/** Os quatro portões da capital (norte, sul, oeste, leste). */
export function portoesCapital(c) {
  const d = MEIO_CIDADE + 3;
  return [{ x: c.x, z: c.z - d }, { x: c.x, z: c.z + d }, { x: c.x - d, z: c.z }, { x: c.x + d, z: c.z }];
}

/** Portão da capital mais próximo de um ponto. */
export function entradaCapital(c, de) {
  let melhor = portoesCapital(c)[0], md = Infinity;
  for (const p of portoesCapital(c)) {
    const d = Math.hypot(p.x - de.x, p.z - de.z);
    if (d < md) {
      md = d;
      melhor = p;
    }
  }
  return melhor;
}

/** Nação a que pertence um ponto do mapa (cada uma ocupa um quarto do mundo). */
export function nacaoDe(x, z, spawn) {
  const dx = x - spawn.x, dz = z - spawn.z;
  if (Math.hypot(dx, dz) < 200) return undefined; // terras livres ao redor da Encruzilhada
  const a = Math.atan2(dz, dx);
  let melhor, md = Infinity;
  DADOS.ordemNacoes.forEach((id, k) => {
    let d = Math.abs(a - anguloNacao(k)) % (2 * Math.PI);
    if (d > Math.PI) d = 2 * Math.PI - d;
    if (d < md) {
      md = d;
      melhor = id;
    }
  });
  return melhor;
}

/**
 * Região (bioma do mod) de um ponto: cada nação tem as suas paisagens.
 * Devolve a chave de DADOS.vilas (campo, floresta, gelo, deserto, pantano, costa).
 */
export function regiaoDe(x, z, spawn) {
  const n = nacaoDe(x, z, spawn);
  const ruido = hash(Math.floor(x / 96), Math.floor(z / 96));
  if (!n) return "campo";
  if (n === "valmora") return "gelo";
  if (n === "solcardia") return "deserto";
  if (n === "brumaria") return ruido < 0.35 ? "costa" : "pantano";
  return ruido < 0.6 ? "floresta" : "campo";
}

// ---------------------------------------------------------------------------
// Reinos além do véu (áreas isoladas muito distantes)
// ---------------------------------------------------------------------------

export const MEIO_REINO = 40;

export function posReino(id, spawn) {
  const [dx, dz] = DADOS.reinos[id].deslocamento;
  return { x: Math.round(spawn.x + dx), z: Math.round(spawn.z + dz) };
}

/** Id do reino em que o ponto está (ou undefined). */
export function reinoEm(x, z, spawn, margem = MEIO_REINO + 4) {
  for (const id in DADOS.reinos) {
    const r = posReino(id, spawn);
    if (Math.abs(x - r.x) <= margem && Math.abs(z - r.z) <= margem) return id;
  }
  return undefined;
}

const cacheFortalezas = new Map();
export function fortalezas(spawn) {
  const k = `${spawn.x},${spawn.z}`;
  let l = cacheFortalezas.get(k);
  if (!l) {
    l = DADOS.ordemEscolas.map((id) => ({ id, ...posFortaleza(id, spawn) }));
    if (cacheFortalezas.size > 8) cacheFortalezas.clear();
    cacheFortalezas.set(k, l);
  }
  return l;
}

/** Entrada da fortaleza: diante do portão (lado -z). Passe { x, z, id }. */
export function entradaFortaleza(f) {
  return { x: f.x, z: f.z - (f.id ? meioFortaleza(f.id) : MEIO_FORT) - 3 };
}

/** Entrada do vilarejo: canto nordeste, onde começa o caminho até a praça. */
export function entradaVila(c) {
  return { x: c.x + MEIO_VILA + 2, z: c.z - MEIO_VILA - 2 };
}

function pertoDeAlgumaFortaleza(loc, spawn, margem) {
  if (reinoEm(loc.x, loc.z, spawn, 500)) return true;
  if (capitais(spawn).some((c) => Math.abs(c.x - loc.x) < MEIO_CIDADE + MEIO_VILA + 14 && Math.abs(c.z - loc.z) < MEIO_CIDADE + MEIO_VILA + 14)) return true;
  const ac = posAcademia(spawn);
  if (Math.abs(ac.x - loc.x) < margem + 15 && Math.abs(ac.z - loc.z) < margem + 15) return true;
  return fortalezas(spawn).some((f) => {
    const m = margem + meioFortaleza(f.id) - MEIO_FORT;
    return Math.abs(f.x - loc.x) < m && Math.abs(f.z - loc.z) < m;
  });
}

const cacheValida = new Map();
/** Vilarejo que de fato pode ser construído naquela célula (ou undefined). */
export function vilaValida(cx, cz, spawn) {
  const k = `${cx},${cz},${spawn.x},${spawn.z}`;
  if (cacheValida.has(k)) return cacheValida.get(k);
  let c = candidato(cx, cz);
  if (c && LIMITE_VILAS && Math.hypot(c.x - spawn.x, c.z - spawn.z) > LIMITE_VILAS) c = undefined;
  if (c && (Math.hypot(c.x - spawn.x, c.z - spawn.z) < DIST_SPAWN_MIN || pertoDeAlgumaFortaleza(c, spawn, MEIO_FORT + MEIO_VILA + 14))) c = undefined;
  if (cacheValida.size > 5000) cacheValida.clear();
  cacheValida.set(k, c);
  return c;
}

export function celulaDe(x, z) {
  return { cx: Math.floor(x / CELULA), cz: Math.floor(z / CELULA) };
}

// ---------------------------------------------------------------------------
// Traçado
// ---------------------------------------------------------------------------

function cruzaQuadrado(a, b, q) {
  const n = Math.ceil(Math.hypot(b.x - a.x, b.z - a.z));
  for (let i = 0; i <= n; i++) {
    const t = n ? i / n : 0;
    const x = a.x + (b.x - a.x) * t, z = a.z + (b.z - a.z) * t;
    if (Math.abs(x - q.x) <= q.h + 1 && Math.abs(z - q.z) <= q.h + 1) return true;
  }
  return false;
}

function cantos(q) {
  const d = q.h + 7;
  return [{ x: q.x - d, z: q.z - d }, { x: q.x + d, z: q.z - d }, { x: q.x - d, z: q.z + d }, { x: q.x + d, z: q.z + d }];
}

function comprimento(pts) {
  let s = 0;
  for (let i = 1; i < pts.length; i++) s += Math.hypot(pts[i].x - pts[i - 1].x, pts[i].z - pts[i - 1].z);
  return s;
}

/** Caminho de a até b que contorna as áreas qa e qb (fortalezas/vilarejos) pelas quinas. */
export function rota(a, b, qa, qb) {
  const opA = [null, ...(qa ? cantos(qa) : [])];
  const opB = [null, ...(qb ? cantos(qb) : [])];
  const qs = [qa, qb].filter(Boolean);
  let melhor = [a, b], ml = Infinity;
  for (const wa of opA) {
    for (const wb of opB) {
      const pts = [a, wa, wb, b].filter(Boolean);
      let ok = true;
      for (let i = 1; i < pts.length && ok; i++) for (const q of qs) if (cruzaQuadrado(pts[i - 1], pts[i], q)) ok = false;
      if (!ok) continue;
      const l = comprimento(pts);
      if (l < ml) {
        ml = l;
        melhor = pts;
      }
    }
  }
  return melhor;
}

/** Todas as ligações (polilinhas) relevantes para quem está na célula (cx, cz). */
export function ligacoesPerto(cx, cz, spawn) {
  /** @type {{chave:string, pts:{x:number,z:number}[]}[]} */
  const out = [];
  const vistas = new Set();
  const add = (pts) => {
    const a = pts[0], b = pts[pts.length - 1];
    const chave = `${Math.round(a.x)},${Math.round(a.z)}>${Math.round(b.x)},${Math.round(b.z)}`;
    if (vistas.has(chave)) return;
    vistas.add(chave);
    out.push({ chave, pts });
  };
  const qV = (c) => ({ x: c.x, z: c.z, h: MEIO_VILA });
  const qF = (f) => ({ x: f.x, z: f.z, h: meioFortaleza(f.id) });

  // estradas reais: do início do mundo até o portão de cada fortaleza
  for (const f of fortalezas(spawn)) {
    const dx = f.x - spawn.x, dz = f.z - spawn.z, d = Math.hypot(dx, dz) || 1;
    const saida = { x: spawn.x + (dx / d) * (RAIO_PRACA + 1), z: spawn.z + (dz / d) * (RAIO_PRACA + 1) };
    add(rota(saida, entradaFortaleza(f), null, qF(f)));
    // cada fortaleza liga-se ao vilarejo mais próximo
    const v = maisProximas(entradaFortaleza(f), spawn, 1)[0];
    if (v) add(rota(entradaFortaleza(f), entradaVila(v), qF(f), qV(v)));
  }
  // Academia: estrada desde o início do mundo e ligação ao vilarejo mais próximo
  {
    const ac = posAcademia(spawn), qA = { x: ac.x, z: ac.z, h: MEIO_ACADEMIA };
    const dx = ac.x - spawn.x, dz = ac.z - spawn.z, d = Math.hypot(dx, dz) || 1;
    add(rota({ x: spawn.x + (dx / d) * (RAIO_PRACA + 1), z: spawn.z + (dz / d) * (RAIO_PRACA + 1) }, entradaAcademia(ac), null, qA));
    const v = maisProximas(entradaAcademia(ac), spawn, 1)[0];
    if (v) add(rota(entradaAcademia(ac), entradaVila(v), qA, qV(v)));
  }
  // capitais: estrada real desde o início do mundo, até a fortaleza mais próxima e aos 2 vilarejos mais próximos
  for (const c of capitais(spawn)) {
    const qC = { x: c.x, z: c.z, h: MEIO_CIDADE };
    const dx = c.x - spawn.x, dz = c.z - spawn.z, d = Math.hypot(dx, dz) || 1;
    const saida = { x: spawn.x + (dx / d) * (RAIO_PRACA + 1), z: spawn.z + (dz / d) * (RAIO_PRACA + 1) };
    add(rota(saida, entradaCapital(c, saida), null, qC));
    let fm, fd = Infinity;
    for (const f of fortalezas(spawn)) {
      const dd = Math.hypot(f.x - c.x, f.z - c.z);
      if (dd < fd) {
        fd = dd;
        fm = f;
      }
    }
    if (fm) {
      const ef = entradaFortaleza(fm);
      add(rota(entradaCapital(c, ef), ef, qC, qF(fm)));
    }
    for (const v of maisProximas(c, spawn, 2)) {
      const ev = entradaVila(v);
      add(rota(entradaCapital(c, ev), ev, qC, qV(v)));
    }
  }
  // o início do mundo liga-se aos 2 vilarejos mais próximos
  for (const v of maisProximas(spawn, spawn, 2)) {
    const dx = v.x - spawn.x, dz = v.z - spawn.z, d = Math.hypot(dx, dz) || 1;
    add(rota({ x: spawn.x + (dx / d) * (RAIO_PRACA + 1), z: spawn.z + (dz / d) * (RAIO_PRACA + 1) }, entradaVila(v), null, qV(v)));
  }
  // grade de vilarejos: cada um se liga ao vizinho a leste e ao vizinho ao sul
  for (let i = cx - 2; i <= cx + 2; i++) {
    for (let j = cz - 2; j <= cz + 2; j++) {
      const v = vilaValida(i, j, spawn);
      if (!v) continue;
      for (const [di, dj] of [[1, 0], [2, 0], [0, 1], [0, 2]]) {
        if ((di === 2 && vilaValida(i + 1, j, spawn)) || (dj === 2 && vilaValida(i, j + 1, spawn))) continue;
        const w = vilaValida(i + di, j + dj, spawn);
        if (w) add(rota(entradaVila(v), entradaVila(w), qV(v), qV(w)));
      }
    }
  }
  return out;
}

function maisProximas(loc, spawn, n) {
  const { cx, cz } = celulaDe(loc.x, loc.z);
  const vs = [];
  for (let i = cx - 2; i <= cx + 2; i++) for (let j = cz - 2; j <= cz + 2; j++) {
    const v = vilaValida(i, j, spawn);
    if (v) vs.push({ ...v, d: Math.hypot(v.x - loc.x, v.z - loc.z) });
  }
  return vs.sort((a, b) => a.d - b.d).slice(0, n);
}

/** Está dentro de uma área reservada (fortaleza, vilarejo ou praça inicial)? */
export function areaReservada(x, z, spawn) {
  if (Math.abs(x - spawn.x) <= RAIO_PRACA && Math.abs(z - spawn.z) <= RAIO_PRACA) return true;
  for (const f of fortalezas(spawn)) {
    const m = meioFortaleza(f.id) + 1;
    if (Math.abs(x - f.x) <= m && Math.abs(z - f.z) <= m) return true;
  }
  const ac = posAcademia(spawn);
  if (Math.abs(x - ac.x) <= MEIO_ACADEMIA && Math.abs(z - ac.z) <= MEIO_ACADEMIA) return true;
  for (const c of capitais(spawn)) if (Math.abs(x - c.x) <= MEIO_CIDADE && Math.abs(z - c.z) <= MEIO_CIDADE) return true;
  const { cx, cz } = celulaDe(x, z);
  for (let i = cx - 1; i <= cx + 1; i++) for (let j = cz - 1; j <= cz + 1; j++) {
    const v = vilaValida(i, j, spawn);
    if (v && Math.abs(x - v.x) <= MEIO_VILA && Math.abs(z - v.z) <= MEIO_VILA) return true;
  }
  return false;
}

/**
 * Converte uma polilinha em colunas de estrada (largura 3) e postes com lanterna.
 * Devolve um Map: "chunkX,chunkZ" -> lista de [x, z, tipo] (tipo "r" = estrada, "p" = poste).
 */
export function rasterizar(pts, spawn) {
  const g = rasterizarAos(pts, spawn);
  let r = g.next();
  while (!r.done) r = g.next();
  return r.value;
}

/** Igual a rasterizar, mas como gerador: entrega o controle de tempos em tempos (para system.runJob). */
export function* rasterizarAos(pts, spawn) {
  /** @type {Map<string, Map<number, [number, number, string]>>} */
  const porChunk = new Map();
  /** @type {Map<number, boolean>} colunas já testadas contra as áreas reservadas */
  const reservado = new Map();
  const por = (x, z, t) => {
    const k = (x + 1048576) * 2097152 + (z + 1048576);
    let res = reservado.get(k);
    if (res === undefined) {
      res = areaReservada(x, z, spawn);
      reservado.set(k, res);
    }
    if (res) return;
    const ck = `${Math.floor(x / 16)},${Math.floor(z / 16)}`;
    let m = porChunk.get(ck);
    if (!m) porChunk.set(ck, (m = new Map()));
    const atual = m.get(k);
    if (atual && atual[2] === "r") return;
    m.set(k, [x, z, t]);
  };
  let sTotal = 0;
  let lado = 1;
  for (let i = 1; i < pts.length; i++) {
    const a = pts[i - 1], b = pts[i];
    const L = Math.hypot(b.x - a.x, b.z - a.z);
    if (L < 0.01) continue;
    const ux = (b.x - a.x) / L, uz = (b.z - a.z) / L;
    const nx = -uz, nz = ux;
    // curvas naturais: duas ondas com fases sorteadas pela posição (pontas presas)
    const h1 = hash(Math.round(a.x), Math.round(b.z)), h2 = hash(Math.round(b.x), Math.round(a.z));
    const amp1 = L > 60 ? Math.min(40, L / 8) : 0;
    const amp2 = L > 60 ? Math.min(5, L / 60) : 0;
    const lam1 = 220 + h1 * 160, lam2 = 95 + h2 * 50;
    const f1 = h1 * Math.PI * 2, f2 = h2 * Math.PI * 2;
    const ponto = (s) => {
      const env = Math.max(0, Math.min(1, s / 55, (L - s) / 55));
      const suave = env * env * (3 - 2 * env);
      const off = suave * (amp1 * Math.sin((2 * Math.PI * s) / lam1 + f1) + amp2 * Math.sin((2 * Math.PI * s) / lam2 + f2));
      return [a.x + ux * s + nx * off, a.z + uz * s + nz * off];
    };
    let passos = 0;
    for (let s = 0; s <= L; s += 0.6) {
      if (++passos % 40 === 0) yield;
      const [px, pz] = ponto(s);
      const [qx, qz] = ponto(Math.min(L, s + 0.3)), [rx, rz] = ponto(Math.max(0, s - 0.3));
      const tl = Math.hypot(qx - rx, qz - rz) || 1;
      const cnx = -(qz - rz) / tl, cnz = (qx - rx) / tl;
      for (const w of [-1.2, -0.6, 0, 0.6, 1.2]) por(Math.floor(px + cnx * w), Math.floor(pz + cnz * w), "r");
      const sg = sTotal + s;
      if (Math.floor(sg / 30) !== Math.floor((sg - 0.6) / 30) && sg > 10) {
        lado = -lado;
        por(Math.floor(px + cnx * 2.7 * lado), Math.floor(pz + cnz * 2.7 * lado), "p");
      }
    }
    sTotal += L;
  }
  /** @type {Map<string, [number, number, string][]>} */
  const out = new Map();
  for (const [k, m] of porChunk) out.set(k, [...m.values()]);
  return out;
}
