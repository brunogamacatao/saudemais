"""
Constantes globais: paleta de cores, fontes e dados de seed
(dados de seed são usados apenas na primeira execução para popular o banco).
"""

# ── Paleta ────────────────────────────────────────────────────────────────────

BG       = "#0f1117"
BG2      = "#1a1d27"
BG3      = "#22263a"
ACCENT   = "#4f8ef7"
ACCENT2  = "#7eb8f7"
SUCCESS  = "#34d399"
DANGER   = "#f87171"
TEXT     = "#e8eaf6"
TEXT_DIM = "#8892b0"
BORDER   = "#2d3154"
HOVER    = "#1e2d4a"
FLASH    = "#1a3a2a"
MATCH    = "#3a3320"
SELECTED = "#1e3a5f"

# ── Fontes ────────────────────────────────────────────────────────────────────

FONT_TITLE = ("Georgia",  11, "bold")
FONT_HEAD  = ("Consolas",  8, "bold")
FONT_BODY  = ("Consolas", 10)
FONT_CODE  = ("Consolas", 10, "bold")
FONT_SMALL = ("Consolas",  9)
FONT_BTN   = ("Georgia",  10, "bold")

# ── Dados de seed ─────────────────────────────────────────────────────────────

EXAMES_INICIAIS: dict[str, list[tuple[str, str]]] = {
    "Rotina Lab": [
        ("40304361", "Hemograma"),
        ("40302040", "Glicemia de Jejum"),
        ("40302733", "Hemoglobina Glicada"),
        ("40403173", "Tipagem Sanguínea"),
    ],
    "Coagulograma": [
        ("40304612", "TS"), ("40304582", "TC"),
        ("40304590", "TP"), ("40304639", "TTPA"),
    ],
    "Colesterol": [
        ("40301605", "CT"),  ("40301591", "LDL"),
        ("40301583", "HDL"), ("40302695", "VLDL"),
        ("40302547", "TG"),
    ],
    "Ur / Creat": [("40302580", "Ureia"), ("40301630", "Creatinina")],
    "Eletrólitos": [
        ("40302423", "Na"), ("40302318", "Ka"), ("40301559", "Cl"),
        ("40301400", "Ca"), ("40301419", "Ca+"),
    ],
    "Vitaminas / Minerais": [
        ("40302830", "Vit D"),    ("40316572", "Vit B12"),
        ("40301842", "Fe"),       ("40316270", "Ferritina"),
    ],
    "Urina": [
        ("40311210", "EAS"), ("40310213", "Urocultura"),
        ("40311171", "Microalbuminúria"),
    ],
    "Hepático": [
        ("40302504", "TGO"), ("40403858", "TGP"), ("40301885", "FA"),
        ("40301990", "GGT"), ("40301397", "BTF"), ("40301281", "Amilase"),
        ("40302199", "Lipase"),
    ],
    "TSH / T4": [
        ("40316521", "TSH"), ("40316491", "T4"), ("40316157", "Anti TPO"),
    ],
    "PSA": [("40316130", "PSA Livre"), ("40316149", "PSA Total")],
    "LH / FSH": [
        ("40316335", "LH"),        ("40316289", "FSH"),
        ("40316246", "Estradiol"), ("40316408", "Progesterona"),
        ("40316416", "Prolactina"),
    ],
    "Fezes": [("40303110", "Parasitológico"), ("40303136", "Sangue Oculto")],
    "Cardio / Imagem": [
        ("40101037", "Ergométrico"), ("40101010", "ECG"), ("20102038", "MAPA 24h"),
    ],
    "Testosterona": [
        ("40316513", "Testosterona Total"), ("40316505", "Testosterona Livre"),
    ],
    "ISTs": [
        ("40306992", "Anti-HBs"), ("40307018", "HBsAg"),
        ("40307026", "Anti-HCV"), ("40307760", "VDRL"),
        ("40307174", "HIV 1 e 2"),
    ],
    "Ultrassonografia": [
        ("40901122", "Abd Total"),
        ("40901220", "Articulação"),
        ("40901190", "Pele e Subcutâneo"),
        ("40901211", "Superficial (Tendão/Músculo)"),
        ("40901203", "Órgãos Superficiais (Tireoide)"),
        ("40901300", "Transvaginal"),
        ("40901114", "Mama Bilateral"),
    ],
    "Raio-X": [
        ("40802019", "Coluna Cervical"),    ("40802035", "Coluna Torácica"),
        ("40802051", "Coluna Lombo-Sacra"), ("40805026", "Tórax PA e Perfil"),
    ],
    "Preventivos": [("40808033", "Mamografia"), ("40601137", "Papanicolau")],
}

DECLARACOES_INICIAIS: list[tuple[str, str]] = [
    (
        "Boa Saúde Física e Mental",
        "DECLARAÇÃO DE BOA SAÚDE FÍSICA E MENTAL\n\n\n"
        "Declaro, para os devidos fins, que às $HORA do dia $DIA, atendi $NOME, CPF $CPF. "
        "Na ocasião, apresentava bom estado geral, bem orientado no tempo e espaço. "
        "De acordo com as informações colhidas, não apresenta comorbidades descompensadas "
        "nem enfermidades infecto-contagiosas. Desse modo, declaro que está apto(a) à prática "
        "de atividades físicas, frequentar academias, clubes e piscinas."
    ),
]
