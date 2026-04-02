# core/kg_engine.py — Durian KG v10
# =============================================================================
#  Dual-layer Knowledge Graph:
#    Lớp 1 — OWL 2 DL (owlready2): kiểm tra tính nhất quán, SPARQL query
#    Lớp 2 — NetworkX MultiDiGraph: duyệt đồ thị tốc độ cao, proof chain
#
#  Hoạt động không cần owlready2 (MockKG fallback) để tương thích mọi môi trường.
# =============================================================================

import sys, json
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any

try:
    import networkx as nx
    _NX_OK = True
except ImportError:
    _NX_OK = False

try:
    from owlready2 import World, get_ontology
    _OWL_OK = True
except ImportError:
    _OWL_OK = False

from reasoning.disease_kb import DISEASE_KB, DiseaseProfile, TreatmentInfo, WeatherProfile

ONTOLOGY_IRI = "http://delta.team/durian_kg_v10"
WEATHER_BONUS = 0.15


# ─────────────────────────────────────────────────────────────────────────────
#  NetworkX KG — Lớp 2: đồ thị thực thi
# ─────────────────────────────────────────────────────────────────────────────
class DurianNetworkXGraph:
    """MultiDiGraph cho duyệt đồ thị và sinh proof chain."""

    def __init__(self):
        if not _NX_OK:
            raise ImportError("networkx chưa được cài. Chạy: pip install networkx")
        self.G = nx.MultiDiGraph()
        self._build_from_kb()

    def _build_from_kb(self):
        """Khởi tạo graph từ DISEASE_KB."""
        for label, disease in DISEASE_KB.items():
            # Disease node
            self.G.add_node(f"disease:{label}", type="Disease",
                            label=label, name_vi=disease.name_vi,
                            pathogen=disease.pathogen_sci,
                            lesion_types=disease.lesion_types)
            # Pathogen node
            pnode = f"pathogen:{disease.pathogen_sci}"
            self.G.add_node(pnode, type="Pathogen", sci=disease.pathogen_sci,
                            pathogen_type=disease.pathogen_type)
            self.G.add_edge(f"disease:{label}", pnode, rel="caused_by")

            # EvidenceRule nodes
            for rule in disease.rules:
                rnode = f"rule:{rule.rule_id}"
                self.G.add_node(rnode, type="EvidenceRule",
                                rule_id=rule.rule_id,
                                attr_field=rule.attr_field,
                                values=rule.values,
                                weight=rule.weight,
                                is_exclusive=rule.is_exclusive,
                                description=rule.description)
                self.G.add_edge(f"disease:{label}", rnode, rel="has_evidence_rule")
                # penalizes edges
                for target in rule.penalizes:
                    self.G.add_edge(rnode, f"disease:{target}", rel="penalizes",
                                    rule_id=rule.rule_id)

            # Treatment nodes
            for i, tx in enumerate(disease.treatments):
                tnode = f"treatment:{label}:{i}"
                self.G.add_node(tnode, type="Treatment",
                                name=tx.name, priority=tx.priority,
                                active_ingredient=tx.active_ingredient,
                                dosage=tx.dosage_per_liter,
                                phi_days=tx.phi_days,
                                treatment_type=tx.treatment_type,
                                description=tx.description_txt)
                self.G.add_edge(f"disease:{label}", tnode, rel="treated_by")

            # WeatherRiskProfile node
            if disease.weather_profile:
                wp = disease.weather_profile
                wnode = f"weather:{label}"
                self.G.add_node(wnode, type="WeatherRiskProfile",
                                humidity_threshold=wp.humidity_threshold_pct,
                                rain_days=wp.rain_consecutive_days,
                                temp_min=wp.temp_min, temp_max=wp.temp_max,
                                note=wp.note)
                self.G.add_edge(f"disease:{label}", wnode, rel="has_risk_profile")

    def add_observation(self, obs_id: str, lesion_type: str,
                        attrs: dict, image_id: int = 0):
        """Thêm node quan sát (Lesion) vào graph."""
        node = f"lesion:{obs_id}"
        self.G.add_node(node, type="Lesion", lesion_type=lesion_type,
                        attrs=attrs, image_id=image_id)
        return node

    def add_diagnosis_result(self, lesion_node: str, disease_label: str,
                             confidence: float, ev_confidence: float,
                             matched_rule_ids: List[str],
                             eliminated: List[str]):
        """Ghi kết quả chẩn đoán vào graph."""
        d_node = f"disease:{disease_label}"
        self.G.add_edge(lesion_node, d_node, rel="INDICATES_DISEASE",
                        confidence=confidence, ev_confidence=ev_confidence)
        for rid in matched_rule_ids:
            r_node = f"rule:{rid}"
            if self.G.has_node(r_node):
                self.G.add_edge(lesion_node, r_node, rel="MATCHED_RULE")
        for elim in eliminated:
            e_node = f"disease:{elim}"
            if self.G.has_node(e_node):
                self.G.add_edge(lesion_node, e_node, rel="ELIMINATED")

    def get_proof_chain_edges(self, lesion_node: str) -> List[Dict]:
        """Trả về tất cả cạnh trong proof chain của một lesion."""
        edges = []
        for u, v, data in self.G.edges(lesion_node, data=True):
            edges.append({"from": u, "to": v, **data})
        return edges

    def get_graph_stats(self) -> Dict:
        """Thống kê số node/edge theo loại."""
        stats = {}
        for n, d in self.G.nodes(data=True):
            t = d.get("type", "Unknown")
            stats[t] = stats.get(t, 0) + 1
        stats["total_nodes"] = self.G.number_of_nodes()
        stats["total_edges"] = self.G.number_of_edges()
        return stats

    def export_json(self, path: str):
        """Export graph sang JSON để visualize."""
        data = nx.node_link_data(self.G)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2,
                      default=lambda o: list(o) if isinstance(o, (set, tuple)) else str(o))
        return path


