package com.sangueprata.criaturas;

import java.util.EnumMap;
import java.util.HashMap;
import java.util.Map;

import com.sangueprata.Itens;
import com.sangueprata.SangueDePrata;

import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.SpawnPlacements;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraftforge.common.ForgeSpawnEggItem;
import net.minecraftforge.event.entity.EntityAttributeCreationEvent;
import net.minecraftforge.event.entity.SpawnPlacementRegisterEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

/** Registro das criaturas: tipos, atributos, ovos e regras de nascimento. */
@Mod.EventBusSubscriber(modid = SangueDePrata.MODID, bus = Mod.EventBusSubscriber.Bus.MOD)
public final class Criaturas {
    public static final DeferredRegister<EntityType<?>> TIPOS = DeferredRegister.create(ForgeRegistries.ENTITY_TYPES, SangueDePrata.MODID);
    public static final Map<Especie, RegistryObject<EntityType<Criatura>>> TIPO = new EnumMap<>(Especie.class);
    public static final Map<Especie, RegistryObject<Item>> OVO = new EnumMap<>(Especie.class);
    private static final Map<EntityType<?>, Especie> REVERSO = new HashMap<>();

    static {
        for (Especie e : Especie.values()) {
            float f = e.escala > 1.3f ? Math.min(e.escala, 2f) : 1f;
            float l = Math.min(e.largura * f, 5f), a = Math.min(e.altura * f, 6f);
            EntityType.Builder<Criatura> b = EntityType.Builder.<Criatura>of(Criatura::new, MobCategory.MONSTER)
                    .sized(l, a).clientTrackingRange(e.chefe ? 12 : 8);
            if (e.habilidade == Especie.Habilidade.FOGO) b.fireImmune();
            if (e.chefe) b.fireImmune();
            TIPO.put(e, TIPOS.register(e.id, () -> b.build(SangueDePrata.MODID + ":" + e.id)));
            OVO.put(e, Itens.reg("ovo_" + e.id, () -> new ForgeSpawnEggItem(() -> TIPO.get(e).get(), e.corOvo, e.corPinta, new Item.Properties())));
        }
    }

    private Criaturas() {}

    public static Especie especie(EntityType<?> t) {
        if (REVERSO.isEmpty()) TIPO.forEach((e, r) -> REVERSO.put(r.get(), e));
        return REVERSO.getOrDefault(t, Especie.CARNICAL);
    }

    public static AttributeSupplier atributos(Especie e) {
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, e.vida)
                .add(Attributes.ATTACK_DAMAGE, e.dano)
                .add(Attributes.MOVEMENT_SPEED, e.velocidade)
                .add(Attributes.FLYING_SPEED, e.velocidade * 1.6)
                .add(Attributes.FOLLOW_RANGE, e.chefe ? 48 : 32)
                .add(Attributes.ARMOR, e.chefe ? 10 : Math.min(12, e.vida / 8))
                .add(Attributes.KNOCKBACK_RESISTANCE, e.chefe ? 0.85 : e.vida >= 70 ? 0.5 : 0)
                .build();
    }

    @SubscribeEvent
    public static void atributos(EntityAttributeCreationEvent ev) {
        TIPO.forEach((e, r) -> ev.put(r.get(), atributos(e)));
    }

    @SubscribeEvent
    public static void nascimento(SpawnPlacementRegisterEvent ev) {
        TIPO.forEach((e, r) -> ev.register(r.get(), SpawnPlacements.Type.ON_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                Monster::checkMonsterSpawnRules, SpawnPlacementRegisterEvent.Operation.REPLACE));
    }
}
