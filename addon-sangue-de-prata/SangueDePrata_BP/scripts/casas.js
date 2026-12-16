// Casas medievais do continente. Cada casa nasce de um PAPEL (taverna, ferraria, padaria, capela...)
// e de um ESTILO regional; tamanho, andares, telhado, balanço do andar de cima, lado da chaminé,
// janelas e mobília variam de uma para outra, então duas casas raramente saem iguais.
import { BlockPermutation } from "@minecraft/server";

// ---------------------------------------------------------------------------
// Blocos com estado (escadas viradas, portas, camas, lanternas penduradas...)
// ---------------------------------------------------------------------------

const cache = new Map();

/** Tenta cada id com cada conjunto de estados; se nenhum serve, usa o id puro. Sem nenhum id válido, nada é colocado. */
function resolver(ids, estados) {
  const chave = ids.join("|") + "#" + JSON.stringify(estados);
  if (cache.has(chave)) return cache.get(chave);
  let p;
  fora: for (const id of ids) {
    for (const e of [...estados, null]) {
      try {
        p = e ? BlockPermutation.resolve(id, e) : BlockPermutation.resolve(id);
        break fora;
      } catch (err) {
        /* próxima opção */
      }
    }
  }
  cache.set(chave, p);
  return p;
}

const VET = { N: [0, -1], S: [0, 1], E: [1, 0], W: [-1, 0] };
const letra = (x, z) => (z < 0 ? "N" : z > 0 ? "S" : x > 0 ? "E" : "W");
const ENC = {
  escada: (d) => ({ weirdo_direction: { E: 0, W: 1, S: 2, N: 3 }[d] }),
  card: (d) => ({ "minecraft:cardinal_direction": { N: "north", S: "south", E: "east", W: "west" }[d] }),
  dir: (d) => ({ direction: { S: 0, W: 1, N: 2, E: 3 }[d] }),
  porta: (d) => ({ direction: { E: 0, S: 1, W: 2, N: 3 }[d] }),
  alc: (d) => ({ direction: { E: 0, W: 1, S: 2, N: 3 }[d] }),
  face: (d) => ({ facing_direction: { N: 2, S: 3, W: 4, E: 5 }[d] }),
  eixo: (d) => ({ pillar_axis: d === "N" || d === "S" ? "z" : "x" }),
};
const lista = (x) => (Array.isArray(x) ? x : [x]);
/** bloco sem direção */
const S = (ids, extra) => ({ ids: lista(ids), extra });
/** bloco com direção local (N = frente da casa) */
const D = (ids, tipo, dir, extra) => ({ ids: lista(ids), tipo, dir, extra });
const AR = S("minecraft:air");

/** Desenha no sistema local da casa: frente (porta) para -z, opcionalmente espelhada. */
class Planta {
  constructor(o, c, frente, espelho) {
    this.o = o;
    this.c = c;
    this.f = frente;
    this.esp = espelho;
  }
  rot(x, z) {
    const f = this.f;
    if (f.z < 0) return [x, z];
    if (f.z > 0) return [-x, -z];
    if (f.x > 0) return [-z, x];
    return [z, -x];
  }
  xz(x, z) {
    return this.rot(this.esp ? -x : x, z);
  }
  dir(d) {
    const [x, z] = VET[d];
    const [X, Z] = this.xz(x, z);
    return letra(X, Z);
  }
  perm(s) {
    if (!s) return undefined;
    if (!s.tipo) return resolver(s.ids, s.extra ? [s.extra] : []);
    const extra = s.extra || {};
    const cands = [{ ...ENC[s.tipo](this.dir(s.dir)), ...extra }];
    if (s.extra) cands.push(extra);
    return resolver(s.ids, cands);
  }
  rel(x, y, z) {
    const [X, Z] = this.xz(x, z);
    return { x: this.c.x + X, y: this.c.y + y, z: this.c.z + Z };
  }
  b(x, y, z, s) {
    const r = this.rel(x, y, z);
    this.o.bloco(r.x, r.y, r.z, this.perm(s));
  }
  cx(x1, y1, z1, x2, y2, z2, s) {
    const a = this.rel(x1, y1, z1), b = this.rel(x2, y2, z2);
    this.o.caixa(a.x, a.y, a.z, b.x, b.y, b.z, this.perm(s));
  }
  vazio(x, y, z) {
    const r = this.rel(x, y, z);
    return this.o.tipo(r.x, r.y, r.z) === "minecraft:air";
  }
  /** a mesma planta com o centro movido dz blocos para trás */
  deslocar(dz) {
    return new Planta(this.o, this.rel(0, 0, dz), this.f, this.esp);
  }
  /** vetor do mundo para uma direção local */
  mundo(d) {
    const [x, z] = VET[this.dir(d)];
    return { x, z };
  }
}

// ---------------------------------------------------------------------------
// Materiais e estilos regionais
// ---------------------------------------------------------------------------

function madeira(t) {
  const carvalho = t === "oak";
  return {
    tabua: [`minecraft:${t}_planks`, "minecraft:oak_planks"],
    escada: [`minecraft:${t}_stairs`, "minecraft:oak_stairs"],
    laje: [`minecraft:${t}_slab`, "minecraft:oak_slab"],
    cerca: [`minecraft:${t}_fence`, "minecraft:oak_fence"],
    porta: carvalho ? ["minecraft:wooden_door"] : [`minecraft:${t}_door`, "minecraft:wooden_door"],
    alcapao: carvalho ? ["minecraft:trapdoor"] : [`minecraft:${t}_trapdoor`, "minecraft:trapdoor"],
    tronco: [`minecraft:${t}_log`, "minecraft:oak_log"],
  };
}

const TELHADOS = {
  palha: { palha: true, bloco: ["minecraft:hay_block"] },
  carvalho_escuro: { escada: ["minecraft:dark_oak_stairs"], bloco: ["minecraft:dark_oak_planks"] },
  abeto: { escada: ["minecraft:spruce_stairs"], bloco: ["minecraft:spruce_planks"] },
  telha: { escada: ["minecraft:brick_stairs"], bloco: ["minecraft:brick_block"] },
  ardosia: { escada: ["minecraft:deepslate_tile_stairs"], bloco: ["minecraft:deepslate_tiles"] },
  barro: { escada: ["minecraft:mud_brick_stairs"], bloco: ["minecraft:mud_bricks"] },
  mangue: { escada: ["minecraft:mangrove_stairs"], bloco: ["minecraft:mangrove_planks"] },
  mar: { escada: ["minecraft:dark_prismarine_stairs"], bloco: ["minecraft:dark_prismarine"] },
  granito: { escada: ["minecraft:granite_stairs"], bloco: ["minecraft:granite"] },
  turfa: { palha: true, bloco: ["minecraft:moss_block"] },
};

