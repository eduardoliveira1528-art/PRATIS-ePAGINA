package com.sangueprata.criaturas;

/** Gerado por ferramentas/criaturas.py a partir do add-on Bedrock. Não edite à mão. */
public enum Especie {
    CARNICAL("carnical", 20, 4, 0.3f, 0.9f, 0.9f, 1.0f, Movimento.CHAO, Habilidade.NENHUMA, true, false, false, "", 0x8A8F7A, 0xFFDD55),
    AFOGADOR("afogador", 18, 4, 0.25f, 0.6f, 1.8f, 1.0f, Movimento.ANFIBIO, Habilidade.AFOGAR, true, false, false, "", 0x4F7D6A, 0xE8F7A0),
    DEVORADOR_TUMULOS("devorador_tumulos", 40, 6, 0.27f, 0.7f, 2.4f, 1.0f, Movimento.CHAO, Habilidade.VENENO, true, false, false, "", 0x6B5D6E, 0xFF6040),
    ESPECTRO("espectro", 24, 5, 0.28f, 0.6f, 2.0f, 1.0f, Movimento.VOO, Habilidade.MEDO, true, false, false, "", 0x3C4A63, 0x9FE0FF),
    DAMA_MEIO_DIA("dama_meio_dia", 30, 6, 0.3f, 0.6f, 2.0f, 1.0f, Movimento.VOO, Habilidade.FOGO, true, false, false, "", 0xE8DCC0, 0xFF3020),
    BANSHEE("banshee", 26, 4, 0.27f, 0.6f, 2.0f, 1.0f, Movimento.VOO, Habilidade.MEDO, true, false, false, "", 0xA6B5C4, 0xC0FFFF),
    LOBISOMEM("lobisomem", 50, 8, 0.32f, 0.8f, 2.5f, 1.0f, Movimento.CHAO, Habilidade.SANGRAR, false, false, false, "", 0x4A3D33, 0xFFCC00),
    HARPIA("harpia", 16, 3, 0.3f, 0.6f, 1.2f, 1.0f, Movimento.VOO, Habilidade.NENHUMA, false, false, true, "", 0x6A5643, 0xFFE08A),
    SEREIA("sereia", 20, 4, 0.29f, 0.6f, 1.8f, 1.0f, Movimento.ANFIBIO, Habilidade.AFOGAR, false, false, false, "", 0x3F7F8C, 0xFFF36B),
    ARANHA_CRIPTA("aranha_cripta", 22, 4, 0.3f, 1.3f, 0.9f, 1.0f, Movimento.CHAO, Habilidade.VENENO, false, false, false, "", 0x3B2F3F, 0xFF2020),
    ESCORPIAO_GIGANTE("escorpiao_gigante", 30, 5, 0.28f, 1.3f, 0.9f, 1.0f, Movimento.CHAO, Habilidade.VENENO, false, false, false, "", 0xB9864A, 0xFF4400),
    GOBLIN_TOCA("goblin_toca", 10, 3, 0.33f, 0.6f, 1.1f, 1.0f, Movimento.CHAO, Habilidade.NENHUMA, false, false, false, "", 0x7D8A4B, 0xFFD000),
    TROLL_PEDRA("troll_pedra", 80, 12, 0.24f, 1.4f, 3.0f, 1.0f, Movimento.CHAO, Habilidade.ESMAGAR, false, false, false, "", 0x7D7F86, 0xFFB000),
    CICLOPE("ciclope", 120, 15, 0.22f, 1.6f, 4.0f, 1.0f, Movimento.CHAO, Habilidade.ESMAGAR, false, false, false, "", 0xB58B6A, 0xFFE23A),
    GOLEM_RUNAS("golem_runas", 100, 12, 0.2f, 1.4f, 2.7f, 1.0f, Movimento.CHAO, Habilidade.ESMAGAR, false, false, false, "", 0x6A6D74, 0x4FE3FF),
    ELEMENTAL_FOGO("elemental_fogo", 40, 6, 0.26f, 0.7f, 2.0f, 1.0f, Movimento.CHAO, Habilidade.FOGO, false, false, false, "", 0xFF7A1A, 0xFFFFFF),
    ELEMENTAL_GELO("elemental_gelo", 70, 9, 0.22f, 1.1f, 2.5f, 1.0f, Movimento.CHAO, Habilidade.GELO, false, false, false, "", 0xA8DCF0, 0x2050FF),
    MORCEGO_VAMPIRO("morcego_vampiro", 14, 3, 0.3f, 0.7f, 0.7f, 1.0f, Movimento.VOO, Habilidade.DRENO, true, false, true, "", 0x3A2630, 0xFF2030),
    VAMPIRO("vampiro", 40, 7, 0.3f, 0.6f, 2.1f, 1.0f, Movimento.CHAO, Habilidade.DRENO, true, false, false, "", 0xD8D0D4, 0xFF1A1A),
    LOBO_SOMBRIO("lobo_sombrio", 18, 4, 0.34f, 0.8f, 0.9f, 1.0f, Movimento.CHAO, Habilidade.SANGRAR, false, false, false, "", 0x3A3D48, 0x7FD4FF),
    CAVALEIRO_GELIDO("cavaleiro_gelido", 45, 7, 0.3f, 0.7f, 2.3f, 1.25f, Movimento.CHAO, Habilidade.GELO, true, false, false, "", 0xB8C8DC, 0x9FE8FF),
    BASILISCO("basilisco", 55, 8, 0.25f, 1.2f, 1.0f, 1.0f, Movimento.CHAO, Habilidade.PETRIFICAR, false, false, false, "", 0x6E7A3A, 0xFF2A2A),
    GRIFO("grifo", 60, 9, 0.3f, 1.4f, 1.5f, 1.0f, Movimento.VOO, Habilidade.SANGRAR, false, false, true, "", 0xB08A52, 0xFFEF9A),
    SERPE("serpe", 70, 10, 0.3f, 1.4f, 1.4f, 1.0f, Movimento.VOO, Habilidade.VENENO, false, false, true, "", 0x5F6F2E, 0xFF5A1F),
    GUARDIAO_BOSQUE("guardiao_bosque", 300, 10, 0.26f, 1.0f, 3.6f, 1.6f, Movimento.CHAO, Habilidade.ESMAGAR, false, true, false, "rc", 0x5A4630, 0xB6FF4D),
    RAINHA_CRIPTA("rainha_cripta", 280, 11, 0.28f, 2.6f, 1.6f, 1.7f, Movimento.CHAO, Habilidade.VENENO, false, true, false, "rc", 0x2B1F33, 0xFF00FF),
    VAMPIRO_ANCESTRAL("vampiro_ancestral", 350, 12, 0.3f, 0.9f, 2.8f, 1.4f, Movimento.CHAO, Habilidade.DRENO, true, true, false, "rc", 0xB9A9B2, 0xFF0000),
    RENEGADO("renegado", 260, 11, 0.33f, 0.7f, 1.9f, 1.3f, Movimento.CHAO, Habilidade.SANGRAR, false, true, false, "rc", 0xC8A888, 0xFFCC33),
    REI_ESPECTRO("rei_espectro", 420, 14, 0.29f, 1.0f, 3.2f, 1.5f, Movimento.CHAO, Habilidade.MEDO, true, true, false, "rc", 0xD8E4F0, 0xBFF4FF),
    DRAGAO_ANCIAO("dragao_anciao", 500, 16, 0.3f, 3.0f, 2.6f, 2.4f, Movimento.VOO, Habilidade.FOGO, false, true, true, "sr", 0x7A1F1F, 0xFFD000);

    public enum Movimento { CHAO, VOO, ANFIBIO }
    public enum Habilidade { NENHUMA, VENENO, FOGO, GELO, DRENO, MEDO, ESMAGAR, SANGRAR, AFOGAR, PETRIFICAR }

    public final String id;
    public final double vida, dano;
    public final float velocidade, largura, altura, escala;
    public final Movimento movimento;
    public final Habilidade habilidade;
    public final boolean mortoVivo, chefe, temVoo;
    /** letras dos poderes animados: s = sopro, r = rugido, c = conjura */
    public final String poderes;
    public final int corOvo, corPinta;

    Especie(String id, double vida, double dano, float velocidade, float largura, float altura, float escala, Movimento movimento,
            Habilidade habilidade, boolean mortoVivo, boolean chefe, boolean temVoo, String poderes, int corOvo, int corPinta) {
        this.id = id; this.vida = vida; this.dano = dano; this.velocidade = velocidade; this.largura = largura; this.altura = altura;
        this.escala = escala; this.movimento = movimento; this.habilidade = habilidade; this.mortoVivo = mortoVivo; this.chefe = chefe;
        this.temVoo = temVoo; this.poderes = poderes; this.corOvo = corOvo; this.corPinta = corPinta;
    }
}
