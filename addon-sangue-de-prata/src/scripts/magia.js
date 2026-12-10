// Caminhos de poder além da caça: Aprendiz da Lua Violeta (magia da torre) e Magia das Sombras (pacto proibido).
// Os dois se excluem. A magia violeta gasta Vigor e cresce com estudo; a sombria gasta o próprio sangue,
// cresce colhendo almas e deixa Corrupção, que tem consequências.
import { system, world } from "@minecraft/server";
import { ActionFormData, MessageFormData } from "@minecraft/server-ui";
import { st } from "./estado.js";
import { particula, som, vivo, vida, curar, efeito, danoMagico, somar, removerItem, contarItem, darItem } from "./util.js";

const EXCLUIR = ["player", "villager", "wandering_trader", "inanimate", "sp_bomba", "sp_npc"];
const NAO_VIVOS = ["minecraft:item", "minecraft:xp_orb", "minecraft:arrow", "minecraft:small_fireball", "minecraft:fireball"];

// ---------------------------------------------------------------------------
// magias
// ---------------------------------------------------------------------------

/** custo: Vigor (violeta) ou vida (sombra); nivel: círculo/marca mínima */
export const MAGIAS = {
  violeta: [
    { id: "seta", nome: "Seta Arcana", nivel: 1, custo: 15, desc: "Raio violeta que atravessa até 20 blocos." },
    { id: "luz", nome: "Luz da Lua", nivel: 1, custo: 25, desc: "Cura você e quem estiver perto." },
    { id: "passo", nome: "Passo Etéreo", nivel: 2, custo: 20, desc: "Some e reaparece 8 blocos à frente." },
    { id: "cristal", nome: "Prisão de Cristal", nivel: 2, custo: 30, desc: "Prende o alvo em ametista por 4 segundos." },
    { id: "escudo", nome: "Escudo Prismático", nivel: 3, custo: 35, desc: "Absorção forte e devolve parte dos golpes." },
    { id: "estrelas", nome: "Chuva de Estrelas", nivel: 3, custo: 60, desc: "Estrelas caem onde você olha." },
  ],
  sombra: [
    { id: "toque", nome: "Toque Necrótico", nivel: 1, custo: 1, desc: "Rouba a vida do inimigo à sua frente." },
    { id: "dardo", nome: "Dardo de Sombra", nivel: 1, custo: 3, desc: "Projétil que fere e murcha." },
    { id: "nevoa", nome: "Névoa Sombria", nivel: 2, custo: 4, desc: "Cega e murcha tudo ao redor." },
    { id: "corvo", nome: "Passo do Corvo", nivel: 2, custo: 2, desc: "Fica invisível e veloz por 6 segundos." },
    { id: "pacto", nome: "Pacto de Sangue", nivel: 3, custo: 6, desc: "Troca vida por força e resistência." },
    { id: "colheita", nome: "Colheita de Almas", nivel: 3, custo: 6, desc: "Fere todos os inimigos em 8 blocos e cura você." },
  ],
};

const NOME_NIVEL = { violeta: ["", "1º Círculo", "2º Círculo", "3º Círculo"], sombra: ["", "Primeira Marca", "Segunda Marca", "Terceira Marca"] };
// estudo (violeta) e almas (sombra) para chegar ao próximo nível
const PARA_SUBIR = { violeta: [0, 60, 160], sombra: [0, 40, 120] };
const CUSTO_SUBIR = [0, 100, 200]; // florins (violeta)

// ---------------------------------------------------------------------------
// estado
// ---------------------------------------------------------------------------

function n(p, chave, padrao = 0) {
  const v = p.getDynamicProperty(chave);
  return typeof v === "number" ? v : padrao;
}
export function caminho(p) {
  const v = p.getDynamicProperty("sp:caminho");
  return v === "violeta" || v === "sombra" ? v : "";
}
export function nivelMagia(p) {
  return n(p, "sp:circulo", 0);
}
function somar1(p, chave, qtd, max = 1e9) {
  const v = Math.min(max, Math.max(0, n(p, chave) + qtd));
  p.setDynamicProperty(chave, v);
  return v;
}

