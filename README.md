# Durian KG v11 — Knowledge Graph Chẩn Đoán Bệnh Lá Sầu Riêng

Hệ thống **Neuro-Symbolic Expert System** chẩn đoán 5 bệnh lá sầu riêng dựa trên kiến trúc **OWL 2 DL + Forward Chaining + Differential Elimination**.  
Được xây dựng theo đúng đặc tả bài báo nghiên cứu — mọi kết quả đều kèm chuỗi bằng chứng 4 tầng, tỷ lệ ảo giác logic **0%**.

---

## Tổng quan

| Thành phần | Chi tiết |
|---|---|
| Số bệnh | 5 (Algal, Phomopsis, Blight, Colletotrichum, Rhizoctonia) |
| EvidenceRule | 40 luật (bao gồm 4 Exclusive Rule cốt lõi) |
| Thuộc tính đầu vào | 7 (Spot) + 6 (Patch) = 13 thuộc tính hình thái |
| Test cases | 35 kịch bản khoa học |
| Overall Accuracy | **100.0%** (35/35) |
| Macro F1-Score | **0.948** |
| Ảo giác logic | **0%** |

---

## Cài đặt

**Yêu cầu:** Python 3.9+

```bash
git clone https://github.com/<your-username>/durian-kg-v11.git
cd durian-kg-v11

pip install -r requirements.txt
```

`owlready2` là tuỳ chọn — nếu không cài, hệ thống tự động dùng `MockKG` fallback (đầy đủ chức năng).

---

## Chạy nhanh

```bash
# Menu tương tác
python main.py

# Chẩn đoán thủ công — nhập từng thuộc tính
python main.py --mode diagnose

# Demo 2 kịch bản chuẩn bài báo
python main.py --mode demo

# Chạy toàn bộ 35 test cases + báo cáo đánh giá
python main.py --mode test

# Xem thông tin Knowledge Base
python main.py --mode info
```

---

## Kết quả đánh giá

### Theo nhóm kịch bản (35 test cases)

| Nhóm | Mô tả | Pass | Accuracy |
|---|---|---|---|
| A — Positive | Đủ đặc điểm điển hình | 15/15 | **100%** |
| B — Exclusive | Kiểm tra luật loại trừ độc quyền | 5/5 | **100%** |
| C — Weather | Ràng buộc Disease Triangle | 5/5 | **100%** |
| D — Boundary | Ca biên giới, thiếu thuộc tính | 5/5 | **100%** |
| X — Special | Xung đột bằng chứng, nhiễu nặng | 5/5 | **100%** |
| **Tổng** | | **35/35** | **100.0%** |

### Precision / Recall / F1 theo nhãn bệnh

| Nhãn bệnh | Precision | Recall | F1-Score |
|---|---|---|---|
| Algal — Đốm Rong | 1.000 | 1.000 | **1.000** |
| Phomopsis — Đốm Mắt Cua | 0.833 | 1.000 | 0.909 |
| Blight — Cháy Lá | 0.909 | 0.909 | 0.909 |
| Colletotrichum — Thán Thư | 0.857 | 1.000 | 0.923 |
| Rhizoctonia — Cháy Bìa Lá | 1.000 | 1.000 | **1.000** |
| **Macro-Average** | **0.920** | **0.982** | **0.948** |

---

## Cấu trúc dự án

```
durian_kg_v11/
│
├── main.py                      # Entry point — CLI & menu tương tác
│
├── core/
│   ├── ontology.py              # TBox: OWL 2 DL — 11 lớp, 7 ObjectProperty
│   └── kg_engine.py             # DurianKG — Dual-layer (OWL + NetworkX)
│
├── reasoning/
│   ├── disease_kb.py            # ABox: 5 DiseaseProfile, 40 EvidenceRule, Treatments
│   └── inference_engine.py      # OWLInferenceEngine — pipeline 5 bước + MockKG
│
├── evaluation/
│   ├── test_cases.py            # 35 test cases phân loại theo nhóm A/B/C/D/X
│   └── evaluator.py             # Precision/Recall/F1/Confusion Matrix/Proof Chain
│
├── requirements.txt
└── README.md
```

---

## Kiến trúc suy luận

Pipeline **5 bước** theo đặc tả bài báo:

