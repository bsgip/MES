import math
from typing import Any

import epyjson

from mes.domain.configuration import Phase
from mes.ejson_conversion import ejson_file_to_mes, ejson_to_mes, mes_to_ejson

ejson_filenames = {
    "P": "tests/networks/ejson/P_LV_network.json",
    "U": "tests/networks/ejson/U_LV_network.json",
    "V": "tests/networks/ejson/V_LV_network.json",
}


def test_lvft_network_u_from_ejson():
    mes_network = ejson_file_to_mes(ejson_filenames["U"])
    assert len(mes_network.nodes) == 20
    assert len(mes_network.connections) == 19


def test_lvft_network_u_from_ejson_with_ignore_loads():
    mes_network = ejson_file_to_mes(ejson_filenames["U"], include_loads=False)
    assert len(mes_network.nodes) == 16
    assert len(mes_network.connections) == 15


def test_lvft_network_v_from_ejson():
    mes_network = ejson_file_to_mes(ejson_filenames["V"])
    assert len(mes_network.nodes) == 34
    assert len(mes_network.connections) == 33


def test_lvft_network_p_from_ejson():
    _ = ejson_file_to_mes(ejson_filenames["P"])


def test_read_phase_information_at_nodes():
    """Check phase information is being parsed properly"""

    # Get a network
    mes_network = ejson_file_to_mes(ejson_filenames["U"])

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
    assert (
        mes_network.get_node_name_to_node_mapping()["transformer_1"].phases
        == three_phase
    )


def test_parsing_user_data_to_asset_tags():
    """Check phase information is being parsed properly"""

    # Get a network
    mes_network = ejson_file_to_mes(ejson_filenames["U"])

    # Check that user_data is there in the tags attribute of the assets
    node_name_to_node_map = mes_network.get_node_name_to_node_mapping()

    assert (
        node_name_to_node_map["line_1"].tags.items()
        >= {
            "line_type": None,
            "orig_ids": ["line_75606631_3103232_3101839"],
        }.items()
    )
    assert (
        node_name_to_node_map["line_2"].tags.items()
        >= {
            "line_type": None,
            "orig_ids": ["line_75607560_3103802_3102359"],
        }.items()
    )
    assert (
        node_name_to_node_map["line_3"].tags.items()
        >= {
            "line_type": None,
            "orig_ids": ["line_75607600_3101839_3102359"],
        }.items()
    )
    assert (
        node_name_to_node_map["line_4"].tags.items()
        >= {
            "line_type": None,
            "orig_ids": [
                "line_75608403_3101840_3101839",
                "line_75606632_3103233_3101840",
            ],
        }.items()
    )
    assert (
        node_name_to_node_map["line_5"].tags.items()
        >= {
            "line_type": None,
            "orig_ids": [
                "line_75613721_3104929_3104406",
                "line_75608755_3104406_3102702",
            ],
        }.items()
    )
    assert (
        node_name_to_node_map["line_6"].tags.items()
        >= {
            "line_type": None,
            "orig_ids": ["line_75607879_3102702_3102359"],
        }.items()
    )


def _fuzzy_compare_json(a: Any, b, fails=None, path=None, rel_tol=1e-3) -> list:  # noqa: C901
    if fails is None:
        fails = []
    if path is None:
        path = [""]

    a_is_num = isinstance(a, (int, float)) and not isinstance(a, bool)
    b_is_num = isinstance(b, (int, float)) and not isinstance(b, bool)

    if a_is_num and b_is_num:
        if not math.isclose(a, b, rel_tol=rel_tol):
            fails.append(("/".join(path), f"number mismatch: {a} vs {b}"))
    elif type(a) is not type(b):
        fails.append(("/".join(path), f"type mismatch: {type(a)} vs {type(b)}"))
    elif isinstance(a, dict):
        if a.keys() != b.keys():
            fails.append(
                ("/".join(path), f"dict keys mismatch: {a.keys()} vs {b.keys()}")
            )
        else:
            for k in a:
                path.append(k)
                _fuzzy_compare_json(a[k], b[k], fails, path, rel_tol)
    elif isinstance(a, list):
        if len(a) != len(b):
            fails.append(
                ("/".join(path), f"list length_mismatch: {len(a)} vs {len(b)}")
            )
        else:
            for i, (ai, bi) in enumerate(zip(a, b, strict=False)):
                path.append(str(i))
                _fuzzy_compare_json(ai, bi, fails, path, rel_tol)
    elif a != b:
        fails.append(("/".join(path), f"scalar mismatch: {a} vs {b}"))

    path.pop()
    return fails


def test_ejson_round_trip():  # noqa: C901
    # Parse in an e-JSON networkj, convert to MES and then back to e-JSON, doing various tests along the way.

    for ejson_fname in ejson_filenames.values():
        ejson_network_a = epyjson.EJson.read_from_file(ejson_fname)
        mes_network = ejson_to_mes(ejson_network_a)
        ejson_network_b = mes_to_ejson(mes_network)

        # May as well audit the incoming networks in case they get changed.
        aud_out = epyjson.utils.audit(ejson_network_a)
        assert all(len(aud_out[k]["problems"]) == 0 for k in aud_out.keys()), (
            f"initial network problem for:\n{aud_out}"
        )

        # Audit the rount trip network.
        aud_out = epyjson.utils.audit(ejson_network_b)
        assert all(len(aud_out[k]["problems"]) == 0 for k in aud_out.keys()), (
            f"round trip newtork problem for:\n{aud_out}"
        )

        assert ejson_network_a.properties == ejson_network_b.properties, (
            "test_ejson_round_trip: network properties mismatch"
        )
        assert len(list(ejson_network_a.components())) == len(
            list(ejson_network_b.components())
        ), "test_ejson_round_trip: network properties mismatch"

        comps_a = list(ejson_network_a.components())
        comps_b = list(ejson_network_b.components())

        # Set back to original e-JSON ids for the comparison below.
        for comp in comps_b:
            comp["id"] = comp["user_data"]["orig_ejson_id"]

        comps_a.sort(key=lambda comp: comp["id"])
        comps_b.sort(key=lambda comp: comp["id"])

        assert all(
            (a["id"] == b["id"]) for (a, b) in zip(comps_a, comps_b, strict=False)
        ), "ID mismatch for ejson round trip"
        assert all(
            (a["type"] == b["type"]) for (a, b) in zip(comps_a, comps_b, strict=False)
        ), "ID mismatch for ejson round trip"

        def norm_comp(comp):
            if "user_data" in comp:
                del comp["user_data"]

            if "in_service" in comp and comp["in_service"]:
                del comp["in_service"]

            # z_p and z_s will not normally match. Ignore them

            if "z_p" in comp:
                del comp["z_p"]

            if "z_s" in comp:
                del comp["z_s"]

            if "phs" in comp:
                # TODO: Don't really know what to do about phase ordering...
                # For the purposes of comparison here, use an unordered (set) comparison by sorting.
                comp["phs"].sort()

        # Normalise for comparison
        for comp in comps_a:
            norm_comp(comp)

        for comp in comps_b:
            norm_comp(comp)

        for comp_a, comp_b in zip(comps_a, comps_b, strict=False):
            fails = _fuzzy_compare_json(comp_a, comp_b, rel_tol=1e-1)
            assert len(fails) == 0, f"Mismatch for component {comp_a['id']}: {fails}"
