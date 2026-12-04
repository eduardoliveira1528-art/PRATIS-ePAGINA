// Estradas: constrói, conforme os jogadores exploram, a rede que liga o início do mundo,
// as fortalezas e todos os vilarejos. Também ergue a Encruzilhada no início do mundo.
import { world, system } from "@minecraft/server";
import { DADOS } from "./dados.js";
import { perm, chao, placa } from "./construcao.js";
import { ligacoesPerto, rasterizarAos, celulaDe, fortalezas, posAcademia, RAIO_PRACA } from "./rede.js";

const RAIO_CHUNKS = 3;
const MAX_TRABALHOS = 2;
const feitos = new Set(); // chunks já pavimentados nesta sessão
const cacheTracado = new Map(); // chave da ligação -> Map(chunk -> colunas)
const cacheLigacoes = new Map(); // célula -> ligações
let trabalhos = 0;
let preparando = false; // traçados sendo calculados aos poucos (um cálculo grande de uma vez trava o jogo)

const NATURAL_TERRA = ["grass_block", "dirt", "coarse_dirt", "podzol", "mycelium", "rooted_dirt", "moss_block", "grass_path", "dirt_with_roots"];
const NATURAL_AREIA = ["sand", "red_sand"];
const NATURAL_PEDRA = ["stone", "granite", "diorite", "andesite", "deepslate", "tuff", "calcite", "terracotta", "sandstone", "red_sandstone"];
const NATURAL_NEVE = ["snow", "powder_snow"];
const NATURAL_LAMA = ["mud", "clay", "mangrove_roots", "muddy_mangrove_roots"];
const AGUA = ["water", "ice", "packed_ice", "blue_ice", "frosted_ice", "seagrass", "kelp"];
const LIMPAR = ["leaves", "log", "vine", "grass", "fern", "flower", "bush", "snow_layer", "mushroom", "sapling", "tall", "dandelion",
  "poppy", "bamboo", "sugar_cane", "cactus", "dead", "berry", "azalea", "lily", "petals", "dripleaf", "wood", "roots", "pumpkin", "melon"];

const P = {
  terra: () => perm(["minecraft:dirt_path", "minecraft:grass_path", "minecraft:gravel"]),
  areia: () => perm(["minecraft:smooth_sandstone", "minecraft:sandstone"]),
  pedra: () => perm(["minecraft:cobblestone"]),
  neve: () => perm(["minecraft:gravel"]),
  lama: () => perm(["minecraft:packed_mud", "minecraft:mud_bricks", "minecraft:dirt_path"]),
  ponte: () => perm(["minecraft:spruce_planks", "minecraft:planks"]),
  poste: () => perm(["minecraft:spruce_fence", "minecraft:oak_fence", "minecraft:fence"]),
  luz: () => perm(["minecraft:lantern"]),
  ar: () => perm(["minecraft:air"]),
  praca: () => perm(["minecraft:stone_bricks", "minecraft:stonebrick"]),
  borda: () => perm(["minecraft:mossy_stone_bricks", "minecraft:cobblestone"]),
};
const JA_ESTRADA = ["dirt_path", "grass_path", "smooth_sandstone", "cobblestone", "gravel", "packed_mud", "spruce_planks"];

const tem = (id, lista) => lista.some((k) => id === "minecraft:" + k || id.endsWith(":" + k) || id.includes(k));

function materialPara(id) {
  const nome = id.replace("minecraft:", "");
  if (JA_ESTRADA.includes(nome)) return undefined;
  if (NATURAL_LAMA.some((k) => nome === k)) return P.lama();
  if (NATURAL_TERRA.some((k) => nome === k)) return P.terra();
  if (NATURAL_AREIA.some((k) => nome === k)) return P.areia();
  if (NATURAL_NEVE.some((k) => nome === k)) return P.neve();
  if (NATURAL_PEDRA.some((k) => nome.includes(k)) && !nome.includes("brick") && !nome.includes("polished") && !nome.includes("smooth") && !nome.includes("cut")) return P.pedra();
  return undefined;
}

