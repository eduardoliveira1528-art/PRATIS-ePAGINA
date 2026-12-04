// Construção procedural: fortalezas das escolas e vilarejos temáticos
import { BlockPermutation, BlockVolume } from "@minecraft/server";

const cache = new Map();

/** Resolve o primeiro bloco válido da lista (nomes mudam entre versões do jogo). */
export function perm(lista) {
  const ids = Array.isArray(lista) ? lista : [lista];
  const chave = ids.join("|");
  if (cache.has(chave)) return cache.get(chave);
  let p;
  for (const id of [...ids, "minecraft:cobblestone"]) {
    try {
      p = BlockPermutation.resolve(id);
      break;
    } catch (e) {
      /* tenta o próximo nome */
    }
  }
  cache.set(chave, p);
  return p;
}

export const AR = () => perm(["minecraft:air"]);

/** Gerador pseudoaleatório determinístico */
export function rngDe(semente) {
  let s = (Math.abs(Math.floor(semente)) % 2147483646) + 1;
  return () => {
    s = (s * 16807) % 2147483647;
    return (s - 1) / 2147483646;
  };
}

export class Obra {
  /** @param {import("@minecraft/server").Dimension} dim */
  constructor(dim, origem) {
    this.dim = dim;
    this.o = origem;
  }
  abs(x, y, z) {
    return { x: this.o.x + x, y: this.o.y + y, z: this.o.z + z };
  }
  caixa(x1, y1, z1, x2, y2, z2, b) {
    if (!b) return;
    try {
      this.dim.fillBlocks(new BlockVolume(this.abs(x1, y1, z1), this.abs(x2, y2, z2)), b, { ignoreChunkBoundErrors: true });
    } catch (e) {
      // volume fora do mundo ou grande demais: preenche aos poucos
      for (let y = Math.min(y1, y2); y <= Math.max(y1, y2); y++) {
        try {
          this.dim.fillBlocks(new BlockVolume(this.abs(x1, y, z1), this.abs(x2, y, z2)), b, { ignoreChunkBoundErrors: true });
        } catch (err) {
          /* ignora */
        }
      }
    }
  }
  oca(x1, y1, z1, x2, y2, z2, b) {
    this.caixa(x1, y1, z1, x2, y2, z1, b);
    this.caixa(x1, y1, z2, x2, y2, z2, b);
    this.caixa(x1, y1, z1, x1, y2, z2, b);
    this.caixa(x2, y1, z1, x2, y2, z2, b);
  }
  bloco(x, y, z, b) {
    if (!b) return;
    try {
      this.dim.getBlock(this.abs(x, y, z))?.setPermutation(b);
    } catch (e) {
      /* fora do mundo */
    }
  }
  tipo(x, y, z) {
    try {
      return this.dim.getBlock(this.abs(x, y, z))?.typeId ?? "";
    } catch (e) {
      return "";
    }
  }
  inventario(x, y, z) {
    try {
      const b = this.dim.getBlock(this.abs(x, y, z));
      /** @type {import("@minecraft/server").BlockInventoryComponent} */
      const inv = /** @type {any} */ (b?.getComponent("minecraft:inventory"));
      return inv?.container;
    } catch (e) {
      return undefined;
    }
  }
}

const IGNORAR_SOLO = ["leaves", "log", "wood", "vine", "grass", "fern", "flower", "bush", "snow_layer", "mushroom", "sapling",
  "tall", "dandelion", "poppy", "kelp", "seagrass", "lily", "bamboo", "sugar_cane", "air", "cactus", "dead"];

/** Encontra o chão "de verdade" (ignorando árvores e plantas). */
export function chao(dim, x, z) {
  let topo;
  try {
    topo = dim.getTopmostBlock({ x, z });
  } catch (e) {
    return undefined;
  }
  if (!topo) return undefined;
  let y = topo.location.y;
  for (let i = 0; i < 40; i++) {
    const b = dim.getBlock({ x, y, z });
    if (!b) return undefined;
    const id = b.typeId;
    if (!IGNORAR_SOLO.some((k) => id.includes(k)) || id === "minecraft:grass_block" || id === "minecraft:grass") {
      if (!id.includes("leaves") && !id.includes("log")) return { y, id };
    }
    y--;
  }
  return { y, id: "minecraft:stone" };
}

