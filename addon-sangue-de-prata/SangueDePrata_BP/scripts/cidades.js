// Capitais das quatro nações de Ermeria, com seus governantes, guardas e moradores
import { world, system } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { DADOS } from "./dados.js";
import { Obra, chao, carregado, gerarCidade, CIDADE_NPCS, CIDADE_CASAS, placa } from "./construcao.js";
import { povoarCasas } from "./povo.js";
import { posCapital, portoesCapital, nacaoDe, MEIO_CIDADE } from "./rede.js";
import { dist, som } from "./util.js";
import { eventoHistoria, falasHistoria } from "./historia.js";

const construindo = new Set();

/** @returns {{x:number,y:number,z:number,pronta:boolean}|undefined} */
export function infoCapital(id) {
  const v = world.getDynamicProperty("sp:cap_" + id);
  if (typeof v !== "string") return undefined;
  try {
    return JSON.parse(v);
  } catch (e) {
    return undefined;
  }
}

export function centroCapital(id) {
  return infoCapital(id) || { ...posCapital(id, world.getDefaultSpawnLocation()), y: 0, pronta: false };
}

function alturaBase(dim, alvo) {
  const ys = [];
  for (const [dx, dz] of [[0, 0], [-30, -30], [30, -30], [-30, 30], [30, 30], [0, -40], [0, 40], [-40, 0], [40, 0]]) {
    const g = chao(dim, alvo.x + dx, alvo.z + dz);
    if (g) ys.push(g.id.includes("water") ? g.y + 1 : g.y + 1);
  }
  ys.sort((a, b) => a - b);
  const y = ys.length ? ys[Math.floor(ys.length / 2)] : 70;
  return Math.max(64, Math.min(130, y));
}

/** Ergue as capitais perto dos jogadores e mantém seus moradores. Chamado a cada ~5 s. */
export function tickCidades() {
  const dim = world.getDimension("overworld");
  const spawn = world.getDefaultSpawnLocation();
  for (const id of DADOS.ordemNacoes) {
    const info = infoCapital(id);
    const alvo = info || posCapital(id, spawn);
    const perto = world.getAllPlayers().filter((p) => p.dimension.id === dim.id && Math.hypot(p.location.x - alvo.x, p.location.z - alvo.z) < 150);
    if (!perto.length) continue;
    if (!info || !info.pronta) {
      if (construindo.has(id)) continue;
      // a cidade é grande: mantém a área carregada enquanto é erguida
      try {
        dim.runCommand(`tickingarea add circle ${alvo.x} 100 ${alvo.z} 4 sp_cap_${id} true`);
      } catch (e) {
        /* nada */
      }
      if (!carregado(dim, alvo, 46)) continue;
      construindo.add(id);
      construir(dim, id, alvo);
      continue;
    }
    if (perto.some((p) => dist(p.location, info) < 80) && carregado(dim, info, 30)) povoar(dim, id, info);
  }
}

function construir(dim, id, alvo) {
  const n = DADOS.nacoes[id];
  const y = alturaBase(dim, alvo);
  const centro = { x: alvo.x, y, z: alvo.z };
  const obra = new Obra(dim, centro);
  system.runJob(
    (function* () {
      try {
        yield* gerarCidade(obra, n, alvo.x * 31 + alvo.z);
        world.setDynamicProperty("sp:cap_" + id, JSON.stringify({ ...centro, pronta: true }));
        for (const g of portoesCapital(centro)) {
          const fx = Math.sign(g.x - centro.x), fz = Math.sign(g.z - centro.z);
          placa(dim, { x: g.x + (fz !== 0 ? 4 : 0), z: g.z + (fx !== 0 ? 4 : 0) }, { x: fx, z: fz }, `§l${n.capital}§r\n${n.nome}\n§o${n.lema}`);
        }
        for (const p of dim.getPlayers({ location: centro, maxDistance: 200 })) {
          p.onScreenDisplay.setTitle("§6" + n.capital, { subtitle: "§7capital de " + n.nome, fadeInDuration: 10, stayDuration: 60, fadeOutDuration: 20 });
          som(dim, "bell.use", p.location, 0.8, 0.8);
        }
        try {
          dim.runCommand(`tickingarea remove sp_cap_${id}`);
        } catch (e) {
          /* nada */
        }
        system.runTimeout(() => povoar(dim, id, centro), 10);
      } finally {
        construindo.delete(id);
      }
    })(),
  );
}

function criar(dim, tipo, casa, nome) {
  try {
    const e = dim.spawnEntity(tipo, casa);
    if (nome) e.nameTag = nome;
    e.setDynamicProperty("sp:casa", casa);
    return e;
  } catch (err) {
    return undefined;
  }
}

