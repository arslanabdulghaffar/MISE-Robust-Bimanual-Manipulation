"""Guarded fixed D1 annotation-first response grid; never analysis."""
import sys
sys.dont_write_bytecode = True

import os
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from mise.reviewer_round2_d1_institutional_backup_readiness_v2 import D1
from mise.reviewer_round2_d1_worker_institutional_backup_v2 import main

if __name__ == '__main__':
    main(D1)
