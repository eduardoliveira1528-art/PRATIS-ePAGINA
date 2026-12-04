// Paisagem ao redor de cada fortaleza (a do Lobo já tem a montanha inteira).
// A fortaleza ocupa o raio 23; daqui até RMAX o terreno é suavizado em volta das muralhas e recebe
// o "cenário" da escola: oásis e dunas, colinas de bétulas, taiga nevada, ermo vulcânico,
// cânion de mesas vermelhas, lago com fosso e juncos, ou mata fechada.
import { BlockPermutation } from "@minecraft/server";
import { perm, chao, rngDe, AR } from "./construcao.js";

const RMIN = 24, RMAX = 52;

/** Bloco com estados (folhas persistentes etc.), com nome alternativo. */
function permE(ids, estados) {
  for (const id of ids) {
    try {
      return BlockPermutation.resolve(id, estados);
    } catch (e) {
      try {
        return BlockPermutation.resolve(id);
      } catch (err) {
        /* próximo */
      }
    }
  }
  return perm(ids);
}

const folhas = (id) => permE([`minecraft:${id}_leaves`, "minecraft:leaves"], { persistent_bit: true });

const TEMAS = {
  gato: {
    solo: [["minecraft:sand"], ["minecraft:sand"], ["minecraft:sandstone"]], sub: ["minecraft:sandstone"],
    dunas: 2.5, oasis: true,
    enfeites: [[0.02, "arbusto_seco"], [0.006, "cacto"], [0.004, "pilar_areia"], [0.003, "palmeira"]],
  },
  grifo: {
    solo: [["minecraft:grass_block"], ["minecraft:grass_block"], ["minecraft:grass_block"], ["minecraft:calcite", "minecraft:diorite"]], sub: ["minecraft:dirt"],
    colina: true,
    enfeites: [[0.014, "betula"], [0.05, "flor_branca"], [0.006, "rocha_branca"], [0.03, "capim"]],
  },
  urso: {
    solo: [["minecraft:snow"], ["minecraft:snow"], ["minecraft:packed_ice", "minecraft:ice"], ["minecraft:stone"]], sub: ["minecraft:dirt"],
    neve: true, lagoGelo: true,
    enfeites: [[0.022, "abeto"], [0.007, "rocha"], [0.01, "arbusto_seco"]],
  },
  vibora: {
    solo: [["minecraft:blackstone"], ["minecraft:basalt"], ["minecraft:coarse_dirt"], ["minecraft:tuff", "minecraft:stone"]], sub: ["minecraft:blackstone"],
    lava: true,
    enfeites: [[0.006, "agulha_basalto"], [0.01, "respiradouro"], [0.004, "arvore_morta"], [0.012, "arbusto_seco"]],
  },
  manticora: {
    solo: [["minecraft:red_sand"], ["minecraft:red_sand"], ["minecraft:red_terracotta", "minecraft:hardened_clay"], ["minecraft:orange_terracotta", "minecraft:hardened_clay"]],
    sub: ["minecraft:red_sandstone"], dunas: 1.5,
    enfeites: [[0.0035, "mesa"], [0.02, "arbusto_seco"], [0.006, "cacto"]],
  },
  garca: {
    solo: [["minecraft:mud", "minecraft:dirt"], ["minecraft:grass_block"], ["minecraft:grass_block"], ["minecraft:clay"]], sub: ["minecraft:dirt"],
    fosso: true,
    enfeites: [[0.008, "mangue"], [0.08, "junco"], [0.03, "capim"]],
  },
  lince: {
    solo: [["minecraft:moss_block", "minecraft:grass_block"], ["minecraft:podzol", "minecraft:grass_block"], ["minecraft:grass_block"], ["minecraft:coarse_dirt"]], sub: ["minecraft:dirt"],
    enfeites: [[0.03, "carvalho_escuro"], [0.012, "abeto"], [0.08, "samambaia"], [0.02, "cogumelo"], [0.006, "rocha_musgo"], [0.003, "tronco_caido"]],
  },
};

// ---------------------------------------------------------------------------
// enfeites (todos em coordenadas relativas à obra, com y = chão)
// ---------------------------------------------------------------------------

function copa(o, x, y, z, r, b, rnd) {
  for (let dx = -r; dx <= r; dx++)
    for (let dy = -1; dy <= r; dy++)
      for (let dz = -r; dz <= r; dz++) {
        const d = Math.hypot(dx, dy * 1.3, dz);
        if (d <= r + 0.2 && (d < r - 0.6 || rnd() < 0.7) && o.tipo(x + dx, y + dy, z + dz) === "minecraft:air") o.bloco(x + dx, y + dy, z + dz, b);
      }
}

