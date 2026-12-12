package com.sangueprata.cliente;

import java.util.List;

import com.sangueprata.Origens;
import com.sangueprata.Origens.Quadro;
import com.sangueprata.Rede;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraftforge.registries.ForgeRegistries;

/** Menu de origem: dois grupos (Classes e Raças), cada um com seus quadros. */
public class TelaOrigem extends Screen {
    private static final int CARTA_L = 74, CARTA_A = 52, ESP = 6;

    private final boolean soLeitura;
    private int grupo = 0; // 0 = classes, 1 = raças
    private int classe, raca, foco;
    private Button confirmar;

    public TelaOrigem(boolean soLeitura) {
        super(Component.literal("Sangue de Prata — Origem"));
        this.soLeitura = soLeitura;
        classe = Math.max(0, ClienteDados.classe);
        raca = Math.max(0, ClienteDados.raca);
        foco = classe;
    }

    private Quadro[] quadros() { return grupo == 0 ? Origens.Classe.values() : Origens.Raca.values(); }

    private int esquerda() { return width / 2 - 250 < 8 ? 8 : width / 2 - 250; }

    @Override
    protected void init() {
        int x = esquerda(), y = 30;
        addRenderableWidget(Button.builder(Component.literal("Classes"), b -> trocar(0)).bounds(x, y, 110, 20).build());
        addRenderableWidget(Button.builder(Component.literal("Raças"), b -> trocar(1)).bounds(x + 116, y, 110, 20).build());
        if (!soLeitura) {
            confirmar = addRenderableWidget(Button.builder(Component.literal("Confirmar escolha"), b -> {
                Rede.aoServidor(new Rede.Escolher(classe, raca));
                onClose();
            }).bounds(width / 2 - 80, height - 28, 160, 20).build());
        } else {
            addRenderableWidget(Button.builder(Component.literal("Fechar"), b -> onClose()).bounds(width / 2 - 60, height - 28, 120, 20).build());
        }
    }

    private void trocar(int g) {
        grupo = g;
        foco = g == 0 ? classe : raca;
    }

    public void atualizar() {
        if (soLeitura) {
            classe = Math.max(0, ClienteDados.classe);
            raca = Math.max(0, ClienteDados.raca);
        }
    }

    @Override
    public boolean shouldCloseOnEsc() { return soLeitura; }

    @Override
    public boolean isPauseScreen() { return false; }

    private int[] posCarta(int i) {
        int x0 = esquerda(), y0 = 60;
        return new int[] {x0 + (i % 3) * (CARTA_L + ESP), y0 + (i / 3) * (CARTA_A + ESP)};
    }

    @Override
    public boolean mouseClicked(double mx, double my, int botao) {
        Quadro[] qs = quadros();
        for (int i = 0; i < qs.length; i++) {
            int[] p = posCarta(i);
            if (mx >= p[0] && mx < p[0] + CARTA_L && my >= p[1] && my < p[1] + CARTA_A) {
                foco = i;
                if (!soLeitura) {
                    if (grupo == 0) classe = i; else raca = i;
                }
                return true;
            }
        }
        return super.mouseClicked(mx, my, botao);
    }

    private static ItemStack icone(Quadro q) {
        var it = ForgeRegistries.ITEMS.getValue(ResourceLocation.tryParse(q.icone()));
        return new ItemStack(it == null ? Items.BOOK : it);
    }

    @Override
    public void render(GuiGraphics g, int mx, int my, float parcial) {
        renderBackground(g);
        g.fill(0, 0, width, height, 0x99100A14);
        g.drawCenteredString(font, Component.literal("§lEscolha sua origem"), width / 2, 10, 0xFFE0E0F0);

        Quadro[] qs = quadros();
        int escolhido = grupo == 0 ? classe : raca;
        for (int i = 0; i < qs.length; i++) {
            Quadro q = qs[i];
            int[] p = posCarta(i);
            boolean sobre = mx >= p[0] && mx < p[0] + CARTA_L && my >= p[1] && my < p[1] + CARTA_A;
            int borda = i == escolhido ? 0xFFE8C547 : sobre ? 0xFFFFFFFF : q.cor();
            g.fill(p[0] - 1, p[1] - 1, p[0] + CARTA_L + 1, p[1] + CARTA_A + 1, borda);
            g.fillGradient(p[0], p[1], p[0] + CARTA_L, p[1] + CARTA_A, 0xF0221A2A, (q.cor() & 0x00FFFFFF) | 0xC0000000);
            g.pose().pushPose();
            g.pose().translate(p[0] + CARTA_L / 2f - 12, p[1] + 5, 0);
            g.pose().scale(1.5f, 1.5f, 1f);
            g.renderItem(icone(q), 0, 0);
            g.pose().popPose();
            g.drawCenteredString(font, q.nome(), p[0] + CARTA_L / 2, p[1] + CARTA_A - 13, 0xFFFFFFFF);
        }

        // painel de detalhes do quadro em foco
        Quadro q = qs[Math.min(foco, qs.length - 1)];
        int px = esquerda() + 3 * (CARTA_L + ESP) + 8, py = 30, pl = Math.min(260, width - px - 8);
        g.fill(px, py, px + pl, height - 36, 0xCC0C0810);
        g.fill(px, py, px + pl, py + 2, q.cor());
        int y = py + 8;
        g.drawString(font, "§l" + q.nome(), px + 8, y, q.cor());
        y += 14;
        y = texto(g, q.descricao(), px + 8, y, pl - 16, 0xFFBFBFCF) + 6;
        for (String v : q.vantagens()) y = texto(g, "+ " + v, px + 8, y, pl - 16, 0xFF6FDC7A);
        for (String d : q.desvantagens()) y = texto(g, "− " + d, px + 8, y, pl - 16, 0xFFE0605A);
        y += 6;
        g.drawString(font, "Poder [" + (grupo == 0 ? "R" : "G") + "]: " + q.poder() + " (" + q.recarga() + "s)", px + 8, y, 0xFF9AC8FF);
        y += 11;
        y = texto(g, q.poderDescricao(), px + 8, y, pl - 16, 0xFFD0D8E8) + 6;
        texto(g, "Coroas: " + q.coroas(), px + 8, y, pl - 16, 0xFFE8C547);

        // resumo da escolha
        String resumo = Origens.Classe.values()[classe].nome() + " · " + Origens.Raca.values()[raca].nome();
        g.drawCenteredString(font, (soLeitura ? "Sua origem: " : "Escolha atual: ") + resumo, width / 2, height - 42, 0xFFE8C547);
        if (soLeitura) g.drawCenteredString(font, "Coroas: " + ClienteDados.coroas, width / 2, height - 52, 0xFFE8C547);
        super.render(g, mx, my, parcial);
    }

    private int texto(GuiGraphics g, String s, int x, int y, int largura, int cor) {
        List<FormattedCharSequence> linhas = font.split(Component.literal(s), largura);
        for (FormattedCharSequence l : linhas) {
            g.drawString(font, l, x, y, cor);
            y += 10;
        }
        return y;
    }
}
