// Utilidades compartilhadas — Sangue de Prata
import { world, system, ItemStack, EquipmentSlot, EntityDamageCause, GameMode } from "@minecraft/server";

/** Entidades que estão recebendo dano "extra" do próprio script (evita recursão). */
export const processando = new Set();

/** @param {import("@minecraft/server").Dimension} dim */
export function particula(dim, nome, loc, vars) {
  try {
    dim.spawnParticle(nome, loc, vars);
  } catch (e) {
    /* partícula indisponível nesta versão */
  }
}

/** @param {import("@minecraft/server").Dimension} dim */
export function som(dim, nome, loc, volume = 1, pitch = 1) {
  try {
    dim.playSound(nome, loc, { volume, pitch });
  } catch (e) {
    /* som indisponível */
  }
}

/** @param {import("@minecraft/server").Entity} e */
export function vivo(e) {
  try {
    return !!e && e.isValid() && !!e.getComponent("minecraft:health");
  } catch (err) {
    return false;
  }
}

/**
 * @param {import("@minecraft/server").Entity} e
 * @returns {import("@minecraft/server").EntityHealthComponent | undefined}
 */
export function vida(e) {
  try {
    return /** @type {any} */ (e.getComponent("minecraft:health"));
  } catch (err) {
    return undefined;
  }
}

/** @param {import("@minecraft/server").Entity} e @param {string} f */
export function temFamilia(e, f) {
  try {
    /** @type {import("@minecraft/server").EntityTypeFamilyComponent} */
    const tf = /** @type {any} */ (e.getComponent("minecraft:type_family"));
    return !!tf && tf.hasTypeFamily(f);
  } catch (err) {
    return false;
  }
}

/**
 * @param {import("@minecraft/server").Player} p
 * @returns {import("@minecraft/server").EntityEquippableComponent | undefined}
 */
export function equip(p) {
  return /** @type {any} */ (p.getComponent("minecraft:equippable"));
}

/** @param {import("@minecraft/server").Player} p */
export function itemNaMao(p) {
  return equip(p)?.getEquipment(EquipmentSlot.Mainhand);
}

/** @param {import("@minecraft/server").Player} p */
export function itemSecundario(p) {
  return equip(p)?.getEquipment(EquipmentSlot.Offhand);
}

/** Consome 1 unidade do item da mão principal (não consome no criativo). */
export function consumirMao(p) {
  if (criativo(p)) return;
  const eq = equip(p);
  const it = eq?.getEquipment(EquipmentSlot.Mainhand);
  if (!eq || !it) return;
  if (it.amount <= 1) eq.setEquipment(EquipmentSlot.Mainhand, undefined);
  else {
    it.amount -= 1;
    eq.setEquipment(EquipmentSlot.Mainhand, it);
  }
}

/** @param {import("@minecraft/server").Player} p */
export function criativo(p) {
  try {
    return p.getGameMode() === GameMode.creative;
  } catch (e) {
    return false;
  }
}

/** @param {import("@minecraft/server").Entity} p @returns {import("@minecraft/server").Container | undefined} */
export function inventario(p) {
  /** @type {import("@minecraft/server").EntityInventoryComponent} */
  const c = /** @type {any} */ (p.getComponent("minecraft:inventory"));
  return c?.container;
}

/** Adiciona itens ao inventário; o que não couber cai no chão. */
export function darItem(p, id, qtd = 1) {
  const inv = inventario(p);
  let resto = qtd;
  while (resto > 0) {
    const n = Math.min(resto, 64);
    resto -= n;
    const pilha = new ItemStack(id, n);
    const sobra = inv ? inv.addItem(pilha) : pilha;
    if (sobra) p.dimension.spawnItem(sobra, p.location);
  }
}

/** @param {import("@minecraft/server").Player} p */
export function contarItem(p, id) {
  const inv = inventario(p);
  if (!inv) return 0;
  let t = 0;
  for (let i = 0; i < inv.size; i++) {
    const it = inv.getItem(i);
    if (it && it.typeId === id) t += it.amount;
  }
  return t;
}