function povoar(dim, id, info) {
  const n = DADOS.nacoes[id];
  const abs = (r) => ({ x: info.x + r.x + 0.5, y: info.y + r.y, z: info.z + r.z + 0.5 });
  let presentes = [];
  try {
    presentes = dim.getEntities({ location: info, maxDistance: MEIO_CIDADE + 6, families: ["sp_nacao_" + id] });
  } catch (e) {
    return;
  }
  if (!presentes.some((e) => e.typeId === "sp:rei_" + id)) {
    const r = criar(dim, "sp:rei_" + id, abs(CIDADE_NPCS.rei), `§6${n.governante}\n§7${n.nome}`);
    try {
      r?.setRotation({ x: 0, y: 180 });
    } catch (e) {
      /* nada */
    }
  }
  const guardas = presentes.filter((e) => e.typeId === "sp:guarda_" + id).length;
  for (let i = guardas; i < CIDADE_NPCS.guardas.length; i++) criar(dim, "sp:guarda_" + id, abs(CIDADE_NPCS.guardas[i]), `§7Guarda de ${n.capital}`);
  // moradores e mercador só na primeira vez
  const chave = "sp:cap_povo_" + id;
  if (world.getDynamicProperty(chave) !== true) {
    world.setDynamicProperty(chave, true);
    // moradores com ofício, casa e rotina (as casas da capital recém-erguida)
    if (CIDADE_CASAS.length)
      povoarCasas(dim, { x: info.x, y: info.y, z: info.z }, CIDADE_CASAS, { nome: n.capital, regiao: n.nome, tipo: n.id, max: 16, praca: { x: 0, z: -28 }, raioPraca: 4 });
    else for (const m of CIDADE_NPCS.moradores) criar(dim, "sp:aldeao", abs(m));
    const merc = criar(dim, "sp:mercador", abs(CIDADE_NPCS.mercador), `§eMercador\n§7${n.capital}`);
    void merc;
    for (const c of [{ x: 10, y: 0, z: -27 }, { x: -3, y: 0, z: 30 }]) {
      try {
        dim.spawnEntity("sp:carroca", abs(c));
      } catch (e) {
        /* nada */
      }
    }
  }
}

// ---------------------------------------------------------------------------
// Conversa com o governante
// ---------------------------------------------------------------------------

/** @param {import("@minecraft/server").Player} p */
export async function falarComRei(p, id) {
  const n = DADOS.nacoes[id];
  // a história tem prioridade: se o governante tem algo a dizer na missão atual, diz agora
  if (await eventoHistoria(p, "falar", "rei:" + id)) return;
  const extra = falasHistoria(p, id);
  const r = await new ActionFormData()
    .title(`§l${n.governante}`)
    .body(`§o"${n.falas[Math.floor(Math.random() * n.falas.length)]}"§r\n\n${extra}`)
    .button("Sobre " + n.nome)
    .button("Pedir trabalho")
    .button("Retirar-se")
    .show(p);
  if (r.selection === 0) {
    await new ActionFormData()
      .title(n.nome)
      .body(`§7Capital: §f${n.capital}\n§7Governante: §f${n.governante}\n§7Lema: §o${n.lema}§r\n\n${n.desc}\n\n§7${n.persona}`)
      .button("Voltar")
      .show(p);
    return falarComRei(p, id);
  }
  if (r.selection === 1) {
    const { telaContratos } = await import("./ui.js");
    return telaContratos(p);
  }
}

// ---------------------------------------------------------------------------
// Fronteiras: anuncia a nação ao cruzar de uma para outra
// ---------------------------------------------------------------------------

const nacaoAtual = new Map();
export function tickFronteiras() {
  const spawn = world.getDefaultSpawnLocation();
  for (const p of world.getAllPlayers()) {
    if (p.dimension.id !== "minecraft:overworld") continue;
    const n = nacaoDe(p.location.x, p.location.z, spawn) || "";
    const antes = nacaoAtual.get(p.id);
    nacaoAtual.set(p.id, n);
    if (antes === undefined || antes === n) continue;
    if (!n) {
      p.onScreenDisplay.setTitle("§fTerras da Encruzilhada", { subtitle: "§8terras livres", fadeInDuration: 20, stayDuration: 50, fadeOutDuration: 30 });
      continue;
    }
    /** @type {any} */
    const d = DADOS.nacoes[n];
    p.onScreenDisplay.setTitle("§6" + d.nome, { subtitle: `§7${d.governante} · capital ${d.capital}`, fadeInDuration: 20, stayDuration: 60, fadeOutDuration: 30 });
  }
}

/** Linhas para o mapa do Diário. */
export function linhasCapitais(p) {
  return DADOS.ordemNacoes.map((id) => {
    const n = DADOS.nacoes[id];
    const c = infoCapital(id);
    if (c && c.pronta) return `§6${n.capital} §7(${n.nome}) — §e${c.x}, ${c.y}, ${c.z} §8(${Math.round(dist(p.location, c))} blocos)`;
    const pc = centroCapital(id);
    return `§8${n.capital} (${n.nome}, ${n.direcao}) — perto de §7${Math.round(pc.x)}, ${Math.round(pc.z)}`;
  });
}

