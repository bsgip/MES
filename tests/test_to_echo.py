from typing import List, Tuple

import numpy as np
import pytest
from echo.configuration import Flows
from echo.configuration import Units as EchoUnits
from echo.models.agnostic import AggregationNode as EchoAggregationNode
from echo.models.agnostic import FixedPort as EchoFixedPort
from echo.models.agnostic import FlexPort as EchoFlexPort
from echo.models.agnostic import (
    PartitionedMultiCommodityTellegenNode as EchoPartitionedMultiCommodityTellegenNode,
)
from echo.models.agnostic import ThreeWayValveNode as EchoThreeWayValveNode
from echo.models.base import Node
from echo.models.electrical import EV as EchoEV
from echo.models.electrical import EVV0G as EchoEVV0G
from echo.models.electrical import EVV1G as EchoEVV1G
from echo.models.electrical import EVV2G as EchoEVV2G
from echo.models.electrical import ElectricalDemand, ElectricalGeneration
from echo.models.electrical import EVWithProfile as EchoEVWithProfile
from echo.models.electrical import MobileElectricalStorage
from echo.models.gas import GasBoilerFixedCOP as EchoGasBoiler
from echo.models.scenario import ScenarioSettings, engine_settings_from_environment
from echo.objectives.base import ObjectiveSet
from echo.objectives.tariff import ImportTariff, ThroughputCost
from echo.optimiser import optimise

from mes import network
from mes.domain.base import Connection
from mes.domain.commodity_transformer import (
    Inverter,
    MultiCommodityBus,
    ParameterisedChiller,
    ParameterisedHeatPump,
    PartitionedMultiCommodityBus,
    SimpleChiller,
    SimpleGasBoiler,
    SimpleHeatPump,
)
from mes.domain.configuration import Commodity, EVChargeMode, Phase, PortFlow, Units
from mes.domain.electrical import (
    EV,
    PV,
    ElectricalBus,
    ElectricalGrid,
    ElectricalLine,
    ElectricalLoad,
    ElectricalPort,
    ElectricalSource,
    ElectricBattery,
    PowerTransformer,
)
from mes.domain.gas import GasGrid, GasLoad, GasPort, GasSource
from mes.domain.thermal import (
    HeatAggregationNode,
    HeatingDemand,
    HeatingSource,
    SimpleThermalStorage,
    ThermalBus,
    ThermalThreeWayValve,
)
from mes.ejson_conversion import ejson_file_to_mes
from mes.network import MESNetworkBuilder
from mes.parser.echo_map import (
    map_electric_battery,
    map_electrical_source,
    map_ev,
    map_gas_boiler,
    map_gas_grid,
    map_gas_load,
    map_gas_source,
    map_heat_aggregation_node,
    map_heating_demand,
    map_heating_source,
    map_inverter,
    map_multicommodity_bus,
    map_parameterised_chiller,
    map_parameterised_heatpump,
    map_partitioned_multicommodity_bus,
    map_simple_chiller,
    map_simple_heatpump,
    map_simple_thermal_storage,
    map_thermal_bus,
    map_thermal_threeway_valve,
    mes_commodity_to_echo_units_map,
    mes_connection_to_echo_connection,
)

ejson_filenames = {
    "P": "tests/ejson_test_networks/P_LV_network.json",
    "U": "tests/ejson_test_networks/U_LV_network.json",
    "V": "tests/ejson_test_networks/V_LV_network.json",
}


def test_lvft_network_u_from_ejson():
    # Read in network from ejson
    mes_network = ejson_file_to_mes(ejson_filenames["U"])
    assert len(mes_network.nodes) == 20
    assert len(mes_network.connections) == 19

    # Convert network to echo
    echo_network = mes_network.to_echo()
    assert len(echo_network.node_name_list()) == 20
    assert len(echo_network.edge_list()) == 19


def test_lvft_network_v_from_ejson():
    mes_network = ejson_file_to_mes(ejson_filenames["V"])
    assert len(mes_network.nodes) == 34
    assert len(mes_network.connections) == 33

    # Convert network to echo
    echo_network = mes_network.to_echo()
    assert len(echo_network.node_name_list()) == 34
    assert len(echo_network.edge_list()) == 33


def test_lvft_network_p_from_ejson():
    mes_network = ejson_file_to_mes(ejson_filenames["P"])
    mes_network.to_echo()


def test_lvft_network_u_from_ejson_with_basic_flow_calc():
    # Read in network from ejson and convert to echo
    mes_network = ejson_file_to_mes(ejson_filenames["U"])
    echo_network = mes_network.to_echo()

    # Define some load profiles for the ElectricalLoad objects
    load_ts = [5] * 6

    # Get all the load names from the mes_network
    load_names = [
        node.name for node in mes_network.nodes if isinstance(node, ElectricalLoad)
    ]

    # Get the ElectricalDemand port names from the load objects
    load_name_to_port_name_map = {
        node_name: port_names[0]
        for node_name, port_names in mes_network.get_node_name_to_port_names_mapping().items()
        if node_name in load_names
    }

    # Inject load data into echo ports
    for node, port in load_name_to_port_name_map.items():
        echo_network.get_node(node).ports[port].add_demand_profile_from_array(
            load_ts, expansion_periods=1
        )

    # Define optimiser with no objective functions
    scenario_settings = ScenarioSettings(
        interval_duration=30,
        number_of_intervals=6,
        number_of_expansion_intervals=1,
        discount_rate=0,
    )

    # Optimise
    optimise(
        scenario_settings=scenario_settings,
        engine_settings=engine_settings_from_environment(),
        graph=echo_network,
        objective_set=None,
    )


def test_manually_built_lvft_network_u_from_ejson_with_basic_flow_calc():
    """Construct LVFT network U by hand to compare to the ejson parsed network."""
    cp1 = ElectricalBus(name="cp_1")
    cp2 = ElectricalBus(name="cp_2")
    cp3 = ElectricalBus(name="cp_3")
    cp4 = ElectricalBus(name="cp_4")
    cp5 = ElectricalBus(name="cp_5")
    cp6 = ElectricalBus(name="cp_6")
    cp7 = ElectricalBus(name="cp_7")
    cp8 = ElectricalBus(name="cp_8")
    line1 = ElectricalLine(name="line_1")
    line2 = ElectricalLine(name="line_2")
    load1 = ElectricalLoad(name="load_1")
    load2 = ElectricalLoad(name="load_2")
    load3 = ElectricalLoad(name="load_3")
    load4 = ElectricalLoad(name="load_4")
    grid = ElectricalGrid(name="grid")
    tx = PowerTransformer(name="tx")
    line3 = ElectricalLine(name="line_3")
    line4 = ElectricalLine(name="line_4")
    line5 = ElectricalLine(name="line_5")
    line6 = ElectricalLine(name="line_6")

    nodes = [
        cp1,
        cp2,
        cp3,
        cp4,
        cp5,
        cp6,
        cp7,
        cp8,
        line1,
        line2,
        line3,
        line4,
        line5,
        line6,
        load1,
        load2,
        load3,
        load4,
        grid,
        tx,
    ]

    connections = [
        (grid, cp8),
        (tx, cp8),
        (tx, cp4),
        (cp4, line5),
        (line5, cp6),
        (cp6, line4),
        (line4, cp7),
        (cp7, load2),
        (cp4, line6),
        (line6, cp5),
        (cp5, load3),
        (cp4, line2),
        (line2, cp1),
        (cp1, line1),
        (line1, cp2),
        (cp2, load4),
        (cp1, line3),
        (line3, cp3),
        (cp3, load1),
    ]

    builder = network.MESNetworkBuilder()
    mes_network = builder.build_network(nodes=nodes, connections=connections)
    assert len(mes_network.nodes) == 20
    assert len(mes_network.connections) == 19

    # Convert to echo
    echo_network = mes_network.to_echo()

    # Add load timeseries data to loads
    load_ts = [1] * 6
    echo_network.get_node("load_1").ports[
        "load_1_to_cp_3_ac"
    ].add_demand_profile_from_array(
        load_ts,
        expansion_periods=1,
    )
    echo_network.get_node("load_2").ports[
        "load_2_to_cp_7_ac"
    ].add_demand_profile_from_array(
        load_ts,
        expansion_periods=1,
    )
    echo_network.get_node("load_3").ports[
        "load_3_to_cp_5_ac"
    ].add_demand_profile_from_array(
        load_ts,
        expansion_periods=1,
    )
    echo_network.get_node("load_4").ports[
        "load_4_to_cp_2_ac"
    ].add_demand_profile_from_array(
        load_ts,
        expansion_periods=1,
    )

    # Define optimiser with no objective functions
    scenario_settings = ScenarioSettings(
        interval_duration=30,
        number_of_intervals=6,
        number_of_expansion_intervals=1,
        discount_rate=0,
    )

    # Optimise
    optimise(
        scenario_settings=scenario_settings,
        engine_settings=engine_settings_from_environment(),
        graph=echo_network,
        objective_set=None,
    )


