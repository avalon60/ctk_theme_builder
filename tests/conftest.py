"""Initialise isolated application state for the pytest suite."""
# Author: Clive Bostock
# Date: 2026-12-18
# Description: Bootstrap application state in a temporary test home.

import os
import sys
import tempfile
from pathlib import Path


_TEST_HOME = tempfile.mkdtemp(prefix="ctk-tb-pytest-home-")
os.environ["HOME"] = _TEST_HOME
os.environ["USERPROFILE"] = _TEST_HOME

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Bootstrap only the isolated test home before model imports read preferences.
from ctk_tb.runtime_init import initialise_runtime_state

initialise_runtime_state()
