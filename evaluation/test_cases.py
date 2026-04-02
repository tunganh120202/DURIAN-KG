# evaluation/test_cases.py — Durian KG v11
# =============================================================================
#  35 TEST CASES khoa học đánh giá KG theo 5 nhóm:
#    [A] Positive (đủ đặc điểm) — 15 cases
#    [B] Exclusive rule trigger — 5 cases
#    [C] Weather boost — 5 cases
#    [D] Boundary / Edge cases — 5 cases
#    [X] Special / Conflict — 5 cases
#
#  Mỗi test case có:
#    - attrs đầy đủ theo Từ điển thuộc tính (Bảng 3.4, 3.5)
#    - expected_disease, expected_min_conf (ngưỡng pass)
#    - expected_exclusive: có kích hoạt exclusive rule không
#    - weather_context nếu cần
#    - notes: lý do bệnh học
# =============================================================================

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Optional


class TestCategory(str, Enum):
    POSITIVE  = "A_Positive"
    EXCLUSIVE = "B_Exclusive"
    WEATHER   = "C_Weather"
    BOUNDARY  = "D_Boundary"
    SPECIAL   = "X_Special"


@dataclass
class TestCase:
    case_id:            str
    name:               str
    category:           TestCategory
    lesion_type:        str
    attrs:              dict
    expected_disease:   str
    expected_min_conf:  float = 0.50
    expected_exclusive: bool  = False
    spot_count:         int   = 0
    weather_context:    Optional[dict] = None
    notes:              str   = ""


# ═══════════════════════════════════════════════════════════════════════════
# [A] POSITIVE — Đủ đặc điểm điển hình
# ═══════════════════════════════════════════════════════════════════════════

