from collections import Counter

import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pytest

from mes import network
from mes.domain import commodity_transformer, electrical, gas, thermal
from mes.domain.configuration import Commodity, Phase, PortFlow
from tests import constants


def test_network_object_build():
    source = gas.GasSource()
    load = gas.GasLoad()
    conn = source.connect_to(load)
    netw = network.MESNetwork(nodes=[source, load], connections=[conn])


def test_network_object_build_connection_error():
    # If no connections are defined, _check_all_ports_have_connections should throw an error
    source = gas.GasSource()
    load = gas.GasLoad()

    with pytest.raises(Exception) as e_info:
        netw = network.MESNetwork(nodes=[source, load], connections=[])
    assert e_info


def test_network_object_build_one_to_many():
    # If no connections are defined, _check_all_ports_have_connections should throw an error
    source = gas.GasSource()
    load = gas.GasLoad()
    conn1 = source.connect_to(load)
    conn2 = source.connect_to(load)

    # If one to one is false, one to many connections are allowed
    netw = network.MESNetwork(
        nodes=[source, load], connections=[conn1, conn2], ports_one_to_one=False
    )

    # If one to one is true, one to many connections are not allowed

    with pytest.raises(Exception) as e_info:
        netw = network.MESNetwork(
            nodes=[source, load], connections=[conn1, conn2], ports_one_to_one=True
        )
    assert e_info


def test_build_btm_network():
    inverter_ports = [
        electrical.ElectricalPort(
            name="inverter_to_grid_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Both,
        ),
        electrical.ElectricalPort(
            name="inverter_to_house_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Export,
        ),
        electrical.ElectricalPort(
            name="inverter_to_solar_port",
            commodity=Commodity.DC,
            flow_direction=PortFlow.Import,
        ),
        electrical.ElectricalPort(
            name="inverter_to_battery_port",
            commodity=Commodity.DC,
            flow_direction=PortFlow.Both,
        ),
    ]

    grid = electrical.ElectricalGrid()
    inverter = commodity_transformer.Inverter(ports=inverter_ports)
    solar = electrical.PV()
    house = electrical.ElectricalLoad()
    battery = electrical.ElectricBattery()

    inverter_grid_conn = inverter.connect_to(
        grid, self_port=inverter.ports_name_dict["inverter_to_grid_port"]
    )
    inverter_solar_conn = inverter.connect_to(
        solar, self_port=inverter.ports_name_dict["inverter_to_solar_port"]
    )
    inverter_house_conn = inverter.connect_to(
        house, self_port=inverter.ports_name_dict["inverter_to_house_port"]
    )
    inverter_battery_conn = inverter.connect_to(
        battery, self_port=inverter.ports_name_dict["inverter_to_battery_port"]
    )

    btm_network = network.MESNetwork(
        nodes=[grid, inverter, solar, house, battery],
        connections=[
            inverter_grid_conn,
            inverter_solar_conn,
            inverter_house_conn,
            inverter_battery_conn,
        ],
    )

    assert isinstance(btm_network.nodes, list)
    assert isinstance(btm_network.connections, list)
    assert len(btm_network.nodes) == 5
    assert len(btm_network.connections) == 4
    assert isinstance(btm_network.graph, nx.Graph)

    # Check the set of port flows are valid, ie n(both) - abs(n(import) - n(export)) >= 0
    port_flows = [
        port.flow_direction for node in btm_network.nodes for port in node.ports
    ]
    port_flows_freq = Counter(port_flows)
    assert port_flows_freq[3] - np.abs(port_flows[1] - port_flows_freq[2]) >= 0
