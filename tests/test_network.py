import pandas as pd
import pytest

from mes import network
from mes.domain import commodity_transformer, electrical, gas, thermal
from mes.domain.base import Asset
from mes.domain.base import Connection as BaseConnection
from mes.domain.base import Port
from mes.domain.configuration import Commodity, Phase, PortFlow, Units, VectorGroup
from mes.domain.custom_types import ComplexTuple

ejson_filenames = {
    "P": "tests/ejson_test_networks/P_LV_network.json",
    "U": "tests/ejson_test_networks/U_LV_network.json",
    "V": "tests/ejson_test_networks/V_LV_network.json",
}


def test_network_object_build():
    source_ports = [gas.GasPort(name="source_to_load_port", commodity=Commodity.Gas, flow_direction=PortFlow.Export)]

    load_ports = [gas.GasPort(name="load_to_source_port", commodity=Commodity.Gas, flow_direction=PortFlow.Import)]

    source = gas.GasSource(ports=source_ports)
    load = gas.GasLoad(ports=load_ports)

    connection = BaseConnection(
        asset1=source,
        asset2=load,
        p1=source.ports_name_dict["source_to_load_port"],
        p2=load.ports_name_dict["load_to_source_port"],
    )

    mes_network = network.MESNetwork(nodes=[source, load], connections=[connection])

    assert isinstance(mes_network, network.MESNetwork)
    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 1
    assert mes_network.ports_one_to_one is False
    assert mes_network.all_ports_must_have_connections is True


def test_build_three_nodes_one_connection_conflict():
    source_ports = [gas.GasPort(name="source_to_load_1_port", commodity=Commodity.Gas, flow_direction=PortFlow.Export)]

    load_1_ports = [gas.GasPort(name="load_1_to_source_port", commodity=Commodity.Gas, flow_direction=PortFlow.Import)]

    load_2_ports = [gas.GasPort(name="load_2_to_source_port", commodity=Commodity.Gas, flow_direction=PortFlow.Import)]

    source = gas.GasSource(ports=source_ports)
    load_1 = gas.GasLoad(ports=load_1_ports)
    load_2 = gas.GasLoad(ports=load_2_ports)

    connection = BaseConnection(
        asset1=source,
        asset2=load_1,
        p1=source.ports_name_dict["source_to_load_1_port"],
        p2=load_1.ports_name_dict["load_1_to_source_port"],
    )

    with pytest.raises(Exception):
        network.MESNetwork(nodes=[source, load_1, load_2], connections=[connection])


def test_network_object_build_without_defaults():
    source_ports = [gas.GasPort(name="source_to_load_port", commodity=Commodity.Gas, flow_direction=PortFlow.Export)]

    load_ports = [gas.GasPort(name="load_to_source_port", commodity=Commodity.Gas, flow_direction=PortFlow.Import)]

    source = gas.GasSource(ports=source_ports)
    load = gas.GasLoad(ports=load_ports)

    connection = BaseConnection(
        asset1=source,
        asset2=load,
        p1=source.ports_name_dict["source_to_load_port"],
        p2=load.ports_name_dict["load_to_source_port"],
    )

    mes_network = network.MESNetwork(
        nodes=[source, load], connections=[connection], ports_one_to_one=True, all_ports_must_have_connections=True
    )
    assert isinstance(mes_network, network.MESNetwork)
    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 1
    assert mes_network.ports_one_to_one is True
    assert mes_network.all_ports_must_have_connections is True

    mes_network = network.MESNetwork(
        nodes=[source, load], connections=[connection], ports_one_to_one=True, all_ports_must_have_connections=False
    )
    assert isinstance(mes_network, network.MESNetwork)
    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 1
    assert mes_network.ports_one_to_one is True
    assert mes_network.all_ports_must_have_connections is False

    mes_network = network.MESNetwork(
        nodes=[source, load], connections=[connection], ports_one_to_one=False, all_ports_must_have_connections=False
    )
    assert isinstance(mes_network, network.MESNetwork)
    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 1
    assert mes_network.ports_one_to_one is False
    assert mes_network.all_ports_must_have_connections is False


def test_network_object_build_no_nodes_or_connections_error():
    # Cycle through options for no nodes and/or connections
    network.MESNetwork(nodes=[], connections=[], ports_one_to_one=False, all_ports_must_have_connections=True)
    network.MESNetwork(nodes=[], connections=[], ports_one_to_one=True, all_ports_must_have_connections=True)
    network.MESNetwork(nodes=[], connections=[], ports_one_to_one=True, all_ports_must_have_connections=False)
    network.MESNetwork(nodes=[], connections=[], ports_one_to_one=False, all_ports_must_have_connections=False)


