// Sangue de Prata — Caçadores de Monstros
// Ponto de entrada do script: eventos e laço principal.
import { world, system, Player, ItemStack } from "@minecraft/server";
import { DADOS } from "./dados.js";
import { st, salvar, esquecer, vigorMax, toxMax, setCompleto, nivel, protecaoArmadura } from "./estado.js";
import {
  processando, particula, som, vivo, garantirEfeito, efeito, barra, temItemPrefixo, itemSecundario, itemNaMao, darItem, somar, dist,
} from "./util.js";
import {
  golpeJogador, golpeMonstro, lancarRuna, trocarRuna, tickArmadilhas, beberElixir, aplicarOleo, explodirBomba, imuneVeneno,
} from "./combate.js";
import { tickHabilidades, usarRitual } from "./chefes.js";
import { abrirDiario, telaEscolha, progressoContrato, abrirComTentativas, telaContratos, telaLoja } from "./ui.js";
import { telaEscolhaInicial, tickNpcs, falarComMestre, falarComBruxo } from "./fortaleza.js";
import { tickVilas, tickRegioes, esquecerRegiao } from "./vilas.js";
import { telaMeditacao, marcarCombate, esquecerMeditacao } from "./meditacao.js";
import { abrirLivro } from "./livro.js";
import { tickEstradas } from "./estradas.js";
import { usarApito, tickMontarias, aoMorrer } from "./montaria.js";
import { golpePesado, estourarCarnical, PESADOS } from "./impacto.js";
import { tickAcademia, falarComArquimaga, falarComMaga } from "./academia.js";
import { tickCidades, falarComRei, tickFronteiras } from "./cidades.js";
import { tickPaisagem } from "./paisagem.js";
import { tickHistoria, eventoHistoria, aoAbaterHistoria, chefeDerrotado, linhaRastreador, falarComElowen, tickElowen } from "./historia.js";
import { tickReinos, aoRenascerReinos } from "./reinos.js";
import { abrirAtlas } from "./atlas.js";
import { tickPovo, falarComMorador } from "./povo.js";
import { usarLivroMagia, aoAbaterMagia, espelhar, tickMagia } from "./magia.js";
import { definirLimiteVilas } from "./rede.js";
import { tickAgua } from "./agua.js";

// ---------------------------------------------------------------------------
// Mundo de Ermeria (continente montado bloco por bloco): o level.dat dele traz a marca
// functionCommandLimit = 10528; na primeira vez a escolha fica salva no mundo.
// ---------------------------------------------------------------------------

export const MARCA_ERMERIA = 10528;
export const RAIO_VILAS_ERMERIA = 1560;
system.run(() => {
  try {
    if (world.getDynamicProperty("sp:ermeria") === undefined) {
      world.setDynamicProperty("sp:ermeria", world.gameRules.functionCommandLimit === MARCA_ERMERIA);
    }
    if (world.getDynamicProperty("sp:ermeria") === true) definirLimiteVilas(RAIO_VILAS_ERMERIA);
  } catch (e) {
    // mundo ainda carregando: fica como mundo comum
  }
});

// ---------------------------------------------------------------------------
// Uso de itens
// ---------------------------------------------------------------------------

world.afterEvents.itemUse.subscribe((ev) => {
  const p = ev.source;
  const id = ev.itemStack.typeId;
  if (!id.startsWith("sp:")) return;

  if (id === "sp:apito") return usarApito(p);
  if (id === "sp:livro_cacador") return abrirComTentativas(p, abrirLivro);
  if (id === "sp:atlas") return abrirComTentativas(p, abrirAtlas);
  if (id === "sp:diario") return abrirComTentativas(p, p.isSneaking ? telaMeditacao : abrirDiario);
  if (id === "sp:gravura_runas") return p.isSneaking ? trocarRuna(p) : lancarRuna(p);
  if (id === "sp:grimorio_violeta" || id === "sp:tomo_sombrio") return usarLivroMagia(p, id);
  if (id.startsWith("sp:oleo_")) return aplicarOleo(p, id);
  if (id.startsWith("sp:ritual_")) return usarRitual(p, id);
  if (id.startsWith("sp:colar_")) return sentidos(p);
});