export function carregado(dim, centro, raio) {
  try {
    for (const [dx, dz] of [[-raio, -raio], [raio, -raio], [-raio, raio], [raio, raio], [0, 0]]) {
      if (!dim.getBlock({ x: centro.x + dx, y: 0, z: centro.z + dz })) return false;
    }
    return true;
  } catch (e) {
    return false;
  }
}

// ---------------------------------------------------------------------------
// Fortaleza
// ---------------------------------------------------------------------------

/**
 * Constrói a fortaleza de uma escola (gerador para system.runJob).
 * @param {Obra} o
 */
export function* gerarFortaleza(o, esc) {
  const f = esc.fortaleza;
  const P = {};
  for (const k of ["parede", "detalhe", "piso", "madeira", "tronco", "telhado", "luz", "vidro", "cerca"]) P[k] = perm(f[k]);
  const ar = AR();
  const la = perm([`minecraft:${esc.la}_wool`, "minecraft:wool"]);
  const tapete = perm([`minecraft:${esc.la}_carpet`, "minecraft:carpet"]);
  const extra = f.extra && f.extra.length ? perm(f.extra) : undefined;
  const rnd = rngDe(esc.id.length * 7919 + 13);
  const R = 23, H = 8;

  // fundação e limpeza
  for (let y = -10; y <= -1; y++) {
    o.caixa(-R, y, -R, R, y, R, y === -1 ? P.piso : P.parede);
    yield;
  }
  for (let y = 0; y <= 36; y++) {
    o.caixa(-R, y, -R, R, y, R, ar);
    yield;
  }

  // muralha
  o.caixa(-20, 0, -20, 20, H, -19, P.parede);
  o.caixa(-20, 0, 19, 20, H, 20, P.parede);
  o.caixa(-20, 0, -20, -19, H, 20, P.parede);
  o.caixa(19, 0, -20, 20, H, 20, P.parede);
  yield;
  for (const y of [0, 4]) {
    o.oca(-20, y, -20, 20, y, 20, P.detalhe);
  }
  for (let i = -20; i <= 20; i += 2) {
    o.bloco(i, H + 1, -20, P.parede);
    o.bloco(i, H + 1, 20, P.parede);
    o.bloco(-20, H + 1, i, P.parede);
    o.bloco(20, H + 1, i, P.parede);
  }
  for (let i = -16; i <= 16; i += 8) {
    o.bloco(i, H + 1, -19, P.luz);
    o.bloco(i, H + 1, 19, P.luz);
    o.bloco(-19, H + 1, i, P.luz);
    o.bloco(19, H + 1, i, P.luz);
  }
  // desgaste das pedras (visual sombrio)
  for (let k = 0; k < 260; k++) {
    const lado = Math.floor(rnd() * 4);
    const t = Math.floor(rnd() * 41) - 20;
    const y = Math.floor(rnd() * (H + 1));
    const [x, z] = [[t, -20], [t, 20], [-20, t], [20, t]][lado];
    o.bloco(x, y, z, P.detalhe);
  }
  yield;

  // portão
  o.caixa(-4, 0, -22, 4, H + 4, -17, P.parede);
  o.caixa(-2, 0, -22, 2, 4, -17, ar);
  o.caixa(-2, 5, -22, 2, 5, -22, P.detalhe);
  o.caixa(-2, 4, -22, 2, 4, -22, perm(["minecraft:iron_bars"]));
  for (let x = -4; x <= 4; x += 2) {
    o.bloco(x, H + 5, -22, P.parede);
    o.bloco(x, H + 5, -17, P.parede);
  }
  o.bloco(-4, H + 5, -20, P.luz);
  o.bloco(4, H + 5, -20, P.luz);
  for (let y = 1; y <= 3; y++) {
    o.bloco(-3, y, -23, perm(["minecraft:chain"]));
    o.bloco(3, y, -23, perm(["minecraft:chain"]));
  }
  o.bloco(-3, 0, -23, P.luz);
  o.bloco(3, 0, -23, P.luz);
  // brasão da escola acima do portão
  esc.sigilo.forEach((linha, j) => {
    for (let i = 0; i < 5; i++) if (linha[i] === "X") o.bloco(i - 2, H + 3 - j, -22, la);
  });
  yield;

  // torres
  for (const sx of [-1, 1]) {
    for (const sz of [-1, 1]) {
      const cx = sx * 19, cz = sz * 19;
      o.caixa(cx - 3, 0, cz - 3, cx + 3, H + 5, cz + 3, P.parede);
      o.caixa(cx - 2, 0, cz - 2, cx + 2, H + 4, cz + 2, ar);
      o.caixa(cx - 2, 5, cz - 2, cx + 2, 5, cz + 2, P.madeira);
      o.bloco(cx, 5, cz, ar);
      o.caixa(cx - 3 * sx, 0, cz - 2 * sz, cx - 3 * sx, 2, cz - 2 * sz, ar);
      for (const y of [3, 8]) {
        o.bloco(cx + 3 * sx, y, cz, P.vidro);
        o.bloco(cx, y, cz + 3 * sz, P.vidro);
      }
      for (let i = -3; i <= 3; i += 2) {
        o.bloco(cx + i, H + 6, cz - 3, P.parede);
        o.bloco(cx + i, H + 6, cz + 3, P.parede);
        o.bloco(cx - 3, H + 6, cz + i, P.parede);
        o.bloco(cx + 3, H + 6, cz + i, P.parede);
      }
      // telhado pontiagudo
      o.caixa(cx - 2, H + 6, cz - 2, cx + 2, H + 6, cz + 2, P.telhado);
      o.caixa(cx - 1, H + 7, cz - 1, cx + 1, H + 8, cz + 1, P.telhado);
      o.caixa(cx, H + 9, cz, cx, H + 11, cz, P.telhado);
      o.bloco(cx, H + 12, cz, P.luz);
      o.bloco(cx, 0, cz, P.luz);
      o.bloco(cx - 2, H + 4, cz - 2, perm(["minecraft:web"]));
      o.bloco(cx + 2, H + 4, cz + 2, perm(["minecraft:web"]));
      yield;
    }
  }

  // salão principal
  o.caixa(-10, 0, 4, 10, 10, 17, P.parede);
  o.caixa(-9, 0, 5, 9, 9, 16, ar);
  o.caixa(-9, -1, 5, 9, -1, 16, P.madeira);
  for (const x of [-9, 9]) {
    for (const z of [5, 10, 16]) o.caixa(x, 0, z, x, 9, z, P.tronco);
    for (const z of [7, 13]) o.caixa(x + (x < 0 ? -1 : 1), 3, z, x + (x < 0 ? -1 : 1), 5, z + 1, P.vidro);
  }
  o.caixa(-1, 0, 4, 1, 3, 4, ar);
  o.caixa(-2, 4, 4, 2, 4, 4, P.detalhe);
  o.bloco(-2, 2, 3, P.luz);
  o.bloco(2, 2, 3, P.luz);
  o.caixa(-2, 1, 3, -2, 1, 3, P.cerca);
  o.caixa(2, 1, 3, 2, 1, 3, P.cerca);
  for (let k = 0; k < 12; k++) {
    const x1 = -11 + k, x2 = 11 - k, z1 = 3 + k, z2 = 18 - k;
    if (x1 > x2 || z1 > z2) break;
    o.caixa(x1, 11 + k, z1, x2, 11 + k, z2, P.telhado);
  }
  yield;
  // interior
  o.caixa(-1, 0, 5, 1, 0, 14, tapete);
  esc.sigilo.forEach((linha, j) => {
    for (let i = 0; i < 5; i++) o.bloco(i - 2, 7 - j, 17, linha[i] === "X" ? la : P.detalhe);
  });
  o.caixa(-8, 0, 16, -3, 2, 16, perm(["minecraft:bookshelf"]));
  o.caixa(3, 0, 16, 8, 2, 16, perm(["minecraft:bookshelf"]));
  o.bloco(0, 0, 15, P.tronco);
  o.bloco(8, 0, 6, perm(["minecraft:cauldron"]));
  o.bloco(8, 0, 7, perm(["sp:bancada_alquimia", "minecraft:crafting_table"]));
  o.bloco(8, 0, 8, perm(["minecraft:brewing_stand"]));
  o.bloco(-8, 0, 6, perm(["minecraft:smithing_table", "minecraft:crafting_table"]));
  o.bloco(-8, 0, 7, perm(["minecraft:anvil"]));
  o.bloco(-8, 0, 8, perm(["minecraft:crafting_table"]));
  o.bloco(-8, 0, 12, perm(["minecraft:chest"]));
  o.bloco(8, 0, 12, perm(["minecraft:chest"]));
  o.bloco(-8, 0, 13, perm(["minecraft:barrel"]));
  o.bloco(8, 0, 13, perm(["sp:quadro_avisos", "minecraft:bookshelf"]));
  for (const [x, z] of [[-6, 6], [6, 6], [-6, 15], [6, 15], [-4, 10], [4, 10]]) o.bloco(x, 0, z, P.luz);
  // mesa comprida
  o.caixa(-6, 0, 9, -4, 0, 11, P.madeira);
  o.caixa(4, 0, 9, 6, 0, 11, P.madeira);
  yield;

  // pátio: caminho, treino, poço e fogueira
  o.caixa(-1, -1, -18, 1, -1, 4, P.detalhe);
  const cerca = P.cerca, feno = perm(["minecraft:hay_block"]), abobora = perm(["minecraft:carved_pumpkin", "minecraft:pumpkin"]);
  for (const [x, z] of [[-15, -14], [-11, -14], [-15, -10]]) {
    o.bloco(x, 0, z, cerca);
    o.bloco(x, 1, z, feno);
    o.bloco(x, 2, z, abobora);
  }
  for (let i = 0; i < 7; i++) {
    const x = -16 + i * 2, z = -5 + (i % 2) * 2;
    o.caixa(x, 0, z, x, i % 3, z, P.tronco);
  }
  if (f.agua) {
    o.caixa(6, -1, -16, 16, -1, -6, P.detalhe);
    o.caixa(7, -1, -15, 15, -1, -7, perm(["minecraft:water"]));
    o.bloco(11, 0, -11, perm(["minecraft:lily_pad", "minecraft:waterlily"]));
  } else {
    o.caixa(10, -1, -14, 14, -1, -10, P.parede);
    o.caixa(11, -1, -13, 13, -1, -11, perm(["minecraft:water"]));
    o.oca(10, 0, -14, 14, 0, -10, P.parede);
    for (const [x, z] of [[10, -14], [14, -14], [10, -10], [14, -10]]) o.caixa(x, 1, z, x, 2, z, cerca);
    o.caixa(10, 3, -14, 14, 3, -10, P.madeira);
    o.bloco(12, 2, -12, P.luz);
  }
  o.bloco(14, 0, 8, perm(["minecraft:campfire"]));
  for (const [x, z] of [[12, 8], [16, 8], [14, 6], [14, 10]]) o.bloco(x, 0, z, P.tronco);
  for (const z of [-14, -8, -2]) {
    for (const x of [-3, 3]) {
      o.bloco(x, 0, z, cerca);
      o.bloco(x, 1, z, P.luz);
    }
  }
  if (extra) {
    for (let k = 0; k < 70; k++) {
      const x = Math.floor(rnd() * 36) - 18, z = Math.floor(rnd() * 36) - 18;
      if (o.tipo(x, 0, z) === "minecraft:air") o.bloco(x, 0, z, extra);
    }
  }
  yield;
}

