from logging import warning
from typing import Callable, Dict, List, Tuple, Type, Union

from epyjson import EJson

from mes.domain.base import Asset
from mes.domain.configuration import Commodity, Phase, Units, VectorGroup
from mes.domain.custom_types import ComplexTuple
from mes.domain.electrical import (
    ElectricalBus,
    ElectricalGrid,
    ElectricalLine,
    ElectricalLoad,
    PowerTransformer,
    Wiring,
)
from mes.network import MESNetwork, MESNetworkBuilder

# ------------------------------------------------------------------------------
# e-JSON to MES conversion
# ------------------------------------------------------------------------------


def ejson_to_mes(
    ejson: EJson,
    include_loads: bool = True,
) -> MESNetwork:
    """Function to parse from ejson file to MESNetwork object

    Args:
        ejson: e-JSON network as an epyjson.EJson object
        include_loads: Include any loads that are in the ejson data. Defaults to True.
    Returns:
        mes_network: the MESNetwork object derived from the ejson file
    """

    nodes: list[Asset] = list()

    # Loop over each ejson component to get asset details and connections
    short_node_name_count: Dict[str, int] = {}
    node_name_to_short_node_name_map: Dict[str, str] = {}

    for component in ejson.components():
        comp_id = component["id"]
        comp_type = component["type"]

        # Check ejson_component kind is in the map
        if comp_type not in _ejson_to_mes_obj_function_map.keys():
            raise ValueError(f"ejson type {comp_type} is not in MESObjectMap.ejson_to_mes.keys()")

        # If ignore_loads is True, continue
        if comp_type == "Load" and not include_loads:
            continue

        # Make a shortened name for the MES node
        if comp_type in short_node_name_count:
            short_node_name_count[comp_type] += 1
        else:
            short_node_name_count[comp_type] = 1

        short_node_name: str = comp_type.lower() + "_" + str(short_node_name_count[comp_type])
        node_name_to_short_node_name_map[comp_id] = short_node_name

        # For e-JSON Nodes, directly map the phases over to MES.
        # For e-JSON elements, derive the MES phases from connections.
        phases = _phases_of_ejson_comp(component, ejson)

        # Create and add the MES node.
        node = _ejson_to_mes_obj_function_map[comp_type](component, short_node_name, phases)
        node.tags["orig_ejson_id"] = comp_id
        nodes.append(node)

    # Map from MES name (which is the short_name, above) to MES node.
    node_name_to_node_map: Dict[str, Asset] = {node.name: node for node in nodes}

    # Build connections as a list of (Asset, Asset).
    connections: List[Tuple[Asset, Asset]] = [
        (
            node_name_to_node_map[node_name_to_short_node_name_map[con.cid_0]],
            node_name_to_node_map[node_name_to_short_node_name_map[con.cid_1]],
        )
        for ejson_elem in ejson.components(elems_only=True)
        for con in ejson.connections_from(ejson_elem["id"])
        if (include_loads or ejson_elem["type"] != "Load")
    ]

    # Build the MESNetworkObject
    builder = MESNetworkBuilder()

    mes_network = builder.build_network(
        nodes=nodes,
        connections=connections,
    )

    return mes_network


def ejson_file_to_mes(ejson_filename: str, include_loads: bool = True) -> MESNetwork:
    """Convenience function to read in a MES Network from an e-JSON file

    Args:
        ejson_filename: path to e-JSON file
        include_loads: Should MES ElectricalLoads be included in the Network?

    Returns:
        MES Network
    """

    netw_ejson = EJson.read_from_file(ejson_filename)
    return ejson_to_mes(netw_ejson, include_loads=include_loads)


def _phases_of_ejson_comp(ejson_comp: dict, ejson: EJson) -> set[Phase]:
    """Determines the phases from the ejson component dict.

    First checks the component attributes and failing that checks the connections associated with the component.

    Args:
        ejson_comp: Data dictionary of the ejson component
        ejson: epyjson.EJson object containing the e-JSON network

    Returns:
        Set of phases. Defaults {Phase.UNKNOWN} if no phases found in ejson_comp.
    """
    # Get the phases from the component itself (if present)
    component_phases = {Phase(phase) for phase in ejson_comp["phs"]} if "phs" in ejson_comp else set()

    if component_phases:
        # Must be a Node, with it's own intrinsic phases.
        return component_phases

    # If not, try getting phases from connections
    cons = ejson.connections_from(ejson_comp["id"])
    connection_phases = {Phase(phase) for c in cons for phase in c.con["phs"]}
    if connection_phases:
        return connection_phases

    # If not, return default phase.
    return {Phase.UNKNOWN}


