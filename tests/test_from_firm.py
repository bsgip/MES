from mes import network
from mes.custom_types import FirmInputFiles
from mes.domain.electrical import ElectricalLine

firm_input_files = FirmInputFiles(
    lines="tests/firm_test_networks/lines.csv",
    loads="tests/firm_test_networks/lines.csv",
    generators="tests/firm_test_networks/generators.csv",
    storages="tests/firm_test_networks/storages.csv",
)


def test_lines_from_firm():

    mes_network = network.from_firm(firm_input_files=firm_input_files)

    # Check there's the correct number of nodes and connections
    # assert len(mes_network.nodes) == 25
    # assert len(mes_network.connections) == 26

    # Check that the p_max attribute on electrical lines have been set properly
    for node in mes_network.nodes:
        if isinstance(node, ElectricalLine):
            assert node.p_max is not None

