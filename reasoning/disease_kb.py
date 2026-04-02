# reasoning/disease_kb.py — Durian KG v11
# =============================================================================
#  KNOWLEDGE BASE ĐẦY ĐỦ — 5 Bệnh Lá Sầu Riêng
#
#  Cấu trúc thuộc tính theo Từ điển thuộc tính (Bảng 3.4, 3.5 bài báo):
#
#  SPOT (7 thuộc tính):
#    center_structure: GreyishWhiteDot | ShotHole | BlackDot | Solid | RoughCenter
#    rim:              None | Brown | Yellow
#    pattern:          Circular | Oval | Irregular
#    position:         Tip | Margin | Center | Vein | Scattered
#    center_color:     None | GreyishWhite | Black | Orange
#    progression_margin: ChloroticHalo | WellDefined | Diffuse
#    color:            Rusty | GreyishWhite | DarkBrown | Orange | GrayishGreen | Yellow | None
#
#  PATCH (6 thuộc tính):
#    spread_pattern:   VShape | MarginalLeafScorch | Uncertain
#    rim:              Brown | None
#    dominant_color:   BurntBrown | GreyishWhite | YellowishBrown | CharcoalBlack | Yellow | DarkGreen
#    central_struct:   DryBrittle | WaterSoaked | ConcentricRings | Necrotic
#    surface_overlay:  Cottony | SootyMold | Clean | Blotch | FinePowder | BlackDots | Acervuli
#    progression_margin: Diffuse | WellDefined | ChloroticHalo | Indistinct | WaterSoaked
#
#  Nguồn:
#  [KB1] Tongsri et al. (2016) doi:10.11118/actaun201664010185
#  [KB2] CABI CPC (2023) Cephaleuros virescens doi:10.1079/cabicompendium.12222
#  [KB3] Thanh et al. (2025) doi:10.1016/j.dib.2025.111845
#  [KB7] Kaosol & Sanoamuang (2014) Chiang Mai J. Sci. 41(4):820-831
#  [KB8] CABI CPC (2023) Phytophthora palmivora doi:10.1079/cabicompendium.41022
#  [KB9] Jeffries et al. (1990) Plant Pathology 39(3) doi:10.1111/j.1365-3059
# =============================================================================

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class EvidenceRule:
    rule_id:       str
    description:   str
    attr_field:    str
    values:        List[str]        = field(default_factory=list)
    numeric_op:    Optional[str]    = None   # "gte" | "lte"
    numeric_val:   Optional[float]  = None
    weight:        float            = 0.0
    is_exclusive:  bool             = False
    penalizes:     List[str]        = field(default_factory=list)
    source:        str              = ""
    source_type:   str              = "peer_reviewed"
    disease_stage: str              = "any"  # "early"|"mid"|"late"|"any"


@dataclass
class WeatherProfile:
    humidity_threshold_pct:  float  # % RH tối thiểu
    rain_consecutive_days:   int    # Ngày mưa liên tiếp tối thiểu
    temp_min:                float  # °C
    temp_max:                float  # °C
    note:                    str    = ""


@dataclass
class TreatmentInfo:
    name:              str
    priority:          int
    active_ingredient: str   = ""
    trade_name:        str   = ""
    dosage_per_liter:  float = 0.0
    phi_days:          int   = 0
    treatment_type:    str   = "chemical"   # "chemical" | "cultural"
    description_txt:   str   = ""
    timing:            str   = ""


@dataclass
class DiseaseProfile:
    disease_id:           str
    class_label:          str
    name_vi:              str
    name_scientific:      str
    pathogen_type:        str   # "Fungus" | "Algae" | "Oomycete"
    pathogen_sci:         str
    lesion_types:         List[str]
    description_vi:       str
    primary_source:       str
    primary_source_doi:   str
    confidence_threshold: float = 0.25
    rules:                List[EvidenceRule]  = field(default_factory=list)
    treatments:           List[TreatmentInfo] = field(default_factory=list)
    weather_profile:      Optional[WeatherProfile] = None
    differential_vs:      Dict[str, str]     = field(default_factory=dict)


# ═══════════════════════════════════════════════════════════════════════════
DISEASE_KB: Dict[str, DiseaseProfile] = {}

