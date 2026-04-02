# core/ontology.py — Durian KG v10
# OWL 2 DL Ontology: 11 lớp, 7 Object Property, AllDisjoint constraints
# Theo đúng TBox của bài báo (Bảng 4.1)

ONTOLOGY_IRI = "http://delta.team/durian_kg"

try:
    from owlready2 import (
        get_ontology, Thing, ObjectProperty, InverseFunctionalProperty,
        AllDisjoint, DataProperty, types
    )
    _OWLREADY2_AVAILABLE = True
except ImportError:
    _OWLREADY2_AVAILABLE = False

def build_ontology(iri: str, world=None):
    """Xây dựng OWL 2 DL Ontology đầy đủ cho Durian KG."""
    if not _OWLREADY2_AVAILABLE:
        return None

    onto_args = {"world": world} if world else {}
    onto = get_ontology(iri).load() if False else get_ontology(iri)

    with onto:
        # ── 11 LỚP OWL (TBox) ───────────────────────────────────────────
        class DurianEntity(Thing):
            """Lớp gốc của hệ thống tri thức sầu riêng."""
            pass

        class Leaf(DurianEntity):
            """Đơn vị phân tích: một ảnh chụp lá sầu riêng."""
            pass

        class Lesion(DurianEntity):
            """Tổn thương hình thái trên lá (lớp cha trừu tượng)."""
            pass

        class Spot(Lesion):
            """Đốm nhỏ tập trung, biên giới khép kín (Algal, Phomopsis)."""
            pass

        class Patch(Lesion):
            """Mảng lớn lan rộng, biên giới hở (Blight, Colletotrichum, Rhizoctonia)."""
            pass

        class Disease(DurianEntity):
            """Bệnh lá — 5 cá thể bệnh học được định nghĩa trong ABox."""
            pass

        class Pathogen(DurianEntity):
            """Tác nhân gây bệnh: nấm, tảo lục, oomycete."""
            pass

        class EvidenceRule(DurianEntity):
            """Quy tắc bằng chứng: ánh xạ thuộc tính hình thái → điểm bệnh."""
            pass

        class Treatment(DurianEntity):
            """Giải pháp can thiệp (lớp cha trừu tượng)."""
            pass

        class ChemicalProduct(Treatment):
            """Thuốc BVTV: hoạt chất, liều lượng, PHI (ngày)."""
            pass

        class CulturalPractice(Treatment):
            """Biện pháp canh tác: thời điểm thực hiện, mô tả."""
            pass

        class WeatherRiskProfile(DurianEntity):
            """Hồ sơ ngưỡng thời tiết kích hoạt nguy cơ bệnh."""
            pass

        # ── AllDisjoint (bài báo mục 4.3.1) ─────────────────────────────
        AllDisjoint([Disease, Pathogen, EvidenceRule, Treatment])
        AllDisjoint([Spot, Patch])
        AllDisjoint([ChemicalProduct, CulturalPractice])

        # ── DATA PROPERTIES ──────────────────────────────────────────────
        class class_label(DataProperty):
            domain = [Disease]
            range  = [str]

        class name_vi(DataProperty):
            domain = [Disease]
            range  = [str]

        class name_scientific(DataProperty):
            domain = [Disease]
            range  = [str]

        class pathogen_type(DataProperty):
            domain = [Disease]
            range  = [str]

        class lesion_type(DataProperty):
            domain = [Disease]
            range  = [str]

        class description_vi(DataProperty):
            domain = [Disease]
            range  = [str]

        # EvidenceRule data props
        class rule_id(DataProperty):
            domain = [EvidenceRule]
            range  = [str]

        class attr_field(DataProperty):
            domain = [EvidenceRule]
            range  = [str]

        class attr_value(DataProperty):
            domain = [EvidenceRule]
            range  = [str]

        class rule_weight(DataProperty):
            domain = [EvidenceRule]
            range  = [float]

        class is_exclusive(DataProperty):
            domain = [EvidenceRule]
            range  = [bool]

        # Treatment data props
        class treatment_name(DataProperty):
            domain = [Treatment]
            range  = [str]

        class active_ingredient(DataProperty):
            domain = [ChemicalProduct]
            range  = [str]

        class dosage_per_liter(DataProperty):
            domain = [ChemicalProduct]
            range  = [float]

        class phi_days(DataProperty):
            domain = [ChemicalProduct]
            range  = [int]

        class treatment_priority(DataProperty):
            domain = [Treatment]
            range  = [int]

        # WeatherRiskProfile data props
        class humidity_threshold(DataProperty):
            domain = [WeatherRiskProfile]
            range  = [float]

        class rain_consecutive_days(DataProperty):
            domain = [WeatherRiskProfile]
            range  = [int]

        class temp_min(DataProperty):
            domain = [WeatherRiskProfile]
            range  = [float]

        class temp_max(DataProperty):
            domain = [WeatherRiskProfile]
            range  = [float]

        # Leaf data props
        class health_status(DataProperty):
            domain = [Leaf]
            range  = [str]

        class dsi_pct(DataProperty):
            domain = [Leaf]
            range  = [float]

        # Lesion data props
        class diag_confidence(DataProperty):
            domain = [Lesion]
            range  = [float]

        class diag_ev_confidence(DataProperty):
            domain = [Lesion]
            range  = [float]

        # ── OBJECT PROPERTIES (7 quan hệ chính) ──────────────────────────
        class has_lesion(ObjectProperty):
            """Leaf → Lesion"""
            domain = [Leaf]; range = [Lesion]

        class is_lesion_of(ObjectProperty):
            """Lesion → Leaf (inverse of has_lesion)"""
            domain = [Lesion]; range = [Leaf]
            inverse_property = has_lesion

        class indicates_disease(ObjectProperty):
            """Lesion → Disease"""
            domain = [Lesion]; range = [Disease]

        class indicated_by(ObjectProperty):
            """Disease → Lesion (inverse)"""
            domain = [Disease]; range = [Lesion]
            inverse_property = indicates_disease

        class caused_by(ObjectProperty):
            """Disease → Pathogen"""
            domain = [Disease]; range = [Pathogen]

        class causes(ObjectProperty):
            """Pathogen → Disease (inverse)"""
            domain = [Pathogen]; range = [Disease]
            inverse_property = caused_by

        class treated_by(ObjectProperty):
            """Disease → Treatment"""
            domain = [Disease]; range = [Treatment]

        class treats(ObjectProperty):
            """Treatment → Disease (inverse)"""
            domain = [Treatment]; range = [Disease]
            inverse_property = treated_by

        class has_evidence_rule(ObjectProperty):
            """Disease → EvidenceRule"""
            domain = [Disease]; range = [EvidenceRule]

        class evidence_rule_of(ObjectProperty):
            """EvidenceRule → Disease (inverse)"""
            domain = [EvidenceRule]; range = [Disease]
            inverse_property = has_evidence_rule

        class has_risk_profile(ObjectProperty):
            """Disease → WeatherRiskProfile"""
            domain = [Disease]; range = [WeatherRiskProfile]

        class penalizes(ObjectProperty):
            """EvidenceRule → Disease (loại trừ)"""
            domain = [EvidenceRule]; range = [Disease]

    return onto