world.afterEvents.itemCompleteUse.subscribe((ev) => {
  const id = ev.itemStack.typeId;
  if (DADOS.elixires[id]) beberElixir(ev.source, id, (p) => abrirComTentativas(p, telaEscolha));
});

// ---------------------------------------------------------------------------
// Combate
// ---------------------------------------------------------------------------

// NPCs importantes (bruxos, mestres, mercadores, magas, reis, Elowen) apanham dos monstros, mas não morrem:
// quando a vida chega à metade eles recuam, ganham resistência e se recuperam. Moradores e guardas podem cair.
const ESSENCIAL = /^sp:(bruxo_|mestre_|mercador|maga|arquimaga|rei_|elowen)/;

function protegerNpc(npc) {
  const vida = npc.getComponent("minecraft:health");
  if (!vida || vida.currentValue > vida.effectiveMax * 0.5) return;
  try {
    vida.setCurrentValue(vida.effectiveMax * 0.75);
    npc.addEffect("resistance", 200, { amplifier: 2, showParticles: true });
    npc.addEffect("regeneration", 200, { amplifier: 1, showParticles: false });
    for (let i = 0; i < 8; i++)
      particula(npc.dimension, "minecraft:villager_happy", somar(npc.location, { x: Math.random() - 0.5, y: 0.4 + i * 0.2, z: Math.random() - 0.5 }));
  } catch (e) {
    /* NPC deixou de existir */
  }
}

world.afterEvents.entityHurt.subscribe((ev) => {
  const alvo = ev.hurtEntity;
  if (processando.has(alvo.id)) return;
  if (ESSENCIAL.test(alvo.typeId)) return protegerNpc(alvo);
  const fonte = ev.damageSource;
  const atk = fonte.damagingEntity;
  if (alvo instanceof Player) marcarCombate(alvo);
  if (!atk) return;
  if (alvo instanceof Player) espelhar(alvo, atk, ev.damage);
  if (PESADOS[atk.typeId] && fonte.cause === "entityAttack") golpePesado(atk, alvo);
  if (atk instanceof Player) marcarCombate(atk);
  try {
    if (alvo instanceof Player && fonte.cause === "entityAttack" && esquivaGato(alvo, ev.damage)) return;
    if (alvo instanceof Player) absorverComArmadura(alvo, ev.damage);
    if (atk instanceof Player && fonte.cause === "entityAttack") {
      golpeJogador(atk, alvo, ev.damage);
    } else if (DADOS.monstros[atk.typeId] && (fonte.cause === "entityAttack" || fonte.cause === "projectile")) {
      golpeMonstro(atk, alvo, ev.damage);
    }
  } catch (e) {
    /* alvo deixou de existir */
  }
});

/** Escola do Gato: chance de esquivar e recuperar o dano recebido. */
function esquivaGato(p, dano) {
  const s = st(p);
  if (s.escola !== "gato") return false;
  const chance = setCompleto(p, s) ? 0.25 : 0.15;
  if (Math.random() >= chance) return false;
  try {
    /** @type {any} */
    const h = p.getComponent("minecraft:health");
    h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + dano));
  } catch (e) {
    return false;
  }
  p.onScreenDisplay.setActionBar("§e§lEsquiva!");
  particula(p.dimension, "minecraft:knockback_roar_particle", somar(p.location, { x: 0, y: 1, z: 0 }));
  som(p.dimension, "mob.cat.hiss", p.location, 0.5, 1.4);
  return true;
}

/** A armadura de escola devolve parte do dano recebido; a parte cresce com o nível do caçador. */
function absorverComArmadura(p, dano) {
  const red = protecaoArmadura(p, st(p));
  if (red <= 0 || dano <= 0) return;
  try {
    /** @type {any} */
    const h = p.getComponent("minecraft:health");
    if (h.currentValue <= 0) return;
    h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + dano * red));
  } catch (e) {
    /* nada */
  }
}

world.afterEvents.entityDie.subscribe(aoMorrer);