export const FORTALEZA_SPAWN = { x: 0, y: 0, z: 9 };
export const FORTALEZA_NPCS = {
  mestre: { x: 0, y: 0, z: 13 },
  bruxos: [{ x: -12, y: 0, z: -12 }, { x: 12, y: 0, z: -4 }, { x: -6, y: 0, z: -1 }, { x: 6, y: 0, z: 1 }],
  baus: [{ x: -8, y: 0, z: 12 }, { x: 8, y: 0, z: 12 }],
};

// ---------------------------------------------------------------------------
// Vilarejos
// ---------------------------------------------------------------------------

/** Descobre o tipo de vilarejo pelo terreno ao redor. */
export function temaDoTerreno(dim, c) {
  const cont = { areia: 0, neve: 0, agua: 0, lama: 0, grama: 0, arvore: 0 };
  for (let dx = -16; dx <= 16; dx += 8) {
    for (let dz = -16; dz <= 16; dz += 8) {
      let topo;
      try {
        topo = dim.getTopmostBlock({ x: c.x + dx, z: c.z + dz });
      } catch (e) {
        continue;
      }
      if (!topo) continue;
      const id = topo.typeId;
      if (id.includes("leaves") || id.includes("log")) cont.arvore++;
      const g = chao(dim, c.x + dx, c.z + dz);
      const gid = g ? g.id : id;
      if (gid.includes("sand")) cont.areia++;
      else if (gid.includes("snow") || gid.includes("ice")) cont.neve++;
      else if (gid.includes("water")) cont.agua++;
      else if (gid.includes("mud") || gid.includes("mangrove") || gid.includes("clay")) cont.lama++;
      else cont.grama++;
      if (id.includes("snow")) cont.neve++;
      if (id.includes("lily") || id.includes("vine")) cont.lama++;
    }
  }
  if (cont.agua >= 18) return undefined; // oceano: sem vilarejo
  if (cont.neve >= 6) return "gelo";
  if (cont.lama >= 4 || (cont.agua >= 5 && cont.arvore >= 3)) return "pantano";
  if (cont.areia >= 8 && cont.agua >= 3) return "costa";
  if (cont.areia >= 8) return "deserto";
  if (cont.agua >= 5) return "costa";
  if (cont.arvore >= 9) return "floresta";
  return "campo";
}

