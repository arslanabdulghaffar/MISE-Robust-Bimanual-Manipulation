"""Guarded fixed D2 after annotation freeze; no early-sequencing exception."""
import sys
sys.dont_write_bytecode = True

import os
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from mise.reviewer_round2_d_execution_readiness_v1 import D2
from mise.reviewer_round2_d_worker_annotation_first_v1 import main

if __name__ == '__main__':
    main(D2)
