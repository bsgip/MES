import pytest

from mes import network
from mes.domain import commodity_transformer, electrical, gas, thermal
from mes.domain.base import Connection as BaseConnection
from mes.domain.configuration import Commodity, Phase, PortFlow, Units, VectorGroup
from mes.domain.custom_types import ComplexTuple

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
    builder = network.MESNetworkBuilder()
    auto_mes_network = builder.build_network(nodes=[auto_load, auto_source], connections=connections)

    assert before_auto_load_port_name != auto_mes_network.nodes[0].ports[0].name
    assert before_auto_source_port_name != auto_mes_network.nodes[1].ports[0].name

    assert len(auto_mes_network.nodes) == 2
    assert len(auto_mes_network.nodes[0].ports) == 1
    assert len(auto_mes_network.nodes[1].ports) == 1
    assert len(auto_mes_network.connections) == 1
    assert isinstance(auto_mes_network.connections[0], electrical.ElectricalConnection)
    assert isinstance(auto_mes_network.connections[0], BaseConnection)


def test_auto_build_simple_network_port_flow_conflict():
    # Automatically construct network
    auto_load1 = electrical.ElectricalLoad()
    auto_load2 = electrical.ElectricalLoad()

    connections = [(auto_load1, auto_load2)]
    builder = network.MESNetworkBuilder()
    with pytest.raises(Exception) as e_info:
        builder.build_network(nodes=[auto_load1, auto_load2], connections=connections)
    assert e_info


def test_auto_build_simple_network_no_common_commodities_conflict():
    # Automatically construct network
    gas_source = gas.GasSource()
    electrical_load = electrical.ElectricalLoad()

    connections = [(gas_source, electrical_load)]
    builder = network.MESNetworkBuilder()

    with pytest.raises(Exception) as e_info:
        builder.build_network(nodes=[gas_source, electrical_load], connections=connections)
    assert e_info


def test_auto_build_simple_network_two_common_commodities_conflict():
    # Automatically construct network
    bus = commodity_transformer.MultiCommodityBus()
    boiler = commodity_transformer.Boiler()

    connections = [(bus, boiler)]

    builder = network.MESNetworkBuilder()

    with pytest.raises(Exception) as e_info:
        builder.build_network(nodes=[bus, boiler], connections=connections)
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

    builder = network.MESNetworkBuilder()
    auto_mes_network = builder.build_network(nodes=nodes, connections=connections)

    assert len(auto_mes_network.nodes) == 6
    assert len(auto_mes_network.connections) == 5


def test_mes_network_builder_building_heating_network():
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

    # Instantiate a MESNetworkBuilder
    builder = network.MESNetworkBuilder()

    # Create the network
    building_network = builder.build_network(nodes=nodes, connections=connections)

    assert len(building_network.nodes) == 8
    assert len(building_network.connections) == 8


