package com.sangueprata;

import java.util.List;
import java.util.function.Supplier;

import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeModifier.Operation;
import net.minecraft.world.entity.ai.attributes.Attributes;

/** As classes e as raças: textos do menu, atributos, poderes e cooldowns. */
public final class Origens {
    private Origens() {}

    /** Um ajuste de atributo (aplicado enquanto o jogador tiver a classe ou a raça). */
    public record Ajuste(Supplier<Attribute> atributo, double valor, Operation op) {}

    static Ajuste vida(double v) { return new Ajuste(() -> Attributes.MAX_HEALTH, v, Operation.ADDITION); }
    static Ajuste armadura(double v) { return new Ajuste(() -> Attributes.ARMOR, v, Operation.ADDITION); }
    static Ajuste dano(double v) { return new Ajuste(() -> Attributes.ATTACK_DAMAGE, v, Operation.ADDITION); }
    static Ajuste velocidade(double v) { return new Ajuste(() -> Attributes.MOVEMENT_SPEED, v, Operation.MULTIPLY_BASE); }
    static Ajuste ritmo(double v) { return new Ajuste(() -> Attributes.ATTACK_SPEED, v, Operation.MULTIPLY_BASE); }
    static Ajuste sorte(double v) { return new Ajuste(() -> Attributes.LUCK, v, Operation.ADDITION); }

    /** O que aparece no quadro do menu. */
    public interface Quadro {
        String nome();
        String descricao();
        int cor();
        String icone();
        List<String> vantagens();
        List<String> desvantagens();
        String poder();
        String poderDescricao();
        String coroas();
        List<Ajuste> ajustes();
        int recarga(); // segundos
        int ordinal();
    }

    public enum Classe implements Quadro {
        BRUXO("Bruxo", "Caçador de monstros treinado em sinais e lâminas.", 0xFF8FA3BF, "sangueprata:lamina_cacadora",
                List.of("+25% de dano contra monstros", "+10% de velocidade"),
                List.of("-2 corações de vida"),
                "Sinal de Repulsão", "Empurra e fere todos os inimigos à sua volta.",
                "5 coroas por monstro abatido", 10, List.of(velocidade(0.10), vida(-4))),
        CAVALEIRO("Cavaleiro", "Guerreiro de armadura e juramento, escudo do reino.", 0xFFC9A54A, "sangueprata:montante_do_juramento",
                List.of("+4 de armadura", "+2 corações de vida"),
                List.of("-10% de velocidade"),
                "Brado do Juramento", "Resistência e força para você e os aliados perto.",
                "3 por monstro, 12 por saqueador abatido", 30, List.of(armadura(4), vida(4), velocidade(-0.10))),
        PLEBEU("Plebeu", "Gente do povo: trabalha a terra e a mina e sabe se virar.", 0xFF8C6B3E, "sangueprata:foice_do_campones",
                List.of("+1 de sorte", "Mutirão deixa o trabalho muito mais rápido"),
                List.of("-1 de dano corpo a corpo"),
                "Mutirão", "Pressa II e velocidade por 30 segundos.",
                "1 por minério e 1 por colheita madura", 60, List.of(sorte(1), dano(-1))),
        MAGO("Aprendiz de Mago", "Estudante da Torre: fogo arcano na ponta do cajado.", 0xFF8E5BD6, "sangueprata:cajado_arcano",
                List.of("Usa o Cajado Arcano", "+50% de dano com fogo arcano"),
                List.of("-3 corações de vida"),
                "Rajada Arcana", "Lança três bolas de fogo em leque.",
                "4 por monstro abatido com magia", 6, List.of(vida(-6))),
        MONGE("Monge", "Corpo e mente em equilíbrio: rápido, leve e sereno.", 0xFFE0A55A, "sangueprata:bastao_sereno",
                List.of("+15% de velocidade", "+15% de ritmo de ataque", "Cai de 3 blocos a mais sem se ferir"),
                List.of("-3 de armadura"),
                "Palma Serena", "Regeneração II e deixa os inimigos perto lentos e fracos.",
                "1 a cada 30 s meditando (agachado e parado)", 20, List.of(velocidade(0.15), ritmo(0.15), armadura(-3))),
        BRUTO("Bruto", "Força bruta e fúria: quanto pior a briga, melhor.", 0xFFB5432F, "sangueprata:machado_brutal",
                List.of("+3 de dano", "+2 corações de vida"),
                List.of("-20% de ritmo de ataque", "Não consegue usar cajados"),
                "Fúria", "Força II e velocidade por 12 s; depois, fome.",
                "3 por qualquer criatura abatida", 40, List.of(dano(3), vida(4), ritmo(-0.20)));

        private final String nome, descricao, icone, poder, poderDescricao, coroas;
        private final int cor, recarga;
        private final List<String> vantagens, desvantagens;
        private final List<Ajuste> ajustes;