def test_solar_to_echo_with_defaults():
    """Check PV parses correctly to echo object"""

    # Define each asset
    pv = PV(name="pv", phases={Phase.A})
    inverter = Inverter(name="inverter", phases={Phase.A})
    grid = ElectricalGrid(name="grid", phases={Phase.A, Phase.B, Phase.C})
    nodes = [pv, inverter, grid]

    # Define connected assets
    connections = [
        (grid, inverter),
        (inverter, pv),
    ]

    # Instantiate a MESNetworkBuilder
    builder = network.MESNetworkBuilder()

    # Create the network with the grid, connection_point and house
    mes_network = builder.build_network(nodes=nodes, connections=connections)

    assert len(mes_network.nodes) == 3
    assert len(mes_network.connections) == 2

    # Check phases on nodes
    assert mes_network.get_node_name_to_node_mapping()["pv"].phases == {Phase.A}
    assert mes_network.get_node_name_to_node_mapping()["inverter"].phases == {Phase.A}
    assert mes_network.get_node_name_to_node_mapping()["grid"].phases == {
        Phase.A,
        Phase.B,
        Phase.C,
    }

    # Check phases on ports
    for node in mes_network.nodes:
        for port in node.ports:
            expected_phases = (
                {Phase.UNKNOWN} if port.commodity is Commodity.DC else {Phase.A}
            )
            assert port.phases == expected_phases

    # Convert to echo
    echo_network = mes_network.to_echo()

    # Inject data into solar
    echo_network.get_node("pv").ports[
        "pv_to_inverter_dc"
    ].add_generation_profile_from_array(
        [-5] * 6,
        expansion_periods=1,
    )

    # Define optimiser with no objective functions
    scenario_settings = ScenarioSettings(
        interval_duration=30,
        number_of_intervals=6,
        number_of_expansion_intervals=1,
        discount_rate=0,
    )

    # Optimise
    optimise(
        scenario_settings=scenario_settings,
        engine_settings=engine_settings_from_environment(),
        graph=echo_network,
        objective_set=None,
    )


def test_behind_the_meter_network_to_echo():
    # Define each asset
    battery = ElectricBattery(
        name="battery",
        phases={Phase.A},
        capacity=(200, Units.Ah),
        dod_limit=10,
        p_charge_max=(10, Units.W),
        p_discharge_max=(-10, Units.W),
    )

    inverter = Inverter(
        name="inverter",
        phases={Phase.A},
        p_ac_max=(10, Units.W),
        p_ac_min=(-10, Units.W),
        p_dc_max=(10, Units.W),
        p_dc_min=(-10, Units.W),
    )

    grid = ElectricalGrid(name="grid", phases={Phase.A, Phase.B, Phase.C})
    pv = PV(name="pv", phases={Phase.A})
    load = ElectricalLoad(name="load", phases={Phase.A})
    cp1 = ElectricalBus(name="cp1", phases={Phase.A})
    line = ElectricalLine(name="line", phases={Phase.A})
    cp2 = ElectricalBus(name="cp2", phases={Phase.A})

    nodes = [battery, inverter, grid, pv, load, cp1, line, cp2]

    # Define connected assets
    connections = [
        (grid, cp2),
        (cp2, line),
        (cp1, line),
        (cp1, inverter),
        (inverter, battery),
        (pv, inverter),
        (load, cp1),
    ]

    # Instantiate a MESNetworkBuilder
    builder = network.MESNetworkBuilder()

    # Create the network with the grid, connection_point and house
    mes_network = builder.build_network(nodes=nodes, connections=connections)

    assert len(mes_network.nodes) == 8
    assert len(mes_network.connections) == 7

    # Check phases on nodes
    assert mes_network.get_node_name_to_node_mapping()["battery"].phases == {Phase.A}
    assert mes_network.get_node_name_to_node_mapping()["inverter"].phases == {Phase.A}
    assert mes_network.get_node_name_to_node_mapping()["grid"].phases == {
        Phase.A,
        Phase.B,
        Phase.C,
    }

    # Check phases on ports
    for node in mes_network.nodes:
        for port in node.ports:
            expected_phases = (
                {Phase.UNKNOWN} if port.commodity is Commodity.DC else {Phase.A}
            )
            assert port.phases == expected_phases

    # Convert to echo
    echo_network = mes_network.to_echo()

    # Inject data into solar
    echo_network.get_node("pv").ports[
        "pv_to_inverter_dc"
    ].add_generation_profile_from_array(
        [-5] * 6,
        expansion_periods=1,
    )

    # Inject data into load
    echo_network.get_node("load").ports["load_to_cp1_ac"].add_demand_profile_from_array(
        [1, 2, 7, 9, 6, 1],
        expansion_periods=1,
    )

    # Add objective
    import_cost = ImportTariff(
        component=echo_network.get_node("cp1").ports["cp1_to_line_ac"],
        tariff_array=[1] * 6,
        expansion_periods=1,
    )

    # Define optimiser with no objective functions
    scenario_settings = ScenarioSettings(
        interval_duration=30,
        number_of_intervals=6,
        number_of_expansion_intervals=1,
        discount_rate=0,
    )

    # Optimise
    optimise(
        scenario_settings=scenario_settings,
        engine_settings=engine_settings_from_environment(),
        graph=echo_network,
        objective_set=ObjectiveSet(objective_list=[import_cost]),
    )


def test_ev_discharge_mapping_when_usage_is_not_set():
    mes_ev = EV(
        name="ev",
        phases={Phase.A},
        capacity=(200, Units.Ah),
        dod_limit=10,
        p_charge_max=(10, Units.W),
        p_discharge_max=(-10, Units.W),
        commodity=Commodity.AC,
        charge_mode=EVChargeMode.V2G,
    )
    echo_ev = map_ev(mes_ev)
    assert mes_ev.p_discharge_max[0] == -10
    assert mes_ev.p_usage_discharge_max is None
    assert echo_ev.discharging_power_limit == -10
    assert echo_ev.usage_power_limit == -10


def test_ev_discharge_mapping_when_usage_is_set():
    mes_ev = EV(
        name="ev",
        phases={Phase.A},
        capacity=(200, Units.Ah),
        dod_limit=10,
        p_charge_max=(10, Units.W),
        p_discharge_max=(-10, Units.W),
        p_usage_discharge_max=(-99, Units.W),
        commodity=Commodity.AC,
        charge_mode=EVChargeMode.V2G,
    )
    echo_ev = map_ev(mes_ev)
    # Check ev.p_discharge_max and p_usage_discharge_max are correct
    assert mes_ev.p_discharge_max[0] == -10
    assert mes_ev.p_usage_discharge_max[0] == -99
    assert echo_ev.discharging_power_limit == -10
    assert echo_ev.usage_power_limit == -99


