"""The recovery coordinator path exposes no scientific dispatcher."""
import contextlib
import io
import unittest
from unittest.mock import patch
import recover_reviewer_round2_d_stage1_accounting_v1 as cli


class RecoveryInterface(unittest.TestCase):
    def test_only_three_accounting_stages(self):
        for stage in ("verify", "adopt", "status"):
            self.assertEqual(cli.parser().parse_args(["--stage", stage]).stage, stage)

    def test_no_scientific_stages(self):
        for stage in ("collection", "training", "inference", "analysis", "seal", "resume", "D1_VALIDATION_COLLECTION"):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                cli.parser().parse_args(["--stage", stage])

    def test_no_seed_override(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            cli.parser().parse_args(["--stage", "adopt", "--seed", "14129"])

    def test_no_authority_override(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            cli.parser().parse_args(["--stage", "adopt", "--authority", "arbitrary.yaml"])

    def test_no_output_override(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            cli.parser().parse_args(["--stage", "verify", "--output", "other.json"])

    def test_no_process_absence_override(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            cli.parser().parse_args(["--stage", "verify", "--assume-process-absent"])

    def test_dispatch_verify_only(self):
        with patch.object(cli, "verify", return_value={"status": "synthetic"}) as check, \
             patch.object(cli, "adopt", side_effect=AssertionError("No adoption")), \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(["--stage", "verify"]), {"status": "synthetic"})
            check.assert_called_once_with()

    def test_dispatch_status_only(self):
        with patch.object(cli, "status", return_value={"execution_permit": False}) as check, \
             patch.object(cli, "adopt", side_effect=AssertionError("No adoption")), \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(cli.main(["--stage", "status"])["execution_permit"])
            check.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
