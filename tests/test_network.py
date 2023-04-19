import pytest

from mes import network
from mes.domain import commodity_transformer, electrical, gas, thermal
from mes.domain.configuration import Commodity

#
#
# def test_network_object_build():
#     source = gas.GasSource()
#     load = gas.GasLoad()
#     conn = BaseConnection(asset1=source,
#                           asset2=load, p1=source.ports[0], p2=load.ports[-1])
#     netw = network.MESNetwork(nodes=[source, load], connections=[conn])
#     assert netw
#
#
# def test_network_object_build_connection_error():
#     # If no connections are defined, _check_all_ports_have_connections should throw an error
#     source = gas.GasSource()
#     load = gas.GasLoad()
#
#     with pytest.raises(Exception) as e_info:
#         network.MESNetwork(nodes=[source, load], connections=[])
#     assert e_info
#
#
# def test_network_object_build_one_to_many():
#     # If no connections are defined, _check_all_ports_have_connections should throw an error
#     source = gas.GasSource()
#     load = gas.GasLoad()
#     conn1 = BaseConnection(asset1=source, asset2=load,
#                            p1=source.ports[0], p2=load.ports[-1])
#     conn2 = BaseConnection(asset1=source, asset2=load,
#                            p1=source.ports[0], p2=load.ports[-1])
#
#     # If one to one is false, one to many connections are allowed
#     netw = network.MESNetwork(nodes=[source, load], connections=[conn1, conn2], ports_one_to_one=False)
#     assert netw
#
#     # If one to one is true, one to many connections are not allowed
#     with pytest.raises(Exception) as e_info:
#         network.MESNetwork(nodes=[source, load], connections=[conn1, conn2], ports_one_to_one=True)
#     assert e_info
#
#
# def test_build_btm_network():
#     inverter_ports = [
#         electrical.ElectricalPort(
#             name="inverter_to_grid_port",
#             commodity=Commodity.AC,
#             flow_direction=PortFlow.Both,
#         ),
#         electrical.ElectricalPort(
#             name="inverter_to_house_port",
#             commodity=Commodity.AC,
#             flow_direction=PortFlow.Export,
#         ),
#         electrical.ElectricalPort(
#             name="inverter_to_solar_port",
#             commodity=Commodity.DC,
#             flow_direction=PortFlow.Import,
#         ),
#         electrical.ElectricalPort(
#             name="inverter_to_battery_port",
#             commodity=Commodity.DC,
#             flow_direction=PortFlow.Both,
#         ),
#     ]
#
#     grid = electrical.ElectricalGrid()
#     inverter = commodity_transformer.Inverter(ports=inverter_ports)
#     solar = electrical.PV()
#     house = electrical.ElectricalLoad()
#     battery = electrical.ElectricBattery()
#
#     inverter_grid_conn = inverter.connect_to(grid, self_port=inverter.ports_name_dict["inverter_to_grid_port"])
#     inverter_solar_conn = inverter.connect_to(solar, self_port=inverter.ports_name_dict["inverter_to_solar_port"])
#     inverter_house_conn = inverter.connect_to(house, self_port=inverter.ports_name_dict["inverter_to_house_port"])
#     inverter_battery_conn = inverter.connect_to(battery,
#                                                 self_port=inverter.ports_name_dict["inverter_to_battery_port"])
#
#     btm_network = network.MESNetwork(
#         nodes=[grid, inverter, solar, house, battery],
#         connections=[
#             inverter_grid_conn,
#             inverter_solar_conn,
#             inverter_house_conn,
#             inverter_battery_conn,
#         ],
#     )
#
#     assert isinstance(btm_network.nodes, list)
#     assert isinstance(btm_network.connections, list)
#     assert len(btm_network.nodes) == 5
#     assert len(btm_network.connections) == 4
#
#     # Check the set of port flows are valid, ie n(both) - abs(n(import) - n(export)) >= 0
#     port_flows = [port.flow_direction for node in btm_network.nodes for port in node.ports]
#     port_flows_freq = Counter(port_flows)
#     assert port_flows_freq[3] - np.abs(port_flows[1] - port_flows_freq[2]) >= 0
#
#
# def test_check_port_flows_set_is_valid():
#     """Port flows set validation won't run unless a network has
#     and all_ports_must_have_connections set to true. In this test, an incomplete network is
#     constructed, the updated with add_elements(), with both aforementioned bools set to True, and then
#     checked again"""
#
#     # Create gas pipe with one way flow (default is two way flow)
#     pipe_ports = [
#         gas.GasPort(
#             name="pipe_to_source_port",
#             commodity=Commodity.Gas,
#             flow_direction=PortFlow.Import,
#         ),
#         gas.GasPort(
#             name="pipe_to_load_port",
#             commodity=Commodity.Gas,
#             flow_direction=PortFlow.Export,
#         ),
#     ]
#
#     source = gas.GasSource()
#     pipe = gas.GasLine(ports=pipe_ports)
#     load = gas.GasLoad()
#
#     source_pipe_conn = source.connect_to(pipe, to_port=pipe.ports_name_dict["pipe_to_source_port"])
#     pipe_load_conn = pipe.connect_to(load, self_port=pipe.ports_name_dict["pipe_to_load_port"])
#
#     # This incomplete network will throw and error on the set of port flows being incompatible
#     with pytest.raises(Exception) as e_info:
#         network.MESNetwork(
#             nodes=[source, pipe],
#             connections=[source_pipe_conn],
#             ports_one_to_one=True,
#             all_ports_must_have_connections=True,
#         )
#     assert e_info
#
#     # Build incomplete network. This one will skip potr flow set check as all_ports_must_have_connections is False
#     netw = network.MESNetwork(
#         nodes=[source, pipe],
#         connections=[source_pipe_conn],
#         ports_one_to_one=True,
#         all_ports_must_have_connections=False,
#     )
#     assert not netw.check_all_ports_have_connections()
#
#     # Add nodes and connections to the network, and update all_ports_must_have_conncetions to True. This network
#     # will have the port flow set check run on it and should pass
#     netw = netw.add_elements(
#         nodes=[load],
#         connections=[pipe_load_conn],
#         ports_one_to_one=True,
#         all_ports_must_have_connections=True,
#     )
#     assert netw.check_all_ports_have_connections()
#
#
# def test_add_node_to_network():
#     # Define the assets
#     source = gas.GasSource()
#     pipe = gas.GasLine()
#     load = gas.GasLoad()
#
#     # Define the connections
#     connection1 = source.connect_to(pipe)
#     connection2 = pipe.connect_to(load)
#
#     # Build the MESNetwork
#     netw = network.MESNetwork(
#         nodes=[source, pipe],
#         connections=[connection1],
#         all_ports_must_have_connections=False,
#     )
#     assert isinstance(netw, network.MESNetwork)
#     assert len(netw.nodes) == 2
#     assert len(netw.connections) == 1
#
#     # Add nothing and update nothing to the network
#     netw = netw.add_elements()
#
#     assert isinstance(netw, network.MESNetwork)
#     assert len(netw.nodes) == 2
#     assert len(netw.connections) == 1
#
#     netw = netw.add_elements(nodes=[load], connections=[connection2])
#
#     assert isinstance(netw, network.MESNetwork)
#     assert len(netw.nodes) == 3
#     assert len(netw.connections) == 2
#
#     # Update bool
#     netw = netw.add_elements(all_ports_must_have_connections=True)
#     assert netw.all_ports_must_have_connections is True
#
#
# def test_remove_node_from_network():
#     # Define the assets
#     source = gas.GasSource()
#     pipe = gas.GasLine()
#     load = gas.GasLoad()
#
#     # Define the connections
#     connection1 = source.connect_to(pipe)
#     connection2 = pipe.connect_to(load)
#
#     # Build the MESNetwork
#     netw = network.MESNetwork(
#         nodes=[source, pipe, load],
#         connections=[connection1, connection2],
#         ports_one_to_one=True,
#         all_ports_must_have_connections=True,
#     )
#     assert isinstance(netw, network.MESNetwork)
#     assert len(netw.nodes) == 3
#     assert len(netw.connections) == 2
#
#     # This should throw an error as all_ports_must_have_connections has not been updated
#     with pytest.raises(Exception) as e_info:
#         netw = netw.remove_elements(nodes=[load], connections=[connection2])
#     assert e_info
#
#     # Remove nothing and update nothing to the network
#     netw = netw.remove_elements(
#         nodes=[],
#         connections=[],
#         ports_one_to_one=True,
#         all_ports_must_have_connections=True,
#     )
#
#     assert isinstance(netw, network.MESNetwork)
#     assert len(netw.nodes) == 3
#     assert len(netw.connections) == 2
#
#     netw = netw.remove_elements(
#         nodes=[load],
#         connections=[connection2],
#         ports_one_to_one=True,
#         all_ports_must_have_connections=False,
#     )
#
#     assert isinstance(netw, network.MESNetwork)
#     assert len(netw.nodes) == 2
#     assert len(netw.connections) == 1
#
#
# def test_remove_no_node_from_network():
#     # Define the assets
#     source = gas.GasSource()
#     pipe = gas.GasLine()
#     load = gas.GasLoad()
#
#     # Define the connections
#     connection1 = source.connect_to(pipe)
#     connection2 = pipe.connect_to(load)
#
#     # Build the MESNetwork
#     netw = network.MESNetwork(
#         nodes=[source, pipe, load],
#         connections=[connection1, connection2],
#         ports_one_to_one=True,
#         all_ports_must_have_connections=True,
#     )
#     assert isinstance(netw, network.MESNetwork)
#     assert len(netw.nodes) == 3
#     assert len(netw.connections) == 2
#
#     netw = netw.remove_elements(
#         nodes=[],
#         connections=[],
#         ports_one_to_one=True,
#         all_ports_must_have_connections=False,
#     )
#
#     assert isinstance(netw, network.MESNetwork)
#     assert len(netw.nodes) == 3
#     assert len(netw.connections) == 2
#
#     netw = netw.remove_elements(
#         nodes=[],
#         connections=[connection2],
#         ports_one_to_one=True,
#         all_ports_must_have_connections=False,
#     )
#
#     assert isinstance(netw, network.MESNetwork)
#     assert len(netw.nodes) == 3
#     assert len(netw.connections) == 1
#
#
# def test_connect_nodes():
#     # Define an empty network
#     netw = network.MESNetwork(
#         ports_one_to_one=True,
#         all_ports_must_have_connections=False,
#     )
#
#     # Define the assets
#     source = gas.GasSource()
#     pipe = gas.GasLine()
#     load = gas.GasLoad()
#
#     netw = netw.add_elements(
#         nodes=[source, pipe, load],
#         connections=[
#             netw.connect_nodes(node_1=source, node_2=pipe),
#             netw.connect_nodes(node_1=pipe, node_2=load),
#         ],
#     )
#
#     assert isinstance(netw, network.MESNetwork)
#     assert len(netw.nodes) == 3
#     assert len(netw.connections) == 2


