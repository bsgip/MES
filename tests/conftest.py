import pytest

from mes import network
from mes.domain import commodity_transformer, electrical, gas
from mes.domain.base import Connection as BaseConnection
from mes.domain.configuration import Commodity, PortFlow


@pytest.fixture
def simple_btm_network_all_connections():
    connection_point = electrical.ElectricalBus()
    grid = electrical.ElectricalGrid()
    inverter = commodity_transformer.Inverter()
    solar = electrical.PV()
    house = electrical.ElectricalLoad()
    battery = electrical.ElectricBattery()

    nodes = [connection_point, grid, inverter, solar, house, battery]

    # Define connected assets
    connections = [
        (grid, connection_point),
        (connection_point, house),
        (connection_point, inverter),
        (inverter, solar),
        (inverter, battery),
    ]

    # Use the network builder to do the work for us
    builder = network.MESNetworkBuilder()
    mes_network = builder.build_network(nodes=nodes, connections=connections)
    return mes_network.nodes, mes_network.connections


@pytest.fixture
def simple_btm_network_with_missing_connections(simple_btm_network_all_connections):
    nodes, connections = simple_btm_network_all_connections
    return nodes, connections[:-2]  # Remove the last two connections


@pytest.fixture
def simple_gas_network_with_duplicated_connections():
    source_ports = [gas.GasPort(name="source_to_load_port", commodity=Commodity.Gas, flow_direction=PortFlow.Export)]
    load_ports = [gas.GasPort(name="load_to_source_port", commodity=Commodity.Gas, flow_direction=PortFlow.Import)]
    source = gas.GasSource(ports=source_ports)
    load = gas.GasLoad(ports=load_ports)
    connection_1 = BaseConnection(
        asset1=source,
        asset2=load,
        p1=source.ports_name_dict["source_to_load_port"],
        p2=load.ports_name_dict["load_to_source_port"],
    )
    connection_2 = BaseConnection(
        asset1=source,
        asset2=load,
        p1=source.ports_name_dict["source_to_load_port"],
        p2=load.ports_name_dict["load_to_source_port"],
    )

    nodes = [source, load]
    connections = [connection_1, connection_2]
    return nodes, connections


@pytest.fixture
def simple_gas_network_with_all_connections(simple_gas_network_with_duplicated_connections):
    nodes, connections = simple_gas_network_with_duplicated_connections
    return nodes, connections[:-1]  # Remove the duplicated connection


@pytest.fixture
def simple_gas_network_with_missing_connections(simple_gas_network_with_duplicated_connections):
    nodes, connections = simple_gas_network_with_duplicated_connections
    return nodes, []
