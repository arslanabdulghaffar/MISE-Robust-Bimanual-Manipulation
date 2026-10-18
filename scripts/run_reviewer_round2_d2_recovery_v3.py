#!/usr/bin/env python3
"""Guarded single remaining-suffix recovery of the frozen D2 matrix."""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'scripts')]
from mise.reviewer_round2_d2_recovery_worker_v3 import main
from mise.reviewer_round2_d2_recovery_readiness_v3 import D2
if __name__ == '__main__':
    main(D2)