const ENFEITE = {
  arbusto_seco: (o, x, y, z) => o.bloco(x, y, z, perm(["minecraft:deadbush", "minecraft:dead_bush"])),
  capim: (o, x, y, z) => o.bloco(x, y, z, perm(["minecraft:short_grass", "minecraft:tallgrass", "minecraft:grass"])),
  samambaia: (o, x, y, z) => o.bloco(x, y, z, perm(["minecraft:fern", "minecraft:short_grass", "minecraft:tallgrass"])),
  flor_branca: (o, x, y, z, rnd) => o.bloco(x, y, z, perm(rnd() < 0.5 ? ["minecraft:oxeye_daisy", "minecraft:red_flower"] : ["minecraft:lily_of_the_valley", "minecraft:azure_bluet", "minecraft:red_flower"])),
  cogumelo: (o, x, y, z, rnd) => o.bloco(x, y, z, perm([rnd() < 0.5 ? "minecraft:brown_mushroom" : "minecraft:red_mushroom"])),
  junco: (o, x, y, z, rnd) => {
    const b = perm(["minecraft:short_grass", "minecraft:tallgrass"]);
    o.bloco(x, y, z, rnd() < 0.5 ? b : perm(["minecraft:fern", "minecraft:short_grass"]));
  },
  cacto: (o, x, y, z, rnd) => {
    const h = 1 + Math.floor(rnd() * 3);
    for (let k = 0; k < h; k++) o.bloco(x, y + k, z, perm(["minecraft:cactus"]));
  },
  pilar_areia: (o, x, y, z, rnd) => {
    const h = 2 + Math.floor(rnd() * 5);
    o.caixa(x, y - 1, z, x, y + h - 1, z, perm(["minecraft:cut_sandstone", "minecraft:sandstone"]));
    if (rnd() < 0.5) o.bloco(x, y + h, z, perm(["minecraft:chiseled_sandstone", "minecraft:sandstone"]));
    if (rnd() < 0.5) o.bloco(x + 1, y, z, perm(["minecraft:sandstone_slab", "minecraft:sandstone"]));
  },
  palmeira: (o, x, y, z, rnd) => {
    const h = 5 + Math.floor(rnd() * 3), tronco = perm(["minecraft:jungle_log", "minecraft:log"]), f = folhas("jungle");
    const sx = rnd() < 0.5 ? 1 : 0;
    for (let k = 0; k < h; k++) o.bloco(x + (k > h / 2 ? sx : 0), y + k, z, tronco);
    const tx = x + sx, ty = y + h;
    o.bloco(tx, ty, z, f);
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      o.bloco(tx + dx, ty, z + dz, f);
      o.bloco(tx + dx * 2, ty, z + dz * 2, f);
      o.bloco(tx + dx * 3, ty - 1, z + dz * 3, f);
    }
  },
  betula: (o, x, y, z, rnd) => {
    const h = 5 + Math.floor(rnd() * 3);
    o.caixa(x, y, z, x, y + h - 1, z, perm(["minecraft:birch_log", "minecraft:log"]));
    copa(o, x, y + h - 1, z, 2, folhas("birch"), rnd);
  },
  abeto: (o, x, y, z, rnd) => {
    const h = 7 + Math.floor(rnd() * 4), f = folhas("spruce");
    o.caixa(x, y, z, x, y + h - 1, z, perm(["minecraft:spruce_log", "minecraft:log"]));
    for (let k = 2; k <= h; k++) {
      const r = Math.max(0, Math.round(((h - k) / h) * 3 + (k % 2 ? 0 : -0.6)));
      for (let dx = -r; dx <= r; dx++)
        for (let dz = -r; dz <= r; dz++) if (Math.abs(dx) + Math.abs(dz) <= r + 0.5 && (dx || dz || k >= h)) o.bloco(x + dx, y + k, z + dz, f);
    }
  },
  carvalho_escuro: (o, x, y, z, rnd) => {
    const h = 6 + Math.floor(rnd() * 4), t = perm(["minecraft:dark_oak_log", "minecraft:log2", "minecraft:log"]);
    o.caixa(x, y, z, x, y + h - 1, z, t);
    if (rnd() < 0.5) o.caixa(x + 1, y, z, x + 1, y + 2, z, t);
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) if (rnd() < 0.5) o.bloco(x + dx, y + h - 2, z + dz, t);
    copa(o, x, y + h - 1, z, 3, folhas("dark_oak"), rnd);
  },
  mangue: (o, x, y, z, rnd) => {
    const t = perm(["minecraft:mangrove_log", "minecraft:log"]), raiz = perm(["minecraft:mangrove_roots", "minecraft:mangrove_log", "minecraft:log"]);
    for (const [dx, dz] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) o.caixa(x + dx, y - 1, z + dz, x + dx, y, z + dz, raiz);
    const h = 5 + Math.floor(rnd() * 3);
    o.caixa(x, y + 1, z, x, y + h, z, t);
    copa(o, x, y + h, z, 3, folhas("mangrove"), rnd);
  },
  arvore_morta: (o, x, y, z, rnd) => {
    const t = perm(["minecraft:dark_oak_log", "minecraft:log"]), h = 4 + Math.floor(rnd() * 3);
    o.caixa(x, y, z, x, y + h - 1, z, t);
    o.bloco(x + 1, y + h - 2, z, t);
    o.bloco(x + 2, y + h - 1, z, t);
    o.bloco(x - 1, y + h - 1, z + 1, t);
  },
  agulha_basalto: (o, x, y, z, rnd) => {
    const h = 4 + Math.floor(rnd() * 7), b = perm(["minecraft:basalt", "minecraft:blackstone"]), pb = perm(["minecraft:polished_basalt", "minecraft:basalt"]);
    for (let k = 0; k < h; k++) {
      const r = k < h / 3 ? 1 : 0;
      for (let dx = -r; dx <= r; dx++) for (let dz = -r; dz <= r; dz++) if (Math.abs(dx) + Math.abs(dz) <= r) o.bloco(x + dx, y + k - 1, z + dz, rnd() < 0.3 ? pb : b);
    }
  },
  respiradouro: (o, x, y, z, rnd) => {
    o.bloco(x, y - 1, z, perm(["minecraft:magma", "minecraft:magma_block", "minecraft:netherrack"]));
    if (rnd() < 0.3) o.bloco(x + 1, y - 1, z, perm(["minecraft:magma", "minecraft:netherrack"]));
  },
  mesa: (o, x, y, z, rnd) => {
    const h = 6 + Math.floor(rnd() * 8), r = 2 + Math.floor(rnd() * 2);
    const faixas = [["minecraft:red_terracotta", "minecraft:hardened_clay"], ["minecraft:orange_terracotta", "minecraft:hardened_clay"], ["minecraft:terracotta", "minecraft:hardened_clay"],
      ["minecraft:white_terracotta", "minecraft:hardened_clay"], ["minecraft:brown_terracotta", "minecraft:hardened_clay"], ["minecraft:yellow_terracotta", "minecraft:hardened_clay"]];
    for (let k = -1; k < h; k++) {
      const b = perm(faixas[(k + 7) % faixas.length]);
      const rk = k > h - 3 ? r - 1 : r;
      for (let dx = -rk; dx <= rk; dx++) for (let dz = -rk; dz <= rk; dz++) if (Math.hypot(dx, dz) <= rk + 0.4) o.bloco(x + dx, y + k, z + dz, b);
    }
    o.bloco(x, y + h, z, perm(["minecraft:deadbush", "minecraft:dead_bush"]));
  },
  rocha: (o, x, y, z, rnd) => {
    const b = perm(["minecraft:cobblestone"]), m = perm(["minecraft:mossy_cobblestone", "minecraft:cobblestone"]);
    for (let dx = -1; dx <= 1; dx++) for (let dz = -1; dz <= 1; dz++) for (let dy = -1; dy <= 1; dy++) if (Math.abs(dx) + Math.abs(dy) + Math.abs(dz) <= 1 + (rnd() < 0.4 ? 1 : 0)) o.bloco(x + dx, y + dy, z + dz, rnd() < 0.3 ? m : b);
  },
  rocha_musgo: (o, x, y, z, rnd) => {
    ENFEITE.rocha(o, x, y, z, rnd);
    o.bloco(x, y + 2, z, perm(["minecraft:moss_carpet", "minecraft:air"]));
  },
  rocha_branca: (o, x, y, z, rnd) => {
    const b = perm(["minecraft:calcite", "minecraft:diorite"]), d = perm(["minecraft:diorite"]);
    for (let dx = -1; dx <= 1; dx++) for (let dz = -1; dz <= 1; dz++) for (let dy = -1; dy <= 2; dy++) if (Math.abs(dx) + Math.abs(dz) + Math.max(0, dy) <= 2 && rnd() < 0.85) o.bloco(x + dx, y + dy, z + dz, rnd() < 0.5 ? b : d);
  },
  tronco_caido: (o, x, y, z, rnd) => {
    const eixoX = rnd() < 0.5, n = 3 + Math.floor(rnd() * 3);
    const t = permE(["minecraft:spruce_log", "minecraft:log"], { pillar_axis: eixoX ? "x" : "z" });
    for (let k = 0; k < n; k++) o.bloco(x + (eixoX ? k : 0), y, z + (eixoX ? 0 : k), t);
    o.bloco(x + (eixoX ? 1 : 0), y + 1, z + (eixoX ? 0 : 1), perm(["minecraft:moss_carpet", "minecraft:air"]));
  },
};

