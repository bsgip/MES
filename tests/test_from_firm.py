from mes import network

firm_filenames = {
    "lines": "tests/firm_test_networks/lines.csv",
}

def test_lines_from_ejson():
    mes_network = network.from_firm(firm_filenames["lines"])

    assert 1==2
