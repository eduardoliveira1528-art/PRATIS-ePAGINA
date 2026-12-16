// Construção procedural: fortalezas das escolas e vilarejos temáticos
import { BlockPermutation, BlockVolume } from "@minecraft/server";
import { casaMedieval, navio } from "./casas.js";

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
      // telhado com o estilo próprio de cada escola
      telhadoTorre(o, cx, cz, H + 6, esc.id, P, sx, sz);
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
  yield* assinatura(o, esc, P, rnd);
  if (extra) {
    for (let k = 0; k < 70; k++) {
      const x = Math.floor(rnd() * 36) - 18, z = Math.floor(rnd() * 36) - 18;
      if (o.tipo(x, 0, z) === "minecraft:air") o.bloco(x, 0, z, extra);
    }
  }
  yield;
}

// ---------------------------------------------------------------------------
// Identidade de cada fortaleza: telhados das torres e uma obra-assinatura
// ---------------------------------------------------------------------------

const B_ = (...ids) => perm(ids.map((i) => (i.includes(":") ? i : "minecraft:" + i)));
/** Escada de mão presa à parede (facing_direction: 2 norte, 3 sul, 4 oeste, 5 leste). */
const escadaMao = (f) => {
  try {
    return BlockPermutation.resolve("minecraft:ladder", { facing_direction: f });
  } catch (e) {
    return perm(["minecraft:ladder"]);
  }
};

/** Disco cheio de raio r no nível y. */
function disco(o, cx, y, cz, r, b) {
  for (let x = -Math.ceil(r); x <= Math.ceil(r); x++)
    for (let z = -Math.ceil(r); z <= Math.ceil(r); z++) if (Math.hypot(x, z) <= r) o.bloco(cx + x, y, cz + z, b);
}

/** Telhado da torre (base em y0): cada escola tem a sua silhueta. */
function telhadoTorre(o, cx, cz, y0, id, P, sx, sz) {
  const luz = P.luz;
  switch (id) {
    case "gato": // cúpulas de arenito com pináculo dourado
      for (let k = 0; k <= 3; k++) disco(o, cx, y0 + k, cz, [2.6, 2.4, 1.9, 1.1][k], P.telhado);
      o.bloco(cx, y0 + 4, cz, B_("gold_block", "yellow_wool"));
      o.bloco(cx, y0 + 5, cz, B_("lightning_rod", "end_rod"));
      break;
    case "grifo": // agulhas altas e finas, azuis, com mastro
      o.caixa(cx - 2, y0, cz - 2, cx + 2, y0, cz + 2, P.telhado);
      o.caixa(cx - 1, y0 + 1, cz - 1, cx + 1, y0 + 4, cz + 1, P.telhado);
      o.caixa(cx, y0 + 5, cz, cx, y0 + 10, cz, P.telhado);
      o.caixa(cx, y0 + 11, cz, cx, y0 + 13, cz, B_("birch_fence", "fence"));
      o.bloco(cx, y0 + 14, cz, luz);
      break;
    case "urso": // telhado baixo e largo de madeira, com chaminé e neve
      o.caixa(cx - 4, y0, cz - 4, cx + 4, y0, cz + 4, P.madeira);
      o.caixa(cx - 3, y0 + 1, cz - 3, cx + 3, y0 + 1, cz + 3, P.telhado);
      o.caixa(cx - 1, y0 + 2, cz - 1, cx + 1, y0 + 2, cz + 1, P.telhado);
      o.caixa(cx + 2 * sx, y0 + 1, cz + 2 * sz, cx + 2 * sx, y0 + 4, cz + 2 * sz, B_("bricks", "brick_block"));
      o.bloco(cx + 2 * sx, y0 + 5, cz + 2 * sz, B_("campfire"));
      o.caixa(cx - 4, y0 + 1, cz - 4, cx + 4, y0 + 1, cz + 4, B_("snow_layer"));
      break;
    case "vibora": // coroa de espinhos negros, sem telhado
      for (let i = -3; i <= 3; i += 2)
        for (const [x, z] of [[i, -3], [i, 3], [-3, i], [3, i]]) {
          o.bloco(cx + x, y0, cz + z, P.parede);
          o.bloco(cx + x, y0 + 1, cz + z, B_("pointed_dripstone", "iron_bars"));
        }
      o.bloco(cx, y0, cz, B_("soul_campfire", "campfire"));
      break;
    case "manticora": // terraços escalonados com braseiro
      for (let k = 0; k < 4; k++) o.caixa(cx - 3 + k, y0 + k, cz - 3 + k, cx + 3 - k, y0 + k, cz + 3 - k, k % 2 ? P.detalhe : P.telhado);
      o.bloco(cx, y0 + 4, cz, B_("campfire"));
      break;
    case "garca": // pagode: três beirais sobrepostos
      for (let k = 0; k < 3; k++) {
        const r = 4 - k, y = y0 + k * 3;
        o.caixa(cx - r, y, cz - r, cx + r, y, cz + r, P.telhado);
        o.caixa(cx - r + 1, y + 1, cz - r + 1, cx + r - 1, y + 2, cz + r - 1, P.parede);
        for (const [x, z] of [[-r, -r], [r, -r], [-r, r], [r, r]]) o.bloco(cx + x, y - 1, cz + z, B_("lantern"));
      }
      o.caixa(cx, y0 + 9, cz, cx, y0 + 11, cz, P.tronco);
      break;
    case "lince": // copa viva: a torre virou ninho de árvore
      for (let k = 0; k < 4; k++) disco(o, cx, y0 + k, cz, 4.5 - k, B_("dark_oak_leaves", "leaves2", "leaves"));
      o.caixa(cx, y0, cz, cx, y0 + 3, cz, P.tronco);
      o.bloco(cx, y0 + 1, cz + 2, B_("shroomlight", "glowstone"));
      break;
    default: // lobo: cone de ardósia nevado
      o.caixa(cx - 2, y0, cz - 2, cx + 2, y0, cz + 2, P.telhado);
      o.caixa(cx - 1, y0 + 1, cz - 1, cx + 1, y0 + 2, cz + 1, P.telhado);
      o.caixa(cx, y0 + 3, cz, cx, y0 + 5, cz, P.telhado);
      o.bloco(cx, y0 + 6, cz, luz);
      o.caixa(cx - 1, y0 + 3, cz - 1, cx + 1, y0 + 3, cz + 1, B_("snow_layer"));
  }
}