function limparAcima(dim, x, y, z) {
  for (let dy = 1; dy <= 4; dy++) {
    const b = dim.getBlock({ x, y: y + dy, z });
    if (!b) return;
    const id = b.typeId;
    if (id === "minecraft:air") continue;
    if (tem(id, LIMPAR)) b.setPermutation(P.ar());
    else if (dy <= 2) return; // algo sólido feito por alguém: não mexe
  }
}

/** @param {import("@minecraft/server").Dimension} dim */
function pavimentar(dim, x, z, tipo) {
  const g = chao(dim, x, z);
  if (!g) return;
  const b = dim.getBlock({ x, y: g.y, z });
  if (!b) return;
  const id = b.typeId;
  const naAgua = tem(id, AGUA);
  if (tipo === "p") {
    // poste com lanterna ao lado da estrada
    const cima = dim.getBlock({ x, y: g.y + 1, z }), cima2 = dim.getBlock({ x, y: g.y + 2, z });
    if (!cima || !cima2) return;
    if (cima.typeId !== "minecraft:air" && !tem(cima.typeId, LIMPAR)) return;
    if (naAgua) b.setPermutation(P.ponte());
    else if (!materialPara(id) && !JA_ESTRADA.includes(id.replace("minecraft:", ""))) return;
    cima.setPermutation(P.poste());
    cima2.setPermutation(P.luz());
    return;
  }
  if (naAgua) {
    b.setPermutation(P.ponte());
    limparAcima(dim, x, g.y, z);
    return;
  }
  const m = materialPara(id);
  if (!m) return;
  b.setPermutation(m);
  limparAcima(dim, x, g.y, z);
}

/** Ligações da célula, já com todos os traçados prontos; undefined enquanto são calculados em segundo plano. */
function ligacoesDaCelula(cx, cz, spawn) {
  const k = `${cx},${cz}`;
  const l = cacheLigacoes.get(k);
  if (l && l.every((x) => cacheTracado.has(x.chave))) return l;
  if (preparando) return undefined;
  preparando = true;
  system.runJob(
    (function* () {
      try {
        let ligs = cacheLigacoes.get(k);
        if (!ligs) {
          yield;
          ligs = ligacoesPerto(cx, cz, spawn);
          if (cacheLigacoes.size > 60) cacheLigacoes.clear();
          cacheLigacoes.set(k, ligs);
          yield;
        }
        const faltam = ligs.filter((x) => !cacheTracado.has(x.chave));
        if (cacheTracado.size + faltam.length > 300) cacheTracado.clear();
        for (const lig of ligs) {
          if (cacheTracado.has(lig.chave)) continue;
          const t = yield* rasterizarAos(lig.pts, spawn);
          cacheTracado.set(lig.chave, t);
          yield;
        }
      } finally {
        preparando = false;
      }
    })(),
  );
  return undefined;
}

function chunkCarregado(dim, ckx, ckz) {
  try {
    return !!dim.getBlock({ x: ckx * 16 + 8, y: 64, z: ckz * 16 + 8 });
  } catch (e) {
    return false;
  }
}

/** Chamado a cada ~1 s pelo laço principal. */
export function tickEstradas() {
  const dim = world.getDimension("overworld");
  const spawn = world.getDefaultSpawnLocation();
  encruzilhada(dim, spawn);
  for (const p of world.getAllPlayers()) {
    if (p.dimension.id !== dim.id) continue;
    const { cx, cz } = celulaDe(p.location.x, p.location.z);
    const ligs = ligacoesDaCelula(cx, cz, spawn);
    if (!ligs) continue;
    const pkx = Math.floor(p.location.x / 16), pkz = Math.floor(p.location.z / 16);
    for (let r = 0; r <= RAIO_CHUNKS; r++) {
      for (let dx = -r; dx <= r; dx++) {
        for (let dz = -r; dz <= r; dz++) {
          if (Math.max(Math.abs(dx), Math.abs(dz)) !== r) continue;
          if (trabalhos >= MAX_TRABALHOS) return;
          const ckx = pkx + dx, ckz = pkz + dz, ck = `${ckx},${ckz}`;
          if (feitos.has(ck)) continue;
          if (!chunkCarregado(dim, ckx, ckz)) continue;
          feitos.add(ck);
          const colunas = [];
          for (const lig of ligs) {
            const c = cacheTracado.get(lig.chave)?.get(ck);
            if (c) colunas.push(...c);
          }
          if (colunas.length === 0) continue;
          colunas.sort((a, b) => (a[2] === b[2] ? 0 : a[2] === "r" ? -1 : 1)); // estrada antes dos postes
          trabalhos++;
          system.runJob(
            (function* () {
              try {
                for (const [x, z, t] of colunas) {
                  try {
                    pavimentar(dim, x, z, t);
                  } catch (e) {
                    /* coluna fora do mundo carregado */
                  }
                  yield;
                }
              } finally {
                trabalhos--;
              }
            })(),
          );
        }
      }
    }
  }
  if (feitos.size > 20000) feitos.clear();
}