def test_ac_ev_to_echo():
    """Test building an echo network including a dc charger for all charge modes"""
    for charge_mode in [
        EVChargeMode.V0G,
        EVChargeMode.V1G,
        EVChargeMode.V2G,
        EVChargeMode.DemandProfile,
    ]:
        # Define each asset
        ev = EV(
            name="ev",
            phases={Phase.A},
            capacity=(200, Units.Ah),
            dod_limit=10,
            p_charge_max=(10, Units.W),
            p_discharge_max=(-10, Units.W),
            commodity=Commodity.AC,
            charge_mode=charge_mode,
        )

        grid = ElectricalGrid(name="grid", phases={Phase.A, Phase.B, Phase.C})
        nodes = [ev, grid]

        # Define connected assets
        connections = [
            (grid, ev),
        ]

        # Instantiate a MESNetworkBuilder
        builder = network.MESNetworkBuilder()

        # Create the network with the grid, connection_point and house
        mes_network = builder.build_network(nodes=nodes, connections=connections)

        assert len(mes_network.nodes) == 2
        assert len(mes_network.connections) == 1

        # Check phases on nodes
        assert mes_network.get_node_name_to_node_mapping()["ev"].phases == {Phase.A}
        assert mes_network.get_node_name_to_node_mapping()["grid"].phases == {
            Phase.A,
            Phase.B,
            Phase.C,
        }

        # Check phases on ports
        for node in mes_network.nodes:
            for port in node.ports:
                expected_phases = (
                    {Phase.UNKNOWN} if port.commodity is Commodity.DC else {Phase.A}
                )
                assert port.phases == expected_phases

        # Convert to echo
        echo_network = mes_network.to_echo()

        # Check MES EV.charge_mode matches the echo EV type
        if charge_mode == EVChargeMode.V0G:
            assert isinstance(echo_network.get_node("ev"), EchoEVV0G)
        elif charge_mode == EVChargeMode.V1G:
            assert isinstance(echo_network.get_node("ev"), EchoEVV1G)
        elif charge_mode == EVChargeMode.V2G:
            assert isinstance(echo_network.get_node("ev"), EchoEVV2G)
        elif charge_mode == EVChargeMode.DemandProfile:
            assert isinstance(echo_network.get_node("ev"), EchoEVWithProfile)


def test_inherited_mes_assets():
    """Ensure the custom child class of MES Assets are still mapped to echo properly.

    This is useful for abstraction layers like Nueva.
    """

    class Solar(PV):
        pass

    solar = Solar(name="solar", phases={Phase.A})

    # Define each asset
    inverter = Inverter(name="inverter", phases={Phase.A})
    grid = ElectricalGrid(name="grid", phases={Phase.A, Phase.B, Phase.C})
    nodes = [solar, inverter, grid]

    # Define connected assets
    connections = [
        (grid, inverter),
        (inverter, solar),
    ]

    # Instantiate a MESNetworkBuilder
    builder = network.MESNetworkBuilder()

    # Create the network with the grid, connection_point and house
    mes_network = builder.build_network(nodes=nodes, connections=connections)

    # Check Solar object is in this network
    assert isinstance(mes_network.nodes[0], Solar)

    # Translate to echo
    echo_network = mes_network.to_echo()

    # Check if PV is in the echo network
    assert isinstance(echo_network.get_node("solar"), Node)


def test_ev_demand_profile_to_echo():
    ev = EV(name="ev", phases={Phase.A}, charge_mode=EVChargeMode.DemandProfile)
    grid = ElectricalGrid(name="grid", phases={Phase.A, Phase.B, Phase.C})

    # Instantiate a MESNetworkBuilder
    builder = network.MESNetworkBuilder()

    # Create the network with the grid, connection_point and house
    mes_network = builder.build_network(nodes=[ev, grid], connections=[(grid, ev)])

    # Check number of nodes and connection on the mes_network
    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 1

    # Check phases on nodes
    assert mes_network.get_node_name_to_node_mapping()["ev"].phases == {Phase.A}

    # Check echo ev type is correct
    echo_network = mes_network.to_echo()

    assert isinstance(echo_network.get_node("ev"), EchoEVWithProfile)

    echo_network.get_node("ev").set_stateful_attrs(demand=[1, 2, 3, 4])

    assert echo_network.get_node("ev").demand == [1, 2, 3, 4]

    # Add objective
    import_cost = ImportTariff(
        component=echo_network.get_node("ev").ports["ev_to_grid_ac"],
        tariff_array=[1, 1, 1, 1],
        expansion_periods=1,
    )

    # Define optimiser with no objective functions
    scenario_settings = ScenarioSettings(
        interval_duration=5,
        number_of_intervals=4,
        number_of_expansion_intervals=1,
        discount_rate=0,
    )

    # Optimise
    optimise(
        scenario_settings=scenario_settings,
        engine_settings=engine_settings_from_environment(),
        graph=echo_network,
        objective_set=ObjectiveSet(objective_list=[import_cost]),
        verbose=False,
    )


def test_behind_the_meter_network_with_v0g_ev_to_echo():
    # Define magic numbers
    interval_duration = 30

    # Define each asset
    inverter = Inverter(
        name="inverter",
        phases={Phase.A},
        p_ac_max=(10, Units.W),
        p_ac_min=(-10, Units.W),
        p_dc_max=(10, Units.W),
        p_dc_min=(-10, Units.W),
    )

    ev = EV(
        name="ev",
        phases={Phase.A},
        capacity=(100, Units.Ah),
        dod_limit=10,
        p_charge_max=(10, Units.W),
        p_discharge_max=(-10, Units.W),
        commodity=Commodity.AC,
        charge_mode=EVChargeMode.V0G,
    )

    grid = ElectricalGrid(name="grid", phases={Phase.A, Phase.B, Phase.C})
    pv = PV(name="pv", phases={Phase.A})
    load = ElectricalLoad(name="load", phases={Phase.A})
    cp1 = ElectricalBus(name="cp1", phases={Phase.A})
    line = ElectricalLine(name="line", phases={Phase.A})
    cp2 = ElectricalBus(name="cp2", phases={Phase.A})

    nodes = [inverter, grid, pv, load, cp1, line, cp2, ev]

    # Define connected assets
    connections = [
        (grid, cp2),
        (cp2, line),
        (cp1, line),
        (cp1, inverter),
        (pv, inverter),
        (load, cp1),
        (cp1, ev),
    ]

    # Instantiate a MESNetworkBuilder
    builder = network.MESNetworkBuilder()

    # Create the network with the grid, connection_point and house
    mes_network = builder.build_network(nodes=nodes, connections=connections)

    assert len(mes_network.nodes) == 8
    assert len(mes_network.connections) == 7

    # Check phases on nodes
    assert mes_network.get_node_name_to_node_mapping()["ev"].phases == {Phase.A}
    assert mes_network.get_node_name_to_node_mapping()["inverter"].phases == {Phase.A}
    assert mes_network.get_node_name_to_node_mapping()["grid"].phases == {
        Phase.A,
        Phase.B,
        Phase.C,
    }

    # Check phases on ports
    for node in mes_network.nodes:
        for port in node.ports:
            expected_phases = (
                {Phase.UNKNOWN} if port.commodity is Commodity.DC else {Phase.A}
            )
            assert port.phases == expected_phases

    # Available and usage combinations that work
    good_available_usages: List[Tuple[list, list]] = [
        ([1, 1, 1, 1, 1, 1], [0, 0, 0, 0, 0, 0]),
        ([0, 0, 0, 0, 0, 0], [1, 1, 1, 1, 1, 1]),
        ([0, 0, 0, 0, 0, 0], [0, 0, 0, 0, 0, 0]),
        ([1, 1, 0, 0, 1, 1], [0, 0, 1, 1, 0, 0]),
        ([1, 1, 0, 0, 1, 1], [0, 0, 10, 10, 0, 0]),
    ]

    # Set a time of day charging, tod_charging
    tod_charging = [1, 1, 1, 1, 0, 1]

    for available_usage in good_available_usages:
        # Convert to echo
        echo_network = mes_network.to_echo()

        # Assert the ev in this echo network is of type EVV0G
        assert isinstance(echo_network.get_node("ev"), EchoEVV0G)

        # Check that port type translation between MES and echo is working appropriately
        assert isinstance(
            echo_network.get_node("ev").ports["vehicle"], MobileElectricalStorage
        )
        assert isinstance(echo_network.get_node("ev").ports["usage"], ElectricalDemand)
        assert isinstance(
            echo_network.get_node("ev").ports["ev_to_cp1_ac"], ElectricalDemand
        )

        # Inject data into solar
        echo_network.get_node("pv").ports[
            "pv_to_inverter_dc"
        ].add_generation_profile_from_array(
            [-5] * 6,
            expansion_periods=1,
        )

        # Inject data into load
        echo_network.get_node("load").ports[
            "load_to_cp1_ac"
        ].add_demand_profile_from_array(
            [1, 2, 7, 9, 6, 1],
            expansion_periods=1,
        )

        # Add objective
        import_cost = ImportTariff(
            component=echo_network.get_node("cp1").ports["cp1_to_line_ac"],
            tariff_array=[1] * 6,
            expansion_periods=1,
        )

        # Define optimiser with no objective functions
        scenario_settings = ScenarioSettings(
            interval_duration=interval_duration,
            number_of_intervals=6,
            number_of_expansion_intervals=1,
            discount_rate=0,
        )

        # Inject stateful data into ev
        echo_network.get_node("ev").set_stateful_attrs(
            available=available_usage[0],
            usage=available_usage[1],
            tod_charging=tod_charging,
            initial_state_of_charge=50,
            interval_duration=interval_duration,
        )

        # Update the edge for injection stateful data into ev
        echo_network.delete_edge(("cp1", "ev"))
        echo_network.connect_ports_and_create_edge(
            echo_network.get_node("cp1").ports["cp1_to_ev_ac"],
            echo_network.get_node("ev").ports["ev_to_cp1_ac"],
        )

        # Optimise
        optimise(
            scenario_settings=scenario_settings,
            engine_settings=engine_settings_from_environment(),
            graph=echo_network,
            objective_set=ObjectiveSet(objective_list=[import_cost]),
            verbose=False,
        )