# ─── 1. ĐỐM RONG — Algal Leaf Spot ─────────────────────────────────────────
DISEASE_KB["Algal"] = DiseaseProfile(
    disease_id="dis_001", class_label="Algal",
    name_vi="Đốm Rong", name_scientific="Algal Leaf Spot",
    pathogen_type="Algae",
    pathogen_sci="Cephaleuros virescens Kunze",
    lesion_types=["Spot"],
    description_vi=(
        "Đốm nhỏ màu vàng cam (Rusty) hoặc xanh xám (GrayishGreen), bề mặt "
        "nhô lên nhẹ, hình tròn hoặc oval. KHÔNG có tâm trắng hoặc pycnidium. "
        "Phân bổ rải đều toàn lá, thường ≥5 đốm/lá."
    ),
    primary_source="CABI – Cephaleuros virescens on Durio zibethinus",
    primary_source_doi="10.1079/cabicompendium.12222",
    rules=[
        EvidenceRule(
            rule_id="ALG_R1_COLOR_RUSTY",
            description="Màu rỉ sắt (Rusty) — sắc tố orange-red từ sporangiophores tảo",
            attr_field="color", values=["Rusty"],
            weight=0.28, is_exclusive=False,
            source="[KB2] CABI — 'orange-red to yellowish-orange sporangiophores'",
            disease_stage="mid",
        ),
        EvidenceRule(
            rule_id="ALG_R2_COLOR_GREEN",
            description="Màu xanh xám (GrayishGreen) — giai đoạn sớm tảo chưa sinh bào tử",
            attr_field="color", values=["GrayishGreen", "Yellow"],
            weight=0.15, is_exclusive=False,
            source="[KB2] CABI — 'young infections appear greenish-gray'",
            disease_stage="early",
        ),
        EvidenceRule(
            rule_id="ALG_R3_NO_WHITE_CENTER",
            description="Tâm đốm KHÔNG có cấu trúc trắng (RoughCenter/Solid) — tảo không tạo pycnidium",
            attr_field="center_structure", values=["RoughCenter", "Solid"],
            weight=0.22, is_exclusive=False,
            penalizes=["Phomopsis"],
            source="[KB2] CABI — C. virescens không tạo pycnidium (phân biệt Phomopsis)",
            disease_stage="any",
        ),
        EvidenceRule(
            rule_id="ALG_R4_COUNT_HIGH",
            description="Số lượng ≥5 đốm — tảo lan nhanh theo gió và nước mưa",
            attr_field="spot_count", numeric_op="gte", numeric_val=5,
            weight=0.12, is_exclusive=False,
            source="[KB2] CABI — 'numerous small spots scattered over leaf surface'",
            disease_stage="mid",
        ),
        EvidenceRule(
            rule_id="ALG_R5_SHAPE_CIRCULAR",
            description="Hình tròn hoặc oval — đặc trưng hình thái tảo ký sinh",
            attr_field="pattern", values=["Circular", "Oval"],
            weight=0.10, is_exclusive=False,
            source="[KB2] CABI — 'circular to oval, slightly raised'",
            disease_stage="any",
        ),
        EvidenceRule(
            rule_id="ALG_R6_DISTRIBUTED",
            description="Vị trí phân tán rải rác trên lá — không tập trung đầu/mép lá",
            attr_field="position",
            values=["Center", "Vein", "Margin", "Tip", "Scattered"],
            weight=0.08, is_exclusive=False,
            source="[KB2] CABI — 'scattered across entire leaf surface'",
            disease_stage="any",
        ),
        EvidenceRule(
            rule_id="ALG_R7_WELL_DEFINED",
            description="Viền đốm rõ ràng (WellDefined) — ranh giới tảo và mô lá rõ",
            attr_field="progression_margin", values=["WellDefined"],
            weight=0.05, is_exclusive=False,
            source="[KB2] CABI — 'distinct margins'",
            disease_stage="mid",
        ),
    ],
    treatments=[
        TreatmentInfo("Copper Oxychloride", 1, "Copper Oxychloride",   "Kocide 53.8DF",  2.5, 14, "chemical", "Phun đều hai mặt lá"),
        TreatmentInfo("Bordeaux mixture",   2, "Copper sulfate + lime","Boóc-đô 1%",     0.0,  0, "chemical", "Phun phòng định kỳ 2 tuần/lần"),
        TreatmentInfo("Tỉa cành thông thoáng", 3, "", "", 0, 0, "cultural", "Tăng thông gió, giảm ẩm độ tán lá"),
        TreatmentInfo("Bón phân cân đối",   4, "", "", 0, 0, "cultural", "Tránh thừa đạm kích thích tảo phát triển"),
    ],
    weather_profile=WeatherProfile(80, 3, 22, 30, "Tảo phát triển khi ẩm độ cao liên tục"),
    differential_vs={
        "Phomopsis": "Algal không có pycnidium trắng xám ở tâm đốm",
        "Colletotrichum": "Algal không có vòng đồng tâm ConcentricRings",
    },
)