/** Estilo de cada região/nação. "reboco" e "telhados" são sorteados casa a casa. */
export const ESTILOS = {
  campo: {
    base: ["minecraft:cobblestone"], baseEscada: ["minecraft:stone_stairs"], madeira: "oak", viga: ["minecraft:dark_oak_log"],
    reboco: [["minecraft:white_terracotta"], ["minecraft:calcite"], ["minecraft:birch_planks"], ["minecraft:mushroom_stem", "minecraft:white_terracotta"]],
    piso: ["minecraft:spruce_planks"], telhados: ["palha", "palha", "carvalho_escuro", "telha"], chamine: ["minecraft:brick_block"],
    cores: ["red", "yellow", "orange", "brown", "green"], terreoPedra: 0.4,
  },
  floresta: {
    base: ["minecraft:mossy_cobblestone"], baseEscada: ["minecraft:mossy_cobblestone_stairs"], madeira: "spruce", viga: ["minecraft:dark_oak_log"],
    reboco: [["minecraft:spruce_planks"], ["minecraft:stripped_spruce_log"], ["minecraft:mud_bricks"], ["minecraft:white_terracotta"]],
    piso: ["minecraft:dark_oak_planks"], telhados: ["carvalho_escuro", "abeto", "palha"], chamine: ["minecraft:cobblestone"],
    cores: ["green", "brown", "lime", "red"], terreoPedra: 0.6,
  },
  gelo: {
    base: ["minecraft:stone_bricks"], baseEscada: ["minecraft:stone_brick_stairs"], madeira: "spruce", viga: ["minecraft:spruce_log"],
    reboco: [["minecraft:spruce_planks"], ["minecraft:stripped_spruce_log"], ["minecraft:polished_diorite"]],
    piso: ["minecraft:spruce_planks"], telhados: ["ardosia", "abeto", "ardosia"], chamine: ["minecraft:cobbled_deepslate"],
    cores: ["blue", "light_blue", "white", "gray"], terreoPedra: 0.8,
  },
  deserto: {
    base: ["minecraft:sandstone"], baseEscada: ["minecraft:sandstone_stairs"], madeira: "acacia", viga: ["minecraft:cut_sandstone"],
    reboco: [["minecraft:smooth_sandstone"], ["minecraft:white_terracotta"], ["minecraft:smooth_sandstone"]],
    piso: ["minecraft:acacia_planks"], telhados: ["plano"], chamine: ["minecraft:sandstone"], plano: true,
    cores: ["orange", "red", "yellow", "cyan", "white"], terreoPedra: 0,
  },
  costa: {
    base: ["minecraft:stone_bricks"], baseEscada: ["minecraft:stone_brick_stairs"], madeira: "spruce", viga: ["minecraft:stripped_spruce_log"],
    reboco: [["minecraft:birch_planks"], ["minecraft:white_terracotta"], ["minecraft:light_blue_terracotta"]],
    piso: ["minecraft:spruce_planks"], telhados: ["mar", "abeto", "ardosia"], chamine: ["minecraft:stone_bricks"], palafita: true,
    cores: ["blue", "light_blue", "white", "cyan"], terreoPedra: 0,
  },
  pantano: {
    base: ["minecraft:mud_bricks"], baseEscada: ["minecraft:mud_brick_stairs"], madeira: "mangrove", viga: ["minecraft:mangrove_log"],
    reboco: [["minecraft:mangrove_planks"], ["minecraft:mud_bricks"], ["minecraft:packed_mud"]],
    piso: ["minecraft:mangrove_planks"], telhados: ["palha", "palha", "mangue"], chamine: ["minecraft:mud_bricks"], palafita: true,
    cores: ["brown", "green", "gray"], terreoPedra: 0,
  },
  vinhedo: {
    base: ["minecraft:stone_bricks"], baseEscada: ["minecraft:stone_brick_stairs"], madeira: "oak", viga: ["minecraft:stripped_oak_log"],
    reboco: [["minecraft:orange_terracotta"], ["minecraft:yellow_terracotta"], ["minecraft:white_terracotta"], ["minecraft:smooth_sandstone"]],
    piso: ["minecraft:oak_planks"], telhados: ["telha", "telha", "granito"], chamine: ["minecraft:brick_block"],
    cores: ["purple", "magenta", "red", "yellow"], terreoPedra: 0.7,
  },
  nordico: {
    base: ["minecraft:cobblestone"], baseEscada: ["minecraft:stone_stairs"], madeira: "spruce", viga: ["minecraft:spruce_log"],
    reboco: [["minecraft:spruce_planks"], ["minecraft:stripped_spruce_log"], ["minecraft:dark_oak_planks"]],
    piso: ["minecraft:spruce_planks"], telhados: ["turfa", "palha", "abeto"], chamine: ["minecraft:cobblestone"],
    cores: ["red", "blue", "white", "black"], terreoPedra: 0.3,
  },
  // nações (capitais)
  solcardia: {
    base: ["minecraft:sandstone"], baseEscada: ["minecraft:sandstone_stairs"], madeira: "acacia", viga: ["minecraft:stripped_acacia_log"],
    reboco: [["minecraft:smooth_sandstone"], ["minecraft:white_terracotta"]], piso: ["minecraft:acacia_planks"],
    telhados: ["telha", "granito"], chamine: ["minecraft:brick_block"], cores: ["red", "orange", "yellow"], terreoPedra: 0.5,
  },
  brumaria: {
    base: ["minecraft:cobblestone"], baseEscada: ["minecraft:stone_stairs"], madeira: "spruce", viga: ["minecraft:dark_oak_log"],
    reboco: [["minecraft:white_terracotta"], ["minecraft:light_gray_terracotta"], ["minecraft:birch_planks"]], piso: ["minecraft:spruce_planks"],
    telhados: ["ardosia", "carvalho_escuro"], chamine: ["minecraft:stone_bricks"], cores: ["gray", "light_blue", "white"], terreoPedra: 0.6,
  },
  valmora: {
    base: ["minecraft:stone_bricks"], baseEscada: ["minecraft:stone_brick_stairs"], madeira: "spruce", viga: ["minecraft:spruce_log"],
    reboco: [["minecraft:white_terracotta"], ["minecraft:calcite"], ["minecraft:spruce_planks"]], piso: ["minecraft:spruce_planks"],
    telhados: ["ardosia", "ardosia", "abeto"], chamine: ["minecraft:cobbled_deepslate"], cores: ["blue", "white", "light_blue"], terreoPedra: 0.7,
  },
  tharnvale: {
    base: ["minecraft:mossy_stone_bricks"], baseEscada: ["minecraft:mossy_stone_brick_stairs"], madeira: "dark_oak", viga: ["minecraft:dark_oak_log"],
    reboco: [["minecraft:white_terracotta"], ["minecraft:birch_planks"], ["minecraft:calcite"]], piso: ["minecraft:oak_planks"],
    telhados: ["carvalho_escuro", "palha", "telha"], chamine: ["minecraft:brick_block"], cores: ["green", "lime", "yellow"], terreoPedra: 0.4,
  },
};

const escolher = (rnd, l) => l[Math.floor(rnd() * l.length)];

function materiais(estilo, rnd) {
  const e = ESTILOS[estilo] || ESTILOS.campo;
  const W = madeira(e.madeira);
  const t = escolher(rnd, e.telhados);
  const cor = escolher(rnd, e.cores);
  const W2 = madeira(escolher(rnd, [e.madeira, e.madeira, "spruce", "dark_oak", "birch", "oak"]));
  W.porta = W2.porta;
  W.alcapao = W2.alcapao;
  return {
    e, W, cor, plano: !!e.plano, palafita: !!e.palafita,
    base: S(e.base), baseEscada: e.baseEscada,
    reboco: S(escolher(rnd, e.reboco)),
    viga: e.viga, piso: S(e.piso), chamine: S(e.chamine),
    telhado: TELHADOS[t] || null,
    terreoPedra: rnd() < e.terreoPedra,
  };
}

// ---------------------------------------------------------------------------
// Peças de construção
// ---------------------------------------------------------------------------

const vigaV = (m) => S(m.viga, { pillar_axis: "y" });

