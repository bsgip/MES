import pytest

from mes import network
from mes.custom_types import NamedPortConnection
from mes.domain import commodity_transformer, electrical, gas, thermal
from mes.domain.base import Asset
from mes.domain.base import Connection as BaseConnection
from mes.domain.base import Port
from mes.domain.configuration import Commodity, Phase, PortFlow, Units, VectorGroup
from mes.domain.custom_types import ComplexTuple
from mes.ejson_conversion import ejson_file_to_mes
from mes.network import InvalidNamedPortConnectionError, NoUniqueMesNetworkError

ejson_filenames = {
    "P": "tests/networks/ejson/P_LV_network.json",
    "U": "tests/networks/ejson/U_LV_network.json",
    "V": "tests/networks/ejson/V_LV_network.json",
}


def test_network_object_build():
    source_ports = [
        gas.GasPort(
            name="source_to_load_port",
            commodity=Commodity.Gas,
            flow_direction=PortFlow.Export,
        )
    ]

    load_ports = [
        gas.GasPort(
            name="load_to_source_port",
            commodity=Commodity.Gas,
            flow_direction=PortFlow.Import,
        )
    ]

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
    source_ports = [
        gas.GasPort(
            name="source_to_load_1_port",
            commodity=Commodity.Gas,
            flow_direction=PortFlow.Export,
        )
    ]

    load_1_ports = [
        gas.GasPort(
            name="load_1_to_source_port",
            commodity=Commodity.Gas,
            flow_direction=PortFlow.Import,
        )
    ]

    load_2_ports = [
        gas.GasPort(
            name="load_2_to_source_port",
            commodity=Commodity.Gas,
            flow_direction=PortFlow.Import,
        )
    ]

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
    source_ports = [
        gas.GasPort(
            name="source_to_load_port",
            commodity=Commodity.Gas,
            flow_direction=PortFlow.Export,
        )
    ]

    load_ports = [
        gas.GasPort(
            name="load_to_source_port",
            commodity=Commodity.Gas,
            flow_direction=PortFlow.Import,
        )
    ]

    source = gas.GasSource(ports=source_ports)
    load = gas.GasLoad(ports=load_ports)

    connection = BaseConnection(
        asset1=source,
        asset2=load,
        p1=source.ports_name_dict["source_to_load_port"],
        p2=load.ports_name_dict["load_to_source_port"],
    )

    mes_network = network.MESNetwork(
        nodes=[source, load],
        connections=[connection],
        ports_one_to_one=True,
        all_ports_must_have_connections=True,
    )
    assert isinstance(mes_network, network.MESNetwork)
    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 1
    assert mes_network.ports_one_to_one is True
    assert mes_network.all_ports_must_have_connections is True

    mes_network = network.MESNetwork(
        nodes=[source, load],
        connections=[connection],
        ports_one_to_one=True,
        all_ports_must_have_connections=False,
    )
    assert isinstance(mes_network, network.MESNetwork)
    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 1
    assert mes_network.ports_one_to_one is True
    assert mes_network.all_ports_must_have_connections is False

    mes_network = network.MESNetwork(
        nodes=[source, load],
        connections=[connection],
        ports_one_to_one=False,
        all_ports_must_have_connections=False,
    )
    assert isinstance(mes_network, network.MESNetwork)
    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 1
    assert mes_network.ports_one_to_one is False
    assert mes_network.all_ports_must_have_connections is False


def test_network_object_build_no_nodes_or_connections_error():
    # Cycle through options for no nodes and/or connections
    network.MESNetwork(
        nodes=[],
        connections=[],
        ports_one_to_one=False,
        all_ports_must_have_connections=True,
    )
    network.MESNetwork(
        nodes=[],
        connections=[],
        ports_one_to_one=True,
        all_ports_must_have_connections=True,
    )
    network.MESNetwork(
        nodes=[],
        connections=[],
        ports_one_to_one=True,
        all_ports_must_have_connections=False,
    )
    network.MESNetwork(
        nodes=[],
        connections=[],
        ports_one_to_one=False,
        all_ports_must_have_connections=False,
    )


def test_network_object_build_no_nodes_error():
    # If no connections are defined, _check_all_ports_have_connections should throw an error
    source_ports = [
        gas.GasPort(
            name="source_to_load_port",
            commodity=Commodity.Gas,
            flow_direction=PortFlow.Export,
        )
    ]

    load_ports = [
        gas.GasPort(
            name="load_to_source_port",
            commodity=Commodity.Gas,
            flow_direction=PortFlow.Import,
        )
    ]

    source = gas.GasSource(ports=source_ports)
    load = gas.GasLoad(ports=load_ports)

    connection = BaseConnection(
        asset1=source,
        asset2=load,
        p1=source.ports_name_dict["source_to_load_port"],
        p2=load.ports_name_dict["load_to_source_port"],
    )

    # No nodes or connections
    network.MESNetwork(
        nodes=[],
        connections=[connection],
        ports_one_to_one=False,
        all_ports_must_have_connections=True,
    )
    network.MESNetwork(
        nodes=[],
        connections=[connection],
        ports_one_to_one=True,
        all_ports_must_have_connections=True,
    )
    network.MESNetwork(
        nodes=[],
        connections=[connection],
        ports_one_to_one=True,
        all_ports_must_have_connections=False,
    )
    network.MESNetwork(
        nodes=[],
        connections=[connection],
        ports_one_to_one=False,
        all_ports_must_have_connections=False,
    )


def test_mesnetwork_check_port_uniqueness_validator():
    """Fails due to validator checking all ports across all nodes are unique"""
    port_name = "erronously_shared_port"
    ports = [
        gas.GasPort(
            name=port_name, commodity=Commodity.Gas, flow_direction=PortFlow.Both
        )
    ]

    source = gas.GasSource(ports=ports)
    load = gas.GasLoad(ports=ports)  # illegal reuse of port
    nodes = [source, load]

    with pytest.raises(ValueError):
        network.MESNetwork(nodes=nodes)