world.afterEvents.entityDie.subscribe((ev) => {
  const morto = ev.deadEntity;
  let tipo;
  try {
    tipo = morto.typeId;
  } catch (e) {
    return;
  }
  const info = DADOS.monstros[tipo];
  if (!info) return;
  const killer = ev.damageSource.damagingEntity;
  let loc, dim;
  try {
    loc = morto.location;
    dim = morto.dimension;
  } catch (e) {
    /* sem localização */
  }
  if (["sp:renegado", "sp:rei_espectro", "sp:dragao_anciao"].includes(tipo) && loc && dim) chefeDerrotado(tipo, loc, dim.id);
  if (tipo === "sp:carnical" && loc && dim) estourarCarnical(dim, loc);
  if (killer instanceof Player) {
    aoAbaterHistoria(killer, tipo);
    aoAbaterMagia(killer, info);
    const s = st(killer);
    const novo = !s.kills[tipo];
    s.kills[tipo] = (s.kills[tipo] || 0) + 1;
    s.sujo = true;
    if (novo) killer.sendMessage(`§b[Bestiário] §fNova entrada: §l${info.nome}§r§f. Abra o Diário para ver as fraquezas.`);
    const antes = nivel({ ...s, kills: { ...s.kills, [tipo]: s.kills[tipo] - 1 } });
    if (nivel(s) > antes) {
      killer.sendMessage(`§e§lNível de caçador ${nivel(s)}! §r§7Vigor máximo aumentado.`);
      som(killer.dimension, "random.levelup", killer.location, 1, 1.2);
    }
    if (loc && dim && info.florins > 0) {
      try {
        dim.spawnItem(new ItemStack("sp:florim", info.florins), loc);
      } catch (e) {
        darItem(killer, "sp:florim", info.florins);
      }
    }
    progressoContrato(killer, tipo);
  }
  if (info.chefe) {
    world.sendMessage(`§6§l${info.nome} foi derrotado${killer instanceof Player ? " por " + killer.name : ""}!`);
    if (dim && loc) som(dim, "ui.toast.challenge_complete", loc, 1, 1);
  }
});

// ---------------------------------------------------------------------------
// Bombas
// ---------------------------------------------------------------------------

function aoAcertarProjetil(ev) {
  let tipo;
  try {
    tipo = ev.projectile.typeId;
  } catch (e) {
    return;
  }
  if (!DADOS.bombas[tipo]) return;
  explodirBomba(tipo, ev.dimension, ev.location, ev.source);
}
world.afterEvents.projectileHitBlock.subscribe(aoAcertarProjetil);
world.afterEvents.projectileHitEntity.subscribe(aoAcertarProjetil);

// ---------------------------------------------------------------------------
// Jogadores
// ---------------------------------------------------------------------------

world.afterEvents.playerSpawn.subscribe((ev) => {
  const p = ev.player;
  system.runTimeout(() => aoRenascerReinos(p), 5);
  if (!ev.initialSpawn) return;
  if (p.getDynamicProperty("sp:recebeu_atlas") !== true) {
    p.setDynamicProperty("sp:recebeu_atlas", true);
    system.runTimeout(() => {
      darItem(p, "sp:atlas", 1);
      p.sendMessage("§6Novo: §fvocê recebeu o §4Atlas e Crônicas de Ermeria§f, o livro do mundo: nações, reis, cidades e a saga.");
    }, 100);
  }
  if (p.getDynamicProperty("sp:recebeu") !== true) {
    p.setDynamicProperty("sp:recebeu", true);
    system.runTimeout(() => {
      darItem(p, "sp:diario", 1);
      darItem(p, "sp:livro_cacador", 1);
      p.sendMessage("§7§l=== Sangue de Prata ===");
      p.sendMessage("§fVocê recebeu o §6Diário do Caçador§f (bestiário, contratos, mapa) e o §bLivro do Caçador§f, o manual com receitas e símbolos.");
    }, 40);
  }
  // Caçadores de versões anteriores recebem o apito do cavalo uma vez
  if (st(p).escola && p.getDynamicProperty("sp:recebeu_apito") !== true) {
    p.setDynamicProperty("sp:recebeu_apito", true);
    system.runTimeout(() => {
      darItem(p, "sp:apito", 1);
      p.sendMessage("§6Novo: §fvocê recebeu o §6Apito do Caçador§f. Use para chamar seu cavalo!");
    }, 80);
  }
  // Sem escola: a Prova das Mutações aparece logo que o jogador entra
  if (!st(p).escola) {
    system.runTimeout(() => {
      telaEscolhaInicial(p, true).catch(() => {});
    }, 60);
  }
});