# ─── 2. ĐỐM MẮT CUA — Phomopsis Leaf Spot ──────────────────────────────────
DISEASE_KB["Phomopsis"] = DiseaseProfile(
    disease_id="dis_002", class_label="Phomopsis",
    name_vi="Đốm Mắt Cua", name_scientific="Phomopsis Leaf Spot",
    pathogen_type="Fungus",
    pathogen_sci="Phomopsis durionis (Sacc.) Bubák",
    lesion_types=["Spot"],
    description_vi=(
        "Đốm nhỏ đến trung bình, tâm trắng xám do pycnidium hoại tử. "
        "Có thể có lỗ thủng (shot-hole) ở giữa. Viền vàng đặc trưng và "
        "halo chlorotic. Số lượng đốm thưa (≤5). Gần gân lá hoặc rải rác."
    ),
    primary_source="Tongsri et al. (2016) Acta Univ. Agric. Silvic. Mendel. Brun.",
    primary_source_doi="10.11118/actaun201664010185",
    rules=[
        EvidenceRule(
            rule_id="PHO_R1_WHITE_CENTER",
            description="Tâm đốm trắng xám (GreyishWhiteDot/ShotHole) — pycnidium hoại tử đặc trưng Phomopsis",
            attr_field="center_structure",
            values=["GreyishWhiteDot", "ShotHole"],
            weight=0.40, is_exclusive=True,
            penalizes=["Algal", "Blight", "Colletotrichum", "Rhizoctonia"],
            source="[KB1] Tongsri 2016 — pycnidium formation is pathognomonic for Phomopsis",
            disease_stage="mid",
        ),
        EvidenceRule(
            rule_id="PHO_R2_YELLOW_RIM",
            description="Viền vàng (Yellow) quanh đốm — phản ứng hypersensitivity của mô lá",
            attr_field="rim", values=["Yellow"],
            weight=0.25, is_exclusive=False,
            source="[KB1] Tongsri 2016 — 'yellow halo surrounds necrotic center'",
            disease_stage="mid",
        ),
        EvidenceRule(
            rule_id="PHO_R3_CHLOROTIC_HALO",
            description="Halo úa vàng (ChloroticHalo) — mất chlorophyll vùng quanh tổn thương",
            attr_field="progression_margin", values=["ChloroticHalo"],
            weight=0.12, is_exclusive=False,
            source="[KB1] Tongsri 2016 — chlorotic zone around lesion",
            disease_stage="any",
        ),
        EvidenceRule(
            rule_id="PHO_R4_COUNT_LOW",
            description="Số lượng ≤5 đốm — Phomopsis không tạo nhiều đốm dày đặc như Algal",
            attr_field="spot_count", numeric_op="lte", numeric_val=5,
            weight=0.10, is_exclusive=False,
            source="[KB1] Tongsri 2016 — 'few scattered lesions'",
            disease_stage="any",
        ),
        EvidenceRule(
            rule_id="PHO_R5_GREY_COLOR",
            description="Màu xám trắng (GreyishWhite) — necrosis mô lá do nấm Phomopsis",
            attr_field="color", values=["GreyishWhite"],
            weight=0.08, is_exclusive=False,
            source="[KB1] Tongsri 2016 — 'greyish-white necrotic lesion'",
            disease_stage="mid",
        ),
        EvidenceRule(
            rule_id="PHO_R6_OVAL_SHAPE",
            description="Hình oval/tròn — Phomopsis phát triển đối xứng dọc gân lá",
            attr_field="pattern", values=["Oval", "Circular"],
            weight=0.03, is_exclusive=False,
            source="[KB1] Tongsri 2016 — 'oval to circular spots'",
            disease_stage="any",
        ),
        EvidenceRule(
            rule_id="PHO_R7_POSITION",
            description="Vị trí gần gân lá hoặc giữa lá — đặc điểm phân bổ Phomopsis",
            attr_field="position", values=["Vein", "Center", "Margin"],
            weight=0.02, is_exclusive=False,
            source="[KB1] Tongsri 2016 — 'scattered, not confined to margins'",
            disease_stage="any",
        ),
    ],
    treatments=[
        TreatmentInfo("Topsin-M 70WP",  1, "Thiophanate-methyl", "Topsin",   1.0, 14, "chemical", "Phun khi mới phát hiện đốm"),
        TreatmentInfo("Mancozeb 80WP",  2, "Mancozeb",           "Dithane M45", 2.5, 14, "chemical", "Phun phòng định kỳ"),
        TreatmentInfo("Score 250EC",    3, "Difenoconazole",     "Score",     1.0, 14, "chemical", "Khi bệnh nặng, phun 2 lần cách 7 ngày"),
        TreatmentInfo("Thu gom lá rụng", 4, "", "", 0, 0, "cultural", "Giảm nguồn lây lan qua đất"),
    ],
    weather_profile=WeatherProfile(75, 5, 20, 28, "Mưa phùn kéo dài thúc đẩy P. durionis"),
    differential_vs={
        "Algal": "Phomopsis có pycnidium trắng xám (GreyishWhiteDot), Algal không có",
        "Colletotrichum": "Phomopsis là Spot nhỏ, Colletotrichum thường là Patch với ConcentricRings",
    },
)

