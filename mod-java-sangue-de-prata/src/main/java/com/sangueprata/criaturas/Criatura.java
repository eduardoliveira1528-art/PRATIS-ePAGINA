package com.sangueprata.criaturas;

import java.util.List;

import com.sangueprata.criaturas.Especie.Movimento;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.BossEvent;
import net.minecraft.world.DifficultyInstance;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.MobType;
import net.minecraft.world.entity.SpawnGroupData;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.control.FlyingMoveControl;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.ai.goal.WaterAvoidingRandomFlyingGoal;
import net.minecraft.world.entity.ai.goal.WaterAvoidingRandomStrollGoal;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.ai.navigation.AmphibiousPathNavigation;
import net.minecraft.world.entity.ai.navigation.FlyingPathNavigation;
import net.minecraft.world.entity.ai.navigation.PathNavigation;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.npc.AbstractVillager;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.SmallFireball;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.pathfinder.BlockPathTypes;
import net.minecraft.world.phys.Vec3;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.core.animation.AnimatableManager;
import software.bernie.geckolib.core.animation.AnimationController;
import software.bernie.geckolib.core.animation.RawAnimation;
import software.bernie.geckolib.core.object.PlayState;
import software.bernie.geckolib.util.GeckoLibUtil;

/** Uma criatura do Sangue de Prata. A espécie define corpo, golpe e poderes. */
public class Criatura extends Monster implements GeoEntity {
    private static final EntityDataAccessor<Integer> PODER = SynchedEntityData.defineId(Criatura.class, EntityDataSerializers.INT);
    private static final String[] NOME_PODER = {"", "sopro", "rugido", "conjura"};
    private static final java.util.UUID FURIA = java.util.UUID.nameUUIDFromBytes("sangueprata:furia_chefe".getBytes());

    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);
    private final ServerBossEvent barra;
    private int recarga = 100, duracaoPoder, fase = 1;

    public Criatura(EntityType<? extends Monster> tipo, Level nivel) {
        super(tipo, nivel);
        Especie e = especie();
        xpReward = e.chefe ? 150 : 3 + (int) (e.vida / 6);
        if (e.movimento == Movimento.VOO) moveControl = new FlyingMoveControl(this, 20, true);
        if (e.movimento == Movimento.ANFIBIO) setPathfindingMalus(BlockPathTypes.WATER, 0f);
        if (e.chefe) {
            barra = new ServerBossEvent(getDisplayName(), BossEvent.BossBarColor.RED, BossEvent.BossBarOverlay.NOTCHED_10);
            barra.setDarkenScreen(true);
            setPersistenceRequired();
        } else barra = null;
    }

    public Especie especie() { return Criaturas.especie(getType()); }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        entityData.define(PODER, 0);
    }

    public int poder() { return entityData.get(PODER); }

    // ------------------------------------------------------------------ movimento e IA

    @Override
    protected PathNavigation createNavigation(Level nivel) {
        return switch (especie().movimento) {
            case VOO -> {
                FlyingPathNavigation n = new FlyingPathNavigation(this, nivel);
                n.setCanOpenDoors(false);
                n.setCanFloat(true);
                n.setCanPassDoors(true);
                yield n;
            }
            case ANFIBIO -> new AmphibiousPathNavigation(this, nivel);
            default -> super.createNavigation(nivel);
        };
    }

    @Override
    protected void registerGoals() {
        Especie e = especie();
        if (e.movimento != Movimento.ANFIBIO) goalSelector.addGoal(0, new FloatGoal(this));
        goalSelector.addGoal(2, new MeleeAttackGoal(this, e.movimento == Movimento.VOO ? 1.0 : 1.15, false));
        goalSelector.addGoal(5, e.movimento == Movimento.VOO ? new WaterAvoidingRandomFlyingGoal(this, 0.8) : new WaterAvoidingRandomStrollGoal(this, 0.8));
        goalSelector.addGoal(6, new LookAtPlayerGoal(this, Player.class, 10f));
        goalSelector.addGoal(7, new RandomLookAroundGoal(this));
        targetSelector.addGoal(1, new HurtByTargetGoal(this));
        targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Player.class, true));
        targetSelector.addGoal(3, new NearestAttackableTargetGoal<>(this, AbstractVillager.class, false));
    }

    @Override
    public boolean causeFallDamage(float dist, float mult, DamageSource fonte) {
        return especie().movimento != Movimento.VOO && super.causeFallDamage(dist, mult, fonte);
    }

    @Override
    public boolean canBreatheUnderwater() { return especie().movimento == Movimento.ANFIBIO || especie().mortoVivo; }

    @Override
    public MobType getMobType() { return especie().mortoVivo ? MobType.UNDEAD : MobType.UNDEFINED; }

    @Override
    public boolean removeWhenFarAway(double dist) { return !especie().chefe && super.removeWhenFarAway(dist); }

    // ------------------------------------------------------------------ golpe com habilidade

    @Override
    public boolean doHurtTarget(Entity alvo) {
        boolean acertou = super.doHurtTarget(alvo);
        if (!acertou || !(alvo instanceof LivingEntity v)) return acertou;
        int forte = especie().chefe ? fase : 0;
        switch (especie().habilidade) {
            case VENENO -> v.addEffect(new MobEffectInstance(MobEffects.POISON, 100, forte), this);
            case FOGO -> v.setSecondsOnFire(4 + forte * 2);
            case GELO -> {
                v.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 80, 1 + forte), this);
                v.setTicksFrozen(Math.min(v.getTicksRequiredToFreeze() + 60, v.getTicksFrozen() + 80));
            }
            case DRENO -> heal((float) getAttributeValue(Attributes.ATTACK_DAMAGE) * 0.5f);
            case MEDO -> {
                v.addEffect(new MobEffectInstance(MobEffects.WEAKNESS, 100, forte), this);
                v.addEffect(new MobEffectInstance(MobEffects.DARKNESS, 60, 0), this);
            }
            case ESMAGAR -> {
                v.knockback(1.4 + forte * 0.3, getX() - v.getX(), getZ() - v.getZ());
                v.push(0, 0.45, 0);
            }
            case SANGRAR -> v.addEffect(new MobEffectInstance(MobEffects.WITHER, 60, forte), this);
            case AFOGAR -> {
                Vec3 puxa = position().subtract(v.position()).normalize().scale(0.5);
                v.push(puxa.x, 0, puxa.z);
                if (v.isInWater()) v.setAirSupply(Math.max(-20, v.getAirSupply() - 80));
            }
            case PETRIFICAR -> {
                v.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 50, 4), this);
                v.addEffect(new MobEffectInstance(MobEffects.DIG_SLOWDOWN, 120, 1), this);
            }
            default -> {}
        }
        return true;
    }

    // ------------------------------------------------------------------ chefes: 3 fases e poderes

    @Override
    protected void customServerAiStep() {
        super.customServerAiStep();
        if (duracaoPoder > 0 && --duracaoPoder == 0) entityData.set(PODER, 0);
        if (barra == null) return;
        barra.setProgress(getHealth() / getMaxHealth());
        int nova = getHealth() > getMaxHealth() * 2 / 3 ? 1 : getHealth() > getMaxHealth() / 3 ? 2 : 3;
        if (nova > fase) {
            fase = nova;
            var vel = getAttribute(Attributes.MOVEMENT_SPEED);
            vel.removeModifier(FURIA);
            vel.addTransientModifier(new AttributeModifier(FURIA, "Fúria do chefe", 0.15 * (fase - 1), AttributeModifier.Operation.MULTIPLY_BASE));
            barra.setColor(fase == 2 ? BossEvent.BossBarColor.YELLOW : BossEvent.BossBarColor.PURPLE);
            heal(getMaxHealth() * 0.05f);
            usarPoder(2);
            return;
        }
        LivingEntity alvo = getTarget();
        if (alvo == null || --recarga > 0) return;
        String p = especie().poderes;
        if (p.isEmpty()) p = "r";
        char c = p.charAt(random.nextInt(p.length()));
        usarPoder(c == 's' ? 1 : c == 'r' ? 2 : 3);
    }

    private void usarPoder(int qual) {
        ServerLevel nivel = (ServerLevel) level();
        LivingEntity alvo = getTarget();
        entityData.set(PODER, qual);
        duracaoPoder = 40;
        recarga = 220 - fase * 50 + random.nextInt(40);
        switch (qual) {
            case 1 -> { // sopro de fogo
                som(SoundEvents.ENDER_DRAGON_SHOOT, 2f, 0.8f);
                if (alvo == null) break;
                Vec3 boca = getEyePosition().add(getLookAngle().scale(getBbWidth() * 0.6));
                for (int i = 0; i < 3 + fase * 2; i++) {
                    Vec3 d = alvo.getEyePosition().subtract(boca).add(random.nextGaussian() * 1.5, random.nextGaussian(), random.nextGaussian() * 1.5);
                    SmallFireball bola = new SmallFireball(nivel, this, d.x, d.y, d.z);
                    bola.setPos(boca);
                    nivel.addFreshEntity(bola);
                }
            }
            case 2 -> { // rugido: empurra e enfraquece quem está perto
                som(SoundEvents.RAVAGER_ROAR, 2.5f, 0.7f);
                nivel.sendParticles(ParticleTypes.SONIC_BOOM, getX(), getY() + getBbHeight() * 0.6, getZ(), 1, 0, 0, 0, 0);
                for (LivingEntity v : nivel.getEntitiesOfClass(LivingEntity.class, getBoundingBox().inflate(7 + fase), x -> x instanceof Player p && !p.isCreative() && !p.isSpectator())) {
                    v.hurt(damageSources().mobAttack(this), 2f + fase * 2);
                    v.knockback(1.5 + fase * 0.4, getX() - v.getX(), getZ() - v.getZ());
                    v.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 60 + fase * 20, 1), this);
                }
            }
            default -> { // conjura servos
                som(SoundEvents.EVOKER_PREPARE_SUMMON, 2f, 0.8f);
                Especie servo = servo();
                for (int i = 0; i < fase + 1; i++) {
                    Criatura s = Criaturas.TIPO.get(servo).get().create(nivel);
                    if (s == null) continue;
                    double a = random.nextDouble() * Math.PI * 2;
                    s.moveTo(getX() + Math.cos(a) * 3, getY() + 0.5, getZ() + Math.sin(a) * 3, random.nextFloat() * 360, 0);
                    s.finalizeSpawn(nivel, nivel.getCurrentDifficultyAt(s.blockPosition()), MobSpawnType.MOB_SUMMONED, null, null);
                    if (alvo != null) s.setTarget(alvo);
                    nivel.addFreshEntity(s);
                    nivel.sendParticles(ParticleTypes.SOUL_FIRE_FLAME, s.getX(), s.getY() + 1, s.getZ(), 20, 0.4, 0.8, 0.4, 0.02);
                }
            }
        }
    }

    private Especie servo() {
        return switch (especie()) {
            case GUARDIAO_BOSQUE, RENEGADO -> Especie.LOBO_SOMBRIO;
            case RAINHA_CRIPTA -> Especie.ARANHA_CRIPTA;
            case VAMPIRO_ANCESTRAL -> Especie.MORCEGO_VAMPIRO;
            case REI_ESPECTRO -> Especie.ESPECTRO;
            case DRAGAO_ANCIAO -> Especie.SERPE;
            default -> Especie.CARNICAL;
        };
    }

    private void som(SoundEvent s, float vol, float tom) {
        level().playSound(null, getX(), getY(), getZ(), s, SoundSource.HOSTILE, vol, tom);
    }

    @Override
    public void startSeenByPlayer(ServerPlayer p) {
        super.startSeenByPlayer(p);
        if (barra != null) barra.addPlayer(p);
    }

    @Override
    public void stopSeenByPlayer(ServerPlayer p) {
        super.stopSeenByPlayer(p);
        if (barra != null) barra.removePlayer(p);
    }

    @Override
    public SpawnGroupData finalizeSpawn(ServerLevelAccessor nivel, DifficultyInstance dif, MobSpawnType motivo, SpawnGroupData dados, net.minecraft.nbt.CompoundTag tag) {
        setHealth(getMaxHealth());
        return super.finalizeSpawn(nivel, dif, motivo, dados, tag);
    }

    // ------------------------------------------------------------------ sons

    @Override
    protected SoundEvent getAmbientSound() {
        return switch (especie()) {
            case LOBISOMEM, LOBO_SOMBRIO -> SoundEvents.WOLF_GROWL;
            case MORCEGO_VAMPIRO -> SoundEvents.BAT_AMBIENT;
            case ARANHA_CRIPTA, ESCORPIAO_GIGANTE, RAINHA_CRIPTA -> SoundEvents.SPIDER_AMBIENT;
            case ESPECTRO, BANSHEE, DAMA_MEIO_DIA, REI_ESPECTRO -> SoundEvents.VEX_AMBIENT;
            case HARPIA, GRIFO -> SoundEvents.PHANTOM_AMBIENT;
            case ELEMENTAL_FOGO -> SoundEvents.BLAZE_AMBIENT;
            case GOLEM_RUNAS, TROLL_PEDRA, CICLOPE, ELEMENTAL_GELO -> SoundEvents.RAVAGER_AMBIENT;
            case SERPE, BASILISCO, DRAGAO_ANCIAO -> SoundEvents.HOGLIN_AMBIENT;
            case AFOGADOR, SEREIA -> SoundEvents.DROWNED_AMBIENT;
            default -> especie().mortoVivo ? SoundEvents.ZOMBIE_AMBIENT : SoundEvents.PIGLIN_BRUTE_AMBIENT;
        };
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource f) { return especie().mortoVivo ? SoundEvents.ZOMBIE_HURT : SoundEvents.RAVAGER_HURT; }

    @Override
    protected SoundEvent getDeathSound() { return especie().mortoVivo ? SoundEvents.ZOMBIE_DEATH : SoundEvents.RAVAGER_DEATH; }

    @Override
    public float getVoicePitch() { return super.getVoicePitch() * Mth.clamp(1.4f - especie().altura * 0.15f, 0.6f, 1.4f); }

    // ------------------------------------------------------------------ animação (GeckoLib)

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar ctrl) {
        ctrl.add(new AnimationController<>(this, "corpo", 5, estado -> {
            Especie e = especie();
            String nome = (e.temVoo && !onGround() && !isInWater()) ? "ar" : "chao";
            int p = poder();
            if (p > 0 && e.poderes.indexOf(NOME_PODER[p].charAt(0)) >= 0) nome += "_" + NOME_PODER[p];
            return estado.setAndContinue(ANIMS.computeIfAbsent(e.id + "." + nome, k -> RawAnimation.begin().thenLoop("animation.sangueprata." + k)));
        }));
    }

    private static final java.util.Map<String, RawAnimation> ANIMS = new java.util.concurrent.ConcurrentHashMap<>();

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() { return cache; }

    public static List<Especie> todas() { return List.of(Especie.values()); }
}