def test_behind_the_meter_network_with_v1g_ev_to_echo():
    # Define inputs

    # EV specific data
    ev_available = [1, 1, 1, 0, 0, 0, 1, 1, 1, 0, 0, 0]
    ev_usage = [0, 0, 0, 10, 10, 10, 0, 0, 0, 2, 2, 2]
    initial_state_of_charge = 20

    # Solar specific data
    solar_data = [-5] * 12

    # Load specific data
    load_data = [2, 4, 6, 8, 10, 12, 12, 10, 8, 6, 4, 2]

    # Tariff specific data
    tariff_data = [50, 50, 50, 20, 20, 20, 10, 10, 10, 100, 100, 100]

    # Other data
    number_of_intervals = len(ev_available)
    expansion_periods = 1
    interval_duration = 30

    assert (
        len(ev_available)
        == len(ev_usage)
        == len(solar_data)
        == len(load_data)
        == len(tariff_data)
    )

    # Define each asset
    inverter = Inverter(
        name="inverter",
        phases={Phase.A},
        p_ac_max=(10, Units.W),
        p_ac_min=(-10, Units.W),
        p_dc_max=(10, Units.W),
        p_dc_min=(-10, Units.W),
    )

    ev = EV(
        name="ev",
        phases={Phase.A},
        capacity=(100, Units.Ah),
        dod_limit=10,
        p_charge_max=(10, Units.W),
        p_discharge_max=(-10, Units.W),
        commodity=Commodity.AC,
        charge_mode=EVChargeMode.V1G,
    )

    grid = ElectricalGrid(name="grid", phases={Phase.A, Phase.B, Phase.C})
    pv = PV(name="pv", phases={Phase.A})
    load = ElectricalLoad(name="load", phases={Phase.A})
    cp1 = ElectricalBus(name="cp1", phases={Phase.A})
    line = ElectricalLine(name="line", phases={Phase.A})
    cp2 = ElectricalBus(name="cp2", phases={Phase.A})

    nodes = [inverter, grid, pv, load, cp1, line, cp2, ev]

    # Define connected assets
    connections = [
        (grid, cp2),
        (cp2, line),
        (cp1, line),
        (cp1, inverter),
        (pv, inverter),
        (load, cp1),
        (cp1, ev),
    ]

    # Instantiate a MESNetworkBuilder
    builder = network.MESNetworkBuilder()

    # Create the network with the grid, connection_point and house
    mes_network = builder.build_network(nodes=nodes, connections=connections)

    assert len(mes_network.nodes) == 8
    assert len(mes_network.connections) == 7

    # Check phases on nodes
    assert mes_network.get_node_name_to_node_mapping()["ev"].phases == {Phase.A}
    assert mes_network.get_node_name_to_node_mapping()["inverter"].phases == {Phase.A}
    assert mes_network.get_node_name_to_node_mapping()["grid"].phases == {
        Phase.A,
        Phase.B,
        Phase.C,
    }

    # Check phases on ports
    for node in mes_network.nodes:
        for port in node.ports:
            expected_phases = (
                {Phase.UNKNOWN} if port.commodity is Commodity.DC else {Phase.A}
            )
            assert port.phases == expected_phases

    # Convert to echo
    echo_network = mes_network.to_echo()

    # Check that the EV in the echo network is of type EVV1G
    assert isinstance(echo_network.get_node("ev"), EchoEVV1G)

    # Inject data into solar
    echo_network.get_node("pv").ports[
        "pv_to_inverter_dc"
    ].add_generation_profile_from_array(
        solar_data,
        expansion_periods=expansion_periods,
    )

    # Inject data into load
    echo_network.get_node("load").ports["load_to_cp1_ac"].add_demand_profile_from_array(
        load_data,
        expansion_periods=expansion_periods,
    )

    # Add objective
    import_cost = ImportTariff(
        component=echo_network.get_node("cp1").ports["cp1_to_line_ac"],
        tariff_array=tariff_data,
        expansion_periods=expansion_periods,
    )

    # Define optimiser with no objective functions
    scenario_settings = ScenarioSettings(
        interval_duration=interval_duration,
        number_of_intervals=number_of_intervals,
        number_of_expansion_intervals=expansion_periods,
        discount_rate=0,
    )

    # Inject stateful data into ev
    echo_network.get_node("ev").set_stateful_attrs(
        available=ev_available,
        usage=ev_usage,
        initial_state_of_charge=initial_state_of_charge,
        interval_duration=interval_duration,
    )

    # Update the edge for injection stateful data into ev
    echo_network.delete_edge(("cp1", "ev"))
    echo_network.connect_ports_and_create_edge(
        echo_network.get_node("cp1").ports["cp1_to_ev_ac"],
        echo_network.get_node("ev").ports["ev_to_cp1_ac"],
    )

    # Optimise
    optimise_results = optimise(
        scenario_settings=scenario_settings,
        engine_settings=engine_settings_from_environment(),
        graph=echo_network,
        objective_set=ObjectiveSet(objective_list=[import_cost]),
        verbose=False,
    )

    soc = optimise_results.values(
        optimise_results.graph.get_node("ev").ports["vehicle"].soc_value, 0
    )

    expected_soc_1 = np.array([24.5, 25, 25, 20, 15, 10, 13, 13, 13, 12, 11, 10])
    expected_soc_2 = np.array([21.5, 22, 25, 20, 15, 10, 10, 10, 13, 12, 11, 10])
    expected_soc_3 = np.array([21.5, 22, 26.5, 20, 15, 10, 10, 10, 13, 12, 11, 10])

    assert (
        (np.allclose(soc, expected_soc_1, rtol=10**-5))
        or (np.allclose(soc, expected_soc_2, rtol=10**-5))
        or (np.allclose(soc, expected_soc_3, rtol=10**-5))
    )


