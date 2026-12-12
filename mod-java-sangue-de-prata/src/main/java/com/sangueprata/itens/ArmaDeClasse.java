package com.sangueprata.itens;

import java.util.List;

import javax.annotation.Nullable;

import com.sangueprata.Dados;
import com.sangueprata.Origens.Classe;
import com.sangueprata.Origens.Raca;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.SwordItem;
import net.minecraft.world.item.Tier;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;

/** Arma especial: com o dono certo ganha o bônus; nas mãos erradas causa só metade do dano. */
public class ArmaDeClasse extends SwordItem {
    public final Classe classe;
    public final Raca raca;
    private final String bonus;

    public ArmaDeClasse(Tier tier, int dano, float ritmo, @Nullable Classe classe, @Nullable Raca raca, String bonus) {
        super(tier, dano, ritmo, new Properties().rarity(Rarity.RARE));
        this.classe = classe;
        this.raca = raca;
        this.bonus = bonus;
    }

    public boolean donoCerto(Player p) {
        return (classe != null && Dados.classe(p) == classe) || (raca != null && Dados.raca(p) == raca);
    }

    @Override
    public void appendHoverText(ItemStack stack, @Nullable Level level, List<Component> linhas, TooltipFlag flag) {
        String dono = classe != null ? "Arma de " + classe.nome() : "Arma da raça " + raca.nome();
        linhas.add(Component.literal(dono).withStyle(ChatFormatting.GOLD));
        linhas.add(Component.literal(bonus).withStyle(ChatFormatting.GREEN));
        linhas.add(Component.literal("Nas mãos erradas: metade do dano").withStyle(ChatFormatting.DARK_RED));
    }
}