/** Paredes de um andar em enxaimel: esteios nos cantos, frechal no topo e montantes a cada 2 blocos. */
function paredes(P, m, hw, hd, y1, y2, ench, montantes) {
  P.cx(-hw, y1, -hd, hw, y2 - 1, -hd, ench);
  P.cx(-hw, y1, hd, hw, y2 - 1, hd, ench);
  P.cx(-hw, y1, -hd, -hw, y2 - 1, hd, ench);
  P.cx(hw, y1, -hd, hw, y2 - 1, hd, ench);
  for (const [x, z] of [[-hw, -hd], [hw, -hd], [-hw, hd], [hw, hd]]) P.cx(x, y1, z, x, y2, z, vigaV(m));
  P.cx(-hw + 1, y2, -hd, hw - 1, y2, -hd, D(m.viga, "eixo", "E"));
  P.cx(-hw + 1, y2, hd, hw - 1, y2, hd, D(m.viga, "eixo", "E"));
  P.cx(-hw, y2, -hd + 1, -hw, y2, hd - 1, D(m.viga, "eixo", "N"));
  P.cx(hw, y2, -hd + 1, hw, y2, hd - 1, D(m.viga, "eixo", "N"));
  if (!montantes) return;
  for (let x = -hw + 2; x < hw; x += 2) {
    P.cx(x, y1, -hd, x, y2 - 1, -hd, vigaV(m));
    P.cx(x, y1, hd, x, y2 - 1, hd, vigaV(m));
  }
  for (let z = -hd + 2; z < hd; z += 2) {
    P.cx(-hw, y1, z, -hw, y2 - 1, z, vigaV(m));
    P.cx(hw, y1, z, hw, y2 - 1, z, vigaV(m));
  }
}

/** Janela com vidro e venezianas abertas por fora. */
function janela(P, m, x, y, z, lado, venezianas) {
  P.b(x, y, z, S(["minecraft:glass_pane"]));
  if (!venezianas) return;
  // lado: direção local para fora da parede
  const [fx, fz] = VET[lado];
  const ox = x + fx, oz = z + fz;
  if (fx === 0) {
    P.b(ox - 1, y, oz, D(m.W.alcapao, "alc", "E", { open_bit: true }));
    P.b(ox + 1, y, oz, D(m.W.alcapao, "alc", "W", { open_bit: true }));
  } else {
    P.b(ox, y, oz - 1, D(m.W.alcapao, "alc", "S", { open_bit: true }));
    P.b(ox, y, oz + 1, D(m.W.alcapao, "alc", "N", { open_bit: true }));
  }
}

/** Floreira embaixo de uma janela do andar de cima. */
function floreira(P, x, y, z, lado) {
  const [fx, fz] = VET[lado];
  P.b(x + fx, y, z + fz, S(["minecraft:azalea_leaves_flowered", "minecraft:azalea_leaves"], { persistent_bit: true }));
}

/** Telhado de duas águas com beiral de 1 bloco. eixo "x": cumeeira paralela à fachada; "z": empena virada para a rua. */
function telhado(P, m, hw, hd, yE, eixo, emp) {
  const A = eixo === "x" ? hw : hd;
  const B = eixo === "x" ? hd : hw;
  const pt = (a, b) => (eixo === "x" ? [a, b] : [b, a]);
  const sobe = eixo === "x" ? ["S", "N"] : ["E", "W"];
  const T = m.telhado;
  const linha = (b, y, dir) => {
    const [x1, z1] = pt(-(A + 1), b), [x2, z2] = pt(A + 1, b);
    const s = T.palha ? D(T.bloco, "eixo", eixo === "x" ? "E" : "N") : D(T.escada, "escada", dir);
    P.cx(x1, y, z1, x2, y, z2, s);
  };
  let topo = yE;
  for (let k = 0; ; k++) {
    const b1 = -(B + 1) + k, b2 = B + 1 - k, y = yE + k;
    if (b1 > b2) break;
    topo = y;
    if (b1 === b2) {
      const [x1, z1] = pt(-(A + 1), b1), [x2, z2] = pt(A + 1, b1);
      P.cx(x1, y, z1, x2, y, z2, T.palha ? D(T.bloco, "eixo", eixo === "x" ? "E" : "N") : S(T.bloco));
      break;
    }
    linha(b1, y, sobe[0]);
    linha(b2, y, sobe[1]);
    if (k >= 1 && b1 + 1 <= b2 - 1) {
      for (const a of [-A, A]) {
        const [x1, z1] = pt(a, b1 + 1), [x2, z2] = pt(a, b2 - 1);
        P.cx(x1, y, z1, x2, y, z2, emp);
      }
    }
  }
  // janelinha na empena e viga de cumeeira aparente
  if (B >= 3) {
    for (const a of [-A, A]) {
      const [x, z] = pt(a, 0);
      P.b(x, yE + 2, z, S(["minecraft:glass_pane"]));
    }
  }
  return topo;
}

/** Telhado de quatro águas (sem empenas). */
function telhado4(P, m, hw, hd, yE) {
  const T = m.telhado;
  const esc = (d) => (T.palha ? D(T.bloco, "eixo", d === "S" || d === "N" ? "E" : "N") : D(T.escada, "escada", d));
  for (let k = 0; ; k++) {
    const a = hw + 1 - k, b = hd + 1 - k, y = yE + k;
    if (a <= 0 || b <= 0) {
      P.cx(-Math.max(a, 0), y, -Math.max(b, 0), Math.max(a, 0), y, Math.max(b, 0), T.palha ? esc("S") : S(T.bloco));
      return y;
    }
    P.cx(-a, y, -b, a, y, -b, esc("S"));
    P.cx(-a, y, b, a, y, b, esc("N"));
    P.cx(-a, y, -b + 1, -a, y, b - 1, esc("E"));
    P.cx(a, y, -b + 1, a, y, b - 1, esc("W"));
  }
}

/** Objetos espalhados junto às paredes: potes, barris, baús, estantes... cada casa fica com a sua bagunça. */
function enfeitar(c, y, zMax, livres) {
  const { P, xi, zi, rnd } = c;
  const coisas = [
    () => S(["minecraft:decorated_pot", "minecraft:flower_pot"]),
    () => S("minecraft:barrel", { facing_direction: 1 }),
    () => S("minecraft:bookshelf"),
    () => S(["minecraft:composter"]),
    () => S("minecraft:flower_pot"),
    () => S(["minecraft:crafting_table"]),
    () => S(`minecraft:${escolher(rnd, ["white", "brown", "light_gray", c.m.cor])}_wool`),
  ];
  for (let x = -xi; x <= xi; x++) {
    for (let z = -zi; z <= zMax; z++) {
      const borda = Math.abs(x) === xi || z === -zi || z === zMax;
      if (!borda || rnd() > 0.3) continue;
      if (Math.abs(x) <= 1 && z <= -zi + 1) continue; // passagem da porta
      if (livres.some(([lx, lz]) => Math.abs(lx - x) + Math.abs(lz - z) <= 1)) continue;
      if (!P.vazio(x, y, z)) continue;
      // não fecha a passagem: o vizinho de dentro tem de estar livre
      const ix = x === xi ? x - 1 : x === -xi ? x + 1 : x, iz = z === zMax ? z - 1 : z === -zi ? z + 1 : z;
      if (!P.vazio(ix, y, iz)) continue;
      const obj = escolher(rnd, coisas)();
      P.b(x, y, z, obj);
      if (obj.ids[0].includes("barrel") && rnd() < 0.5) P.b(x, y + 1, z, rnd() < 0.5 ? S("minecraft:flower_pot") : S("minecraft:candle", { candles: 1, lit: true }));
    }
  }
}