def test_network_object_build_no_nodes_error():
    # If no connections are defined, _check_all_ports_have_connections should throw an error
    source_ports = [gas.GasPort(name="source_to_load_port", commodity=Commodity.Gas, flow_direction=PortFlow.Export)]

    load_ports = [gas.GasPort(name="load_to_source_port", commodity=Commodity.Gas, flow_direction=PortFlow.Import)]

    source = gas.GasSource(ports=source_ports)
    load = gas.GasLoad(ports=load_ports)

    connection = BaseConnection(
        asset1=source,
        asset2=load,
        p1=source.ports_name_dict["source_to_load_port"],
        p2=load.ports_name_dict["load_to_source_port"],
    )

    # No nodes or connections
    network.MESNetwork(nodes=[], connections=[connection], ports_one_to_one=False, all_ports_must_have_connections=True)
    network.MESNetwork(nodes=[], connections=[connection], ports_one_to_one=True, all_ports_must_have_connections=True)
    network.MESNetwork(nodes=[], connections=[connection], ports_one_to_one=True, all_ports_must_have_connections=False)
    network.MESNetwork(
        nodes=[], connections=[connection], ports_one_to_one=False, all_ports_must_have_connections=False
    )


def test_network_object_build_no_connections_error():
    # If no connections are defined, _check_all_ports_have_connections should throw an error
    source_ports = [gas.GasPort(name="source_to_load_port", commodity=Commodity.Gas, flow_direction=PortFlow.Export)]

    load_ports = [gas.GasPort(name="load_to_source_port", commodity=Commodity.Gas, flow_direction=PortFlow.Import)]

    source = gas.GasSource(ports=source_ports)
    load = gas.GasLoad(ports=load_ports)
    nodes = [source, load]

    # No nodes or connections
    with pytest.raises(Exception):
        network.MESNetwork(nodes=nodes, connections=[], ports_one_to_one=False, all_ports_must_have_connections=True)

    with pytest.raises(Exception):
        network.MESNetwork(nodes=nodes, connections=[], ports_one_to_one=True, all_ports_must_have_connections=True)

    network.MESNetwork(nodes=nodes, connections=[], ports_one_to_one=True, all_ports_must_have_connections=False)
    network.MESNetwork(nodes=nodes, connections=[], ports_one_to_one=False, all_ports_must_have_connections=False)


def test_network_object_build_one_to_many():
    # If no connections are defined, _check_all_ports_have_connections should throw an error
    source_ports = [gas.GasPort(name="source_to_load_port", commodity=Commodity.Gas, flow_direction=PortFlow.Export)]

    load_ports = [gas.GasPort(name="load_to_source_port", commodity=Commodity.Gas, flow_direction=PortFlow.Import)]

    source = gas.GasSource(ports=source_ports)
    load = gas.GasLoad(ports=load_ports)
    nodes = [source, load]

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
    # If one to one is false, one to many connections are allowed
    network.MESNetwork(nodes=nodes, connections=[connection_1, connection_2], ports_one_to_one=False)

    # If one to one is true, one to many connections are not allowed
    with pytest.raises(Exception):
        network.MESNetwork(nodes=nodes, connections=[connection_1, connection_2], ports_one_to_one=True)


def test_auto_build_simple_network():
    # Automatically construct network
    auto_load = electrical.ElectricalLoad()
    auto_source = electrical.ElectricalSource()

    before_auto_load_port_name = auto_load.ports[0].name
    before_auto_source_port_name = auto_source.ports[0].name

    connections = [(auto_load, auto_source)]
    builder = network.MESNetworkBuilder()
    auto_mes_network = builder.build_network(nodes=[auto_source, auto_load], connections=connections)

    assert before_auto_load_port_name != auto_mes_network.nodes[0].ports[0].name
    assert before_auto_source_port_name != auto_mes_network.nodes[1].ports[0].name

    assert len(auto_mes_network.nodes) == 2
    assert len(auto_mes_network.nodes[0].ports) == 1
    assert len(auto_mes_network.nodes[1].ports) == 1
    assert len(auto_mes_network.connections) == 1
    assert isinstance(auto_mes_network.connections[0], electrical.ElectricalConnection)
    assert isinstance(auto_mes_network.connections[0], BaseConnection)


