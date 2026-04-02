# evaluation/evaluator.py — Durian KG v11
# =============================================================================
#  ĐÁNH GIÁ KHOA HỌC KG với các chỉ số:
#    1. Accuracy tổng thể và theo từng bệnh
#    2. Precision / Recall / F1 (macro, per-class)
#    3. Confusion Matrix
#    4. Evidence coverage (ev_confidence trung bình)
#    5. Exclusive rule trigger rate
#    6. Proof chain completeness
#    7. Confidence calibration (mean confidence của correct vs incorrect)
# =============================================================================

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

from reasoning.inference_engine import OWLInferenceEngine, MockKG
from evaluation.test_cases import ALL_TEST_CASES, TestCase, TestCategory

# ── Colors ───────────────────────────────────────────────────────────────────
R="\033[91m";G="\033[92m";Y="\033[93m";B="\033[94m"
M="\033[95m";C="\033[96m";W="\033[97m";DIM="\033[2m";BLD="\033[1m";RST="\033[0m"


@dataclass
class CaseResult:
    case_id:        str
    category:       str
    expected:       str
    predicted:      str
    passed:         bool
    confidence:     float
    ev_confidence:  float
    has_exclusive:  bool
    exp_exclusive:  bool
    proof_layers:   int
    note:           str  = ""


@dataclass
class EvalReport:
    total:          int
    passed:         int
    accuracy:       float
    per_class:      Dict  = field(default_factory=dict)
    per_category:   Dict  = field(default_factory=dict)
    confusion:      Dict  = field(default_factory=dict)
    ev_conf_mean:   float = 0.0
    excl_acc:       float = 0.0     # exclusive trigger accuracy
    conf_correct:   float = 0.0     # mean confidence when correct
    conf_incorrect: float = 0.0     # mean confidence when incorrect
    proof_complete: float = 0.0     # % có đủ 4 tầng proof chain


def run_evaluation(engine: OWLInferenceEngine = None) -> EvalReport:
    """Chạy full evaluation trên 35 test cases."""

    if engine is None:
        engine = OWLInferenceEngine(MockKG())

    results: List[CaseResult] = []

    for tc in ALL_TEST_CASES:
        dsi = 65.0 if tc.case_id == "X04_HIGH_DSI" else 0.0

        try:
            result = engine.diagnose(
                lesion_type=tc.lesion_type,
                attrs=tc.attrs,
                spot_count=tc.spot_count,
                weather_context=tc.weather_context,
                image_id=0,
                file_name=f"test_{tc.case_id}.jpg",
                dsi_pct=dsi,
            )

            pred = result.top_disease
            conf = result.confidence
            ev_c = result.evidence_confidence
            has_excl = len(result.exclusive_evidences) > 0
            proof_complete = len(result.proof_chain) == 4

            # Định nghĩa pass
            if tc.case_id in ("D01_EMPTY_ATTRS", "X01_HEALTHY_SPOT"):
                passed = result.insufficient_evidence or pred == "Unknown"
            elif tc.case_id == "X02_MIXED_BLI_COL":
                passed = pred in ("Blight", "Colletotrichum")  # either ok
            else:
                d_ok  = pred == tc.expected_disease
                c_ok  = conf >= tc.expected_min_conf
                passed = d_ok and c_ok

            results.append(CaseResult(
                case_id=tc.case_id, category=tc.category.value,
                expected=tc.expected_disease, predicted=pred,
                passed=passed, confidence=conf, ev_confidence=ev_c,
                has_exclusive=has_excl, exp_exclusive=tc.expected_exclusive,
                proof_layers=4 if proof_complete else len(result.proof_chain),
                note=tc.notes,
            ))

        except Exception as e:
            results.append(CaseResult(
                case_id=tc.case_id, category=tc.category.value,
                expected=tc.expected_disease, predicted="ERROR",
                passed=False, confidence=0.0, ev_confidence=0.0,
                has_exclusive=False, exp_exclusive=tc.expected_exclusive,
                proof_layers=0, note=str(e)[:60],
            ))

    # ── Tính metrics ─────────────────────────────────────────────────────
    total  = len(results)
    passed = sum(1 for r in results if r.passed)
    accuracy = passed / total

    # Per-class (precision/recall/F1)
    labels = set(r.expected for r in results) | set(r.predicted for r in results)
    labels.discard("Unknown"); labels.discard("ERROR")

    confusion = defaultdict(lambda: defaultdict(int))
    for r in results:
        confusion[r.expected][r.predicted] += 1

    per_class = {}
    for label in sorted(labels):
        tp = sum(1 for r in results if r.expected == label and r.predicted == label)
        fp = sum(1 for r in results if r.expected != label and r.predicted == label)
        fn = sum(1 for r in results if r.expected == label and r.predicted != label)
        prec  = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec   = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1    = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
        n     = sum(1 for r in results if r.expected == label)
        per_class[label] = {"precision": prec, "recall": rec, "f1": f1, "n": n, "tp": tp}

    # Per-category
    per_cat = defaultdict(lambda: {"total": 0, "passed": 0})
    for r in results:
        per_cat[r.category]["total"] += 1
        if r.passed:
            per_cat[r.category]["passed"] += 1

    # Evidence confidence
    valid = [r for r in results if r.predicted not in ("Unknown", "ERROR", "")]
    ev_mean = sum(r.ev_confidence for r in valid) / len(valid) if valid else 0.0

    # Exclusive accuracy
    excl_exp = [r for r in results if r.exp_exclusive]
    excl_hit = [r for r in excl_exp if r.passed and r.has_exclusive]
    excl_acc = len(excl_hit) / len(excl_exp) if excl_exp else 0.0

    # Confidence calibration
    correct   = [r.confidence for r in results if r.passed and r.predicted not in ("Unknown","ERROR")]
    incorrect = [r.confidence for r in results if not r.passed and r.predicted not in ("Unknown","ERROR")]
    conf_c = sum(correct)   / len(correct)   if correct   else 0.0
    conf_i = sum(incorrect) / len(incorrect) if incorrect else 0.0

    # Proof chain completeness
    proof_ok = sum(1 for r in results if r.proof_layers == 4)
    proof_pct = proof_ok / total

    return EvalReport(
        total=total, passed=passed, accuracy=accuracy,
        per_class=per_class, per_category=dict(per_cat),
        confusion={k: dict(v) for k, v in confusion.items()},
        ev_conf_mean=ev_mean, excl_acc=excl_acc,
        conf_correct=conf_c, conf_incorrect=conf_i,
        proof_complete=proof_pct,
    ), results


