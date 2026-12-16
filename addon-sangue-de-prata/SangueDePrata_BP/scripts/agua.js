// Água e natureza vivas (efeitos originais): espuma e ondas na praia, rastro de nado e de barco,
// respingo de mergulho, peixes que saltam e folhas que caem das árvores.
import { world, system, MolangVariableMap } from "@minecraft/server";
import { som } from "./util.js";

const PEIXES = ["minecraft:salmon", "minecraft:cod", "minecraft:tropicalfish"];
const BARCOS = ["minecraft:boat", "minecraft:chest_boat"];

/** cor (r, g, b) das folhas que caem, por árvore */
const CORES_FOLHA = {
  oak: [0.38, 0.62, 0.2], spruce: [0.24, 0.4, 0.26], birch: [0.55, 0.68, 0.28], jungle: [0.3, 0.6, 0.15],
  acacia: [0.5, 0.58, 0.18], dark_oak: [0.28, 0.48, 0.16], mangrove: [0.4, 0.58, 0.2], cherry: [0.95, 0.68, 0.8],
  azalea: [0.42, 0.62, 0.25], flowering_azalea: [0.75, 0.5, 0.75],
};
/** tons de outono que às vezes aparecem nas folhas de carvalho e carvalho-escuro */
const OUTONO = [[0.85, 0.32, 0.12], [0.92, 0.55, 0.15], [0.7, 0.16, 0.12], [0.9, 0.72, 0.2]];

const estado = new Map(); // id -> { naAgua, vy, t }

function vars(f) {
  const m = new MolangVariableMap();
  for (const k in f) m.setFloat("variable." + k, f[k]);
  return m;
}

function soltar(dim, nome, loc, v) {
  try {
    dim.spawnParticle(nome, loc, v ? vars(v) : undefined);
  } catch (e) {
    /* fora dos chunks carregados */
  }
}

function bloco(dim, x, y, z) {
  try {
    return dim.getBlock({ x, y, z });
  } catch (e) {
    return undefined;
  }
}

const ehAgua = (b) => !!b && (b.typeId === "minecraft:water" || b.typeId === "minecraft:flowing_water");
const ehSolido = (b) => !!b && !b.isAir && !b.isLiquid;

/** Superfície da água na coluna (x, z) perto da altura y0: devolve o y do bloco de água do topo. */
function superficie(dim, x, y0, z) {
  for (let y = y0 + 3; y >= y0 - 6; y--) {
    const b = bloco(dim, x, y, z);
    if (!b) return undefined;
    if (ehAgua(b)) {
      const cima = bloco(dim, x, y + 1, z);
      return cima && cima.isAir ? y : undefined;
    }
    if (ehSolido(b)) return undefined;
  }
  return undefined;
}

const LADOS = [[1, 0], [-1, 0], [0, 1], [0, -1]];

/** Espuma onde a água encosta na terra, e de vez em quando uma crista de onda correndo para a praia. */
function praia(p, dim, loc, e) {
  for (let k = 0; k < 5; k++) {
    const x = Math.floor(loc.x + (Math.random() - 0.5) * 28);
    const z = Math.floor(loc.z + (Math.random() - 0.5) * 28);
    const y = superficie(dim, x, Math.floor(loc.y), z);
    if (y === undefined) continue;
    let tx = 0, tz = 0;
    for (const [dx, dz] of LADOS) {
      const b = bloco(dim, x + dx, y, z + dz);
      const c = bloco(dim, x + dx, y + 1, z + dz);
      if (ehSolido(b) || ehSolido(c)) {
        tx += dx;
        tz += dz;
      }
    }
    if (tx === 0 && tz === 0) continue;
    soltar(dim, "sp:agua_espuma", { x: x + 0.5, y: y + 0.92, z: z + 0.5 });
    // crista: nasce 4 blocos mar adentro e corre até a areia
    if (Math.random() < 0.35) {
      const n = Math.hypot(tx, tz);
      const dx = tx / n, dz = tz / n;
      const ox = x + 0.5 - dx * 4, oz = z + 0.5 - dz * 4;
      if (superficie(dim, Math.floor(ox), y, Math.floor(oz)) === y) {
        soltar(dim, "sp:agua_crista", { x: ox, y: y + 0.93, z: oz }, { dx, dz });
        if (Math.random() < 0.3) som(dim, "random.splash", { x: x + 0.5, y: y + 1, z: z + 0.5 }, 0.12, 0.6);
      }
    }
  }
}

