import unittest

import harness
import judge_agreement


class HarnessTests(unittest.TestCase):
    def test_correct_output_passes(self):
        case = {"id": "c", "request": "r", "expected_tool": "get_price",
                "expected_args": {"product_id": "SKU-1"}}
        result = harness.score_case(case, {"tool": "get_price", "args": {"product_id": "sku-1"}})
        self.assertTrue(result["passed"])

    def test_wrong_argument_fails(self):
        case = {"id": "c", "request": "r", "expected_tool": "add_to_cart",
                "expected_args": {"product_id": "SKU-1", "quantity": 2}}
        result = harness.score_case(case, {"tool": "add_to_cart",
                                           "args": {"product_id": "SKU-1", "quantity": 1}})
        self.assertFalse(result["passed"])
        self.assertEqual(result["wrong_args"], ["quantity"])

    def test_crashing_agent_counts_as_failure(self):
        def broken(_request):
            raise RuntimeError("boom")
        cases = [{"id": "c", "request": "r", "expected_tool": None, "expected_args": {}}]
        report = harness.run(cases, broken)
        self.assertEqual(report["passed"], 0)

    def test_release_gate_exit_code(self):
        self.assertEqual(harness.main(["--min-pass-rate", "1.0"]), 1)
        self.assertEqual(harness.main(["--min-pass-rate", "0.5"]), 0)


class JudgeTests(unittest.TestCase):
    def test_perfect_agreement(self):
        rows = [{"case_id": "1", "human": "pass", "judge": "pass"},
                {"case_id": "2", "human": "fail", "judge": "fail"}]
        result = judge_agreement.agreement(rows)
        self.assertEqual(result["agreement"], 1.0)
        self.assertEqual(result["kappa"], 1.0)

    def test_lenient_judge_is_listed(self):
        rows = [{"case_id": "1", "human": "fail", "judge": "pass"},
                {"case_id": "2", "human": "pass", "judge": "pass"}]
        self.assertEqual(judge_agreement.agreement(rows)["judge_too_lenient"], ["1"])


if __name__ == "__main__":
    unittest.main()