/** Praça da Encruzilhada no início do mundo, com uma placa para cada fortaleza. */
function encruzilhada(dim, spawn) {
  if (world.getDynamicProperty("sp:encruzilhada") === true) return;
  if (!chunkCarregado(dim, Math.floor(spawn.x / 16), Math.floor(spawn.z / 16))) return;
  const g = chao(dim, Math.floor(spawn.x), Math.floor(spawn.z));
  if (!g) return;
  world.setDynamicProperty("sp:encruzilhada", true);
  const cx = Math.floor(spawn.x), cz = Math.floor(spawn.z), y = g.y;
  const R = RAIO_PRACA;
  try {
    for (let x = -R; x <= R; x++) {
      for (let z = -R; z <= R; z++) {
        const borda = Math.max(Math.abs(x), Math.abs(z)) === R;
        for (let dy = -3; dy <= -1; dy++) dim.getBlock({ x: cx + x, y: y + dy, z: cz + z })?.setPermutation(P.borda());
        dim.getBlock({ x: cx + x, y, z: cz + z })?.setPermutation(borda ? P.borda() : P.praca());
        for (let dy = 1; dy <= 5; dy++) dim.getBlock({ x: cx + x, y: y + dy, z: cz + z })?.setPermutation(P.ar());
      }
    }
    // marco central
    for (let dy = 1; dy <= 3; dy++) dim.getBlock({ x: cx, y: y + dy, z: cz })?.setPermutation(P.poste());
    dim.getBlock({ x: cx, y: y + 4, z: cz })?.setPermutation(P.luz());
    for (const [x, z] of [[-R, -R], [R, -R], [-R, R], [R, R]]) {
      dim.getBlock({ x: cx + x, y: y + 1, z: cz + z })?.setPermutation(P.poste());
      dim.getBlock({ x: cx + x, y: y + 2, z: cz + z })?.setPermutation(P.luz());
    }
    // placas: uma em cada direção, virada para quem está no centro
    for (const f of fortalezas(spawn)) {
      const dx = f.x - spawn.x, dz = f.z - spawn.z, d = Math.hypot(dx, dz) || 1;
      const px = cx + Math.round((dx / d) * 3), pz = cz + Math.round((dz / d) * 3);
      const e = DADOS.escolas[f.id];
      placa(dim, { x: px, z: pz }, { x: -dx, z: -dz }, `§l${e.fortaleza.nome}§r\n${e.nome}\n~${Math.round(d)} blocos`, y + 1);
    }
    {
      const ac = posAcademia(spawn);
      const dx = ac.x - spawn.x, dz = ac.z - spawn.z, d = Math.hypot(dx, dz) || 1;
      const px = cx + Math.round((dx / d) * 4), pz = cz + Math.round((dz / d) * 4);
      placa(dim, { x: px, z: pz }, { x: -dx, z: -dz }, `§l§5Academia da\nLua Violeta§r\nmagas e runas\n~${Math.round(d)} blocos`, y + 1);
    }
  } catch (e) {
    world.setDynamicProperty("sp:encruzilhada", false);
  }
}
