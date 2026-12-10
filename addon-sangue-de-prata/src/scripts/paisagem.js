// Paisagens de Ermeria: conforme os jogadores exploram, o terreno de cada chunk é
// "repintado" com a cara da região do mod (neve e pinheiros em Valmora, areia e acácias em
// Solcárdia, lama e carvalho-escuro em Brumária, bosques floridos em Tharnvale).
// O gerador de mundo do Bedrock não pode ser trocado por um add-on: isto muda os blocos da
// superfície, não o bioma interno do jogo (cor da grama do céu e da água continuam do vanilla).
import { world, system, BlockVolume } from "@minecraft/server";
import { perm } from "./construcao.js";
import { regiaoDe, reinoEm, mundoErmeria } from "./rede.js";

const RAIO = 3; // chunks ao redor do jogador
const MAX_TRABALHOS = 2;
const feitos = new Set();
let trabalhos = 0;
let ativo = true;

const TRONCOS = ["minecraft:oak_log", "minecraft:birch_log", "minecraft:spruce_log", "minecraft:jungle_log", "minecraft:acacia_log",
  "minecraft:dark_oak_log", "minecraft:mangrove_log", "minecraft:cherry_log"];
const FOLHAS = ["minecraft:oak_leaves", "minecraft:birch_leaves", "minecraft:spruce_leaves", "minecraft:jungle_leaves",
  "minecraft:acacia_leaves", "minecraft:dark_oak_leaves", "minecraft:mangrove_leaves", "minecraft:cherry_leaves", "minecraft:azalea_leaves"];
const FLORES = ["minecraft:dandelion", "minecraft:poppy", "minecraft:blue_orchid", "minecraft:allium", "minecraft:azure_bluet",
  "minecraft:red_tulip", "minecraft:orange_tulip", "minecraft:white_tulip", "minecraft:pink_tulip", "minecraft:oxeye_daisy",
  "minecraft:cornflower", "minecraft:lily_of_the_valley", "minecraft:sunflower", "minecraft:lilac", "minecraft:rose_bush", "minecraft:peony"];
const CAPIM = ["minecraft:short_grass", "minecraft:tall_grass", "minecraft:fern", "minecraft:large_fern"];

/** Regras de troca em massa (de -> para) de cada região. */
const REGRAS = {
  gelo: [
    [TRONCOS.filter((t) => !t.includes("spruce")), ["minecraft:spruce_log"]],
    [FOLHAS.filter((t) => !t.includes("spruce")), ["minecraft:spruce_leaves"]],
    [FLORES, ["minecraft:air"]],
    [["minecraft:sand", "minecraft:red_sand"], ["minecraft:gravel"]],
    [["minecraft:mud", "minecraft:clay"], ["minecraft:packed_ice"]],
  ],
  deserto: [
    [TRONCOS.filter((t) => !t.includes("acacia")), ["minecraft:acacia_log"]],
    [FOLHAS.filter((t) => !t.includes("acacia")), ["minecraft:acacia_leaves"]],
    [FLORES, ["minecraft:air"]],
    [CAPIM, ["minecraft:dead_bush", "minecraft:deadbush"]],
    [["minecraft:snow_layer", "minecraft:powder_snow"], ["minecraft:air"]],
    [["minecraft:snow", "minecraft:mud", "minecraft:podzol", "minecraft:mycelium", "minecraft:moss_block"], ["minecraft:sand"]],
    [["minecraft:grass_block", "minecraft:coarse_dirt"], ["minecraft:sand"]],
    [["minecraft:ice", "minecraft:packed_ice"], ["minecraft:sandstone"]],
  ],
  pantano: [
    [TRONCOS.filter((t) => !t.includes("dark_oak") && !t.includes("mangrove")), ["minecraft:dark_oak_log"]],
    [FOLHAS.filter((t) => !t.includes("dark_oak") && !t.includes("mangrove")), ["minecraft:dark_oak_leaves"]],
    [FLORES.filter((f) => !f.includes("orchid")), ["minecraft:air"]],
    [["minecraft:snow_layer"], ["minecraft:air"]],
    [["minecraft:snow", "minecraft:sand", "minecraft:red_sand"], ["minecraft:mud"]],
  ],
  costa: [
    [TRONCOS.filter((t) => !t.includes("spruce") && !t.includes("birch")), ["minecraft:spruce_log"]],
    [FOLHAS.filter((t) => !t.includes("spruce") && !t.includes("birch")), ["minecraft:spruce_leaves"]],
    [["minecraft:snow_layer"], ["minecraft:air"]],
    [["minecraft:snow", "minecraft:mud"], ["minecraft:gravel"]],
  ],
  floresta: [
    [["minecraft:acacia_log", "minecraft:jungle_log", "minecraft:mangrove_log"], ["minecraft:oak_log"]],
    [["minecraft:acacia_leaves", "minecraft:jungle_leaves", "minecraft:mangrove_leaves"], ["minecraft:oak_leaves"]],
    [["minecraft:snow_layer", "minecraft:powder_snow"], ["minecraft:air"]],
    [["minecraft:snow", "minecraft:sand", "minecraft:red_sand"], ["minecraft:grass_block"]],
    [["minecraft:ice"], ["minecraft:water"]],
  ],
  campo: [
    [["minecraft:snow_layer", "minecraft:powder_snow"], ["minecraft:air"]],
    [["minecraft:snow"], ["minecraft:grass_block"]],
    [["minecraft:dark_oak_log", "minecraft:mangrove_log", "minecraft:jungle_log"], ["minecraft:oak_log"]],
    [["minecraft:dark_oak_leaves", "minecraft:mangrove_leaves", "minecraft:jungle_leaves"], ["minecraft:oak_leaves"]],
  ],
};

