package com.sangueprata.cliente;

import com.sangueprata.SangueDePrata;
import com.sangueprata.criaturas.Criatura;
import com.sangueprata.criaturas.Criaturas;

import net.minecraft.client.Minecraft;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.EntityRenderersEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import software.bernie.geckolib.core.molang.LazyVariable;
import software.bernie.geckolib.core.molang.MolangParser;
import software.bernie.geckolib.model.DefaultedEntityGeoModel;
import software.bernie.geckolib.renderer.GeoEntityRenderer;

/** Modelos GeckoLib das criaturas e as variáveis Molang que movem as animações. */
@Mod.EventBusSubscriber(modid = SangueDePrata.MODID, bus = Mod.EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
public final class ClienteCriaturas {
    private static final String[] VARS = {"query.sp_dist", "query.sp_vel", "query.sp_olhar_x", "query.sp_olhar_y", "query.sp_tempo", "query.sp_ataque"};

    private ClienteCriaturas() {}

    public static void registrarVariaveis() {
        for (String v : VARS) MolangParser.INSTANCE.register(new LazyVariable(v, 0));
    }

    @SubscribeEvent
    public static void renderizadores(EntityRenderersEvent.RegisterRenderers ev) {
        Criaturas.TIPO.forEach((e, tipo) -> ev.registerEntityRenderer(tipo.get(), ctx -> {
            GeoEntityRenderer<Criatura> r = new GeoEntityRenderer<>(ctx, new Modelo(e.id)) {
                { shadowRadius = Math.min(2.5f, e.largura * 0.5f * e.escala); }
            };
            return r.withScale(e.escala);
        }));
    }

    static final class Modelo extends DefaultedEntityGeoModel<Criatura> {
        Modelo(String id) { super(new ResourceLocation(SangueDePrata.MODID, id)); }

        @Override
        public void applyMolangQueries(Criatura a, double animTime) {
            super.applyMolangQueries(a, animTime);
            float pt = Minecraft.getInstance().getFrameTime();
            MolangParser p = MolangParser.INSTANCE;
            double dist = a.walkAnimation.position(pt), vel = Math.min(1f, a.walkAnimation.speed(pt));
            double ox = Mth.lerp(pt, a.xRotO, a.getXRot());
            double oy = Mth.wrapDegrees(Mth.rotLerp(pt, a.yHeadRotO, a.yHeadRot) - Mth.rotLerp(pt, a.yBodyRotO, a.yBodyRot));
            double tempo = (a.tickCount + pt) / 20.0, ataque = a.getAttackAnim(pt);
            p.setValue("query.sp_dist", () -> dist);
            p.setValue("query.sp_vel", () -> vel);
            p.setValue("query.sp_olhar_x", () -> ox);
            p.setValue("query.sp_olhar_y", () -> oy);
            p.setValue("query.sp_tempo", () -> tempo);
            p.setValue("query.sp_ataque", () -> ataque);
        }
    }
}