def test_auto_build_port_name_generation():
    # Test that the port name generator is functioning properly
    load = electrical.ElectricalLoad(name="load")
    source = electrical.ElectricalSource(name="source")

    connections = [(load, source)]
    builder = network.MESNetworkBuilder()

    mes_network = builder.build_network(nodes=[load, source], connections=connections)

    assert mes_network.get_node_name_to_node_mapping()["load"].ports[0].name == "load_to_source_ac"
    assert mes_network.get_node_name_to_node_mapping()["source"].ports[0].name == "source_to_load_ac"


def test_auto_build_simple_network_port_flow_conflict():
    # Automatically construct network
    auto_load1 = electrical.ElectricalLoad()
    auto_load2 = electrical.ElectricalLoad()

    connections = [(auto_load1, auto_load2)]
    builder = network.MESNetworkBuilder()
    with pytest.raises(Exception):
        builder.build_network(nodes=[auto_load1, auto_load2], connections=connections)


def test_auto_build_simple_network_no_common_commodities_conflict():
    # Automatically construct network
    gas_source = gas.GasSource()
    electrical_load = electrical.ElectricalLoad()

    connections = [(gas_source, electrical_load)]
    builder = network.MESNetworkBuilder()

    with pytest.raises(Exception):
        builder.build_network(nodes=[gas_source, electrical_load], connections=connections)


def test_auto_build_simple_network_two_common_commodities_conflict():
    # Automatically construct network
    bus = commodity_transformer.MultiCommodityBus()
    boiler = commodity_transformer.Boiler()

    connections = [(bus, boiler)]

    builder = network.MESNetworkBuilder()

    with pytest.raises(Exception):
        builder.build_network(nodes=[bus, boiler], connections=connections)


def test_auto_build_three_nodes_one_connection_conflict():
    # Automatically construct network
    load_1 = electrical.ElectricalLoad(name="load_1")
    load_2 = electrical.ElectricalLoad(name="load_2")
    source = electrical.ElectricalSource(name="source")

    connections = [(load_1, source)]
    builder = network.MESNetworkBuilder()

    with pytest.raises(Exception):
        builder.build_network(nodes=[load_1, source, load_2], connections=connections)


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
        p_discharge_max=(-5000, Units.W),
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


def test_add_element_to_network():
    # Automatically construct network
    load_1 = electrical.ElectricalLoad(name="load_1")
    load_2 = electrical.ElectricalLoad(name="load_2")
    source = electrical.ElectricalSource(name="source")

    connections = [(load_1, source)]
    builder = network.MESNetworkBuilder()
    mes_network = builder.build_network(nodes=[load_1, source], connections=connections)

    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 1
    assert mes_network.nodes[0].name == "load_1"
    assert mes_network.nodes[1].name == "source"
    assert mes_network.connections[0].asset1.name == "load_1"
    assert mes_network.connections[0].asset2.name == "source"

    mes_network_2 = builder.add_elements(mes_network=mes_network, nodes=[load_2], connections=[(load_2, source)])

    # Check original isn't altered
    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 1
    assert mes_network.nodes[0].name == "load_1"
    assert mes_network.nodes[1].name == "source"
    assert mes_network.connections[0].asset1.name == "load_1"
    assert mes_network.connections[0].asset2.name == "source"

    assert len(mes_network_2.nodes) == 3
    assert len(mes_network_2.connections) == 2
    assert mes_network_2.nodes[0].name == "load_1"
    assert mes_network_2.nodes[1].name == "source"
    assert mes_network_2.connections[0].asset1.name == "load_1"
    assert mes_network_2.connections[0].asset2.name == "source"
    assert mes_network_2.connections[1].asset1.name == "load_2"
    assert mes_network_2.connections[1].asset2.name == "source"
    assert mes_network.ports_one_to_one == mes_network_2.ports_one_to_one
    assert mes_network.all_ports_must_have_connections == mes_network_2.all_ports_must_have_connections


