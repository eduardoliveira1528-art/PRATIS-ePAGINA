package com.sangueprata.cliente;

import org.lwjgl.glfw.GLFW;

import com.mojang.blaze3d.platform.InputConstants;
import com.sangueprata.Origens;
import com.sangueprata.Rede;
import com.sangueprata.SangueDePrata;

import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.RegisterGuiOverlaysEvent;
import net.minecraftforge.client.event.RegisterKeyMappingsEvent;
import net.minecraftforge.client.gui.overlay.VanillaGuiOverlay;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/** Teclas (R, G, K) e o contador de coroas na tela. */
public final class Controles {
    private static final String CAT = "key.categories.sangueprata";
    public static final KeyMapping PODER_CLASSE = new KeyMapping("key.sangueprata.poder_classe", InputConstants.Type.KEYSYM, GLFW.GLFW_KEY_R, CAT);
    public static final KeyMapping PODER_RACA = new KeyMapping("key.sangueprata.poder_raca", InputConstants.Type.KEYSYM, GLFW.GLFW_KEY_G, CAT);
    public static final KeyMapping FICHA = new KeyMapping("key.sangueprata.ficha", InputConstants.Type.KEYSYM, GLFW.GLFW_KEY_K, CAT);

    private Controles() {}

    @Mod.EventBusSubscriber(modid = SangueDePrata.MODID, bus = Mod.EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
    public static final class Mod_ {
        @SubscribeEvent
        public static void teclas(RegisterKeyMappingsEvent ev) {
            ev.register(PODER_CLASSE);
            ev.register(PODER_RACA);
            ev.register(FICHA);
        }

        @SubscribeEvent
        public static void hud(RegisterGuiOverlaysEvent ev) {
            ev.registerAbove(VanillaGuiOverlay.HOTBAR.id(), "coroas", (gui, g, parcial, w, h) -> desenharHud(g, w, h));
        }
    }

    @Mod.EventBusSubscriber(modid = SangueDePrata.MODID, bus = Mod.EventBusSubscriber.Bus.FORGE, value = Dist.CLIENT)
    public static final class Forge_ {
        @SubscribeEvent
        public static void tick(TickEvent.ClientTickEvent ev) {
            if (ev.phase != TickEvent.Phase.END) return;
            Minecraft mc = Minecraft.getInstance();
            if (mc.player == null || mc.screen != null) return;
            while (PODER_CLASSE.consumeClick()) Rede.aoServidor(new Rede.UsarPoder(false));
            while (PODER_RACA.consumeClick()) Rede.aoServidor(new Rede.UsarPoder(true));
            while (FICHA.consumeClick()) mc.setScreen(new TelaOrigem(ClienteDados.escolheu()));
        }
    }

    private static void desenharHud(GuiGraphics g, int w, int h) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.options.hideGui || mc.player == null || !ClienteDados.escolheu()) return;
        Origens.Classe c = Origens.Classe.de(ClienteDados.classe);
        Origens.Raca r = Origens.Raca.de(ClienteDados.raca);
        String linha = "◆ " + ClienteDados.coroas + " coroas";
        int x = 6, y = 6;
        g.fill(x - 3, y - 3, x + 4 + Math.max(mc.font.width(linha), mc.font.width(c.nome() + " · " + r.nome())), y + 20, 0x88000000);
        g.drawString(mc.font, linha, x, y, 0xFFE8C547);
        g.drawString(mc.font, c.nome() + " · " + r.nome(), x, y + 10, 0xFFC8C8D0);
    }
}
