// Montaria do caçador: um cavalo fiel chamado com o Apito do Caçador
import { world, system, ItemStack, Player } from "@minecraft/server";
import { ActionFormData, ModalFormData } from "@minecraft/server-ui";
import { st, nivel } from "./estado.js";
import { som, particula, somar, dist } from "./util.js";

const ESPERA_MORTE = 1200; // 60 s para chamar outro cavalo depois que o seu cai
const morteDoCavalo = new Map();
const NOMES = ["Brasa", "Névoa", "Trovão", "Cinza", "Faísca", "Sombra", "Vento Norte", "Ferrugem"];

function idCavalo(p) {
  const v = p.getDynamicProperty("sp:cavalo");
  return typeof v === "string" ? v : "";
}
function nomeCavalo(p) {
  const v = p.getDynamicProperty("sp:cavalo_nome");
  return typeof v === "string" && v ? v : "";
}

/** Armadura do cavalo melhora com o nível do caçador. */
function armaduraPorNivel(n) {
  if (n >= 35) return ["minecraft:diamond_horse_armor", "diamante"];
  if (n >= 20) return ["minecraft:golden_horse_armor", "ouro"];
  if (n >= 8) return ["minecraft:iron_horse_armor", "ferro"];
  return ["minecraft:leather_horse_armor", "couro"];
}

/** @param {import("@minecraft/server").Player} p */
function cavaloAtual(p) {
  const id = idCavalo(p);
  if (!id) return undefined;
  try {
    const e = world.getEntity(id);
    return e && e.isValid() ? e : undefined;
  } catch (err) {
    return undefined;
  }
}

/** @param {import("@minecraft/server").Entity} cavalo @param {import("@minecraft/server").Player} p */
function equiparCavalo(cavalo, p) {
  const s = st(p);
  const n = nivel(s);
  try {
    /** @type {any} */
    const inv = cavalo.getComponent("minecraft:inventory");
    const c = inv?.container;
    if (c) {
      if (!c.getItem(0)) c.setItem(0, new ItemStack("minecraft:saddle", 1));
      const [arm] = armaduraPorNivel(n);
      const atual = c.getItem(1);
      if (!atual || atual.typeId !== arm) c.setItem(1, new ItemStack(arm, 1));
    }
  } catch (e) {
    /* sem inventário */
  }
  try {
    /** @type {any} */
    const mov = cavalo.getComponent("minecraft:movement");
    mov?.setCurrentValue(0.3 + Math.min(0.07, n * 0.0015));
  } catch (e) {
    /* nada */
  }
  cavalo.nameTag = `§6${nomeCavalo(p) || "Corcel"}`;
}

/** @param {import("@minecraft/server").Player} p */
export function usarApito(p) {
  if (p.isSneaking) {
    system.run(() => telaCavalo(p).catch(() => {}));
    return;
  }
  chamar(p);
}

/** @param {import("@minecraft/server").Player} p */
function chamar(p) {
  som(p.dimension, "mob.horse.idle", p.location, 0.4, 1.6);
  som(p.dimension, "note.flute", p.location, 1, 1.4);
  const perto = somar(p.location, { x: -Math.sin((p.getRotation().y * Math.PI) / 180) * -2, y: 0.2, z: Math.cos((p.getRotation().y * Math.PI) / 180) * -2 });
  const atual = cavaloAtual(p);
  if (atual) {
    if (atual.dimension.id !== p.dimension.id || dist(atual.location, p.location) > 6) {
      atual.teleport(perto, { dimension: p.dimension });
      particula(p.dimension, "minecraft:large_explosion", perto);
    }
    equiparCavalo(atual, p);
    p.onScreenDisplay.setActionBar(`§6${nomeCavalo(p) || "Seu cavalo"} §fatende ao chamado.`);
    return;
  }
  const morte = morteDoCavalo.get(p.id);
  if (morte !== undefined && system.currentTick - morte < ESPERA_MORTE) {
    const falta = Math.ceil((ESPERA_MORTE - (system.currentTick - morte)) / 20);
    p.sendMessage(`§7Seu cavalo caiu há pouco. Um novo cavalo virá em §f${falta}s§7.`);
    return;
  }
  if (!nomeCavalo(p)) p.setDynamicProperty("sp:cavalo_nome", NOMES[Math.floor(Math.random() * NOMES.length)]);
  let cavalo;
  try {
    cavalo = p.dimension.spawnEntity("minecraft:horse", perto);
  } catch (e) {
    p.sendMessage("§cNão há espaço para o cavalo aqui.");
    return;
  }
  try {
    /** @type {any} */
    const domar = cavalo.getComponent("minecraft:tamemount");
    domar?.tameToPlayer(false, p);
  } catch (e) {
    /* nada */
  }
  cavalo.setDynamicProperty("sp:dono", p.id);
  p.setDynamicProperty("sp:cavalo", cavalo.id);
  system.runTimeout(() => {
    if (cavalo.isValid()) equiparCavalo(cavalo, p);
  }, 2);
  particula(p.dimension, "minecraft:large_explosion", perto);
  p.sendMessage(`§6${nomeCavalo(p)}§f chega galopando. §7(Agache e use o apito para ver as opções.)`);
}