// ---------------------------------------------------------------------------

/**
 * Molda o entorno da fortaleza da escola.
 * @param {import("./construcao.js").Obra} o obra centrada na fortaleza (y = piso)
 * @param {any} esc
 */
export function* gerarEntorno(o, esc) {
  const T = TEMAS[esc.id];
  if (!T) return;
  const rnd = rngDe(esc.id.length * 104729 + 7);
  const ar = AR();
  const solos = T.solo.map((l) => perm(l));
  const sub = perm(T.sub);
  const agua = perm(["minecraft:water"]);
  const neve = perm(["minecraft:snow_layer"]);
  const caminho = perm(esc.fortaleza.piso);
  // oásis / lago gelado / poça de lava: num lado sorteado, longe do portão
  const ang = rnd() * Math.PI * 2;
  const lago = { x: Math.round(Math.cos(ang) * 38), z: Math.round(Math.sin(ang) * 38), r: 6 };
  const enfeitar = [];
  for (let x = -RMAX; x <= RMAX; x++) {
    for (let z = -RMAX; z <= RMAX; z++) {
      const r = Math.hypot(x, z);
      if (r < RMIN || r > RMAX) continue;
      const g = chao(o.dim, o.o.x + x, o.o.z + z);
      if (!g) continue;
      let gy = g.y - o.o.y;
      if (Math.abs(gy) > 24) continue;
      // suaviza: perto das muralhas o terreno vai ao nível do piso; mais longe, volta ao natural
      const t = Math.min(1, Math.max(0, (r - RMIN) / 14));
      const suave = t * t * (3 - 2 * t);
      let alvo = Math.round(-1 + (gy - -1) * suave);
      if (T.colina && r < 40) alvo = Math.max(alvo, Math.round(-1 - (r - RMIN) * 0.35)); // colina: a fortaleza fica num outeiro
      if (T.dunas) alvo += Math.round(Math.sin(x * 0.23 + z * 0.11) * Math.cos(z * 0.19 - x * 0.07) * T.dunas * suave);
      if (alvo < gy) o.caixa(x, alvo + 1, z, x, gy + 1, z, ar);
      else if (alvo > gy) o.caixa(x, gy, z, x, alvo - 1, z, sub);
      gy = alvo;
      const eixo = Math.min(Math.abs(x), Math.abs(z)) <= 2; // caminhos até os portões
      // água: fosso (garça), oásis (gato), lago gelado (urso), poça de lava longe (víbora)
      const dl = Math.hypot(x - lago.x, z - lago.z);
      if (T.fosso && r >= 25 && r <= 30) {
        o.caixa(x, gy - 2, z, x, gy, z, agua);
        o.bloco(x, gy - 3, z, perm(["minecraft:mud", "minecraft:dirt"]));
        if (eixo) o.bloco(x, gy, z, caminho);
        else if (rnd() < 0.08) o.bloco(x, gy + 1, z, perm(["minecraft:waterlily", "minecraft:lily_pad"]));
        continue;
      }
      if ((T.oasis || T.lagoGelo || T.lava) && dl < lago.r + (T.lava ? -2 : 0) && !eixo) {
        const liq = T.lava ? perm(["minecraft:lava"]) : T.lagoGelo && dl < lago.r - 1 ? perm(["minecraft:ice"]) : agua;
        o.caixa(x, gy - 1, z, x, gy, z, liq);
        o.bloco(x, gy - 2, z, T.lava ? perm(["minecraft:blackstone"]) : sub);
        continue;
      }
      if ((T.oasis || T.lava) && dl < lago.r + 2 && !eixo) {
        o.bloco(x, gy, z, T.lava ? perm(["minecraft:magma", "minecraft:blackstone"]) : perm(["minecraft:grass_block"]));
        if (T.oasis && rnd() < 0.25) enfeitar.push(["palmeira", x, gy + 1, z]);
        continue;
      }
      // superfície
      const ruido = Math.abs(Math.sin(x * 12.9898 + z * 78.233) * 43758.5453) % 1;
      o.bloco(x, gy, z, eixo && r < 34 ? caminho : solos[Math.floor(ruido * solos.length)]);
      if (T.neve && !eixo) o.bloco(x, gy + 1, z, neve);
      if (eixo) continue;
      const sorteio = rnd();
      let acc = 0;
      for (const [p, nome] of T.enfeites) {
        acc += p;
        if (sorteio < acc) {
          // árvores e rochas grandes não encostam na muralha
          if (r > 28 || ["capim", "samambaia", "flor_branca", "junco", "cogumelo", "arbusto_seco", "respiradouro"].includes(nome)) enfeitar.push([nome, x, gy + 1, z]);
          break;
        }
      }
    }
    if (x % 2 === 0) yield;
  }
  for (const [nome, x, y, z] of enfeitar) {
    ENFEITE[nome](o, x, y, z, rnd);
    if (Math.random() < 0.2) yield;
  }
}