def test_mesnetwork_check_all_ports_have_connections_validator():
    # If no connections are defined, _check_all_ports_have_connections should throw an error
    source_ports = [
        gas.GasPort(
            name="source_to_load_port",
            commodity=Commodity.Gas,
            flow_direction=PortFlow.Export,
        )
    ]

    load_ports = [
        gas.GasPort(
            name="load_to_source_port",
            commodity=Commodity.Gas,
            flow_direction=PortFlow.Import,
        )
    ]

    source = gas.GasSource(ports=source_ports)
    load = gas.GasLoad(ports=load_ports)
    nodes = [source, load]

    # No nodes or connections
    with pytest.raises(ValueError):
        network.MESNetwork(
            nodes=nodes,
            connections=[],
            ports_one_to_one=False,
            all_ports_must_have_connections=True,
        )

    with pytest.raises(ValueError):
        network.MESNetwork(
            nodes=nodes,
            connections=[],
            ports_one_to_one=True,
            all_ports_must_have_connections=True,
        )

    network.MESNetwork(
        nodes=nodes,
        connections=[],
        ports_one_to_one=True,
        all_ports_must_have_connections=False,
    )
    network.MESNetwork(
        nodes=nodes,
        connections=[],
        ports_one_to_one=False,
        all_ports_must_have_connections=False,
    )


def test_mesnetwork_check_ports_are_one_to_one_validator():
    # If no connections are defined, _check_all_ports_have_connections should throw an error
    source_ports = [
        gas.GasPort(
            name="source_to_load_port",
            commodity=Commodity.Gas,
            flow_direction=PortFlow.Export,
        )
    ]

    load_ports = [
        gas.GasPort(
            name="load_to_source_port",
            commodity=Commodity.Gas,
            flow_direction=PortFlow.Import,
        )
    ]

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
    network.MESNetwork(
        nodes=nodes, connections=[connection_1, connection_2], ports_one_to_one=False
    )

    # If one to one is true, one to many connections are not allowed
    with pytest.raises(ValueError):
        network.MESNetwork(
            nodes=nodes, connections=[connection_1, connection_2], ports_one_to_one=True
        )