def test_auto_build_simple_network():
    # Automatically construct network
    auto_load = electrical.ElectricalLoad()
    auto_source = electrical.ElectricalSource()

    before_auto_load_port_name = auto_load.ports[0].name
    before_auto_source_port_name = auto_source.ports[0].name

    connections = [(auto_load, auto_source)]
    auto_mes_network = network.MESNetwork(nodes=[auto_load, auto_source], connections=connections, auto_build=True)

    assert before_auto_load_port_name != auto_mes_network.nodes[0].ports[0].name
    assert before_auto_source_port_name != auto_mes_network.nodes[1].ports[0].name

    assert len(auto_mes_network.nodes) == 2
    assert len(auto_mes_network.nodes[0].ports) == 1
    assert len(auto_mes_network.nodes[1].ports) == 1
    assert len(auto_mes_network.connections) == 1


def test_auto_build_simple_network_port_flow_conflict():
    # Automatically construct network
    auto_load1 = electrical.ElectricalLoad()
    auto_load2 = electrical.ElectricalLoad()

    connections = [(auto_load1, auto_load2)]

    with pytest.raises(Exception) as e_info:
        network.MESNetwork(nodes=[auto_load1, auto_load2], connections=connections, auto_build=True)
    assert e_info


def test_auto_build_simple_network_no_common_commodities_conflict():
    # Automatically construct network
    gas_source = gas.GasSource()
    electrical_load = electrical.ElectricalLoad()

    connections = [(gas_source, electrical_load)]

    with pytest.raises(Exception) as e_info:
        network.MESNetwork(nodes=[gas_source, electrical_load], connections=connections, auto_build=True)
    assert e_info