# ─── 3. CHÁY LÁ PHYTOPHTHORA — Blight ──────────────────────────────────────
DISEASE_KB["Blight"] = DiseaseProfile(
    disease_id="dis_005", class_label="Blight",
    name_vi="Cháy Lá (Phytophthora)", name_scientific="Phytophthora Leaf Blight",
    pathogen_type="Oomycete",
    pathogen_sci="Phytophthora palmivora (Butler) Butler",
    lesion_types=["Patch"],
    description_vi=(
        "Mảng loang lổ lớn, ranh giới mờ nhạt. Lan vô hướng (Uncertain) "
        "từ mép hoặc chóp lá. Ban đầu nhũn ướt (WaterSoaked), sau khô thành "
        "màu xám nâu. KHÔNG có vòng đồng tâm. Giai đoạn muộn có thể có lớp "
        "phấn trắng mỏng (bào tử P. palmivora) khi ẩm độ cao."
    ),
    primary_source="CABI CPC (2023) Phytophthora palmivora",
    primary_source_doi="10.1079/cabicompendium.41022",
    rules=[
        EvidenceRule(
            rule_id="BLI_R1_UNCERTAIN_SPREAD",
            description="Lan vô hướng (Uncertain) — Phytophthora không lan theo gân lá rõ ràng",
            attr_field="spread_pattern", values=["Uncertain"],
            weight=0.35, is_exclusive=True,
            penalizes=["Colletotrichum", "Rhizoctonia"],
            source="[KB7] Kaosol 2014 — 'irregular spreading pattern, not along veins'; [KB3] Thanh 2025 — 97% Uncertain",
            disease_stage="any",
        ),
        EvidenceRule(
            rule_id="BLI_R2_WATERSOAK_MARGIN",
            description="Viền nhũn ướt/mờ nhạt (WaterSoaked/Indistinct) — Phytophthora tạo vùng nhũn",
            attr_field="progression_margin", values=["WaterSoaked", "Indistinct"],
            weight=0.22, is_exclusive=False,
            source="[KB7] Kaosol 2014 — 'water-soaked lesion margin'; [KB8] CABI",
            disease_stage="early",
        ),
        EvidenceRule(
            rule_id="BLI_R3_NO_CONCENTRIC",
            description="Tâm khô giòn (DryBrittle/Necrotic) — KHÔNG có vòng đồng tâm, phân biệt Colletotrichum",
            attr_field="central_struct", values=["DryBrittle", "Necrotic", "WaterSoaked"],
            weight=0.15, is_exclusive=False,
            penalizes=["Colletotrichum"],
            source="[KB7] Kaosol 2014 — 'no concentric rings, unlike anthracnose'",
            disease_stage="any",
        ),
        EvidenceRule(
            rule_id="BLI_R4_GREY_COLOR",
            description="Màu xám nâu (GreyishWhite/BurntBrown) — mô chết nhạt màu, không melanin nấm",
            attr_field="dominant_color", values=["GreyishWhite", "BurntBrown"],
            weight=0.12, is_exclusive=False,
            source="[KB7] Kaosol 2014; [KB8] CABI — 'greyish-brown necrotic lesion'",
            disease_stage="any",
        ),
        EvidenceRule(
            rule_id="BLI_R5_NO_MYCELIUM",
            description="Bề mặt sạch hoặc loang lổ (Clean/Blotch) — KHÔNG có sợi tơ Cottony như Rhizoctonia",
            attr_field="surface_overlay", values=["Blotch", "Clean"],
            weight=0.08, is_exclusive=False,
            penalizes=["Rhizoctonia"],
            source="[KB8] CABI — Phytophthora không tạo mycelium bề mặt",
            disease_stage="any",
        ),
        EvidenceRule(
            rule_id="BLI_R6_POWDER_LATE",
            description="Lớp phấn mỏng (FinePowder) — sporangia P. palmivora khi ẩm độ cao",
            attr_field="surface_overlay", values=["FinePowder"],
            weight=0.05, is_exclusive=False,
            source="[KB8] CABI — 'fine white sporangial layer under high humidity'",
            disease_stage="late",
        ),
        EvidenceRule(
            rule_id="BLI_R7_BLOTCH",
            description="Bề mặt loang lổ không đều (Blotch) — đặc trưng Phytophthora",
            attr_field="surface_overlay", values=["Blotch"],
            weight=0.02, is_exclusive=False,
            source="[KB7] Kaosol 2014",
            disease_stage="any",
        ),
        EvidenceRule(
            rule_id="BLI_R8_WELL_DEFINED_LATE",
            description="Viền rõ hơn ở giai đoạn muộn (WellDefined) — mô hoại tử ổn định",
            attr_field="progression_margin", values=["WellDefined"],
            weight=0.01, is_exclusive=False,
            source="[KB7] Kaosol 2014 — 'margin becomes defined as lesion matures'",
            disease_stage="late",
        ),
    ],
    treatments=[
        TreatmentInfo("Ridomil Gold MZ",  1, "Metalaxyl + Mancozeb",   "Ridomil", 2.5, 14, "chemical", "Phun đều 2 mặt lá, cả gốc nếu cần"),
        TreatmentInfo("Aliette 80WP",     2, "Fosetyl-Al",             "Aliette",  3.0, 10, "chemical", "Đặc trị Oomycete, hấp thu qua lá"),
        TreatmentInfo("Acrobat MZ",       3, "Dimethomorph + Mancozeb","Acrobat",  2.0,  7, "chemical", "Ngăn bào tử nảy mầm"),
        TreatmentInfo("Cắt lá bệnh",      4, "", "", 0, 0, "cultural", "Cắt ngay lá bệnh, bỏ túi kín không ủ phân"),
        TreatmentInfo("Thoát nước gốc",   5, "", "", 0, 0, "cultural", "Phytophthora bùng phát khi đất úng"),
    ],
    weather_profile=WeatherProfile(85, 2, 24, 30, "Sau mưa lớn, đất bão hòa — P. palmivora lây nhanh"),
    differential_vs={
        "Colletotrichum": "Blight lan Uncertain, không có ConcentricRings",
        "Rhizoctonia": "Blight không có sợi tơ Cottony trên bề mặt",
    },
)

