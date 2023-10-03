from echo.models.base import Node
from echo.models.scenario import ScenarioSettings, engine_settings_from_environment
from echo.optimiser import optimise

from mes import network
from mes.domain.commodity_transformer import Inverter
from mes.domain.configuration import ChargeMode, Commodity, Phase, Units
from mes.domain.electrical import PV, ElectricalGrid, ElectricalLoad, ElectricBattery, EVCharger

ejson_filenames = {
    "P": "tests/ejson_test_networks/P_LV_network.json",
    "U": "tests/ejson_test_networks/U_LV_network.json",
    "V": "tests/ejson_test_networks/V_LV_network.json",
}


def test_lvft_network_u_from_ejson():
    # Read in network from ejson
    mes_network = network.from_ejson(ejson_filenames["U"])
    assert len(mes_network.nodes) == 20
    assert len(mes_network.connections) == 19

    # Convert network to echo
    echo_network = mes_network.to_echo()
    assert len(echo_network.node_name_list()) == 20
    assert len(echo_network.edge_list()) == 19


def test_lvft_network_v_from_ejson():
    mes_network = network.from_ejson(ejson_filenames["V"])
    assert len(mes_network.nodes) == 34
    assert len(mes_network.connections) == 33

    # Convert network to echo
    echo_network = mes_network.to_echo()
    assert len(echo_network.node_name_list()) == 34
    assert len(echo_network.edge_list()) == 33


def test_lvft_network_p_from_ejson():
    mes_network = network.from_ejson(ejson_filenames["P"])
    mes_network.to_echo()


def test_lvft_network_u_from_ejson_with_basic_flow_calc():
    # Read in network from ejson and convert to echo
    mes_network = network.from_ejson(ejson_filenames["U"])
    echo_network = mes_network.to_echo()

    # Define some load profiles for the ElectricalLoad objects
    load_ts = [5] * 6

    # Get all the load names from the mes_network
    load_names = [node.name for node in mes_network.nodes if isinstance(node, ElectricalLoad)]

    # Get the ElectricalDemand port names from the load objects
    load_name_to_port_name_map = {
        node_name: port_names[0]
        for node_name, port_names in mes_network.get_node_name_to_port_names_mapping().items()
        if node_name in load_names
    }

    # Inject load data into echo ports
    for node, port in load_name_to_port_name_map.items():
        echo_network.get_node(node).ports[port].add_demand_profile_from_array(load_ts, expansion_periods=1)

    # Define optimiser with no objective functions
    scenario_settings = ScenarioSettings(
        interval_duration=30,
        number_of_intervals=6,
        number_of_expansion_intervals=1,
        discount_rate=0,
    )

    # Optimise
    optimise_results = optimise(
        scenario_settings=scenario_settings,
        engine_settings=engine_settings_from_environment(),
        graph=echo_network,
        objective_set=None,
    )


def test_solar_to_echo_with_defaults():
    """Check PV parses correctly to echo object"""

    # Define each asset
    pv = PV(name="pv", phases=[Phase.A])
    inverter = Inverter(name="inverter", phases=[Phase.A])
    grid = ElectricalGrid(name="grid", phases=[Phase.A, Phase.B, Phase.C])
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
    assert mes_network.get_node_name_to_node_mapping()["pv"].phases == [Phase.A]
    assert mes_network.get_node_name_to_node_mapping()["inverter"].phases == [Phase.A]
    assert set(mes_network.get_node_name_to_node_mapping()["grid"].phases) == {Phase.A, Phase.B, Phase.C}

    # Check phases on ports
    for node in mes_network.nodes:
        for port in node.ports:
            assert port.phases == [Phase.A]

    # Convert to echo
    mes_network.to_echo()


