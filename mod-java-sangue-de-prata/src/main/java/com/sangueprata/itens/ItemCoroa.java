package com.sangueprata.itens;

import java.util.List;

import javax.annotation.Nullable;

import com.sangueprata.Dados;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;

/** Coroa de prata: dá para trocar com outros jogadores; botão direito guarda na bolsa. */
public class ItemCoroa extends Item {
    public ItemCoroa(Properties p) {
        super(p);
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player p, InteractionHand mao) {
        ItemStack stack = p.getItemInHand(mao);
        if (p instanceof ServerPlayer sp) {
            int n = stack.getCount();
            Dados.somarCoroas(sp, n, false);
            stack.shrink(n);
            sp.displayClientMessage(Component.literal("+" + n + " coroas guardadas na bolsa").withStyle(ChatFormatting.GOLD), true);
        }
        return InteractionResultHolder.sidedSuccess(stack, level.isClientSide);
    }

    @Override
    public void appendHoverText(ItemStack stack, @Nullable Level level, List<Component> linhas, TooltipFlag flag) {
        linhas.add(Component.literal("Botão direito: guardar na bolsa").withStyle(ChatFormatting.GRAY));
    }
}