# ─────────────────────────────────────────────────────────────────────────────
#  OWL Layer — Lớp 1
# ─────────────────────────────────────────────────────────────────────────────
class DurianOWLLayer:
    """OWL 2 DL layer dùng owlready2. Fallback gracefully nếu không có."""

    def __init__(self):
        self.available = _OWL_OK
        self.world = None
        self.onto  = None
        self._disease_individuals = {}

        if self.available:
            self._build()

    def _build(self):
        try:
            from core.ontology import build_ontology, ONTOLOGY_IRI
            self.world = World()
            self.onto  = build_ontology(ONTOLOGY_IRI, world=self.world)
            self._seed_individuals()
        except Exception as e:
            print(f"[OWL WARNING] Không thể khởi tạo OWL ontology: {e}")
            self.available = False

    def _seed_individuals(self):
        """Tạo OWL individuals cho 5 bệnh."""
        if not self.available or self.onto is None:
            return
        with self.onto:
            for label, disease in DISEASE_KB.items():
                cls = self.onto.Disease
                if cls is None:
                    break
                ind = cls(f"disease_{label}")
                try:
                    ind.class_label = [label]
                    ind.name_vi = [disease.name_vi]
                    for lt in disease.lesion_types:
                        ind.lesion_type.append(lt)
                except Exception:
                    pass
                self._disease_individuals[label] = ind

    def sparql_candidates(self, lesion_type: str) -> List[str]:
        """SPARQL query: lấy danh sách bệnh theo lesion_type."""
        if not self.available or self.onto is None:
            # Fallback: dùng KB trực tiếp
            return [d for d, profile in DISEASE_KB.items()
                    if lesion_type in profile.lesion_types]
        try:
            result = list(self.world.sparql(f"""
                SELECT DISTINCT ?label WHERE {{
                    ?d a <{ONTOLOGY_IRI}#Disease> .
                    ?d <{ONTOLOGY_IRI}#lesion_type> ?lt .
                    ?d <{ONTOLOGY_IRI}#class_label> ?label .
                    FILTER(?lt = "{lesion_type}")
                }}
            """))
            if result:
                return [r[0] for r in result]
        except Exception:
            pass
        # Fallback
        return [d for d, profile in DISEASE_KB.items()
                if lesion_type in profile.lesion_types]

    def status(self) -> Dict:
        return {
            "owl_available": self.available,
            "reasoning_tier": "OWL 2 DL + Forward Chaining" if self.available
                              else "Python FC only (owlready2 not installed)",
            "diseases_loaded": len(DISEASE_KB),
        }


# ─────────────────────────────────────────────────────────────────────────────
#  DURIAN KG v10 — Unified Interface
# ─────────────────────────────────────────────────────────────────────────────
class DurianKG:
    """
    Giao diện thống nhất cho Dual-layer KG:
      - OWL Layer: kiểm tra nhất quán, SPARQL
      - NetworkX Layer: duyệt đồ thị, proof chain
    """

    def __init__(self):
        print("[KG] Khởi tạo DurianKG v10...")
        self.owl   = DurianOWLLayer()
        self.graph = DurianNetworkXGraph() if _NX_OK else None
        self._print_status()

    def _print_status(self):
        s = self.owl.status()
        stats = self.graph.get_graph_stats() if self.graph else {}
        print(f"  OWL  : {'✓ ' + s['reasoning_tier'] if s['owl_available'] else '⚠ ' + s['reasoning_tier']}")
        if stats:
            print(f"  NetworkX: {stats.get('total_nodes',0)} nodes, {stats.get('total_edges',0)} edges")
            print(f"  Nodes: Disease={stats.get('Disease',0)}, EvidenceRule={stats.get('EvidenceRule',0)}, "
                  f"Treatment={stats.get('Treatment',0)}, WeatherRiskProfile={stats.get('WeatherRiskProfile',0)}")

    def get_candidates(self, lesion_type: str) -> List[DiseaseProfile]:
        """Bước 1: Lấy danh sách bệnh ứng viên theo lesion_type qua SPARQL/KB."""
        labels = self.owl.sparql_candidates(lesion_type)
        return [DISEASE_KB[l] for l in labels if l in DISEASE_KB]

    def get_evidence_rules(self, disease: DiseaseProfile):
        return disease.rules

    def get_treatments(self, disease: DiseaseProfile) -> List[Tuple[TreatmentInfo, int]]:
        return [(t, t.priority) for t in disease.treatments]

    def get_weather_profile(self, disease: DiseaseProfile) -> Optional[WeatherProfile]:
        return disease.weather_profile

    def record_diagnosis(self, obs_id: str, lesion_type: str,
                         attrs: dict, disease_label: str,
                         confidence: float, ev_confidence: float,
                         matched_rule_ids: List[str],
                         eliminated: List[str],
                         image_id: int = 0):
        """Ghi kết quả chẩn đoán vào NetworkX graph."""
        if self.graph is None:
            return
        lesion_node = self.graph.add_observation(obs_id, lesion_type, attrs, image_id)
        self.graph.add_diagnosis_result(lesion_node, disease_label,
                                        confidence, ev_confidence,
                                        matched_rule_ids, eliminated)

    def export_graph(self, path: str = "durian_kg_graph.json") -> str:
        """Export NetworkX graph sang JSON."""
        if self.graph:
            return self.graph.export_json(path)
        return ""