/** Rastro ao nadar ou remar; respingo ao mergulhar. */
function corpo(p, dim, loc, e) {
  let v;
  try {
    v = p.getVelocity();
  } catch (err) {
    return;
  }
  let barco;
  try {
    const r = p.getComponent("minecraft:riding");
    const m = r && r.entityRidingOn;
    if (m && BARCOS.includes(m.typeId)) barco = m;
  } catch (err) {
    /* sem montaria */
  }
  const naAgua = p.isInWater;
  if (barco) {
    const bv = barco.getVelocity();
    const vel = Math.hypot(bv.x, bv.z);
    if (vel > 0.06) {
      const bl = barco.location;
      const nx = bv.x / vel, nz = bv.z / vel;
      // dois braços de espuma atrás do barco, mais a marola dos remos
      for (const lado of [-1, 1]) {
        soltar(dim, "sp:agua_rastro", { x: bl.x - nx * 1.4 - nz * 0.7 * lado, y: bl.y + 0.35, z: bl.z - nz * 1.4 + nx * 0.7 * lado });
      }
      if (e.t % 3 === 0) soltar(dim, "sp:agua_anel", { x: bl.x - nz * 1.3, y: bl.y + 0.35, z: bl.z + nx * 1.3 }, { tam: 0.8 });
    }
  } else if (naAgua) {
    const vel = Math.hypot(v.x, v.z);
    const y = superficie(dim, Math.floor(loc.x), Math.floor(loc.y), Math.floor(loc.z));
    if (vel > 0.05 && y !== undefined && loc.y > y - 1.2) {
      soltar(dim, "sp:agua_rastro", { x: loc.x - v.x * 3, y: y + 0.93, z: loc.z - v.z * 3 });
    }
  }
  // mergulho: entrou na água vindo de cima com velocidade
  if (naAgua && !e.naAgua && e.vy < -0.45) {
    const y = superficie(dim, Math.floor(loc.x), Math.floor(loc.y) + 1, Math.floor(loc.z)) ?? Math.floor(loc.y);
    const forca = Math.min(1.6, -e.vy);
    const ponto = { x: loc.x, y: y + 0.95, z: loc.z };
    soltar(dim, "sp:agua_mergulho", ponto, { forca });
    soltar(dim, "sp:agua_anel", ponto, { tam: 1.5 + forca });
    soltar(dim, "sp:agua_espuma", ponto);
    som(dim, "random.splash", ponto, 0.6 + forca * 0.3, 0.8);
  }
  e.naAgua = naAgua;
  e.vy = v.y;
}

/** Peixes saltando perto do jogador, com respingo na saída e na volta. */
function peixes(p, dim, loc) {
  if (Math.random() > 0.25) return;
  let lista = [];
  try {
    for (const tipo of PEIXES) lista = lista.concat(dim.getEntities({ type: tipo, location: loc, maxDistance: 22 }));
  } catch (err) {
    return;
  }
  if (!lista.length) return;
  const f = lista[Math.floor(Math.random() * lista.length)];
  const fl = f.location;
  const y = superficie(dim, Math.floor(fl.x), Math.floor(fl.y) + 1, Math.floor(fl.z));
  if (y === undefined || fl.y < y - 2.5) return; // só peixes perto da superfície
  try {
    f.teleport({ x: fl.x, y: y + 0.6, z: fl.z });
    const a = Math.random() * Math.PI * 2;
    f.applyImpulse({ x: Math.cos(a) * 0.25, y: 0.55 + Math.random() * 0.2, z: Math.sin(a) * 0.25 });
  } catch (err) {
    return;
  }
  const ponto = { x: fl.x, y: y + 0.95, z: fl.z };
  soltar(dim, "sp:agua_gotas", ponto);
  soltar(dim, "sp:agua_anel", ponto, { tam: 1 });
  som(dim, "random.splash", ponto, 0.3, 1.4);
  system.runTimeout(() => {
    try {
      if (!f.isValid()) return;
      const l = f.location;
      const pt = { x: l.x, y: y + 0.95, z: l.z };
      soltar(dim, "sp:agua_gotas", pt);
      soltar(dim, "sp:agua_anel", pt, { tam: 1.2 });
      som(dim, "random.splash", pt, 0.25, 1.6);
    } catch (err) {
      /* sumiu */
    }
  }, 16);
}

/** Folhas soltando das copas acima e em volta do jogador. */
function folhas(p, dim, loc) {
  for (let k = 0; k < 6; k++) {
    const x = Math.floor(loc.x + (Math.random() - 0.5) * 24);
    const z = Math.floor(loc.z + (Math.random() - 0.5) * 24);
    const y = Math.floor(loc.y + 2 + Math.random() * 10);
    const b = bloco(dim, x, y, z);
    if (!b || !b.typeId.endsWith("leaves")) continue;
    const baixo = bloco(dim, x, y - 1, z);
    if (!baixo || !baixo.isAir) continue;
    const especie = b.typeId.replace("minecraft:", "").replace("_leaves", "");
    let c = CORES_FOLHA[especie] || CORES_FOLHA.oak;
    if ((especie === "oak" || especie === "dark_oak" || especie === "birch") && Math.random() < 0.4) {
      c = OUTONO[Math.floor(Math.random() * OUTONO.length)];
    }
    soltar(dim, "sp:folha_caindo", { x: x + Math.random(), y: y - 0.05, z: z + Math.random() }, { r: c[0], g: c[1], b: c[2] });
  }
}

let tick = 0;
export function tickAgua() {
  tick++;
  for (const p of world.getPlayers()) {
    let e = estado.get(p.id);
    if (!e) estado.set(p.id, (e = { naAgua: false, vy: 0, t: 0 }));
    e.t++;
    const dim = p.dimension;
    const loc = p.location;
    try {
      corpo(p, dim, loc, e);
      if (tick % 2 === 0) praia(p, dim, loc, e);
      if (tick % 3 === 0) folhas(p, dim, loc);
      if (tick % 15 === 0) peixes(p, dim, loc);
    } catch (err) {
      /* nada de efeito vale travar o jogo */
    }
  }
}

world.afterEvents.playerLeave.subscribe((ev) => estado.delete(ev.playerId));