// ---------------------------------------------------------------------------
// NPCs e Quadro de Avisos
// ---------------------------------------------------------------------------

world.afterEvents.playerInteractWithEntity.subscribe((ev) => {
  const p = ev.player;
  const npc = ev.target;
  let tipo;
  try {
    tipo = npc.typeId;
  } catch (e) {
    return;
  }
  if (tipo.startsWith("sp:mestre_"))
    return abrirComTentativas(p, async (j) => {
      if (!(await eventoHistoria(j, "falar", "mestre"))) return falarComMestre(j, tipo.slice(10));
    });
  if (tipo === "sp:aldeao") return abrirComTentativas(p, (j) => falarComMorador(j, npc));
  if (tipo === "sp:arquimaga") return abrirComTentativas(p, falarComArquimaga);
  if (tipo === "sp:maga") return abrirComTentativas(p, (j) => falarComMaga(j, npc));
  if (tipo === "sp:elowen") return abrirComTentativas(p, falarComElowen);
  if (tipo.startsWith("sp:rei_")) return abrirComTentativas(p, (j) => falarComRei(j, tipo.slice(7)));
  if (tipo.startsWith("sp:guarda_")) {
    const falas = ["Circulando, caçador.", "Sem confusão dentro dos muros.", "Dizem que o rei recebe caçadores no salão do trono.", "Vi luzes estranhas no céu ontem à noite."];
    return p.sendMessage(`§7Guarda: §o"${falas[Math.floor(Math.random() * falas.length)]}"`);
  }
  if (tipo.startsWith("sp:bruxo_")) return abrirComTentativas(p, (j) => falarComBruxo(j, npc, tipo.slice(9)));
  if (tipo === "sp:mercador")
    return abrirComTentativas(p, async (j) => {
      if (!(await eventoHistoria(j, "falar", "mercador"))) return telaLoja(j);
    });
});

// Meditar junto a uma fogueira: agache e use a fogueira com a mão vazia
world.afterEvents.playerInteractWithBlock.subscribe((ev) => {
  const p = ev.player;
  let tipo;
  try {
    tipo = ev.block.typeId;
  } catch (e) {
    return;
  }
  if (!tipo.includes("campfire") || !p.isSneaking || ev.itemStack) return;
  abrirComTentativas(p, telaMeditacao);
});

world.beforeEvents.worldInitialize.subscribe((ev) => {
  ev.blockComponentRegistry.registerCustomComponent("sp:quadro", {
    onPlayerInteract: (e) => {
      if (e.player) abrirComTentativas(e.player, telaContratos);
    },
  });
});

world.afterEvents.playerLeave.subscribe((ev) => {
  esquecer(ev.playerId);
  esquecerRegiao(ev.playerId);
  esquecerMeditacao(ev.playerId);
});
world.beforeEvents.playerLeave.subscribe((ev) => {
  try {
    salvar(ev.player);
  } catch (e) {
    /* jogador já saiu */
  }
});