/** A obra que só aquela escola tem (fora dos lugares de NPCs, baús e caminho). */
function* assinatura(o, esc, P, rnd) {
  const ar = AR();
  switch (esc.id) {
    case "lobo": { // torre do sino sobre o portão e trincheira de estacas no pátio
      o.caixa(-3, 13, -21, 3, 20, -18, P.parede);
      o.caixa(-2, 14, -20, 2, 18, -19, ar);
      o.caixa(-3, 16, -21, 3, 17, -18, ar);
      for (const x of [-3, 3]) for (const z of [-21, -18]) o.caixa(x, 16, z, x, 17, z, P.parede);
      o.bloco(0, 18, -20, B_("bell"));
      for (let k = 0; k < 3; k++) o.caixa(-3 + k, 21 + k, -21 + Math.min(k, 1), 3 - k, 21 + k, -18 - Math.min(k, 1), P.telhado);
      for (let x = -17; x <= -5; x += 2) o.bloco(x, 0, 1, B_("spruce_fence", "fence"));
      break;
    }
    case "gato": { // arcadas com toldos coloridos de mercado e palmeiras
      const toldos = ["orange_wool", "yellow_wool", "red_wool", "cyan_wool"];
      for (let i = 0; i < 4; i++) {
        const x = -16 + i * 4;
        o.caixa(x, 0, 6, x, 2, 6, B_("acacia_fence", "fence"));
        o.caixa(x + 2, 0, 6, x + 2, 2, 6, B_("acacia_fence", "fence"));
        o.caixa(x, 3, 6, x + 2, 3, 9, B_(toldos[i]));
        o.bloco(x + 1, 0, 7, B_("barrel"));
      }
      for (const [x, z] of [[16, -16], [-17, 15], [17, 16]]) {
        o.caixa(x, 0, z, x, 5, z, B_("jungle_log", "log"));
        disco(o, x, 6, z, 2.2, B_("jungle_leaves", "leaves"));
        for (const [a, b] of [[3, 0], [-3, 0], [0, 3], [0, -3]]) o.bloco(x + a, 5, z + b, B_("jungle_leaves", "leaves"));
      }
      break;
    }
    case "grifo": { // poleiro do grifo: agulha central com plataforma e ninho
      o.caixa(14, 0, 12, 18, 0, 17, P.detalhe);
      o.caixa(15, 0, 13, 17, 24, 16, P.parede);
      o.caixa(16, 1, 14, 16, 23, 15, ar);
      for (let y = 1; y <= 23; y++) o.bloco(16, y, 14, escadaMao(3));
      o.caixa(12, 25, 11, 20, 25, 18, P.detalhe);
      o.oca(12, 26, 11, 20, 26, 18, B_("birch_fence", "fence"));
      disco(o, 16, 26, 14, 2.3, B_("hay_block"));
      o.bloco(16, 26, 14, ar);
      o.caixa(16, 27, 14, 16, 30, 14, P.parede);
      o.bloco(16, 31, 14, P.luz);
      break;
    }
    case "urso": { // paliçada dupla de troncos e grande fogueira de reunião
      for (let i = -22; i <= 22; i++) {
        for (const [x, z] of [[i, -22], [i, 22], [-22, i], [22, i]]) {
          if (Math.abs(x) <= 3 && z < 0) continue; // passagem do portão
          o.caixa(x, 0, z, x, 2 + ((i + 22) % 3 === 0 ? 1 : 0), z, B_("spruce_log", "log"));
        }
      }
      o.caixa(-17, -1, 8, -13, -1, 12, B_("cobblestone"));
      o.bloco(-15, 0, 10, B_("campfire"));
      for (const [x, z] of [[-17, 10], [-13, 10], [-15, 8], [-15, 12]]) o.bloco(x, 0, z, B_("spruce_stairs", "oak_stairs"));
      for (const [x, z] of [[-6, 18], [6, 18]]) o.caixa(x, 0, z, x, 2, z, B_("packed_ice", "ice"));
      break;
    }
    case "vibora": { // fosso venenoso por fora e cripta subterrânea no pátio
      for (let i = -23; i <= 23; i++) {
        for (const [x, z] of [[i, -22], [i, 22], [-22, i], [22, i]]) {
          if (Math.abs(x) <= 2 && z < 0) continue;
          o.caixa(x, -3, z, x, -1, z, B_("water"));
          o.bloco(x, -4, z, B_("mud", "dirt"));
        }
      }
      o.caixa(-3, -1, -23, 3, -1, -22, P.madeira); // ponte
      o.caixa(-17, -6, 8, -11, -1, 14, P.parede);
      o.caixa(-16, -5, 9, -12, -2, 13, ar);
      for (let k = 0; k < 4; k++) o.caixa(-14, -1 - k, 14 - k, -14, -1 - k, 14 - k, ar);
      o.bloco(-14, -5, 10, B_("chest"));
      o.bloco(-16, -3, 9, B_("soul_lantern", "lantern"));
      o.bloco(-12, -3, 13, B_("soul_lantern", "lantern"));
      for (let k = 0; k < 30; k++) {
        const x = Math.floor(rnd() * 34) - 17, z = Math.floor(rnd() * 34) - 17;
        if (o.tipo(x, 0, z) === "minecraft:air" && Math.abs(x) > 2) o.bloco(x, 0, z, B_("sweet_berry_bush", "deadbush"));
      }
      break;
    }
    case "manticora": { // obeliscos com braseiros e altar escalonado
      for (const [x, z] of [[-14, 8], [-14, 14], [14, 14], [16, -16]]) {
        o.caixa(x, 0, z, x, 7, z, P.detalhe);
        o.bloco(x, 8, z, P.parede);
        o.bloco(x, 9, z, B_("campfire"));
      }
      for (let k = 0; k < 3; k++) o.caixa(-17 + k, k, -2 + k, -11 - k, k, 4 - k, k % 2 ? P.parede : P.detalhe);
      o.bloco(-14, 3, 1, B_("enchanting_table", "bookshelf"));
      break;
    }
    case "garca": { // ponte em arco sobre o lago, sino e bambuzal
      for (let x = 5; x <= 17; x++) {
        const y = Math.round(2 - Math.abs(x - 11) / 3);
        o.bloco(x, y, -11, P.madeira);
        o.bloco(x, y + 1, -12, B_("mangrove_fence", "fence"));
        o.bloco(x, y + 1, -10, B_("mangrove_fence", "fence"));
      }
      o.caixa(11, 3, -12, 11, 5, -12, P.tronco);
      o.caixa(11, 3, -10, 11, 5, -10, P.tronco);
      o.caixa(11, 6, -12, 11, 6, -10, P.telhado);
      o.bloco(11, 5, -11, B_("bell"));
      for (let k = 0; k < 24; k++) {
        const x = -18 + Math.floor(rnd() * 6), z = 6 + Math.floor(rnd() * 11);
        o.caixa(x, 0, z, x, 3 + Math.floor(rnd() * 4), z, B_("bamboo", "sugar_cane"));
      }
      break;
    }
    case "lince": { // carvalho-escuro enorme no pátio com casa na árvore e ponte de corda
      for (let y = 0; y <= 14; y++) o.caixa(-15, y, 10, -14, y, 11, B_("dark_oak_log", "log2", "log"));
      for (let k = 0; k < 5; k++) disco(o, -14, 13 + k, 10, 6.5 - k, B_("dark_oak_leaves", "leaves2", "leaves"));
      o.caixa(-18, 9, 7, -11, 9, 14, P.madeira);
      o.oca(-18, 10, 7, -11, 10, 14, B_("dark_oak_fence", "fence"));
      for (let y = 0; y <= 8; y++) o.bloco(-13, y, 10, escadaMao(5));
      o.bloco(-13, 9, 10, ar);
            o.bloco(-16, 10, 12, B_("shroomlight", "glowstone"));
      for (let k = 0; k < 40; k++) {
        const x = Math.floor(rnd() * 40) - 20, z = Math.floor(rnd() * 40) - 20;
        const y = Math.floor(rnd() * 8) + 1;
        if (Math.abs(x) === 20 || Math.abs(z) === 20) {
          const dx = x === 20 ? 1 : x === -20 ? -1 : 0, dz = z === 20 ? 1 : z === -20 ? -1 : 0;
          if (o.tipo(x + dx, y, z + dz) === "minecraft:air") o.bloco(x + dx, y, z + dz, B_("vine"));
        }
      }
      break;
    }
    default:
      break;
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
  // ruas: anel ao redor da praça e quatro ruas principais (feitas antes das casas)
  for (let x = -24; x <= 24; x++) {
    for (let z = -24; z <= 24; z++) {
      const d = Math.hypot(x, z);
      const anel = d >= 18.5 && d <= 20.5;
      const rua = (Math.abs(x) <= 1 || Math.abs(z) <= 1) && d > 5 && d <= 20;
      if (anel || rua) {
        o.caixa(x, -3, z, x, -2, z, chaoP);
        o.bloco(x, -1, z, chaoP);
        o.caixa(x, 0, z, x, 3, z, ar);
      }
    }
    if (x % 6 === 0) yield;
  }
  // lotes: posição, porta voltada para a rua, meia-largura máxima e o papel de cada casa
  const lotes = [
    { x: 0, z: 12, porta: { x: 0, z: -1 }, lim: 6, papel: "taverna" },
    { x: -12, z: 0, porta: { x: 1, z: 0 }, lim: 5, papel: "ferraria" },
    { x: 12, z: 0, porta: { x: -1, z: 0 }, lim: 5, papel: "padaria" },
    { x: 0, z: -12, porta: { x: 0, z: 1 }, lim: 5, papel: "herbanaria" },
    { x: -11, z: -11, porta: { x: 1, z: 0 }, lim: 4, papel: "casa" },
    { x: 11, z: 11, porta: { x: -1, z: 0 }, lim: 4, papel: "casa" },
    { x: -11, z: 11, porta: { x: 1, z: 0 }, lim: 4, papel: "escriba" },
    { x: -28, z: -7, porta: { x: 1, z: 0 }, lim: 7, papel: "capela" },
    { x: -26, z: 8, porta: { x: 1, z: 0 }, lim: 5, papel: "casa" },
    { x: -8, z: 26, porta: { x: 0, z: -1 }, lim: 5, papel: "tecela" },
    { x: 8, z: 26, porta: { x: 0, z: -1 }, lim: 5, papel: "casa" },
    { x: 26, z: 9, porta: { x: -1, z: 0 }, lim: 6, papel: "celeiro" },
    { x: -7, z: -26, porta: { x: 0, z: 1 }, lim: 5, papel: "casa" },
    { x: 26, z: -4, porta: { x: -1, z: 0 }, lim: 5, papel: "casa" },
    { x: -20, z: -20, porta: { x: 1, z: 0 }, lim: 5, papel: "casa" },
    { x: 20, z: 20, porta: { x: -1, z: 0 }, lim: 4, papel: "casa" },
    { x: -20, z: 20, porta: { x: 1, z: 0 }, lim: 5, papel: "casa" },
  ];
  const n = 11 + Math.floor(rnd() * 5);
  const usados = [];
  for (let i = 0; i < lotes.length && usados.length < n; i++) {
    const c = lotes[i];
    // no deserto não há celeiro; nos pântanos e na costa, a capela dá lugar a uma casa
    let papel = c.papel;
    if (papel === "celeiro" && (tipo === "deserto" || tipo === "costa")) papel = "casa";
    const g = chao(o.dim, o.o.x + c.x, o.o.z + c.z);
    let yb = g ? g.y + 1 - o.o.y : 0;
    yb = Math.max(-3, Math.min(4, yb));
    const info = tipo === "nordico" && papel === "capela"
      ? yield* salaoLongo(o, { x: c.x, y: yb, z: c.z }, rnd)
      : yield* casaMedieval(o, { x: c.x, y: yb, z: c.z, porta: c.porta }, tipo, papel, rnd, c.lim, 2);
    usados.push(info);
    // trilha da porta até a rua
    const ini = v.palafita ? 5 : 1;
    for (let k = ini; k < ini + 4; k++) o.bloco(info.porta.x + c.porta.x * k, -1, info.porta.z + c.porta.z * k, chaoP);
    if (info.placa && info.nome) placa(o.dim, o.abs(info.placa.pos.x, 0, info.placa.pos.z), info.placa.frente, `§l${info.nome}`);
    yield;
  }
  saida.casas = usados;
  // poço e barracas de mercado ao redor da praça
  const pedra = perm(["minecraft:cobblestone"]), agua = perm(["minecraft:water"]);
  const cerca = perm(["minecraft:oak_fence", "minecraft:fence"]);
  o.oca(-8, 0, 5, -6, 0, 7, pedra);
  o.bloco(-7, -1, 6, agua);
  for (const [x, z] of [[-8, 5], [-6, 5], [-8, 7], [-6, 7]]) o.bloco(x, 1, z, cerca);
  o.caixa(-8, 2, 5, -6, 2, 7, perm(v.telhado));
  const las = ["minecraft:red_wool", "minecraft:yellow_wool", "minecraft:blue_wool", "minecraft:green_wool"];
  [[6, 6], [6, -7], [-7, -7]].forEach(([x, z], k) => {
    for (const [dx, dz] of [[0, 0], [2, 0], [0, 2], [2, 2]]) o.caixa(x + dx, 0, z + dz, x + dx, 1, z + dz, cerca);
    o.caixa(x, 2, z, x + 2, 2, z + 2, perm([las[k % las.length], "minecraft:wool"]));
    o.bloco(x + 1, 0, z + 1, perm(["minecraft:barrel", "minecraft:chest"]));
  });
  // lanternas ao longo do anel
  for (let a = 0; a < 12; a++) {
    const ang = (a / 12) * Math.PI * 2 + 0.26;
    const x = Math.round(Math.cos(ang) * 22), z = Math.round(Math.sin(ang) * 22);
    if (x > 6 && z < -6) continue; // entrada nordeste
    o.bloco(x, 0, z, cerca);
    o.bloco(x, 1, z, cerca);
    o.bloco(x, 2, z, perm(["minecraft:lantern"]));
  }
  yield;
  // plantação / extras por tema
  if (tipo === "campo" || tipo === "floresta") {
    const farm = perm(["minecraft:farmland"]), trigo = perm(["minecraft:wheat"]), agua = perm(["minecraft:water"]);
    for (const [fx, fz] of [[-30, -32], [24, 24]]) {
      o.caixa(fx, 0, fz, fx + 6, 3, fz + 5, ar);
      o.caixa(fx, -1, fz, fx + 6, -1, fz + 5, farm);
      o.caixa(fx, -1, fz + 2, fx + 6, -1, fz + 2, agua);
      o.caixa(fx, 0, fz, fx + 6, 0, fz + 1, trigo);
      o.caixa(fx, 0, fz + 3, fx + 6, 0, fz + 5, trigo);
    }
  }
  if (tipo === "vinhedo") yield* vinhas(o, rnd);
  if (tipo === "nordico") yield* nordico(o, rnd);
  if (tipo === "costa" || tipo === "pantano" || tipo === "nordico") yield* porto(o, tipo, saida);
  saida.carrocas = [{ x: 20, y: 0, z: -26 }, { x: 17, y: 0, z: 13 }];
  // caminho da praça até a entrada nordeste, onde chegam as estradas
  const poste = perm(["minecraft:oak_fence", "minecraft:fence"]), luz = perm(["minecraft:lantern"]);
  for (let k = 14; k <= 35; k++) {
    for (const w of [-1, 0, 1]) {
      const x = k + w, z = -k;
      o.caixa(x, -4, z, x, -2, z, chaoP);
      o.bloco(x, -1, z, chaoP);
      o.caixa(x, 0, z, x, 3, z, ar);
    }
    yield;
  }
  for (const [x, z] of [[33, -36], [36, -33]]) {
    o.caixa(x, -3, z, x, -1, z, chaoP);
    o.bloco(x, 0, z, poste);
    o.bloco(x, 1, z, poste);
    o.bloco(x, 2, z, luz);
  }
  saida.moradores = [{ x: 2, y: 0, z: -2 }, { x: -2, y: 0, z: 2 }, { x: 3, y: 0, z: 3 }, { x: 0, y: 0, z: 19 }, { x: -19, y: 0, z: 0 }, { x: 19, y: 0, z: 1 }];
  saida.mercador = { x: -2, y: 0, z: -2 };
}

// ---------------------------------------------------------------------------
// Quinta dos Vinhedos e Assentamento do Fiorde
// ---------------------------------------------------------------------------

/** Altura relativa do chão numa coluna (limitada para não criar torres de terra). */
function ySolo(o, x, z, lim = 5) {
  const g = chao(o.dim, o.o.x + x, o.o.z + z);
  const y = g ? g.y + 1 - o.o.y : 0;
  return Math.max(-lim, Math.min(lim, y));
}

/** Cipreste: tronco fino e copa estreita e alta. */
function cipreste(o, x, z, rnd) {
  const y0 = ySolo(o, x, z), alt = 6 + Math.floor(rnd() * 4);
  const tronco = B_("spruce_log", "log"), folha = B_("spruce_leaves", "leaves");
  o.caixa(x, y0, z, x, y0 + alt, z, tronco);
  for (let y = 2; y <= alt + 1; y++) {
    const r = y < alt - 1 ? 1 : 0;
    for (const [a, b] of [[r, 0], [-r, 0], [0, r], [0, -r]]) if (r) o.bloco(x + a, y0 + y, z + b, folha);
  }
  o.bloco(x, y0 + alt + 1, z, folha);
  o.bloco(x, y0 + alt + 2, z, folha);
}

/** Vinhedos em fileiras, ciprestes no caminho, lagar e adega de barris. */
function* vinhas(o, rnd) {
  const ar = AR(), solo = B_("coarse_dirt", "dirt"), poste = B_("oak_fence", "fence");
  const parra = B_("azalea_leaves", "oak_leaves", "leaves"), uva = B_("purple_wool", "wool");
  for (const [x0, z0, x1, z1] of [[26, 18, 38, 34], [-42, 16, -33, 32]]) {
    for (let x = x0; x <= x1; x++) {
      for (let z = z0; z <= z1; z++) {
        o.caixa(x, 0, z, x, 4, z, ar);
        o.bloco(x, -1, z, solo);
        if ((x - x0) % 3 === 0) {
          if ((z - z0) % 4 === 0) o.caixa(x, 0, z, x, 1, z, poste);
          else o.bloco(x, 0, z, rnd() < 0.18 ? uva : ar);
          o.bloco(x, 1, z, (z - z0) % 4 === 0 ? poste : parra);
          o.bloco(x, 2, z, parra);
        }
      }
      yield;
    }
  }
  // lagar: tanque de pedra com barris e o caldeirão da prensa
  const pedra = B_("stone_bricks"), barril = B_("barrel");
  o.caixa(28, -1, 36, 34, -1, 40, pedra);
  o.caixa(28, 0, 36, 34, 4, 40, ar);
  o.oca(29, 0, 37, 33, 0, 39, pedra);
  o.bloco(31, 0, 38, B_("cauldron"));
  o.bloco(31, 1, 38, B_("piston", "stone"));
  for (const [x, z] of [[28, 36], [28, 40], [34, 36], [34, 40]]) o.caixa(x, 0, z, x, 3, z, B_("stripped_oak_log", "oak_log", "log"));
  o.caixa(28, 4, 36, 34, 4, 40, B_("brick_block"));
  for (let k = 0; k < 6; k++) o.caixa(35, 0, 36 + k, 35, k % 3, 36 + k, barril);
  // ciprestes ao longo do caminho da entrada
  for (let k = 16; k <= 34; k += 6) {
    cipreste(o, k + 3, -k + 3, rnd);
    cipreste(o, k - 3, -k - 3, rnd);
  }
  yield;
}

/** Salão comprido de troncos com telhado de turfa, lareira no meio e trono do chefe. */
function* salaoLongo(o, c, rnd) {
  const ar = AR(), tronco = B_("stripped_spruce_log", "spruce_log", "log"), tabua = B_("spruce_planks", "planks");
  const turfa = B_("moss_block", "spruce_planks"), y = c.y;
  const x0 = c.x - 4, x1 = c.x + 4, z0 = c.z - 9, z1 = c.z + 9;
  o.caixa(x0 - 1, y, z0 - 1, x1 + 1, y + 10, z1 + 1, ar);
  o.caixa(x0, y - 4, z0, x1, y - 2, z1, B_("cobblestone"));
  o.caixa(x0, y - 1, z0, x1, y - 1, z1, tabua);
  yield;
  o.oca(x0, y, z0, x1, y + 2, z1, tronco);
  o.caixa(x1, y, c.z - 1, x1, y + 2, c.z + 1, ar); // porta larga voltada para a rua (leste)
  for (let k = 0; k <= 5; k++) {
    o.caixa(x0 - 1 + k, y + 3 + k, z0 - 1, x0 - 1 + k, y + 3 + k, z1 + 1, turfa);
    o.caixa(x1 + 1 - k, y + 3 + k, z0 - 1, x1 + 1 - k, y + 3 + k, z1 + 1, turfa);
  }
  for (const z of [z0, z1]) for (let k = 0; k <= 4; k++) o.caixa(x0 + k, y + 3 + k, z, x1 - k, y + 3 + k, z, tabua);
  // cabeças de dragão de madeira nas pontas da cumeeira
  for (const [z, d] of [[z0 - 2, -1], [z1 + 2, 1]]) {
    o.caixa(c.x, y + 8, z, c.x, y + 9, z, B_("spruce_fence", "fence"));
    o.bloco(c.x, y + 10, z + d, B_("spruce_planks", "planks"));
  }
  yield;
  // interior: lareira comprida, bancos, trono e lanternas
  o.caixa(c.x, y - 1, c.z - 5, c.x, y - 1, c.z + 5, B_("cobblestone"));
  for (const z of [c.z - 4, c.z, c.z + 4]) o.bloco(c.x, y, z, B_("campfire"));
  for (const x of [x0 + 1, x1 - 1]) o.caixa(x, y, z0 + 2, x, y, z1 - 2, B_("spruce_slab", "wooden_slab"));
  o.caixa(c.x - 1, y, z0 + 1, c.x + 1, y, z0 + 1, tabua);
  o.bloco(c.x, y + 1, z0 + 1, B_("spruce_stairs", "oak_stairs"));
  for (const z of [c.z - 6, c.z + 6]) {
    o.bloco(c.x, y + 6, z, B_("chain"));
    o.bloco(c.x, y + 5, z, B_("lantern"));
  }
  o.bloco(x0 + 1, y, z1 - 1, B_("barrel"));
  o.bloco(x0 + 1, y, z0 + 1, B_("barrel"));
  return {
    papel: "casa", nome: "Salão do Hidromel",
    porta: { x: x1 + 1, y, z: c.z }, dentro: { x: c.x + 2, y, z: c.z }, cama: { x: c.x + 2, y, z: c.z - 6 },
    placa: { pos: { x: x1 + 2, z: c.z + 2 }, frente: { x: 1, z: 0 } },
  };
}

/** Paliçada de troncos pontudos em volta do povoado, pedras rúnicas e varais de secar peixe. */
function* nordico(o, rnd) {
  const tronco = B_("spruce_log", "log"), ponta = B_("spruce_fence", "fence");
  for (let a = 0; a < 360; a += 1.6) {
    const r = Math.PI / 180 * a;
    const x = Math.round(Math.cos(r) * 40), z = Math.round(Math.sin(r) * 40);
    if (a > 300 && a < 330) continue; // portão nordeste, onde chegam as estradas
    const y0 = ySolo(o, x, z, 6);
    o.caixa(x, y0 - 2, z, x, y0 + 3, z, tronco);
    o.bloco(x, y0 + 4, z, ponta);
    if (Math.floor(a) % 20 === 0) yield;
  }
  for (const s of [-1, 1]) {
    const x = Math.round(Math.cos(Math.PI / 180 * (315 + s * 17)) * 40), z = Math.round(Math.sin(Math.PI / 180 * (315 + s * 17)) * 40);
    const y0 = ySolo(o, x, z, 6);
    o.caixa(x, y0, z, x, y0 + 6, z, tronco);
    o.bloco(x, y0 + 7, z, B_("lantern"));
  }
  const runa = B_("chiseled_stone_bricks", "stone_bricks");
  for (const [x, z] of [[-13, -15], [14, 15], [-15, 15]]) {
    const y0 = ySolo(o, x, z);
    o.caixa(x, y0, z, x, y0 + 2, z, B_("andesite", "stone"));
    o.bloco(x, y0 + 1, z, runa);
    o.bloco(x, y0 + 3, z, B_("andesite_wall", "cobblestone_wall"));
  }
  for (const [x, z] of [[17, 30], [-30, -28]]) {
    const y0 = ySolo(o, x, z);
    o.caixa(x, y0, z, x, y0 + 2, z, ponta);
    o.caixa(x + 4, y0, z, x + 4, y0 + 2, z, ponta);
    o.caixa(x, y0 + 3, z, x + 4, y0 + 3, z, B_("spruce_log", "log"));
    for (let k = 1; k <= 3; k++) o.bloco(x + k, y0 + 2, z, B_("dried_kelp_block", "hay_block"));
  }
  yield;
}

/**
 * Porto do povoado: procura água aberta em volta (as vilas seguem as regiões do mod, não a costa de verdade).
 * Com água: cais de madeira e uma coca atracada ao lado, com botes. Sem água: um estaleiro com o casco nas escoras.
 * @param {Obra} o
 */
function* porto(o, tipo, saida) {
  const dirs = [{ x: 0, z: 1 }, { x: 0, z: -1 }, { x: 1, z: 0 }, { x: -1, z: 0 }];
  const latDe = (d) => (d.x !== 0 ? { x: 0, z: 2 } : { x: 0, z: 0 }); // corredor livre entre os lotes
  const perpDe = (d) => (d.x !== 0 ? { x: 0, z: 1 } : { x: 1, z: 0 });
  const pos = (d, t, s) => {
    const l = latDe(d), q = perpDe(d);
    return { x: l.x + d.x * t + q.x * s, z: l.z + d.z * t + q.z * s };
  };
  let melhor;
  for (const d of dirs) {
    for (const r0 of [34, 40, 46]) {
      let agua = 0, tot = 0;
      const ys = [];
      for (let t = r0; t <= r0 + 18; t += 3) {
        for (const s of [3, 6, 9]) {
          const p = pos(d, t, s);
          const g = chao(o.dim, o.o.x + p.x, o.o.z + p.z);
          tot++;
          if (g && g.id.includes("water")) {
            agua++;
            ys.push(g.y);
          }
        }
      }
      const nota = agua / tot;
      if (nota >= 0.8 && (!melhor || nota > melhor.nota)) {
        ys.sort((a, b) => a - b);
        melhor = { d, r0, nota, y: ys[Math.floor(ys.length / 2)] - o.o.y };
      }
      yield;
    }
  }
  const cores = tipo === "costa" ? ["red", "white"] : tipo === "nordico" ? ["red", "white"] : ["green", "brown"];
  const madeira = perm(["minecraft:spruce_planks"]), poste = perm(["minecraft:spruce_log"]);
  const cerca = perm(["minecraft:spruce_fence", "minecraft:oak_fence"]), luz = perm(["minecraft:lantern"]);
  if (melhor) {
    const { d, r0, y } = melhor;
    // cais: estreito entre as casas, largo sobre a água
    for (let t = 20; t <= r0 + 16; t++) {
      const larg = t < 34 ? 0 : 1;
      for (let s = -larg; s <= larg; s++) {
        const p = pos(d, t, s);
        o.bloco(p.x, y + 1, p.z, madeira);
        o.caixa(p.x, y + 2, p.z, p.x, y + 4, p.z, AR());
      }
      if (t >= 34 && t % 4 === 0) {
        for (const s of [-1, 1]) {
          const p = pos(d, t, s * 2);
          o.caixa(p.x, y - 4, p.z, p.x, y + 1, p.z, poste);
          if (t % 8 === 0) {
            o.bloco(p.x, y + 2, p.z, cerca);
            o.bloco(p.x, y + 3, p.z, luz);
          }
        }
      }
      if (t % 4 === 0) yield;
    }
    // coca atracada ao lado do cais, com a proa para o mar e uma prancha de embarque
    const c = pos(d, r0 + 8, 6);
    yield* navio(o, { x: c.x, y, z: c.z }, d, cores, false);
    const pr = pos(d, r0 + 7, 3);
    o.bloco(pr.x, y + 2, pr.z, AR());
    const pr1 = pos(d, r0 + 7, 2);
    o.bloco(pr1.x, y + 1, pr1.z, madeira);
    saida.botes = [pos(d, r0 + 4, -3), pos(d, r0 + 12, -3)].map((b) => ({ x: b.x, y: y + 1, z: b.z }));
    saida.navio = { x: c.x, y: y + 2, z: c.z };
  } else {
    // estaleiro: casco em construção sobre escoras, ao lado da rua norte
    const d = { x: 0, z: -1 };
    const c = pos(d, 36, 5);
    const g = chao(o.dim, o.o.x + c.x, o.o.z + c.z);
    const yc = (g ? g.y + 1 - o.o.y : 0) + 3;
    yield* navio(o, { x: c.x, y: yc, z: c.z }, d, cores, true);
    saida.estaleiro = { x: c.x, y: yc - 3, z: c.z };
  }
}

// ---------------------------------------------------------------------------
// Placas
// ---------------------------------------------------------------------------

/** Rotação (0-15) de uma placa em pé virada para a direção (fx, fz). */
export function rotacaoPlaca(fx, fz) {
  return ((Math.round(Math.atan2(-fx, fz) / (Math.PI / 8)) % 16) + 16) % 16;
}

/**
 * Coloca uma placa em pé sobre o chão em (x, z), virada para "frente", com o texto dado.
 * @param {import("@minecraft/server").Dimension} dim
 */
export function placa(dim, pos, frente, texto, yFixo) {
  try {
    let y = yFixo;
    if (y === undefined) {
      const g = chao(dim, pos.x, pos.z);
      if (!g) return false;
      y = g.y + 1;
    }
    const b = dim.getBlock({ x: pos.x, y, z: pos.z });
    if (!b) return false;
    const rot = rotacaoPlaca(frente.x, frente.z);
    let ok = false;
    for (const id of ["minecraft:standing_sign", "minecraft:oak_standing_sign", "minecraft:spruce_standing_sign"]) {
      try {
        b.setPermutation(BlockPermutation.resolve(id, { ground_sign_direction: rot }));
        ok = true;
        break;
      } catch (e) {
        /* tenta o próximo nome */
      }
    }
    if (!ok) return false;
    /** @type {any} */
    const sinal = b.getComponent("minecraft:sign");
    sinal?.setText(texto);
    return true;
  } catch (e) {
    return false;
  }
}

// ---------------------------------------------------------------------------
// Academia da Lua Violeta (torre das magas)
// ---------------------------------------------------------------------------

export const ACADEMIA_NPCS = {
  arquimaga: { x: 0, y: 0, z: 2 },
  magas: [{ x: -9, y: 0, z: -9 }, { x: 10, y: 0, z: -7 }, { x: -2, y: 8, z: 1 }, { x: 1, y: 16, z: -1 }],
  baus: [{ x: -2, y: 32, z: 2 }, { x: 2, y: 32, z: -2 }],
};

export const ACADEMIA_PORTAL = { x: -13, y: 0, z: -3 };

/** @param {Obra} o */
export function* gerarAcademia(o) {
  const ar = AR();
  const branco = perm(["minecraft:calcite", "minecraft:quartz_block"]);
  const base = perm(["minecraft:deepslate_tiles", "minecraft:stone_bricks"]);
  const roxo = perm(["minecraft:amethyst_block", "minecraft:purpur_block"]);
  const vidro = perm(["minecraft:purple_stained_glass", "minecraft:glass"]);
  const telhado = perm(["minecraft:purple_concrete", "minecraft:purple_terracotta", "minecraft:purpur_block"]);
  const piso = perm(["minecraft:polished_deepslate", "minecraft:stone_bricks"]);
  const madeira = perm(["minecraft:dark_oak_planks", "minecraft:planks"]);
  const luz = perm(["minecraft:soul_lantern", "minecraft:lantern"]);
  const tapete = perm(["minecraft:purple_carpet", "minecraft:carpet"]);
  const grama = perm(["minecraft:grass_block", "minecraft:grass"]);
  const caminho = perm(["minecraft:polished_deepslate", "minecraft:stone_bricks"]);
  const rnd = rngDe(4242);
  const d2 = (x, z) => Math.sqrt(x * x + z * z);
  const R = 26, TOPO = 40;

  // fundação e limpeza
  for (let y = -8; y <= -1; y++) {
    for (let x = -R; x <= R; x++) for (let z = -R; z <= R; z++) {
      if (d2(x, z) <= R) o.bloco(x, y, z, y === -1 ? grama : base);
    }
    yield;
  }
  for (let y = 0; y <= 56; y++) {
    o.caixa(-R, y, -R, R, y, R, ar);
    if (y % 4 === 0) yield;
  }
  // muro circular do jardim
  for (let x = -24; x <= 24; x++) for (let z = -24; z <= 24; z++) {
    const d = d2(x, z);
    if (d > 21.5 && d <= 23 && !(z < 0 && Math.abs(x) <= 2)) {
      o.caixa(x, 0, z, x, 2, z, branco);
      if ((x + z) % 4 === 0) o.bloco(x, 3, z, roxo);
    }
  }
  for (const x of [-3, 3]) {
    o.caixa(x, 0, -23, x, 4, -23, roxo);
    o.bloco(x, 5, -23, luz);
  }
  yield;
  // caminho do portão até a porta da torre
  o.caixa(-1, -1, -23, 1, -1, -7, caminho);
  // jardim: flores, aglomerados de ametista e fonte
  const flores = ["minecraft:allium", "minecraft:lilac", "minecraft:blue_orchid", "minecraft:azure_bluet", "minecraft:lily_of_the_valley"];
  for (let k = 0; k < 110; k++) {
    const x = Math.floor(rnd() * 40) - 20, z = Math.floor(rnd() * 40) - 20;
    const d = d2(x, z);
    if (d < 9 || d > 20 || (Math.abs(x) <= 2 && z < 0)) continue;
    o.bloco(x, 0, z, perm(k % 9 === 0 ? ["minecraft:amethyst_cluster", "minecraft:amethyst_block"] : [flores[k % flores.length], "minecraft:poppy"]));
  }
  for (let x = 9; x <= 13; x++) for (let z = 7; z <= 11; z++) {
    const borda = x === 9 || x === 13 || z === 7 || z === 11;
    o.bloco(x, -1, z, borda ? branco : perm(["minecraft:water"]));
    if (borda) o.bloco(x, 0, z, branco);
  }
  o.caixa(11, 0, 9, 11, 2, 9, roxo);
  o.bloco(11, 3, 9, luz);
  for (const [x, z] of [[-12, 8], [-12, 10], [-14, 9]]) o.bloco(x, 0, z, madeira);
  yield;

  // torre: parede circular
  for (let y = 0; y <= TOPO; y++) {
    for (let x = -8; x <= 8; x++) for (let z = -8; z <= 8; z++) {
      const d = d2(x, z);
      if (d > 6.5 && d <= 7.6) {
        const faixa = y % 8 === 0;
        const ang = Math.atan2(z, x);
        const janela = (y % 8 === 3 || y % 8 === 4) && Math.abs(Math.sin(ang * 3)) < 0.18;
        o.bloco(x, y, z, faixa ? roxo : janela ? vidro : y < 3 ? base : branco);
      }
    }
    if (y % 3 === 0) yield;
  }
  // porta
  o.caixa(-1, 0, -8, 1, 3, -6, ar);
  o.caixa(-2, 4, -8, 2, 4, -7, roxo);
  o.bloco(-2, 2, -9, luz);
  o.bloco(2, 2, -9, luz);
  // pisos (deixam livre o anel da escada)
  for (const y of [-1, 8, 16, 24, 32]) {
    for (let x = -4; x <= 4; x++) for (let z = -4; z <= 4; z++) if (d2(x, z) <= 3.6) o.bloco(x, y, z, y === -1 ? piso : madeira);
  }
  o.caixa(-6, -1, -6, 6, -1, 6, piso);
  // escada em espiral no anel interno (sobe 1 bloco a cada 4 passos)
  const anel = [];
  for (let x = -6; x <= 6; x++) for (let z = -6; z <= 6; z++) {
    const d = d2(x, z);
    if (d > 4.3 && d <= 5.8) anel.push([x, z, Math.atan2(z, x)]);
  }
  anel.sort((a, b) => a[2] - b[2]);
  let i = 0;
  for (let y = 0; y < TOPO; ) {
    const [x, z] = anel[i % anel.length];
    const yy = Math.floor(i / 3);
    if (yy >= TOPO) break;
    o.bloco(x, yy, z, piso);
    y = yy;
    i++;
  }
  yield;
  // observatório no topo, com cobertura cônica e agulha
  for (let x = -8; x <= 8; x++) for (let z = -8; z <= 8; z++) {
    const d = d2(x, z);
    if (d <= 7.6) o.bloco(x, TOPO, z, d > 6.5 ? roxo : piso);
    if (d > 6.6 && d <= 7.6) o.bloco(x, TOPO + 1, z, branco);
  }
  for (const [x, z] of [[0, 7], [0, -7], [7, 0], [-7, 0]]) o.caixa(x, TOPO + 1, z, x, TOPO + 4, z, branco);
  for (let k = 0; k <= 9; k++) {
    const r = 8 - k * 0.85;
    for (let x = -9; x <= 9; x++) for (let z = -9; z <= 9; z++) {
      const d = d2(x, z);
      if (d <= r && d > r - 1.3) o.bloco(x, TOPO + 5 + k, z, telhado);
    }
  }
  o.caixa(0, TOPO + 15, 0, 0, TOPO + 18, 0, roxo);
  o.bloco(0, TOPO + 19, 0, perm(["minecraft:end_rod", "minecraft:soul_lantern"]));
  // Portal Violeta no jardim
  {
    const P = ACADEMIA_PORTAL;
    o.caixa(P.x - 3, 0, P.z - 3, P.x + 3, 5, P.z + 3, ar);
    o.caixa(P.x - 3, -1, P.z - 3, P.x + 3, -1, P.z + 3, piso);
    o.bloco(P.x, -1, P.z, perm(["minecraft:crying_obsidian", "minecraft:obsidian"]));
    for (const [dx, dz] of [[-2, -2], [2, -2], [-2, 2], [2, 2]]) {
      o.caixa(P.x + dx, 0, P.z + dz, P.x + dx, 3, P.z + dz, roxo);
      o.bloco(P.x + dx, 4, P.z + dz, perm(["minecraft:end_rod", "minecraft:soul_lantern"]));
    }
  }
  // um buraco no piso do observatório para a escada chegar
  for (const [x, z] of anel.slice(0, 6)) o.bloco(x, TOPO, z, ar);
  yield;

  // mobília de cada andar
  o.caixa(-1, 0, -5, 1, 0, 3, tapete);
  o.bloco(0, 0, 3, perm(["minecraft:lectern", "minecraft:bookshelf"]));
  for (const [x, z] of [[-3, 0], [3, 0]]) o.bloco(x, 0, z, luz);
  // biblioteca
  for (const [x, z] of [[-3, -1], [-3, 0], [-3, 1], [3, -1], [3, 0], [3, 1], [-1, 3], [0, 3], [1, 3]]) o.caixa(x, 9, z, x, 10, z, perm(["minecraft:bookshelf"]));
  o.bloco(0, 9, 0, perm(["minecraft:lectern", "minecraft:bookshelf"]));
  // alquimia
  for (const [x, z] of [[-2, -2], [2, 2]]) o.bloco(x, 17, z, perm(["minecraft:brewing_stand"]));
  for (const [x, z] of [[2, -2], [-2, 2]]) o.bloco(x, 17, z, perm(["minecraft:cauldron"]));
  o.bloco(0, 17, 0, perm(["sp:bancada_alquimia", "minecraft:crafting_table"]));
  // sala de encantamentos
  o.bloco(0, 25, 0, perm(["minecraft:enchanting_table"]));
  for (const [x, z] of [[-2, -2], [2, -2], [-2, 2], [2, 2]]) o.bloco(x, 25, z, perm(["minecraft:bookshelf"]));
  // aposentos e depósito
  for (const b of ACADEMIA_NPCS.baus) o.bloco(b.x, b.y + 1, b.z, perm(["minecraft:chest"]));
  o.bloco(0, 33, 0, perm(["minecraft:barrel"]));
  for (const y of [7, 15, 23, 31, 39]) o.bloco(0, y, 0, luz);
  yield;
}

// ---------------------------------------------------------------------------
// Capitais das nações: muralha com quatro portões, castelo com sala do trono,
// bairros de casas, mercado, ruas iluminadas e guardas.
// ---------------------------------------------------------------------------

export const CIDADE_NPCS = {
  rei: { x: 0, y: 1, z: 4 },
  guardas: [{ x: 0, y: 0, z: -40 }, { x: 0, y: 0, z: 40 }, { x: -40, y: 0, z: 0 }, { x: 40, y: 0, z: 0 }, { x: -3, y: 0, z: -9 }, { x: 3, y: 0, z: -9 }],
  mercador: { x: 5, y: 0, z: -26 },
  moradores: [{ x: 4, y: 0, z: -20 }, { x: -4, y: 0, z: 22 }, { x: 22, y: 0, z: 4 }, { x: -22, y: 0, z: -4 }, { x: 16, y: 0, z: 16 }, { x: -16, y: 0, z: -16 }, { x: 30, y: 0, z: 36 }, { x: -30, y: 0, z: -36 }],
};

const escolherDe = (rnd, l) => l[Math.floor(rnd() * l.length)];
/** casas da última capital erguida (para os moradores) */
export const CIDADE_CASAS = [];

/** @param {Obra} o */

/**
 * Palácio do Sol (Aurásia, Solcárdia): jardins em quadras com chafariz, colunata,
 * salão do trono sob uma cúpula dourada e duas torres-minarete com cupulinhas.
 * Mantém o rei em (0, 1, 4) e os guardas em (±3, 0, -9).
 */
function* palacioSol(o, rnd) {
  const ar = AR(), branco = B_("smooth_quartz", "quartz_block", "calcite"), creme = B_("smooth_sandstone", "sandstone");
  const ouro = B_("gold_block", "yellow_concrete"), cobre = B_("cut_copper", "yellow_terracotta");
  const coluna = B_("quartz_pillar", "quartz_block"), vidro = B_("yellow_stained_glass_pane", "glass_pane");
  const sebe = B_("azalea_leaves", "oak_leaves", "leaves"), agua = B_("water"), luz = B_("lantern");
  // praça branca e jardins em quatro quadras
  o.caixa(-15, -1, -15, 15, -1, 15, branco);
  for (const sx of [-1, 1]) {
    const xa = sx < 0 ? -13 : 5, xb = sx < 0 ? -5 : 13;
    o.caixa(xa, -1, -13, xb, -1, -3, B_("grass_block", "grass"));
    o.oca(xa, 0, -13, xb, 0, -3, sebe);
    o.caixa(sx < 0 ? -5 : 5, 0, -9, sx < 0 ? -5 : 5, 0, -7, ar); // entrada do canteiro
    const flores = ["minecraft:sunflower", "minecraft:orange_tulip", "minecraft:allium", "minecraft:dandelion"];
    for (let k = 0; k < 18; k++) {
      const x = xa + 1 + Math.floor(rnd() * (xb - xa - 1)), z = -12 + Math.floor(rnd() * 9);
      o.bloco(x, 0, z, perm([flores[k % 4], "minecraft:red_flower", "minecraft:yellow_flower"]));
    }
    o.bloco(sx * 9, 0, -8, B_("orange_terracotta", "terracotta"));
    o.bloco(sx * 9, 1, -8, B_("flowering_azalea", "azalea", "oak_leaves"));
  }
  yield;
  // chafariz central
  o.caixa(-2, -1, -11, 2, -1, -7, branco);
  o.oca(-2, 0, -11, 2, 0, -7, branco);
  o.caixa(-1, 0, -10, 1, 0, -8, agua);
  o.caixa(0, 0, -9, 0, 2, -9, coluna);
  o.bloco(0, 3, -9, agua);
  // mureta ornamental com portão
  o.oca(-15, 0, -15, 15, 1, 15, creme);
  for (let i = -15; i <= 15; i += 3) for (const [x, z] of [[i, -15], [i, 15], [-15, i], [15, i]]) o.bloco(x, 2, z, luz);
  o.caixa(-2, 0, -15, 2, 2, -15, ar);
  o.caixa(-2, 0, -15, 2, 2, -15, ar);
  yield;
  // corpo do palácio
  o.caixa(-11, 0, -1, 11, 9, 13, branco);
  o.caixa(-10, 0, 0, 10, 8, 12, ar);
  o.caixa(-11, -1, -1, 11, -1, 13, B_("polished_diorite", "smooth_quartz"));
  o.caixa(-11, 9, -1, 11, 9, 13, cobre);
  for (let i = -11; i <= 11; i += 2) {
    o.bloco(i, 10, -1, ouro);
    o.bloco(i, 10, 13, ouro);
  }
  for (const x of [-8, -5, 5, 8]) o.caixa(x, 3, -1, x, 6, -1, vidro);
  for (const z of [3, 7, 11]) for (const x of [-11, 11]) o.caixa(x, 3, z, x, 6, z, vidro);
  o.caixa(-2, 0, -1, 2, 4, -1, ar); // portal
  // colunata na frente
  o.caixa(-11, 6, -4, 11, 6, -2, branco);
  for (let x = -11; x <= 11; x += 3) o.caixa(x, 0, -4, x, 5, -4, coluna);
  o.caixa(-11, 7, -4, 11, 7, -4, ouro);
  yield;
  // cúpula dourada sobre o salão do trono
  for (let k = 0; k <= 6; k++) {
    const r = Math.sqrt(Math.max(0, 36 - k * k));
    for (let x = -7; x <= 7; x++)
      for (let z = -7; z <= 7; z++) {
        const d = Math.hypot(x, z);
        if (d <= r && d > r - 1.3) o.bloco(x, 10 + k, 6 + z, k >= 5 ? ouro : cobre);
      }
    yield;
  }
  o.caixa(0, 17, 6, 0, 18, 6, ouro);
  o.bloco(0, 19, 6, B_("lightning_rod", "end_rod"));
  o.caixa(-5, 9, 1, 5, 9, 11, ar);
  // minaretes
  for (const x of [-13, 13]) {
    o.caixa(x - 1, 0, -3, x + 1, 17, -1, creme);
    o.caixa(x, 1, -2, x, 16, -2, ar);
    o.caixa(x - 2, 14, -4, x + 2, 14, 0, branco);
    for (let k = 0; k <= 2; k++) o.caixa(x - 1 + (k > 1 ? 1 : 0), 18 + k, -3 + (k > 1 ? 1 : 0), x + 1 - (k > 1 ? 1 : 0), 18 + k, -1 - (k > 1 ? 1 : 0), ouro);
    o.bloco(x, 21, -2, B_("lightning_rod", "end_rod"));
    o.bloco(x, 15, -4, luz);
    yield;
  }
  // salão do trono: tapete, colunas, estrado e trono dourado
  o.caixa(-1, 0, 0, 1, 0, 9, B_("red_carpet", "carpet"));
  for (const z of [2, 6, 10]) for (const x of [-6, 6]) {
    o.caixa(x, 0, z, x, 8, z, coluna);
    o.bloco(x, 8, z, ouro);
    o.bloco(x + (x < 0 ? 1 : -1), 6, z, luz);
  }
  o.caixa(-3, 0, 3, 3, 0, 8, branco);
  o.caixa(-1, 1, 6, 1, 1, 6, ouro);
  o.bloco(0, 1, 5, B_("acacia_stairs", "oak_stairs"));
  o.caixa(-1, 2, 7, 1, 5, 7, ouro);
  o.caixa(-2, 1, 8, 2, 7, 8, B_("red_wool", "wool"));
  o.bloco(-3, 1, 6, B_("chest"));
  o.bloco(3, 1, 6, B_("bookshelf"));
  o.bloco(0, 8, 6, B_("lantern"));
  yield;
}

export function* gerarCidade(o, nacao, semente) {
  const m = nacao.materiais;
  const rnd = rngDe(semente);
  const ar = AR();
  const muro = perm(m.muro), torre = perm(m.torre), telhado = perm(m.telhado), madeira = perm(m.madeira);
  const la = perm(m.la), destaque = perm(m.destaque), chaoRua = perm(m.chao);
  const grama = perm(["minecraft:grass_block", "minecraft:grass"]), base = perm(["minecraft:stone"]);
  const luz = perm(["minecraft:lantern"]), cerca = perm(["minecraft:spruce_fence", "minecraft:oak_fence", "minecraft:fence"]);
  const R = 46, W = 44;
  // terreno plano
  for (let y = -6; y <= -1; y++) {
    o.caixa(-R, y, -R, R, y, R, y === -1 ? grama : base);
    yield;
  }
  for (let y = 0; y <= 34; y++) {
    o.caixa(-R, y, -R, R, y, R, ar);
    if (y % 3 === 0) yield;
  }
  // ruas: avenidas em cruz, anel interno e praça do castelo
  o.caixa(-2, -1, -R, 2, -1, R, chaoRua);
  o.caixa(-R, -1, -2, R, -1, 2, chaoRua);
  o.oca(-40, -1, -40, 40, -1, 40, chaoRua);
  o.oca(-39, -1, -39, 39, -1, 39, chaoRua);
  o.oca(-16, -1, -16, 16, -1, 16, chaoRua);
  o.oca(-17, -1, -17, 17, -1, 17, chaoRua);
  yield;
  // muralha (2 de espessura) com ameias e passarela
  for (const t of [W, W - 1]) o.oca(-t, 0, -t, t, 7, t, muro);
  for (let i = -W; i <= W; i += 2) {
    for (const [x, z] of [[i, -W], [i, W], [-W, i], [W, i]]) o.bloco(x, 8, z, muro);
  }
  yield;
  // portões (5 de largura) com arco e estandartes
  for (const [gx, gz, ex, ez] of [[0, -W, 1, 0], [0, W, 1, 0], [-W, 0, 0, 1], [W, 0, 0, 1]]) {
    const dx = gz !== 0 ? 0 : 1, dz = gx !== 0 ? 0 : 1;
    o.caixa(gx - ex * 2 - dx, 0, gz - ez * 2 - dz, gx + ex * 2 + dx, 4, gz + ez * 2 + dz, ar);
    // torres do portão
    for (const s of [-1, 1]) {
      const tx = gx + ex * 5 * s, tz = gz + ez * 5 * s;
      o.caixa(tx - 2, 0, tz - 2, tx + 2, 11, tz + 2, torre);
      o.caixa(tx - 1, 1, tz - 1, tx + 1, 10, tz + 1, ar);
      for (const [a, b] of [[-2, -2], [2, -2], [-2, 2], [2, 2]]) o.bloco(tx + a, 12, tz + b, torre);
      o.caixa(tx - ex * 0 - dx * 0, 6, tz, tx, 9, tz, la);
    }
    o.caixa(gx - ex * 3, 5, gz - ez * 3, gx + ex * 3, 6, gz + ez * 3, torre);
    o.bloco(gx + ex * 3, 3, gz + ez * 3 + (gz === 0 ? 0 : 0), luz);
    yield;
  }
  // torres de canto
  for (const [cx, cz] of [[-W, -W], [W, -W], [-W, W], [W, W]]) {
    o.caixa(cx - 3, 0, cz - 3, cx + 3, 13, cz + 3, torre);
    o.caixa(cx - 2, 1, cz - 2, cx + 2, 12, cz + 2, ar);
    for (let k = 0; k <= 4; k++) o.caixa(cx - 4 + k, 14 + k, cz - 4 + k, cx + 4 - k, 14 + k, cz + 4 - k, telhado);
    o.bloco(cx, 19, cz, destaque);
    yield;
  }
  if (nacao.id === "solcardia") yield* palacioSol(o, rnd);
  else {
  // castelo: muralha interna, torres e torre de menagem com sala do trono
  o.oca(-14, 0, -14, 14, 9, 14, torre);
  for (let i = -14; i <= 14; i += 2) for (const [x, z] of [[i, -14], [i, 14], [-14, i], [14, i]]) o.bloco(x, 10, z, torre);
  o.caixa(-2, 0, -14, 2, 4, -14, ar);
  o.caixa(-15, -1, -15, 15, -1, 15, perm(["minecraft:polished_andesite", "minecraft:stone_bricks"]));
  for (const [cx, cz] of [[-14, -14], [14, -14], [-14, 14], [14, 14]]) {
    o.caixa(cx - 2, 0, cz - 2, cx + 2, 15, cz + 2, torre);
    for (let k = 0; k <= 3; k++) o.caixa(cx - 3 + k, 16 + k, cz - 3 + k, cx + 3 - k, 16 + k, cz + 3 - k, telhado);
  }
  yield;
  o.caixa(-8, 0, -7, 8, 16, 9, torre);
  o.caixa(-7, 0, -6, 7, 9, 8, ar); // salão
  o.caixa(-7, 10, -6, 7, 15, 8, ar); // andar de cima
  o.caixa(-7, 10, -6, 7, 10, 8, madeira);
  for (let i = -8; i <= 8; i += 2) for (const [x, z] of [[i, -7], [i, 9]]) o.bloco(x, 17, z, torre);
  for (const z of [-7, 9]) for (let x = -8; x <= 8; x += 2) o.bloco(x, 17, z, torre);
  // torre central com telhado
  o.caixa(-3, 17, -1, 3, 25, 5, torre);
  for (let k = 0; k <= 4; k++) o.caixa(-4 + k, 26 + k, -2 + k, 4 - k, 26 + k, 6 - k, telhado);
  o.bloco(0, 31, 2, destaque);
  // porta e janelas do salão
  o.caixa(-1, 0, -7, 1, 3, -7, ar);
  for (const x of [-6, -3, 3, 6]) o.caixa(x, 3, -7, x, 6, -7, perm(["minecraft:glass_pane", "minecraft:glass"]));
  for (const z of [-3, 1, 5]) for (const x of [-8, 8]) o.caixa(x, 3, z, x, 6, z, perm(["minecraft:glass_pane", "minecraft:glass"]));
  // brasão sobre a porta
  o.caixa(-2, 9, -8, 2, 13, -8, la);
  o.caixa(-1, 10, -8, 1, 12, -8, destaque);
  o.bloco(0, 11, -8, la);
  yield;
  // sala do trono: tapete, colunas, estandartes e trono
  o.caixa(-1, 0, -6, 1, 0, 6, perm([m.la[0].replace("wool", "carpet"), "minecraft:red_carpet", "minecraft:carpet"]));
  for (const z of [-4, 0, 4]) {
    for (const x of [-5, 5]) {
      o.caixa(x, 0, z, x, 8, z, torre);
      o.caixa(x, 4, z + (x < 0 ? 0 : 0), x, 7, z, la);
      o.bloco(x + (x < 0 ? 1 : -1), 6, z, luz);
    }
  }
  o.caixa(-2, 0, 6, 2, 0, 8, perm(["minecraft:polished_andesite", "minecraft:stone_bricks"]));
  o.caixa(-1, 1, 7, 1, 1, 7, destaque);
  o.bloco(0, 1, 6, perm([`${m.madeira[0].replace("planks", "stairs")}`, "minecraft:oak_stairs"]));
  o.caixa(-1, 2, 8, 1, 4, 8, destaque);
  o.caixa(-3, 0, 8, 3, 7, 8, la);
  o.caixa(-1, 2, 8, 1, 5, 8, destaque);
  o.bloco(-3, 1, 7, perm(["minecraft:chest"]));
  o.bloco(3, 1, 7, perm(["minecraft:bookshelf"]));
  for (const x of [-6, 6]) o.bloco(x, 8, 2, perm(["minecraft:lantern"]));
  yield;
  // pátio do castelo: poço e jardim
  const agua = perm(["minecraft:water"]);
  o.oca(-12, 0, 10, -10, 0, 12, muro);
  o.bloco(-11, -1, 11, agua);
  for (const [x, z] of [[11, 11], [11, -11], [-11, -11]]) o.bloco(x, 0, z, perm(["minecraft:oak_leaves", "minecraft:azalea_leaves", "minecraft:leaves"]));
  yield;
  }
  // bairros: casas dos quatro quadrantes e das laterais
  const lotes = [];
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) {
    for (const [a, b] of [[22, 22], [32, 22], [22, 32], [32, 32]]) lotes.push({ x: sx * a, z: sz * b, porta: { x: 0, z: -sz } });
    for (const a of [23, 33]) lotes.push({ x: sx * a, z: sz * 8, porta: { x: 0, z: -sz } });
    for (const b of [23, 33]) lotes.push({ x: sx * 8, z: sz * b, porta: { x: -sx, z: 0 } });
  }
  const papeis = ["casa", "casa", "casa", "taverna", "ferraria", "padaria", "herbanaria", "escriba", "tecela", "casa", "casa"];
  const casasCidade = [];
  for (const [k, c] of lotes.entries()) {
    if (c.x === 8 && c.z < 0) continue; // espaço do mercado
    const papel = k < 7 ? papeis[3 + k] || "casa" : escolherDe(rnd, papeis);
    const info = yield* casaMedieval(o, { x: c.x, y: 0, z: c.z, porta: c.porta }, nacao.id, papel, rnd, 4, 3);
    if (info.placa && info.nome) placa(o.dim, o.abs(info.placa.pos.x, 0, info.placa.pos.z), info.placa.frente, `§l${info.nome}`);
    casasCidade.push(info);
    yield;
  }
  CIDADE_CASAS.length = 0;
  CIDADE_CASAS.push(...casasCidade);
  // mercado na avenida norte
  const cores = ["minecraft:red_wool", "minecraft:yellow_wool", "minecraft:white_wool", "minecraft:light_blue_wool"];
  for (const [k, z] of [-22, -28, -34].entries()) {
    for (const x0 of [4]) {
      for (const [dx, dz] of [[0, 0], [3, 0], [0, 3], [3, 3]]) o.caixa(x0 + dx, 0, z + dz, x0 + dx, 2, z + dz, cerca);
      o.caixa(x0, 3, z, x0 + 3, 3, z + 3, perm([cores[(k + 1) % cores.length], "minecraft:wool"]));
      o.bloco(x0 + 1, 0, z + 1, perm(["minecraft:barrel", "minecraft:chest"]));
      o.bloco(x0 + 2, 0, z + 2, perm(["minecraft:composter", "minecraft:crafting_table"]));
    }
  }
  yield;
  // postes de luz nas avenidas
  for (let k = 20; k <= 40; k += 6) {
    for (const [x, z] of [[3, k], [-3, k], [3, -k], [-3, -k], [k, 3], [k, -3], [-k, 3], [-k, -3]]) {
      if (o.tipo(x, 0, z) !== "minecraft:air") continue;
      o.caixa(x, 0, z, x, 2, z, cerca);
      o.bloco(x, 3, z, luz);
    }
  }
  yield;
}

