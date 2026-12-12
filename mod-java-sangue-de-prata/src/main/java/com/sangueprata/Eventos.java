package com.sangueprata;

import java.util.Map;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.sangueprata.Origens.Classe;
import com.sangueprata.Origens.Raca;
import com.sangueprata.itens.ArmaDeClasse;

import net.minecraft.ChatFormatting;
import net.minecraft.commands.Commands;
import net.minecraft.commands.arguments.EntityArgument;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.entity.projectile.SmallFireball;
import net.minecraft.world.entity.raid.Raider;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.CropBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.common.Tags;
import net.minecraftforge.event.RegisterCommandsEvent;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.living.LivingAttackEvent;
import net.minecraftforge.event.entity.living.LivingDeathEvent;
import net.minecraftforge.event.entity.living.LivingDropsEvent;
import net.minecraftforge.event.entity.living.LivingFallEvent;
import net.minecraftforge.event.entity.living.LivingHurtEvent;
import net.minecraftforge.event.entity.player.PlayerEvent;
import net.minecraftforge.event.level.BlockEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.items.ItemHandlerHelper;
import net.minecraftforge.registries.RegistryObject;

/** Regras do jogo: passivas, coroas, drops, armas e comandos. */
@Mod.EventBusSubscriber(modid = SangueDePrata.MODID, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class Eventos {
    private Eventos() {}

    // ------------------------------------------------------------------ entrada e renascimento

    @SubscribeEvent
    public static void aoEntrar(PlayerEvent.PlayerLoggedInEvent ev) {
        if (ev.getEntity() instanceof ServerPlayer sp) {
            Dados.aplicarAtributos(sp);
            Dados.sincronizar(sp, !Dados.escolheu(sp));
        }
    }

    @SubscribeEvent
    public static void aoClonar(PlayerEvent.Clone ev) {
        ev.getEntity().getPersistentData().put(SangueDePrata.MODID, Dados.raiz(ev.getOriginal()).copy());
    }

    @SubscribeEvent
    public static void aoRenascer(PlayerEvent.PlayerRespawnEvent ev) {
        if (ev.getEntity() instanceof ServerPlayer sp) {
            Dados.aplicarAtributos(sp);
            sp.setHealth(sp.getMaxHealth());
            Dados.sincronizar(sp, false);
        }
    }

    @SubscribeEvent
    public static void aoMudarDimensao(PlayerEvent.PlayerChangedDimensionEvent ev) {
        if (ev.getEntity() instanceof ServerPlayer sp) {
            Dados.aplicarAtributos(sp);
            Dados.sincronizar(sp, false);
        }
    }

    // ------------------------------------------------------------------ passivas (a cada segundo)

    private static void efeito(Player p, net.minecraft.world.effect.MobEffect ef, int ticks, int nivel) {
        p.addEffect(new MobEffectInstance(ef, ticks, nivel, true, false, true));
    }

    @SubscribeEvent
    public static void aoTick(TickEvent.PlayerTickEvent ev) {
        if (ev.phase != TickEvent.Phase.END || !(ev.player instanceof ServerPlayer sp)) return;
        Raca r = Dados.raca(sp);
        // dracônico: plana ao se agachar no ar
        if (r == Raca.DRACONICO && sp.isCrouching() && !sp.onGround() && sp.getDeltaMovement().y < 0 && sp.tickCount % 5 == 0) {
            efeito(sp, MobEffects.SLOW_FALLING, 10, 0);
        }
        if (sp.tickCount % 20 != 0) return;
        Classe c = Dados.classe(sp);
        if (r != null) {
            switch (r) {
                case ELFO -> efeito(sp, MobEffects.NIGHT_VISION, 260, 0);
                case ANAO -> efeito(sp, MobEffects.DIG_SPEED, 60, 0);
                case DRACONICO -> {
                    efeito(sp, MobEffects.FIRE_RESISTANCE, 60, 0);
                    if (sp.isInWater()) {
                        efeito(sp, MobEffects.MOVEMENT_SLOWDOWN, 60, 1);
                        efeito(sp, MobEffects.WEAKNESS, 60, 0);
                    }
                }
                case NOTURNO -> {
                    boolean sol = sp.level().isDay() && sp.level().canSeeSky(sp.blockPosition()) && !sp.level().isRaining();
                    if (sol) {
                        efeito(sp, MobEffects.WEAKNESS, 60, 0);
                        efeito(sp, MobEffects.MOVEMENT_SLOWDOWN, 60, 0);
                    } else if (!sp.level().isDay()) {
                        efeito(sp, MobEffects.DAMAGE_BOOST, 60, 0);
                        efeito(sp, MobEffects.MOVEMENT_SPEED, 60, 0);
                    }
                }
                default -> {}
            }
        }
        // monge: medita agachado e parado
        if (c == Classe.MONGE) {
            boolean parado = sp.isCrouching() && sp.onGround() && sp.getDeltaMovement().horizontalDistanceSqr() < 1e-4;
            int med = parado ? Dados.raiz(sp).getInt("meditacao") + 1 : 0;
            if (med >= 30) {
                med = 0;
                Dados.somarCoroas(sp, 1, true);
                sp.displayClientMessage(Component.literal("Meditação: +1 coroa").withStyle(ChatFormatting.GOLD), true);
            }
            Dados.raiz(sp).putInt("meditacao", med);
        }
    }

    // ------------------------------------------------------------------ dano

    @SubscribeEvent
    public static void aoSerAtacado(LivingAttackEvent ev) {
        if (ev.getEntity() instanceof Player p && Dados.raca(p) == Raca.DRACONICO && ev.getSource().is(DamageTypeTags.IS_FIRE)) {
            ev.setCanceled(true);
        }
    }

    @SubscribeEvent
    public static void aoFerir(LivingHurtEvent ev) {
        LivingEntity alvo = ev.getEntity();
        if (!(ev.getSource().getEntity() instanceof ServerPlayer sp) || alvo == sp) return;
        float dano = ev.getAmount();
        Classe c = Dados.classe(sp);
        Raca r = Dados.raca(sp);
        boolean direto = ev.getSource().getDirectEntity() == sp;
        boolean monstro = alvo instanceof Enemy;

        if (c == Classe.BRUXO && monstro) dano *= 1.25f;
        if (c == Classe.MAGO && ev.getSource().getDirectEntity() instanceof SmallFireball) dano *= 1.5f;
        if (r == Raca.ELFO && ev.getSource().getDirectEntity() instanceof AbstractArrow) dano *= 1.3f;

        ItemStack mao = sp.getMainHandItem();
        if (direto && mao.getItem() instanceof ArmaDeClasse arma) {
            if (!arma.donoCerto(sp)) {
                dano *= 0.5f;
                sp.displayClientMessage(Component.literal("Esta arma não foi feita para você").withStyle(ChatFormatting.DARK_RED), true);
            } else if (arma == Itens.LAMINA_CACADORA.get() && monstro) {
                dano *= 1.5f;
            } else if (arma == Itens.MONTANTE_DO_JURAMENTO.get()) {
                alvo.knockback(1.2, sp.getX() - alvo.getX(), sp.getZ() - alvo.getZ());
            } else if (arma == Itens.BASTAO_SERENO.get()) {
                alvo.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 60, 1));
            } else if (arma == Itens.MACHADO_BRUTAL.get() && sp.getHealth() < sp.getMaxHealth() / 2) {
                dano *= 1.4f;
            } else if (arma == Itens.GARRA_DRACONICA.get()) {
                alvo.setSecondsOnFire(5);
            }
        }
        if (r == Raca.NOTURNO) sp.heal(dano * 0.10f);
        ev.setAmount(dano);
    }

    @SubscribeEvent
    public static void aoCair(LivingFallEvent ev) {
        if (ev.getEntity() instanceof Player p && Dados.classe(p) == Classe.MONGE) ev.setDistance(Math.max(0, ev.getDistance() - 3));
    }

    // ------------------------------------------------------------------ coroas

    @SubscribeEvent
    public static void aoMorrer(LivingDeathEvent ev) {
        if (!(ev.getSource().getEntity() instanceof ServerPlayer sp) || ev.getEntity() instanceof Player) return;
        LivingEntity v = ev.getEntity();
        Classe c = Dados.classe(sp);
        if (c == null) return;
        int ganho = switch (c) {
            case BRUXO -> v instanceof Enemy ? 5 : 0;
            case CAVALEIRO -> v instanceof Raider ? 12 : v instanceof Enemy ? 3 : 0;
            case MAGO -> v instanceof Enemy && ev.getSource().getDirectEntity() instanceof SmallFireball ? 4 : 0;
            case BRUTO -> 3;
            default -> 0;
        };
        if (sp.getMainHandItem().getItem() == Itens.FOICE_DO_CAMPONES.get() && c == Classe.PLEBEU) ganho += 2;
        if (v instanceof com.sangueprata.criaturas.Criatura cr && cr.especie().chefe) ganho += 50;
        if (ganho > 0) {
            Dados.somarCoroas(sp, ganho, true);
            sp.displayClientMessage(Component.literal("+" + ganho + " coroas").withStyle(ChatFormatting.GOLD), true);
        }
    }

    @SubscribeEvent
    public static void aoQuebrar(BlockEvent.BreakEvent ev) {
        if (!(ev.getPlayer() instanceof ServerPlayer sp) || sp.isCreative()) return;
        BlockState s = ev.getState();
        int ganho = 0;
        boolean minerio = s.is(Tags.Blocks.ORES);
        if (Dados.classe(sp) == Classe.PLEBEU) {
            if (minerio) ganho++;
            if (s.getBlock() instanceof CropBlock crop && crop.isMaxAge(s)) ganho++;
        }
        if (minerio && Dados.raca(sp) == Raca.ANAO) ganho++;
        if (ganho > 0) Dados.somarCoroas(sp, ganho, true);
    }

    // ------------------------------------------------------------------ drops dos monstros

    private record Drop(RegistryObject<Item> item, float chance, int qtd) {}

    private static final Map<EntityType<?>, Drop> DROPS = Map.ofEntries(
            Map.entry(EntityType.ZOMBIE, new Drop(Itens.PO_DE_CRIPTA, 0.35f, 1)),
            Map.entry(EntityType.HUSK, new Drop(Itens.PO_DE_CRIPTA, 0.35f, 1)),
            Map.entry(EntityType.DROWNED, new Drop(Itens.PO_DE_CRIPTA, 0.35f, 1)),
            Map.entry(EntityType.ZOMBIE_VILLAGER, new Drop(Itens.PO_DE_CRIPTA, 0.5f, 1)),
            Map.entry(EntityType.SKELETON, new Drop(Itens.OSSO_RUNICO, 0.3f, 1)),
            Map.entry(EntityType.STRAY, new Drop(Itens.OSSO_RUNICO, 0.4f, 1)),
            Map.entry(EntityType.SPIDER, new Drop(Itens.GLANDULA_VENENOSA, 0.35f, 1)),
            Map.entry(EntityType.CAVE_SPIDER, new Drop(Itens.GLANDULA_VENENOSA, 0.45f, 1)),
            Map.entry(EntityType.CREEPER, new Drop(Itens.NUCLEO_INSTAVEL, 0.3f, 1)),
            Map.entry(EntityType.WITCH, new Drop(Itens.ESSENCIA_ARCANA, 0.6f, 2)),
            Map.entry(EntityType.EVOKER, new Drop(Itens.ESSENCIA_ARCANA, 1f, 3)),
            Map.entry(EntityType.ENDERMAN, new Drop(Itens.FRAGMENTO_DO_VAZIO, 0.3f, 1)),
            Map.entry(EntityType.BLAZE, new Drop(Itens.BRASA_ETERNA, 0.4f, 1)),
            Map.entry(EntityType.WITHER_SKELETON, new Drop(Itens.CINZA_NEGRA, 0.4f, 1)),
            Map.entry(EntityType.PILLAGER, new Drop(Itens.INSIGNIA_QUEBRADA, 0.4f, 1)),
            Map.entry(EntityType.VINDICATOR, new Drop(Itens.INSIGNIA_QUEBRADA, 0.5f, 1)),
            Map.entry(EntityType.PHANTOM, new Drop(Itens.MEMBRANA_NOTURNA, 0.5f, 1)),
            Map.entry(EntityType.ENDER_DRAGON, new Drop(Itens.ESCAMA_DE_DRAGAO, 1f, 8)),
            Map.entry(EntityType.ELDER_GUARDIAN, new Drop(Itens.CORACAO_ABISSAL, 1f, 1)),
            Map.entry(EntityType.WARDEN, new Drop(Itens.ECO_PROFUNDO, 1f, 1)));

    @SubscribeEvent
    public static void aoDropar(LivingDropsEvent ev) {
        if (!(ev.getSource().getEntity() instanceof Player)) return;
        Drop d = DROPS.get(ev.getEntity().getType());
        LivingEntity e = ev.getEntity();
        if (d == null || e.getRandom().nextFloat() >= d.chance() + 0.05f * ev.getLootingLevel()) return;
        ev.getDrops().add(new ItemEntity(e.level(), e.getX(), e.getY() + 0.5, e.getZ(), new ItemStack(d.item().get(), d.qtd())));
    }

    // ------------------------------------------------------------------ comandos

    @SubscribeEvent
    public static void comandos(RegisterCommandsEvent ev) {
        ev.getDispatcher().register(Commands.literal("coroas")
                .executes(ctx -> {
                    ServerPlayer sp = ctx.getSource().getPlayerOrException();
                    ctx.getSource().sendSuccess(() -> Component.literal("Você tem " + Dados.coroas(sp) + " coroas.").withStyle(ChatFormatting.GOLD), false);
                    return 1;
                })
                .then(Commands.literal("sacar").then(Commands.argument("quantidade", IntegerArgumentType.integer(1, 6400))
                        .executes(ctx -> {
                            ServerPlayer sp = ctx.getSource().getPlayerOrException();
                            int n = IntegerArgumentType.getInteger(ctx, "quantidade");
                            if (!Dados.gastarCoroas(sp, n)) {
                                ctx.getSource().sendFailure(Component.literal("Você não tem tantas coroas."));
                                return 0;
                            }
                            while (n > 0) {
                                int k = Math.min(64, n);
                                ItemHandlerHelper.giveItemToPlayer(sp, new ItemStack(Itens.COROA.get(), k));
                                n -= k;
                            }
                            return 1;
                        }))));
        ev.getDispatcher().register(Commands.literal("origem")
                .executes(ctx -> {
                    ServerPlayer sp = ctx.getSource().getPlayerOrException();
                    Dados.sincronizar(sp, !Dados.escolheu(sp));
                    return 1;
                })
                .then(Commands.literal("resetar").requires(s -> s.hasPermission(2))
                        .then(Commands.argument("jogador", EntityArgument.player()).executes(ctx -> {
                            ServerPlayer alvo = EntityArgument.getPlayer(ctx, "jogador");
                            Dados.esquecer(alvo);
                            ctx.getSource().sendSuccess(() -> Component.literal("Origem de " + alvo.getName().getString() + " apagada."), true);
                            return 1;
                        }))));
    }
}