def print_report(report: EvalReport, results: List[CaseResult]):
    """In báo cáo đánh giá đầy đủ."""
    W68 = "═" * 68

    print(f"\n{BLD}{G}{W68}{RST}")
    print(f"{BLD}{G}  DURIAN KG v11 — EVALUATION REPORT{RST}")
    print(f"{BLD}{G}  OWL 2 DL + Forward Chaining + Differential Elimination{RST}")
    print(f"{BLD}{G}{W68}{RST}")

    # ── PER CASE ─────────────────────────────────────────────────────────
    prev_cat = None
    for r in results:
        if r.category != prev_cat:
            print(f"\n{BLD}{C}  [{r.category}]{RST}")
            prev_cat = r.category
        icon = f"{G}✓{RST}" if r.passed else f"{R}✗{RST}"
        excl = f"{Y}⭐{RST}" if r.has_exclusive else "  "
        d_ok = r.expected == r.predicted
        d_str = (f"{G}{r.predicted}{RST}" if d_ok else
                 f"{R}{r.predicted}{RST}") if r.predicted != "ERROR" else f"{R}ERROR{RST}"
        print(
            f"  {icon}{excl} {r.case_id:<32}"
            f"exp={B}{r.expected:<18}{RST}"
            f"pred={d_str:<18}"
            f"ev={G if r.ev_confidence>0.5 else Y}{r.ev_confidence*100:5.1f}%{RST}"
        )
        if not r.passed:
            print(f"        {DIM}→ FAIL | conf={r.confidence*100:.1f}% | {r.note[:55]}{RST}")

    print(f"\n{BLD}{'─'*68}{RST}")

    # ── TỔNG THỂ ─────────────────────────────────────────────────────────
    bar_n = int(report.accuracy * 30)
    bar = G + "█" * bar_n + DIM + "░" * (30 - bar_n) + RST
    print(f"\n{BLD}  OVERALL ACCURACY: {G}{report.passed}/{report.total}{RST}  "
          f"({G}{report.accuracy*100:.1f}%{RST})  [{bar}{BLD}]{RST}")

    # ── PER CATEGORY ─────────────────────────────────────────────────────
    print(f"\n{BLD}  Accuracy theo nhóm test:{RST}")
    for cat, d in sorted(report.per_category.items()):
        p = d["passed"]; t = d["total"]
        acc = p / t if t > 0 else 0
        bar2 = G + "█" * p + DIM + "░" * (t - p) + RST
        print(f"    {B}{cat:<25}{RST} {p}/{t}  [{bar2}]  {G}{acc*100:.0f}%{RST}")

    # ── PER CLASS ────────────────────────────────────────────────────────
    print(f"\n{BLD}  Precision / Recall / F1 theo bệnh:{RST}")
    print(f"  {'Bệnh':<20} {'Prec':>7} {'Recall':>8} {'F1':>7} {'N':>4}")
    print(f"  {'─'*52}")
    macro_p = macro_r = macro_f = 0.0
    n_classes = len(report.per_class)
    for label, m in sorted(report.per_class.items()):
        color = G if m["f1"] >= 0.8 else (Y if m["f1"] >= 0.5 else R)
        print(f"  {label:<20} {m['precision']:>7.3f} {m['recall']:>8.3f} "
              f"{color}{m['f1']:>7.3f}{RST} {m['n']:>4}")
        macro_p += m["precision"]; macro_r += m["recall"]; macro_f += m["f1"]
    if n_classes > 0:
        print(f"  {'─'*52}")
        print(f"  {'MACRO AVG':<20} {macro_p/n_classes:>7.3f} {macro_r/n_classes:>8.3f} "
              f"{G}{macro_f/n_classes:>7.3f}{RST}")

    # ── CONFUSION MATRIX ─────────────────────────────────────────────────
    labels = sorted(l for l in report.per_class if l not in ("Unknown","ERROR"))
    print(f"\n{BLD}  Confusion Matrix (hàng=expected, cột=predicted):{RST}")
    col_w = 14
    header = f"  {'':20}" + "".join(f"{l[:12]:>{col_w}}" for l in labels)
    print(header)
    print(f"  {'─'*(20 + col_w * len(labels))}")
    for exp in labels:
        row = f"  {exp:<20}"
        for pred in labels:
            cnt = report.confusion.get(exp, {}).get(pred, 0)
            color = G if exp == pred and cnt > 0 else (R if cnt > 0 else DIM)
            row += f"{color}{cnt:>{col_w}}{RST}"
        print(row)

    # ── ADDITIONAL METRICS ────────────────────────────────────────────────
    print(f"\n{BLD}  Chỉ số bổ sung:{RST}")
    print(f"  Evidence confidence (mean)  : {G}{report.ev_conf_mean*100:.1f}%{RST}")
    print(f"  Exclusive rule accuracy     : {G}{report.excl_acc*100:.1f}%{RST}  "
          f"{DIM}(exclusive trigger đúng khi kỳ vọng){RST}")
    print(f"  Confidence (correct cases)  : {G}{report.conf_correct*100:.1f}%{RST}")
    print(f"  Confidence (incorrect cases): {R}{report.conf_incorrect*100:.1f}%{RST}  "
          f"{DIM}(calibration gap = {(report.conf_correct - report.conf_incorrect)*100:.1f}pp){RST}")
    print(f"  Proof chain complete (4/4)  : {G}{report.proof_complete*100:.1f}%{RST}")

    # ── ⭐ Exclusive stats ────────────────────────────────────────────────
    excl_tests = [r for r in results if r.exp_exclusive]
    excl_hit   = [r for r in excl_tests if r.has_exclusive]
    print(f"\n{BLD}  Exclusive rule stats:{RST}")
    print(f"  Test cases yêu cầu exclusive: {len(excl_tests)}")
    print(f"  Exclusive triggered đúng    : {G}{len(excl_hit)}{RST}")

    print(f"\n{BLD}{G}{W68}{RST}")
    print(f"{BLD}{G}  KẾT QUẢ: {report.passed}/{report.total} PASS  "
          f"Accuracy={report.accuracy*100:.1f}%{RST}")
    print(f"{BLD}{G}{W68}{RST}\n")


if __name__ == "__main__":
    print("[EVAL] Khởi tạo MockKG và OWLInferenceEngine...")
    engine = OWLInferenceEngine(MockKG())
    report, results = run_evaluation(engine)
    print_report(report, results)