def _ejson_node_to_mes_electrical_bus(ejson_comp: dict, name: str, phases: {Phase}) -> Asset:
    """Translates an ejson Node to a mes ElectricalBus object and its connections

    Args:
        ejson_comp: The ejson component dict
        name: the name of the returned MES Asset
        phases: the phases of the returned MES Asset

    Returns:
        node: Asset

    """

    # Instantiate a MES Asset object
    mes_asset = ElectricalBus(
        name=name,
        commodity=Commodity.AC,
        phases=phases,
        v_base=(ejson_comp["v_base"], Units.V),
        tags=ejson_comp["user_data"] if "user_data" in ejson_comp else {},
    )

    return mes_asset


def _ejson_load_to_mes_electrical_load(ejson_comp: dict, name: str, phases: {Phase}) -> Asset:
    """Translates an ejson load to a mes ElectricalLoad object and its connections

    Args:
        ejson_comp: The ejson component dict
        name: the name of the returned MES Asset
        phases: the phases of the returned MES Asset

    Returns:
        node: Asset

    """

    # Wiring
    ejson_wiring = ejson_comp["wiring"]

    if ejson_wiring == "delta":
        wiring = Wiring.Delta
    elif ejson_wiring == "wye":
        wiring = Wiring.Wye
    else:
        raise ValueError(f"bad wiring {ejson_comp['wiring']} for e-JSON component {ejson_comp['id']}")

    # Load power
    ejson_s = ejson_comp["s"]
    if ejson_s is not None:
        stot_re = sum(xi[0] for xi in ejson_s)
        stot_im = sum(xi[1] for xi in ejson_s)
        s_nom = (ComplexTuple(stot_re, stot_im), Units.W)
    else:
        s_nom = None

    # Instantiate a MES Asset object
    mes_asset = ElectricalLoad(
        name=name,
        commodity=Commodity.AC,
        phases=phases,
        wiring=wiring,
        s_nominal=s_nom,
        tags=ejson_comp["user_data"] if "user_data" in ejson_comp else {},
    )

    return mes_asset


def _ejson_line_to_mes_electrical_line(ejson_comp: dict, name: str, phases: {Phase}) -> Asset:
    """Translates an ejson line to a mes ElectricalLine object and its connections

    Args:
        ejson_comp: The ejson component dict
        name: the name of the returned MES Asset
        phases: the phases of the returned MES Asset

    Returns:
        node: Asset

    """

    # Impedance characteristics
    r, x = ejson_comp["z"] if "z" in ejson_comp else (None, None)
    r0, x0 = ejson_comp["z0"] if "z0" in ejson_comp else (None, None)

    # Instantiate a MES Asset object
    mes_asset = ElectricalLine(
        name=name,
        commodity=Commodity.AC,
        phases=phases,
        length=(ejson_comp["length"], Units.M) if "length" in ejson_comp else None,
        impedance_r=(r, Units.OHM) if r is not None else None,
        impedance_x=(x, Units.OHM) if x is not None else None,
        impedance_r0=(r0, Units.OHM) if r0 is not None else None,
        impedance_x0=(x0, Units.OHM) if x0 is not None else None,
        rating_a=(ejson_comp["i_max"] if "i_max" in ejson_comp else None, Units.A),
        tags=ejson_comp["user_data"] if "user_data" in ejson_comp else {},
    )

    return mes_asset


def _ejson_infeeder_to_mes_electrical_grid(ejson_comp: dict, name: str, phases: {Phase}) -> Asset:
    """Translates an ejson line to a mes ElectricalLine object and its connections

    Args:
        ejson_comp: The ejson component dict
        name: the name of the returned MES Asset
        phases: the phases of the returned MES Asset

    Returns:
        node: Asset

    """

    # Instantiate a MES Asset object
    mes_asset = ElectricalGrid(
        name=name,
        commodity=Commodity.AC,
        phases=phases,
        v_setpoint=(ejson_comp["v_setpoint"], Units.V) if "v_setpoint" in ejson_comp else None,
        tags=ejson_comp["user_data"] if "user_data" in ejson_comp else {},
    )

    return mes_asset


