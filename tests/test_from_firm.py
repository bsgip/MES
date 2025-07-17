from mes import network
from mes.custom_types import FirmInputFiles
from mes.domain.electrical import ElectricalLine, GridElectricBattery, SolarFarm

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
        if isinstance(node, GridElectricBattery):
            discharging_efficiencies.append(node.discharging_efficiency)

    assert len(discharging_efficiencies) == 140

    for p_max in p_maxs:
        if p_max is not None:
            assert p_max[0] > 10**3


def test_firm_to_mes_network_to_echo_network():

    # Convert firm model to MESNetwork
    mes_network = network.from_firm(firm_input_files=firm_input_files)

    # Convert MESNetwork to echo
    echo_network = mes_network.to_echo()