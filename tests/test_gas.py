import pytest
from mes.domain import gas


def test_GasLoad_construction():
    # Connect a gas load and source together
    load = gas.GasLoad(name="boiler")
    assert load.name == "boiler"
    assert isinstance(load.uid, str)
    assert load.commodity == "natural_gas"
    assert len(load.ports) == 1
    assert load.ports[0].commodity == "natural_gas"
    assert load.ports[0].flow_direction == 1

def test_GasSource_construction():
    source = gas.GasSource(name="gas_tank")
    assert source.name == "gas_tank"
    assert isinstance(source.uid, str)
    assert source.commodity == "natural_gas"
    assert len(source.ports) == 1
    assert source.ports[0].commodity == "natural_gas"
    assert source.ports[0].flow_direction == 2

def test_GasLine_construction():
    line = gas.GasLine(name="big_pipe")
    assert line.name == "big_pipe"
    assert isinstance(line.uid, str)
    assert line.commodity == "natural_gas"
    assert len(line.ports) == 2
    assert line.ports[0].commodity == "natural_gas"
    assert line.ports[1].commodity == "natural_gas"
    assert line.ports[0].flow_direction == 3
    assert line.ports[1].flow_direction == 3

def test_GasGrid_construction():
    grid = gas.GasGrid(name="grid")
    assert grid.name == "grid"
    assert isinstance(grid.uid, str)
    assert grid.commodity == "natural_gas"
    assert len(grid.ports) == 2
    assert grid.ports[0].commodity == "natural_gas"
    assert grid.ports[0].flow_direction == 1
    assert grid.ports[1].commodity == "natural_gas"
    assert grid.ports[1].flow_direction == 2

def test_connection_construction():
    load = gas.GasLoad(name="boiler")
    source = gas.GasSource(name="gas_tank")
    connection = load.connect_to(source)

    assert connection.asset1 == load
    assert connection.asset2 == source
    assert isinstance(connection.p1, gas.GasPort)
    assert isinstance(connection.p2, gas.GasPort)

def test_connection_flow_mismatch():
    load1 = gas.GasLoad(name="boiler1")
    load2 = gas.GasLoad(name="boiler2")
    source1 = gas.GasSource(name="tank1")
    source2 = gas.GasSource(name="tank2")

    with pytest.raises(Exception) as e_info:
        load1.connect_to(load2)
        source1.connect_to(source2)


def test_connection_to_grid():
    load = gas.GasLoad(name="boiler")
    grid = gas.GasGrid(name="grid")

    connection = load.connect_to(grid, self_port=load.ports[0], to_port=grid.ports[1])

    assert connection.asset1 == load
    assert connection.asset2 == grid
    assert isinstance(connection.p1, gas.GasPort)
    assert isinstance(connection.p2, gas.GasPort)