"""Financial boundary regressions, including numeric and string legacy JSON."""
import json
from decimal import Decimal, localcontext
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend/app/services"))
from reversal_amount import InvalidJobPayload, encode_payload, read_payload, reversal_amount


class WorkerAmounts(unittest.TestCase):
    def test_large_paise_end_to_end(self):
        for side in ("AR_REVERSAL","AP_REVERSAL"):
            amount="90071992547409.93"
            payload={"allocation_id":1,"reversed_amount":Decimal(amount),"reason":"Correction"}
            result=read_payload(side,encode_payload(side,payload))
            self.assertEqual(result["reversed_amount"], Decimal(amount))
            self.assertIsInstance(payload["reversed_amount"], Decimal)

    def test_old_numeric_json(self):
        for raw in ['{"reversed_amount":9999999999999999.99}','{"reversed_amount":"9999999999999999.99"}']:
            self.assertEqual(read_payload("AR_REVERSAL",raw)["reversed_amount"],Decimal("9999999999999999.99"))

    def test_single_paisa_and_whole_rupee(self):
        for raw in (1,1.0,"1","1.000",Decimal("1.00")):
            self.assertEqual(str(reversal_amount(raw)),"1.00")
        self.assertEqual(reversal_amount("1E-2"),Decimal("0.01"))

    def test_sub_paise_never_rounded(self):
        for value in ("1.001","1.000000000000000000000000000000001","1e-30000"):
            with self.assertRaises(InvalidJobPayload): reversal_amount(value)

    def test_nonmonetary_values(self):
        for value in ("0",0,-1,True,None,[],{},"x","NaN","Infinity","10000000000000000"):
            with self.assertRaises(InvalidJobPayload): reversal_amount(value)

    def test_bad_legacy_jobs(self):
        for raw in ('null','1','[]','{}','{','{"reversed_amount":true}'):
            with self.assertRaises(InvalidJobPayload): read_payload("AP_REVERSAL",raw)

    def test_checkpoint_payload_preserved(self):
        old={"transition_id":"x"}
        self.assertEqual(json.loads(encode_payload("TRANSITION_CHECKPOINT",old)),old)
        self.assertEqual(read_payload("TRANSITION_CHECKPOINT",old),old)

    def test_low_decimal_context_precision(self):
        with localcontext() as ctx:
            ctx.prec=5
            self.assertEqual(str(reversal_amount("9999999999999999.99")),"9999999999999999.99")


if __name__=="__main__":unittest.main()