/** Linha para o Diário. */
export function linhaMagia(p) {
  const c = caminho(p);
  if (!c) return "§8Nenhum caminho de magia (fale com a Arquimaga, ou procure o Tomo das Sombras)";
  const nv = nivelMagia(p);
  if (c === "violeta") return `§dAprendiz da Lua Violeta §7— ${NOME_NIVEL.violeta[nv]} · estudo ${n(p, "sp:estudo")}`;
  return `§5Magia das Sombras §7— ${NOME_NIVEL.sombra[nv]} · almas ${n(p, "sp:almas")} · §cCorrupção ${n(p, "sp:corrupcao")}%`;
}

// ---------------------------------------------------------------------------
// alvos
// ---------------------------------------------------------------------------

function inimigos(dim, loc, raio) {
  return dim.getEntities({ location: loc, maxDistance: raio, excludeFamilies: EXCLUIR, excludeTypes: NAO_VIVOS }).filter((e) => vivo(e));
}

function alvoNaMira(p, alcance) {
  try {
    const hits = p.getEntitiesFromViewDirection({ maxDistance: alcance, excludeFamilies: EXCLUIR, excludeTypes: NAO_VIVOS });
    return hits.map((h) => h.entity).find((e) => vivo(e));
  } catch (err) {
    return undefined;
  }
}

function pontoNaMira(p, alcance) {
  try {
    const hit = p.getBlockFromViewDirection({ maxDistance: alcance });
    if (hit) return { x: hit.block.location.x + 0.5, y: hit.block.location.y + 1, z: hit.block.location.z + 0.5 };
  } catch (err) {
    /* sem bloco */
  }
  return somar(p.getHeadLocation(), p.getViewDirection(), alcance);
}

function raio(dim, a, dir, comp, nome) {
  for (let i = 1; i <= comp; i += 0.7) particula(dim, nome, somar(a, dir, i));
}

/** Cada acerto de magia violeta conta como estudo. */
function estudou(p, qtd = 1) {
  if (caminho(p) === "violeta") somar1(p, "sp:estudo", qtd);
}

function corromper(p, qtd) {
  const c = somar1(p, "sp:corrupcao", qtd, 100);
  if (c >= 100) {
    // o pacto cobra: a escuridão toma conta por um instante
    p.setDynamicProperty("sp:corrupcao", 80);
    efeito(p, "wither", 100, 1);
    efeito(p, "darkness", 160, 0);
    som(p.dimension, "mob.wither.ambient", p.location, 1, 0.5);
    p.sendMessage("§4As sombras cobram o preço do pacto. §7(Corrupção no máximo: purifique-se ou use menos magia.)");
  }
}

// ---------------------------------------------------------------------------
// lançar
// ---------------------------------------------------------------------------

const ultimo = new Map();

/** @param {import("@minecraft/server").Player} p */
export function usarLivroMagia(p, item) {
  const c = caminho(p);
  const esperado = item === "sp:grimorio_violeta" ? "violeta" : "sombra";
  if (item === "sp:tomo_sombrio" && !c) return system.run(() => oferecerPacto(p));
  if (c !== esperado) {
    p.onScreenDisplay.setActionBar(c ? "§7Este livro não responde a você: seu caminho é outro." : "§7As páginas estão em branco para você.");
    return;
  }
  if (p.isSneaking) return trocarMagia(p, c);
  lancar(p, c);
}

function disponiveis(p, c) {
  return MAGIAS[c].filter((m) => m.nivel <= nivelMagia(p));
}