def _ejson_transformer_to_mes_power_transformer(ejson_comp: dict, name: str, phases: {Phase}) -> Asset:
    """Translates an ejson line to a mes ElectricalLine object and its connections

    Args:
        ejson_comp: The ejson component dict
        name: the name of the returned MES Asset
        phases: the phases of the returned MES Asset

    Returns:
        node: Asset

    TODO: Add number of windings and winding ratios to fields.
    """

    # Instantiate a MES Asset object
    mes_asset = PowerTransformer(
        name=name,
        commodity=Commodity.AC,
        phases=phases,
        rating_va=(ejson_comp["s_max"], Units.VA),
        v_nom=((ejson_comp["v_winding_base"][0], ejson_comp["v_winding_base"][1]), Units.V),
        vector_group=VectorGroup(ejson_comp["vector_group"]) if "vector_group" in ejson_comp else None,
        tags=ejson_comp["user_data"] if "user_data" in ejson_comp else {},
    )

    return mes_asset


# Map from e-JSON component type string to the relevant conversion function
_ejson_to_mes_obj_function_map: Dict[str, Callable] = {
    "Node": _ejson_node_to_mes_electrical_bus,
    "Load": _ejson_load_to_mes_electrical_load,
    "Line": _ejson_line_to_mes_electrical_line,
    "Infeeder": _ejson_infeeder_to_mes_electrical_grid,
    "Transformer": _ejson_transformer_to_mes_power_transformer,
}


# ------------------------------------------------------------------------------
# MES to e-JSON conversion
# ------------------------------------------------------------------------------


def mes_to_ejson(mes_netw: MESNetwork, voltage_type: str = "ll") -> EJson:
    """Takes a MES network and converts the electrical domain objects into
       e-JSON

    Args:
        mes_netw: The input MESNetwork object
        voltage_type: Are voltages expressed as line-to ground ("lg") or line
                      to line equivalent ("ll")

    Returns:
        An epyjson.EJSon network
    """

    # Create the empty output EJson network object.
    ejson = EJson({"voltage_type": voltage_type, "components": {}})

    # Add elements.
    for mes_node in mes_netw.nodes:
        ejson.add_comp(_mes_node_to_ejson_comp(mes_node=mes_node))

    # Create connections.
    # TODO: we can't guarantee the ordering. Is this an issue, e.g. for transformers?

    # Construct a map from e-JSON element name to the connection, represented as
    # ((node_asset, node_phases), (elem_asset, connection_port_phases))
    connections_by_elem = {}

    for mes_conn in mes_netw.connections:
        if (
            mes_conn.asset1.object_type_id() == "electrical_bus"
            and mes_conn.asset2.object_type_id() != "electrical_bus"
        ):
            (node, node_phs), (elem, elem_phs) = (
                (mes_conn.asset1, mes_conn.asset_1.phases),
                (mes_conn.asset2, mes_conn.p2.phases),
            )
        elif (
            mes_conn.asset1.object_type_id() != "electrical_bus"
            and mes_conn.asset2.object_type_id() == "electrical_bus"
        ):
            (node, node_phs), (elem, elem_phs) = (
                (mes_conn.asset2, mes_conn.asset2.phases),
                (mes_conn.asset1, mes_conn.p1.phases),
            )
        elif (
            mes_conn.asset1.object_type_id() == "electrical_bus"
            and mes_conn.asset2.object_type_id() == "electrical_bus"
        ):
            raise NotImplementedError("TODO: electrical_bus -> electrical_bus conversion not yet implemented")
        else:
            # No node present
            raise ValueError(
                f"connection with no nodes present: "
                f"{mes_conn.asset_1.name}:{mes_conn.asset_1.object_type_id()} -> "
                f"{mes_conn.asset_2.name}:{mes_conn.asset_2.object_type_id()}"
            )

        # Verify that the element phases and node phases match up
        if not all(elem_phs in node_phs for elem_phs in elem_phs):
            raise ValueError(f"Node phases {node_phs} must contain element phases {elem_phs}")

        # Add to the dict
        connections_by_elem.setdefault(elem.name, []).append((node.name, elem_phs, node_phs))

    # Now run through the dict and make the actual e-JSON connections.
    for elem_id, elem_cons in connections_by_elem.items():
        for i_conn, (node_id, _, node_phs) in enumerate(elem_cons):
            # TODO: worried about whether the correct connection ordering can be reconstructed here.
            ejson.connect(elem_id, node_id, i_conn, {"phs": [x.name for x in node_phs]})

    return ejson


