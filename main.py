#!/usr/bin/env python3
# main.py — Durian KG v11 — CLI Entry Point
# =============================================================================
#  Chạy:
#    python main.py                     → menu tương tác
#    python main.py --mode test         → chạy 35 test cases + evaluation
#    python main.py --mode diagnose     → nhập thuộc tính thủ công → suy luận
#    python main.py --mode demo         → 2 kịch bản demo chuẩn bài báo
#    python main.py --mode graph        → export NetworkX graph JSON
# =============================================================================

import sys, os, argparse

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from reasoning.inference_engine import OWLInferenceEngine, MockKG, DiagnosisResult
from reasoning.disease_kb import DISEASE_KB

# ── Colors ────────────────────────────────────────────────────────────────
R="\033[91m";G="\033[92m";Y="\033[93m";B="\033[94m"
M="\033[95m";C="\033[96m";W="\033[97m";DIM="\033[2m";BLD="\033[1m";RST="\033[0m"

# ── Attribute dictionaries from paper (Tables 3.4, 3.5) ───────────────────
SPOT_ATTRS = {
    "center_structure":   ["GreyishWhiteDot", "ShotHole", "BlackDot", "Solid", "RoughCenter"],
    "rim":                ["None", "Brown", "Yellow"],
    "pattern":            ["Circular", "Oval", "Irregular"],
    "position":           ["Tip", "Margin", "Center", "Vein", "Scattered"],
    "center_color":       ["None", "GreyishWhite", "Black", "Orange"],
    "progression_margin": ["ChloroticHalo", "WellDefined", "Diffuse"],
    "color":              ["Rusty", "GreyishWhite", "DarkBrown", "Orange", "GrayishGreen", "Yellow", "None"],
}

PATCH_ATTRS = {
    "spread_pattern":     ["VShape", "MarginalLeafScorch", "Uncertain"],
    "rim":                ["Brown", "None"],
    "dominant_color":     ["BurntBrown", "GreyishWhite", "YellowishBrown", "CharcoalBlack", "Yellow", "DarkGreen"],
    "central_struct":     ["DryBrittle", "WaterSoaked", "ConcentricRings", "Necrotic"],
    "surface_overlay":    ["Cottony", "SootyMold", "Clean", "Blotch", "FinePowder", "BlackDots", "Acervuli"],
    "progression_margin": ["Diffuse", "WellDefined", "ChloroticHalo", "Indistinct", "WaterSoaked"],
}


def init_engine():
    """Khởi tạo engine — thử OWL trước, fallback MockKG."""
    try:
        from core.kg_engine import DurianKG
        kg = DurianKG()
        return OWLInferenceEngine(kg)
    except Exception:
        print(f"  {DIM}(owlready2/networkx không khả dụng — dùng MockKG){RST}")
        return OWLInferenceEngine(MockKG())