function trocarMagia(p, c) {
  const lista = disponiveis(p, c);
  const i = (n(p, "sp:magia") + 1) % lista.length;
  p.setDynamicProperty("sp:magia", i);
  const m = lista[i];
  p.onScreenDisplay.setActionBar(`${c === "violeta" ? "§d" : "§5"}${m.nome} §7— ${m.custo} ${c === "violeta" ? "de Vigor" : "de vida"} · ${m.desc}`);
  som(p.dimension, "random.click", p.location, 0.6, c === "violeta" ? 1.6 : 0.7);
}

function lancar(p, c) {
  const t = system.currentTick;
  if (t - (ultimo.get(p.id) || 0) < 14) return;
  const lista = disponiveis(p, c);
  const m = lista[n(p, "sp:magia") % lista.length];
  const s = st(p);
  const nv = nivelMagia(p);
  if (c === "violeta") {
    if (s.vigor < m.custo) {
      p.onScreenDisplay.setActionBar("§cVigor insuficiente para " + m.nome);
      som(p.dimension, "note.bass", p.location, 0.8, 0.6);
      return;
    }
    s.vigor -= m.custo;
    s.sujo = true;
  } else {
    const h = vida(p);
    if (!h || h.currentValue <= m.custo + 1) {
      p.onScreenDisplay.setActionBar("§cVocê não tem sangue suficiente para " + m.nome);
      return;
    }
    h.setCurrentValue(h.currentValue - m.custo);
    particula(p.dimension, "minecraft:redstone_ore_dust_particle", somar(p.location, { x: 0, y: 1, z: 0 }));
    corromper(p, m.id === "colheita" ? 5 : m.id === "pacto" ? 4 : 2);
  }
  ultimo.set(p.id, t);
  // poder cresce com o nível (e com a corrupção, no caminho sombrio)
  const forca = (1 + 0.25 * (nv - 1)) * (c === "sombra" ? 1 + n(p, "sp:corrupcao") / 200 : 1);
  try {
    EFEITOS[m.id](p, forca);
  } catch (err) {
    /* alvo sumiu */
  }
}

