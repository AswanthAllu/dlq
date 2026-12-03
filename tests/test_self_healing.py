import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import self_healing


class TestSelfHealingAssessment(unittest.TestCase):
    def test_transient_available_queue_is_candidate_but_not_executable(self):
        message = {"reasonCode": 2009, "failureClass": "Transient", "hasDlh": True, "msgId": "ABC"}
        probe = {"status": "AVAILABLE", "exists": True, "queue": "TARGET"}
        with patch("self_healing.duplicate_check.verify", return_value="unique"):
            plan = self_healing.build_recovery_plan(message, probe)
        self.assertEqual(plan["action"], "RECOVERY_CANDIDATE")
        self.assertFalse(plan["executionEnabled"])
        self.assertFalse(plan["liveActionPerformed"])

    def test_2085_is_hold_even_if_probe_says_available(self):
        message = {"reasonCode": 2085, "failureClass": "Configuration", "hasDlh": True, "targetQueue": "TARGET", "msgId": "ABC"}
        probe = {"status": "AVAILABLE", "exists": True}
        with patch("self_healing.duplicate_check.verify", return_value="unique"):
            plan = self_healing.build_recovery_plan(message, probe)
        self.assertEqual(plan["action"], "HOLD")

    def test_duplicate_blocks_candidate(self):
        message = {"reasonCode": 2009, "failureClass": "Transient", "hasDlh": True, "msgId": "ABC"}
        probe = {"status": "AVAILABLE", "exists": True}
        with patch("self_healing.duplicate_check.verify", return_value="duplicate"):
            plan = self_healing.build_recovery_plan(message, probe)
        self.assertEqual(plan["duplicateStatus"], "duplicate")
        self.assertTrue(any("duplicate" in item for item in plan["blockers"]))


if __name__ == "__main__":
    unittest.main()
