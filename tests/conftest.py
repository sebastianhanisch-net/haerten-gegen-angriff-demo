"""Gemeinsame Fixtures: das Lehrnetz mit drei Wegen, an dem jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from hga_graph import make_three_ways  # noqa: E402


@pytest.fixture
def drei():
    """Lehrnetz: s=0, a=1, b=2, c=3, t=4. Weg 1 = Kanten 0,1 (2+2), Weg 2 = Kanten 2,3 (2+2), Weg 3 = Kanten 4,5 (3+3). Verzögerung 10 je Kante, L0 = 4."""
    return make_three_ways(), [10] * 6
