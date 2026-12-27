"""Expected outcomes predeclared, not derived from audit implementation."""
from copy import deepcopy
import unittest
from pathlib import Path
from audit import audit, load

HERE=Path(__file__).resolve().parent

class TestSourceDependence(unittest.TestCase):
    def setUp(self):
        self.fixture=load(HERE/"fixture.json")
    def row(self, key):
        return next(r for r in self.fixture["@graph"] if r["@id"]==key)
    def pair(self, a, b):
        return next(p for p in audit(self.fixture)["pairs"] if (p["a"],p["b"])==tuple(sorted([a,b])))
    def test_counts_and_pairwise_nonoverlap(self):
        a=audit(self.fixture)
        self.assertEqual(a["entity_count"],8)
        self.assertEqual(a["card_count"],5)
        self.assertEqual(a["complete_cards"],["card-D","card-E","card-F","card-G"])
        self.assertEqual(a["pending_cards"],["card-H"])
        self.assertEqual(a["families_documented_on_complete_cards"],["model:method-M","observation:acquisition-A","observation:acquisition-B"])
        self.assertEqual(a["pair_state_counts"],{"shared_source":4,"disjoint_documented_lineage":2,"shared_source_incomplete":2,"unresolved":2})
        self.assertEqual(a["maximum_pairwise_nonoverlap_size"],2)
        self.assertEqual(a["maximum_pairwise_nonoverlap_sets"],[["card-D","card-G"],["card-E","card-G"]])
    def test_revision_inherits_parent_sources(self):
        a=self.pair("card-D","card-E")
        self.assertEqual(a["state"],"shared_source")
        self.assertEqual(a["shared_families"],["model:method-M","observation:acquisition-A"])
    def test_distinct_observations_shared_model(self):
        a=self.pair("card-D","card-F")
        self.assertEqual(a["state"],"shared_source")
        self.assertEqual(a["shared_families"],["model:method-M"])
    def test_distinct_methods_shared_observation(self):
        a=self.pair("card-F","card-G")
        self.assertEqual(a["state"],"shared_source")
        self.assertEqual(a["shared_families"],["observation:acquisition-B"])
    def test_documented_disjoint_not_claimed_independence(self):
        self.assertEqual(self.pair("card-D","card-G")["state"],"disjoint_documented_lineage")
    def test_unresolved_fails_closed(self):
        self.assertEqual(self.pair("card-D","card-H")["state"],"shared_source_incomplete")
        self.assertEqual(self.pair("card-D","card-H")["shared_families"],["observation:acquisition-A"])
        self.assertEqual(self.pair("card-F","card-H")["state"],"unresolved")
        self.assertEqual(self.pair("card-F","card-H")["shared_families"],[])
        self.assertIn("unresolved-reference:unknown-analysis",audit(self.fixture)["cards"]["card-H"]["issues"])
    def test_unknown_reference_even_if_asserted_complete(self):
        self.row("card-H")["mr:complete"]=True
        self.assertFalse(audit(self.fixture)["cards"]["card-H"]["complete"])
    def test_same_family_across_different_artifact_ids(self):
        self.row("obs-B")["mr:family"]="observation:acquisition-A"
        self.assertEqual(self.pair("card-D","card-G")["shared_families"],["observation:acquisition-A"])
        self.assertEqual(audit(self.fixture)["maximum_pairwise_nonoverlap_size"],1)
    def test_cycle_is_pending(self):
        self.row("card-D")["prov:wasDerivedFrom"]=[{"@id":"model-M"},{"@id":"card-E"}]
        a=audit(self.fixture)
        for key in ("card-D","card-E"):
            self.assertFalse(a["cards"][key]["complete"])
            self.assertTrue(any(s.startswith("cycle:") for s in a["cards"][key]["issues"]))
    def test_duplicate_edges_do_not_double_count(self):
        expected=audit(self.fixture)
        self.row("card-D")["prov:wasDerivedFrom"]=[{"@id":"model-M"},{"@id":"model-M"}]
        self.assertEqual(audit(self.fixture),expected)
    def test_identical_labels_not_evidence_of_identity(self):
        self.row("obs-B")["mr:label"]=self.row("obs-A")["mr:label"]
        self.assertEqual(self.pair("card-D","card-G")["state"],"disjoint_documented_lineage")
    def test_unsupported_alternate_not_identity_merge(self):
        self.row("obs-B")["prov:alternateOf"]={"@id":"obs-A"}
        self.assertEqual(self.pair("card-D","card-G")["state"],"unresolved")
    def test_root_family_missing_not_new_independent_root(self):
        self.row("obs-B").pop("mr:family")
        self.assertEqual(self.pair("card-D","card-G")["state"],"unresolved")
    def test_dependency_reference_malformed_is_pending(self):
        self.row("card-G")["prov:wasDerivedFrom"]="obs-B"
        self.assertEqual(self.pair("card-D","card-G")["state"],"unresolved")
    def test_unsupported_context_and_duplicate_id_fail(self):
        d=deepcopy(self.fixture)
        d["@context"]["prov"]="https://untrusted.invalid/fake/"
        with self.assertRaises(ValueError):
            audit(d)
        self.fixture["@graph"].append(deepcopy(self.row("obs-A")))
        with self.assertRaises(ValueError):
            audit(self.fixture)

if __name__=="__main__":
    unittest.main(verbosity=2)