A_CASES = [

    # A01 — Phomopsis với đủ 6/7 thuộc tính đặc trưng
    TestCase("A01_PHO_FULL", "Phomopsis — đầy đủ đặc điểm (exclusive + hỗ trợ)",
        TestCategory.POSITIVE, "Spot",
        attrs={
            "center_structure":  "GreyishWhiteDot",   # PHO_R1 EXCLUSIVE
            "rim":               "Yellow",              # PHO_R2
            "progression_margin":"ChloroticHalo",       # PHO_R3
            "pattern":           "Oval",                # PHO_R6
            "color":             "GreyishWhite",        # PHO_R5
            "position":          "Vein",                # PHO_R7
            "center_color":      None,
        },
        spot_count=3,                                   # PHO_R4
        expected_disease="Phomopsis", expected_min_conf=0.90,
        expected_exclusive=True,
        notes="GreyishWhiteDot (pycnidium) → PHO_R1_WHITE_CENTER exclusive loại 4 bệnh",
    ),

    # A02 — Phomopsis với ShotHole
    TestCase("A02_PHO_SHOTHOLE", "Phomopsis — lỗ thủng ShotHole",
        TestCategory.POSITIVE, "Spot",
        attrs={
            "center_structure":  "ShotHole",           # PHO_R1 EXCLUSIVE
            "rim":               "Yellow",
            "progression_margin":"ChloroticHalo",
            "color":             "GreyishWhite",
            "pattern":           "Circular",
            "center_color":      None, "position": None,
        },
        spot_count=2,
        expected_disease="Phomopsis", expected_min_conf=0.90,
        expected_exclusive=True,
        notes="ShotHole cũng là dấu pycnidium Phomopsis (PHO_R1)",
    ),

    # A03 — Algal đủ đặc điểm
    TestCase("A03_ALG_FULL", "Algal — màu Rusty, tròn, phân tán",
        TestCategory.POSITIVE, "Spot",
        attrs={
            "color":             "Rusty",               # ALG_R1
            "center_structure":  "RoughCenter",         # ALG_R3
            "pattern":           "Circular",            # ALG_R5
            "position":          "Center",              # ALG_R6
            "progression_margin":"WellDefined",         # ALG_R7
            "rim":               None, "center_color": None,
        },
        spot_count=7,                                   # ALG_R4
        expected_disease="Algal", expected_min_conf=0.55,
        notes="Rusty + RoughCenter (không pycnidium) + ≥5 đốm → Algal",
    ),

    # A04 — Algal giai đoạn sớm GrayishGreen
    TestCase("A04_ALG_EARLY", "Algal — giai đoạn sớm GrayishGreen",
        TestCategory.POSITIVE, "Spot",
        attrs={
            "color":             "GrayishGreen",        # ALG_R2
            "center_structure":  "Solid",               # ALG_R3
            "pattern":           "Oval",                # ALG_R5
            "position":          "Margin",              # ALG_R6
            "progression_margin":"WellDefined",
            "rim": None, "center_color": None,
        },
        spot_count=6,
        expected_disease="Algal", expected_min_conf=0.50,
        notes="GrayishGreen giai đoạn sớm tảo chưa sinh bào tử",
    ),

    # A05 — Blight Uncertain + WaterSoaked
    TestCase("A05_BLI_FULL", "Blight — Uncertain spread + WaterSoaked margin (exclusive)",
        TestCategory.POSITIVE, "Patch",
        attrs={
            "spread_pattern":    "Uncertain",           # BLI_R1 EXCLUSIVE
            "progression_margin":"WaterSoaked",         # BLI_R2
            "central_struct":    "DryBrittle",          # BLI_R3
            "dominant_color":    "GreyishWhite",        # BLI_R4
            "surface_overlay":   "Blotch",              # BLI_R5 + R7
            "rim":               None,
        },
        expected_disease="Blight", expected_min_conf=0.85,
        expected_exclusive=True,
        notes="Uncertain spread → BLI_R1 exclusive loại Colletotrichum và Rhizoctonia",
    ),

    # A06 — Blight giai đoạn muộn FinePowder
    TestCase("A06_BLI_LATE", "Blight — giai đoạn muộn có FinePowder",
        TestCategory.POSITIVE, "Patch",
        attrs={
            "spread_pattern":    "Uncertain",
            "central_struct":    "Necrotic",
            "dominant_color":    "BurntBrown",
            "surface_overlay":   "FinePowder",          # BLI_R6
            "progression_margin":"WellDefined",         # BLI_R8
            "rim":               None,
        },
        expected_disease="Blight", expected_min_conf=0.80,
        expected_exclusive=True,
        notes="FinePowder = sporangia P. palmivora khi ẩm độ cao",
    ),

    # A07 — Colletotrichum với ConcentricRings
    TestCase("A07_COL_FULL", "Colletotrichum — ConcentricRings (exclusive) + VShape",
        TestCategory.POSITIVE, "Patch",
        attrs={
            "spread_pattern":    "VShape",              # COL_R2
            "central_struct":    "ConcentricRings",     # COL_R1 EXCLUSIVE
            "dominant_color":    "BurntBrown",          # COL_R4
            "surface_overlay":   "Blotch",              # COL_R7
            "progression_margin":"WellDefined",         # COL_R6
            "rim":               None,
        },
        expected_disease="Colletotrichum", expected_min_conf=0.85,
        expected_exclusive=True,
        notes="ConcentricRings → COL_R1 exclusive loại Blight và Rhizoctonia",
    ),

    # A08 — Colletotrichum với MarginalLeafScorch
    TestCase("A08_COL_MARGINAL", "Colletotrichum — MarginalLeafScorch + CharcoalBlack",
        TestCategory.POSITIVE, "Patch",
        attrs={
            "spread_pattern":    "MarginalLeafScorch",  # COL_R3
            "central_struct":    "ConcentricRings",     # COL_R1 EXCLUSIVE
            "dominant_color":    "CharcoalBlack",       # COL_R4
            "surface_overlay":   "Acervuli",            # COL_R8
            "progression_margin":"WellDefined",
            "rim":               "Brown",
        },
        expected_disease="Colletotrichum", expected_min_conf=0.85,
        expected_exclusive=True,
        notes="Acervuli = chấm đen bào tử nấm Colletotrichum",
    ),

    # A09 — Rhizoctonia Cottony (strongest exclusive)
    TestCase("A09_RHI_FULL", "Rhizoctonia — Cottony (exclusive nhất) + WaterSoaked",
        TestCategory.POSITIVE, "Patch",
        attrs={
            "surface_overlay":   "Cottony",             # RHI_R1 EXCLUSIVE
            "central_struct":    "WaterSoaked",         # RHI_R2
            "spread_pattern":    "VShape",              # RHI_R3
            "dominant_color":    "YellowishBrown",      # RHI_R4
            "progression_margin":"Indistinct",          # RHI_R5
            "rim":               None,
        },
        expected_disease="Rhizoctonia", expected_min_conf=0.90,
        expected_exclusive=True,
        notes="Cottony → RHI_R1 exclusive loại tất cả 4 bệnh còn lại",
    ),

    # A10 — Rhizoctonia giai đoạn muộn
    TestCase("A10_RHI_LATE", "Rhizoctonia — giai đoạn muộn Necrotic",
        TestCategory.POSITIVE, "Patch",
        attrs={
            "surface_overlay":   "Cottony",             # RHI_R1 EXCLUSIVE
            "central_struct":    "Necrotic",            # RHI_R6
            "dominant_color":    "GreyishWhite",        # RHI_R4
            "spread_pattern":    "MarginalLeafScorch",  # RHI_R3
            "progression_margin":"WaterSoaked",
            "rim":               None,
        },
        expected_disease="Rhizoctonia", expected_min_conf=0.90,
        expected_exclusive=True,
        notes="Cottony vẫn exclusive dù là giai đoạn muộn",
    ),

    # A11 — Phomopsis spot count high (ambiguous)
    TestCase("A11_PHO_MEDCONF", "Phomopsis — spot count cao hơn chuẩn",
        TestCategory.POSITIVE, "Spot",
        attrs={
            "center_structure":  "GreyishWhiteDot",
            "rim":               "Yellow",
            "progression_margin":"ChloroticHalo",
            "pattern":           "Circular",
            "color":             "GreyishWhite",
            "center_color":      None, "position": None,
        },
        spot_count=8,                                   # PHO_R4 MISS (>5)
        expected_disease="Phomopsis", expected_min_conf=0.80,
        expected_exclusive=True,
        notes="Spot count >5 nhưng exclusive GreyishWhiteDot vẫn đủ mạnh",
    ),

    # A12 — Algal phân bố Tip
    TestCase("A12_ALG_TIP", "Algal — xuất hiện ở chóp lá Tip",
        TestCategory.POSITIVE, "Spot",
        attrs={
            "color":             "Rusty",
            "center_structure":  "Solid",
            "pattern":           "Circular",
            "position":          "Tip",
            "progression_margin":"WellDefined",
            "rim": None, "center_color": None,
        },
        spot_count=5,
        expected_disease="Algal", expected_min_conf=0.50,
        notes="Algal ở Tip — ít phổ biến hơn nhưng vẫn xảy ra",
    ),

    # A13 — Blight GreyishWhite + DryBrittle (không Uncertain)
    TestCase("A13_BLI_NOEXCL", "Blight — không có Uncertain (dựa FC thuần)",
        TestCategory.POSITIVE, "Patch",
        attrs={
            "spread_pattern":    None,                  # BLI_R1 N/A
            "central_struct":    "DryBrittle",          # BLI_R3
            "dominant_color":    "GreyishWhite",        # BLI_R4
            "surface_overlay":   "Blotch",              # BLI_R5+R7
            "progression_margin":"WaterSoaked",         # BLI_R2
            "rim":               None,
        },
        expected_disease="Blight", expected_min_conf=0.40,
        expected_exclusive=False,
        notes="Không có exclusive rule, kết quả dựa thuần FC",
    ),

    # A14 — Colletotrichum Spot (small lesion)
    TestCase("A14_COL_SPOT", "Colletotrichum — dạng Spot nhỏ ban đầu",
        TestCategory.POSITIVE, "Spot",
        attrs={
            "center_structure":  "BlackDot",
            "rim":               "Brown",
            "pattern":           "Circular",
            "position":          "Tip",
            "progression_margin":"WellDefined",
            "color":             "DarkBrown",
            "center_color":      "Black",
        },
        spot_count=3,
        expected_disease="Colletotrichum", expected_min_conf=0.40,
        notes="Colletotrichum giai đoạn đầu dạng Spot nhỏ ở chóp lá",
    ),

    # A15 — Rhizoctonia WaterSoaked margin
    TestCase("A15_RHI_WSOAK", "Rhizoctonia — WaterSoaked margin (giai đoạn sớm)",
        TestCategory.POSITIVE, "Patch",
        attrs={
            "surface_overlay":   "Cottony",
            "central_struct":    "WaterSoaked",
            "spread_pattern":    "MarginalLeafScorch",
            "dominant_color":    "GreyishWhite",
            "progression_margin":"WaterSoaked",
            "rim":               "Brown",
        },
        expected_disease="Rhizoctonia", expected_min_conf=0.85,
        expected_exclusive=True,
        notes="WaterSoaked cả margin lẫn central_struct giai đoạn sớm",
    ),
]