        Classe(String nome, String descricao, int cor, String icone, List<String> vantagens, List<String> desvantagens,
               String poder, String poderDescricao, String coroas, int recarga, List<Ajuste> ajustes) {
            this.nome = nome; this.descricao = descricao; this.cor = cor; this.icone = icone;
            this.vantagens = vantagens; this.desvantagens = desvantagens; this.poder = poder;
            this.poderDescricao = poderDescricao; this.coroas = coroas; this.recarga = recarga; this.ajustes = ajustes;
        }

        public String nome() { return nome; }
        public String descricao() { return descricao; }
        public int cor() { return cor; }
        public String icone() { return icone; }
        public List<String> vantagens() { return vantagens; }
        public List<String> desvantagens() { return desvantagens; }
        public String poder() { return poder; }
        public String poderDescricao() { return poderDescricao; }
        public String coroas() { return coroas; }
        public List<Ajuste> ajustes() { return ajustes; }
        public int recarga() { return recarga; }

        public static Classe de(int i) { return i >= 0 && i < values().length ? values()[i] : null; }
    }

    public enum Raca implements Quadro {
        HUMANO("Humano", "Adaptável e ambicioso: faz fortuna onde passa.", 0xFFD9B38C, "minecraft:gold_ingot",
                List.of("+25% de coroas ganhas", "+1 de sorte"),
                List.of("Sem visão no escuro nem resistências especiais"),
                "Determinação", "Resistência e absorção por 15 segundos.", 90, List.of(sorte(1))),
        ELFO("Elfo da Bruma", "Povo antigo das florestas enevoadas, ágil e certeiro.", 0xFF7FC98A, "minecraft:bow",
                List.of("Visão noturna", "+15% de velocidade", "+30% de dano com flechas"),
                List.of("-2 corações de vida", "-1 de dano corpo a corpo"),
                "Passo da Bruma", "Fica invisível e veloz por 8 segundos.", 45, List.of(velocidade(0.15), vida(-4), dano(-1))),
        ANAO("Anão das Forjas", "Robusto filho das montanhas, mestre da picareta.", 0xFFA67C52, "minecraft:iron_pickaxe",
                List.of("+3 de armadura", "+2 corações de vida", "Pressa I (minera mais rápido)", "+1 coroa por minério"),
                List.of("-15% de velocidade"),
                "Pele de Pedra", "Resistência III por 6 s, mas fica lento.", 40, List.of(armadura(3), vida(4), velocidade(-0.15))),
        DRACONICO("Dracônico", "Sangue de dragão nas veias: escamas, fogo e asas curtas.", 0xFFD9542B, "sangueprata:garra_draconica",
                List.of("Imune a fogo e lava", "+2 de dano", "Plana ao se agachar no ar"),
                List.of("Na água fica lento e fraco", "-2 de armadura"),
                "Sopro de Fogo", "Cospe um leque de cinco bolas de fogo.", 15, List.of(dano(2), armadura(-2))),
        NOTURNO("Filho da Noite", "Criatura da penumbra que vive do sangue dos inimigos.", 0xFF8A1F2E, "minecraft:redstone",
                List.of("À noite: força e velocidade", "Cura 10% do dano que causa"),
                List.of("Sob o sol: fraco e lento", "-2 corações de vida"),
                "Sede", "Drena a vida do inimigo mais perto.", 20, List.of(vida(-4)));

        private final String nome, descricao, icone, poder, poderDescricao;
        private final int cor, recarga;
        private final List<String> vantagens, desvantagens;
        private final List<Ajuste> ajustes;

        Raca(String nome, String descricao, int cor, String icone, List<String> vantagens, List<String> desvantagens,
             String poder, String poderDescricao, int recarga, List<Ajuste> ajustes) {
            this.nome = nome; this.descricao = descricao; this.cor = cor; this.icone = icone;
            this.vantagens = vantagens; this.desvantagens = desvantagens; this.poder = poder;
            this.poderDescricao = poderDescricao; this.recarga = recarga; this.ajustes = ajustes;
        }

        public String nome() { return nome; }
        public String descricao() { return descricao; }
        public int cor() { return cor; }
        public String icone() { return icone; }
        public List<String> vantagens() { return vantagens; }
        public List<String> desvantagens() { return desvantagens; }
        public String poder() { return poder; }
        public String poderDescricao() { return poderDescricao; }
        public String coroas() { return this == HUMANO ? "+25% em tudo que ganhar" : this == ANAO ? "+1 por minério" : "—"; }
        public List<Ajuste> ajustes() { return ajustes; }
        public int recarga() { return recarga; }

        public static Raca de(int i) { return i >= 0 && i < values().length ? values()[i] : null; }
    }
}