/** @param {Obra} o */
function* casa(o, x0, z0, yBase, v, rnd, porta, grande) {
  const madeira = perm(v.madeira), tronco = perm(v.tronco), telhado = perm(v.telhado);
  const ar = AR();
  const w = grande ? 6 : 4, d = grande ? 5 : 4, h = 4;
  const y0 = yBase + (v.palafita ? 3 : 0);
  // limpar e fundação
  o.caixa(x0 - w - 1, y0, z0 - d - 1, x0 + w + 1, y0 + h + 6, z0 + d + 1, ar);
  if (v.palafita) {
    for (const [sx, sz] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
      o.caixa(x0 + sx * w, yBase - 4, z0 + sz * d, x0 + sx * w, y0 - 1, z0 + sz * d, tronco);
    }
  } else {
    o.caixa(x0 - w, yBase - 4, z0 - d, x0 + w, yBase - 1, z0 + d, perm(v.chao));
  }
  o.caixa(x0 - w, y0 - 1, z0 - d, x0 + w, y0 - 1, z0 + d, madeira);
  o.oca(x0 - w, y0, z0 - d, x0 + w, y0 + h - 1, z0 + d, madeira);
  for (const [sx, sz] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) o.caixa(x0 + sx * w, y0, z0 + sz * d, x0 + sx * w, y0 + h - 1, z0 + sz * d, tronco);
  yield;
  // janelas
  const vidro = perm(["minecraft:glass_pane", "minecraft:glass"]);
  o.bloco(x0 - w, y0 + 1, z0, vidro);
  o.bloco(x0 + w, y0 + 1, z0, vidro);
  o.bloco(x0, y0 + 1, z0 + (porta.z < 0 ? d : -d), vidro);
  // porta voltada para a praça
  const px = porta.x !== 0 ? x0 + porta.x * w : x0;
  const pz = porta.z !== 0 ? z0 + porta.z * d : z0;
  o.caixa(px, y0, pz, px, y0 + 1, pz, ar);
  if (v.palafita) {
    const fx = porta.x, fz = porta.z;
    for (let k = 1; k <= 3; k++) o.bloco(px + fx * k, y0 - k, pz + fz * k, madeira);
    for (let k = 1; k <= 3; k++) o.caixa(px + fx * k, y0 - k + 1, pz + fz * k, px + fx * k, y0 + 1, pz + fz * k, ar);
  }
  // telhado em degraus
  for (let k = 0; k <= Math.max(w, d) + 1; k++) {
    const x1 = x0 - w - 1 + k, x2 = x0 + w + 1 - k;
    if (x1 > x2) break;
    o.caixa(x1, y0 + h + k, z0 - d - 1, x2, y0 + h + k, z0 + d + 1, telhado);
  }
  // interior
  o.bloco(x0 - w + 1, y0, z0 - d + 1, perm(["minecraft:crafting_table"]));
  o.bloco(x0 + w - 1, y0, z0 - d + 1, perm(["minecraft:barrel", "minecraft:chest"]));
  o.bloco(x0, y0 + h - 1, z0, perm(["minecraft:lantern"]));
  if (grande) {
    o.caixa(x0 - 2, y0, z0 + 1, x0 + 2, y0, z0 + 1, madeira);
    o.bloco(x0 + w - 1, y0, z0 + d - 1, perm(["minecraft:barrel"]));
  }
  if (rnd() < 0.5) o.bloco(x0 - w + 1, y0, z0 + d - 1, perm(["minecraft:composter", "minecraft:cauldron"]));
  yield;
  return y0;
}

