import constants
import pytest

from mes.domain import electrical
from mes.domain.configuration import Units


def test_electrical_line_units_are_correct():
    eline = electrical.ElectricalLine(name="line",
                                      v_base=(10, Units.V),
                                      rating_va=(10e10, Units.VA),
                                      rating_a=(1.2e4, Units.A),
                                      )
    assert eline.v_base == (10, Units.V)
    assert eline.rating_va == (10e10, Units.VA)
    assert eline.rating_a == (1.2e4, Units.A)