/** Sentidos do caçador: destaca monstros próximos ao usar o colar. */
function sentidos(p) {
  const s = st(p);
  if (system.currentTick - s.ultimoSentido < 60) return;
  s.ultimoSentido = system.currentTick;
  const raio = s.escola === "lince" ? 48 : 32;
  const ms = p.dimension.getEntities({ location: p.location, maxDistance: raio, families: ["sp_monstro"] });
  som(p.dimension, "beacon.activate", p.location, 0.6, 1.8);
  if (ms.length === 0) {
    p.sendMessage("§7O colar está quieto. Nenhum monstro por perto.");
    return;
  }
  const linhas = ms
    .map((e) => ({ e, d: dist(e.location, p.location) }))
    .sort((a, b) => a.d - b.d)
    .slice(0, 8)
    .map(({ e, d }) => `§c• ${DADOS.monstros[e.typeId]?.nome ?? e.typeId} §7a ${Math.round(d)} blocos`);
  p.sendMessage("§6O colar vibra! Monstros sentidos:\n" + linhas.join("\n"));
  for (let k = 0; k < 6; k++) {
    system.runTimeout(() => {
      for (const e of ms) {
        if (!vivo(e)) continue;
        particula(e.dimension, "minecraft:villager_angry", somar(e.location, { x: 0, y: 2.2, z: 0 }));
        particula(e.dimension, "minecraft:endrod", somar(e.location, { x: 0, y: 1, z: 0 }));
      }
    }, k * 10);
  }
}

// ---------------------------------------------------------------------------
// Laço principal (a cada 10 ticks = 0,5 s)
// ---------------------------------------------------------------------------

const EFEITOS_ESCOLA = {
  lobo: (p) => {
    // Adrenalina: força e regeneração quando a vida está baixa
    const v = vidaPct(p);
    if (v < 0.3) {
      garantirEfeito(p, "strength", 0, 100);
      garantirEfeito(p, "regeneration", 0, 100);
    }
  },
  gato: (p, c) => {
    garantirEfeito(p, "speed", c ? 1 : 0, 200);
    garantirEfeito(p, "jump_boost", 0, 200);
  },
  grifo: () => {},
  urso: (p, c) => {
    garantirEfeito(p, "health_boost", 1, 600, 200);
    garantirEfeito(p, "resistance", c ? 1 : 0, 200);
  },
  vibora: (p, c) => {
    if (p.isSneaking) garantirEfeito(p, "invisibility", 0, 60, 30);
    if (c) garantirEfeito(p, "speed", 0, 200);
  },
  manticora: (p) => garantirEfeito(p, "night_vision", 0, 600, 260),
  garca: (p, c) => {
    garantirEfeito(p, "water_breathing", 0, 200);
    if (p.isInWater) {
      garantirEfeito(p, "conduit_power", 0, 200);
      if (c) garantirEfeito(p, "regeneration", 0, 100);
    }
  },
  lince: (p, c) => {
    if (p.isSneaking || c) garantirEfeito(p, "night_vision", 0, 600, 260);
  },
};

/** @param {import("@minecraft/server").Player} p */
function vidaPct(p) {
  try {
    /** @type {any} */
    const h = p.getComponent("minecraft:health");
    return h.currentValue / h.effectiveMax;
  } catch (e) {
    return 1;
  }
}

const TROFEUS = {
  "sp:trofeu_guardiao": (p) => garantirEfeito(p, "regeneration", 0, 200),
  "sp:trofeu_vampiro": (p) => garantirEfeito(p, "night_vision", 0, 600, 260),
  "sp:trofeu_dragao": (p) => {
    garantirEfeito(p, "fire_resistance", 0, 200);
    garantirEfeito(p, "strength", 0, 200);
  },
  "sp:trofeu_coroa_gelida": (p) => {
    garantirEfeito(p, "resistance", 0, 200);
    try {
      p.removeEffect("slowness");
    } catch (e) {
      /* nada */
    }
  },
  "sp:trofeu_medalhao_renegado": (p) => {
    garantirEfeito(p, "speed", 0, 200);
  },
  "sp:trofeu_rainha": (p) => {
    try {
      p.removeEffect("slowness");
    } catch (e) {
      /* nada */
    }
  },
};