def print_result(result: DiagnosisResult):
    """In kết quả suy luận đầy đủ + Proof Chain 4 tầng."""
    print(f"\n{BLD}{Y}{'█'*70}{RST}")

    if result.insufficient_evidence:
        print(f"  {R}⚠  INSUFFICIENT EVIDENCE — ev_confidence < 25%{RST}")
        print(f"  Hãy cung cấp thêm thuộc tính quan sát.")
        print(f"{BLD}{Y}{'█'*70}{RST}\n")
        return

    # Header kết quả
    conf_bar = G + "█" * int(result.confidence * 32) + \
               DIM + "░" * (32 - int(result.confidence * 32)) + RST
    print(f"\n  {BLD}Bệnh chẩn đoán : {R}{result.top_disease}{RST} — {W}{result.top_name_vi}{RST}")
    print(f"  {BLD}confidence     : {G}{result.confidence*100:.1f}%{RST}  [{conf_bar}{BLD}]{RST}")
    print(f"  {BLD}ev_confidence  : {G}{result.evidence_confidence*100:.1f}%{RST}")
    print(f"  {BLD}Lesion type    : {B}{result.lesion_type}{RST}")
    if result.dsi_pct > 0:
        print(f"  {BLD}DSI            : {M}{result.dsi_pct:.1f}%  →  {result.severity}{RST}")
    if result.weather_applied:
        print(f"  {BLD}Weather boost  : {M}+0.15 ✓ {result.weather_note}{RST}")

    # Proof Chain 4 tầng
    print(f"\n  {BLD}{'─'*66}{RST}")
    for layer in result.proof_chain:
        icons = {1:"👁 ",2:"⚡",3:"🔗",4:"🎯"}
        colors = {1:C, 2:G, 3:Y, 4:R}
        col = colors.get(layer.layer_num, W)
        print(f"\n  {BLD}{col}[T{layer.layer_num}] {layer.layer_name}{RST}")
        for line in layer.content:
            print(f"    {line}")

    # Candidates comparison
    active = [c for c in result.all_candidates if not c.eliminated]
    if len(active) > 1:
        print(f"\n  {BLD}▷ So sánh ứng viên (ev_confidence):{RST}")
        for c in result.all_candidates[:5]:
            n = int(c.evidence_confidence * 22)
            bar = G + "█" * n + DIM + "░" * (22 - n) + RST
            top_tag = f" {Y}← TOP{RST}" if c is active[0] else ""
            elim_tag = f" {R}[LOẠI]{RST}" if c.eliminated else ""
            print(f"    {c.disease_label:<22} [{bar}] "
                  f"{G if not c.eliminated else DIM}{c.evidence_confidence*100:5.1f}%{RST}"
                  f"{top_tag}{elim_tag}")

    # Exclusive evidence
    if result.exclusive_evidences:
        print(f"\n  {BLD}▷ Exclusive Evidence kích hoạt:{RST}")
        for ev in result.exclusive_evidences:
            print(f"    {Y}⭐ {ev.rule_id:<32}{RST} ({ev.observed_val}) "
                  f"→ loại: {R}{', '.join(ev.eliminates)}{RST}")

    # Phác đồ điều trị
    if result.treatments:
        print(f"\n  {BLD}▷ Phác đồ điều trị:{RST}")
        for t in result.treatments[:5]:
            ttype = f"[{t.treatment_type}]" if t.treatment_type else ""
            ai = f"AI={B}{t.active_ingredient}{RST}" if t.active_ingredient else ""
            dose = f"dose={t.dosage_per_liter}g/L" if t.dosage_per_liter else ""
            phi = f"PHI={t.phi_days}d" if t.phi_days else ""
            parts = [p for p in [ai, dose, phi] if p]
            print(f"    {Y}💊 {t.name:<28}{RST}{ttype} {' '.join(parts)}")
            if t.description_txt:
                print(f"       {DIM}{t.description_txt}{RST}")

    print(f"\n{BLD}{Y}{'█'*70}{RST}\n")