/** @param {import("@minecraft/server").Player} p */
export function removerItem(p, id, qtd) {
  const inv = inventario(p);
  if (!inv) return false;
  if (contarItem(p, id) < qtd) return false;
  let resto = qtd;
  for (let i = 0; i < inv.size && resto > 0; i++) {
    const it = inv.getItem(i);
    if (!it || it.typeId !== id) continue;
    if (it.amount <= resto) {
      resto -= it.amount;
      inv.setItem(i, undefined);
    } else {
      it.amount -= resto;
      resto = 0;
      inv.setItem(i, it);
    }
  }
  return true;
}

/** Procura no inventário (e mão secundária) um item cujo id começa com o prefixo. */
export function temItemPrefixo(p, prefixo) {
  const off = itemSecundario(p);
  if (off && off.typeId.startsWith(prefixo)) return off.typeId;
  const inv = inventario(p);
  if (!inv) return undefined;
  for (let i = 0; i < inv.size; i++) {
    const it = inv.getItem(i);
    if (it && it.typeId.startsWith(prefixo)) return it.typeId;
  }
  return undefined;
}

export function dist(a, b) {
  const dx = a.x - b.x, dy = a.y - b.y, dz = a.z - b.z;
  return Math.sqrt(dx * dx + dy * dy + dz * dz);
}

export function somar(a, b, f = 1) {
  return { x: a.x + b.x * f, y: a.y + b.y * f, z: a.z + b.z * f };
}

export function horizontal(de, para) {
  const dx = para.x - de.x, dz = para.z - de.z;
  const l = Math.sqrt(dx * dx + dz * dz) || 1;
  return { x: dx / l, z: dz / l };
}

/**
 * Aplica dano adicional sem depender dos "quadros de invencibilidade":
 * reduz a vida diretamente e, se for letal, aplica dano atribuído ao atacante.
 */
export function danoExtra(alvo, qtd, atacante) {
  if (qtd <= 0 || !vivo(alvo)) return;
  const h = vida(alvo);
  if (!h) return;
  const atual = h.currentValue;
  if (atual - qtd > 0.5) {
    h.setCurrentValue(atual - qtd);
  } else {
    processando.add(alvo.id);
    try {
      alvo.applyDamage(atual + 1000, { cause: EntityDamageCause.entityAttack, damagingEntity: atacante });
    } catch (e) {
      h.setCurrentValue(0);
    } finally {
      processando.delete(alvo.id);
    }
  }
}

/** Dano mágico (runas, bombas, habilidades) atribuído a uma fonte. */
export function danoMagico(alvo, qtd, fonte, causa = EntityDamageCause.magic) {
  if (!vivo(alvo) || qtd <= 0) return;
  processando.add(alvo.id);
  try {
    alvo.applyDamage(qtd, fonte ? { cause: causa, damagingEntity: fonte } : { cause: causa });
  } catch (e) {
    /* alvo imune */
  } finally {
    processando.delete(alvo.id);
  }
}

/** @param {import("@minecraft/server").Entity} e */
export function curar(e, qtd) {
  const h = vida(e);
  if (!h || qtd <= 0) return;
  h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + qtd));
}

/** Aplica um efeito somente se estiver ausente/fraco/prestes a acabar (sem tremulação). */
export function garantirEfeito(e, efeito, amp, dur, minimo = 60) {
  try {
    const atual = e.getEffect(efeito);
    if (atual && atual.amplifier >= amp && atual.duration > minimo) return;
    e.addEffect(efeito, dur, { amplifier: amp, showParticles: false });
  } catch (err) {
    /* efeito inválido */
  }
}

/** @param {import("@minecraft/server").Entity} e */
export function efeito(e, efeito, dur, amp = 0, particulas = true) {
  try {
    e.addEffect(efeito, dur, { amplifier: amp, showParticles: particulas });
  } catch (err) {
    /* ignorado */
  }
}

export function barra(valor, max, tam, cor) {
  const n = Math.max(0, Math.min(tam, Math.round((valor / max) * tam)));
  return cor + "|".repeat(n) + "§8" + "|".repeat(tam - n) + "§r";
}

export const DIMENSOES = ["minecraft:overworld", "minecraft:nether", "minecraft:the_end"];

export function todasDimensoes() {
  return DIMENSOES.map((d) => world.getDimension(d));
}

export function agora() {
  return system.currentTick;
}
