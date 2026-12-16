// Vilarejos espalhados pelo mapa e regiões temáticas (inspiradas no terreno de cada bioma)
import { world, system } from "@minecraft/server";
import { DADOS } from "./dados.js";
import { Obra, chao, carregado, gerarVila, temaDoTerreno, rngDe, placa } from "./construcao.js";
import { CELULA, hash, vilaValida, entradaVila, regiaoDe } from "./rede.js";
import { dist } from "./util.js";
import { povoarCasas } from "./povo.js";

const ocupadas = new Set();

function chaveVila(cx, cz) {
  return `sp:v_${cx}_${cz}`;
}

/** @returns {{nome:string, regiao:string, x:number, y:number, z:number, tipo:string}[]} */
export function listaVilas() {
  const v = world.getDynamicProperty("sp:lista_vilas");
  if (typeof v !== "string") return [];
  try {
    return JSON.parse(v);
  } catch (e) {
    return [];
  }
}

function registrarVila(info) {
  const l = listaVilas();
  l.push(info);
  while (l.length > 120) l.shift();
  world.setDynamicProperty("sp:lista_vilas", JSON.stringify(l));
}

/** Procura vilarejos ainda não construídos perto dos jogadores. Chamado a cada ~5 s. */
export function tickVilas() {
  const dim = world.getDimension("overworld");
  const spawn = world.getDefaultSpawnLocation();
  for (const p of world.getAllPlayers()) {
    if (p.dimension.id !== dim.id) continue;
    const pcx = Math.floor(p.location.x / CELULA), pcz = Math.floor(p.location.z / CELULA);
    for (let dx = -1; dx <= 1; dx++) {
      for (let dz = -1; dz <= 1; dz++) {
        const cx = pcx + dx, cz = pcz + dz;
        const chave = chaveVila(cx, cz);
        if (ocupadas.has(chave) || world.getDynamicProperty(chave) !== undefined) continue;
        const c = vilaValida(cx, cz, spawn);
        if (!c) {
          world.setDynamicProperty(chave, 0);
          continue;
        }
        const dxz = Math.hypot(c.x - p.location.x, c.z - p.location.z);
        if (dxz > 96) continue;
        if (!carregado(dim, c, 22)) continue;
        ocupadas.add(chave);
        construirVila(dim, c, cx, cz, chave);
        return; // uma por vez
      }
    }
  }
}

/** Parte dos povoados vira Quinta dos Vinhedos (terras amenas e quentes) ou Assentamento do Fiorde (norte gelado). */
function variante(tipo, c) {
  if (!tipo) return tipo;
  const h = Math.abs((Math.imul(Math.floor(c.x / 16), 73856093) ^ Math.imul(Math.floor(c.z / 16), 19349663)) % 6);
  if ((tipo === "campo" && h < 2) || (tipo === "deserto" && h === 0)) return "vinhedo";
  if ((tipo === "gelo" && h < 3) || (tipo === "costa" && h === 5)) return "nordico";
  return tipo;
}

function construirVila(dim, c, cx, cz, chave) {
  const tema = temaDoTerreno(dim, c);
  // com as Paisagens de Ermeria ligadas, o povoado segue a região do mod
  const tipo = variante(tema && world.getDynamicProperty("sp:paisagem") !== false ? regiaoDe(c.x, c.z, world.getDefaultSpawnLocation()) : tema, c);
  if (!tipo) {
    world.setDynamicProperty(chave, 0);
    ocupadas.delete(chave);
    return;
  }
  const v = DADOS.vilas[tipo];
  const g = chao(dim, c.x, c.z);
  if (!g) {
    ocupadas.delete(chave);
    return;
  }
  const y = Math.max(62, Math.min(160, g.id.includes("water") ? g.y + 1 : g.y + 1));
  const obra = new Obra(dim, { x: c.x, y, z: c.z });
  const semente = Math.floor(hash(cx * 7, cz * 13) * 1e9);
  /** @type {any} */
  const saida = {};
  system.runJob(
    (function* () {
      yield* gerarVila(obra, tipo, v, semente, saida);
      world.setDynamicProperty(chave, 1);
      ocupadas.delete(chave);
      registrarVila({ nome: v.nome, regiao: v.regiao, x: c.x, y, z: c.z, tipo });
      const e = entradaVila(c);
      placa(dim, { x: e.x + 2, z: e.z + 2 }, { x: 1, z: -1 }, `§l${v.nome}§r\n${v.regiao}`);
      system.runTimeout(() => povoarVila(dim, obra, v, saida, semente, tipo), 5);
    })(),
  );
}

