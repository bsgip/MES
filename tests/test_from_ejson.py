from mes import network
from mes.domain.configuration import Phase

ejson_filenames = {
    "P": "tests/ejson_test_networks/P_LV_network.json",
    "U": "tests/ejson_test_networks/U_LV_network.json",
    "V": "tests/ejson_test_networks/V_LV_network.json",
}


def test_lvft_network_u_from_ejson():
    mes_network = network.from_ejson(ejson_filenames["U"])
    assert len(mes_network.nodes) == 20
    assert len(mes_network.connections) == 19


def test_lvft_network_v_from_ejson():
    mes_network = network.from_ejson(ejson_filenames["V"])
    assert len(mes_network.nodes) == 34
    assert len(mes_network.connections) == 33


def test_lvft_network_p_from_ejson():
    network.from_ejson(ejson_filenames["P"])


def test_read_phase_information_at_nodes():
    """Check phase information is being parsed properly"""

    # Get a network
    mes_network = network.from_ejson(ejson_filenames["U"])

    # Define the three-phase set
    three_phase = {Phase("A"), Phase("B"), Phase("C")}

    # Check single phase
    assert mes_network.get_node_name_to_node_mapping()["3101839"].phases == [Phase("B")]

    # Check three-phase
    assert set(mes_network.get_node_name_to_node_mapping()["3102359"].phases) == three_phase

    # Check a line
    assert mes_network.get_node_name_to_node_mapping()["line_75606631_3103232_3101839"].phases == [Phase("B")]

    # Check a load
    assert mes_network.get_node_name_to_node_mapping()["load_1"].phases == [Phase("B")]

    # Check an infeeder
    assert set(mes_network.get_node_name_to_node_mapping()["sourcebus_22000"].phases) == three_phase

    # Check a transformer
    assert set(mes_network.get_node_name_to_node_mapping()["1"].phases) == three_phase