# ─── 4. THÁN THƯ — Colletotrichum ───────────────────────────────────────────
DISEASE_KB["Colletotrichum"] = DiseaseProfile(
    disease_id="dis_003", class_label="Colletotrichum",
    name_vi="Thán Thư", name_scientific="Anthracnose",
    pathogen_type="Fungus",
    pathogen_sci="Colletotrichum gloeosporioides (Penz.) Penz. & Sacc.",
    lesion_types=["Patch", "Spot"],
    description_vi=(
        "Tổn thương dạng Patch lớn, thường bắt đầu từ chóp/mép lá (VShape hoặc "
        "MarginalLeafScorch). Đặc trưng cốt lõi: vòng đồng tâm ConcentricRings rõ "
        "rệt và các chấm bào tử đen (Acervuli). Màu nâu cháy hoặc đen. Viền vàng "
        "ngăn vùng bệnh và mô khỏe."
    ),
    primary_source="Jeffries et al. (1990) Plant Pathology 39(3)",
    primary_source_doi="10.1111/j.1365-3059.1990.tb02521.x",
    rules=[
        EvidenceRule(
            rule_id="COL_R1_CONCENTRIC",
            description="Vòng đồng tâm (ConcentricRings) — dấu ấn đặc trưng nhất của Colletotrichum (exclusive)",
            attr_field="central_struct", values=["ConcentricRings"],
            weight=0.40, is_exclusive=True,
            penalizes=["Blight", "Rhizoctonia"],
            source="[KB9] Jeffries 1990 — 'concentric zonation characteristic of Colletotrichum'; [KB3] Thanh 2025 — 88.3% COL",
            disease_stage="mid",
        ),
        EvidenceRule(
            rule_id="COL_R2_VSHAPE",
            description="Lan hình chữ V (VShape) — từ đầu lá xuống theo gân chính",
            attr_field="spread_pattern", values=["VShape"],
            weight=0.22, is_exclusive=False,
            penalizes=["Blight"],
            source="[KB2] CABI — 'V-shaped lesions starting from leaf tip'",
            disease_stage="any",
        ),
        EvidenceRule(
            rule_id="COL_R3_MARGINAL",
            description="Cháy bìa lá (MarginalLeafScorch) — Colletotrichum tấn công từ mép lá",
            attr_field="spread_pattern", values=["MarginalLeafScorch"],
            weight=0.10, is_exclusive=False,
            source="[KB3] Thanh 2025 — margin scorching pattern",
            disease_stage="any",
        ),
        EvidenceRule(
            rule_id="COL_R4_DARK_COLOR",
            description="Màu nâu cháy/đen than (BurntBrown/CharcoalBlack) — melanin do acervuli nấm",
            attr_field="dominant_color", values=["BurntBrown", "CharcoalBlack"],
            weight=0.12, is_exclusive=False,
            source="[KB9] Jeffries 1990 — 'dark brown to black lesion'",
            disease_stage="mid",
        ),
        EvidenceRule(
            rule_id="COL_R5_TIP_POSITION",
            description="Xuất hiện ở chóp/mép lá (Tip/Margin) — điểm xâm nhập của Colletotrichum",
            attr_field="position", values=["Tip", "Margin"],
            weight=0.08, is_exclusive=False,
            source="[KB3] Thanh 2025 — 'lesions typically start from leaf tips and margins'",
            disease_stage="early",
        ),
        EvidenceRule(
            rule_id="COL_R6_WELL_DEFINED",
            description="Viền rõ ràng (WellDefined) — ranh giới bệnh rõ ràng hơn Blight",
            attr_field="progression_margin", values=["WellDefined"],
            weight=0.05, is_exclusive=False,
            source="[KB9] Jeffries 1990 — 'well-defined margin'",
            disease_stage="any",
        ),
        EvidenceRule(
            rule_id="COL_R7_NO_COTTONY",
            description="Bề mặt sạch/loang (Clean/Blotch) — KHÔNG có sợi tơ Cottony",
            attr_field="surface_overlay", values=["Clean", "Blotch"],
            weight=0.02, is_exclusive=False,
            source="[KB9] Jeffries 1990",
            disease_stage="any",
        ),
        EvidenceRule(
            rule_id="COL_R8_ACERVULI",
            description="Chấm đen bào tử (BlackDots/Acervuli) — acervuli nấm Colletotrichum",
            attr_field="surface_overlay", values=["BlackDots", "Acervuli"],
            weight=0.01, is_exclusive=False,
            source="[KB9] Jeffries 1990 — 'black acervuli visible on lesion surface'",
            disease_stage="late",
        ),
        EvidenceRule(
            rule_id="COL_R9_SPOT_BLACKDOT",
            description="Tâm đốm đen (BlackDot) giai đoạn Spot sớm — acervulus đơn lẻ Colletotrichum",
            attr_field="center_structure", values=["BlackDot"],
            weight=0.18, is_exclusive=False,
            penalizes=["Algal"],
            source="[KB9] Jeffries 1990 — 'early single acervulus appears as black dot'; [KB3] Thanh 2025",
            disease_stage="early",
        ),
        EvidenceRule(
            rule_id="COL_R10_SPOT_DARKCOLOR",
            description="Màu nâu đậm (DarkBrown) — melanin Colletotrichum giai đoạn Spot",
            attr_field="color", values=["DarkBrown"],
            weight=0.12, is_exclusive=False,
            penalizes=["Algal"],
            source="[KB9] Jeffries 1990 — 'dark brown necrotic spot with black center'",
            disease_stage="early",
        ),
        EvidenceRule(
            rule_id="COL_R11_CENTER_BLACK",
            description="Tâm màu đen (center_color=Black) — melanin acervulus Colletotrichum",
            attr_field="center_color", values=["Black"],
            weight=0.10, is_exclusive=False,
            penalizes=["Algal", "Phomopsis"],
            source="[KB9] Jeffries 1990 — 'black center due to setae and conidia'",
            disease_stage="early",
        ),
    ],
    treatments=[
        TreatmentInfo("Score 250EC",     1, "Difenoconazole",   "Score",     1.0, 14, "chemical", "Phun khi xuất hiện triệu chứng đầu"),
        TreatmentInfo("Amistar 250SC",   2, "Azoxystrobin",     "Amistar",   1.0,  7, "chemical", "Kết hợp với Score để đề phòng kháng"),
        TreatmentInfo("Dithane M45",     3, "Mancozeb 80%",     "Dithane",   2.5, 14, "chemical", "Phun phòng sau mưa"),
        TreatmentInfo("Tỉa cành thông thoáng", 4, "", "", 0, 0, "cultural", "Giảm ẩm độ tán lá"),
        TreatmentInfo("Thu gom lá rụng", 5, "", "", 0, 0, "cultural", "Giảm nguồn lây từ đất"),
    ],
    weather_profile=WeatherProfile(85, 2, 25, 30, "Mưa + nhiệt cao = điều kiện lây nhiễm tối ưu"),
    differential_vs={
        "Blight": "Colletotrichum có ConcentricRings, Blight không có",
        "Rhizoctonia": "Colletotrichum không có sợi tơ Cottony",
    },
)