const EFEITOS = {
  // ---- violeta ----
  seta(p, f) {
    const dim = p.dimension, cab = p.getHeadLocation(), dir = p.getViewDirection();
    raio(dim, cab, dir, 20, "minecraft:endrod");
    som(dim, "mob.evocation_illager.cast_spell", p.location, 1, 1.6);
    const alvo = alvoNaMira(p, 20);
    if (alvo) {
      danoMagico(alvo, 6 * f, p);
      particula(dim, "minecraft:critical_hit_emitter", alvo.location);
      estudou(p, 2);
    }
  },
  luz(p, f) {
    const dim = p.dimension;
    som(dim, "random.orb", p.location, 1, 0.6);
    for (const q of dim.getPlayers({ location: p.location, maxDistance: 6 })) {
      curar(q, 4 * f);
      efeito(q, "regeneration", 100, 0);
      for (let i = 0; i < 6; i++) particula(dim, "minecraft:totem_particle", somar(q.location, { x: Math.random() - 0.5, y: 0.5 + i * 0.3, z: Math.random() - 0.5 }));
    }
    estudou(p, 1);
  },
  passo(p) {
    const dim = p.dimension;
    const destino = pontoNaMira(p, 8);
    particula(dim, "minecraft:dragon_breath_trail", p.location);
    try {
      p.teleport(destino, { keepVelocity: false, checkForBlocks: true });
    } catch (err) {
      return;
    }
    particula(dim, "minecraft:dragon_breath_trail", destino);
    som(dim, "mob.endermen.portal", destino, 1, 1.4);
    estudou(p, 1);
  },
  cristal(p, f) {
    const alvo = alvoNaMira(p, 16);
    if (!alvo) return p.onScreenDisplay.setActionBar("§7A Prisão de Cristal não encontrou um alvo.");
    efeito(alvo, "slowness", Math.round(80 * f), 6);
    efeito(alvo, "weakness", Math.round(80 * f), 2);
    for (let t = 0; t < 80; t += 10)
      system.runTimeout(() => {
        if (!vivo(alvo)) return;
        for (let i = 0; i < 6; i++) {
          const a = (i / 6) * Math.PI * 2;
          particula(alvo.dimension, "minecraft:endrod", { x: alvo.location.x + Math.cos(a) * 0.8, y: alvo.location.y + 0.2 + (t / 80) * 1.6, z: alvo.location.z + Math.sin(a) * 0.8 });
        }
      }, t);
    som(alvo.dimension, "block.amethyst_block.chime", alvo.location, 2, 0.8);
    estudou(p, 2);
  },
  escudo(p, f) {
    efeito(p, "absorption", Math.round(300 * f), 2);
    efeito(p, "resistance", 160, 1);
    p.setDynamicProperty("sp:espelho_ate", system.currentTick + 160);
    som(p.dimension, "block.amethyst_block.resonate", p.location, 1.5, 1.2);
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * Math.PI * 2;
      particula(p.dimension, "minecraft:endrod", { x: p.location.x + Math.cos(a) * 1.2, y: p.location.y + 1, z: p.location.z + Math.sin(a) * 1.2 });
    }
    estudou(p, 1);
  },
  estrelas(p, f) {
    const dim = p.dimension;
    const c = pontoNaMira(p, 24);
    som(dim, "mob.evocation_illager.prepare_attack", p.location, 1.5, 1.4);
    for (let k = 0; k < 6; k++) {
      system.runTimeout(() => {
        const a = Math.random() * Math.PI * 2, r = Math.random() * 3;
        const pt = { x: c.x + Math.cos(a) * r, y: c.y, z: c.z + Math.sin(a) * r };
        raio(dim, somar(pt, { x: 0, y: 8, z: 0 }), { x: 0, y: -1, z: 0 }, 8, "minecraft:endrod");
        particula(dim, "minecraft:large_explosion", pt);
        som(dim, "random.explode", pt, 0.6, 1.6);
        for (const e of inimigos(dim, pt, 2.5)) {
          danoMagico(e, 5 * f, p);
          estudou(p, 1);
        }
      }, 6 + k * 6);
    }
  },
  // ---- sombra ----
  toque(p, f) {
    const alvo = alvoNaMira(p, 5);
    if (!alvo) return p.onScreenDisplay.setActionBar("§7Não há ninguém ao alcance do Toque Necrótico.");
    danoMagico(alvo, 6 * f, p);
    curar(p, 3 * f);
    for (let i = 0; i < 6; i++) particula(p.dimension, "minecraft:soul_particle", somar(alvo.location, { x: Math.random() - 0.5, y: 0.5 + i * 0.25, z: Math.random() - 0.5 }));
    som(p.dimension, "mob.wither.hurt", p.location, 0.6, 1.4);
  },
  dardo(p, f) {
    const dim = p.dimension, cab = p.getHeadLocation(), dir = p.getViewDirection();
    raio(dim, cab, dir, 18, "minecraft:soul_particle");
    som(dim, "mob.wither.shoot", p.location, 0.8, 1.2);
    const alvo = alvoNaMira(p, 18);
    if (alvo) {
      danoMagico(alvo, 7 * f, p);
      efeito(alvo, "wither", 80, 1);
    }
  },
  nevoa(p, f) {
    const dim = p.dimension;
    som(dim, "mob.wither.ambient", p.location, 1, 1.2);
    for (let i = 0; i < 24; i++) particula(dim, "minecraft:white_smoke_particle", somar(p.location, { x: Math.random() * 10 - 5, y: Math.random() * 2, z: Math.random() * 10 - 5 }));
    for (const e of inimigos(dim, p.location, 6)) {
      efeito(e, "blindness", 100, 0);
      efeito(e, "wither", Math.round(100 * f), 1);
      efeito(e, "slowness", 100, 1);
    }
  },
  corvo(p) {
    efeito(p, "invisibility", 120, 0, false);
    efeito(p, "speed", 120, 2, false);
    for (let i = 0; i < 12; i++) particula(p.dimension, "minecraft:soul_particle", somar(p.location, { x: Math.random() * 2 - 1, y: Math.random() * 2, z: Math.random() * 2 - 1 }));
    som(p.dimension, "mob.bat.takeoff", p.location, 1, 0.6);
  },
  pacto(p, f) {
    const dur = Math.round(400 * f);
    efeito(p, "strength", dur, 1);
    efeito(p, "resistance", dur, 0);
    efeito(p, "speed", dur, 0);
    particula(p.dimension, "minecraft:huge_explosion_emitter", p.location);
    som(p.dimension, "mob.warden.heartbeat", p.location, 1.5, 0.8);
  },
  colheita(p, f) {
    const dim = p.dimension;
    som(dim, "mob.warden.sonic_boom", p.location, 1, 0.8);
    for (let r = 1; r <= 8; r++)
      system.runTimeout(() => {
        for (let i = 0; i < r * 5; i++) {
          const a = (i / (r * 5)) * Math.PI * 2;
          particula(dim, "minecraft:soul_particle", { x: p.location.x + Math.cos(a) * r, y: p.location.y + 0.3, z: p.location.z + Math.sin(a) * r });
        }
      }, r * 2);
    let n = 0;
    for (const e of inimigos(dim, p.location, 8)) {
      danoMagico(e, 10 * f, p);
      n++;
    }
    curar(p, n * 1.5);
  },
};

