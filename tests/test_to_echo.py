from mes import network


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
    echo_network = mes_network.to_echo()

    # Convert network to echo
    echo_network = mes_network.to_echo()
    assert len(echo_network.node_name_list()) == 34
    assert len(echo_network.edge_list()) == 33


def test_lvft_network_p_from_ejson():
    mes_network = network.from_ejson(ejson_filenames["P"])
    mes_network.to_echo()