def test_manually_build_behind_the_meter_network():
    # Define the ports for each asset
    connection_point_ports = [
        electrical.ElectricalPort(
            name="connection_point_to_grid_port", commodity=Commodity.AC, flow_direction=PortFlow.Both
        ),
        electrical.ElectricalPort(
            name="connection_point_to_house_port", commodity=Commodity.AC, flow_direction=PortFlow.Export
        ),
        electrical.ElectricalPort(
            name="connection_point_to_inverter_port", commodity=Commodity.AC, flow_direction=PortFlow.Both
        ),
    ]

    inverter_ports = [
        electrical.ElectricalPort(
            name="inverter_to_connection_point_port", commodity=Commodity.AC, flow_direction=PortFlow.Both
        ),
        electrical.ElectricalPort(
            name="inverter_to_solar_port", commodity=Commodity.DC, flow_direction=PortFlow.Import
        ),
        electrical.ElectricalPort(
            name="inverter_to_battery_port", commodity=Commodity.DC, flow_direction=PortFlow.Both
        ),
    ]

    grid_ports = [
        electrical.ElectricalPort(
            name="grid_to_connection_point_port", commodity=Commodity.AC, flow_direction=PortFlow.Both
        )
    ]

    house_ports = [
        electrical.ElectricalPort(
            name="house_to_connection_point_port", commodity=Commodity.AC, flow_direction=PortFlow.Import
        )
    ]

    solar_ports = [
        electrical.ElectricalPort(name="solar_to_inverter_port", commodity=Commodity.DC, flow_direction=PortFlow.Export)
    ]

    battery_ports = [
        electrical.ElectricalPort(name="battery_to_inverter_port", commodity=Commodity.DC, flow_direction=PortFlow.Both)
    ]

    # Define each asset
    connection_point = electrical.ElectricalBus(
        name="connection_point",
        ports=connection_point_ports,
        commodity=Commodity.AC,
        phases=[Phase.A, Phase.N],
    )

    grid = electrical.ElectricalGrid(
        name="grid", ports=grid_ports, phases=[Phase.A, Phase.N], v_setpoint=(240, Units.V)
    )

    inverter = commodity_transformer.Inverter(
        name="inverter",
        ports=inverter_ports,
        phases=[Phase.A, Phase.N],
        ac_to_dc_efficiency=0.95,
        dc_to_ac_efficiency=0.95,
        p_ac_max=(5e3, Units.W),
        p_dc_max=(5000, Units.W),
    )

    solar = electrical.PV(
        name="solar",
        ports=solar_ports,
        phases=[Phase.A, Phase.N],
        p_max=(6600, Units.W),
        v_max=(17, Units.V),
        p_coeff=0.89,
        efficiency=0.17,
    )

    house = electrical.ElectricalLoad(
        name="my_home",
        ports=house_ports,
        phases=[Phase.A, Phase.N],
        s_nominal=(ComplexTuple(10e3, 10), Units.W),
    )

    battery = electrical.ElectricBattery(
        name="battery",
        ports=battery_ports,
        phases=[Phase.A, Phase.N],
        capacity=(400, Units.Ah),
        dod_limit=10,
        p_charge_max=(5000, Units.W),
        p_discharge_max=(5000, Units.W),
        charging_efficiency=0.9,
    )

    # Define connections between ports of assets
    connection_point_grid_conn = electrical.ElectricalConnection(
        asset1=connection_point,
        asset2=grid,
        p1=connection_point.ports_name_dict["connection_point_to_grid_port"],
        p2=grid.ports_name_dict["grid_to_connection_point_port"],
    )

    connection_point_house_conn = electrical.ElectricalConnection(
        asset1=connection_point,
        asset2=house,
        p1=connection_point.ports_name_dict["connection_point_to_house_port"],
        p2=house.ports_name_dict["house_to_connection_point_port"],
    )

    connection_point_inverter_conn = electrical.ElectricalConnection(
        asset1=connection_point,
        asset2=inverter,
        p1=connection_point.ports_name_dict["connection_point_to_inverter_port"],
        p2=inverter.ports_name_dict["inverter_to_connection_point_port"],
    )

    inverter_solar_conn = electrical.ElectricalConnection(
        asset1=inverter,
        asset2=solar,
        p1=inverter.ports_name_dict["inverter_to_solar_port"],
        p2=solar.ports_name_dict["solar_to_inverter_port"],
    )

    inverter_battery_conn = electrical.ElectricalConnection(
        asset1=inverter,
        asset2=battery,
        p1=inverter.ports_name_dict["inverter_to_battery_port"],
        p2=battery.ports_name_dict["battery_to_inverter_port"],
    )

    connections = [
        connection_point_grid_conn,
        connection_point_house_conn,
        inverter_solar_conn,
        inverter_battery_conn,
        connection_point_inverter_conn,
    ]

    # Create the network
    btm_network = network.MESNetwork(
        nodes=[grid, connection_point, inverter, solar, house, battery], connections=connections
    )

    assert len(btm_network.nodes) == 6
    assert len(btm_network.connections) == 5