def test_behind_the_meter_network_with_v2g_ev_to_echo():
    # Define inputs

    # EV specific data
    ev_available = [1, 1, 1, 0, 0, 0, 1, 1, 1, 0, 0, 0]
    ev_usage = [0, 0, 0, 10, 10, 10, 0, 0, 0, 2, 2, 2]
    initial_state_of_charge = 20

    # Solar specific data
    solar_data = [-2] * 12

    # Load specific data
    load_data = [2, 4, 6, 8, 10, 12, 12, 10, 18, 6, 4, 2]

    # Tariff specific data
    tariff_data = [50, 50, 50, 20, 20, 20, 10, 100, 110, 120, 130, 140]

    # Other data
    number_of_intervals = len(ev_available)
    expansion_periods = 1
    interval_duration = 60

    # Make sure all the input arrays are of the same length
    assert (
        len(ev_available)
        == len(ev_usage)
        == len(solar_data)
        == len(load_data)
        == len(tariff_data)
    )

    # Define each asset
    inverter = Inverter(
        name="inverter",
        phases={Phase.A},
        p_ac_max=(10, Units.W),
        p_ac_min=(-10, Units.W),
        p_dc_max=(10, Units.W),
        p_dc_min=(-10, Units.W),
    )

    ev = EV(
        name="ev",
        phases={Phase.A},
        capacity=(100, Units.Ah),
        dod_limit=10,
        p_charge_max=(10, Units.W),
        p_discharge_max=(-10, Units.W),
        commodity=Commodity.AC,
        charge_mode=EVChargeMode.V2G,
    )

    grid = ElectricalGrid(name="grid", phases={Phase.A, Phase.B, Phase.C})
    pv = PV(name="pv", phases={Phase.A})
    load = ElectricalLoad(name="load", phases={Phase.A})
    cp1 = ElectricalBus(name="cp1", phases={Phase.A})
    line = ElectricalLine(name="line", phases={Phase.A})
    cp2 = ElectricalBus(name="cp2", phases={Phase.A})

    nodes = [inverter, grid, pv, load, cp1, line, cp2, ev]

    # Define connected assets
    connections = [
        (grid, cp2),
        (cp2, line),
        (cp1, line),
        (cp1, inverter),
        (pv, inverter),
        (load, cp1),
        (cp1, ev),
    ]

    # Instantiate a MESNetworkBuilder
    builder = network.MESNetworkBuilder()

    # Create the network with the grid, connection_point and house
    mes_network = builder.build_network(nodes=nodes, connections=connections)

    assert len(mes_network.nodes) == 8
    assert len(mes_network.connections) == 7

    # Check phases on nodes
    assert mes_network.get_node_name_to_node_mapping()["ev"].phases == {Phase.A}
    assert mes_network.get_node_name_to_node_mapping()["inverter"].phases == {Phase.A}
    assert mes_network.get_node_name_to_node_mapping()["grid"].phases == {
        Phase.A,
        Phase.B,
        Phase.C,
    }

    # Check phases on ports
    for node in mes_network.nodes:
        for port in node.ports:
            expected_phases = (
                {Phase.UNKNOWN} if port.commodity is Commodity.DC else {Phase.A}
            )
            assert port.phases == expected_phases

    # Convert to echo
    echo_network = mes_network.to_echo()

    # Check that the EV in the echo network is of type EVV2G
    assert isinstance(echo_network.get_node("ev"), EchoEVV2G)

    # Inject data into solar
    echo_network.get_node("pv").ports[
        "pv_to_inverter_dc"
    ].add_generation_profile_from_array(
        solar_data,
        expansion_periods=expansion_periods,
    )

    # Inject data into load
    echo_network.get_node("load").ports["load_to_cp1_ac"].add_demand_profile_from_array(
        load_data,
        expansion_periods=expansion_periods,
    )

    # Add objective
    import_cost = ImportTariff(
        component=echo_network.get_node("cp1").ports["cp1_to_line_ac"],
        tariff_array=tariff_data,
        expansion_periods=expansion_periods,
    )

    # assign a throughput cost to the ev's battery
    throughput_cost = ThroughputCost(
        component=echo_network.get_node("ev").ports["ev_to_cp1_ac"], rate=0.000001
    )

    # Define optimiser with no objective functions
    scenario_settings = ScenarioSettings(
        interval_duration=interval_duration,
        number_of_intervals=number_of_intervals,
        number_of_expansion_intervals=expansion_periods,
        discount_rate=0,
    )

    # Inject stateful data into ev
    echo_network.get_node("ev").set_stateful_attrs(
        available=ev_available,
        usage=ev_usage,
        initial_state_of_charge=initial_state_of_charge,
        interval_duration=interval_duration,
    )

    # Update the edge for injection stateful data into ev
    echo_network.delete_edge(("cp1", "ev"))
    echo_network.connect_ports_and_create_edge(
        echo_network.get_node("cp1").ports["cp1_to_ev_ac"],
        echo_network.get_node("ev").ports["ev_to_cp1_ac"],
    )

    # Optimise
    optimise_results = optimise(
        scenario_settings=scenario_settings,
        engine_settings=engine_settings_from_environment(),
        graph=echo_network,
        objective_set=ObjectiveSet(objective_list=[import_cost, throughput_cost]),
        verbose=False,
    )

    soc = optimise_results.values(
        optimise_results.graph.get_node("ev").ports["vehicle"].soc_value, 0
    )
    expected_soc_1 = np.array(
        [30.0, 40.0, 50.0, 40.0, 30.0, 20.0, 30.0, 26.0, 16.0, 14.0, 12.0, 10.0]
    )
    expected_soc_2 = np.array(
        [30.0, 40.0, 50.0, 40.0, 30.0, 20.0, 20.0, 20.0, 16.0, 14.0, 12.0, 10.0]
    )

    assert (np.allclose(soc, expected_soc_1, rtol=10**-5)) or (
        np.allclose(soc, expected_soc_2, rtol=10**-5)
    )


def test_electrical_source_to_echo():
    electrical_source = ElectricalSource(
        ports=[ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Export)],
    )
    echo_electrical_source = map_electrical_source(electrical_source)

    assert all(
        [_p.name in echo_electrical_source.ports for _p in electrical_source.ports]
    )
    assert [_p.uid for _p in electrical_source.ports] == [
        _p.uid for _p in echo_electrical_source.ports.values()
    ]
    assert all(
        [
            isinstance(_p, ElectricalGeneration)
            for _p in echo_electrical_source.ports.values()
        ]
    )
    assert isinstance(echo_electrical_source, Node)


def test_multi_commodity_bus_to_echo():
    multi_bus = MultiCommodityBus(
        ports=[
            GasPort(),
            GasPort(),
            ElectricalPort(phases={Phase.A}),
            ElectricalPort(phases={Phase.A}),
        ]
    )
    echo_multi_node = map_multicommodity_bus(multi_bus)
    assert all([_p.name in echo_multi_node.ports for _p in multi_bus.ports])
    assert [p.uid for p in multi_bus.ports] == [
        p.uid for p in echo_multi_node.ports.values()
    ]


def test_partitioned_multi_commodity_bus_to_echo():
    partitioned_multi_bus = PartitionedMultiCommodityBus(
        partitions={
            "partition_1": {Commodity.Thermal, Commodity.Gas},
            "partition_2": {Commodity.AC, Commodity.Carbon},
        }
    )
    echo_partitioned_multi_node = map_partitioned_multicommodity_bus(
        partitioned_multi_bus
    )

    assert (
        partitioned_multi_bus.partitions.keys()
        == echo_partitioned_multi_node.partitions.keys()
    )
    assert [p.uid for p in partitioned_multi_bus.ports] == [
        p.uid for p in echo_partitioned_multi_node.ports.values()
    ]
    assert isinstance(
        echo_partitioned_multi_node, EchoPartitionedMultiCommodityTellegenNode
    )
    for _p in partitioned_multi_bus.ports:
        """Assert each mes port is mapped into correct partition"""
        _partition = _p.partition
        _echo_port = echo_partitioned_multi_node.ports[_p.name]
        assert _echo_port in echo_partitioned_multi_node.partitions[_partition]


def test_simple_chiller_to_echo():
    mes_chiller = SimpleChiller(
        nominal_coefficient_of_performance=2, max_cooling_capacity=(10, Units.WT)
    )
    mes_electrical_port = [p for p in mes_chiller.ports if p.commodity == Commodity.AC][
        0
    ]
    mes_thermal_port = [
        p for p in mes_chiller.ports if p.commodity == Commodity.Thermal
    ][0]
    echo_chiller = map_simple_chiller(mes_chiller)
    assert echo_chiller.max_cooling_capacity == mes_chiller.max_cooling_capacity[0]
    assert (
        echo_chiller.cooling_cop_constant
        == mes_chiller.nominal_coefficient_of_performance
    )
    assert echo_chiller.ports[mes_electrical_port.name].uid == mes_electrical_port.uid
    assert echo_chiller.ports[mes_thermal_port.name].uid == mes_thermal_port.uid


def test_simple_chiller_no_attr_to_echo():
    mes_chiller = SimpleChiller()
    mes_electrical_port = [p for p in mes_chiller.ports if p.commodity == Commodity.AC][
        0
    ]
    mes_thermal_port = [
        p for p in mes_chiller.ports if p.commodity == Commodity.Thermal
    ][0]
    echo_chiller = map_simple_chiller(mes_chiller)
    assert echo_chiller.max_cooling_capacity is None
    assert echo_chiller.cooling_cop_constant == 1
    assert echo_chiller.ports[mes_electrical_port.name].uid == mes_electrical_port.uid
    assert echo_chiller.ports[mes_thermal_port.name].uid == mes_thermal_port.uid