# ─── 5. CHÁY BÌA LÁ — Rhizoctonia Web Blight ───────────────────────────────
DISEASE_KB["Rhizoctonia"] = DiseaseProfile(
    disease_id="dis_004", class_label="Rhizoctonia",
    name_vi="Cháy Bìa Lá (Rhizoctonia)", name_scientific="Web Blight / Rhizoctonia",
    pathogen_type="Fungus",
    pathogen_sci="Rhizoctonia solani J.G. Kühn",
    lesion_types=["Patch"],
    description_vi=(
        "Mảng loang lổ, ranh giới không quy tắc. Ban đầu nhũn nước (WaterSoaked), "
        "sau khô thành màu nâu vàng/xám. Đặc trưng cốt lõi: sợi tơ nấm như mạng "
        "nhện trắng (Cottony) trên bề mặt lá — dấu hiệu độc quyền của Rhizoctonia. "
        "Thường xuất hiện ở lá già gần mặt đất."
    ),
    primary_source="CABI CPC (2023) Rhizoctonia solani on Durio zibethinus",
    primary_source_doi="10.1079/cabicompendium.12222",
    rules=[
        EvidenceRule(
            rule_id="RHI_R1_COTTONY",
            description="Sợi tơ nấm như mạng nhện trắng (Cottony) — exclusive signature của Rhizoctonia solani",
            attr_field="surface_overlay", values=["Cottony"],
            weight=0.45, is_exclusive=True,
            penalizes=["Blight", "Colletotrichum", "Algal", "Phomopsis"],
            source="[KB2] CABI — 'white cottony mycelium on lesion surface, exclusive to Rhizoctonia'",
            disease_stage="any",
        ),
        EvidenceRule(
            rule_id="RHI_R2_WATER_SOAKED",
            description="Tâm nhũn ướt (WaterSoaked) — Rhizoctonia gây tan chảy tế bào giai đoạn sớm",
            attr_field="central_struct", values=["WaterSoaked"],
            weight=0.20, is_exclusive=False,
            source="[KB2] CABI — 'water-soaked lesion, especially early stage'",
            disease_stage="early",
        ),
        EvidenceRule(
            rule_id="RHI_R3_VSHAPE",
            description="Lan hình chữ V hoặc cháy bìa lá (VShape/MarginalLeafScorch)",
            attr_field="spread_pattern", values=["VShape", "MarginalLeafScorch"],
            weight=0.12, is_exclusive=False,
            source="[KB3] Thanh 2025 — spreading from margin, V-shaped possible",
            disease_stage="any",
        ),
        EvidenceRule(
            rule_id="RHI_R4_COLOR",
            description="Màu xám trắng/nâu vàng (GreyishWhite/YellowishBrown) — mô hoại tử Rhizoctonia",
            attr_field="dominant_color", values=["GreyishWhite", "YellowishBrown"],
            weight=0.10, is_exclusive=False,
            source="[KB2] CABI — 'greyish-white to yellowish-brown necrosis'",
            disease_stage="mid",
        ),
        EvidenceRule(
            rule_id="RHI_R5_INDISTINCT_MARGIN",
            description="Viền mờ nhạt/nhũn ướt (Indistinct/WaterSoaked) — lan không rõ ranh giới",
            attr_field="progression_margin", values=["Indistinct", "WaterSoaked"],
            weight=0.08, is_exclusive=False,
            source="[KB2] CABI — 'irregular and indistinct margin'",
            disease_stage="early",
        ),
        EvidenceRule(
            rule_id="RHI_R6_NECROTIC_LATE",
            description="Tâm hoại tử khô (Necrotic/DryBrittle) — giai đoạn muộn mô đã chết hẳn",
            attr_field="central_struct", values=["Necrotic", "DryBrittle"],
            weight=0.04, is_exclusive=False,
            source="[KB2] CABI — 'necrotic center in mature lesion'",
            disease_stage="late",
        ),
        EvidenceRule(
            rule_id="RHI_R7_NO_CONCENTRIC",
            description="Không có vòng đồng tâm (WaterSoaked/DryBrittle) — phân biệt Colletotrichum",
            attr_field="central_struct", values=["WaterSoaked", "DryBrittle", "Necrotic"],
            weight=0.01, is_exclusive=False,
            penalizes=["Colletotrichum"],
            source="[KB2] CABI",
            disease_stage="any",
        ),
        EvidenceRule(
            rule_id="RHI_R8_CLUSTER",
            description="Phân bổ theo cụm lá già gần đất (MultiLeaf/ClusterPattern)",
            attr_field="position", values=["MultiLeaf", "ClusterPattern"],
            weight=0.01, is_exclusive=False,
            source="[KB2] CABI — 'lower leaves near ground more affected'",
            disease_stage="any",
        ),
    ],
    treatments=[
        TreatmentInfo("Anvil 5SC",       1, "Hexaconazole",   "Anvil",    2.0, 14, "chemical", "Phun 2 mặt lá, đặc biệt mặt dưới"),
        TreatmentInfo("Validacin 5L",    2, "Validamycin",    "Validacin", 2.0, 7,  "chemical", "Tác động tiếp xúc, phun ướt đều"),
        TreatmentInfo("Vệ sinh gốc cây", 3, "", "", 0, 0, "cultural", "Bỏ lá già tiếp xúc mặt đất"),
        TreatmentInfo("Tưới gốc hạn chế chiều tối", 4, "", "", 0, 0, "cultural", "Hạn chế ẩm độ ban đêm"),
    ],
    weather_profile=WeatherProfile(90, 2, 26, 32, "Đất ẩm cao + nóng → R. solani bùng phát"),
    differential_vs={
        "Blight": "Rhizoctonia có sợi tơ Cottony, Blight không có",
        "Colletotrichum": "Rhizoctonia không có ConcentricRings",
    },
)