// ---------------------------------------------------------------------------
// Reinos além do véu: arenas isoladas por névoa e barreiras invisíveis
// ---------------------------------------------------------------------------

export const REINO_CHEGADA = { x: 0, y: 1, z: -30 };
export const REINO_RETORNO = { x: 0, y: 0, z: -33 };
export const REINO_ELOWEN = { x: 14, y: 0, z: 14 };

/** @param {Obra} o */
export function* gerarReino(o, reino) {
  const R = 40;
  const ar = AR();
  const id = reino.id;
  const rnd = rngDe(id.length * 7919);
  const chaoP = perm(reino.chao), baseP = perm(reino.base), pedraP = perm(reino.pedra);
  const barreira = perm(["minecraft:barrier", "minecraft:invisible_bedrock", "minecraft:glass"]);
  const ondas = (x, z) => Math.sin(x * 0.17 + id.length) * 1.4 + Math.cos(z * 0.13) * 1.6 + Math.sin((x + z) * 0.07) * 1.2;
  for (let y = -12; y <= 44; y++) {
    o.caixa(-R, y, -R, R, y, R, y < -1 ? baseP : ar);
    if (y % 3 === 0) yield;
  }
  // relevo
  for (let x = -R + 1; x < R; x++) {
    for (let z = -R + 1; z < R; z++) {
      const d = Math.hypot(x, z);
      let h = Math.round(ondas(x, z));
      if (d < 9) h = 0;
      if (Math.abs(x) <= 2 && z < -8) h = 0; // caminho da chegada
      if (reino.agua && d > 31) {
        o.caixa(x, -3, z, x, -1, z, perm(["minecraft:water"]));
        continue;
      }
      if (h > 0) o.caixa(x, -1, z, x, h - 1, z, baseP);
      o.bloco(x, h - 1, z, chaoP);
      if (h < -1) o.caixa(x, h, z, x, -1, z, ar);
    }
    if (x % 4 === 0) yield;
  }
  // paisagem de cada reino
  for (let k = 0; k < 40; k++) {
    const x = Math.floor(rnd() * 70) - 35, z = Math.floor(rnd() * 70) - 35;
    if (Math.hypot(x, z) < 11 || (Math.abs(x) <= 3 && z < -8)) continue;
    const h = Math.max(0, Math.round(ondas(x, z)));
    if (id === "brumas") {
      if (Math.hypot(x, z) > 30) continue;
      // árvores mortas e ruínas ilvanas
      if (k % 3 === 0) {
        o.caixa(x, h, z, x + 2, h, z, perm(["minecraft:mossy_stone_bricks", "minecraft:stone_bricks"]));
        o.caixa(x, h, z, x, h + 3, z, perm(["minecraft:mossy_stone_bricks", "minecraft:stone_bricks"]));
        o.caixa(x + 2, h, z, x + 2, h + 2 + (k % 2), z, perm(["minecraft:cracked_stone_bricks", "minecraft:stone_bricks"]));
      } else {
        const alt = 4 + Math.floor(rnd() * 4);
        o.caixa(x, h, z, x, h + alt, z, perm(["minecraft:dark_oak_log", "minecraft:log2", "minecraft:log"]));
        o.bloco(x + 1, h + alt - 1, z, perm(["minecraft:dark_oak_log", "minecraft:log2", "minecraft:log"]));
        o.bloco(x - 1, h + alt - 2, z, perm(["minecraft:dark_oak_log", "minecraft:log2", "minecraft:log"]));
      }
    } else if (id === "cinzas") {
      if (k % 4 === 0) {
        o.caixa(x - 1, h - 1, z - 1, x + 1, h - 1, z + 1, perm(["minecraft:lava"]));
      } else {
        const alt = 3 + Math.floor(rnd() * 7);
        o.caixa(x, h, z, x, h + alt, z, perm(["minecraft:basalt", "minecraft:blackstone"]));
        if (k % 3 === 0) o.bloco(x, h + alt + 1, z, perm(["minecraft:magma", "minecraft:magma_block"]));
      }
    } else {
      // espinhos de gelo
      const alt = 4 + Math.floor(rnd() * 9);
      for (let y = 0; y < alt; y++) {
        const r = y < alt / 3 ? 1 : 0;
        o.caixa(x - r, h + y, z - r, x + r, h + y, z + r, perm(y % 4 === 0 ? ["minecraft:blue_ice", "minecraft:packed_ice"] : ["minecraft:packed_ice"]));
      }
    }
    if (k % 4 === 0) yield;
  }
  // arena central
  for (let x = -9; x <= 9; x++) for (let z = -9; z <= 9; z++) {
    const d = Math.hypot(x, z);
    if (d <= 9) o.bloco(x, -1, z, d > 8 ? pedraP : chaoP);
  }
  for (let a = 0; a < 8; a++) {
    const ang = (a / 8) * Math.PI * 2;
    const x = Math.round(Math.cos(ang) * 9), z = Math.round(Math.sin(ang) * 9);
    o.caixa(x, 0, z, x, 4, z, pedraP);
    o.bloco(x, 5, z, perm(id === "gelo" ? ["minecraft:soul_lantern", "minecraft:lantern"] : id === "cinzas" ? ["minecraft:magma", "minecraft:magma_block"] : ["minecraft:soul_lantern", "minecraft:lantern"]));
  }
  yield;
  // casebre de Elowen na Ilha das Brumas
  if (id === "brumas") {
    const e = REINO_ELOWEN;
    const tabua = perm(["minecraft:spruce_planks", "minecraft:planks"]);
    o.caixa(e.x - 3, -1, e.z - 3, e.x + 3, -1, e.z + 3, tabua);
    o.oca(e.x - 3, 0, e.z - 3, e.x + 3, 3, e.z + 3, tabua);
    o.caixa(e.x - 3, 0, e.z - 3, e.x - 1, 2, e.z - 3, ar);
    for (let k = 0; k <= 4; k++) o.caixa(e.x - 4 + k, 4 + k, e.z - 4, e.x + 4 - k, 4 + k, e.z + 4, perm(["minecraft:dark_oak_planks", "minecraft:planks"]));
    o.bloco(e.x + 2, 0, e.z + 2, perm(["minecraft:campfire"]));
    o.bloco(e.x - 2, 0, e.z + 2, perm(["minecraft:red_bed", "minecraft:hay_block"]));
    o.bloco(e.x, 3, e.z, perm(["minecraft:lantern"]));
  }
  // plataforma de chegada e Pedra do Retorno
  const r = REINO_RETORNO;
  o.caixa(r.x - 3, -1, r.z - 2, r.x + 3, -1, r.z + 5, perm(["minecraft:polished_deepslate", "minecraft:stone_bricks"]));
  o.caixa(r.x - 3, 0, r.z - 2, r.x + 3, 6, r.z + 5, ar);
  o.bloco(r.x, -1, r.z, perm(["minecraft:crying_obsidian", "minecraft:obsidian"]));
  for (const [dx, dz] of [[-2, -1], [2, -1], [-2, 1], [2, 1]]) {
    o.caixa(r.x + dx, 0, r.z + dz, r.x + dx, 3, r.z + dz, perm(["minecraft:amethyst_block", "minecraft:purpur_block"]));
    o.bloco(r.x + dx, 4, r.z + dz, perm(["minecraft:end_rod", "minecraft:soul_lantern"]));
  }
  yield;
  // barreira invisível: paredes e teto
  o.oca(-R, -12, -R, R, 44, R, barreira);
  for (let x = -R; x <= R; x += 16) o.caixa(x, 44, -R, Math.min(R, x + 15), 44, R, barreira);
  yield;
}

