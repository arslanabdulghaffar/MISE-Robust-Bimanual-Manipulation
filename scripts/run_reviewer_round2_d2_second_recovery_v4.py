#!/usr/bin/env python3
"""Guarded single second-recovery suffix of the frozen D2 matrix."""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'scripts')]
from mise.reviewer_round2_d2_second_recovery_worker_v4 import main
from mise.reviewer_round2_d2_second_recovery_readiness_v4 import D2
if __name__ == '__main__':
    main(D2)