def interactive_diagnose(engine: OWLInferenceEngine):
    """Giao diện nhập thuộc tính tương tác."""
    print(f"\n{BLD}{G}{'═'*70}{RST}")
    print(f"{BLD}{G}  CHẨN ĐOÁN TƯƠNG TÁC — Durian KG v10{RST}")
    print(f"{BLD}{G}{'═'*70}{RST}")

    # Chọn lesion type
    print(f"\n  Loại tổn thương:")
    print(f"  1. {B}Spot{RST}  — đốm nhỏ, biên giới khép kín (Algal, Phomopsis)")
    print(f"  2. {B}Patch{RST} — mảng lớn, lan rộng (Blight, Colletotrichum, Rhizoctonia)")

    choice = input("\n  Chọn [1/2] (mặc định Patch): ").strip()
    lesion_type = "Spot" if choice == "1" else "Patch"
    attr_dict = SPOT_ATTRS if lesion_type == "Spot" else PATCH_ATTRS

    print(f"\n  {BLD}Nhập thuộc tính cho {B}{lesion_type}{RST} "
          f"(Enter để bỏ qua):\n")

    attrs = {}
    spot_count = 0

    for attr, values in attr_dict.items():
        # Hiển thị options
        opts = "  |  ".join(f"{i+1}.{v}" for i, v in enumerate(values))
        user = input(f"  {C}{attr:<25}{RST} [{opts}]\n  → ").strip()

        if not user:
            attrs[attr] = None
            continue

        # Parse input — số hoặc tên
        if user.isdigit():
            idx = int(user) - 1
            val = values[idx] if 0 <= idx < len(values) else None
        else:
            # Tìm kiếm không phân biệt hoa/thường
            val = next((v for v in values if v.lower() == user.lower()), None)
            if val is None:
                val = next((v for v in values if user.lower() in v.lower()), None)

        attrs[attr] = None if (val is None or val == "None") else val
        print(f"    → {G}{attrs[attr]}{RST}" if attrs[attr] else f"    → {DIM}(bỏ qua){RST}")

    # Spot count
    if lesion_type == "Spot":
        sc = input(f"\n  {C}spot_count{RST} (số đốm, Enter=0): ").strip()
        spot_count = int(sc) if sc.isdigit() else 0

    # Weather
    use_wx = input(f"\n  Nhập dữ liệu thời tiết? [y/N]: ").strip().lower()
    weather_context = None
    if use_wx == "y":
        h = input("    humidity (% RH, VD: 88): ").strip()
        r = input("    rain_days (ngày mưa, VD: 3): ").strip()
        t = input("    temperature (°C, VD: 28): ").strip()
        weather_context = {
            "humidity":    float(h) if h else 70,
            "rain_days":   int(r)   if r else 0,
            "temperature": float(t) if t else 25,
        }

    # DSI
    dsi_str = input(f"\n  DSI (% diện tích bệnh, Enter=0): ").strip()
    dsi = float(dsi_str) if dsi_str.replace(".","").isdigit() else 0.0

    print(f"\n  {DIM}[Đang suy luận...]  {RST}")
    result = engine.diagnose(
        lesion_type=lesion_type, attrs=attrs,
        spot_count=spot_count, weather_context=weather_context,
        dsi_pct=dsi, image_id=0, file_name="interactive.jpg",
    )
    print_result(result)


def run_demo(engine: OWLInferenceEngine):
    """2 kịch bản demo chuẩn bài báo."""
    demos = [
        {
            "name": "KC-01: Patch — Phytophthora palmivora (Blight, mùa mưa)",
            "lesion_type": "Patch",
            "attrs": {
                "spread_pattern":    "Uncertain",
                "central_struct":    "DryBrittle",
                "dominant_color":    "GreyishWhite",
                "surface_overlay":   "Blotch",
                "progression_margin":"WaterSoaked",
                "rim":               None,
            },
            "weather_context": {"humidity": 88, "rain_days": 4, "temperature": 28},
            "dsi_pct": 48.0,
        },
        {
            "name": "KC-02: Spot — Phomopsis durionis (exclusive pycnidium)",
            "lesion_type": "Spot",
            "attrs": {
                "color":             "GreyishWhite",
                "center_structure":  "GreyishWhiteDot",
                "rim":               "Yellow",
                "progression_margin":"ChloroticHalo",
                "pattern":           "Oval",
                "position":          "Vein",
                "center_color":      None,
            },
            "spot_count": 3,
            "weather_context": None,
            "dsi_pct": 12.0,
        },
    ]

    for demo in demos:
        print(f"\n{BLD}{M}  ► {demo['name']}{RST}")
        result = engine.diagnose(
            lesion_type=demo["lesion_type"],
            attrs=demo["attrs"],
            spot_count=demo.get("spot_count", 0),
            weather_context=demo.get("weather_context"),
            dsi_pct=demo.get("dsi_pct", 0.0),
            image_id=0, file_name=f"demo.jpg",
        )
        print_result(result)


def run_tests():
    """Chạy full evaluation 35 test cases."""
    from evaluation.evaluator import run_evaluation, print_report
    engine = OWLInferenceEngine(MockKG())
    report, results = run_evaluation(engine)
    print_report(report, results)