def test_remove_element_to_network():
    # Automatically construct network
    load_1 = electrical.ElectricalLoad(name="load_1")
    load_2 = electrical.ElectricalLoad(name="load_2")
    source = electrical.ElectricalSource(name="source")

    connections = [(load_1, source), (load_2, source)]
    builder = network.MESNetworkBuilder()
    mes_network = builder.build_network(nodes=[load_1, source, load_2], connections=connections)

    assert len(mes_network.nodes) == 3
    assert len(mes_network.connections) == 2
    assert mes_network.nodes[0].name == "load_1"
    assert mes_network.nodes[1].name == "source"
    assert mes_network.connections[0].asset1.name == "load_1"
    assert mes_network.connections[0].asset2.name == "source"
    assert mes_network.connections[1].asset1.name == "load_2"
    assert mes_network.connections[1].asset2.name == "source"

    mes_network_2 = builder.remove_elements(mes_network=mes_network, nodes=[load_2], connections=[(load_2, source)])

    # Check original network isn't altered
    assert len(mes_network.nodes) == 3
    assert len(mes_network.connections) == 2
    assert mes_network.nodes[0].name == "load_1"
    assert mes_network.nodes[1].name == "source"
    assert mes_network.connections[0].asset1.name == "load_1"
    assert mes_network.connections[0].asset2.name == "source"
    assert mes_network.connections[1].asset1.name == "load_2"
    assert mes_network.connections[1].asset2.name == "source"

    # Check new network
    assert len(mes_network_2.nodes) == 2
    assert len(mes_network_2.connections) == 1
    assert mes_network_2.nodes[0].name == "load_1"
    assert mes_network_2.nodes[1].name == "source"
    assert mes_network_2.connections[0].asset1.name == "load_1"
    assert mes_network_2.connections[0].asset2.name == "source"
    assert mes_network.ports_one_to_one == mes_network_2.ports_one_to_one
    assert mes_network.all_ports_must_have_connections == mes_network_2.all_ports_must_have_connections


def test_add_element_to_network_lack_of_connection_error():
    # Automatically construct network
    load_1 = electrical.ElectricalLoad(name="load_1")
    load_2 = electrical.ElectricalLoad(name="load_2")
    source = electrical.ElectricalSource(name="source")

    connections = [(load_1, source)]
    builder = network.MESNetworkBuilder()
    mes_network = builder.build_network(nodes=[load_1, source], connections=connections)

    with pytest.raises(Exception):
        builder.add_elements(mes_network=mes_network, nodes=[load_2], connections=[])


def test_remove_element_to_network_lack_of_connection_error():
    # Automatically construct network
    load_1 = electrical.ElectricalLoad(name="load_1")
    load_2 = electrical.ElectricalLoad(name="load_2")
    source = electrical.ElectricalSource(name="source")

    connections = [(load_1, source), (load_2, source)]
    builder = network.MESNetworkBuilder()
    mes_network = builder.build_network(nodes=[load_1, source, load_2], connections=connections)

    with pytest.raises(Exception):
        builder.remove_elements(mes_network=mes_network, nodes=[], connections=[(load_2, source)])


def test_automatically_build_then_append_to_a_behind_the_meter_network():
    """Tests if appending a node to an existing MESNetwork is successful

    Came about from bug when construct a btm network when using MESNetworkBuilder.add_elements to attach a PV to an
    Inverter with no Commodity.DC ports remaining
    """

    # Define each asset
    connection_point = electrical.ElectricalBus()
    grid = electrical.ElectricalGrid()
    inverter = commodity_transformer.Inverter()
    solar = electrical.PV()
    house = electrical.ElectricalLoad()
    battery = electrical.ElectricBattery()

    nodes = [connection_point, grid, house]

    # Define connected assets
    connections = [
        (grid, connection_point),
        (connection_point, house),
    ]

    # Instantiate a MESNetworkBuilder
    builder = network.MESNetworkBuilder()

    # Create the network with the grid, connection_point and house
    auto_mes_network = builder.build_network(nodes=nodes, connections=connections)

    # Add the Inverter to the connection point
    auto_mes_network = builder.add_elements(
        auto_mes_network, nodes=[inverter], connections=[(connection_point, inverter)]
    )

    # Add the Solar to the Inverter
    auto_mes_network = builder.add_elements(auto_mes_network, nodes=[solar], connections=[(inverter, solar)])

    # Add the Solar to the Inverter
    auto_mes_network = builder.add_elements(auto_mes_network, nodes=[battery], connections=[(inverter, battery)])

    assert len(auto_mes_network.nodes) == 6
    assert len(auto_mes_network.connections) == 5


def test_automatically_set_electrical_port_phase_if_node_phases_exist():
    """Check phase information is being parsed properly to ports if it exists on nodes"""

    # Define the three-phase set
    three_phase = {Phase("A"), Phase("B"), Phase("C")}

    # Get a network
    mes_network = network.from_ejson(ejson_filenames["U"])

    # Check all two ports on a single phase node have their phase set correctly
    assert mes_network.get_node_name_to_node_mapping()["node_5"].ports[0].phases == [Phase("A")]
    assert mes_network.get_node_name_to_node_mapping()["node_5"].ports[1].phases == [Phase("A")]

    # Check all four ports on a three-phase node have their phases set correctly
    assert mes_network.get_node_name_to_node_mapping()["node_4"].ports[0].phases == [Phase("A")]
    assert mes_network.get_node_name_to_node_mapping()["node_4"].ports[1].phases == [Phase("B")]
    assert set(mes_network.get_node_name_to_node_mapping()["node_4"].ports[2].phases) == three_phase
    assert set(mes_network.get_node_name_to_node_mapping()["node_4"].ports[3].phases) == three_phase