let ciclo = 0;
system.runInterval(() => {
  ciclo++;
  tickArmadilhas();
  if (ciclo % 2 === 0) tickHabilidades();
  if (ciclo % 2 === 1) seguro(tickAgua);
  if (ciclo % 4 === 0) seguro(tickNpcs);
  if (ciclo % 10 === 5) seguro(tickVilas);
  if (ciclo % 2 === 1) seguro(tickEstradas);
  if (ciclo % 10 === 7) seguro(tickMontarias);
  if (ciclo % 12 === 3) seguro(tickRegioes);
  if (ciclo % 10 === 1) seguro(tickAcademia);
  if (ciclo % 10 === 3) seguro(tickCidades);
  if (ciclo % 10 === 9) seguro(tickElowen);
  if (ciclo % 2 === 0) seguro(tickPaisagem);
  if (ciclo % 2 === 0) seguro(tickHistoria);
  if (ciclo % 2 === 1) seguro(tickReinos);
  if (ciclo % 6 === 2) seguro(tickFronteiras);
  if (ciclo % 2 === 0) seguro(tickPovo);
  if (ciclo % 10 === 4) seguro(tickMagia);

  for (const p of world.getAllPlayers()) {
    try {
      tickJogador(p);
    } catch (e) {
      /* jogador em transição */
    }
  }
}, 10);

function seguro(fn) {
  try {
    fn();
  } catch (e) {
    console.warn("[Sangue de Prata] " + e);
  }
}

/** @param {import("@minecraft/server").Player} p */
function tickJogador(p) {
  const s = st(p);
  const completo = setCompleto(p, s);
  const vmax = vigorMax(s);
  const tmax = toxMax(s);

  // Vigor
  let regen = 2;
  if (s.escola === "grifo") regen *= completo ? 2 : 1.5;
  s.vigor = Math.min(vmax, s.vigor + regen);

  // Toxicidade
  if (s.tox > 0) s.tox = Math.max(0, s.tox - (s.escola === "manticora" ? (completo ? 1.2 : 0.8) : 0.5));
  if (s.tox > tmax) {
    efeito(p, "nausea", 200, 0, false);
    if (ciclo % 4 === 0) {
      efeito(p, "poison", 40, 0, false);
      if (s.avisoTox < system.currentTick) {
        p.sendMessage("§c§lOVERDOSE! §r§cSeu corpo não suporta tantas toxinas. Beba um antídoto ou espere.");
        s.avisoTox = system.currentTick + 200;
      }
    }
  }
  if (imuneVeneno(p)) {
    try {
      p.removeEffect("poison");
    } catch (e) {
      /* nada */
    }
  }

  // Passivas (a cada 2 s)
  if (ciclo % 4 === 0) {
    const fx = EFEITOS_ESCOLA[s.escola];
    if (fx) fx(p, completo);
    const off = itemSecundario(p);
    if (off && TROFEUS[off.typeId]) TROFEUS[off.typeId](p);
  }

  // Colar e HUD
  let alerta = "";
  if (s.escola || ciclo % 2 === 0) {
    const med = temItemPrefixo(p, "sp:colar_");
    if (med) {
      const raio = s.escola === "lince" ? 32 : 16;
      const n = p.dimension.getEntities({ location: p.location, maxDistance: raio, families: ["sp_monstro"] }).length;
      if (n > 0) {
        alerta = ` §c§l(!) Colar vibra: ${n}`;
        if (ciclo % 6 === 0) som(p.dimension, "note.bass", p.location, 0.25, 0.5);
      }
    }
    const mao = itemNaMao(p);
    const runaVisivel = mao && mao.typeId === "sp:gravura_runas";
    if (s.escola) {
      let hud = `§bVigor ${barra(s.vigor, vmax, 12, "§b")} §aTox ${barra(s.tox, tmax, 8, s.tox > tmax ? "§c" : "§a")}`;
      if (runaVisivel) hud += ` §7| §f${DADOS.runas[s.runa].nome}`;
      if (s.oleo) hud += ` §7| §6Óleo ${s.oleoCargas}`;
      hud += alerta;
      const missao = linhaRastreador(p);
      if (missao) hud += "\n" + missao;
      p.onScreenDisplay.setActionBar(hud);
    } else if (alerta) {
      p.onScreenDisplay.setActionBar(alerta.trim());
    }
  }

  if (ciclo % 20 === 0) s.sujo = true;
  if (ciclo % 20 === 0) salvar(p);
}

console.warn("[Sangue de Prata] Script carregado: " + Object.keys(DADOS.monstros).length + " monstros.");