/** O Escudo Prismático devolve metade do golpe a quem bateu (chamado no entityHurt). */
export function espelhar(p, atacante, dano) {
  if (n(p, "sp:espelho_ate") < system.currentTick || !atacante || !vivo(atacante)) return;
  danoMagico(atacante, dano * 0.5, p);
  particula(p.dimension, "minecraft:endrod", somar(p.location, { x: 0, y: 1, z: 0 }));
}

// ---------------------------------------------------------------------------
// caminho sombrio: pacto, almas e corrupção
// ---------------------------------------------------------------------------

async function oferecerPacto(p) {
  const r = await new MessageFormData()
    .title("§5§lTomo das Sombras")
    .body(
      "§7As páginas se abrem sozinhas. Uma voz fria sussurra:\n\n" +
        "§o§f\"Dê-me um pouco do seu sangue e eu lhe darei o que a prata nunca deu.\"§r\n\n" +
        "§c• Cada feitiço custa a sua própria vida.\n• Cada feitiço deixa Corrupção. Com muita Corrupção, as magas da torre recusam você e as sombras cobram o preço.\n" +
        "§c• Este caminho fecha para sempre o caminho da Lua Violeta.\n\n" +
        "§7Em troca: magia poderosa, que cresce com as almas que você colhe.",
    )
    .button1("§4Selar o pacto")
    .button2("Fechar o livro")
    .show(p);
  if (r.canceled || r.selection !== 0) return;
  if (caminho(p)) return;
  p.setDynamicProperty("sp:caminho", "sombra");
  p.setDynamicProperty("sp:circulo", 1);
  p.setDynamicProperty("sp:magia", 0);
  const h = vida(p);
  if (h) h.setCurrentValue(Math.max(1, h.currentValue - 6));
  efeito(p, "darkness", 100, 0);
  som(p.dimension, "mob.wither.spawn", p.location, 0.6, 1.4);
  for (let i = 0; i < 20; i++) particula(p.dimension, "minecraft:soul_particle", somar(p.location, { x: Math.random() * 2 - 1, y: Math.random() * 2.5, z: Math.random() * 2 - 1 }));
  p.onScreenDisplay.setTitle("§5Pacto Selado", { subtitle: "§7Primeira Marca · Agache e use o tomo para trocar de feitiço", fadeInDuration: 10, stayDuration: 70, fadeOutDuration: 20 });
}