def _cplx_to_list(c: ComplexTuple) -> list:
    """ComplexTuple to [re, im].

    Args:
        c: ComplexTuple

    Returns:
        List containing [c.re, c.im].
    """
    return [c.re, c.im]


def _init_ejson_obj_from_mes(mes_obj: Asset, type: str, exp_n_ports: int | None = None) -> dict:
    """Generic attribues of an e-JSON component, from a MES Asset

    Args:
        mes_obj: Input MES Asset
        type: Type of the e-JSON object being created
        exp_n_ports: Expected number of ports of the MES object, for validation

    Returns:
        Incomplete e-JSON object dict
    """

    # Validate the number of ports.
    if exp_n_ports is not None:
        if len(mes_obj.ports) != exp_n_ports:
            raise ValueError("expected {exp_n_ports} ports in MES {mes_obj.mes_node_type_key} node")

    # Create the e-JSON dict, containing common data.
    ejson_obj = {
        "id": mes_obj.name,  # Using name instead of ID since the generated UID won't mean much.
        "type": type,
        "user_data": mes_obj.tags if mes_obj.tags is not None else {},
    }

    if type != "Node" and mes_obj.in_service is not None:
        ejson_obj["in_service"] = mes_obj.in_service

    # Annotate the original MES UID for traceability.
    ejson_obj["user_data"]["mes_uid"] = mes_obj.uid

    # Add the MES tags to the e-JSON user_data.
    if mes_obj.tags is not None:
        ejson_obj["user_data"].update(mes_obj.tags)

    return ejson_obj


def _mes_electrical_bus_to_ejson_node(mes_obj: ElectricalBus) -> dict:
    """Convert a MES ElectricalBus to an e-JSON Node dict

    Args:
        mes_obj: Input MES ElectricalBus

    Returns:
        e-JSON Node dict
    """

    # Initialise the e-JSON object with common fields.
    ejson_obj = _init_ejson_obj_from_mes(mes_obj, "Node", None)

    ejson_obj["phs"] = [p.name for p in mes_obj.phases]

    if mes_obj.v_base is not None:
        ejson_obj["v_base"] = mes_obj.v_base[0]

    return ejson_obj


def _mes_electrical_grid_to_ejson_infeeder(mes_obj: ElectricalGrid) -> dict:
    """Convert a MES ElectricalGrid to an e-JSON Infeeder dict

    Args:
        mes_obj: Input MES ElectricalGrid

    Returns:
        e-JSON Infeeder dict
    """

    # Initialise the e-JSON object with common fields.
    ejson_obj = _init_ejson_obj_from_mes(mes_obj, "Infeeder", 1)

    if mes_obj.v_setpoint is not None:
        ejson_obj["v_setpoint"] = mes_obj.v_setpoint[0]

    # Max current / apparent power
    if mes_obj.rating_a is not None:
        ejson_obj["i_max"] = mes_obj.rating_a
    elif mes_obj.rating_va is not None:
        warning("Using infeeder VA rating along with voltage setpoint to calculate e-JSON i_max")
        ejson_obj["i_max"] = mes_obj.rating_va / mes_obj.v_setpoint

    return ejson_obj


def _mes_electrical_line_to_ejson_line(mes_obj: ElectricalLine) -> dict:
    """Convert a MES ElectricalLine to an e-JSON Line dict

    Args:
        mes_obj: Input MES ElectricalLine

    Returns:
        e-JSON Line dict
    """

    # Initialise the e-JSON object with common fields.
    ejson_obj = _init_ejson_obj_from_mes(mes_obj, "Line", 2)

    # Impedance
    z: list[float] | None = [mes_obj.impedance_r, mes_obj.impedance_x]
    if any(x is None for x in z):
        z = None
    else:
        z = [z[0][0], z[1][0]]

    z0: list[float] | None = [mes_obj.impedance_r0, mes_obj.impedance_x0]
    if any(x is None for x in z0):
        z0 = None
    else:
        z0 = [z0[0][0], z0[1][0]]

    if z is not None:
        ejson_obj["z"] = z

    if z0 is not None:
        ejson_obj["z0"] = z

    if mes_obj.length is not None:
        ejson_obj["length"] = mes_obj.length[0]
    else:
        # If length is missing, assume a default of 1, which makes the impedance
        # an absolute rather than per-length impedance.
        ejson_obj["length"] = 1.0

    # Max current/apparent power.
    if mes_obj.rating_a is not None:
        ejson_obj["i_max"] = mes_obj.rating_a[0]
    elif mes_obj.rating_va is not None:
        raise NotImplementedError("setting e-JSON line rating based on MES VA rating is not implemented")

    return ejson_obj


