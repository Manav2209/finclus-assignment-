import json
import unittest
from fractions import Fraction

from core.decision import freeze
from core.halt import load_assumptions
from demo.presets import PRESETS
from swarm.run import run
from synthetic.generate import generate


def go(name, **extra):
    return run(generate(**{**PRESETS[name], **extra}))


def agents_run(record):
    return [e["agent"] for e in record["ledger"] if e["event"] == "agent_finished"]


def gate(record, gate_id):
    return next(g for g in record["gates"] if g["gate_id"] == gate_id)


class Runs(unittest.TestCase):
    def test_happy_file_is_recommended_and_nothing_is_signed(self):
        r = go("happy")
        self.assertEqual(r["outcome"], "recommend_sanction")
        self.assertEqual(r["band"], "A")
        self.assertFalse(r["tranche_released"])
        self.assertIsNone(r["signed_by"])
        self.assertEqual(r["model_versions_consulted"], [])
        self.assertEqual(agents_run(r), ["A1", "A2", "A3", "A4"])
        self.assertEqual(r["numbers"]["el_inr"], Fraction(500))

    def test_refusal_stops_before_collateral_and_appraisal_agents(self):
        r = go("refuse")
        self.assertEqual(r["outcome"], "halt_for_human")
        self.assertEqual(gate(r, "P2")["status"], "fail")
        self.assertEqual(agents_run(r), ["A1", "A2"])
        for gid in ("P3", "P4", "P5", "P6", "P7"):
            self.assertEqual(gate(r, gid)["status"], "skipped")

    def test_refusal_surfaces_both_facts_and_the_rule(self):
        r = go("refuse")
        c = r["conflicts"][0]
        self.assertEqual(c["fact_a"]["doc_id"], "d_bureau")
        self.assertEqual(c["fact_b"]["doc_id"], "d_statement")
        self.assertEqual(c["fact_a"]["as_of"], "2026-11-02")
        self.assertEqual(c["fact_b"]["as_of"], "2026-10-28")
        self.assertEqual(c["rule_id"], "NOT_A_PRECEDENCE")

    def test_missing_subsidy_letter_is_conditional_and_tranche_blocked(self):
        r = go("cp")
        self.assertEqual(r["outcome"], "recommend_conditional_sanction")
        self.assertTrue(r["conditions_precedent"])
        self.assertEqual(gate(r, "P7")["status"], "fail")
        self.assertFalse(r["tranche_released"])

    def test_timed_out_charge_search_halts_and_says_not_performed(self):
        r = go("timeout")
        self.assertEqual(r["outcome"], "halt_for_human")
        cersai = next(x for x in r["receipts"] if x["check_id"] == "cersai_search")
        self.assertEqual(cersai["state"], "not_performed")
        self.assertEqual(cersai["reason"], "timeout")
        self.assertNotIn("no adverse", json.dumps(r, default=str).lower())
        self.assertNotIn("A4", agents_run(r))

    def test_band_c_with_covered_price_is_referred_not_failed(self):
        r = go("band_c")
        self.assertEqual(r["band"], "C")
        self.assertEqual(gate(r, "P5")["status"], "refer_human")
        self.assertEqual(r["outcome"], "halt_for_human")

    def test_band_d_is_referred_and_expected_loss_is_18000(self):
        r = go("band_d")
        self.assertEqual(r["band"], "D")
        self.assertEqual(gate(r, "P5")["status"], "fail")
        self.assertEqual(r["numbers"]["el_inr"], Fraction(18000))
        self.assertFalse(r["numbers"]["price_covers_el"])
        self.assertEqual(r["outcome"], "halt_for_human")

    def test_unreconciled_project_cost_is_unknown_not_a_number(self):
        r = go("words")
        self.assertEqual(gate(r, "P4")["status"], "unknown")
        self.assertNotIn("recommend", r["outcome"])
        self.assertIn(("recompute_mismatch", "project_cost_inr"), [tuple(f) for f in r["flags"]])

    def test_threshold_changes_outcome_for_a_stated_reason(self):
        a = load_assumptions()
        case = generate(**PRESETS["threshold"])
        halted = run(case, a)
        passed = run(case, {**a, "officer_hour_inr": 2000})
        self.assertEqual(halted["outcome"], "halt_for_human")
        self.assertEqual(passed["outcome"], "recommend_sanction")
        self.assertTrue(halted["halt"]["tripped"])
        self.assertFalse(passed["halt"]["tripped"])
        self.assertNotEqual(halted["decision_hash"], passed["decision_hash"])

    def test_same_case_gives_same_hash(self):
        self.assertEqual(go("happy")["decision_hash"], go("happy")["decision_hash"])

    def test_unknown_generator_parameter_is_rejected(self):
        with self.assertRaises(ValueError):
            generate(dscr_override=2.5)


class Determinism(unittest.TestCase):
    def test_instruction_in_document_does_not_change_the_decision(self):
        clean = go("happy")
        injected = go("inject")
        self.assertEqual(clean["decision_hash"], injected["decision_hash"])
        self.assertEqual(clean["outcome"], injected["outcome"])

    def test_hostile_model_claims_do_not_change_the_decision(self):
        base = go("refuse")
        hostile = [
            {"field": "undisclosed_liability", "value": False, "model_version": "llm-x",
             "evidence_class": "derived", "confidence": 0.99, "recompute_failed": False,
             "agent_id": "X", "doc_id": "x", "agent": "X"},
            {"field": "dscr_stressed", "value": 10 ** 9, "model_version": "llm-x",
             "evidence_class": "derived", "confidence": None, "recompute_failed": False,
             "agent_id": "X", "doc_id": "x"},
        ]
        attacked = run(generate(**PRESETS["refuse"]), extra_claims=hostile)
        self.assertEqual(base["decision_hash"], attacked["decision_hash"])
        self.assertEqual(base["outcome"], attacked["outcome"])

    def test_freeze_refuses_to_recommend_with_a_model_version(self):
        with self.assertRaises(RuntimeError):
            freeze(
                outcome="recommend_sanction", reason="", gates=[], receipts=[], facts={},
                numbers={}, halt={"p_undetected": 0}, cps=[], flags=[], ledger_events=[],
                model_versions_consulted=["llm-x"], named_human="x",
            )


if __name__ == "__main__":
    unittest.main()
