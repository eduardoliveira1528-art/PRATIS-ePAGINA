package com.sangueprata;

import java.util.UUID;

import com.sangueprata.Origens.Ajuste;
import com.sangueprata.Origens.Classe;
import com.sangueprata.Origens.Raca;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;

/** Dados do jogador (classe, raça, coroas, recargas), guardados no próprio jogador. */
public final class Dados {
    private Dados() {}

    private static final int SLOTS = 6;
    private static final Attribute[] ATRIBUTOS = {Attributes.MAX_HEALTH, Attributes.ARMOR, Attributes.ATTACK_DAMAGE,
            Attributes.MOVEMENT_SPEED, Attributes.ATTACK_SPEED, Attributes.LUCK};

    public static CompoundTag raiz(Player p) {
        CompoundTag t = p.getPersistentData();
        if (!t.contains(SangueDePrata.MODID)) t.put(SangueDePrata.MODID, new CompoundTag());
        return t.getCompound(SangueDePrata.MODID);
    }

    public static Classe classe(Player p) {
        CompoundTag r = raiz(p);
        return r.contains("classe") ? Classe.de(r.getInt("classe")) : null;
    }

    public static Raca raca(Player p) {
        CompoundTag r = raiz(p);
        return r.contains("raca") ? Raca.de(r.getInt("raca")) : null;
    }

    public static boolean escolheu(Player p) {
        return classe(p) != null && raca(p) != null;
    }

    public static void escolher(ServerPlayer sp, Classe c, Raca r) {
        raiz(sp).putInt("classe", c.ordinal());
        raiz(sp).putInt("raca", r.ordinal());
        aplicarAtributos(sp);
        sp.setHealth(sp.getMaxHealth());
        sincronizar(sp, false);
    }

    public static void esquecer(ServerPlayer sp) {
        raiz(sp).remove("classe");
        raiz(sp).remove("raca");
        aplicarAtributos(sp);
        sincronizar(sp, true);
    }

    public static int coroas(Player p) {
        return raiz(p).getInt("coroas");
    }

    /** Soma coroas; com bonus=true os Humanos ganham 25% a mais. */
    public static void somarCoroas(ServerPlayer sp, int n, boolean bonus) {
        if (n <= 0) return;
        if (bonus && raca(sp) == Raca.HUMANO) n = (int) Math.ceil(n * 1.25);
        raiz(sp).putInt("coroas", coroas(sp) + n);
        sincronizar(sp, false);
    }

    public static boolean gastarCoroas(ServerPlayer sp, int n) {
        if (coroas(sp) < n) return false;
        raiz(sp).putInt("coroas", coroas(sp) - n);
        sincronizar(sp, false);
        return true;
    }

    /** Segundos que faltam para o poder ficar pronto (0 = pronto). */
    public static int falta(Player p, String chave) {
        long pronto = raiz(p).getLong("cd_" + chave);
        long agora = p.level().getGameTime();
        return pronto > agora ? (int) Math.ceil((pronto - agora) / 20.0) : 0;
    }

    public static void recarregar(Player p, String chave, int segundos) {
        raiz(p).putLong("cd_" + chave, p.level().getGameTime() + segundos * 20L);
    }

    private static UUID id(String tipo, int i) {
        return UUID.nameUUIDFromBytes(("sangueprata:" + tipo + ":" + i).getBytes());
    }

    /** Tira os ajustes antigos e põe os da classe e da raça atuais. */
    public static void aplicarAtributos(Player p) {
        for (Attribute a : ATRIBUTOS) {
            AttributeInstance inst = p.getAttribute(a);
            if (inst == null) continue;
            for (int i = 0; i < SLOTS; i++) {
                inst.removeModifier(id("classe", i));
                inst.removeModifier(id("raca", i));
            }
        }
        Classe c = classe(p);
        Raca r = raca(p);
        if (c != null) aplicar(p, "classe", c.ajustes());
        if (r != null) aplicar(p, "raca", r.ajustes());
        if (p.getHealth() > p.getMaxHealth()) p.setHealth(p.getMaxHealth());
    }

    private static void aplicar(Player p, String tipo, java.util.List<Ajuste> ajustes) {
        for (int i = 0; i < ajustes.size() && i < SLOTS; i++) {
            Ajuste aj = ajustes.get(i);
            AttributeInstance inst = p.getAttribute(aj.atributo().get());
            if (inst != null) inst.addTransientModifier(new AttributeModifier(id(tipo, i), "sangueprata_" + tipo, aj.valor(), aj.op()));
        }
    }

    public static void sincronizar(ServerPlayer sp, boolean abrirMenu) {
        Classe c = classe(sp);
        Raca r = raca(sp);
        Rede.enviar(sp, new Rede.Sincronizar(c == null ? -1 : c.ordinal(), r == null ? -1 : r.ordinal(), coroas(sp), abrirMenu));
    }
}