// ---------------------------------------------------------------------------
// Fortaleza na montanha (Escola do Lobo): montanha nevada, túnel na base,
// salão escavado na rocha, escada em espiral por dentro e a fortaleza no cume.
// ---------------------------------------------------------------------------

export const MONTANHA = { raio: 63, topo: 54, plato: 27, poco: { x: 13, z: -3 } };

/** Altura da montanha (relativa à base) numa coluna; -1 fora dela. */
export function alturaMontanha(x, z) {
  const d = Math.hypot(x, z) / MONTANHA.raio;
  if (d > 1) return -1;
  const pl = MONTANHA.plato / MONTANHA.raio;
  if (d <= pl) return MONTANHA.topo - 1;
  const t = (d - pl) / (1 - pl);
  // encostas côncavas, cristas que descem do cume e penhascos irregulares
  const curva = Math.pow(1 - t, 1.55);
  const ang = Math.atan2(z, x);
  const cristas = Math.pow(Math.abs(Math.sin(ang * 3.5 + 0.7)), 3) * 7 * Math.sin(Math.PI * Math.min(1, t * 1.2));
  const ruido = Math.sin(x * 0.23) * 1.8 + Math.cos(z * 0.19) * 2.0 + Math.sin((x - z) * 0.11) * 2.6 + Math.cos((x + z) * 0.31) * 1.2;
  return Math.max(0, Math.round((MONTANHA.topo - 1) * curva + cristas + ruido * Math.sin(Math.PI * t)));
}

