package com.sangueprata;

import java.util.Comparator;
import java.util.List;

import com.sangueprata.Origens.Classe;
import com.sangueprata.Origens.Quadro;
import com.sangueprata.Origens.Raca;
import com.sangueprata.itens.CajadoArcano;

import net.minecraft.ChatFormatting;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;

/** Os poderes ativos: tecla R (classe) e tecla G (raça). */
public final class Poderes {
    private Poderes() {}

    public static void usar(ServerPlayer sp, boolean racial) {
        Quadro q = racial ? Dados.raca(sp) : Dados.classe(sp);
        if (q == null) return;
        String chave = racial ? "raca" : "classe";
        int falta = Dados.falta(sp, chave);
        if (falta > 0) {
            sp.displayClientMessage(Component.literal(q.poder() + " recarrega em " + falta + " s").withStyle(ChatFormatting.GRAY), true);
            return;
        }
        boolean ok = racial ? racial(sp, (Raca) q) : classe(sp, (Classe) q);
        if (ok) {
            Dados.recarregar(sp, chave, q.recarga());
            sp.displayClientMessage(Component.literal(q.poder() + "!").withStyle(ChatFormatting.GOLD), true);
        }
    }

    private static void efeito(LivingEntity e, MobEffect ef, int segundos, int nivel) {
        e.addEffect(new MobEffectInstance(ef, segundos * 20, nivel));
    }

    private static List<LivingEntity> inimigos(ServerPlayer sp, double raio) {
        return sp.level().getEntitiesOfClass(LivingEntity.class, sp.getBoundingBox().inflate(raio),
                e -> e != sp && e.isAlive() && (e instanceof Enemy || (e instanceof net.minecraft.world.entity.Mob m && m.getTarget() == sp)));
    }

    private static void som(ServerPlayer sp, SoundEvent s, float tom) {
        sp.level().playSound(null, sp.blockPosition(), s, SoundSource.PLAYERS, 1f, tom);
    }

    private static void particulas(ServerPlayer sp, net.minecraft.core.particles.ParticleOptions p, int n, double raio) {
        ((ServerLevel) sp.level()).sendParticles(p, sp.getX(), sp.getY() + 1, sp.getZ(), n, raio, 0.5, raio, 0.05);
    }

    private static boolean classe(ServerPlayer sp, Classe c) {
        switch (c) {
            case BRUXO -> {
                for (LivingEntity e : inimigos(sp, 6)) {
                    double dx = e.getX() - sp.getX(), dz = e.getZ() - sp.getZ();
                    e.hurt(sp.damageSources().playerAttack(sp), 5f);
                    e.knockback(1.6, -dx, -dz);
                }
                particulas(sp, ParticleTypes.SWEEP_ATTACK, 20, 3);
                som(sp, SoundEvents.EVOKER_CAST_SPELL, 1.3f);
            }
            case CAVALEIRO -> {
                for (Player p : sp.level().getEntitiesOfClass(Player.class, sp.getBoundingBox().inflate(8))) {
                    efeito(p, MobEffects.DAMAGE_RESISTANCE, 10, 1);
                    efeito(p, MobEffects.DAMAGE_BOOST, 10, 0);
                }
                particulas(sp, ParticleTypes.CRIT, 30, 2);
                som(sp, SoundEvents.RAID_HORN.value(), 1.4f);
            }
            case PLEBEU -> {
                efeito(sp, MobEffects.DIG_SPEED, 30, 1);
                efeito(sp, MobEffects.MOVEMENT_SPEED, 30, 0);
                particulas(sp, ParticleTypes.HAPPY_VILLAGER, 15, 1);
                som(sp, SoundEvents.VILLAGER_WORK_TOOLSMITH, 1f);
            }
            case MAGO -> {
                for (double d : new double[]{-0.18, 0, 0.18}) CajadoArcano.disparar(sp.level(), sp, d);
                som(sp, SoundEvents.BLAZE_SHOOT, 1.2f);
            }
            case MONGE -> {
                efeito(sp, MobEffects.REGENERATION, 6, 1);
                for (LivingEntity e : inimigos(sp, 5)) {
                    efeito(e, MobEffects.MOVEMENT_SLOWDOWN, 6, 2);
                    efeito(e, MobEffects.WEAKNESS, 6, 0);
                }
                particulas(sp, ParticleTypes.END_ROD, 25, 2);
                som(sp, SoundEvents.AMETHYST_BLOCK_CHIME, 0.8f);
            }
            case BRUTO -> {
                efeito(sp, MobEffects.DAMAGE_BOOST, 12, 1);
                efeito(sp, MobEffects.MOVEMENT_SPEED, 12, 0);
                sp.addEffect(new MobEffectInstance(MobEffects.HUNGER, 20 * 20, 1));
                particulas(sp, ParticleTypes.ANGRY_VILLAGER, 10, 1);
                som(sp, SoundEvents.RAVAGER_ROAR, 1.2f);
            }
        }
        return true;
    }

    private static boolean racial(ServerPlayer sp, Raca r) {
        switch (r) {
            case HUMANO -> {
                efeito(sp, MobEffects.DAMAGE_RESISTANCE, 15, 0);
                efeito(sp, MobEffects.ABSORPTION, 15, 1);
                som(sp, SoundEvents.PLAYER_LEVELUP, 1.2f);
            }
            case ELFO -> {
                efeito(sp, MobEffects.INVISIBILITY, 8, 0);
                efeito(sp, MobEffects.MOVEMENT_SPEED, 8, 1);
                particulas(sp, ParticleTypes.CLOUD, 30, 1);
                som(sp, SoundEvents.ILLUSIONER_MIRROR_MOVE, 1f);
            }
            case ANAO -> {
                efeito(sp, MobEffects.DAMAGE_RESISTANCE, 6, 2);
                efeito(sp, MobEffects.MOVEMENT_SLOWDOWN, 6, 1);
                som(sp, SoundEvents.ANVIL_PLACE, 0.8f);
            }
            case DRACONICO -> {
                for (double d : new double[]{-0.3, -0.15, 0, 0.15, 0.3}) CajadoArcano.disparar(sp.level(), sp, d);
                particulas(sp, ParticleTypes.FLAME, 30, 1);
                som(sp, SoundEvents.ENDER_DRAGON_GROWL, 1.6f);
            }
            case NOTURNO -> {
                LivingEntity alvo = inimigos(sp, 8).stream().min(Comparator.comparingDouble(e -> e.distanceToSqr(sp))).orElse(null);
                if (alvo == null) {
                    sp.displayClientMessage(Component.literal("Nenhum inimigo perto para drenar").withStyle(ChatFormatting.GRAY), true);
                    return false;
                }
                alvo.hurt(sp.damageSources().magic(), 6f);
                sp.heal(6f);
                ((ServerLevel) sp.level()).sendParticles(ParticleTypes.DAMAGE_INDICATOR, alvo.getX(), alvo.getY() + 1, alvo.getZ(), 12, 0.3, 0.5, 0.3, 0.1);
                som(sp, SoundEvents.WITCH_DRINK, 0.6f);
            }
        }
        return true;
    }
}
