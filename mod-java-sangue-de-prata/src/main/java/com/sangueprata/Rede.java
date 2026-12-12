package com.sangueprata;

import java.util.function.Supplier;

import com.sangueprata.Origens.Classe;
import com.sangueprata.Origens.Raca;
import com.sangueprata.cliente.ClienteDados;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.network.NetworkDirection;
import net.minecraftforge.network.NetworkEvent;
import net.minecraftforge.network.NetworkRegistry;
import net.minecraftforge.network.PacketDistributor;
import net.minecraftforge.network.simple.SimpleChannel;

/** Mensagens entre o jogo do jogador e o servidor. */
public final class Rede {
    private Rede() {}

    private static final String VERSAO = "1";
    public static final SimpleChannel CANAL = NetworkRegistry.newSimpleChannel(
            new ResourceLocation(SangueDePrata.MODID, "principal"), () -> VERSAO, VERSAO::equals, VERSAO::equals);

    /** Jogador escolheu a classe e a raça no menu. */
    public record Escolher(int classe, int raca) {
        void escrever(FriendlyByteBuf b) { b.writeVarInt(classe); b.writeVarInt(raca); }
        static Escolher ler(FriendlyByteBuf b) { return new Escolher(b.readVarInt(), b.readVarInt()); }
        void tratar(Supplier<NetworkEvent.Context> ctx) {
            ServerPlayer sp = ctx.get().getSender();
            Classe c = Classe.de(classe);
            Raca r = Raca.de(raca);
            if (sp == null || c == null || r == null || Dados.escolheu(sp)) return;
            Dados.escolher(sp, c, r);
            sp.sendSystemMessage(net.minecraft.network.chat.Component.literal(
                    "§6Você agora é " + c.nome() + " (" + r.nome() + "). §7[R] poder da classe, [G] poder da raça, [K] sua ficha."));
        }
    }

    /** Jogador apertou a tecla de um poder (racial = tecla G). */
    public record UsarPoder(boolean racial) {
        void escrever(FriendlyByteBuf b) { b.writeBoolean(racial); }
        static UsarPoder ler(FriendlyByteBuf b) { return new UsarPoder(b.readBoolean()); }
        void tratar(Supplier<NetworkEvent.Context> ctx) {
            ServerPlayer sp = ctx.get().getSender();
            if (sp != null) Poderes.usar(sp, racial);
        }
    }

    /** Servidor avisa o jogo do jogador: classe, raça, coroas e se deve abrir o menu. */
    public record Sincronizar(int classe, int raca, int coroas, boolean abrir) {
        void escrever(FriendlyByteBuf b) { b.writeVarInt(classe); b.writeVarInt(raca); b.writeVarInt(coroas); b.writeBoolean(abrir); }
        static Sincronizar ler(FriendlyByteBuf b) { return new Sincronizar(b.readVarInt(), b.readVarInt(), b.readVarInt(), b.readBoolean()); }
        void tratar(Supplier<NetworkEvent.Context> ctx) {
            DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> ClienteDados.receber(classe, raca, coroas, abrir));
        }
    }

    public static void registrar() {
        int id = 0;
        CANAL.messageBuilder(Escolher.class, id++, NetworkDirection.PLAY_TO_SERVER)
                .encoder(Escolher::escrever).decoder(Escolher::ler).consumerMainThread(Escolher::tratar).add();
        CANAL.messageBuilder(UsarPoder.class, id++, NetworkDirection.PLAY_TO_SERVER)
                .encoder(UsarPoder::escrever).decoder(UsarPoder::ler).consumerMainThread(UsarPoder::tratar).add();
        CANAL.messageBuilder(Sincronizar.class, id++, NetworkDirection.PLAY_TO_CLIENT)
                .encoder(Sincronizar::escrever).decoder(Sincronizar::ler).consumerMainThread(Sincronizar::tratar).add();
    }

    public static void enviar(ServerPlayer sp, Object msg) {
        CANAL.send(PacketDistributor.PLAYER.with(() -> sp), msg);
    }

    public static void aoServidor(Object msg) {
        CANAL.sendToServer(msg);
    }
}
