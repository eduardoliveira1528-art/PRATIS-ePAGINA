package com.sangueprata;

import java.util.ArrayList;
import java.util.List;

import com.sangueprata.Origens.Classe;
import com.sangueprata.Origens.Raca;
import com.sangueprata.itens.ArmaDeClasse;
import com.sangueprata.itens.CajadoArcano;
import com.sangueprata.itens.ItemCoroa;

import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.Tiers;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public final class Itens {
    private Itens() {}

    public static final DeferredRegister<Item> ITENS = DeferredRegister.create(ForgeRegistries.ITEMS, SangueDePrata.MODID);
    public static final DeferredRegister<CreativeModeTab> ABAS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, SangueDePrata.MODID);
    private static final List<RegistryObject<Item>> TODOS = new ArrayList<>();

    private static RegistryObject<Item> reg(String id, java.util.function.Supplier<Item> s) {
        RegistryObject<Item> r = ITENS.register(id, s);
        TODOS.add(r);
        return r;
    }

    private static RegistryObject<Item> material(String id, Rarity raridade) {
        return reg(id, () -> new Item(new Item.Properties().rarity(raridade)));
    }

    // Moeda
    public static final RegistryObject<Item> COROA = reg("coroa", () -> new ItemCoroa(new Item.Properties()));

    // Materiais que os monstros largam
    public static final RegistryObject<Item> PO_DE_CRIPTA = material("po_de_cripta", Rarity.COMMON);
    public static final RegistryObject<Item> OSSO_RUNICO = material("osso_runico", Rarity.COMMON);
    public static final RegistryObject<Item> GLANDULA_VENENOSA = material("glandula_venenosa", Rarity.COMMON);
    public static final RegistryObject<Item> NUCLEO_INSTAVEL = material("nucleo_instavel", Rarity.UNCOMMON);
    public static final RegistryObject<Item> ESSENCIA_ARCANA = material("essencia_arcana", Rarity.UNCOMMON);
    public static final RegistryObject<Item> FRAGMENTO_DO_VAZIO = material("fragmento_do_vazio", Rarity.UNCOMMON);
    public static final RegistryObject<Item> BRASA_ETERNA = material("brasa_eterna", Rarity.UNCOMMON);
    public static final RegistryObject<Item> CINZA_NEGRA = material("cinza_negra", Rarity.RARE);
    public static final RegistryObject<Item> INSIGNIA_QUEBRADA = material("insignia_quebrada", Rarity.UNCOMMON);
    public static final RegistryObject<Item> MEMBRANA_NOTURNA = material("membrana_noturna", Rarity.UNCOMMON);
    public static final RegistryObject<Item> ESCAMA_DE_DRAGAO = material("escama_de_dragao", Rarity.EPIC);
    public static final RegistryObject<Item> CORACAO_ABISSAL = material("coracao_abissal", Rarity.EPIC);
    public static final RegistryObject<Item> ECO_PROFUNDO = material("eco_profundo", Rarity.EPIC);

    // Armas especiais (cada uma rende de verdade só na mão da sua classe ou raça)
    public static final RegistryObject<Item> LAMINA_CACADORA = reg("lamina_cacadora",
            () -> new ArmaDeClasse(Tiers.IRON, 4, -2.3f, Classe.BRUXO, null, "+50% de dano contra monstros"));
    public static final RegistryObject<Item> MONTANTE_DO_JURAMENTO = reg("montante_do_juramento",
            () -> new ArmaDeClasse(Tiers.DIAMOND, 5, -2.8f, Classe.CAVALEIRO, null, "Golpes arremessam o inimigo longe"));
    public static final RegistryObject<Item> FOICE_DO_CAMPONES = reg("foice_do_campones",
            () -> new ArmaDeClasse(Tiers.IRON, 3, -2.2f, Classe.PLEBEU, null, "Abater algo rende +2 coroas"));
    public static final RegistryObject<Item> CAJADO_ARCANO = reg("cajado_arcano", CajadoArcano::new);
    public static final RegistryObject<Item> BASTAO_SERENO = reg("bastao_sereno",
            () -> new ArmaDeClasse(Tiers.IRON, 3, -1.8f, Classe.MONGE, null, "Golpes deixam o inimigo lento"));
    public static final RegistryObject<Item> MACHADO_BRUTAL = reg("machado_brutal",
            () -> new ArmaDeClasse(Tiers.NETHERITE, 7, -3.1f, Classe.BRUTO, null, "+40% de dano com menos da metade da vida"));
    public static final RegistryObject<Item> GARRA_DRACONICA = reg("garra_draconica",
            () -> new ArmaDeClasse(Tiers.NETHERITE, 5, -2.2f, null, Raca.DRACONICO, "Incendeia o alvo por 5 segundos"));

    public static final RegistryObject<CreativeModeTab> ABA = ABAS.register("principal", () -> CreativeModeTab.builder()
            .title(Component.translatable("itemGroup.sangueprata"))
            .icon(() -> new ItemStack(LAMINA_CACADORA.get()))
            .displayItems((p, saida) -> TODOS.forEach(r -> saida.accept(r.get())))
            .build());
}
