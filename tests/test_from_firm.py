from mes import network
from mes.custom_types import FirmInputFiles



firm_input_files = FirmInputFiles(
    lines="tests/firm_test_networks/lines.csv",
)


def test_lines_from_firm():

    mes_network = network.from_firm(firm_input_files=firm_input_files)


    mes_network = network.from_firm()

    assert len(mes_network.nodes) == 25
    assert len(mes_network.connections) == 26



