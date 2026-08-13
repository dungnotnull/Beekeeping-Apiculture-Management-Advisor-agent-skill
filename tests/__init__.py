"""Test suite for the Beekeeping & Apiculture Management Advisor runtime.

Run with:  python -m unittest discover -s tests
or:        python -m unittest discover -s tests -v

Stdlib only (unittest). Tests exercise config, jsonschema, tools, router, guardrails,
references, knowledge brain, hooks, LLM fallback, and the end-to-end runner.
"""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("BEEKEEP_LOG_LEVEL", "ERROR")  # keep test output quiet
