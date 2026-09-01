from epyjson import EJson

from mes.ejson_conversion import ejson_to_mes, mes_to_ejson
from mes.domain.configuration import Phase

ejson_filenames = {
    "P": "tests/ejson_test_networks/P_LV_network.json",
    "U": "tests/ejson_test_networks/U_LV_network.json",
    "V": "tests/ejson_test_networks/V_LV_network.json",
}


def test_lvft_network_u_from_ejson():
    ejson_network = EJson.read_from_file(ejson_filenames["U"])
    mes_network = ejson_to_mes(ejson_network)
    assert len(mes_network.nodes) == 20
    assert len(mes_network.connections) == 19


def test_lvft_network_u_from_ejson_with_ignore_loads():
    ejson_network = EJson.read_from_file(ejson_filenames["U"])
    mes_network = ejson_to_mes(ejson_network, include_loads=False)
    assert len(mes_network.nodes) == 16
    assert len(mes_network.connections) == 15


def test_lvft_network_v_from_ejson():
    ejson_network = EJson.read_from_file(ejson_filenames["V"])
    mes_network = ejson_to_mes(ejson_network)
    assert len(mes_network.nodes) == 34
    assert len(mes_network.connections) == 33


def test_lvft_network_p_from_ejson():
    ejson_network = EJson.read_from_file(ejson_filenames["P"])
    _ = ejson_to_mes(ejson_network)


def test_read_phase_information_at_nodes():
    """Check phase information is being parsed properly"""

    # Get a network
    ejson_network = EJson.read_from_file(ejson_filenames["U"])
    mes_network = ejson_to_mes(ejson_network)

    # Define the three-phase set
    three_phase = {Phase.A, Phase.B, Phase.C}

    # Check single phase
    assert mes_network.get_node_name_to_node_mapping()["node_5"].phases == {Phase.A}

    # Check three-phase
    assert mes_network.get_node_name_to_node_mapping()["node_8"].phases == three_phase

    # Check a line
    assert mes_network.get_node_name_to_node_mapping()["line_5"].phases == {Phase.B}

    # Check a load
    assert mes_network.get_node_name_to_node_mapping()["load_1"].phases == {Phase.B}

    # Check an infeeder
    assert mes_network.get_node_name_to_node_mapping()["node_4"].phases == three_phase

    # Check a transformer
    assert mes_network.get_node_name_to_node_mapping()["transformer_1"].phases == three_phase


def test_parsing_user_data_to_asset_tags():
    """Check phase information is being parsed properly"""

    # Get a network
    ejson_network = EJson.read_from_file(ejson_filenames["U"])
    mes_network = ejson_to_mes(ejson_network)

    # Check that user_data is there in the tags attribute of the assets
    node_name_to_node_map = mes_network.get_node_name_to_node_mapping()

    assert node_name_to_node_map["line_1"].tags == {
        "line_type": None,
        "orig_ids": ["line_75606631_3103232_3101839"],
    }
    assert node_name_to_node_map["line_2"].tags == {
        "line_type": None,
        "orig_ids": ["line_75607560_3103802_3102359"],
    }
    assert node_name_to_node_map["line_3"].tags == {
        "line_type": None,
        "orig_ids": ["line_75607600_3101839_3102359"],
    }
    assert node_name_to_node_map["line_4"].tags == {
        "line_type": None,
        "orig_ids": ["line_75608403_3101840_3101839", "line_75606632_3103233_3101840"],
    }
    assert node_name_to_node_map["line_5"].tags == {
        "line_type": None,
        "orig_ids": ["line_75613721_3104929_3104406", "line_75608755_3104406_3102702"],
    }
    assert node_name_to_node_map["line_6"].tags == {
        "line_type": None,
        "orig_ids": ["line_75607879_3102702_3102359"],
    }


def test_ejson_round_trip():
    for ejson_fname in ejson_filenames.values():
        ejson_network_a = EJson.read_from_file(ejson_fname)
        mes_network = ejson_to_mes(ejson_network_a)
        ejson_network_b = mes_to_ejson(mes_network)
        assert ejson_network_a.properties == ejson_network_b.properties, \
            "test_ejson_round_trip: network properties mismatch"
        assert len(list(ejson_network_a.components())) == len(list(ejson_network_b.components())), \
            "test_ejson_round_trip: network properties mismatch"

        comps_a = sorted(ejson_network_a.components(), key=lambda comp: comp["id"])
        comps_b = sorted(ejson_network_b.components(), key=lambda comp: comp["id"])

        # Set back to original e-JSON ids for the comparison below.
        for comp in comps_b:
            print(comp["id"])
            print(comp["user_data"])
            print()
            comp["id"] = comp["user_data"]["orig_ids"]

        assert all((a["id"] == b["id"]) for (a, b) in zip(comps_a, comps_b)), "ID mismatch for ejson round trip"
