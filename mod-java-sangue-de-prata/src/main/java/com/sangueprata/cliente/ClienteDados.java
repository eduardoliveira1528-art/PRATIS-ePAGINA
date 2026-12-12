package com.sangueprata.cliente;

import net.minecraft.client.Minecraft;

/** Cópia local (no cliente) da origem e das coroas do jogador. */
public final class ClienteDados {
    public static int classe = -1, raca = -1, coroas = 0;

    private ClienteDados() {}

    public static void receber(int c, int r, int n, boolean abrir) {
        classe = c;
        raca = r;
        coroas = n;
        Minecraft mc = Minecraft.getInstance();
        if (abrir) mc.setScreen(new TelaOrigem(false));
        else if (mc.screen instanceof TelaOrigem t) t.atualizar();
    }

    public static boolean escolheu() { return classe >= 0 && raca >= 0; }
}