def test_simple_heatpump_to_echo():
    mes_hp = SimpleHeatPump(
        nominal_coefficient_of_performance_heating=2,
        nominal_coefficient_of_performance_cooling=3,
        max_heating_capacity=(15, Units.WT),
        max_cooling_capacity=(10, Units.WT),
    )
    mes_electrical_port = [p for p in mes_hp.ports if p.commodity == Commodity.AC][0]
    mes_thermal_port = [p for p in mes_hp.ports if p.commodity == Commodity.Thermal][0]
    echo_heatpump = map_simple_heatpump(mes_hp)
    assert echo_heatpump.max_cooling_capacity == mes_hp.max_cooling_capacity[0]
    assert echo_heatpump.max_heating_capacity == mes_hp.max_heating_capacity[0]
    assert (
        echo_heatpump.cooling_cop_constant
        == mes_hp.nominal_coefficient_of_performance_cooling
    )
    assert (
        echo_heatpump.heating_cop_constant
        == mes_hp.nominal_coefficient_of_performance_heating
    )
    assert echo_heatpump.ports[mes_electrical_port.name].uid == mes_electrical_port.uid
    assert echo_heatpump.ports[mes_thermal_port.name].uid == mes_thermal_port.uid


def test_simple_thermal_storage_to_echo_one_port():
    mes_storage = SimpleThermalStorage(
        max_operating_temperature=(100, Units.C),
        min_operating_temperature=(10, Units.C),
        storage_mass=(150, Units.KG),
        insulation_transmittance=(0.5, Units.WpM2K),
        surface_area=(25, Units.M2),
        specific_heat_capacity=(4000, Units.JpKGK),
    )
    echo_thermal_storage = map_simple_thermal_storage(mes_storage)
    assert echo_thermal_storage.max_temp == mes_storage.max_operating_temperature[0]
    assert echo_thermal_storage.min_temp == mes_storage.min_operating_temperature[0]
    assert echo_thermal_storage.storage_mass == mes_storage.storage_mass[0]
    assert echo_thermal_storage.specific_heat == mes_storage.specific_heat_capacity[0]
    assert (
        echo_thermal_storage.ins_transmittance
        == mes_storage.insulation_transmittance[0]
    )
    assert echo_thermal_storage.surface_area == mes_storage.surface_area[0]
    assert len(echo_thermal_storage.ports) == len(mes_storage.ports) == 1
    mes_port = mes_storage.ports[0]
    assert echo_thermal_storage.ports[mes_port.name].uid == mes_port.uid
    assert echo_thermal_storage.ports[mes_port.name].port_name == mes_port.name


def test_simple_thermal_storage_to_echo_two_ports():
    mes_storage = SimpleThermalStorage(
        max_operating_temperature=(100, Units.C),
        min_operating_temperature=(10, Units.C),
        storage_mass=(150, Units.KG),
        specific_heat_capacity=(4000, Units.JpKGK),
        separate_in_out_ports=True,
    )
    echo_thermal_storage = map_simple_thermal_storage(mes_storage)
    assert echo_thermal_storage.ins_transmittance == 0
    assert echo_thermal_storage.surface_area == 0
    assert len(echo_thermal_storage.ports) == len(mes_storage.ports) == 2
    mes_input_port = [
        p for p in mes_storage.ports if p.flow_direction == PortFlow.Import
    ][0]
    mes_output_port = [
        p for p in mes_storage.ports if p.flow_direction == PortFlow.Export
    ][0]
    assert echo_thermal_storage.ports[mes_input_port.name].uid == mes_input_port.uid
    assert echo_thermal_storage.ports[mes_output_port.name].uid == mes_output_port.uid


def test_simple_thermal_storage_to_echo_attribute_error():
    """Can not map MES SimpleThermalStorage to echo ThermalStorage without attributes required by echo class.

    Required attributes are max_operating_temperature, min_operating_temperature, storage_mass, specific_heat_capacity.
    """
    storage = SimpleThermalStorage()
    with pytest.raises(ValueError):
        map_simple_thermal_storage(storage)


def test_parameterised_chiller_to_echo_two_ports():
    mes_chiller = ParameterisedChiller(
        nominal_coefficient_of_performance=2.5,
        max_cooling_capacity=(15, Units.WT),
        partial_load_cop={0: 0, 0.5: 1, 1: 0.9},
        temperature_dependent_cop={-10: 1, 10: 0.9, 50: 0.2},
    )
    echo_chiller = map_parameterised_chiller(mes_chiller)
    assert echo_chiller.nominal_cop == mes_chiller.nominal_coefficient_of_performance
    assert echo_chiller.max_cooling_capacity == mes_chiller.max_cooling_capacity[0]
    assert echo_chiller.partial_load_cop == mes_chiller.partial_load_cop
    assert (
        echo_chiller.temperature_dependent_cop == mes_chiller.temperature_dependent_cop
    )
    assert (
        echo_chiller.heat_rejection_coefficient
        == mes_chiller.heat_rejection_coefficient
    )
    assert echo_chiller.heat_rejection_port == mes_chiller.add_heat_rejection_port
    assert len(echo_chiller.ports) == len(mes_chiller.ports) == 2
    mes_electrical_port = [p for p in mes_chiller.ports if p.commodity == Commodity.AC][
        0
    ]
    mes_thermal_port = [
        p for p in mes_chiller.ports if p.commodity == Commodity.Thermal
    ][0]
    assert echo_chiller.ports[mes_electrical_port.name].uid == mes_electrical_port.uid
    assert echo_chiller.ports[mes_thermal_port.name].uid == mes_thermal_port.uid


def test_parameterised_chiller_to_echo_three_ports():
    mes_chiller = ParameterisedChiller(
        nominal_coefficient_of_performance=2.5,
        max_cooling_capacity=(15, Units.WT),
        partial_load_cop={0: 0, 0.5: 1, 1: 0.9},
        temperature_dependent_cop={-10: 1, 10: 0.9, 50: 0.2},
        add_heat_rejection_port=True,
        heat_rejection_coefficient=1,
    )
    echo_chiller = map_parameterised_chiller(mes_chiller)
    assert len(echo_chiller.ports) == len(mes_chiller.ports) == 3
    mes_electrical_port = [p for p in mes_chiller.ports if p.commodity == Commodity.AC][
        0
    ]
    mes_thermal_ports = [
        p for p in mes_chiller.ports if p.commodity == Commodity.Thermal
    ]
    assert len(mes_thermal_ports) == 2
    assert echo_chiller.ports[mes_electrical_port.name].uid == mes_electrical_port.uid
    for port in mes_thermal_ports:
        assert echo_chiller.ports[port.name].uid == port.uid


def test_parameterised_chiller_to_echo_attribute_error():
    """Can not map MES ParameterisedChiller to echo ParameterisedChiller without attributes required by echo class.

    Required attributes are nominal_coefficient_of_performance, max_cooling_capacity
    """
    mes_chiller = ParameterisedChiller()
    with pytest.raises(ValueError):
        map_parameterised_chiller(mes_chiller)


def test_parameterised_heatpump_to_echo_two_ports():
    mes_heatpump = ParameterisedHeatPump(
        nominal_coefficient_of_performance_heating=2.5,
        nominal_coefficient_of_performance_cooling=1.5,
        max_heating_capacity=(10, Units.WT),
        max_cooling_capacity=(15, Units.WT),
        partial_load_cop_heating={0: 0, 0.5: 1, 1: 0.9},
        partial_load_cop_cooling={0: 0, 0.5: 1},
        temperature_dependent_cop_heating={-10: 1, 10: 0.9, 50: 0.2},
        temperature_dependent_cop_cooling={-10: 1, 10: 0.9},
    )
    echo_heatpump = map_parameterised_heatpump(mes_heatpump)
    assert (
        echo_heatpump.nominal_heating_cop
        == mes_heatpump.nominal_coefficient_of_performance_heating
    )
    assert (
        echo_heatpump.nominal_cooling_cop
        == mes_heatpump.nominal_coefficient_of_performance_cooling
    )
    assert echo_heatpump.max_heating_capacity == mes_heatpump.max_heating_capacity[0]
    assert echo_heatpump.max_cooling_capacity == mes_heatpump.max_cooling_capacity[0]
    assert (
        echo_heatpump.partial_load_cop_heating == mes_heatpump.partial_load_cop_heating
    )
    assert (
        echo_heatpump.partial_load_cop_cooling == mes_heatpump.partial_load_cop_cooling
    )
    assert (
        echo_heatpump.temperature_dependent_cop_heating
        == mes_heatpump.temperature_dependent_cop_heating
    )
    assert (
        echo_heatpump.temperature_dependent_cop_cooling
        == mes_heatpump.temperature_dependent_cop_cooling
    )
    assert (
        echo_heatpump.heat_intake_rejection_coefficient
        == mes_heatpump.heat_intake_rejection_coefficient
    )
    assert (
        echo_heatpump.heat_intake_rejection_port
        == mes_heatpump.add_heat_intake_rejection_port
    )
    assert len(echo_heatpump.ports) == len(mes_heatpump.ports) == 2
    mes_electrical_port = [
        p for p in mes_heatpump.ports if p.commodity == Commodity.AC
    ][0]
    mes_thermal_port = [
        p for p in mes_heatpump.ports if p.commodity == Commodity.Thermal
    ][0]
    assert echo_heatpump.ports[mes_electrical_port.name].uid == mes_electrical_port.uid
    assert echo_heatpump.ports[mes_thermal_port.name].uid == mes_thermal_port.uid