/** Telhado plano com parapeito (casas do deserto). */
function terraco(P, m, hw, hd, y) {
  P.cx(-hw, y, -hd, hw, y, hd, m.base);
  P.cx(-hw, y + 1, -hd, hw, y + 1, hd, AR);
  for (const [x1, z1, x2, z2] of [[-hw, -hd, hw, -hd], [-hw, hd, hw, hd], [-hw, -hd, -hw, hd], [hw, -hd, hw, hd]]) {
    P.cx(x1, y + 1, z1, x2, y + 1, z2, S([m.e.base[0].replace("sandstone", "sandstone_slab"), "minecraft:sandstone_slab"], { "minecraft:vertical_half": "bottom" }));
  }
  for (const [x, z] of [[-hw, -hd], [hw, -hd], [-hw, hd], [hw, hd]]) P.b(x, y + 1, z, m.base);
  return y + 1;
}

function chamine(P, m, x, z, yTopo) {
  P.cx(x, 0, z, x, yTopo, z, m.chamine);
  P.b(x, yTopo + 1, z, S(["minecraft:campfire"], { extinguished: false }));
}

/** Lareira encostada na parede (x = lado da chaminé). */
function lareira(P, m, xi, z, lado) {
  const x = xi * lado;
  P.b(x, 0, z, D("minecraft:campfire", "card", lado > 0 ? "W" : "E"));
  P.b(x, 1, z, AR);
  P.b(x, 2, z, m.chamine);
  for (const dz of [-1, 1]) P.cx(x, 0, z + dz, x, 1, z + dz, m.chamine);
  P.b(x - lado, 0, z, S(`minecraft:${m.cor}_carpet`));
}

// mobília
const mesa = (P, m, x, y, z) => P.b(x, y, z, S(m.W.laje, { "minecraft:vertical_half": "top" }));
const cadeira = (P, m, x, y, z, costas) => P.b(x, y, z, D(m.W.escada, "escada", costas));
const vela = (P, x, y, z, n) => P.b(x, y, z, S(["minecraft:candle"], { candles: n, lit: true }));
const lanterna = (P, x, y, z) => P.b(x, y, z, S(["minecraft:lantern"], { hanging: true }));
const barril = (P, x, y, z, face) => P.b(x, y, z, face ? D("minecraft:barrel", "face", face) : S("minecraft:barrel", { facing_direction: 1 }));
const bau = (P, x, y, z, frente) => P.b(x, y, z, D("minecraft:chest", "card", frente));
function tapete(P, m, x1, z1, x2, z2, y, cor) {
  for (let x = x1; x <= x2; x++) for (let z = z1; z <= z2; z++) if (P.vazio(x, y, z)) P.b(x, y, z, S(`minecraft:${cor || m.cor}_carpet`));
}
function cama(P, x, y, z, dir) {
  const [dx, dz] = VET[dir];
  P.b(x, y, z, D("minecraft:bed", "dir", dir, { head_piece_bit: false }));
  P.b(x + dx, y, z + dz, D("minecraft:bed", "dir", dir, { head_piece_bit: true }));
}
function escadaMao(P, x, z, y1, y2) {
  for (let y = y1; y <= y2; y++) P.b(x, y, z, D("minecraft:ladder", "face", "N"));
}

// ---------------------------------------------------------------------------
// Interiores por papel. xi/zi: limites internos; "lado" é o lado da chaminé.
// ---------------------------------------------------------------------------

function quarto(c, y, zU) {
  const { P, m, xi } = c;
  cama(P, xi, y, zU - 1, "S");
  if (xi >= 3) cama(P, xi - 2, y, zU - 1, "S");
  else cama(P, 0, y, zU - 1, "S");
  bau(P, -xi + 1, y, zU, "N");
  mesa(P, m, xi, y, zU - 2);
  vela(P, xi, y + 1, zU - 2, 1);
  P.b(-xi, y, -zU, S("minecraft:bookshelf"));
  barril(P, -xi + 1, y, -zU);
  P.b(-xi + 1, y + 1, -zU, S("minecraft:flower_pot"));
  tapete(P, m, -1, -1, 1, 1, y);
  lanterna(P, 0, y + c.alt - 2, 0);
}

