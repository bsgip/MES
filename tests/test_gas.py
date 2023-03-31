import constants
import pytest

from mes.domain import gas
from mes.domain.base import Connection as BaseConnection


gas_domain_object_attrs = list(gas.GasDomainObject.schema()['properties'])

def test_gas_load_construction():
    # Connect a gas load and source together
    gas_load_attrs = list(gas.GasLoad.schema()['properties'])
    load = gas.GasLoad(name="boiler")
    assert load.name == "boiler"
    assert isinstance(load.uid, str)
    assert load.commodity == "natural_gas"
    assert len(load.ports) == 1
    assert load.ports[0].commodity == "natural_gas"
    assert load.ports[0].flow_direction == 1
    for attr in gas_load_attrs:
        assert hasattr(load, attr)


def test_gas_source_construction():
    gas_source_attrs = list(gas.GasSource.schema()['properties'])
    source = gas.GasSource(name="gas_tank")
    assert source.name == "gas_tank"
    assert isinstance(source.uid, str)
    assert source.commodity == "natural_gas"
    assert len(source.ports) == 1
    assert source.ports[0].commodity == "natural_gas"
    assert source.ports[0].flow_direction == 2
    for attr in gas_source_attrs:
        assert hasattr(source, attr)


def test_gas_line_construction():
    gas_line_attrs = list(gas.GasLine.schema()['properties'])
    line = gas.GasLine(name="big_pipe")
    assert line.name == "big_pipe"
    assert isinstance(line.uid, str)
    assert line.commodity == "natural_gas"
    assert len(line.ports) == 2
    assert line.ports[0].commodity == "natural_gas"
    assert line.ports[1].commodity == "natural_gas"
    assert line.ports[0].flow_direction == 3
    assert line.ports[1].flow_direction == 3
    for attr in gas_line_attrs:
        assert hasattr(line, attr)


def test_gas_grid_construction():
    grid = gas.GasGrid(name="grid")
    assert grid.name == "grid"
    assert isinstance(grid.uid, str)
    assert grid.commodity == "natural_gas"
    assert len(grid.ports) == 2
    assert grid.ports[0].commodity == "natural_gas"
    assert grid.ports[0].flow_direction == 1
    assert grid.ports[1].commodity == "natural_gas"
    assert grid.ports[1].flow_direction == 2
    for attr in gas_domain_object_attrs:
        assert hasattr(grid, attr)


def test_gas_connector_construction():
    con = gas.GasConnector(name="connector")
    assert con.name == "connector"
    assert isinstance(con.uid, str)
    assert con.commodity == "natural_gas"
    assert len(con.ports) == 2
    assert con.ports[0].commodity == "natural_gas"
    assert con.ports[0].flow_direction == 3
    assert con.ports[1].commodity == "natural_gas"
    assert con.ports[1].flow_direction == 3
    for attr in gas_domain_object_attrs:
        assert hasattr(con, attr)


def test_connection_construction():
    load = gas.GasLoad(name="boiler")
    source = gas.GasSource(name="gas_tank")
    connection = BaseConnection(asset1=load,
                                asset2=source,
                                p1=load.ports[0],
                                p2=source.ports[-1])
    for attr in constants.port_attrs:
        assert hasattr(connection.p1, attr)
    for attr in constants.port_attrs:
        assert hasattr(connection.p2, attr)
    assert connection.asset1 == load
    assert connection.asset2 == source


def test_connection_flow_mismatch():
    load1 = gas.GasLoad(name="boiler1")
    load2 = gas.GasLoad(name="boiler2")
    source1 = gas.GasSource(name="tank1")
    source2 = gas.GasSource(name="tank2")

    with pytest.raises(Exception) as e_info:
        BaseConnection(asset1=load1,
                       asset2=load2,
                       p1=load1.ports[0],
                       p2=load2.ports[-1])
    assert e_info

    with pytest.raises(Exception) as e_info:
        BaseConnection(asset1=source1,
                       asset2=source2,
                       p1=source1.ports[0],
                       p2=source2.ports[-1])
    assert e_info


def test_connection_to_grid():
    load = gas.GasLoad(name="boiler")
    grid = gas.GasGrid(name="grid")
    connection = BaseConnection(asset1=load,
                                asset2=grid,
                                p1=load.ports[0],
                                p2=grid.ports[-1])
    for attr in constants.port_attrs:
        assert hasattr(connection.p1, attr)
    for attr in constants.port_attrs:
        assert hasattr(connection.p2, attr)
    assert connection.asset1 == load
    assert connection.asset2 == grid


def test_connection_lines_to_connector():
    """Connect 3 lines to a connector in a t-junction"""
    connector = gas.GasConnector(name="connector", number_of_ports=3)
    line1 = gas.GasLine(name="line1")
    line2 = gas.GasLine(name="line2")
    line3 = gas.GasLine(name="line3")

    connection1 = BaseConnection(asset1=connector,
                                asset2=line1,
                                p1=connector.ports[0],
                                p2=line1.ports[-1])
    connection2 = BaseConnection(asset1=connector,
                                asset2=line2,
                                p1=connector.ports[0],
                                p2=line2.ports[-1])
    connection3 = BaseConnection(asset1=connector,
                                asset2=line3,
                                p1=connector.ports[0],
                                p2=line3.ports[-1])

    for attr in constants.port_attrs:
        assert hasattr(connection1.p1, attr)
    for attr in constants.port_attrs:
        assert hasattr(connection1.p2, attr)
    for attr in constants.port_attrs:
        assert hasattr(connection2.p1, attr)
    for attr in constants.port_attrs:
        assert hasattr(connection2.p2, attr)
    for attr in constants.port_attrs:
        assert hasattr(connection3.p1, attr)
    for attr in constants.port_attrs:
        assert hasattr(connection3.p2, attr)
    assert connection1.asset1 == connector
    assert connection1.asset2 == line1
    assert connection2.asset1 == connector
    assert connection2.asset2 == line2
    assert connection3.asset1 == connector
    assert connection3.asset2 == line3