/** @param {Obra} obra */
function povoarVila(dim, obra, v, saida, semente, tipo) {
  const rnd = rngDe(semente + 7);
  const abs = (r) => ({ x: obra.o.x + r.x + 0.5, y: obra.o.y + r.y, z: obra.o.z + r.z + 0.5 });
  // moradores de Ermeria: cada um com nome, ofício, casa, cama e posto de trabalho
  if (saida.casas && saida.casas.length) povoarCasas(dim, obra.o, saida.casas, { nome: v.nome, regiao: v.regiao, tipo, max: 16 });
  else
    for (const m of saida.moradores || []) {
      try {
        dim.spawnEntity("sp:aldeao", abs(m));
      } catch (e) {
        /* nada */
      }
    }
  if (saida.mercador) {
    try {
      const casa = abs(saida.mercador);
      const e = dim.spawnEntity("sp:mercador", casa);
      e.nameTag = `§eMercador\n§7${v.nome}`;
      e.setDynamicProperty("sp:casa", casa);
    } catch (e) {
      /* nada */
    }
  }
  // carroças paradas na entrada e na rua circular; botes ao lado da coca no cais
  for (const c of saida.carrocas || []) {
    try {
      const x = obra.o.x + c.x, z = obra.o.z + c.z;
      const g = chao(dim, x, z);
      if (g && !g.id.includes("water")) dim.spawnEntity("sp:carroca", { x: x + 0.5, y: g.y + 1, z: z + 0.5 });
    } catch (e) {
      /* nada */
    }
  }
  for (const b of saida.botes || []) {
    try {
      dim.spawnEntity("minecraft:boat", abs(b));
    } catch (e) {
      /* nada */
    }
  }
  if (rnd() < 0.5) {
    try {
      dim.spawnEntity("minecraft:iron_golem", abs({ x: 0, y: 0, z: 4 }));
    } catch (e) {
      /* nada */
    }
  }
  for (const p of dim.getPlayers({ location: obra.o, maxDistance: 120 })) {
    p.sendMessage(`§7Você avista um povoado: §f${v.nome}§7, em §f${v.regiao}§7.`);
  }
}

// ---------------------------------------------------------------------------
// Regiões: anuncia ao entrar em cada tipo de terra
// ---------------------------------------------------------------------------

const regiaoAtual = new Map();

export function tickRegioes() {
  for (const p of world.getAllPlayers()) {
    if (p.dimension.id !== "minecraft:overworld") continue;
    let tipo;
    try {
      tipo = temaDoTerreno(p.dimension, { x: Math.floor(p.location.x), z: Math.floor(p.location.z) });
      if (tipo && world.getDynamicProperty("sp:paisagem") !== false) tipo = regiaoDe(p.location.x, p.location.z, world.getDefaultSpawnLocation());
    } catch (e) {
      continue;
    }
    const atual = regiaoAtual.get(p.id) || { tipo: "", candidato: "", vezes: 0, ultimo: 0 };
    if (!tipo || tipo === atual.tipo) {
      atual.candidato = "";
      atual.vezes = 0;
      regiaoAtual.set(p.id, atual);
      continue;
    }
    if (atual.candidato === tipo) atual.vezes++;
    else {
      atual.candidato = tipo;
      atual.vezes = 1;
    }
    if (atual.vezes >= 2 && system.currentTick - atual.ultimo > 1200) {
      atual.tipo = tipo;
      atual.ultimo = system.currentTick;
      const v = DADOS.vilas[tipo];
      p.onScreenDisplay.setTitle("§7" + v.regiao, { subtitle: "§8~ região ~", fadeInDuration: 20, stayDuration: 50, fadeOutDuration: 30 });
    }
    regiaoAtual.set(p.id, atual);
  }
}

export function esquecerRegiao(id) {
  regiaoAtual.delete(id);
}

/** Vilarejo conhecido mais próximo (para o Diário). */
export function vilaMaisProxima(loc) {
  let melhor, d = Infinity;
  for (const v of listaVilas()) {
    const dd = dist(loc, v);
    if (dd < d) {
      d = dd;
      melhor = v;
    }
  }
  return melhor ? { ...melhor, d } : undefined;
}