const INTERIOR = {
  casa(c) {
    const { P, m, xi, zi, rnd } = c;
    lareira(P, m, xi, 0, 1);
    P.b(-xi, 0, -zi, D(["minecraft:smoker", "minecraft:furnace"], "card", "E"));
    barril(P, -xi, 0, -zi + 1);
    P.b(-xi, 1, -zi + 1, S("minecraft:flower_pot"));
    mesa(P, m, -1, 0, 0);
    if (xi >= 3) mesa(P, m, -2, 0, 0);
    cadeira(P, m, -1, 0, -1, "N");
    cadeira(P, m, -1, 0, 1, "S");
    vela(P, -1, 1, 0, rnd() < 0.5 ? 1 : 2);
    lanterna(P, 0, c.alt - 2, 0);
    if (c.andares > 1) {
      escadaMao(P, -xi, zi, 0, c.alt - 1);
      barril(P, xi, 0, zi);
      P.b(xi - 1, 0, zi, S("minecraft:bookshelf"));
      quarto(c, c.alt, c.zU);
    } else {
      cama(P, -xi, 0, zi - 1, "S");
      bau(P, -xi + 1, 0, zi, "N");
      barril(P, xi, 0, zi);
      P.b(xi, 1, zi, S("minecraft:flower_pot"));
    }
    c.info.trabalho = P.rel(-1, 0, -1);
    c.info.cama = P.rel(xi, c.andares > 1 ? c.alt : 0, zi - 1);
  },
  taverna(c) {
    const { P, m, xi, zi } = c;
    lareira(P, m, xi, -1, -1); // lareira à esquerda
    // balcão em L e barris deitados atrás dele
    const balcao = D(["minecraft:stripped_spruce_log", "minecraft:spruce_log"], "eixo", "E");
    P.cx(1, 0, zi - 2, xi, 0, zi - 2, balcao);
    P.b(1, 0, zi - 1, D(["minecraft:stripped_spruce_log"], "eixo", "N"));
    for (let x = 2; x <= xi; x++) {
      barril(P, x, 0, zi, "N");
      barril(P, x, 1, zi, "N");
    }
    P.b(xi, 0, zi - 1, D("minecraft:chest", "card", "W"));
    for (let x = 2; x <= xi; x++) P.b(x, 1, zi - 2, x % 2 ? S("minecraft:flower_pot") : S(["minecraft:candle"], { candles: 0, lit: true }));
    for (let x = 1; x <= xi; x++) P.b(x, 0, zi - 3, S(m.W.laje, { "minecraft:vertical_half": "bottom" }));
    // mesas do salão
    for (const [tx, tz] of [[-2, -zi + 1], [2, -zi + 1]]) {
      if (Math.abs(tx) > xi - 1) continue;
      mesa(P, m, tx, 0, tz);
      cadeira(P, m, tx - 1, 0, tz, "W");
      cadeira(P, m, tx + 1, 0, tz, "E");
      vela(P, tx, 1, tz, 2);
    }
    mesa(P, m, -1, 0, 1);
    cadeira(P, m, -1, 0, 2, "S");
    cadeira(P, m, -2, 0, 1, "W");
    lanterna(P, -2, c.alt - 2, 0);
    lanterna(P, 2, c.alt - 2, 0);
    tapete(P, m, -1, -zi, 1, -zi + 1, 0, "red");
    // quartos de hóspedes em cima
    escadaMao(P, -xi, zi, 0, c.alt - 1);
    const y = c.alt;
    for (let x = xi; x >= -xi + 2; x -= 2) cama(P, x, y, c.zU - 1, "S");
    for (let x = xi; x >= -xi + 2; x -= 2) P.b(x, y, -c.zU, D("minecraft:chest", "card", "S"));
    tapete(P, m, -xi + 1, -1, xi - 1, 0, y, "red");
    lanterna(P, 0, y + c.alt - 2, 0);
    c.info.trabalho = P.rel(2, 0, zi - 1);
    c.info.cama = P.rel(xi, y, c.zU - 1);
  },
  ferraria(c) {
    const { P, m, xi, zi, hd } = c;
    // metade direita da frente aberta: a oficina
    P.cx(1, 0, -hd, xi, c.alt - 2, -hd, AR);
    P.cx(2, 0, -hd, 2, c.alt - 2, -hd, vigaV(m));
    lareira(P, m, xi, 0, 1);
    P.b(xi, 0, zi, D(["minecraft:blast_furnace", "minecraft:furnace"], "card", "W"));
    P.b(xi - 1, 0, -1, D("minecraft:anvil", "card", "E"));
    P.b(1, 0, zi, D("minecraft:grindstone", "dir", "N", { attachment: "standing" }));
    P.b(0, 0, zi, S(["minecraft:smithing_table"]));
    P.b(1, 0, -zi, S("minecraft:cauldron", { fill_level: 6, cauldron_liquid: "water" }));
    barril(P, xi, 0, -zi + 1);
    P.b(xi, 1, -zi + 1, S("minecraft:chain"));
    // canto de dormir do ferreiro
    cama(P, -xi, 0, zi - 1, "S");
    bau(P, -xi, 0, -zi, "E");
    mesa(P, m, -xi + 1, 0, -zi);
    lanterna(P, 1, c.alt - 2, 0);
    c.info.trabalho = P.rel(xi - 1, 0, 0);
    c.info.cama = P.rel(-xi, 0, zi - 1);
  },
  padaria(c) {
    const { P, m, xi, zi } = c;
    // parede de fornos ao fundo
    const fornos = ["minecraft:smoker", "minecraft:furnace", "minecraft:smoker"];
    for (let i = 0; i < 3 && i < xi; i++) {
      P.b(xi - i, 0, zi, D([fornos[i], "minecraft:furnace"], "card", "N"));
      P.b(xi - i, 1, zi, m.chamine);
    }
    chamine(P, m, c.hw, zi, c.topo + 1);
    // balcão de pães com bolo
    P.cx(1, 0, -zi + 1, xi, 0, -zi + 1, S(m.W.tabua));
    P.b(xi, 1, -zi + 1, S("minecraft:cake"));
    P.b(1, 1, -zi + 1, S("minecraft:flower_pot"));
    P.b(-xi, 0, zi, D("minecraft:hay_block", "eixo", "E"));
    P.b(-xi, 1, zi, D("minecraft:hay_block", "eixo", "N"));
    P.b(-xi + 1, 0, zi, D("minecraft:hay_block", "eixo", "N"));
    P.b(-xi, 0, 0, S("minecraft:composter"));
    barril(P, -xi, 0, -zi);
    barril(P, -xi, 1, -zi);
    mesa(P, m, -1, 0, 0);
    vela(P, -1, 1, 0, 1);
    lanterna(P, 0, c.alt - 2, 0);
    if (c.andares > 1) {
      escadaMao(P, -xi, zi - 1, 0, c.alt - 1);
      quarto(c, c.alt, c.zU);
    }
    c.info.trabalho = P.rel(xi - 1, 0, zi - 1);
    c.info.cama = c.andares > 1 ? P.rel(xi, c.alt, c.zU - 1) : P.rel(0, 0, 0);
  },
  herbanaria(c) {
    const { P, m, xi, zi } = c;
    lareira(P, m, xi, 0, 1);
    P.b(-xi, 0, -zi, S("minecraft:cauldron", { fill_level: 6, cauldron_liquid: "water" }));
    P.b(-xi, 0, -zi + 1, S(m.W.tabua));
    P.b(-xi, 1, -zi + 1, S(["minecraft:brewing_stand"]));
    P.b(-xi, 0, -zi + 2, S("minecraft:bookshelf"));
    P.b(-xi, 1, -zi + 2, S("minecraft:flower_pot"));
    for (const [x, z] of [[-xi, -zi], [xi - 1, -zi], [-xi, -zi + 2]]) P.b(x, c.alt - 2, z, S(["minecraft:azalea_leaves_flowered"], { persistent_bit: true }));
    P.b(xi - 1, 0, zi, S(["minecraft:dried_kelp_block"]));
    P.b(xi, 0, zi, S(["minecraft:dried_kelp_block"]));
    mesa(P, m, 0, 0, 1);
    vela(P, 0, 1, 1, 3);
    cadeira(P, m, 0, 0, 2, "S");
    lanterna(P, 0, c.alt - 2, -1);
    escadaMao(P, -xi, zi, 0, c.alt - 1);
    quarto(c, c.alt, c.zU);
    c.info.trabalho = P.rel(-xi + 1, 0, 0);
    c.info.cama = P.rel(xi, c.alt, c.zU - 1);
  },
  escriba(c) {
    const { P, m, xi, zi } = c;
    for (let x = -xi; x <= xi; x++) if (x !== -xi) P.cx(x, 0, zi, x, 1, zi, S(x % 2 ? "minecraft:bookshelf" : ["minecraft:chiseled_bookshelf", "minecraft:bookshelf"]));
    P.cx(xi, 0, -zi + 1, xi, 1, zi - 1, S("minecraft:bookshelf"));
    P.b(0, 0, 0, D("minecraft:lectern", "card", "N"));
    P.b(-xi, 0, -zi, D(["minecraft:cartography_table"], "card", "N"));
    mesa(P, m, -1, 0, -zi);
    vela(P, -1, 1, -zi, 2);
    cadeira(P, m, -1, 0, -zi + 1, "S");
    lanterna(P, 0, c.alt - 2, 1);
    tapete(P, m, -1, -1, 1, 1, 0, "red");
    escadaMao(P, -xi, zi, 0, c.alt - 1);
    quarto(c, c.alt, c.zU);
    c.info.trabalho = P.rel(0, 0, -1);
    c.info.cama = P.rel(xi, c.alt, c.zU - 1);
  },
  tecela(c) {
    const { P, m, xi, zi } = c;
    lareira(P, m, xi, 0, 1);
    for (let x = -xi; x <= -xi + 1; x++) P.b(x, 0, zi, D("minecraft:loom", "dir", "N"));
    const las = ["red", "yellow", "blue", "white", "green", m.cor];
    for (let i = 0; i < 4; i++) P.b(-xi, i < 2 ? 0 : 1, -zi + (i % 2), S(`minecraft:${las[i]}_wool`));
    for (let x = -xi + 2; x <= 1; x++) P.b(x, 0, zi, S(`minecraft:${las[(x + 4) % las.length]}_wool`));
    tapete(P, m, -1, -1, 1, 1, 0, "orange");
    tapete(P, m, 0, -1, 0, 1, 0, "yellow");
    barril(P, xi, 0, zi);
    lanterna(P, 0, c.alt - 2, 0);
    if (c.andares > 1) {
      escadaMao(P, xi - 1, zi, 0, c.alt - 1);
      quarto(c, c.alt, c.zU);
    } else cama(P, xi - 1, 0, -zi + 1, "N");
    c.info.trabalho = P.rel(-xi + 1, 0, zi - 1);
    c.info.cama = c.andares > 1 ? P.rel(xi, c.alt, c.zU - 1) : P.rel(xi - 1, 0, -zi + 1);
  },
  celeiro(c) {
    const { P, m, xi, zi, hd } = c;
    P.cx(-1, 0, -hd, 1, 2, -hd, AR); // portão largo
    for (let x = -xi; x <= -xi + 2; x++) for (let y = 0; y < (x === -xi ? 3 : 2); y++) P.b(x, y, zi - (x + xi) % 2, D("minecraft:hay_block", "eixo", (x + y) % 2 ? "E" : "N"));
    for (let z = -zi + 1; z <= zi; z++) P.b(xi - 2, 0, z, S(m.W.cerca));
    P.b(xi - 2, 0, 0, AR);
    P.b(xi, 0, zi, S("minecraft:cauldron", { fill_level: 6, cauldron_liquid: "water" }));
    P.b(xi, 0, -zi, S("minecraft:composter"));
    P.cx(-xi, 0, -zi, -xi + 1, 0, -zi, S(["minecraft:coarse_dirt"]));
    lanterna(P, 0, c.alt - 2, 0);
    c.info.trabalho = P.rel(-xi + 1, 0, 0);
    c.info.cama = P.rel(0, 0, 0);
  },
};

