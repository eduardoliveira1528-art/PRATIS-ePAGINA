package com.sangueprata;

import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.event.lifecycle.FMLCommonSetupEvent;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;

/** Sangue de Prata: classes, raças, poderes, coroas e armas especiais. */
@Mod(SangueDePrata.MODID)
public class SangueDePrata {
    public static final String MODID = "sangueprata";

    public SangueDePrata() {
        IEventBus bus = FMLJavaModLoadingContext.get().getModEventBus();
        Itens.ITENS.register(bus);
        Itens.ABAS.register(bus);
        com.sangueprata.criaturas.Criaturas.TIPOS.register(bus);
        net.minecraftforge.fml.DistExecutor.unsafeRunWhenOn(net.minecraftforge.api.distmarker.Dist.CLIENT,
                () -> com.sangueprata.cliente.ClienteCriaturas::registrarVariaveis);
        bus.addListener(this::preparar);
    }

    private void preparar(FMLCommonSetupEvent ev) {
        ev.enqueueWork(Rede::registrar);
    }
}
