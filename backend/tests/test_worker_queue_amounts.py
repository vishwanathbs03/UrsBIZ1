"""Exercise the real claim/dispatch/ack method with a synthetic queue row and fake I/O."""
import unittest
from decimal import Decimal
from unittest.mock import MagicMock, patch
from app.services.audit_worker_service import AuditWorkerService as Worker, WorkerContextEncryption


class QueueAmounts(unittest.TestCase):
    def claim(self, raw, kind="AR_REVERSAL"):
        engine = MagicMock()
        select = engine.connect.return_value.__enter__.return_value.execute.return_value
        select.fetchone.return_value = (7, "job_example", 10, kind, "operation", "context", raw, 0, 3)
        with patch.object(WorkerContextEncryption, "decrypt_envelope", return_value="dummy"), \
             patch.object(Worker,"execute_reversal",return_value=123) as execute, \
             patch.object(Worker,"_finish_claim",return_value=True) as ack:
            result = Worker.claim_and_process_job(engine, "unused","unused",None)
        self.assertIn("CAST(payload_json AS TEXT)",str(engine.connect.return_value.__enter__.return_value.execute.call_args_list[0].args[0]))
        self.assertEqual(ack.call_args.kwargs["attempt"],1)
        return result, execute, ack

    def test_customer_and_supplier_dispatch(self):
        raw='{"allocation_id":1,"reversed_amount":90071992547409.93,"reason":"Check invoice"}'
        for side in ("AR_REVERSAL","AP_REVERSAL"):
            result,execute,ack=self.claim(raw,side)
            self.assertEqual(result["result"]["reversal_id"],123)
            self.assertEqual(execute.call_args.kwargs["reversed_amount"],Decimal("90071992547409.93"))
            self.assertEqual(ack.call_args.kwargs["status"],"COMPLETED")

    def test_invalid_amount_never_dispatched(self):
        for raw in ('{"reversed_amount":0.001}', 'null', '"old-invalid-row"', '{"allocation_id":1}'):
            result,execute,ack=self.claim(raw)
            execute.assert_not_called()
            self.assertEqual(result["status"],"FAILED")
            self.assertEqual(ack.call_args.kwargs["error"],"InvalidJobPayload")
            self.assertIsNone(ack.call_args.kwargs["result"])


if __name__ == "__main__":
    unittest.main()
