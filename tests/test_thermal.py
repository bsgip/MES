import pytest
from mes.domain import thermal


def test_ThermalLoad_construction():
    # Connect a gas load and source together
    load = thermal.ThermalLoad(name="pre_heater")
    assert load.name == "pre_heater"
    assert isinstance(load.uid, str)
    assert load.commodity == "thermal"
    assert len(load.ports) == 1
    assert load.ports[0].commodity == "thermal"
    assert load.ports[0].flow_direction == 1

def test_ThermalSource_construction():
    source = thermal.ThermalSource(name="supercomputer")
    assert source.name == "supercomputer"
    assert isinstance(source.uid, str)
    assert source.commodity == "thermal"
    assert len(source.ports) == 1
    assert source.ports[0].commodity == "thermal"
    assert source.ports[0].flow_direction == 2

def test_ThermalLine_construction():
    line = thermal.ThermalLine(name="thermal_pipe")
    assert line.name == "thermal_pipe"
    assert isinstance(line.uid, str)
    assert line.commodity == "thermal"
    assert len(line.ports) == 2
    assert line.ports[0].commodity == "thermal"
    assert line.ports[1].commodity == "thermal"
    assert line.ports[0].flow_direction == 3
    assert line.ports[1].flow_direction == 3

def test_connection_construction():
    load = thermal.ThermalLoad(name="pre_heater")
    source = thermal.ThermalSource(name="thermal_pipe")
    connection = load.connect_to(source)

    assert connection.asset1 == load
    assert connection.asset2 == source
    assert isinstance(connection.p1, thermal.ThermalPort)
    assert isinstance(connection.p2, thermal.ThermalPort)

def test_connection_flow_mismatch():
    load1 = thermal.ThermalLoad(name="pre_heater1")
    load2 = thermal.ThermalLoad(name="pre_heater2")
    source1 = thermal.ThermalSource(name="supercomputer")
    source2 = thermal.ThermalSource(name="supercomputer")

    with pytest.raises(Exception) as e_info:
        load1.connect_to(load2)

    with pytest.raises(Exception) as e_info:
        source1.connect_to(source2)