# ═══════════════════════════════════════════════════════════════════════════
# [B] EXCLUSIVE — Kiểm tra các exclusive rule cốt lõi
# ═══════════════════════════════════════════════════════════════════════════

B_CASES = [

    TestCase("B01_EXCL_PHO", "Exclusive: PHO_R1 loại 4 bệnh ngay lập tức",
        TestCategory.EXCLUSIVE, "Spot",
        attrs={
            "center_structure":  "GreyishWhiteDot",
            "rim": None, "pattern": None, "position": None,
            "center_color": None, "color": None, "progression_margin": None,
        },
        expected_disease="Phomopsis", expected_min_conf=0.99,
        expected_exclusive=True,
        notes="Chỉ có 1 thuộc tính nhưng exclusive đủ mạnh để kết luận",
    ),

    TestCase("B02_EXCL_COL", "Exclusive: COL_R1 ConcentricRings loại Blight+Rhizoctonia",
        TestCategory.EXCLUSIVE, "Patch",
        attrs={
            "central_struct":    "ConcentricRings",
            "spread_pattern": None, "dominant_color": None,
            "surface_overlay": None, "progression_margin": None, "rim": None,
        },
        expected_disease="Colletotrichum", expected_min_conf=0.99,
        expected_exclusive=True,
        notes="ConcentricRings alone loại Blight và Rhizoctonia",
    ),

    TestCase("B03_EXCL_RHI", "Exclusive: RHI_R1 Cottony loại 4 bệnh",
        TestCategory.EXCLUSIVE, "Patch",
        attrs={
            "surface_overlay":   "Cottony",
            "central_struct": None, "spread_pattern": None,
            "dominant_color": None, "progression_margin": None, "rim": None,
        },
        expected_disease="Rhizoctonia", expected_min_conf=0.99,
        expected_exclusive=True,
        notes="Cottony mycelium → strongest exclusive của toàn hệ thống",
    ),

    TestCase("B04_EXCL_BLI", "Exclusive: BLI_R1 Uncertain loại COL+RHI",
        TestCategory.EXCLUSIVE, "Patch",
        attrs={
            "spread_pattern":    "Uncertain",
            "central_struct": None, "dominant_color": None,
            "surface_overlay": None, "progression_margin": None, "rim": None,
        },
        expected_disease="Blight", expected_min_conf=0.99,
        expected_exclusive=True,
        notes="Uncertain spread → loại ngay Colletotrichum và Rhizoctonia",
    ),

    TestCase("B05_EXCL_PHO_SHOTHOLE", "Exclusive: PHO_R1 ShotHole variant",
        TestCategory.EXCLUSIVE, "Spot",
        attrs={
            "center_structure":  "ShotHole",
            "rim": "Yellow", "pattern": "Oval",
            "center_color": None, "color": "GreyishWhite",
            "position": "Center", "progression_margin": "ChloroticHalo",
        },
        spot_count=1,
        expected_disease="Phomopsis", expected_min_conf=0.95,
        expected_exclusive=True,
        notes="ShotHole (lỗ thủng) = biến thể pycnidium Phomopsis giai đoạn muộn",
    ),
]