/** Ao abater um monstro: o caminho sombrio colhe a alma (chefes valem 10). */
export function aoAbaterMagia(p, info) {
  if (caminho(p) !== "sombra" || !info) return;
  const almas = somar1(p, "sp:almas", info.chefe ? 10 : 1);
  particula(p.dimension, "minecraft:soul_particle", somar(p.location, { x: 0, y: 1.5, z: 0 }));
  const nv = nivelMagia(p);
  if (nv < 3 && almas >= PARA_SUBIR.sombra[nv] && (nv < 2 || n(p, "sp:alma_chefe") > 0 || info.chefe)) {
    if (info.chefe) p.setDynamicProperty("sp:alma_chefe", 1);
    p.setDynamicProperty("sp:circulo", nv + 1);
    som(p.dimension, "mob.wither.spawn", p.location, 0.5, 1.6);
    p.onScreenDisplay.setTitle(`§5${NOME_NIVEL.sombra[nv + 1]}`, { subtitle: "§7novos feitiços sombrios", fadeInDuration: 10, stayDuration: 60, fadeOutDuration: 20 });
  } else if (info.chefe) p.setDynamicProperty("sp:alma_chefe", 1);
}

/** A cada ~5 s: efeitos da corrupção e lenta purificação natural. */
export function tickMagia() {
  for (const p of world.getAllPlayers()) {
    try {
      if (caminho(p) !== "sombra") continue;
      const c = n(p, "sp:corrupcao");
      if (c <= 0) continue;
      if (system.currentTick - (ultimo.get(p.id) || 0) > 1200) somar1(p, "sp:corrupcao", -1);
      if (c >= 50 && Math.random() < 0.3)
        for (let i = 0; i < 3; i++) particula(p.dimension, "minecraft:soul_particle", somar(p.location, { x: Math.random() - 0.5, y: Math.random() * 2, z: Math.random() - 0.5 }));
      if (c >= 80 && Math.random() < 0.15) {
        efeito(p, "darkness", 60, 0, false);
        p.onScreenDisplay.setActionBar("§8...as sombras sussurram o seu nome...");
      }
    } catch (err) {
      /* jogador em transição */
    }
  }
}

/** A Arquimaga e as magas recusam quem tem muita corrupção. */
export function corrompido(p) {
  return caminho(p) === "sombra" && n(p, "sp:corrupcao") >= 40;
}

// ---------------------------------------------------------------------------
// caminho violeta: tela da Arquimaga
// ---------------------------------------------------------------------------