// ---------------------------------------------------------------------------
// Casa completa
// ---------------------------------------------------------------------------

const FORMAS = {
  casa: { hw: [3, 4, 4], hd: [3, 3, 4], andares: [1, 2, 2] },
  taverna: { hw: [5], hd: [4], andares: [2] },
  ferraria: { hw: [4], hd: [3], andares: [1] },
  padaria: { hw: [4], hd: [3], andares: [1, 2] },
  herbanaria: { hw: [3], hd: [3], andares: [2] },
  escriba: { hw: [3], hd: [3], andares: [2] },
  tecela: { hw: [4], hd: [3], andares: [1, 2] },
  celeiro: { hw: [5], hd: [4], andares: [1], alto: 6, eixo: "z", semJanelas: true },
};

export const NOMES_CASA = {
  taverna: ["Taverna do Javali Manco", "Estalagem da Caneca Rachada", "Taverna do Corvo Bêbado", "Estalagem do Ganso Dourado", "Taverna da Lua Torta", "Estalagem do Barril Furado", "Taverna do Lúcio Afogado"],
  ferraria: ["Ferraria do Martelo Rubro", "Forja da Bigorna Velha", "Ferraria das Faíscas", "Forja do Ferro Frio"],
  padaria: ["Padaria do Forno Antigo", "Padaria Trigo de Ouro", "Fornos da Viúva Hana", "Padaria da Broa Quente"],
  herbanaria: ["Herbanária da Raiz Amarga", "Botica do Cardo Azul", "Ervas e Unguentos da Velha Brena", "Botica da Mandrágora"],
  escriba: ["Casa do Escriba", "Copista de Pergaminhos", "Cartório do Selo Verde", "Mapas e Cartas"],
  tecela: ["Tecelagem da Roca", "Panos e Tinturas", "Oficina da Tecelã", "Lãs do Vale"],
  capela: ["Capela da Chama Eterna", "Capela da Aurora", "Capela dos Peregrinos", "Ermida da Luz Velada"],
};

/**
 * Ergue uma casa medieval completa. lote = {x, y, z, porta:{x,z}} relativo à Obra; lim = meia-largura máxima ocupada.
 * Devolve onde ficam a porta, o lugar de trabalho e a cama (relativos à Obra), para os moradores.
 */
export function* casaMedieval(o, lote, estilo, papel, rnd, lim = 5, andaresMax = 2) {
  if (papel === "capela") return yield* capela(o, lote, estilo, rnd, lim);
  const F = FORMAS[papel] || FORMAS.casa;
  const m = materiais(estilo, rnd);
  if (papel === "celeiro") m.reboco = S(m.W.tabua);
  const hw = Math.min(escolher(rnd, F.hw), lim - 1);
  const hd = Math.min(escolher(rnd, F.hd), lim - 1);
  let andares = Math.min(escolher(rnd, F.andares) + (andaresMax > 2 && rnd() < 0.5 ? 1 : 0), Math.max(andaresMax, 1));
  if (m.plano && andares > 2) andares = 2;
  const alt = F.alto || 4;
  const balanco = andares >= 2 && hd + 2 <= lim && !m.plano && rnd() < 0.75;
  const hdT = balanco ? hd + 1 : hd;
  const eixo = F.eixo || (rnd() < 0.5 ? "x" : "z");
  const quatroAguas = !F.eixo && !m.plano && rnd() < 0.25;
  const pal = m.palafita;
  const y0 = lote.y + (pal ? 3 : 0);
  const P = new Planta(o, { x: lote.x, y: y0, z: lote.z }, lote.porta, rnd() < 0.5);
  const yPlaca = andares * alt - 1;
  const xi = hw - 1, zi = hd - 1;
  const info = { papel, porta: P.rel(0, 0, -hd - 1), frente: P.mundo("N"), dentro: P.rel(0, 0, -zi + 1) };

  // limpa o lote e faz a fundação
  P.cx(-(hw + 1), 0, -(hdT + 1), hw + 1, yPlaca + Math.max(hw, hdT) + 5, hdT + 1, AR);
  if (pal) {
    for (const [sx, sz] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) P.cx(sx * hw, -8, sz * hd, sx * hw, -1, sz * hd, vigaV(m));
    P.cx(-hw, -1, -hd - 1, hw, -1, hd, S(m.W.tabua));
    for (let k = 1; k <= 3; k++) {
      P.b(0, -1 - k, -hd - 1 - k, D(m.W.escada, "escada", "S"));
      P.cx(0, -k, -hd - 1 - k, 0, 1, -hd - 1 - k, AR);
    }
    P.b(-hw, 0, -hd - 1, S(m.W.cerca));
    P.b(hw, 0, -hd - 1, S(m.W.cerca));
  } else {
    P.cx(-hw, -4, -hd, hw, -1, hd, m.base);
    P.b(0, -1, -hd - 1, D(m.baseEscada, "escada", "S"));
  }
  P.cx(-xi, -1, -zi, xi, -1, zi, m.piso);
  yield;

  // andares
  for (let s = 0; s < andares; s++) {
    const y1 = s * alt, y2 = y1 + alt - 1;
    const hdS = s === 0 ? hd : hdT;
    const ench = s === 0 && andares > 1 && m.terreoPedra ? m.base : m.reboco;
    paredes(P, m, hw, hdS, y1, y2, ench, !m.plano && (s > 0 || !m.terreoPedra));
    if (s > 0) {
      P.cx(-hw + 1, y1 - 1, -hdS + 1, hw - 1, y1 - 1, hdS - 1, m.piso);
      if (balanco) {
        // vigas do balanço aparentes e mãos-francesas nos cantos
        for (const z of [-hdT, hdT]) P.cx(-hw, y1 - 1, z, hw, y1 - 1, z, D(m.viga, "eixo", "E"));
        for (const x of [-hw, hw]) {
          P.b(x, y1 - 2, -hd - 1, D(m.W.escada, "escada", "S", { upside_down_bit: true }));
          P.b(x, y1 - 2, hd + 1, D(m.W.escada, "escada", "N", { upside_down_bit: true }));
        }
      }
    }
    // janelas nos vãos entre os montantes; venezianas no térreo, floreiras em cima
    if (!F.semJanelas) {
      const yj = y1 + 1;
      for (let x = -hw + 1; x < hw; x++) {
        if ((x + hw) % 2 === 0) continue;
        if (s === 0 && Math.abs(x) < 2) continue;
        janela(P, m, x, yj, -hdS, "N", s === 0);
        if (s > 0 && rnd() < 0.6) floreira(P, x, y1 - 1, -hdS, "N");
        if (rnd() < 0.7) janela(P, m, x, yj, hdS, "S", s === 0);
      }
      const zLado = hdS % 2 ? 0 : -1;
      janela(P, m, -hw, yj, zLado, "W", s === 0);
      if (s > 0) janela(P, m, hw, yj, zLado, "E", false);
    }
  }
  yield;

  // porta de verdade, com degrau e coberta
  P.b(0, 0, -hd, D(m.W.porta, "porta", "S", { upper_block_bit: false, door_hinge_bit: false }));
  P.b(0, 1, -hd, D(m.W.porta, "porta", "S", { upper_block_bit: true, door_hinge_bit: false }));
  if (!balanco && !m.plano && papel !== "celeiro") {
    P.cx(-1, 2, -hd - 1, 1, 2, -hd - 1, D(m.W.escada, "escada", "S"));
  }

  // telhado
  let topo;
  if (m.plano) topo = terraco(P, m, hw, hdT, yPlaca);
  else if (quatroAguas) topo = telhado4(P, m, hw, hdT, yPlaca);
  else topo = telhado(P, m, hw, hdT, yPlaca, eixo, m.reboco);
  yield;

  // linha (viga de amarração) do último andar: segura as lanternas penduradas
  if (!m.plano) P.cx(-hw + 1, yPlaca, 0, hw - 1, yPlaca, 0, D(m.viga, "eixo", "E"));

  // interior
  const c = { P, m, hw, hd, xi, zi, zU: hdT - 1, alt, andares, rnd, info, topo };
  (INTERIOR[papel] || INTERIOR.casa)(c);
  if (papel !== "celeiro") {
    // mantém livres a escada de mão e a frente dela
    const livres = [[-xi, zi], [xi - 1, zi], [-xi, zi - 1]];
    enfeitar(c, 0, zi, livres);
    for (let s = 1; s < andares; s++) enfeitar(c, s * alt, hdT - 1, livres);
  }
  // chaminé (a lareira fica do lado direito, x = +xi, exceto na taverna)
  if (papel !== "celeiro" && papel !== "padaria") {
    const lado = papel === "taverna" ? -1 : 1;
    chamine(P, m, hw * lado, papel === "taverna" ? -1 : 0, topo + 1);
  }
  yield;

  // detalhes de fora: lenha, barris, banco, toldo nas casas do deserto
  const decor = rnd();
  if (!pal) {
    if (decor < 0.4) {
      for (let z = 1; z <= Math.min(2, hd - 1); z++) P.cx(-hw - 1, 0, z, -hw - 1, 1, z, D(m.W.tronco, "eixo", "N"));
    } else if (decor < 0.7) {
      barril(P, -2, 0, -hd - 1);
      P.b(-2, 1, -hd - 1, S("minecraft:flower_pot"));
    } else {
      cadeira(P, m, 2, 0, -hd - 1, "S");
      cadeira(P, m, -2, 0, -hd - 1, "S");
    }
  }
  if (m.plano) {
    const la = S(`minecraft:${m.cor}_wool`);
    for (const x of [-2, 2]) P.cx(x, 0, -hd - 1, x, 2, -hd - 1, S(m.W.cerca));
    P.cx(-2, 3, -hd - 1, 2, 3, -hd - 1, la);
    P.b(0, 3, -hd, la);
  }
  if (papel === "ferraria") P.b(-hw - 1, 0, -hd - 1, D("minecraft:anvil", "card", "E"));
  if (NOMES_CASA[papel]) {
    info.nome = escolher(rnd, NOMES_CASA[papel]);
    info.placa = { pos: P.rel(2, 0, -hd - 2), frente: P.mundo("N") };
  }
  return info;
}

