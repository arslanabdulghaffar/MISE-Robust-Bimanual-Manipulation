#!/usr/bin/env python3
"""D2 institutional-backup route; separate approved scientific authority required."""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'scripts'))
from mise.reviewer_round2_d2_worker_institutional_backup_v2 import main
from mise.reviewer_round2_d2_institutional_backup_readiness_v2 import D2
if __name__ == '__main__':
    main(D2)