def test_automatically_set_electrical_port_phase_when_node_phases_dont_exist():
    """Check phase information is being parsed properly to ports if it doesn't exist on nodes"""

    # Define each asset
    connection_point = electrical.ElectricalBus()
    grid = electrical.ElectricalGrid()

    # Define connected assets
    connections = [
        (grid, connection_point),
    ]

    # Instantiate a MESNetworkBuilder
    builder = network.MESNetworkBuilder()

    # Create the network with the grid, connection_point and house
    mes_network = builder.build_network(nodes=[connection_point, grid], connections=connections)

    # Assert all phases on all nodes and ports are None
    for node in mes_network.nodes:
        assert node.phases is None

        for port in node.ports:
            assert port.phases is None


def test_automatically_set_electrical_port_phase_if_port_phases_exist():
    """Check phase information is being parsed properly to ports if it exists on ports"""

    # Define each asset
    connection_point = electrical.ElectricalBus(phases=[Phase.A])
    grid = electrical.ElectricalGrid(phases=[Phase.A])

    # Define phase on connection_point port
    connection_point.ports[0].phases = [Phase.A]

    # Define connected assets
    connections = [
        (grid, connection_point),
    ]

    # Instantiate a MESNetworkBuilder
    builder = network.MESNetworkBuilder()

    # Create the network with the grid, connection_point and house
    mes_network = builder.build_network(nodes=[connection_point, grid], connections=connections)

    # Assert all phases on all nodes and ports are [Phase.A]
    for node in mes_network.nodes:
        assert node.phases == [Phase.A]

        for port in node.ports:
            assert port.phases == [Phase.A]


def test_get_port_to_connected_nodes_map_for_nodes():
    """Test to check the function get_port_to_connected_nodes_map_for_nodes behaves as intended."""
    # Get test network
    mes_network = network.from_ejson(ejson_filenames["U"])

    # Check for a single node input
    mapping = mes_network.get_port_to_connected_nodes_map_for_nodes([mes_network.nodes[0]])
    assert len(mapping.keys()) == 1
    for asset in mapping.keys():
        assert isinstance(asset, Asset)

    for port_connected_asset_map in mapping.values():
        assert isinstance(port_connected_asset_map, dict)
        assert len(port_connected_asset_map.keys()) == 3

        for port, connected_asset in port_connected_asset_map.items():
            assert isinstance(port, Port)
            assert isinstance(connected_asset, Asset)

    # Check for two inputs
    mapping = mes_network.get_port_to_connected_nodes_map_for_nodes(mes_network.nodes[:2])
    assert len(mapping.keys()) == 2
    for asset in mapping.keys():
        assert isinstance(asset, Asset)

    for port_connected_asset_map in mapping.values():
        assert isinstance(port_connected_asset_map, dict)

        for port, connected_asset in port_connected_asset_map.items():
            assert isinstance(port, Port)
            assert isinstance(connected_asset, Asset)


def test_get_name_connectivity_data_from_with_auto_build_btm_network():
    # Define each asset
    connection_point = electrical.ElectricalBus(name="cp")
    grid = electrical.ElectricalGrid(name="grid")
    inverter = commodity_transformer.Inverter(name="inverter")
    solar = electrical.PV(name="pv")
    house = electrical.ElectricalLoad(name="load")
    battery = electrical.ElectricBattery(name="battery")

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
    mes_network = builder.build_network(nodes=nodes, connections=connections)

    connectivity_df = mes_network.get_name_connectivity_dataframe()

    actual_connectivity_df = pd.DataFrame(
        data={
            "cp": [0, 1, 1, 0, 1, 0],
            "grid": [1, 0, 0, 0, 0, 0],
            "inverter": [1, 0, 0, 1, 0, 1],
            "pv": [0, 0, 1, 0, 0, 0],
            "load": [1, 0, 0, 0, 0, 0],
            "battery": [0, 0, 1, 0, 0, 0],
        },
        index=["cp", "grid", "inverter", "pv", "load", "battery"],
    )

    assert connectivity_df.equals(actual_connectivity_df)