/** Capela de pedra com torre do sino na frente, bancos, altar e vitrais. */
function* capela(o, lote, estilo, rnd, lim) {
  const m = materiais(estilo, rnd);
  m.telhado = m.telhado && !m.telhado.palha ? m.telhado : m.plano ? TELHADOS.telha : TELHADOS.ardosia;
  const P = new Planta(o, { x: lote.x, y: lote.y, z: lote.z }, lote.porta, false);
  // torre de zt a z0, nave de z0 a z1 (comprimento ímpar para o telhado ficar centrado)
  const hw = Math.min(4, lim - 2), zt = -lim + 1, z0 = zt + 4;
  const hn = Math.floor((lim - 2 - z0) / 2), z1 = z0 + 2 * hn;
  const pedra = m.base, alt = 6;
  const info = { papel: "capela", porta: P.rel(0, 0, zt - 1), frente: P.mundo("N"), dentro: P.rel(0, 0, z0 + 1) };
  P.cx(-hw - 1, 0, zt - 1, hw + 1, alt + 16, z1 + 1, AR);
  P.cx(-hw, -4, z0, hw, -1, z1, pedra);
  P.cx(-2, -4, zt, 2, -1, z0, pedra);
  P.cx(-hw + 1, -1, z0 + 1, hw - 1, -1, z1 - 1, m.piso);
  // nave
  for (const [x1, za, x2, zb] of [[-hw, z0, hw, z0], [-hw, z1, hw, z1], [-hw, z0, -hw, z1], [hw, z0, hw, z1]]) P.cx(x1, 0, za, x2, alt - 1, zb, pedra);
  // contrafortes e vitrais
  for (let z = z0 + 2; z < z1; z += 3) {
    for (const x of [-hw, hw]) {
      P.cx(x, 1, z, x, 3, z, S(["minecraft:yellow_stained_glass_pane", "minecraft:glass_pane"]));
      P.b(x, 4, z, S(["minecraft:white_stained_glass_pane", "minecraft:glass_pane"]));
    }
  }
  for (let z = z0 + 1; z < z1; z += 3) for (const x of [-hw - 1, hw + 1]) P.cx(x, 0, z, x, 2, z, pedra);
  P.cx(-1, 2, z1, 1, 4, z1, S(["minecraft:orange_stained_glass_pane", "minecraft:glass_pane"]));
  P.b(0, 5, z1, S(["minecraft:yellow_stained_glass_pane", "minecraft:glass_pane"]));
  yield;
  // telhado da nave, centrado no meio dela
  const cume = telhado(P.deslocar((z0 + z1) / 2), m, hw, hn, alt - 1, "z", pedra);
  yield;
  // torre do sino
  P.cx(-2, 0, zt, 2, alt + 6, z0, pedra);
  P.cx(-1, 0, zt + 1, 1, alt + 5, z0 - 1, AR);
  P.cx(-1, 0, z0, 1, 2, z0, AR);
  P.b(0, 0, zt, D(m.W.porta, "porta", "S", { upper_block_bit: false }));
  P.b(0, 1, zt, D(m.W.porta, "porta", "S", { upper_block_bit: true }));
  P.b(0, 2, zt, S(["minecraft:glass_pane"]));
  const ys = alt + 3;
  for (const [x, z] of [[0, zt], [0, z0], [-2, zt + 2], [2, zt + 2]]) P.cx(x, ys, z, x, ys + 1, z, AR);
  P.cx(-1, ys - 1, zt + 1, 1, ys - 1, z0 - 1, S(m.W.tabua));
  P.b(0, ys + 1, zt + 2, S("minecraft:bell", { attachment: "hanging", direction: 0 }));
  P.b(0, ys + 2, zt + 2, S(m.W.tabua));
  // agulha da torre
  for (let k = 0; k <= 3; k++) {
    const r = 3 - k, y = alt + 7 + k;
    if (r === 0) {
      P.b(0, y, zt + 2, S(m.telhado.bloco || m.base.ids));
      P.b(0, y + 1, zt + 2, S(["minecraft:lightning_rod", "minecraft:oak_fence"]));
      break;
    }
    P.cx(-r, y, zt + 2 - r, r, y, zt + 2 - r, D(m.telhado.escada || m.baseEscada, "escada", "S"));
    P.cx(-r, y, zt + 2 + r, r, y, zt + 2 + r, D(m.telhado.escada || m.baseEscada, "escada", "N"));
    P.cx(-r, y, zt + 2 - r + 1, -r, y, zt + 2 + r - 1, D(m.telhado.escada || m.baseEscada, "escada", "E"));
    P.cx(r, y, zt + 2 - r + 1, r, y, zt + 2 + r - 1, D(m.telhado.escada || m.baseEscada, "escada", "W"));
  }
  yield;
  // bancos, corredor, altar
  for (let z = z0 + 1; z <= z1 - 3; z++) {
    P.cx(-hw + 1, 0, z, -1, 0, z, D(m.W.escada, "escada", "N"));
    P.cx(1, 0, z, hw - 1, 0, z, D(m.W.escada, "escada", "N"));
  }
  P.cx(0, 0, z0 + 1, 0, 0, z1 - 2, S("minecraft:red_carpet"));
  P.cx(-1, 0, z1 - 1, 1, 0, z1 - 1, S(["minecraft:chiseled_quartz_block", "minecraft:quartz_block"]));
  vela(P, -1, 1, z1 - 1, 3);
  vela(P, 1, 1, z1 - 1, 3);
  P.b(0, 0, z1 - 2, D("minecraft:lectern", "card", "N"));
  for (const z of [z0 + 1, z1 - 2]) {
    P.cx(0, 5, z, 0, cume - 1, z, S("minecraft:chain"));
    lanterna(P, 0, 4, z);
  }
  info.trabalho = P.rel(0, 0, z1 - 3);
  info.cama = info.dentro;
  info.nome = escolher(rnd, NOMES_CASA.capela);
  info.placa = { pos: P.rel(3, 0, zt - 2), frente: P.mundo("N") };
  return info;
}

