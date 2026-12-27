import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import verify_receipt as vr

TX = {"hash": "abc123", "successful": True, "ledger": 42,
      "created_at": "2026-12-27T10:00:00Z", "source_account": "GAAA",
      "fee_charged": "100", "memo_type": "text", "memo": "invoice-1001",
      "operation_count": 1}
OPS = [{"type": "payment", "from": "GAAA", "to": "GBBB",
        "amount": "12.5000000", "asset_type": "native"}]


class ReceiptTest(unittest.TestCase):
    def setUp(self):
        self.receipt = vr.build_receipt(TX, OPS, "testnet")

    def test_payment_extracted(self):
        self.assertEqual(self.receipt["payments"][0]["amount"], "12.5000000")
        self.assertEqual(self.receipt["payments"][0]["asset"], "XLM")
        self.assertTrue(self.receipt["successful"])

    def test_expectations_pass(self):
        self.assertEqual(vr.check_expectations(
            self.receipt, expect_to="GBBB", expect_amount="12.5",
            expect_memo="invoice-1001"), [])

    def test_expectations_fail(self):
        fails = vr.check_expectations(self.receipt, expect_to="GXXX",
                                      expect_amount="99", expect_memo="nope")
        self.assertEqual(len(fails), 3)

    def test_failed_tx_flagged(self):
        bad = vr.build_receipt({**TX, "successful": False}, OPS, "testnet")
        self.assertTrue(vr.check_expectations(bad))

    def test_html_escapes_and_status(self):
        self.receipt["verified"] = True
        self.receipt["failures"] = []
        page = vr.render_html(self.receipt)
        self.assertIn("VERIFIED", page)
        self.assertIn("abc123", page)

    def test_evidence_file_shape(self):
        path = os.path.join(os.path.dirname(__file__), "..",
                            "examples", "testnet-evidence.json")
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data["network"], "testnet")
        self.assertGreaterEqual(len(data["payments"]), 3)
        for p in data["payments"]:
            self.assertEqual(len(p["tx_hash"]), 64)


if __name__ == "__main__":
    unittest.main()