def test_auto_build_simple_network():
    # Automatically construct network
    auto_load = electrical.ElectricalLoad()
    auto_source = electrical.ElectricalSource()

    before_auto_load_port_name = auto_load.ports[0].name
    before_auto_source_port_name = auto_source.ports[0].name

    connections = [(auto_load, auto_source)]
    builder = network.MESNetworkBuilder()
    auto_mes_network = builder.build_network(
        nodes=[auto_source, auto_load], connections=connections
    )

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

    assert (
        mes_network.get_node_name_to_node_mapping()["load"].ports[0].name
        == "load_to_source_ac"
    )
    assert (
        mes_network.get_node_name_to_node_mapping()["source"].ports[0].name
        == "source_to_load_ac"
    )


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
        builder.build_network(
            nodes=[gas_source, electrical_load], connections=connections
        )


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
            name="connection_point_to_grid_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Both,
        ),
        electrical.ElectricalPort(
            name="connection_point_to_house_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Export,
        ),
        electrical.ElectricalPort(
            name="connection_point_to_inverter_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Both,
        ),
    ]

    inverter_ports = [
        electrical.ElectricalPort(
            name="inverter_to_connection_point_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Both,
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

    grid_ports = [
        electrical.ElectricalPort(
            name="grid_to_connection_point_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Both,
        )
    ]

    house_ports = [
        electrical.ElectricalPort(
            name="house_to_connection_point_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Import,
        )
    ]

    solar_ports = [
        electrical.ElectricalPort(
            name="solar_to_inverter_port",
            commodity=Commodity.DC,
            flow_direction=PortFlow.Export,
        )
    ]

    battery_ports = [
        electrical.ElectricalPort(
            name="battery_to_inverter_port",
            commodity=Commodity.DC,
            flow_direction=PortFlow.Both,
        )
    ]

    # Define each asset
    connection_point = electrical.ElectricalBus(
        name="connection_point",
        ports=connection_point_ports,
        commodity=Commodity.AC,
        phases=[Phase.A, Phase.N],
    )

    grid = electrical.ElectricalGrid(
        name="grid",
        ports=grid_ports,
        phases=[Phase.A, Phase.N],
        v_setpoint=(240, Units.V),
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
        nodes=[grid, connection_point, inverter, solar, house, battery],
        connections=connections,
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
            phases={Phase.A, Phase.B, Phase.C, Phase.N},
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
            phases={Phase.A, Phase.B, Phase.C, Phase.N},
        ),
        electrical.ElectricalPort(
            name="tx_to_building_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Both,
            phases={Phase.A, Phase.B, Phase.C, Phase.N},
        ),
    ]

    building_ports = [
        electrical.ElectricalPort(
            name="building_to_tx_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Both,
            phases={Phase.A, Phase.B, Phase.C, Phase.N},
        ),
        electrical.ElectricalPort(
            name="building_to_electrical_load_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Export,
            phases={Phase.A, Phase.B, Phase.C, Phase.N},
        ),
        electrical.ElectricalPort(
            name="building_to_chiller_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Export,
            phases={Phase.A, Phase.B, Phase.C, Phase.N},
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
            phases={Phase.A, Phase.B, Phase.C, Phase.N},
        ),
    ]

    chiller_ports = [
        electrical.ElectricalPort(
            name="chiller_to_building_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Import,
            phases={Phase.A, Phase.B, Phase.C, Phase.N},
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
        phases={Phase.A, Phase.B, Phase.C, Phase.N},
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

    mes_network_2 = builder.add_elements(
        mes_network=mes_network, nodes=[load_2], connections=[(load_2, source)]
    )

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
    assert (
        mes_network.all_ports_must_have_connections
        == mes_network_2.all_ports_must_have_connections
    )

    mes_network.to_echo()


def test_remove_element_to_network():
    # Automatically construct network
    load_1 = electrical.ElectricalLoad(name="load_1")
    load_2 = electrical.ElectricalLoad(name="load_2")
    source = electrical.ElectricalSource(name="source")

    connections = [(load_1, source), (load_2, source)]
    builder = network.MESNetworkBuilder()
    mes_network = builder.build_network(
        nodes=[load_1, source, load_2], connections=connections
    )

    assert len(mes_network.nodes) == 3
    assert len(mes_network.connections) == 2
    assert mes_network.nodes[0].name == "load_1"
    assert mes_network.nodes[1].name == "source"
    assert mes_network.connections[0].asset1.name == "load_1"
    assert mes_network.connections[0].asset2.name == "source"
    assert mes_network.connections[1].asset1.name == "load_2"
    assert mes_network.connections[1].asset2.name == "source"

    mes_network_2 = builder.remove_elements(
        mes_network=mes_network, nodes=[load_2], connections=[(load_2, source)]
    )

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
    assert (
        mes_network.all_ports_must_have_connections
        == mes_network_2.all_ports_must_have_connections
    )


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
    mes_network = builder.build_network(
        nodes=[load_1, source, load_2], connections=connections
    )

    with pytest.raises(Exception):
        builder.remove_elements(
            mes_network=mes_network, nodes=[], connections=[(load_2, source)]
        )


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
    auto_mes_network = builder.add_elements(
        auto_mes_network, nodes=[solar], connections=[(inverter, solar)]
    )

    # Add the Solar to the Inverter
    auto_mes_network = builder.add_elements(
        auto_mes_network, nodes=[battery], connections=[(inverter, battery)]
    )

    assert len(auto_mes_network.nodes) == 6
    assert len(auto_mes_network.connections) == 5


def test_replace_elements():
    """Tests replacing an electrical bus with another electrical bus in an existing MESNetwork"""

    # Define each asset
    connection_point = electrical.ElectricalBus()
    grid = electrical.ElectricalGrid()
    replacement_connection_point = electrical.ElectricalBus()
    replacement_connection_point_uid = replacement_connection_point.uid

    nodes = [connection_point, grid]

    # Define connected assets
    connections = [
        (grid, connection_point),
    ]

    # Instantiate a MESNetworkBuilder
    builder = network.MESNetworkBuilder()

    # Create the network with the grid, connection_point and house
    auto_mes_network = builder.build_network(nodes=nodes, connections=connections)

    # Add the Inverter to the connection point
    auto_mes_network = builder.replace_elements(
        mes_network=auto_mes_network,
        nodes=[(connection_point, replacement_connection_point)],
    )

    assert len(auto_mes_network.nodes) == 2
    assert len(auto_mes_network.connections) == 1
    assert auto_mes_network.nodes[1].uid == replacement_connection_point_uid


def test_replace_elements_with_connection_specifier():
    """Tests replacing an electrical bus with a partitioned multicommodity bus in an existing MESNetwork. This
    requires passing a connection specifier (commodity, partition) to help the network builder to connect the correct
    ports."""

    # Define each asset
    connection_point = electrical.ElectricalBus()
    grid = electrical.ElectricalGrid()
    replacement_connection_point = commodity_transformer.PartitionedMultiCommodityBus(
        partitions={
            "ac": {Commodity.AC},
            "heating": {Commodity.Thermal},
            "cooling": {Commodity.Thermal},
        }
    )
    replacement_connection_point_uid = replacement_connection_point.uid

    nodes = [connection_point, grid]

    # Define connected assets
    connections = [
        (grid, connection_point),
    ]

    # Instantiate a MESNetworkBuilder
    builder = network.MESNetworkBuilder()

    # Create the network with the grid, connection_point and house
    auto_mes_network = builder.build_network(nodes=nodes, connections=connections)

    # Add the Inverter to the connection point
    auto_mes_network = builder.replace_elements(
        mes_network=auto_mes_network,
        nodes=[(connection_point, replacement_connection_point)],
        connection_specifier=(Commodity.AC, "ac"),
    )

    assert len(auto_mes_network.nodes) == 2
    assert len(auto_mes_network.connections) == 1
    assert auto_mes_network.nodes[1].uid == replacement_connection_point_uid


def test_automatically_set_electrical_port_phase_if_node_phases_exist():
    """Check phase information is being parsed properly to ports if it exists on nodes"""

    # Define the three-phase set
    three_phase = {Phase.A, Phase.B, Phase.C}

    # Get a network
    mes_network = ejson_file_to_mes(ejson_filenames["U"])

    # Check all two ports on a single phase node have their phase set correctly
    assert mes_network.get_node_name_to_node_mapping()["node_5"].ports[0].phases == {
        Phase.A
    }
    assert mes_network.get_node_name_to_node_mapping()["node_5"].ports[1].phases == {
        Phase.A
    }

    # Check all four ports on a three-phase node have their phases set correctly
    assert mes_network.get_node_name_to_node_mapping()["node_4"].ports[0].phases == {
        Phase.A
    }
    assert mes_network.get_node_name_to_node_mapping()["node_4"].ports[1].phases == {
        Phase.B
    }
    assert (
        set(mes_network.get_node_name_to_node_mapping()["node_4"].ports[2].phases)
        == three_phase
    )
    assert (
        set(mes_network.get_node_name_to_node_mapping()["node_4"].ports[3].phases)
        == three_phase
    )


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
    mes_network = builder.build_network(
        nodes=[connection_point, grid], connections=connections
    )

    # Assert all phases on all nodes and ports are None
    for node in mes_network.nodes:
        assert node.phases == {Phase.UNKNOWN}

        for _ in node.ports:
            assert node.phases == {Phase.UNKNOWN}


@pytest.mark.parametrize(
    "cp_phases, grid_phases, expected_phases",
    [
        ({Phase.A}, {Phase.A}, {Phase.A}),
        ({Phase.A, Phase.B}, {Phase.B}, {Phase.B}),
        ({Phase.B}, {Phase.A, Phase.B}, {Phase.B}),
        ({Phase.A, Phase.B}, {Phase.B, Phase.C}, {Phase.B}),
        ({Phase.A, Phase.B}, {Phase.A, Phase.B}, {Phase.A, Phase.B}),
    ],
)
def test_automatically_set_port_phases_from_node_phases(
    cp_phases: set[Phase], grid_phases: set[Phase], expected_phases: set[Phase]
):
    """Check phase information is being parsed properly to ports if it exists on ports"""

    # Define each asset
    connection_point = electrical.ElectricalBus(phases=cp_phases)
    grid = electrical.ElectricalGrid(phases=grid_phases)

    # Define connected assets
    connections = [
        (grid, connection_point),
    ]

    # Instantiate a MESNetworkBuilder
    builder = network.MESNetworkBuilder()

    # Create the network with the grid, connection_point and house
    mes_network = builder.build_network(
        nodes=[connection_point, grid], connections=connections
    )

    # Assert all phases on all nodes and ports are {Phase.A}
    for node in mes_network.nodes:
        for port in node.ports:
            assert port.phases == expected_phases


@pytest.mark.parametrize(
    "cp_phases, grid_phases",
    [
        # Phases must be common to both nodes otherwise raises exception
        ({Phase.A}, {Phase.UNKNOWN}),
        ({Phase.UNKNOWN}, {Phase.A}),
        ({Phase.C}, {Phase.A}),
    ],
)
def test_automatically_set_port_phases_from_node_phases_raises_exception(
    cp_phases: set[Phase], grid_phases: set[Phase]
):
    """Check mismatched phases information raises exception"""

    # Define each asset
    connection_point = electrical.ElectricalBus(phases=cp_phases)
    grid = electrical.ElectricalGrid(phases=grid_phases)

    # Define connected assets
    connections = [
        (grid, connection_point),
    ]

    # Instantiate a MESNetworkBuilder
    builder = network.MESNetworkBuilder(strict_phase_matching=True)

    # Create the network with the grid, connection_point and house
    with pytest.raises(NoUniqueMesNetworkError):
        _ = builder.build_network(
            nodes=[connection_point, grid], connections=connections
        )


def test_get_port_to_connected_nodes_map_for_nodes():
    """Test to check the function get_port_to_connected_nodes_map_for_nodes behaves as intended."""
    # Get test network
    mes_network = ejson_file_to_mes(ejson_filenames["U"])

    # Check for a single node input
    mapping = mes_network.get_port_to_connected_nodes_map_for_nodes(
        [mes_network.nodes[0]]
    )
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
    mapping = mes_network.get_port_to_connected_nodes_map_for_nodes(
        mes_network.nodes[:2]
    )
    assert len(mapping.keys()) == 2
    for asset in mapping.keys():
        assert isinstance(asset, Asset)

    for port_connected_asset_map in mapping.values():
        assert isinstance(port_connected_asset_map, dict)

        for port, connected_asset in port_connected_asset_map.items():
            assert isinstance(port, Port)
            assert isinstance(connected_asset, Asset)


@pytest.mark.parametrize(
    "flow_1, flow_2, expected",
    [
        (PortFlow.Import, PortFlow.Import, False),
        (PortFlow.Export, PortFlow.Export, False),
        (PortFlow.Import, PortFlow.Export, True),
        (PortFlow.Export, PortFlow.Import, True),
        (PortFlow.Import, PortFlow.Both, True),
        (PortFlow.Export, PortFlow.Both, True),
        (PortFlow.Both, PortFlow.Import, True),
        (PortFlow.Both, PortFlow.Export, True),
    ],
)
def test_flows_compatible(flow_1, flow_2, expected):
    assert network.MESNetworkBuilder._flows_compatible(flow_1, flow_2) == expected


@pytest.mark.parametrize(
    "port_1, port_2, strict_phase_matching,expected",
    [
        (
            Port(commodity=Commodity.Gas, flow_direction=PortFlow.Import),
            Port(commodity=Commodity.Gas, flow_direction=PortFlow.Export),
            True,
            True,
        ),
        (
            electrical.ElectricalPort(
                commodity=Commodity.AC, flow_direction=PortFlow.Import, phases={Phase.A}
            ),
            electrical.ElectricalPort(
                commodity=Commodity.AC, flow_direction=PortFlow.Export, phases={Phase.A}
            ),
            True,
            True,
        ),
        (
            electrical.ElectricalPort(
                commodity=Commodity.AC, flow_direction=PortFlow.Import, phases={Phase.A}
            ),
            electrical.ElectricalPort(
                commodity=Commodity.AC, flow_direction=PortFlow.Export, phases={Phase.A}
            ),
            False,  # disable strict phase matching, sanity check
            True,
        ),
        (
            electrical.ElectricalPort(
                commodity=Commodity.AC,
                flow_direction=PortFlow.Import,
                phases={Phase.A, Phase.C},
            ),
            electrical.ElectricalPort(
                commodity=Commodity.AC, flow_direction=PortFlow.Export, phases={Phase.C}
            ),
            True,
            True,
        ),
        (
            electrical.ElectricalPort(
                commodity=Commodity.AC,
                flow_direction=PortFlow.Import,
                phases={Phase.A, Phase.C},
            ),
            electrical.ElectricalPort(
                commodity=Commodity.AC, flow_direction=PortFlow.Export, phases={Phase.C}
            ),
            False,  # disable strict phase matching, sanity check
            True,
        ),
        (
            Port(commodity=Commodity.Gas, flow_direction=PortFlow.Import),
            Port(commodity=Commodity.Gas, flow_direction=PortFlow.Import),
            True,
            False,  # incompatible flows
        ),
        (
            electrical.ElectricalPort(
                commodity=Commodity.AC, flow_direction=PortFlow.Import
            ),
            Port(commodity=Commodity.Gas, flow_direction=PortFlow.Export),
            True,
            False,  # different commodity
        ),
        (
            electrical.ElectricalPort(
                commodity=Commodity.AC, flow_direction=PortFlow.Import, phases={Phase.A}
            ),
            electrical.ElectricalPort(
                commodity=Commodity.AC, flow_direction=PortFlow.Export, phases={Phase.B}
            ),
            True,
            False,  # no phases in common
        ),
        (
            electrical.ElectricalPort(
                commodity=Commodity.AC, flow_direction=PortFlow.Import, phases={Phase.A}
            ),
            electrical.ElectricalPort(
                commodity=Commodity.AC, flow_direction=PortFlow.Export, phases={Phase.B}
            ),
            False,
            True,  # no phases in common but strict phase matching disabled
        ),
    ],
)
def test_ports_compatible(port_1, port_2, strict_phase_matching, expected):
    assert (
        network.MESNetworkBuilder._ports_compatible(
            port_1, port_2, strict_phase_matching=strict_phase_matching
        )
        == expected
    )


@pytest.mark.parametrize(
    "port_1,port_2,partition,expected",
    [
        (
            electrical.ElectricalPort(
                commodity=Commodity.AC,
                flow_direction=PortFlow.Import,
                phases={Phase.A},
                partition=None,
            ),
            electrical.ElectricalPort(
                commodity=Commodity.AC,
                flow_direction=PortFlow.Export,
                phases={Phase.A},
                partition=None,
            ),
            None,
            True,
        ),
        (
            electrical.ElectricalPort(
                commodity=Commodity.AC,
                flow_direction=PortFlow.Import,
                phases={Phase.A},
                partition=None,
            ),
            electrical.ElectricalPort(
                commodity=Commodity.AC,
                flow_direction=PortFlow.Export,
                phases={Phase.A},
                partition=None,
            ),
            "partition_1",
            True,
        ),
        (
            electrical.ElectricalPort(
                commodity=Commodity.AC,
                flow_direction=PortFlow.Import,
                phases={Phase.A},
                partition="partition_1",
            ),
            electrical.ElectricalPort(
                commodity=Commodity.AC,
                flow_direction=PortFlow.Export,
                phases={Phase.A},
                partition=None,
            ),
            "partition_1",
            True,
        ),
        (
            electrical.ElectricalPort(
                commodity=Commodity.AC,
                flow_direction=PortFlow.Import,
                phases={Phase.A},
                partition="partition_1",
            ),
            electrical.ElectricalPort(
                commodity=Commodity.AC,
                flow_direction=PortFlow.Export,
                phases={Phase.A},
                partition="partition_1",
            ),
            "partition_1",
            True,
        ),
        (
            electrical.ElectricalPort(
                commodity=Commodity.AC,
                flow_direction=PortFlow.Import,
                phases={Phase.A},
                partition="partition_1",
            ),
            electrical.ElectricalPort(
                commodity=Commodity.AC,
                flow_direction=PortFlow.Export,
                phases={Phase.A},
                partition="partition_2",
            ),
            "partition_1",
            False,  # only one port is in the above partition
        ),
        (
            electrical.ElectricalPort(
                commodity=Commodity.AC,
                flow_direction=PortFlow.Import,
                phases={Phase.A},
                partition="partition_1",
            ),
            electrical.ElectricalPort(
                commodity=Commodity.AC,
                flow_direction=PortFlow.Export,
                phases={Phase.A},
                partition="partition_2",
            ),
            "partition_2",
            False,  # only one port is in the above partition
        ),
        (
            electrical.ElectricalPort(
                commodity=Commodity.AC,
                flow_direction=PortFlow.Import,
                phases={Phase.A},
                partition="partition_1",
            ),
            electrical.ElectricalPort(
                commodity=Commodity.AC,
                flow_direction=PortFlow.Export,
                phases={Phase.A},
                partition="partition_2",
            ),
            "partition_3",
            False,  # neither port is in the above partition
        ),
    ],
)
def test_ports_compatible_supplying_partitioning(port_1, port_2, partition, expected):
    assert (
        network.MESNetworkBuilder._ports_compatible(port_1, port_2, partition=partition)
        == expected
    )


@pytest.mark.parametrize(
    "port_1, port_2, expected",
    [
        (
            Port(commodity=Commodity.Gas, flow_direction=PortFlow.Import),
            Port(commodity=Commodity.Gas, flow_direction=PortFlow.Import),
            True,
        ),
        (
            electrical.ElectricalPort(
                commodity=Commodity.AC, flow_direction=PortFlow.Export, phases={Phase.A}
            ),
            electrical.ElectricalPort(
                commodity=Commodity.AC, flow_direction=PortFlow.Export, phases={Phase.A}
            ),
            True,
        ),
        (
            Port(commodity=Commodity.Gas, flow_direction=PortFlow.Import),
            Port(commodity=Commodity.Water, flow_direction=PortFlow.Import),
            False,  # different commodity
        ),
        (
            electrical.ElectricalPort(
                commodity=Commodity.AC, flow_direction=PortFlow.Import, phases={Phase.A}
            ),
            electrical.ElectricalPort(
                commodity=Commodity.DC, flow_direction=PortFlow.Import, phases={Phase.A}
            ),
            False,  # different commodity
        ),
        (
            Port(commodity=Commodity.Gas, flow_direction=PortFlow.Import),
            Port(commodity=Commodity.Gas, flow_direction=PortFlow.Export),
            False,  # different flows
        ),
        (
            electrical.ElectricalPort(
                commodity=Commodity.AC,
                flow_direction=PortFlow.Export,
                phases={Phase.A, Phase.C},
            ),
            electrical.ElectricalPort(
                commodity=Commodity.AC, flow_direction=PortFlow.Export, phases={Phase.C}
            ),
            False,
        ),  # phases different
        (
            electrical.ElectricalPort(
                commodity=Commodity.AC, flow_direction=PortFlow.Import, phases={Phase.A}
            ),
            electrical.ElectricalPort(
                commodity=Commodity.AC, flow_direction=PortFlow.Import, phases={Phase.B}
            ),
            False,  # phases different
        ),
    ],
)
def test_ports_equivalent(port_1, port_2, expected):
    assert network.MESNetworkBuilder._ports_equivalent(port_1, port_2) == expected


@pytest.mark.parametrize(
    "port_pairs, expected",
    [
        (
            [
                (
                    Port(commodity=Commodity.Gas, flow_direction=PortFlow.Import),
                    Port(commodity=Commodity.Gas, flow_direction=PortFlow.Export),
                ),
                (
                    Port(commodity=Commodity.Gas, flow_direction=PortFlow.Import),
                    Port(commodity=Commodity.Gas, flow_direction=PortFlow.Export),
                ),
            ],
            True,
        ),
        (
            [
                (
                    electrical.ElectricalPort(
                        commodity=Commodity.AC,
                        flow_direction=PortFlow.Import,
                        phases={Phase.A},
                    ),
                    electrical.ElectricalPort(
                        commodity=Commodity.AC,
                        flow_direction=PortFlow.Export,
                        phases={Phase.A},
                    ),
                ),
                (
                    electrical.ElectricalPort(
                        commodity=Commodity.AC,
                        flow_direction=PortFlow.Import,
                        phases={Phase.A},
                    ),
                    electrical.ElectricalPort(
                        commodity=Commodity.AC,
                        flow_direction=PortFlow.Export,
                        phases={Phase.A},
                    ),
                ),
            ],
            True,
        ),
        (
            [
                (
                    Port(commodity=Commodity.Gas, flow_direction=PortFlow.Import),
                    Port(commodity=Commodity.Gas, flow_direction=PortFlow.Export),
                ),
                (
                    Port(commodity=Commodity.Hydrogen, flow_direction=PortFlow.Import),
                    Port(commodity=Commodity.Gas, flow_direction=PortFlow.Export),
                ),
            ],
            False,  # second item in the list has a different commodity for port 1
        ),
        (
            [
                (
                    Port(commodity=Commodity.Gas, flow_direction=PortFlow.Import),
                    Port(commodity=Commodity.Gas, flow_direction=PortFlow.Export),
                ),
                (
                    Port(commodity=Commodity.Gas, flow_direction=PortFlow.Import),
                    Port(commodity=Commodity.Hydrogen, flow_direction=PortFlow.Export),
                ),
            ],
            False,  # second item in the list has a different commodity for port 2
        ),
        (
            [
                (
                    Port(commodity=Commodity.Gas, flow_direction=PortFlow.Import),
                    Port(commodity=Commodity.Gas, flow_direction=PortFlow.Export),
                ),
                (
                    Port(commodity=Commodity.Gas, flow_direction=PortFlow.Both),
                    Port(commodity=Commodity.Gas, flow_direction=PortFlow.Export),
                ),
            ],
            False,  # second item in the list has a different flow direction for port 1
        ),
        (
            [
                (
                    Port(commodity=Commodity.Gas, flow_direction=PortFlow.Import),
                    Port(commodity=Commodity.Gas, flow_direction=PortFlow.Export),
                ),
                (
                    Port(commodity=Commodity.Gas, flow_direction=PortFlow.Import),
                    Port(commodity=Commodity.Gas, flow_direction=PortFlow.Both),
                ),
            ],
            False,  # second item in the list has a different flow direction for port 2
        ),
        (
            [
                (
                    electrical.ElectricalPort(
                        commodity=Commodity.AC,
                        flow_direction=PortFlow.Import,
                        phases={Phase.UNKNOWN},
                    ),
                    electrical.ElectricalPort(
                        commodity=Commodity.AC,
                        flow_direction=PortFlow.Export,
                        phases={Phase.A},
                    ),
                ),
                (
                    electrical.ElectricalPort(
                        commodity=Commodity.AC,
                        flow_direction=PortFlow.Import,
                        phases={Phase.A},
                    ),
                    electrical.ElectricalPort(
                        commodity=Commodity.AC,
                        flow_direction=PortFlow.Export,
                        phases={Phase.A},
                    ),
                ),
                (
                    electrical.ElectricalPort(
                        commodity=Commodity.AC,
                        flow_direction=PortFlow.Import,
                        phases={Phase.A},
                    ),
                    electrical.ElectricalPort(
                        commodity=Commodity.AC,
                        flow_direction=PortFlow.Export,
                        phases={Phase.A},
                    ),
                ),
            ],
            False,  # first item in the list has a different phase for port 1
        ),
    ],
)
def test_all_port_pairs_equivalent(port_pairs, expected):
    assert (
        network.MESNetworkBuilder._all_port_pairs_equivalent(port_pairs=port_pairs)
        == expected
    )


@pytest.mark.parametrize(
    "asset_1, asset_2, commodity_override",
    # List of pairs of assets that could be theoretically connected
    # TODO
    # - Remove pairs of assets that could never be connected
    # - Add any missing pairs
    # - Determine how to connect GasStorage to other assets
    [
        # electrical to electrical
        (electrical.ElectricalGrid(), electrical.ElectricalBus(), None),
        (electrical.ElectricalGrid(), electrical.ElectricalLine(), None),
        (electrical.ElectricalGrid(), electrical.PowerTransformer(), None),
        (electrical.ElectricalGrid(), electrical.ElectricalLoad(), None),
        (electrical.ElectricalGrid(), electrical.EV(), None),
        (electrical.ElectricalBus(), electrical.ElectricalLine(), None),
        (electrical.ElectricalBus(), electrical.PowerTransformer(), None),
        (electrical.ElectricalBus(), electrical.ElectricalLoad(), None),
        (
            electrical.ElectricalLine(),
            electrical.ElectricalLine(),
            None,
        ),  # self connection
        (electrical.ElectricalLine(), electrical.PowerTransformer(), None),
        (electrical.ElectricalLine(), electrical.ElectricalLoad(), None),
        (electrical.PowerTransformer(), electrical.ElectricalLoad(), None),
        (electrical.PowerTransformer(), electrical.ElectricalLoad(), None),
        (electrical.ElectricalSource(), electrical.ElectricalLoad(), None),
        (electrical.ElectricalSource(), electrical.EV(), None),
        # electrical to commodity transformer
        (
            electrical.ElectricalBus(phases={Phase.A}),
            commodity_transformer.Inverter(phases={Phase.A}),
            None,
        ),
        (commodity_transformer.Inverter(phases={Phase.A}), electrical.PV(), None),
        (
            commodity_transformer.Inverter(phases={Phase.A}),
            electrical.ElectricBattery(),
            None,
        ),
        (
            commodity_transformer.MultiCommodityBus(),
            electrical.ElectricalSource(),
            None,
        ),
        (commodity_transformer.MultiCommodityBus(), electrical.ElectricalLoad(), None),
        (
            electrical.ElectricalBus(phases={Phase.A}),
            commodity_transformer.Chiller(phases={Phase.A}),
            None,
        ),
        (
            electrical.ElectricalBus(phases={Phase.A}),
            commodity_transformer.HeatPump(phases={Phase.A}),
            None,
        ),
        (
            commodity_transformer.MultiCommodityBus(),
            electrical.ElectricalSource(),
            None,
        ),
        (commodity_transformer.MultiCommodityBus(), electrical.ElectricalLoad(), None),
        (
            electrical.ElectricalBus(phases={Phase.A}),
            commodity_transformer.Chiller(phases={Phase.A}),
            None,
        ),
        (
            electrical.ElectricalBus(phases={Phase.A}),
            commodity_transformer.HeatPump(phases={Phase.A}),
            None,
        ),
        # commodity transformer to commodity transformer
        (
            commodity_transformer.MultiCommodityBus(),
            commodity_transformer.Chiller(phases={Phase.A}),
            None,
        ),
        (
            commodity_transformer.MultiCommodityBus(),
            commodity_transformer.HeatPump(phases={Phase.A}),
            None,
        ),
        (
            commodity_transformer.MultiCommodityBus(),
            commodity_transformer.Boiler(),
            Commodity.Gas,
        ),  # requires commodity override
        (
            commodity_transformer.MultiCommodityBus(),
            commodity_transformer.Boiler(),
            Commodity.Thermal,
        ),  # requires commodity override
        # gas to gas
        (gas.GasGrid(), gas.GasConnector(), None),
        (gas.GasGrid(), gas.GasLine(), None),
        (gas.GasGrid(), gas.GasLoad(), None),
        (gas.GasGrid(), gas.GasSource(), None),
        (gas.GasGrid(), gas.GasStorage(), None),
        (gas.GasConnector(), gas.GasLine(), None),
        (gas.GasConnector(), gas.GasLoad(), None),
        (gas.GasConnector(), gas.GasSource(), None),
        (gas.GasConnector(), gas.GasStorage(), None),
        (gas.GasLine(), gas.GasLine(), None),  # self connection
        (gas.GasLine(), gas.GasLoad(), None),
        (gas.GasLine(), gas.GasSource(), None),
        (gas.GasLine(), gas.GasStorage(), None),
        (gas.GasSource(), gas.GasLoad(), None),
        (gas.GasSource(), gas.GasStorage(), None),
        (gas.GasLoad(), gas.GasStorage(), None),
        # gas to commodity transformer
        (commodity_transformer.MultiCommodityBus(), gas.GasGrid(), None),
        (commodity_transformer.MultiCommodityBus(), gas.GasConnector(), None),
        (commodity_transformer.MultiCommodityBus(), gas.GasLine(), None),
        (commodity_transformer.MultiCommodityBus(), gas.GasLoad(), None),
        (commodity_transformer.MultiCommodityBus(), gas.GasSource(), None),
        (commodity_transformer.MultiCommodityBus(), gas.GasStorage(), None),
        (commodity_transformer.Boiler(), gas.GasGrid(), None),
        (commodity_transformer.Boiler(), gas.GasConnector(), None),
        (commodity_transformer.Boiler(), gas.GasLine(), None),
        (commodity_transformer.Boiler(), gas.GasSource(), None),
        (commodity_transformer.Boiler(), gas.GasStorage(), None),
        # thermal to thermal
        (thermal.ThermalLine(), thermal.ThermalLine(), None),
        (thermal.ThermalLine(), thermal.Reservoir(), None),
        (thermal.ThermalLine(), thermal.EnvironmentReservoir(), None),
        (thermal.ThermalLine(), thermal.HeatExchanger(), None),
        (thermal.ThermalLine(), thermal.MagicResistiveHeater(), None),
        (thermal.ThermalLine(), thermal.MagicHeatPump(), None),
    ],
)
def test_get_compatible_default_ports(asset_1, asset_2, commodity_override):
    # Test pairs of assets that could be connectable through default ports
    # No assert needed since '_get_compatible_default_ports' raise an exception if it can't determine any
    # compatible default ports

    # Copy the ports to discarded_default_ports
    for asset in [asset_1, asset_2]:
        if asset.discarded_default_ports is None:
            asset.discarded_default_ports = asset.ports

    network.MESNetworkBuilder._get_compatible_default_ports(
        asset_1, asset_2, commodity_override, strict_phase_matching=True
    )


@pytest.mark.parametrize(
    "asset_1, asset_2, partition",
    [
        # Pairs of assets that don't have partitions
        (electrical.ElectricalGrid(), electrical.ElectricalBus(), None),
        (
            electrical.ElectricalGrid(),
            electrical.ElectricalBus(),
            "gas",
        ),  # Assets don't have partitions so "gas" partition is ignored
        # partitioned
        (
            commodity_transformer.PartitionedMultiCommodityBus(
                partitions={
                    "ac": {Commodity.AC},
                    "thermal": {Commodity.Thermal},
                    "gas": {Commodity.Gas},
                }
            ),
            electrical.ElectricalLoad(),
            None,
        ),
        (
            commodity_transformer.PartitionedMultiCommodityBus(
                partitions={
                    "ac": {Commodity.AC},
                    "thermal": {Commodity.Thermal},
                    "gas": {Commodity.Gas},
                }
            ),
            electrical.ElectricalLoad(),
            "ac",
        ),
    ],
)
def test_get_compatible_default_ports_with_partitions(asset_1, asset_2, partition):
    # Test pairs of assets that could be connectable through default ports
    # No assert needed since '_get_compatible_default_ports' raise an exception if it can't determine any
    # compatible default ports

    # Copy the ports to discarded_default_ports
    for asset in [asset_1, asset_2]:
        if asset.discarded_default_ports is None:
            asset.discarded_default_ports = asset.ports

    network.MESNetworkBuilder._get_compatible_default_ports(
        asset_1, asset_2, Commodity.AC, strict_phase_matching=True, partition=partition
    )


@pytest.mark.parametrize(
    "asset_1, asset_2, partition",
    [
        (
            commodity_transformer.PartitionedMultiCommodityBus(
                partitions={
                    "ac": {Commodity.AC},
                    "thermal": {Commodity.Thermal},
                    "gas": {Commodity.Gas},
                }
            ),
            electrical.ElectricalLoad(),
            "thermal",  # electrical load has not thermal port
        ),
        (
            commodity_transformer.PartitionedMultiCommodityBus(
                partitions={
                    "ac": {Commodity.AC},
                    "thermal": {Commodity.Thermal},
                    "gas": {Commodity.Gas},
                }
            ),
            electrical.ElectricalLoad(),
            "not-a-valid-partition-name",  # this partition is not part of the PartitionedMultiCommodityBus
        ),
    ],
)
def test_get_compatible_default_ports_with_partitions_raise_exception(
    asset_1, asset_2, partition
):
    # Test pairs of assets that could be connectable through default ports
    # No assert needed since '_get_compatible_default_ports' raise an exception if it can't determine any
    # compatible default ports

    # Copy the ports to discarded_default_ports
    for asset in [asset_1, asset_2]:
        if asset.discarded_default_ports is None:
            asset.discarded_default_ports = asset.ports

    with pytest.raises(NoUniqueMesNetworkError):
        network.MESNetworkBuilder._get_compatible_default_ports(
            asset_1,
            asset_2,
            Commodity.AC,
            strict_phase_matching=True,
            partition=partition,
        )


@pytest.mark.parametrize(
    "asset_1, asset_2, commodity_override",
    # A selection of pairs of assets that should fail
    [
        (
            electrical.ElectricalBus(),
            commodity_transformer.Inverter(phases={Phase.A}),
            None,
        ),  # no common phases
        (
            electrical.ElectricalGrid(phases={Phase.A}),
            electrical.ElectricalLine(phases={Phase.B}),
            None,
        ),  # no common phases
        (electrical.ElectricalBus(), electrical.PV(), None),  # commodity mismatch
        (
            electrical.ElectricalBus(),
            electrical.ElectricBattery(),
            None,
        ),  # commodity mismatch
        (
            commodity_transformer.Boiler(),
            electrical.ElectricalGrid(),
            None,
        ),  # commodity mismatch
        (gas.GasLoad(), thermal.Reservoir(), None),  # commodity mismatch
        (
            commodity_transformer.MultiCommodityBus(),
            commodity_transformer.Boiler(),
            None,
        ),  # requires commodity override of Commodity.Gas to remove ambiguity
        (
            electrical.ElectricalSource(),
            electrical.ElectricalSource(),
            None,
        ),  # incompatible port flows (export to export)
        (
            electrical.ElectricalLoad(),
            electrical.ElectricalLoad(),
            None,
        ),  # incompatible port flows (import to import)
    ],
)
def test_get_compatible_default_ports_raises_exception(
    asset_1, asset_2, commodity_override
):
    # Test pairs of assets that could be connectable through default ports
    # No assert needed since '_get_compatible_default_ports' raise an exception if it can't determine any
    # compatible default ports

    # Copy the ports to discarded_default_ports
    for asset in [asset_1, asset_2]:
        if asset.discarded_default_ports is None:
            asset.discarded_default_ports = asset.ports
    with pytest.raises(NoUniqueMesNetworkError):
        network.MESNetworkBuilder._get_compatible_default_ports(
            asset_1, asset_2, commodity_override, strict_phase_matching=True
        )


@pytest.mark.parametrize(
    "asset_1, asset_2, port_name_1, port_name_2",
    [
        (
            thermal.ThermalBus(),
            commodity_transformer.ParameterisedChiller(),
            None,
            "cooling_out_port",
        ),
        (
            thermal.ThermalBus(),
            commodity_transformer.ParameterisedHeatPump(),
            None,
            "heating_out_port",
        ),
        (
            thermal.ThermalBus(),
            commodity_transformer.ParameterisedChiller(add_heat_rejection_port=True),
            None,
            "heat_rejection_port",
        ),
        (
            thermal.ThermalBus(),
            commodity_transformer.ParameterisedHeatPump(
                add_heat_intake_rejection_port=True
            ),
            None,
            "heat_intake_rejection_port",
        ),
    ],
)
def test_get_compatible_port_for_named_port_connection(
    asset_1, asset_2, port_name_1, port_name_2
):
    # Copy the ports to discarded_default_ports
    for asset in [asset_1, asset_2]:
        if asset.discarded_default_ports is None:
            asset.discarded_default_ports = asset.ports

    named_port_connection = NamedPortConnection(
        asset_1=asset_1,
        asset_2=asset_2,
        port_name_1=port_name_1,
        port_name_2=port_name_2,
    )
    network.MESNetworkBuilder._get_compatible_port_for_named_port_connection(
        connection=named_port_connection
    )


def test_get_compatible_port_for_named_port_connection_raise_exception():
    # The assets don't matter here only that both port names are None
    named_port_connection = NamedPortConnection(
        asset_1=electrical.ElectricalLoad(),
        asset_2=electrical.ElectricalLoad(),
        port_name_1=None,
        port_name_2=None,
    )
    with pytest.raises(InvalidNamedPortConnectionError):
        network.MESNetworkBuilder._get_compatible_port_for_named_port_connection(
            connection=named_port_connection
        )
