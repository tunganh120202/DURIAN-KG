# reasoning/inference_engine.py — Durian KG v11
# =============================================================================
#  OWLInferenceEngine — 5-bước pipeline theo bài báo (mục 4.5):
#
#  Bước 1: SPARQL query → candidates theo lesion_type
#  Bước 2: Forward Chaining → tích lũy raw_score
#  Bước 3: Thu thập exclusive evidence
#  Bước 4: Differential Elimination → loại bỏ ứng viên xung đột
#  Bước 5: Chuẩn hóa confidence + áp ngưỡng + sinh Proof Chain
#
#  Công thức:
#    confidence(dᵢ) = raw_score(dᵢ) / Σⱼ raw_score(dⱼ | không bị loại)
#    evidence_confidence(dᵢ) = raw_score(dᵢ) / max_possible_score(dᵢ)
# =============================================================================

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from reasoning.disease_kb import (
    DISEASE_KB, DiseaseProfile, EvidenceRule, TreatmentInfo, WeatherProfile
)

DEFAULT_MIN_CONFIDENCE = 0.25
WEATHER_BONUS          = 0.15   # Từ bài báo: weight thấp hơn mọi exclusive rule


# ─────────────────────────────────────────────────────────────────────────────
#  DATA STRUCTURES
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class RuleMatch:
    rule_id:       str
    description:   str
    status:        str          # "MATCH" | "MISS" | "NA"
    observed_val:  str
    expected_vals: List[str]
    weight:        float
    contributed:   float
    is_exclusive:  bool
    penalizes:     List[str]
    source:        str
    source_type:   str
    disease_stage: str = "any"


@dataclass
class CandidateScore:
    disease_label:       str
    name_vi:             str
    raw_score:           float
    max_possible:        float
    confidence:          float
    evidence_confidence: float
    matched_rules:       List[RuleMatch] = field(default_factory=list)
    missed_rules:        List[RuleMatch] = field(default_factory=list)
    na_rules:            List[RuleMatch] = field(default_factory=list)
    eliminated:          bool  = False
    elimination_reason:  str   = ""
    weather_bonus:       float = 0.0


@dataclass
class ExclusiveEvidence:
    rule_id:       str
    disease_owner: str
    observed_val:  str
    eliminates:    List[str]
    source:        str
    explanation:   str


@dataclass
class ProofChainLayer:
    """Một tầng trong Proof Chain 4 tầng."""
    layer_num:   int    # 1-4
    layer_name:  str
    content:     List[str] = field(default_factory=list)


@dataclass
class DiagnosisResult:
    image_id:        int
    file_name:       str
    lesion_type:     str
    observed_attrs:  dict

    top_disease:          str
    top_name_vi:          str
    confidence:           float
    evidence_confidence:  float
    insufficient_evidence: bool

    all_candidates:       List[CandidateScore]    = field(default_factory=list)
    exclusive_evidences:  List[ExclusiveEvidence] = field(default_factory=list)
    differential_diagnosis: Dict[str, str]        = field(default_factory=dict)
    treatments:           List[TreatmentInfo]     = field(default_factory=list)
    proof_chain:          List[ProofChainLayer]   = field(default_factory=list)

    weather_applied: bool = False
    weather_note:    str  = ""
    dsi_pct:         float = 0.0
    severity:        str  = ""

    reasoning_method: str = (
        "OWL 2 DL Forward Chaining + Differential Elimination (v10)"
    )


# ─────────────────────────────────────────────────────────────────────────────
#  HELPER
# ─────────────────────────────────────────────────────────────────────────────

def _severity_from_dsi(dsi: float) -> str:
    if dsi < 10:  return "Nhẹ (DSI < 10%)"
    if dsi < 30:  return "Trung bình (10-30%)"
    if dsi < 50:  return "Nặng (30-50%)"
    return "Rất nặng (DSI > 50%)"


# ─────────────────────────────────────────────────────────────────────────────
#  OWLInferenceEngine
# ─────────────────────────────────────────────────────────────────────────────