def test_manually_building_heating_example():
    # Define the ports for each asset
    electrical_grid_ports = [
        electrical.ElectricalPort(
            name="electrical_grid_to_tx_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Both,
            phases=[Phase.A, Phase.B, Phase.C, Phase.N],
        ),
    ]

    gas_grid_ports = [
        gas.GasPort(
            name="gas_grid_to_building_port",
            commodity=Commodity.Gas,
            flow_direction=PortFlow.Export,
        ),
    ]

    tx_ports = [
        electrical.ElectricalPort(
            name="tx_to_electrical_grid_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Both,
            phases=[Phase.A, Phase.B, Phase.C, Phase.N],
        ),
        electrical.ElectricalPort(
            name="tx_to_building_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Both,
            phases=[Phase.A, Phase.B, Phase.C, Phase.N],
        ),
    ]

    building_ports = [
        electrical.ElectricalPort(
            name="building_to_tx_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Both,
            phases=[Phase.A, Phase.B, Phase.C, Phase.N],
        ),
        electrical.ElectricalPort(
            name="building_to_electrical_load_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Export,
            phases=[Phase.A, Phase.B, Phase.C, Phase.N],
        ),
        electrical.ElectricalPort(
            name="building_to_chiller_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Export,
            phases=[Phase.A, Phase.B, Phase.C, Phase.N],
        ),
        gas.GasPort(
            name="building_to_gas_grid_port",
            commodity=Commodity.Gas,
            flow_direction=PortFlow.Import,
        ),
        gas.GasPort(
            name="building_to_boiler_port",
            commodity=Commodity.Gas,
            flow_direction=PortFlow.Export,
        ),
    ]

    electrical_load_ports = [
        electrical.ElectricalPort(
            name="electrical_load_to_building_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Import,
            phases=[Phase.A, Phase.B, Phase.C, Phase.N],
        ),
    ]

    chiller_ports = [
        electrical.ElectricalPort(
            name="chiller_to_building_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Import,
            phases=[Phase.A, Phase.B, Phase.C, Phase.N],
        ),
        thermal.ThermalPort(
            name="chiller_to_thermal_load_port",
            commodity=Commodity.Thermal,
            flow_direction=PortFlow.Import,
        ),
    ]

    boiler_ports = [
        gas.GasPort(
            name="boiler_to_building_port",
            commodity=Commodity.Gas,
            flow_direction=PortFlow.Import,
        ),
        thermal.ThermalPort(
            name="boiler_to_thermal_load_port",
            commodity=Commodity.Thermal,
            flow_direction=PortFlow.Export,
        ),
    ]

    thermal_load_ports = [
        thermal.ThermalPort(
            name="thermal_load_to_chiller_port",
            commodity=Commodity.Thermal,
            flow_direction=PortFlow.Export,
        ),
        thermal.ThermalPort(
            name="thermal_load_to_boiler_port",
            commodity=Commodity.Thermal,
            flow_direction=PortFlow.Import,
        ),
    ]

    # Define each asset
    electrical_grid = electrical.ElectricalGrid(
        name="MV_grid",
        ports=electrical_grid_ports,
        phases=[Phase.A, Phase.B, Phase.C, Phase.N],
        v_setpoint=(11e3, Units.V),
    )

    gas_grid = gas.GasGrid(
        name="gas_mains",
        ports=gas_grid_ports,
        rating_pressure=(3e3, Units.Pa),
        rating_flow=(1, Units.M3pS),
    )

    tx = electrical.PowerTransformer(
        name="building_tx",
        ports=tx_ports,
        phases=[Phase.A, Phase.B, Phase.B, Phase.N],
        num_primary_windings=1,
        num_secondary_windings=0,
        vector_group=VectorGroup.DD6,
        is_auto=True,
    )

    building = commodity_transformer.MultiCommodityBus(
        name="BSGIP_HQ",
        ports=building_ports,
    )

    electrical_load = electrical.ElectricalLoad(
        name="BSGIP_HQ_misc_electrical_load",
        ports=electrical_load_ports,
        phases=[Phase.A, Phase.B, Phase.B, Phase.N],
        s_nominal=(ComplexTuple(10e3, 10), Units.W),
    )

    chiller = commodity_transformer.Chiller(
        name="BSGIP_HQ_chiller",
        ports=chiller_ports,
        phases=[Phase.A, Phase.B, Phase.B, Phase.N],
        coefficient_of_performance=4.6,
        min_input_power=(1e3, Units.W),
        max_input_power=(500e3, Units.W),
    )

    boiler = commodity_transformer.Boiler(
        name="BSGIP_HQ_boiler",
        ports=boiler_ports,
        coefficient_of_performance=4,
        min_input_power=(10e3, Units.W),
        max_input_power=(300e3, Units.W),
    )

    thermal_load = thermal.Reservoir(
        name="BSGIP_HQ_thermal_load",
        ports=thermal_load_ports,
        rating_temperature=(273 + 40, Units.K),
        rating_flow=(1e3, Units.W),
        specific_heat_capacity=(1e3, Units.JpKGK),
        loss_factor=(1, Units.WpM2S),
        surface_area=(1e3, Units.M2),
    )

    nodes = [
        electrical_grid,
        tx,
        gas_grid,
        building,
        electrical_load,
        chiller,
        boiler,
        thermal_load,
    ]

    # Define connections between ports of assets
    electrical_grid_tx_conn = electrical.ElectricalConnection(
        asset1=electrical_grid,
        asset2=tx,
        p1=electrical_grid.ports_name_dict["electrical_grid_to_tx_port"],
        p2=tx.ports_name_dict["tx_to_electrical_grid_port"],
    )

    tx_building_conn = electrical.ElectricalConnection(
        asset1=tx,
        asset2=building,
        p1=tx.ports_name_dict["tx_to_building_port"],
        p2=building.ports_name_dict["building_to_tx_port"],
    )

    building_electrical_load_conn = electrical.ElectricalConnection(
        asset1=building,
        asset2=electrical_load,
        p1=building.ports_name_dict["building_to_electrical_load_port"],
        p2=electrical_load.ports_name_dict["electrical_load_to_building_port"],
    )

    building_chiller_conn = electrical.ElectricalConnection(
        asset1=building,
        asset2=chiller,
        p1=building.ports_name_dict["building_to_chiller_port"],
        p2=chiller.ports_name_dict["chiller_to_building_port"],
    )

    gas_grid_building_conn = BaseConnection(
        asset1=gas_grid,
        asset2=building,
        p1=gas_grid.ports_name_dict["gas_grid_to_building_port"],
        p2=building.ports_name_dict["building_to_gas_grid_port"],
    )

    building_boiler_conn = BaseConnection(
        asset1=building,
        asset2=boiler,
        p1=building.ports_name_dict["building_to_boiler_port"],
        p2=boiler.ports_name_dict["boiler_to_building_port"],
    )

    boiler_thermal_load_conn = BaseConnection(
        asset1=boiler,
        asset2=thermal_load,
        p1=boiler.ports_name_dict["boiler_to_thermal_load_port"],
        p2=thermal_load.ports_name_dict["thermal_load_to_boiler_port"],
    )

    chiller_thermal_load_conn = BaseConnection(
        asset1=chiller,
        asset2=thermal_load,
        p1=chiller.ports_name_dict["chiller_to_thermal_load_port"],
        p2=thermal_load.ports_name_dict["thermal_load_to_chiller_port"],
    )

    connections = [
        electrical_grid_tx_conn,
        tx_building_conn,
        building_electrical_load_conn,
        building_chiller_conn,
        gas_grid_building_conn,
        building_boiler_conn,
        boiler_thermal_load_conn,
        chiller_thermal_load_conn,
    ]

    # Create the network
    building_network = network.MESNetwork(nodes=nodes, connections=connections)

    assert len(building_network.nodes) == 8
    assert len(building_network.connections) == 8