def _mes_power_transformer_to_ejson_transformer(mes_obj: PowerTransformer) -> dict:
    """Convert a MES PowerTransformer to an e-JSON Transformer dict

    Args:
        mes_obj: Input MES PowerTransformer

    Returns:
        e-JSON Transformer dict
    """

    # Initialise the e-JSON object with common fields.
    ejson_obj = _init_ejson_obj_from_mes(mes_obj, "Transformer", 2)

    if mes_obj.v_nom is not None:
        vwb = mes_obj.v_nom[0]
        ejson_obj["v_winding_base"] = list(vwb)
        # TODO: MES doesn't currently model the ratio separately from the nominal voltages, so derive the
        # ratio from the voltages. This may result in a change in the ratio during an e-JSON -> MES -> e-JSON round
        # trip.
        ejson_obj["nom_turns_ratio"] = [vwb[0] / vwb[1], 0.0]
    else:
        raise ValueError("MES transformer is missing v_nom")

    if mes_obj.vector_group is not None:
        ejson_obj["vector_group"] = str(mes_obj.vector_group.name).lower()
    else:
        raise ValueError("MES transformer is missing its vector group")

    # We're expecting an apparent power rating, not a current rating.
    if mes_obj.rating_a is not None:
        raise ValueError("unexpected MES current rating for transformer")

    # Apparent power rating, stored for guessing the impedance.
    if mes_obj.rating_va is not None:
        rating_va = mes_obj.rating_va[0]
        ejson_obj["s_max"] = rating_va
    else:
        rating_va = 100.0  # Default value, just for calculating z_s.

    # Make a guess for the series impedance. We assume 5% impedance and x/r = 3.0.
    # With that x/r, x_s ~ |z_s| is near enough
    x_s = 0.05 * vwb[1] ** 2 / rating_va
    r_s = x_s / 3.0
    ejson_obj["z_s"] = [x_s, r_s]

    return ejson_obj


def _mes_electrical_load_to_ejson_load(mes_obj: ElectricalLoad) -> dict:
    """Convert a MES ElectricalLoad to an e-JSON Load dict

    Args:
        mes_obj: Input MES ElectricalLoad

    Returns:
        e-JSON Load dict
    """

    # Initialise the e-JSON object with common fields.
    ejson_obj = _init_ejson_obj_from_mes(mes_obj, "Load", 1)

    # Load complex power
    if mes_obj.s_nominal is not None:
        stot_re, stot_im = _cplx_to_list(mes_obj.s_nominal[0])
        n_phs = len(mes_obj.ports[0].phases)
        ejson_obj["s"] = [[stot_re / n_phs, stot_im / n_phs] for _ in range(n_phs)]

    # Wiring
    mes_wiring = mes_obj.wiring
    if mes_wiring is None:
        warning("convert mes load -> ejson load: wiring is missing, assuming wye")
        ejson_wiring = "wye"
    elif mes_wiring == Wiring.Delta:
        ejson_wiring = "delta"
    else:
        ejson_wiring = "wye"

    ejson_obj["wiring"] = ejson_wiring

    return ejson_obj


_mes_to_ejson_function_map: Dict[Type[Asset], Callable[[Asset], dict]] = {
    ElectricalBus: _mes_electrical_bus_to_ejson_node,
    ElectricalGrid: _mes_electrical_grid_to_ejson_infeeder,
    ElectricalLine: _mes_electrical_line_to_ejson_line,
    PowerTransformer: _mes_power_transformer_to_ejson_transformer,
    ElectricalLoad: _mes_electrical_load_to_ejson_load,
}


def _mes_node_to_ejson_comp(mes_node: Asset) -> dict:
    """Convert a MES Asset to an e-JSON component dict

    Args:
        mes_obj: Input MES Assset

    Returns:
        e-JSON Load dict
    """

    mes_node_type: Union[None, Type[Asset]] = None
    for mes_node_type_key in _mes_to_ejson_function_map.keys():
        if isinstance(mes_node, mes_node_type_key):
            mes_node_type = mes_node_type_key
            break

    if mes_node_type not in _mes_to_ejson_function_map.keys():
        raise ValueError(f"node: {mes_node.name} of type {mes_node_type} is not a child class of any MES Asset.")

    ejson_obj = _mes_to_ejson_function_map[mes_node_type](mes_node)

    return ejson_obj