/** @param {import("@minecraft/server").Player} p */
export async function telaAprendiz(p) {
  const c = caminho(p);
  if (c === "sombra") {
    const r = await new ActionFormData()
      .title("§5Arquimaga Isolde")
      .body(`§o"Eu sinto o cheiro do pacto em você. Não ensino quem fez um acordo com as sombras."§r\n\n§7Corrupção: §c${n(p, "sp:corrupcao")}%`)
      .button("Purificar a corrupção\n§860 florins")
      .button("Voltar")
      .show(p);
    if (r.selection === 0) {
      if (!removerItem(p, "sp:florim", 60)) return p.sendMessage("§cVocê precisa de 60 florins.");
      p.setDynamicProperty("sp:corrupcao", 0);
      particula(p.dimension, "minecraft:totem_particle", somar(p.location, { x: 0, y: 1, z: 0 }));
      p.sendMessage("§dA Arquimaga queima a sombra do seu sangue. O pacto continua, mas a corrupção se foi.");
    }
    return;
  }
  if (!c) {
    const ametistas = contarItem(p, "minecraft:amethyst_shard");
    const florins = contarItem(p, "sp:florim");
    const r = await new MessageFormData()
      .title("§dTornar-se aprendiz")
      .body(
        "§o\"Quer aprender a magia da Lua Violeta? Ela pede paciência, não sangue.\"§r\n\n" +
          "§7• Você recebe o §dGrimório Violeta§7: use para lançar, agache e use para trocar de feitiço.\n" +
          "§7• As magias gastam §bVigor§7 e cada acerto conta como §destudo§7.\n" +
          "§7• Com estudo e florins você avança para o 2º e o 3º Círculo.\n" +
          "§c• Quem entra na torre não pode fazer pactos com as sombras.\n\n" +
          `§7Preço: §e50 florins §7(${florins}) e §d8 fragmentos de ametista §7(${ametistas})`,
      )
      .button1("Aceitar")
      .button2("Ainda não")
      .show(p);
    if (r.selection !== 0) return;
    if (florins < 50 || ametistas < 8) return p.sendMessage("§cFaltam florins ou ametistas.");
    removerItem(p, "sp:florim", 50);
    removerItem(p, "minecraft:amethyst_shard", 8);
    p.setDynamicProperty("sp:caminho", "violeta");
    p.setDynamicProperty("sp:circulo", 1);
    p.setDynamicProperty("sp:magia", 0);
    darItem(p, "sp:grimorio_violeta", 1);
    som(p.dimension, "block.enchanting_table.use", p.location, 1, 1.2);
    p.onScreenDisplay.setTitle("§dAprendiz da Lua Violeta", { subtitle: "§71º Círculo", fadeInDuration: 10, stayDuration: 60, fadeOutDuration: 20 });
    return;
  }
  // já é aprendiz: lições do círculo
  const nv = nivelMagia(p);
  const estudo = n(p, "sp:estudo");
  const lista = MAGIAS.violeta.map((m) => `${m.nivel <= nv ? "§d" : "§8"}${m.nome} §7(${NOME_NIVEL.violeta[m.nivel]})`).join("\n");
  if (nv >= 3) {
    await new ActionFormData().title("§dLua Violeta").body(`§dVocê alcançou o 3º Círculo.§r\n\n${lista}`).button("Pedir outro grimório").button("Voltar").show(p).then((r) => {
      if (r.selection === 0 && contarItem(p, "sp:grimorio_violeta") === 0) darItem(p, "sp:grimorio_violeta", 1);
    });
    return;
  }
  const precisa = PARA_SUBIR.violeta[nv];
  const custo = CUSTO_SUBIR[nv];
  const chefe = nv < 2 || Object.keys(st(p).kills).some((k) => DADOS_CHEFES.has(k));
  const r = await new ActionFormData()
    .title("§dLições do Círculo")
    .body(
      `§7Você está no §d${NOME_NIVEL.violeta[nv]}§7.\n\n${lista}\n\n` +
        `§7Para o ${NOME_NIVEL.violeta[nv + 1]}: §d${estudo}/${precisa} de estudo§7, §e${custo} florins` +
        (nv === 2 ? `§7 e ${chefe ? "§a" : "§c"}ter derrotado um chefe` : ""),
    )
    .button(`Fazer o exame\n§8${custo} florins`)
    .button("Pedir outro grimório")
    .button("Voltar")
    .show(p);
  if (r.selection === 1) {
    if (contarItem(p, "sp:grimorio_violeta") === 0) darItem(p, "sp:grimorio_violeta", 1);
    return;
  }
  if (r.selection !== 0) return;
  if (estudo < precisa || !chefe) return p.sendMessage("§7\"Ainda não. Estude mais: use as magias em combate.\"");
  if (!removerItem(p, "sp:florim", custo)) return p.sendMessage(`§cVocê precisa de ${custo} florins.`);
  p.setDynamicProperty("sp:circulo", nv + 1);
  som(p.dimension, "random.levelup", p.location, 1, 1.4);
  particula(p.dimension, "minecraft:totem_particle", somar(p.location, { x: 0, y: 1, z: 0 }));
  p.onScreenDisplay.setTitle(`§d${NOME_NIVEL.violeta[nv + 1]}`, { subtitle: "§7novas magias no grimório", fadeInDuration: 10, stayDuration: 60, fadeOutDuration: 20 });
}

const DADOS_CHEFES = new Set(["sp:guardiao_bosque", "sp:vampiro_ancestral", "sp:dragao_anciao", "sp:rainha_cripta", "sp:rei_espectro", "sp:renegado"]);