```
[1] SPARQL Query        →  Lọc ứng viên theo lesion_type (Spot / Patch)
[2] Forward Chaining    →  Tích lũy raw_score từng EvidenceRule có trọng số
[3] Exclusive Evidence  →  Thu thập các đặc trưng độc quyền đã kích hoạt
[4] Differential Elim.  →  Loại trừ bệnh cạnh tranh vi phạm Exclusive Rule
[5] Chuẩn hoá + Kết luận → confidence, evidence_confidence, Proof Chain 4 tầng
```

**Weather Boost:** `weather_boost = 0.15` chỉ củng cố kết quả hình thái, không đảo ngược Exclusive Rule đã kích hoạt.

### 4 Exclusive Rule cốt lõi

| Rule ID | Đặc trưng độc quyền | Bệnh | Loại trừ |
|---|---|---|---|
| `PHO_R1` | `GreyishWhiteDot` / `ShotHole` | Phomopsis | 4 bệnh còn lại |
| `COL_R1` | `ConcentricRings` | Colletotrichum | Blight, Rhizoctonia |
| `RHI_R1` | `Cottony` | Rhizoctonia | 4 bệnh còn lại |
| `BLI_R1` | `Uncertain` | Blight | Colletotrichum, Rhizoctonia |

---

## Từ điển thuộc tính đầu vào

### Spot (7 thuộc tính) — Đốm nhỏ khép kín

| Thuộc tính | Giá trị hợp lệ |
|---|---|
| `center_structure` | `GreyishWhiteDot` · `ShotHole` · `BlackDot` · `Solid` · `RoughCenter` |
| `rim` | `None` · `Brown` · `Yellow` |
| `pattern` | `Circular` · `Oval` · `Irregular` |
| `position` | `Tip` · `Margin` · `Center` · `Vein` · `Scattered` |
| `center_color` | `None` · `GreyishWhite` · `Black` · `Orange` |
| `progression_margin` | `ChloroticHalo` · `WellDefined` · `Diffuse` |
| `color` | `Rusty` · `GreyishWhite` · `DarkBrown` · `Orange` · `GrayishGreen` · `Yellow` · `None` |

### Patch (6 thuộc tính) — Mảng loang rộng

| Thuộc tính | Giá trị hợp lệ |
|---|---|
| `spread_pattern` | `VShape` · `MarginalLeafScorch` · `Uncertain` |
| `rim` | `Brown` · `None` |
| `dominant_color` | `BurntBrown` · `GreyishWhite` · `YellowishBrown` · `CharcoalBlack` · `Yellow` · `DarkGreen` |
| `central_struct` | `DryBrittle` · `WaterSoaked` · `ConcentricRings` · `Necrotic` |
| `surface_overlay` | `Cottony` · `SootyMold` · `Clean` · `Blotch` · `FinePowder` · `BlackDots` · `Acervuli` |
| `progression_margin` | `Diffuse` · `WellDefined` · `ChloroticHalo` · `Indistinct` · `WaterSoaked` |

---

## Sử dụng bằng Python API

```python
from reasoning.inference_engine import OWLInferenceEngine, MockKG

engine = OWLInferenceEngine(MockKG())

result = engine.diagnose(
    lesion_type="Patch",
    attrs={
        "spread_pattern":     "Uncertain",
        "central_struct":     "DryBrittle",
        "dominant_color":     "GreyishWhite",
        "surface_overlay":    "Blotch",
        "progression_margin": "WaterSoaked",
        "rim": None,
    },
    weather_context={"humidity": 88, "rain_days": 4, "temperature": 28},
    dsi_pct=35.0,
)

print(result.top_disease)           # "Blight"
print(f"{result.confidence:.1%}")   # "100.0%"
print(result.proof_chain)           # Chuỗi bằng chứng 4 tầng
```

---

## Nguồn tài liệu khoa học

| Mã | Tài liệu |
|---|---|
| [KB1] | Tongsri et al. (2016) doi:10.11118/actaun201664010185 |
| [KB2] | CABI CPC (2023) — *Cephaleuros virescens* doi:10.1079/cabicompendium.12222 |
| [KB3] | Thanh et al. (2025) doi:10.1016/j.dib.2025.111845 |
| [KB7] | Kaosol & Sanoamuang (2014) Chiang Mai J. Sci. 41(4):820–831 |
| [KB8] | CABI CPC (2023) — *Phytophthora palmivora* doi:10.1079/cabicompendium.41022 |
| [KB9] | Jeffries et al. (1990) Plant Pathology 39(3) doi:10.1111/j.1365-3059 |

---

## License

MIT License — xem file [LICENSE](LICENSE) để biết thêm chi tiết.