# ═══════════════════════════════════════════════════════════════════════════
# [C] WEATHER — Kiểm tra WeatherRiskProfile (Disease Triangle)
# ═══════════════════════════════════════════════════════════════════════════

C_CASES = [

    TestCase("C01_WX_BLI", "Weather boost Blight: humidity=88%, rain=4d",
        TestCategory.WEATHER, "Patch",
        attrs={
            "spread_pattern":    "Uncertain",
            "central_struct":    "DryBrittle",
            "dominant_color":    "GreyishWhite",
            "surface_overlay":   "Blotch",
            "progression_margin":"WaterSoaked",
            "rim":               None,
        },
        weather_context={"humidity": 88, "rain_days": 4, "temperature": 28},
        expected_disease="Blight", expected_min_conf=0.90,
        expected_exclusive=True,
        notes="Humidity 88% ≥ 85% + rain 4d ≥ 2d → Blight weather boost +0.15",
    ),

    TestCase("C02_WX_RHI", "Weather boost Rhizoctonia: humidity=92%, rain=3d",
        TestCategory.WEATHER, "Patch",
        attrs={
            "surface_overlay":   "Cottony",
            "central_struct":    "WaterSoaked",
            "dominant_color":    "YellowishBrown",
            "spread_pattern":    "MarginalLeafScorch",
            "progression_margin":"Indistinct",
            "rim":               None,
        },
        weather_context={"humidity": 92, "rain_days": 3, "temperature": 30},
        expected_disease="Rhizoctonia", expected_min_conf=0.90,
        expected_exclusive=True,
        notes="Humidity 92% ≥ 90% + rain 3d ≥ 2d → Rhizoctonia boost",
    ),

    TestCase("C03_WX_COL", "Weather boost Colletotrichum: humidity=87%, rain=2d",
        TestCategory.WEATHER, "Patch",
        attrs={
            "central_struct":    "ConcentricRings",
            "spread_pattern":    "VShape",
            "dominant_color":    "BurntBrown",
            "surface_overlay":   "Blotch",
            "progression_margin":"WellDefined",
            "rim":               None,
        },
        weather_context={"humidity": 87, "rain_days": 2, "temperature": 27},
        expected_disease="Colletotrichum", expected_min_conf=0.90,
        expected_exclusive=True,
        notes="Humidity 87% ≥ 85% + rain 2d ≥ 2d → COL boost",
    ),

    TestCase("C04_WX_BELOW_THRESH", "Weather không đủ ngưỡng — không boost",
        TestCategory.WEATHER, "Patch",
        attrs={
            "spread_pattern":    "Uncertain",
            "central_struct":    "DryBrittle",
            "dominant_color":    "GreyishWhite",
            "surface_overlay":   "Blotch",
            "progression_margin":"WaterSoaked",
            "rim":               None,
        },
        weather_context={"humidity": 70, "rain_days": 1, "temperature": 25},
        expected_disease="Blight", expected_min_conf=0.80,
        expected_exclusive=True,
        notes="Humidity 70% < 85% → không đủ ngưỡng, không boost nhưng exclusive vẫn đủ",
    ),

    TestCase("C05_WX_ALG", "Weather boost Algal: humidity=82%, rain=3d",
        TestCategory.WEATHER, "Spot",
        attrs={
            "color":             "Rusty",
            "center_structure":  "RoughCenter",
            "pattern":           "Circular",
            "position":          "Center",
            "progression_margin":"WellDefined",
            "rim": None, "center_color": None,
        },
        spot_count=6,
        weather_context={"humidity": 82, "rain_days": 3, "temperature": 26},
        expected_disease="Algal", expected_min_conf=0.55,
        notes="Humidity 82% ≥ 80% + rain 3d ≥ 3d → Algal boost",
    ),
]