// ---------------------------------------------------------------------------
// Navio mercante (coca de um mastro) e estaleiro
// ---------------------------------------------------------------------------

/**
 * Ergue uma coca com a proa virada para "frente". c = centro do navio na linha d'água (relativo à Obra).
 * Na água, o casco é estanque (porão seco). Em terra (estaleiro), fica sobre escoras, sem vela, com andaimes.
 */
export function* navio(o, c, frente, cores, emTerra) {
  const P = new Planta(o, c, frente, false);
  const casco = S(["minecraft:spruce_planks"]), fundo = S(["minecraft:dark_oak_planks"]);
  const cinta = D(["minecraft:stripped_dark_oak_log", "minecraft:dark_oak_log"], "eixo", "N");
  const mastro = S(["minecraft:dark_oak_log"], { pillar_axis: "y" });
  const lar = (z) => (z <= -8 ? 0 : z === -7 ? 1 : z === -6 ? 2 : 3);
  const largura = (z, y) => Math.max(0, lar(z) - (y === -3 ? 2 : y === -2 ? 1 : 0));
  // espaço livre acima d'água (ou acima do chão, no estaleiro)
  P.cx(-3, emTerra ? -3 : 1, -12, 3, 19, 10, AR);
  for (let z = -8; z <= 8; z++) {
    const hw = lar(z);
    for (let y = -3; y <= 1; y++) {
      const w = largura(z, y);
      const ponta = z <= -6 || z === 8; // proa e popa maciças: nada de vazamento
      if (y === -3 || ponta) P.cx(-w, y, z, w, y, z, y === -3 ? fundo : casco);
      else {
        P.cx(-w, y, z, -w, y, z, y === 0 ? cinta : casco);
        P.cx(w, y, z, w, y, z, y === 0 ? cinta : casco);
        if (y < 1 && w > 0) P.cx(-w + 1, y, z, w - 1, y, z, AR); // porão
      }
    }
    if (hw > 0) {
      P.cx(-hw + 1, 1, z, hw - 1, 1, z, S(["minecraft:spruce_planks"])); // convés
      P.b(-hw, 2, z, S(["minecraft:dark_oak_fence"]));
      P.b(hw, 2, z, S(["minecraft:dark_oak_fence"]));
    }
    yield;
  }
  // roda de proa, gurupés e leme
  P.cx(0, -2, -9, 0, 3, -9, casco);
  P.b(0, 3, -10, D(["minecraft:dark_oak_log"], "eixo", "N"));
  P.b(0, 4, -11, D(["minecraft:dark_oak_log"], "eixo", "N"));
  P.cx(0, -2, 9, 0, 2, 9, fundo);
  // castelo de popa
  P.cx(-3, 2, 4, 3, 3, 8, casco);
  P.cx(-2, 2, 5, 2, 3, 7, AR);
  P.b(0, 2, 4, D(["minecraft:spruce_door"], "porta", "S", { upper_block_bit: false }));
  P.b(0, 3, 4, D(["minecraft:spruce_door"], "porta", "S", { upper_block_bit: true }));
  P.cx(-3, 4, 4, 3, 4, 8, S(["minecraft:dark_oak_planks"]));
  for (let x = -3; x <= 3; x++) for (const z of [4, 8]) P.b(x, 5, z, S(["minecraft:dark_oak_fence"]));
  for (let z = 5; z <= 7; z++) for (const x of [-3, 3]) P.b(x, 5, z, S(["minecraft:dark_oak_fence"]));
  P.b(-3, 6, 8, S("minecraft:lantern"));
  P.b(3, 6, 8, S("minecraft:lantern"));
  P.b(-2, 2, 7, S("minecraft:barrel", { facing_direction: 1 }));
  P.b(2, 2, 7, D("minecraft:chest", "card", "N"));
  P.cx(-3, 2, 3, -3, 3, 3, D(["minecraft:ladder"], "face", "N")); // escada para o castelo
  yield;
  // mastro, verga e vela enfunada
  P.cx(0, -2, -1, 0, 17, -1, mastro);
  P.cx(-5, 15, -1, 5, 15, -1, D(["minecraft:dark_oak_log"], "eixo", "E"));
  if (!emTerra) {
    const vela = S(["minecraft:white_wool"]), faixa = S([`minecraft:${cores[0]}_wool`, "minecraft:red_wool"]);
    for (let y = 6; y <= 14; y++) {
      for (let x = -4; x <= 4; x++) {
        const meio = Math.abs(x) <= 2 && y >= 7 && y <= 13;
        P.b(x, y, meio ? -3 : -2, y === 10 || y === 11 ? faixa : vela);
      }
    }
    P.b(0, 18, -1, S([`minecraft:${cores[1] || cores[0]}_wool`, "minecraft:red_wool"]));
    P.b(0, 18, 0, S([`minecraft:${cores[1] || cores[0]}_wool`, "minecraft:red_wool"]));
  }
  for (const x of [-3, 3]) P.cx(x, 3, -1, x, 14, -1, S("minecraft:chain")); // enxárcias
  // carga no convés, escotilha e âncora
  P.b(-2, 2, 1, S("minecraft:barrel", { facing_direction: 1 }));
  P.b(-2, 3, 1, S("minecraft:barrel", { facing_direction: 1 }));
  P.b(2, 2, 2, S("minecraft:barrel", { facing_direction: 2 }));
  P.b(1, 2, -4, S(["minecraft:white_wool"]));
  P.b(0, 1, 2, D(["minecraft:spruce_trapdoor"], "alc", "S", { open_bit: false, upside_down_bit: true }));
  P.cx(-3, -2, -6, -3, 1, -6, S("minecraft:chain"));
  if (emTerra) {
    // escoras e andaimes do estaleiro
    for (const z of [-6, -2, 2, 6]) for (const x of [-4, 4]) P.cx(x, -3, z, x, 0, z, S(["minecraft:spruce_log"], { pillar_axis: "y" }));
    for (const z of [-4, 4]) for (const x of [-5, 5]) P.cx(x, -3, z, x, 4, z, S(["minecraft:scaffolding"], { stability: 0, stability_check: false }));
  }
  yield;
}

export { Planta, S as blocoSimples, D as blocoDirecional };