def test_battery_and_inverter_to_echo():
    # Define each asset
    battery = ElectricBattery(
        name="battery",
        phases=[Phase.A],
        capacity=(200, Units.Ah),
        dod_limit=10,
        p_charge_max=(10, Units.W),
        p_discharge_max=(-10, Units.W),
    )
    inverter = Inverter(
        name="inverter",
        phases=[Phase.A],
        p_ac_max=(10, Units.W),
        p_ac_min=(-10, Units.W),
        p_dc_max=(10, Units.W),
        p_dc_min=(-10, Units.W),
    )
    grid = ElectricalGrid(name="grid", phases=[Phase.A, Phase.B, Phase.C])
    nodes = [battery, inverter, grid]

    # Define connected assets
    connections = [
        (grid, inverter),
        (inverter, battery),
    ]

    # Instantiate a MESNetworkBuilder
    builder = network.MESNetworkBuilder()

    # Create the network with the grid, connection_point and house
    mes_network = builder.build_network(nodes=nodes, connections=connections)

    assert len(mes_network.nodes) == 3
    assert len(mes_network.connections) == 2

    # Check phases on nodes
    assert mes_network.get_node_name_to_node_mapping()["battery"].phases == [Phase.A]
    assert mes_network.get_node_name_to_node_mapping()["inverter"].phases == [Phase.A]
    assert set(mes_network.get_node_name_to_node_mapping()["grid"].phases) == {Phase.A, Phase.B, Phase.C}

    # Check phases on ports
    for node in mes_network.nodes:
        for port in node.ports:
            assert port.phases == [Phase.A]

    # Convert to echo
    mes_network.to_echo()


def test_dc_ev_charger_and_inverter_to_echo():
    """Test building an echo network including a dc charger for all charge modes"""
    for charge_mode in [ChargeMode.V0G, ChargeMode.V1G, ChargeMode.V2G]:
        # Define each asset
        ev_charger = EVCharger(
            name="ev_charger",
            phases=[Phase.A],
            capacity=(200, Units.Ah),
            dod_limit=10,
            p_charge_max=(10, Units.W),
            p_discharge_max=(-10, Units.W),
            commodity=Commodity.DC,
            charge_mode=charge_mode,
        )
        inverter = Inverter(
            name="inverter",
            phases=[Phase.A],
            p_ac_max=(10, Units.W),
            p_ac_min=(-10, Units.W),
            p_dc_max=(10, Units.W),
            p_dc_min=(-10, Units.W),
        )
        grid = ElectricalGrid(name="grid", phases=[Phase.A, Phase.B, Phase.C])
        nodes = [ev_charger, inverter, grid]

        # Define connected assets
        connections = [
            (grid, inverter),
            (inverter, ev_charger),
        ]

        # Instantiate a MESNetworkBuilder
        builder = network.MESNetworkBuilder()

        # Create the network with the grid, connection_point and house
        mes_network = builder.build_network(nodes=nodes, connections=connections)

        assert len(mes_network.nodes) == 3
        assert len(mes_network.connections) == 2

        # Check phases on nodes
        assert mes_network.get_node_name_to_node_mapping()["ev_charger"].phases == [Phase.A]
        assert mes_network.get_node_name_to_node_mapping()["inverter"].phases == [Phase.A]
        assert set(mes_network.get_node_name_to_node_mapping()["grid"].phases) == {Phase.A, Phase.B, Phase.C}

        # Check phases on ports
        for node in mes_network.nodes:
            for port in node.ports:
                assert port.phases == [Phase.A]

        # Convert to echo
        mes_network.to_echo()


def test_inherited_mes_assets():
    """Ensure the custom child class of MES Assets are still mapped to echo properly.

    This is useful for abstraction layers like Nueva.
    """

    class Solar(PV):
        pass

    solar = Solar(name="solar", phases=[Phase.A])

    # Define each asset
    inverter = Inverter(name="inverter", phases=[Phase.A])
    grid = ElectricalGrid(name="grid", phases=[Phase.A, Phase.B, Phase.C])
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
