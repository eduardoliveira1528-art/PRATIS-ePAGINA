// Meditação: passa o tempo, cura e reabastece os elixires que o caçador ainda carrega
import { world, system } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { DADOS } from "./dados.js";
import { st, vigorMax } from "./estado.js";
import { contarItem, darItem, som, particula, somar, dist } from "./util.js";

const DOSES_MAX = 3;
const DOSES_MAX_MANTICORA = 5;
const meditando = new Set();
const ultimoCombate = new Map();

/** Elixires que a meditação consegue reabastecer (a Mutação fica de fora). */
const RECARREGAVEIS = Object.keys(DADOS.elixires).filter((id) => DADOS.elixires[id].especial !== "mutacao");

export function dosesMax(s) {
  return s.escola === "manticora" ? DOSES_MAX_MANTICORA : DOSES_MAX;
}

/** Chamado quando o jogador fere ou é ferido. */
export function marcarCombate(p) {
  ultimoCombate.set(p.id, system.currentTick);
  if (meditando.has(p.id)) meditando.delete(p.id);
}

export function esquecerMeditacao(id) {
  ultimoCombate.delete(id);
  meditando.delete(id);
}

/** @param {import("@minecraft/server").Player} p */
function monstrosPerto(p) {
  try {
    const sp = p.dimension.getEntities({ location: p.location, maxDistance: 20, families: ["sp_monstro"] });
    const vanilla = p.dimension.getEntities({ location: p.location, maxDistance: 14, families: ["monster"] });
    return sp.length + vanilla.length;
  } catch (e) {
    return 0;
  }
}

/** @type {[string, (t: number) => number][]} */
const OPCOES = [
  ["Meditar 1 hora", () => 1000],
  ["Meditar 3 horas", () => 3000],
  ["Meditar 6 horas", () => 6000],
  ["Até o amanhecer", (t) => (23000 - t + 24000) % 24000 || 24000],
  ["Até o meio-dia", (t) => (6000 - t + 24000) % 24000 || 24000],
  ["Até o anoitecer", (t) => (13000 - t + 24000) % 24000 || 24000],
];

/** Lista de elixires no inventário e quantos a meditação vai repor. */
function previsao(p) {
  const s = st(p);
  const max = dosesMax(s);
  const linhas = [];
  for (const id of RECARREGAVEIS) {
    const n = contarItem(p, id);
    if (n <= 0) continue;
    const falta = Math.max(0, max - n);
    linhas.push(`${falta > 0 ? "§a" : "§7"}• ${DADOS.elixires[id].nome}: ${n}/${max}${falta > 0 ? ` §2(+${falta})` : ""}`);
  }
  return linhas;
}

/** @param {import("@minecraft/server").Player} p */
export async function telaMeditacao(p) {
  const s = st(p);
  if (meditando.has(p.id)) return;
  const motivo = impedimento(p);
  const linhas = previsao(p);
  const corpo =
    "§7Sente-se, respire fundo e deixe o tempo passar. Ao terminar você recupera a §cvida§7, o §bvigor§7 e limpa a §atoxicidade§7.\n\n" +
    `§fA meditação reabastece §lapenas os elixires que estão no seu inventário§r§f, até §e${dosesMax(s)} doses§f de cada.` +
    (s.escola === "manticora" ? " §6(Mantícora: 5 doses)" : "") +
    "\n\n" +
    (linhas.length ? "§6Elixires carregados:\n" + linhas.join("\n") : "§8Você não carrega nenhum elixir: nada será reabastecido.") +
    (motivo ? `\n\n§c${motivo}` : "");
  const f = new ActionFormData().title("§lMeditação").body(corpo);
  for (const [txt] of OPCOES) f.button(motivo ? "§8" + txt : txt);
  f.button("Cancelar");
  const r = await f.show(p);
  if (r.canceled || r.selection === undefined || r.selection >= OPCOES.length) return;
  const agoraMotivo = impedimento(p);
  if (agoraMotivo) {
    p.sendMessage("§c" + agoraMotivo);
    return;
  }
  const ticks = OPCOES[r.selection][1](world.getTimeOfDay());
  meditar(p, ticks);
}