# ═══════════════════════════════════════════════════════════════════════════
# [D] BOUNDARY — Edge cases kiểm tra tính robust
# ═══════════════════════════════════════════════════════════════════════════

D_CASES = [

    TestCase("D01_EMPTY_ATTRS", "Empty attrs — insufficient evidence",
        TestCategory.BOUNDARY, "Patch",
        attrs={"spread_pattern": None, "rim": None, "dominant_color": None,
               "central_struct": None, "surface_overlay": None, "progression_margin": None},
        expected_disease="Unknown", expected_min_conf=0.0,
        notes="Không có thuộc tính nào — phải trả Unknown/insufficient",
    ),

    TestCase("D02_PARTIAL_ATTRS", "Partial attrs — chỉ 2 thuộc tính",
        TestCategory.BOUNDARY, "Patch",
        attrs={"dominant_color": "GreyishWhite", "central_struct": "DryBrittle",
               "spread_pattern": None, "surface_overlay": None,
               "progression_margin": None, "rim": None},
        expected_disease="Blight", expected_min_conf=0.30,
        notes="Chỉ 2 thuộc tính khớp BLI — kết quả có thể không chắc chắn",
    ),

    TestCase("D03_SPOT_NO_DISEASE", "Spot với thuộc tính Algal nhưng count thấp",
        TestCategory.BOUNDARY, "Spot",
        attrs={
            "color":             "Rusty",
            "center_structure":  "RoughCenter",
            "pattern":           "Circular",
            "position":          "Center",
            "progression_margin":"WellDefined",
            "rim": None, "center_color": None,
        },
        spot_count=1,                                   # ALG_R4 MISS (count<5)
        expected_disease="Algal", expected_min_conf=0.40,
        notes="Count <5 → ALG_R4 miss, ev_confidence giảm nhưng vẫn Algal",
    ),

    TestCase("D04_WRONG_LESION_TYPE", "Colletotrichum attrs nhưng lesion=Spot",
        TestCategory.BOUNDARY, "Spot",
        attrs={
            "color":             "DarkBrown",
            "center_structure":  "BlackDot",
            "rim":               "Brown",
            "pattern":           "Circular",
            "position":          "Tip",
            "progression_margin":"WellDefined",
            "center_color":      "Black",
        },
        spot_count=2,
        expected_disease="Colletotrichum", expected_min_conf=0.30,
        notes="Colletotrichum Spot nhỏ giai đoạn sớm — KG hỗ trợ Spot và Patch",
    ),

    TestCase("D05_DOMINANT_NON_EXCL", "Blight không exclusive, FC thuần",
        TestCategory.BOUNDARY, "Patch",
        attrs={
            "dominant_color":    "GreyishWhite",
            "central_struct":    "DryBrittle",
            "surface_overlay":   "Clean",
            "progression_margin":"WaterSoaked",
            "spread_pattern":    None, "rim": None,
        },
        expected_disease="Blight", expected_min_conf=0.35,
        expected_exclusive=False,
        notes="Không có Uncertain → kết quả FC thuần, confidence thấp hơn",
    ),
]