/** @param {import("@minecraft/server").Player} p */
async function telaCavalo(p) {
  const n = nivel(st(p));
  const [, arm] = armaduraPorNivel(n);
  const cav = cavaloAtual(p);
  const r = await new ActionFormData()
    .title("§l" + (nomeCavalo(p) || "Seu cavalo"))
    .body(
      `§7Estado: §f${cav ? "por perto" : "longe ou sem cavalo"}\n§7Armadura: §f${arm} §8(melhora nos níveis 8, 20 e 35)\n` +
        "§7O cavalo fica mais rápido conforme o seu nível de caçador.\n\n§fUse o apito para chamá-lo. Ele aparece ao seu lado de onde estiver.",
    )
    .button("Chamar")
    .button("Dar outro nome")
    .button("Mandar para o estábulo")
    .button("Fechar")
    .show(p);
  if (r.selection === 0) return chamar(p);
  if (r.selection === 1) {
    const m = await new ModalFormData().title("Nome do cavalo").textField("Novo nome:", "Brasa", nomeCavalo(p)).show(p);
    const v = m.formValues?.[0];
    if (typeof v === "string" && v.trim()) {
      p.setDynamicProperty("sp:cavalo_nome", v.trim().slice(0, 20));
      if (cav) cav.nameTag = `§6${v.trim().slice(0, 20)}`;
    }
    return;
  }
  if (r.selection === 2 && cav) {
    particula(cav.dimension, "minecraft:large_explosion", cav.location);
    cav.remove();
    p.setDynamicProperty("sp:cavalo", "");
    p.sendMessage("§7Seu cavalo descansa no estábulo. Use o apito quando precisar.");
  }
}

/** Remove cavalos antigos (duplicados) e atualiza o equipamento. Chamado a cada ~5 s. */
export function tickMontarias() {
  for (const p of world.getAllPlayers()) {
    let cavalos = [];
    try {
      cavalos = p.dimension.getEntities({ type: "minecraft:horse", location: p.location, maxDistance: 96 });
    } catch (e) {
      continue;
    }
    for (const c of cavalos) {
      const dono = c.getDynamicProperty("sp:dono");
      if (typeof dono !== "string") continue;
      const jogador = world.getAllPlayers().find((j) => j.id === dono);
      if (jogador && idCavalo(jogador) !== c.id) {
        try {
          c.remove();
        } catch (e) {
          /* nada */
        }
      } else if (jogador === p) {
        equiparCavalo(c, p);
      }
    }
  }
}

/** Avisa o dono quando o cavalo morre. */
export function aoMorrer(ev) {
  const e = ev.deadEntity;
  let dono;
  try {
    if (e.typeId !== "minecraft:horse") return;
    dono = e.getDynamicProperty("sp:dono");
  } catch (err) {
    return;
  }
  if (typeof dono !== "string") return;
  const p = world.getAllPlayers().find((j) => j.id === dono);
  if (!(p instanceof Player)) return;
  morteDoCavalo.set(p.id, system.currentTick);
  p.setDynamicProperty("sp:cavalo", "");
  p.sendMessage(`§c${nomeCavalo(p) || "Seu cavalo"} caiu em combate. §7O apito chamará outro cavalo em 60 s.`);
}