/** @param {import("@minecraft/server").Player} p */
function impedimento(p) {
  const n = monstrosPerto(p);
  if (n > 0) return `Há ${n} inimigo(s) por perto. Não dá para meditar agora.`;
  const t = ultimoCombate.get(p.id);
  if (t !== undefined && system.currentTick - t < 200) return "Você acabou de lutar. Recupere o fôlego antes de meditar.";
  if (p.dimension.id !== "minecraft:overworld") return "Só é possível meditar na superfície do mundo.";
  if (p.isInWater) return "Não dá para meditar dentro d'água.";
  return "";
}

/** @param {import("@minecraft/server").Player} p */
function meditar(p, ticks) {
  meditando.add(p.id);
  const inicio = { ...p.location };
  const passos = 30; // 1,5 s de animação
  const porPasso = Math.max(1, Math.floor(ticks / passos));
  try {
    p.camera.fade({ fadeTime: { fadeInTime: 0.5, holdTime: 1.2, fadeOutTime: 0.8 }, fadeColor: { red: 0.02, green: 0.02, blue: 0.05 } });
  } catch (e) {
    /* câmera indisponível */
  }
  p.onScreenDisplay.setTitle("§7Meditando...", { subtitle: "§8o tempo passa", fadeInDuration: 5, stayDuration: 40, fadeOutDuration: 10 });
  som(p.dimension, "beacon.ambient", p.location, 0.7, 0.6);
  let i = 0;
  const id = system.runInterval(() => {
    let valido = true;
    try {
      valido = p.isValid();
    } catch (e) {
      valido = false;
    }
    if (!valido) {
      system.clearRun(id);
      meditando.delete(p.id);
      return;
    }
    if (!meditando.has(p.id) || dist(p.location, inicio) > 1.5 || (i % 5 === 0 && monstrosPerto(p) > 0)) {
      system.clearRun(id);
      meditando.delete(p.id);
      p.onScreenDisplay.setTitle("§cMeditação interrompida!", { subtitle: "", fadeInDuration: 0, stayDuration: 30, fadeOutDuration: 10 });
      som(p.dimension, "note.bass", p.location, 1, 0.5);
      return;
    }
    world.setTimeOfDay((world.getTimeOfDay() + porPasso) % 24000);
    if (i % 3 === 0) particula(p.dimension, "minecraft:enchanting_table_particle", somar(p.location, { x: 0, y: 1.2, z: 0 }));
    i++;
    if (i >= passos) {
      system.clearRun(id);
      meditando.delete(p.id);
      concluir(p);
    }
  }, 1);
}

/** @param {import("@minecraft/server").Player} p */
function concluir(p) {
  const s = st(p);
  try {
    /** @type {any} */
    const h = p.getComponent("minecraft:health");
    h.resetToMaxValue();
  } catch (e) {
    /* nada */
  }
  for (const n of ["poison", "wither", "nausea", "slowness", "weakness", "hunger", "blindness"]) {
    try {
      p.removeEffect(n);
    } catch (e) {
      /* sem efeito */
    }
  }
  s.vigor = vigorMax(s);
  s.tox = 0;
  s.sujo = true;

  const max = dosesMax(s);
  const repostos = [];
  for (const id of RECARREGAVEIS) {
    const n = contarItem(p, id);
    if (n <= 0 || n >= max) continue; // só reabastece o que ainda está no inventário
    darItem(p, id, max - n);
    repostos.push(`§f${DADOS.elixires[id].nome} §2+${max - n}`);
  }
  som(p.dimension, "random.levelup", p.location, 0.6, 0.8);
  p.onScreenDisplay.setTitle("§fMeditação concluída", {
    subtitle: repostos.length ? `§a${repostos.length} elixir(es) reabastecido(s)` : "§7Corpo e mente descansados",
    fadeInDuration: 5, stayDuration: 50, fadeOutDuration: 15,
  });
  p.sendMessage(
    "§7Você medita e recupera as forças." +
      (repostos.length ? "\n§6Elixires reabastecidos:\n" + repostos.join("\n") : "\n§8Nenhum elixir para reabastecer (só os que estão no inventário são recuperados)."),
  );
}