def test_auto_build_simple_network_two_common_commodities_conflict():
    # Automatically construct network
    bus = commodity_transformer.MultiCommodityBus()
    boiler = commodity_transformer.Boiler()

    connections = [(bus, boiler)]

    with pytest.raises(Exception) as e_info:
        network.MESNetwork(nodes=[bus, boiler], connections=connections, auto_build=True)
    assert e_info


def test_auto_build_btm_network():

    # Define each asset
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

    auto_mes_network = network.MESNetwork(nodes=nodes, connections=connections, auto_build=True)

    assert len(auto_mes_network.nodes) == 6
    assert len(auto_mes_network.connections) == 5


def test_auto_build_building_heating_network():
    # Define each asset
    electrical_grid = electrical.ElectricalGrid()
    gas_grid = gas.GasGrid()
    tx = electrical.PowerTransformer()
    building = commodity_transformer.MultiCommodityBus()
    electrical_load = electrical.ElectricalLoad()
    chiller = commodity_transformer.Chiller()
    boiler = commodity_transformer.Boiler()
    thermal_load = thermal.Reservoir()

    nodes = [electrical_grid, tx, gas_grid, building, electrical_load, chiller, boiler, thermal_load]

    connections = [
        (electrical_grid, tx),
        (tx, building),
        (building, electrical_load),
        (building, chiller, Commodity.AC),
        (gas_grid, building),
        (building, boiler, Commodity.Gas),
        (boiler, thermal_load),
        (chiller, thermal_load),
    ]

    # Create the network
    building_network = network.MESNetwork(nodes=nodes, connections=connections, auto_build=True)

    assert len(building_network.nodes) == 8
    assert len(building_network.connections) == 8