# ═══════════════════════════════════════════════════════════════════════════
# [X] SPECIAL — Healthy, unknown, stress test
# ═══════════════════════════════════════════════════════════════════════════

X_CASES = [

    TestCase("X01_HEALTHY_SPOT", "Healthy leaf — Spot nhưng thuộc tính không khớp gì",
        TestCategory.SPECIAL, "Spot",
        attrs={
            "color":             None,
            "center_structure":  None,
            "rim":               None,
            "pattern":           None,
            "position":          None,
            "progression_margin":None,
            "center_color":      None,
        },
        spot_count=0,
        expected_disease="Unknown", expected_min_conf=0.0,
        notes="Không thuộc tính nào → insufficient evidence",
    ),

    TestCase("X02_MIXED_BLI_COL", "Mixed: Uncertain (BLI) + ConcentricRings (COL) cùng lúc",
        TestCategory.SPECIAL, "Patch",
        attrs={
            "spread_pattern":    "Uncertain",            # BLI_R1 exclusive
            "central_struct":    "ConcentricRings",      # COL_R1 exclusive
            "dominant_color":    "BurntBrown",
            "surface_overlay":   "Blotch",
            "progression_margin":"WellDefined",
            "rim":               None,
        },
        expected_disease="Blight",  # Uncertain fires first (higher weight 0.35 vs 0.40)
        expected_min_conf=0.30,
        notes="2 exclusive mâu thuẫn — hệ thống phải xử lý conflict",
    ),

    TestCase("X03_UNKNOWN_VALUE", "Giá trị không nằm trong từ điển",
        TestCategory.SPECIAL, "Patch",
        attrs={
            "spread_pattern":    "Uncertain",
            "central_struct":    "UNKNOWN_VALUE",        # Không trong KB
            "dominant_color":    "GreyishWhite",
            "surface_overlay":   "Blotch",
            "progression_margin":"WaterSoaked",
            "rim":               None,
        },
        expected_disease="Blight", expected_min_conf=0.50,
        notes="Giá trị không biết phải bị bỏ qua (NA), không crash",
    ),

    TestCase("X04_HIGH_DSI", "Blight nặng — DSI=65%",
        TestCategory.SPECIAL, "Patch",
        attrs={
            "spread_pattern":    "Uncertain",
            "central_struct":    "DryBrittle",
            "dominant_color":    "GreyishWhite",
            "surface_overlay":   "Blotch",
            "progression_margin":"WaterSoaked",
            "rim":               None,
        },
        expected_disease="Blight", expected_min_conf=0.85,
        expected_exclusive=True,
        notes="DSI=65% → Rất nặng — phác đồ ưu tiên cao",
    ),

    TestCase("X05_RHI_ONLY_COTTONY", "Rhizoctonia — chỉ có 1 thuộc tính Cottony",
        TestCategory.SPECIAL, "Patch",
        attrs={
            "surface_overlay":   "Cottony",
            "central_struct":    None,
            "spread_pattern":    None,
            "dominant_color":    None,
            "progression_margin":None,
            "rim":               None,
        },
        expected_disease="Rhizoctonia", expected_min_conf=0.99,
        expected_exclusive=True,
        notes="Cottony là exclusive mạnh nhất — 1 thuộc tính đủ kết luận",
    ),
]

# ─── Tổng hợp ───────────────────────────────────────────────────────────────

ALL_TEST_CASES = A_CASES + B_CASES + C_CASES + D_CASES + X_CASES

assert len(ALL_TEST_CASES) == 35, f"Expected 35 test cases, got {len(ALL_TEST_CASES)}"