/** @param {Obra} o @param {Obra} topo */
export function* gerarMontanha(o, topo, esc) {
  const { raio: RM, topo: HT, poco } = MONTANHA;
  const ar = AR();
  const pedra = perm(["minecraft:stone"]), andesito = perm(["minecraft:andesite", "minecraft:stone"]);
  const neveB = perm(["minecraft:snow", "minecraft:snow_block"]), camada = perm(["minecraft:snow_layer", "minecraft:snow"]);
  const grama = perm(["minecraft:grass_block", "minecraft:grass"]), cascalho = perm(["minecraft:gravel"]);
  const tijolo = perm(["minecraft:stone_bricks", "minecraft:stonebrick"]), musgo = perm(["minecraft:mossy_stone_bricks", "minecraft:mossy_cobblestone"]);
  const luz = perm(["minecraft:lantern"]), corrente = perm(["minecraft:chain"]);
  const degrau = perm(["minecraft:polished_andesite", "minecraft:stone_bricks"]);
  const la = perm([`minecraft:${esc.la}_wool`, "minecraft:wool"]);
  const rnd = rngDe(4711);

  // 1. o corpo da montanha, coluna a coluna
  for (let x = -RM; x <= RM; x++) {
    for (let z = -RM; z <= RM; z++) {
      const h = alturaMontanha(x, z);
      if (h < 0) continue;
      o.caixa(x, -6, z, x, h, z, pedra);
      if (((x * 73856093) ^ (z * 19349663)) % 7 === 0) o.caixa(x, Math.max(0, h - 4), z, x, h - 1, z, andesito);
      const ingreme = Math.abs(alturaMontanha(x + 1, z) - alturaMontanha(x - 1, z)) + Math.abs(alturaMontanha(x, z + 1) - alturaMontanha(x, z - 1)) > 5;
      if (ingreme && h < MONTANHA.topo - 1) {
        o.bloco(x, h, z, (x + z) % 4 === 0 ? andesito : pedra); // rocha exposta nos penhascos
      } else if (h >= 30) {
        o.bloco(x, h, z, neveB);
        o.bloco(x, h + 1, z, camada);
      } else if (h >= 14) o.bloco(x, h, z, (x + z) % 3 === 0 ? cascalho : pedra);
      else o.bloco(x, h, z, grama);
      if (h < HT - 1) o.caixa(x, h + 2, z, x, HT + 1, z, ar);
    }
    if (x % 2 === 0) yield;
  }
  // pinheiros nas encostas baixas
  for (let k = 0; k < 60; k++) {
    const a = rnd() * Math.PI * 2, d = RM * (0.62 + rnd() * 0.33);
    const x = Math.round(Math.cos(a) * d), z = Math.round(Math.sin(a) * d);
    if (Math.abs(x) <= 6 && z < 0) continue; // entrada do túnel
    const h = alturaMontanha(x, z);
    if (h < 0 || h > 20) continue;
    const alt = 5 + Math.floor(rnd() * 4);
    o.caixa(x, h + 1, z, x, h + alt, z, perm(["minecraft:spruce_log", "minecraft:log"]));
    for (let y = 2; y <= alt; y++) {
      const r = Math.max(0, Math.floor((alt - y) / 2));
      if ((y + k) % 2 === 0 || r === 0) o.caixa(x - r, h + y + 1, z - r, x + r, h + y + 1, z + r, perm(["minecraft:spruce_leaves", "minecraft:leaves"]));
    }
    o.bloco(x, h + 1, z, perm(["minecraft:spruce_log", "minecraft:log"]));
    if (k % 6 === 0) yield;
  }
  yield;

  // 2. túnel de entrada (portão na base, lado -z), com arcos de pedra e lanternas
  for (let z = -RM - 2; z <= -14; z++) {
    o.caixa(-2, 0, z, 2, 4, z, ar);
    o.caixa(-2, -1, z, 2, -1, z, z % 5 === 0 ? musgo : degrau);
    if (alturaMontanha(0, z) >= 6 && z % 6 === 0) {
      o.caixa(-3, 0, z, -3, 5, z, tijolo);
      o.caixa(3, 0, z, 3, 5, z, tijolo);
      o.caixa(-3, 5, z, 3, 5, z, tijolo);
      o.bloco(-2, 3, z, luz);
      o.bloco(2, 3, z, luz);
    }
  }
  // portal esculpido na rocha
  let zp = -RM;
  while (zp < -14 && alturaMontanha(0, zp) < 7) zp++;
  o.caixa(-5, 0, zp - 1, 5, 8, zp, tijolo);
  o.caixa(-2, 0, zp - 1, 2, 4, zp, ar);
  o.caixa(-1, 5, zp - 1, 1, 5, zp - 1, perm(["minecraft:iron_bars"]));
  esc.sigilo.forEach((linha, j) => {
    for (let i = 0; i < 5; i++) if (linha[i] === "X") o.bloco(i - 2, 9 - j + 3, zp - 1, la);
  });
  for (const x of [-4, 4]) {
    o.caixa(x, 1, zp - 2, x, 3, zp - 2, corrente);
    o.bloco(x, 0, zp - 2, luz);
  }
  yield;

  // 3. Salão do Uivo: caverna escavada sob o cume
  const cx = 2, cz = -6;
  for (let x = -16; x <= 20; x++) {
    for (let z = -20; z <= 9; z++) {
      for (let y = 0; y <= 11; y++) {
        const e = ((x - cx) / 17) ** 2 + ((z - cz) / 14) ** 2 + ((y - 1) / 11) ** 2;
        if (e <= 1 + Math.sin(x * 0.7 + z * 0.5) * 0.04) o.bloco(x, y, z, ar);
      }
    }
    yield;
  }
  o.caixa(-12, -1, -17, 16, -1, 5, degrau);
  // colunas, braseiros e estátuas de lobo
  for (const [x, z] of [[-8, -14], [12, -14], [-8, 2], [12, 2]]) {
    o.caixa(x, 0, z, x, 9, z, tijolo);
    o.bloco(x, 4, z - 1, luz);
    o.bloco(x, 4, z + 1, luz);
  }
  for (const sx of [-1, 1]) {
    const x = cx + sx * 7, z = -16;
    o.caixa(x - 1, 0, z, x + 1, 0, z + 2, tijolo);
    o.caixa(x, 1, z, x, 3, z + 2, perm(["minecraft:light_gray_wool", "minecraft:wool"]));
    o.bloco(x, 4, z, perm(["minecraft:light_gray_wool", "minecraft:wool"]));
    o.bloco(x, 3, z - 1, perm(["minecraft:gray_wool", "minecraft:wool"]));
  }
  o.bloco(cx, 0, -6, perm(["minecraft:campfire"]));
  for (const [x, z] of [[cx - 2, -6], [cx + 2, -6], [cx, -8], [cx, -4]]) o.bloco(x, 0, z, perm(["minecraft:spruce_log", "minecraft:log"]));
  o.bloco(-10, 0, -6, perm(["minecraft:anvil"]));
  o.bloco(-10, 0, -5, perm(["minecraft:smithing_table", "minecraft:crafting_table"]));
  o.bloco(-10, 0, -7, perm(["minecraft:blast_furnace", "minecraft:furnace"]));
  o.bloco(-10, 0, -3, perm(["minecraft:grindstone", "minecraft:crafting_table"]));
  for (const [x, z] of [[-6, -18], [10, -18], [-12, -6], [17, -6], [2, 6]]) o.caixa(x, 7, z, x, 8, z, corrente), o.bloco(x, 6, z, luz);
  yield;

  // 4. Escada em espiral escavada até o cume
  const anel = [];
  for (let x = -6; x <= 6; x++) for (let z = -6; z <= 6; z++) {
    const d = Math.hypot(x, z);
    if (d > 2.5 && d <= 5.5) anel.push([x, z, Math.atan2(z, x)]);
  }
  anel.sort((a, b) => a[2] - b[2]);
  for (let y = 0; y <= HT; y++) {
    for (let x = -6; x <= 6; x++) for (let z = -6; z <= 6; z++) {
      const d = Math.hypot(x, z);
      if (d <= 5.6) o.bloco(poco.x + x, y, poco.z + z, d <= 2.4 ? tijolo : ar);
    }
    if (y % 6 === 3) o.bloco(poco.x + 3, y, poco.z, luz);
    if (y % 2 === 0) yield;
  }
  for (let i = 0; ; i++) {
    const [x, z] = anel[i % anel.length];
    const y = Math.floor(i / 3);
    if (y >= HT) break;
    o.bloco(poco.x + x, y - 1 < 0 ? -1 : y - 1, poco.z + z, degrau);
    o.bloco(poco.x + x, y, poco.z + z, degrau);
  }
  yield;

  // 5. Mirante: galeria lateral até um balcão na encosta leste
  for (let x = poco.x + 5; x <= RM; x++) {
    const h = alturaMontanha(x, poco.z);
    o.caixa(x, 24, poco.z - 1, x, 27, poco.z + 1, ar);
    o.caixa(x, 23, poco.z - 1, x, 23, poco.z + 1, degrau);
    if (h < 24) {
      // balcão ao ar livre
      o.caixa(x, 23, poco.z - 3, x + 4, 23, poco.z + 3, degrau);
      o.caixa(x, 24, poco.z - 3, x + 4, 28, poco.z + 3, ar);
      for (let k = 0; k <= 4; k++) {
        o.bloco(x + k, 24, poco.z - 3, perm(["minecraft:spruce_fence", "minecraft:fence"]));
        o.bloco(x + k, 24, poco.z + 3, perm(["minecraft:spruce_fence", "minecraft:fence"]));
      }
      o.caixa(x + 4, 24, poco.z - 3, x + 4, 24, poco.z + 3, perm(["minecraft:spruce_fence", "minecraft:fence"]));
      o.bloco(x + 4, 25, poco.z - 3, luz);
      o.bloco(x + 4, 25, poco.z + 3, luz);
      break;
    }
  }
  yield;

  // 6. a fortaleza no cume
  yield* gerarFortaleza(topo, esc);
  // a fundação da fortaleza tapou o alto do poço: reabre e refaz os últimos degraus
  for (let y = HT - 12; y <= HT - 1; y++) {
    for (let x = -6; x <= 6; x++) for (let z = -6; z <= 6; z++) {
      const d = Math.hypot(x, z);
      if (d <= 5.6) o.bloco(poco.x + x, y, poco.z + z, d <= 2.4 ? tijolo : ar);
    }
  }
  for (let i = 0; ; i++) {
    const [x, z] = anel[i % anel.length];
    const y = Math.floor(i / 3);
    if (y >= HT) break;
    if (y >= HT - 13) {
      o.bloco(poco.x + x, y - 1, poco.z + z, degrau);
      o.bloco(poco.x + x, y, poco.z + z, degrau);
    }
  }
  // parapeito ao redor da boca do poço, com uma abertura
  const ultimo = anel[(3 * (HT - 1) + 2) % anel.length];
  for (let x = -6; x <= 6; x++) for (let z = -6; z <= 6; z++) {
    const d = Math.hypot(x, z);
    if (d > 4.6 && d <= 5.6 && Math.hypot(x - ultimo[0], z - ultimo[1]) > 2.5) topo.bloco(poco.x + x, 0, poco.z + z, perm(["minecraft:spruce_fence", "minecraft:fence"]));
  }
  topo.bloco(poco.x, 1, poco.z, luz);
  // neve sobre o pátio e as muralhas
  for (let k = 0; k < 120; k++) {
    const x = Math.floor(rnd() * 46) - 23, z = Math.floor(rnd() * 46) - 23;
    for (let y = 22; y >= 0; y--) {
      const t = topo.tipo(x, y, z);
      if (t === "minecraft:air") continue;
      if (!t.includes("lantern") && !t.includes("fence") && !t.includes("snow")) topo.bloco(x, y + 1, z, camada);
      break;
    }
  }
  yield;
}