def show_kb_info():
    """Hiển thị thông tin Knowledge Base."""
    print(f"\n{BLD}{G}{'═'*60}{RST}")
    print(f"{BLD}{G}  DURIAN KG v10 — Knowledge Base{RST}")
    print(f"{BLD}{G}{'═'*60}{RST}\n")

    total_rules = sum(len(d.rules) for d in DISEASE_KB.values())
    total_tx    = sum(len(d.treatments) for d in DISEASE_KB.values())
    print(f"  Bệnh      : {G}{len(DISEASE_KB)}{RST} (Algal, Phomopsis, Blight, Colletotrichum, Rhizoctonia)")
    print(f"  Rules     : {G}{total_rules}{RST} EvidenceRule")
    print(f"  Phác đồ   : {G}{total_tx}{RST} Treatment")
    print(f"  Weather   : {G}{len(DISEASE_KB)}{RST} WeatherRiskProfile")
    excl_rules = sum(1 for d in DISEASE_KB.values() for r in d.rules if r.is_exclusive)
    print(f"  Exclusive : {Y}{excl_rules}{RST} rules độc quyền\n")

    for label, disease in DISEASE_KB.items():
        excl = [r for r in disease.rules if r.is_exclusive]
        print(f"  {BLD}{B}{label:<20}{RST} {disease.name_vi}")
        print(f"    Lesion: {disease.lesion_types}  |  "
              f"Rules: {len(disease.rules)}  |  "
              f"Exclusive: {', '.join(r.rule_id for r in excl) or '—'}")
        if disease.weather_profile:
            wp = disease.weather_profile
            print(f"    Weather: humidity≥{wp.humidity_threshold_pct}%  "
                  f"rain≥{wp.rain_consecutive_days}d  "
                  f"temp {wp.temp_min}–{wp.temp_max}°C")
        print()


# ─────────────────────────────────────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Durian KG v10 — Hệ thống chẩn đoán bệnh lá sầu riêng"
    )
    parser.add_argument("--mode", choices=["test","diagnose","demo","info","graph","menu"],
                        default="menu")
    args = parser.parse_args()

    print(f"\n{BLD}{G}{'═'*70}{RST}")
    print(f"{BLD}{G}  DELTA TEAM — Durian KG v10{RST}")
    print(f"{BLD}{G}  OWL 2 DL + NetworkX + Forward Chaining + Differential Elimination{RST}")
    print(f"{BLD}{G}  5 bệnh · 37 EvidenceRule · 5 WeatherRiskProfile · 35 Test Cases{RST}")
    print(f"{BLD}{G}{'═'*70}{RST}")

    if args.mode == "test":
        run_tests()
        return

    if args.mode == "info":
        show_kb_info()
        return

    # Cần engine cho các mode còn lại
    print(f"\n{DIM}[INIT] Khởi tạo Knowledge Graph...{RST}")
    engine = init_engine()

    if args.mode == "demo":
        run_demo(engine)
    elif args.mode == "diagnose":
        while True:
            interactive_diagnose(engine)
            again = input("  Chẩn đoán tiếp? [y/N]: ").strip().lower()
            if again != "y":
                break
    elif args.mode == "graph":
        if hasattr(engine.kg, "graph") and engine.kg.graph:
            path = engine.kg.export_graph("durian_kg_v10_graph.json")
            print(f"\n  {G}✓ Graph exported: {path}{RST}")
        else:
            print(f"  {R}Graph không khả dụng (cần networkx){RST}")
    else:
        # Menu tương tác
        print(f"\n  {BLD}Chọn chế độ:{RST}")
        print(f"  1. {G}Chẩn đoán tương tác{RST}  (nhập thuộc tính)")
        print(f"  2. {B}Demo 2 kịch bản{RST}       (chuẩn bài báo)")
        print(f"  3. {Y}Chạy 35 test cases{RST}    (evaluation đầy đủ)")
        print(f"  4. {M}Thông tin KB{RST}           (xem knowledge base)")
        print(f"  5. Export NetworkX graph JSON")

        choice = input("\n  Chọn [1-5]: ").strip()
        if choice == "1":
            while True:
                interactive_diagnose(engine)
                again = input("  Chẩn đoán tiếp? [y/N]: ").strip().lower()
                if again != "y":
                    break
        elif choice == "2":
            run_demo(engine)
        elif choice == "3":
            run_tests()
        elif choice == "4":
            show_kb_info()
        elif choice == "5":
            if hasattr(engine.kg, "graph") and engine.kg.graph:
                path = engine.kg.export_graph()
                print(f"\n  {G}✓ Exported: {path}{RST}")
            else:
                print(f"  {R}Cần networkx để export graph{RST}")


if __name__ == "__main__":
    main()
