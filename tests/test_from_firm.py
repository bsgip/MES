from mes import network
from mes.custom_types import FirmInputFiles
from mes.domain.configuration import Commodity
from mes.domain.electrical import ElectricalLine, GridElectricBattery, SolarFarm, PumpedHydro
from mes.network import MESNetworkBuilder

firm_input_files = FirmInputFiles(
    lines="tests/firm_test_networks/lines.csv",
    loads="tests/firm_test_networks/lines.csv",
    generators="tests/firm_test_networks/generators.csv",
    storages="tests/firm_test_networks/storages.csv",
)


def test_firm_to_mes_network():

    mes_network = network.from_firm(firm_input_files=firm_input_files)

    # Check there's the correct number of nodes and connections
    assert len(mes_network.nodes) == 597
    assert len(mes_network.connections) == 598

    # Check some of the attributes on MESNetwork.nodes have been set properly
    discharging_efficiencies = []
    p_maxs = []
    for node in mes_network.nodes:
        if isinstance(node, ElectricalLine):
            assert node.p_max is not None

        if isinstance(node, SolarFarm):
            p_maxs.append(node.p_max)
            assert node.commodity == Commodity.AC
            for port in node.ports:
                assert port.commodity == Commodity.AC

        if isinstance(node, GridElectricBattery):
            discharging_efficiencies.append(node.discharging_efficiency)

        if isinstance(node, PumpedHydro):
            p_maxs.append(node.p_charge_max)
            assert node.commodity == Commodity.AC
            for port in node.ports:
                assert port.commodity == Commodity.AC

    assert len(discharging_efficiencies) == 140

    for p_max in p_maxs:
        if p_max is not None:
            assert p_max[0] > 10**3


def test_firm_to_mes_network_to_echo_network():

    # Convert firm model to MESNetwork
    mes_network = network.from_firm(firm_input_files=firm_input_files)

    # Check for None or 0 values that echo won't like and remove those nodes.
    nodes_to_remove = []

    for node in mes_network.nodes:
        if hasattr(node, "p_max"):
            if node.p_max in [0, None]:
                nodes_to_remove.append(node)

        if hasattr(node, "p_charge_max"):
            if node.dod_limit in [0, None]:
                nodes_to_remove.append(node)


    connections_to_remove = mes_network.get_object_connection_pairs_containing_specific_nodes(nodes=nodes_to_remove)

    builder = MESNetworkBuilder()

    mes_network = builder.remove_elements(
        mes_network=mes_network,
        nodes=nodes_to_remove,
        connections=connections_to_remove
    )

    echo_network = mes_network.to_echo()