/**
 * Gera um vilarejo; devolve as posições (relativas) onde os moradores devem surgir.
 * @param {Obra} o
 */
export function* gerarVila(o, tipo, v, semente, saida) {
  const rnd = rngDe(semente);
  const chaoP = perm(v.chao);
  const ar = AR();
  // praça
  o.caixa(-5, 0, -5, 5, 8, 5, ar);
  o.caixa(-5, -4, -5, 5, -1, 5, chaoP);
  o.bloco(0, 0, 0, perm(["sp:quadro_avisos", "minecraft:bookshelf"]));
  for (const [x, z] of [[-4, -4], [4, -4], [-4, 4], [4, 4]]) {
    o.bloco(x, 0, z, perm(["minecraft:oak_fence", "minecraft:fence"]));
    o.bloco(x, 1, z, perm(["minecraft:lantern"]));
  }
  if (tipo === "campo" || tipo === "deserto") {
    o.oca(2, 0, 2, 3, 0, 3, perm(["minecraft:cobblestone"]));
  }
  yield;
  const casas = [
    { x: 0, z: -13, porta: { x: 0, z: 1 } }, { x: 0, z: 13, porta: { x: 0, z: -1 } },
    { x: -13, z: 0, porta: { x: 1, z: 0 } }, { x: 13, z: 0, porta: { x: -1, z: 0 } },
    { x: -12, z: -12, porta: { x: 1, z: 0 } }, { x: 12, z: 12, porta: { x: -1, z: 0 } },
  ];
  const n = 4 + Math.floor(rnd() * 3);
  for (let i = 0; i < n; i++) {
    const c = casas[i];
    // altura do terreno local
    const g = chao(o.dim, o.o.x + c.x, o.o.z + c.z);
    let yb = g ? g.y + 1 - o.o.y : 0;
    yb = Math.max(-3, Math.min(4, yb));
    yield* casa(o, c.x, c.z, yb, v, rnd, c.porta, i === 0);
    // caminho até a praça
    const passos = Math.max(Math.abs(c.x), Math.abs(c.z));
    for (let k = 5; k < passos - 4; k++) {
      const x = Math.round((c.x * k) / passos), z = Math.round((c.z * k) / passos);
      o.caixa(x, -1, z, x + (c.z !== 0 ? 1 : 0), -1, z + (c.x !== 0 ? 1 : 0), chaoP);
    }
    yield;
  }
  // plantação / extras por tema
  if (tipo === "campo" || tipo === "floresta") {
    const farm = perm(["minecraft:farmland"]), trigo = perm(["minecraft:wheat"]), agua = perm(["minecraft:water"]);
    o.caixa(-11, -1, 6, -6, -1, 10, farm);
    o.caixa(-11, -1, 8, -6, -1, 8, agua);
    o.caixa(-11, 0, 6, -6, 0, 7, trigo);
    o.caixa(-11, 0, 9, -6, 0, 10, trigo);
  }
  if (tipo === "costa" || tipo === "pantano") {
    const madeira = perm(v.madeira);
    o.caixa(7, -1, -9, 9, -1, -4, madeira);
  }
  saida.moradores = [{ x: 2, y: 0, z: -2 }, { x: -2, y: 0, z: 2 }, { x: 3, y: 0, z: 3 }];
  saida.mercador = { x: -2, y: 0, z: -2 };
}