/** Toques finais por coluna (sobre o bloco do topo). */
function enfeitar(dim, x, z, regiao, r) {
  let topo;
  try {
    topo = dim.getTopmostBlock({ x, z });
  } catch (e) {
    return;
  }
  if (!topo) return;
  const id = topo.typeId;
  const acima = dim.getBlock({ x, y: topo.location.y + 1, z });
  if (!acima || acima.typeId !== "minecraft:air") return;
  if (regiao === "gelo") {
    if (id === "minecraft:grass_block" || id.includes("leaves") || id === "minecraft:stone" || id === "minecraft:gravel" || id === "minecraft:dirt") {
      acima.setPermutation(perm(["minecraft:snow_layer", "minecraft:snow"]));
    } else if (id === "minecraft:water" && r < 0.5) topo.setPermutation(perm(["minecraft:ice"]));
  } else if (regiao === "pantano") {
    if (id === "minecraft:grass_block") {
      if (r < 0.25) topo.setPermutation(perm(["minecraft:mud"]));
      else if (r < 0.4) topo.setPermutation(perm(["minecraft:podzol", "minecraft:coarse_dirt"]));
      else if (r < 0.5) acima.setPermutation(perm(["minecraft:moss_carpet", "minecraft:carpet"]));
    } else if (id === "minecraft:water" && r < 0.08) acima.setPermutation(perm(["minecraft:waterlily", "minecraft:lily_pad"]));
  } else if (regiao === "deserto") {
    if (id === "minecraft:sand" && r < 0.015) acima.setPermutation(perm(["minecraft:dead_bush", "minecraft:deadbush"]));
    else if (id === "minecraft:sand" && r > 0.995) acima.setPermutation(perm(["minecraft:cactus"]));
  } else if (regiao === "floresta" || regiao === "campo") {
    if (id === "minecraft:grass_block" && r < (regiao === "campo" ? 0.05 : 0.03)) {
      const f = ["minecraft:dandelion", "minecraft:poppy", "minecraft:cornflower", "minecraft:oxeye_daisy", "minecraft:allium"];
      acima.setPermutation(perm([f[Math.floor(r * 1000) % f.length], "minecraft:poppy"]));
    }
  } else if (regiao === "costa") {
    if (id === "minecraft:grass_block" && r < 0.2) topo.setPermutation(perm(["minecraft:coarse_dirt", "minecraft:gravel"]));
  }
}

function aleatorio(x, z) {
  let h = (x * 374761393 + z * 668265263) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
}

/** Repinta um chunk inteiro (gerador para runJob). */
function* repintar(dim, ckx, ckz, regiao) {
  const x0 = ckx * 16, z0 = ckz * 16;
  for (const [de, para] of REGRAS[regiao]) {
    const destino = perm(para);
    if (!destino) continue;
    const tipos = de.filter((t) => {
      try {
        return !!perm([t]) && perm([t]).type.id === t;
      } catch (e) {
        return false;
      }
    });
    if (!tipos.length) continue;
    for (const [y1, y2] of [[40, 167], [168, 295]]) {
      try {
        dim.fillBlocks(new BlockVolume({ x: x0, y: y1, z: z0 }, { x: x0 + 15, y: y2, z: z0 + 15 }), destino, {
          ignoreChunkBoundErrors: true,
          blockFilter: { includeTypes: tipos },
        });
      } catch (e) {
        /* chunk saiu da memória */
      }
    }
    yield;
  }
  for (let i = 0; i < 16; i++) {
    for (let j = 0; j < 16; j++) {
      try {
        enfeitar(dim, x0 + i, z0 + j, regiao, aleatorio(x0 + i, z0 + j));
      } catch (e) {
        /* nada */
      }
    }
    yield;
  }
}

function chunkCarregado(dim, ckx, ckz) {
  try {
    return !!dim.getBlock({ x: ckx * 16 + 8, y: 64, z: ckz * 16 + 8 });
  } catch (e) {
    return false;
  }
}

export function paisagemAtiva() {
  return ativo;
}

/** Chamado a cada ~1 s. */
export function tickPaisagem() {
  ativo = world.getDynamicProperty("sp:paisagem") !== false;
  if (!ativo || mundoErmeria()) return; // no mundo de Ermeria pronto a paisagem já vem feita
  const dim = world.getDimension("overworld");
  const spawn = world.getDefaultSpawnLocation();
  for (const p of world.getAllPlayers()) {
    if (p.dimension.id !== dim.id) continue;
    const pkx = Math.floor(p.location.x / 16), pkz = Math.floor(p.location.z / 16);
    for (let r = 0; r <= RAIO; r++) {
      for (let dx = -r; dx <= r; dx++) {
        for (let dz = -r; dz <= r; dz++) {
          if (Math.max(Math.abs(dx), Math.abs(dz)) !== r) continue;
          if (trabalhos >= MAX_TRABALHOS) return;
          const ckx = pkx + dx, ckz = pkz + dz, ck = `${ckx},${ckz}`;
          if (feitos.has(ck)) continue;
          if (!chunkCarregado(dim, ckx, ckz)) continue;
          feitos.add(ck);
          const cx = ckx * 16 + 8, cz = ckz * 16 + 8;
          if (reinoEm(cx, cz, spawn, 200)) continue; // os reinos além do véu têm paisagem própria
          const regiao = regiaoDe(cx, cz, spawn);
          if (!REGRAS[regiao]) continue;
          trabalhos++;
          system.runJob(
            (function* () {
              try {
                yield* repintar(dim, ckx, ckz, regiao);
              } finally {
                trabalhos--;
              }
            })(),
          );
        }
      }
    }
  }
  if (feitos.size > 30000) feitos.clear();
}