class OWLInferenceEngine:
    """
    Bộ suy luận 5 bước theo kiến trúc bài báo.
    Nhận KG (DurianKG hoặc MockKG) qua dependency injection.
    """

    def __init__(self, kg):
        self.kg = kg

    def diagnose(
        self,
        lesion_type:     str,
        attrs:           dict,
        spot_count:      int  = 0,
        image_id:        int  = 0,
        file_name:       str  = "image.jpg",
        weather_context: Optional[dict] = None,
        dsi_pct:         float = 0.0,
    ) -> DiagnosisResult:

        # ── BƯỚC 1: SPARQL → candidates ──────────────────────────────────
        candidates = self.kg.get_candidates(lesion_type)

        if not candidates:
            return DiagnosisResult(
                image_id=image_id, file_name=file_name,
                lesion_type=lesion_type, observed_attrs=attrs,
                top_disease="Unknown", top_name_vi="Không xác định",
                confidence=0.0, evidence_confidence=0.0,
                insufficient_evidence=True,
                severity=_severity_from_dsi(dsi_pct), dsi_pct=dsi_pct,
            )

        # ── BƯỚC 2: FORWARD CHAINING ─────────────────────────────────────
        scores: Dict[str, CandidateScore] = {}

        for disease in candidates:
            label  = disease.class_label
            rules  = self.kg.get_evidence_rules(disease)
            max_possible = sum(r.weight for r in rules)
            raw_score    = 0.0
            matched_r, missed_r, na_r = [], [], []

            for rule in rules:
                field_name = rule.attr_field

                # Lấy giá trị quan sát
                if field_name == "spot_count":
                    obs = spot_count
                else:
                    obs = attrs.get(field_name)

                if obs is None:
                    na_r.append(RuleMatch(
                        rule_id=rule.rule_id, description=rule.description,
                        status="NA", observed_val="None",
                        expected_vals=rule.values, weight=rule.weight,
                        contributed=0.0, is_exclusive=rule.is_exclusive,
                        penalizes=rule.penalizes, source=rule.source,
                        source_type=rule.source_type, disease_stage=rule.disease_stage,
                    ))
                    continue

                # Đánh giá điều kiện
                if rule.numeric_op:
                    hit = (obs >= rule.numeric_val if rule.numeric_op == "gte"
                           else obs <= rule.numeric_val)
                    obs_str = str(obs)
                else:
                    hit = str(obs) in rule.values
                    obs_str = str(obs)

                rm = RuleMatch(
                    rule_id=rule.rule_id, description=rule.description,
                    status="MATCH" if hit else "MISS",
                    observed_val=obs_str, expected_vals=rule.values,
                    weight=rule.weight,
                    contributed=rule.weight if hit else 0.0,
                    is_exclusive=rule.is_exclusive,
                    penalizes=rule.penalizes, source=rule.source,
                    source_type=rule.source_type, disease_stage=rule.disease_stage,
                )

                if hit:
                    raw_score += rule.weight
                    matched_r.append(rm)
                else:
                    missed_r.append(rm)

            ev_conf = raw_score / max_possible if max_possible > 0 else 0.0

            scores[label] = CandidateScore(
                disease_label=label, name_vi=disease.name_vi,
                raw_score=raw_score, max_possible=max_possible,
                confidence=0.0, evidence_confidence=ev_conf,
                matched_rules=matched_r, missed_rules=missed_r, na_rules=na_r,
            )

        # ── BƯỚC 3: THU THẬP EXCLUSIVE EVIDENCE ──────────────────────────
        exclusive_evidences: List[ExclusiveEvidence] = []

        for disease in candidates:
            label = disease.class_label
            for rule in disease.rules:
                if not rule.is_exclusive:
                    continue
                obs = attrs.get(rule.attr_field)
                if obs and str(obs) in rule.values:
                    targets = rule.penalizes if rule.penalizes else [
                        d.class_label for d in candidates if d.class_label != label
                    ]
                    exclusive_evidences.append(ExclusiveEvidence(
                        rule_id=rule.rule_id, disease_owner=label,
                        observed_val=str(obs), eliminates=targets,
                        source=rule.source, explanation=rule.description,
                    ))

        # ── BƯỚC 4: DIFFERENTIAL ELIMINATION ─────────────────────────────
        for ev in exclusive_evidences:
            for target in ev.eliminates:
                if target in scores and not scores[target].eliminated:
                    scores[target].eliminated = True
                    scores[target].elimination_reason = (
                        f"Exclusive rule {ev.rule_id} "
                        f"({ev.observed_val}) → {ev.disease_owner}"
                    )

        # Penalize (non-exclusive)
        for disease in candidates:
            for rule in disease.rules:
                if not rule.penalizes or rule.is_exclusive:
                    continue
                obs = attrs.get(rule.attr_field)
                if obs and str(obs) in rule.values:
                    for tgt in rule.penalizes:
                        if tgt in scores and not scores[tgt].eliminated:
                            scores[tgt].raw_score *= 0.5

        # ── Weather boost (Disease Triangle) ─────────────────────────────
        wx_applied = False
        wx_note    = ""

        if weather_context:
            hum  = weather_context.get("humidity", 0)
            rain = weather_context.get("rain_days", 0)

            for disease in candidates:
                label = disease.class_label
                wp    = self.kg.get_weather_profile(disease)
                if wp and label in scores and not scores[label].eliminated:
                    if (hum  >= wp.humidity_threshold_pct and
                            rain >= wp.rain_consecutive_days):
                        scores[label].raw_score += WEATHER_BONUS
                        scores[label].weather_bonus += WEATHER_BONUS
                        wx_applied = True
                        wx_note = (
                            f"humidity={hum}% ≥ {wp.humidity_threshold_pct}%, "
                            f"rain={rain}d ≥ {wp.rain_consecutive_days}d"
                        )

        # ── BƯỚC 5: CHUẨN HÓA + KẾT LUẬN ────────────────────────────────
        # ── CONFLICT RESOLUTION: Khi tất cả candidates bị loại do mutual exclusive ──
        active = [s for s in scores.values() if not s.eliminated]
        if not active:
            # Conflict: Lấy lại ứng viên có raw_score cao nhất, đánh dấu mâu thuẫn
            all_cands = list(scores.values())
            best = max(all_cands, key=lambda x: x.raw_score)
            best.eliminated = False
            best.elimination_reason = ""
            active = [best]
            # Đánh dấu conflict vào weather_note (sẽ hiển thị ra)
            wx_note = (wx_note + " | [CONFLICT] Xung đột bằng chứng — nghi ngờ bội nhiễm.").strip()

        total  = sum(s.raw_score for s in active)

        for s in active:
            s.confidence = s.raw_score / total if total > 0 else 0.0
            # Recalculate ev_confidence after weather boost
            s.evidence_confidence = min(
                s.raw_score / s.max_possible if s.max_possible > 0 else 0.0, 1.0
            )

        active_sorted = sorted(active, key=lambda x: x.confidence, reverse=True)
        elim_sorted   = sorted(
            [s for s in scores.values() if s.eliminated],
            key=lambda x: x.raw_score, reverse=True,
        )
        all_sorted = active_sorted + elim_sorted

        if not active_sorted:
            return DiagnosisResult(
                image_id=image_id, file_name=file_name,
                lesion_type=lesion_type, observed_attrs=attrs,
                top_disease="Unknown", top_name_vi="Không xác định",
                confidence=0.0, evidence_confidence=0.0,
                insufficient_evidence=True, all_candidates=all_sorted,
                dsi_pct=dsi_pct, severity=_severity_from_dsi(dsi_pct),
            )

        top = active_sorted[0]
        insufficient = top.evidence_confidence < DEFAULT_MIN_CONFIDENCE

        # Treatments
        top_disease_obj = next(
            (d for d in candidates if d.class_label == top.disease_label), None
        )
        treatments = []
        if top_disease_obj:
            for t_obj, prio in self.kg.get_treatments(top_disease_obj):
                treatments.append(TreatmentInfo(
                    name=t_obj.name, priority=prio,
                    active_ingredient=t_obj.active_ingredient,
                    trade_name=t_obj.trade_name,
                    dosage_per_liter=t_obj.dosage_per_liter,
                    phi_days=t_obj.phi_days,
                    treatment_type=t_obj.treatment_type,
                    description_txt=t_obj.description_txt,
                ))

        # Differential diagnosis dict
        diff = {s.disease_label: s.elimination_reason for s in elim_sorted}

        # ── SINH PROOF CHAIN 4 TẦNG ───────────────────────────────────────
        proof_chain = self._build_proof_chain(
            attrs, top, exclusive_evidences, diff, wx_applied, wx_note,
            dsi_pct, lesion_type,
        )

        result = DiagnosisResult(
            image_id=image_id, file_name=file_name,
            lesion_type=lesion_type, observed_attrs=attrs,
            top_disease=top.disease_label, top_name_vi=top.name_vi,
            confidence=top.confidence,
            evidence_confidence=top.evidence_confidence,
            insufficient_evidence=insufficient,
            all_candidates=all_sorted,
            exclusive_evidences=exclusive_evidences,
            treatments=treatments,
            differential_diagnosis=diff,
            proof_chain=proof_chain,
            weather_applied=wx_applied, weather_note=wx_note,
            dsi_pct=dsi_pct, severity=_severity_from_dsi(dsi_pct),
        )

        # Ghi vào NetworkX graph nếu có
        if hasattr(self.kg, 'record_diagnosis'):
            matched_ids = [r.rule_id for r in top.matched_rules if r.status == "MATCH"]
            self.kg.record_diagnosis(
                obs_id=f"{file_name}_{lesion_type}_{image_id}",
                lesion_type=lesion_type, attrs=attrs,
                disease_label=top.disease_label,
                confidence=top.confidence,
                ev_confidence=top.evidence_confidence,
                matched_rule_ids=matched_ids,
                eliminated=list(diff.keys()),
                image_id=image_id,
            )

        return result

    def _build_proof_chain(
        self, attrs, top: CandidateScore,
        excl_evs: List[ExclusiveEvidence],
        diff: Dict[str, str],
        wx_applied: bool, wx_note: str,
        dsi_pct: float, lesion_type: str,
    ) -> List[ProofChainLayer]:
        """Sinh Proof Chain 4 tầng theo bài báo (mục 3.5)."""
        layers = []

        # Tầng 1: Quan sát thuộc tính
        t1_content = [f"{k} = {v}" for k, v in attrs.items() if v is not None]
        t1_content.append(f"lesion_type = {lesion_type}")
        if dsi_pct > 0:
            t1_content.append(f"DSI = {dsi_pct:.1f}%  → {_severity_from_dsi(dsi_pct)}")
        layers.append(ProofChainLayer(1, "Quan sát (Perception)", t1_content))

        # Tầng 2: EvidenceRule kích hoạt (Forward Chaining)
        matched = [r for r in top.matched_rules if r.status == "MATCH"]
        t2_content = []
        for rm in matched:
            tag = "[EXCLUSIVE⭐] " if rm.is_exclusive else ""
            t2_content.append(
                f"{tag}{rm.rule_id}: {rm.observed_val} ∈ {rm.expected_vals} "
                f"→ +{rm.weight:.2f}  [{rm.description[:55]}]"
            )
        t2_content.append(
            f"raw_score={top.raw_score:.3f}  "
            f"max_possible={top.max_possible:.3f}  "
            f"ev_confidence={top.evidence_confidence*100:.1f}%"
        )
        if wx_applied:
            t2_content.append(f"[Weather boost +{WEATHER_BONUS}] {wx_note}")
        layers.append(ProofChainLayer(2, "Forward Chaining (EvidenceRule)", t2_content))

        # Tầng 3: Differential Elimination
        t3_content = []
        for ev in excl_evs:
            t3_content.append(
                f"{ev.rule_id} ({ev.observed_val}) → loại trừ: {', '.join(ev.eliminates)}"
            )
            t3_content.append(f"  Lý do: {ev.explanation[:70]}")
        for d, reason in diff.items():
            t3_content.append(f"✗ LOẠI: {d} — {reason}")
        if not t3_content:
            t3_content.append("(không có đặc điểm độc quyền — kết quả dựa hoàn toàn trên FC)")
        layers.append(ProofChainLayer(3, "Differential Elimination", t3_content))

        # Tầng 4: Kết luận
        t4_content = [
            f"Bệnh chẩn đoán : {top.disease_label} — {top.name_vi}",
            f"confidence     : {top.confidence*100:.1f}%",
            f"ev_confidence  : {top.evidence_confidence*100:.1f}%",
            f"Phương pháp    : OWL 2 DL Forward Chaining + Differential Elimination",
        ]
        if wx_applied:
            t4_content.append(f"Weather boost  : +{WEATHER_BONUS} ✓ {wx_note}")
        layers.append(ProofChainLayer(4, "Kết luận & Phác đồ", t4_content))

        return layers


# ─────────────────────────────────────────────────────────────────────────────
#  MockKG — dùng khi không có owlready2
# ─────────────────────────────────────────────────────────────────────────────

class MockKG:
    """Lightweight KG mock — bypass owlready2, dùng DISEASE_KB trực tiếp."""

    def get_candidates(self, lesion_type: str):
        return [d for d in DISEASE_KB.values() if lesion_type in d.lesion_types]

    def get_evidence_rules(self, disease): return disease.rules

    def get_treatments(self, disease):
        return [(t, t.priority) for t in disease.treatments]

    def get_weather_profile(self, disease):
        return disease.weather_profile