def test_parameterised_heatpump_to_echo_three_ports():
    mes_heatpump = ParameterisedHeatPump(
        nominal_coefficient_of_performance_heating=2.5,
        nominal_coefficient_of_performance_cooling=1.5,
        max_heating_capacity=(10, Units.WT),
        max_cooling_capacity=(15, Units.WT),
        partial_load_cop_heating={0: 0, 0.5: 1, 1: 0.9},
        partial_load_cop_cooling={0: 0, 0.5: 1, 1: 0.9},
        temperature_dependent_cop_heating={-10: 1, 10: 0.9, 50: 0.2},
        temperature_dependent_cop_cooling={-10: 1, 10: 0.9, 50: 0.2},
        add_heat_intake_rejection_port=True,
        heat_intake_rejection_coefficient=1,
    )
    echo_heatpump = map_parameterised_heatpump(mes_heatpump)
    assert len(echo_heatpump.ports) == len(echo_heatpump.ports) == 3
    mes_electrical_port = [
        p for p in mes_heatpump.ports if p.commodity == Commodity.AC
    ][0]
    mes_thermal_ports = [
        p for p in mes_heatpump.ports if p.commodity == Commodity.Thermal
    ]
    assert len(mes_thermal_ports) == 2
    assert echo_heatpump.ports[mes_electrical_port.name].uid == mes_electrical_port.uid
    for _port in mes_thermal_ports:
        assert echo_heatpump.ports[_port.name].uid == _port.uid


def test_parameterised_heatpump_to_echo_attribute_error():
    """Can not map MES ParameterisedHeatPump to echo ParameterisedHeatPump without attributes required by echo class.

    Required attributes are nominal_coefficient_of_performance_heating, nominal_coefficient_of_performance_cooling,
    max_cooling_capacity, max_heating_capacity
    """
    mes_heatpump = ParameterisedHeatPump()
    with pytest.raises(ValueError):
        map_parameterised_heatpump(mes_heatpump)


def test_simple_heatpump_no_attr_to_echo():
    mes_hp = SimpleHeatPump()
    mes_electrical_port = [p for p in mes_hp.ports if p.commodity == Commodity.AC][0]
    mes_thermal_port = [p for p in mes_hp.ports if p.commodity == Commodity.Thermal][0]
    echo_heatpump = map_simple_heatpump(mes_hp)
    assert echo_heatpump.max_cooling_capacity is None
    assert echo_heatpump.max_heating_capacity is None
    assert echo_heatpump.cooling_cop_constant == 1
    assert echo_heatpump.heating_cop_constant == 1
    assert echo_heatpump.ports[mes_electrical_port.name].uid == mes_electrical_port.uid
    assert echo_heatpump.ports[mes_thermal_port.name].uid == mes_thermal_port.uid


def test_thermal_bus_no_attr_to_echo():
    mes_thermal_bus = ThermalBus()
    mes_thermal_ports = [
        p for p in mes_thermal_bus.ports if p.commodity == Commodity.Thermal
    ]
    echo_tellegen = map_thermal_bus(mes_thermal_bus)
    for port in mes_thermal_ports:
        assert echo_tellegen.ports[port.name].uid == port.uid


def test_heating_demand_no_attr_to_echo():
    mes_heating_demand = HeatingDemand()
    echo_heating_demand = map_heating_demand(mes_heating_demand)
    mes_port = mes_heating_demand.ports[0]
    assert echo_heating_demand.ports[mes_port.name].uid == mes_port.uid
    assert echo_heating_demand.ports[mes_port.name].units == EchoUnits.KWT
    assert echo_heating_demand.ports[mes_port.name].flows == Flows.Import
    assert len(echo_heating_demand.ports) == 1


def test_heating_source_no_attr_to_echo():
    mes_heating_source = HeatingSource()
    echo_heating_source = map_heating_source(mes_heating_source)
    mes_port = mes_heating_source.ports[0]
    assert echo_heating_source.ports[mes_port.name].uid == mes_port.uid
    assert echo_heating_source.ports[mes_port.name].units == EchoUnits.KWT
    assert echo_heating_source.ports[mes_port.name].flows == Flows.Export
    assert len(echo_heating_source.ports) == 1


def test_heat_aggregation_node_to_echo():
    mes_heat_aggregation = HeatAggregationNode()
    echo_aggregation = map_heat_aggregation_node(mes_heat_aggregation)
    assert isinstance(echo_aggregation, EchoAggregationNode)
    for mes_port in mes_heat_aggregation.ports:
        assert echo_aggregation.ports[mes_port.name].uid == mes_port.uid
        assert echo_aggregation.ports[mes_port.name].units == EchoUnits.KWT
        assert echo_aggregation.ports[mes_port.name].flows == Flows.Import


def test_gas_boiler_to_echo():
    mes_boiler = SimpleGasBoiler(
        coefficient_of_performance=0.85,
        start_up_coefficient_of_performance=0.7,
        min_input=(100, Units.JPS),
        max_input=(2000, Units.JPS),
    )
    echo_boiler = map_gas_boiler(mes_boiler)
    assert isinstance(echo_boiler, EchoGasBoiler)
    assert echo_boiler.cop == mes_boiler.coefficient_of_performance
    assert echo_boiler.startup_cop == mes_boiler.start_up_coefficient_of_performance
    for mes_port in mes_boiler.ports:
        assert echo_boiler.ports[mes_port.name].uid == mes_port.uid
        if mes_port.commodity == Commodity.Gas:
            assert (
                echo_boiler.ports[mes_port.name].lower_bound == mes_boiler.min_input[0]
            )
            assert (
                echo_boiler.ports[mes_port.name].upper_bound == mes_boiler.max_input[0]
            )
            assert echo_boiler.ports[mes_port.name].units == EchoUnits.JPS
            assert echo_boiler.ports[mes_port.name].flows == Flows.Import
        elif mes_port.commodity == Commodity.Thermal:
            assert echo_boiler.ports[mes_port.name].units == EchoUnits.KWT
            assert echo_boiler.ports[mes_port.name].flows == Flows.Export


def test_gas_boiler_to_echo_default_cop():
    mes_boiler = SimpleGasBoiler(
        min_input=(100, Units.JPS),
        max_input=(2000, Units.JPS),
    )
    echo_boiler = map_gas_boiler(mes_boiler)
    assert isinstance(echo_boiler, EchoGasBoiler)
    assert echo_boiler.cop == 1
    assert echo_boiler.startup_cop == 1
    for mes_port in mes_boiler.ports:
        assert echo_boiler.ports[mes_port.name].uid == mes_port.uid
        if mes_port.commodity == Commodity.Gas:
            assert (
                echo_boiler.ports[mes_port.name].lower_bound == mes_boiler.min_input[0]
            )
            assert (
                echo_boiler.ports[mes_port.name].upper_bound == mes_boiler.max_input[0]
            )
            assert echo_boiler.ports[mes_port.name].units == EchoUnits.JPS
            assert echo_boiler.ports[mes_port.name].flows == Flows.Import
        elif mes_port.commodity == Commodity.Thermal:
            assert echo_boiler.ports[mes_port.name].units == EchoUnits.KWT
            assert echo_boiler.ports[mes_port.name].flows == Flows.Export


