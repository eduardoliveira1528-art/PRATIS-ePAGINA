package com.sangueprata.itens;

import java.util.List;

import javax.annotation.Nullable;

import com.sangueprata.Dados;
import com.sangueprata.Origens.Classe;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.SmallFireball;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/** Cajado do Aprendiz de Mago: dispara fogo arcano. Só obedece a quem estudou na Torre. */
public class CajadoArcano extends Item {
    public CajadoArcano() {
        super(new Properties().stacksTo(1).durability(500).rarity(Rarity.RARE));
    }

    public static void disparar(Level level, Player p, double desvio) {
        Vec3 v = p.getLookAngle().yRot((float) desvio);
        SmallFireball f = new SmallFireball(level, p, v.x, v.y, v.z);
        f.setPos(p.getX() + v.x, p.getEyeY() - 0.1 + v.y, p.getZ() + v.z);
        level.addFreshEntity(f);
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player p, InteractionHand mao) {
        ItemStack stack = p.getItemInHand(mao);
        if (Dados.classe(p) != Classe.MAGO) {
            if (!level.isClientSide) p.displayClientMessage(Component.literal("O cajado não responde a você.").withStyle(ChatFormatting.GRAY), true);
            return InteractionResultHolder.fail(stack);
        }
        if (!level.isClientSide) {
            disparar(level, p, 0);
            level.playSound(null, p.blockPosition(), SoundEvents.BLAZE_SHOOT, SoundSource.PLAYERS, 0.7f, 1.4f);
            stack.hurtAndBreak(1, p, q -> q.broadcastBreakEvent(mao));
        }
        p.getCooldowns().addCooldown(this, 14);
        return InteractionResultHolder.sidedSuccess(stack, level.isClientSide);
    }

    @Override
    public void appendHoverText(ItemStack stack, @Nullable Level level, List<Component> linhas, TooltipFlag flag) {
        linhas.add(Component.literal("Arma de Aprendiz de Mago").withStyle(ChatFormatting.GOLD));
        linhas.add(Component.literal("Botão direito: bola de fogo arcano").withStyle(ChatFormatting.GREEN));
    }
}