def test_gas_boiler_to_echo_attribute_error():
    mes_boiler = SimpleGasBoiler()
    with pytest.raises(ValueError):
        map_gas_boiler(mes_boiler)


def test_gas_grid_to_echo():
    mes_gas_grid = GasGrid()
    echo_gas_grid = map_gas_grid(mes_gas_grid)
    mes_port = mes_gas_grid.ports[0]
    assert isinstance(echo_gas_grid.ports[mes_port.name], EchoFlexPort)
    assert echo_gas_grid.ports[mes_port.name].uid == mes_port.uid
    assert echo_gas_grid.ports[mes_port.name].units == EchoUnits.JPS
    assert echo_gas_grid.ports[mes_port.name].flows == Flows.Both
    assert len(echo_gas_grid.ports) == 1


def test_gas_source_to_echo():
    mes_gas_source = GasSource()
    echo_gas_source = map_gas_source(mes_gas_source)
    mes_port = mes_gas_source.ports[0]
    assert isinstance(echo_gas_source.ports[mes_port.name], EchoFixedPort)
    assert echo_gas_source.ports[mes_port.name].uid == mes_port.uid
    assert echo_gas_source.ports[mes_port.name].units == EchoUnits.JPS
    assert echo_gas_source.ports[mes_port.name].flows == Flows.Export
    assert len(echo_gas_source.ports) == 1


def test_gas_load_to_echo():
    mes_gas_load = GasLoad()
    echo_gas_load = map_gas_load(mes_gas_load)
    mes_port = mes_gas_load.ports[0]
    assert isinstance(echo_gas_load.ports[mes_port.name], EchoFixedPort)
    assert echo_gas_load.ports[mes_port.name].uid == mes_port.uid
    assert echo_gas_load.ports[mes_port.name].units == EchoUnits.JPS
    assert echo_gas_load.ports[mes_port.name].flows == Flows.Import
    assert len(echo_gas_load.ports) == 1


def test_thermal_threeway_valve_to_echo():
    mes_thermal_valve = ThermalThreeWayValve(name="thermal_valve")
    echo_thermal_valve = map_thermal_threeway_valve(mes_thermal_valve)
    assert isinstance(echo_thermal_valve, EchoThreeWayValveNode)
    assert echo_thermal_valve.node_name == mes_thermal_valve.name
    assert echo_thermal_valve.units == EchoUnits.KWT
    for port in mes_thermal_valve.ports:
        assert echo_thermal_valve.ports[port.name].uid == port.uid


def test_inverter_has_only_one_ac_port():
    ports = [
        ElectricalPort(commodity=Commodity.AC),
        ElectricalPort(commodity=Commodity.AC),
        ElectricalPort(commodity=Commodity.DC),
    ]
    mes_inverter = Inverter(ports=ports)

    with pytest.raises(ValueError):
        map_inverter(mes_inverter)


def test_battery_has_only_one_port():
    ports = [
        ElectricalPort(commodity=Commodity.DC),
        ElectricalPort(commodity=Commodity.DC),
    ]
    mes_battery = ElectricBattery(ports=ports)

    with pytest.raises(ValueError):
        map_electric_battery(mes_battery)


def test_simple_thermal_storage_raises_value_error_with_invalid_number_of_ports():
    """Simple thermal storage requires exactly two ports if separate_in_out_ports=True, one port if False."""
    # Ensure ValueError is raised when SimpleThermalStorage is built with one port and separate_in_out_ports=True
    ports = [
        ElectricalPort(commodity=Commodity.AC),
    ]

    mes_simple_thermal_storage = SimpleThermalStorage(
        ports=ports, separate_in_out_ports=True
    )

    with pytest.raises(ValueError):
        map_simple_thermal_storage(mes_simple_thermal_storage)

    # Ensure ValueError is raised when SimpleThermalStorage is built with three ports and separate_in_out_ports=True
    ports = [
        ElectricalPort(commodity=Commodity.AC),
        ElectricalPort(commodity=Commodity.AC),
        ElectricalPort(commodity=Commodity.AC),
    ]

    mes_simple_thermal_storage = SimpleThermalStorage(
        ports=ports, separate_in_out_ports=True
    )

    with pytest.raises(ValueError):
        map_simple_thermal_storage(mes_simple_thermal_storage)

    # Ensure ValueError is raised when SimpleThermalStorage is built with two ports and separate_in_out_ports=False
    ports = [
        ElectricalPort(commodity=Commodity.AC),
        ElectricalPort(commodity=Commodity.AC),
    ]
    mes_simple_thermal_storage = SimpleThermalStorage(
        ports=ports, separate_in_out_ports=False
    )

    with pytest.raises(ValueError):
        map_simple_thermal_storage(mes_simple_thermal_storage)


def test_mes_commodity_to_echo_unit_map():
    """Ensure mapping between mes commodities and echo units is valid."""
    mapping = {}
    for commodity in Commodity:
        if commodity not in [Commodity.State]:
            mapping[commodity] = mes_commodity_to_echo_units_map(commodity)

    actual_mapping = {
        Commodity.NA: EchoUnits.NA,
        Commodity.AC: EchoUnits.KW,
        Commodity.DC: EchoUnits.KW,
        Commodity.Gas: EchoUnits.JPS,
        Commodity.Thermal: EchoUnits.KWT,
        Commodity.Hydrogen: EchoUnits.CMS,
        Commodity.Water: EchoUnits.LPS,
        Commodity.Carbon: EchoUnits.CO2,
    }

    assert mapping == actual_mapping


def test_mes_connection_to_echo_connection_raise_error_for_invalid_node_names():
    """Test that a KeyError is raised if the relevant echo port cannot be found when building echo connections."""

    # Define the mes nodes with valid names
    valid_mes_bus_1 = ElectricalBus(name="valid_bus_1")
    valid_mes_bus_2 = ElectricalBus(name="valid_bus_2")

    # Define the mes nodes with invalid names
    invalid_mes_bus_1 = ElectricalBus(name="invalid_bus_1")
    invalid_mes_bus_2 = ElectricalBus(name="invalid_bus_2")

    # Build a MESNetwork with valid node names
    builder = MESNetworkBuilder()
    mes_network_valid = builder.build_network(
        nodes=[valid_mes_bus_1, valid_mes_bus_2],
        connections=[(valid_mes_bus_1, valid_mes_bus_2)],
    )
    # And convert that MESNetwork to an echo network
    echo_network = mes_network_valid.to_echo()

    # Now test invalid port names on bus_1
    mes_connection = Connection(
        asset1=invalid_mes_bus_1,
        asset2=valid_mes_bus_2,
        p1=invalid_mes_bus_1.ports[0],
        p2=valid_mes_bus_2.ports[0],
    )

    with pytest.raises(expected_exception=ValueError):
        mes_connection_to_echo_connection(
            mes_connection=mes_connection, echo_network=echo_network
        )

    # Now test invalid port names on bus_1
    mes_connection = Connection(
        asset1=valid_mes_bus_1,
        asset2=invalid_mes_bus_2,
        p1=valid_mes_bus_1.ports[0],
        p2=invalid_mes_bus_2.ports[0],
    )

    with pytest.raises(expected_exception=ValueError):
        mes_connection_to_echo_connection(
            mes_connection=mes_connection, echo_network=echo_network
        )


def test_deprecating_ev():
    """Test the parsing to an echo EV object.

    Please note: This test will be deprecated when the EV object in echo is deprecated.
    """

    mes_ev = EV(
        name="ev",
        capacity=(30, Units.Ah),
        dod_limit=0,
        p_charge_max=(10, Units.W),
        p_discharge_max=(-10, Units.W),
        charge_mode=EVChargeMode.V0G,
    )

    echo_ev = map_ev(mes_ev, use_deprecating_echo_EV=True)

    assert isinstance(echo_ev, EchoEV)


def test_ev_raises_value_error_if_invalid_number_of_ports():
    """A MES EV object should only have one port."""

    ports = [
        ElectricalPort(),
        ElectricalPort(),
    ]

    mes_ev = EV(
        name="ev",
        capacity=(30, Units.Ah),
        dod_limit=0,
        p_charge_max=(10, Units.W),
        p_discharge_max=(-10, Units.W),
        charge_mode=EVChargeMode.V0G,
        ports=ports,
    )

    with pytest.raises(ValueError):
        map_ev(mes_ev, use_deprecating_echo_EV=True)
