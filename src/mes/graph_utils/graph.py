import enum
from copy import deepcopy
from typing import Callable

import networkx as nx

from mes.domain.base import Asset, Connection, DomainObject


def do_not_alter_mes_object(mes_object: DomainObject, **kwargs):
    """Do not alter the mes_object that is included in the node attributes.

    Args:
        mes_object (DomainObject): The mes_object not to be altered

    Returns:
        mes_object (DomainObject): Unaltered mes_object
    """

    return mes_object


def drop_mes_object_attributes_not_in_attrs_to_keep(
    mes_object: DomainObject,
    attrs_to_keep: list[str],
):
    """Returns a new 'mes_object'-like object with only specified mes_object attributes.

    Args:
        mes_object (DomainObject): The mes_object not to be altered.
        attrs_to_keep (list[str]): The names of the attributes to be retained in the new object.

    Returns:
        graph_mes_object (DomainObject): A deepcopy of the mes_object with only specified attributes.
    """

    graph_mes_object = deepcopy(mes_object)

    for attr in dict(graph_mes_object).keys():
        if attr not in attrs_to_keep:
            delattr(graph_mes_object, attr)

    return graph_mes_object


def _mes_nodes_to_graph_nodes(
    graph: nx.MultiDiGraph | nx.MultiGraph,
    mes_object_callable: Callable,
    mes_node_name_to_node_map: dict[str, Asset],
    ignore: list[Asset] | None = None,
    nodes_include_mes_objects: bool = True,
    attrs_to_keep: list[str] | None = None,
) -> nx.MultiDiGraph | nx.MultiGraph:

    if nodes_include_mes_objects:
        if ignore is not None:
            graph.add_nodes_from(
                (
                    node_name,
                    dict(
                        mes_object=mes_object_callable(
                            node, attrs_to_keep=attrs_to_keep
                        )
                    ),
                )
                for node_name, node in mes_node_name_to_node_map.items()
                if node not in ignore
            )
        else:
            graph.add_nodes_from(
                (
                    node_name,
                    dict(
                        mes_object=mes_object_callable(
                            asset, attrs_to_keep=attrs_to_keep
                        )
                    ),
                )
                for node_name, asset in mes_node_name_to_node_map.items()
            )
    else:
        if attrs_to_keep is None:
            graph.add_nodes_from(
                (
                    node_name,
                    {attr: getattr(asset, attr) for attr in asset.__dict__.keys()},
                )
                for node_name, asset in mes_node_name_to_node_map.items()
            )
        else:
            graph.add_nodes_from(
                (
                    node_name,
                    {
                        attr_to_keep: getattr(asset, attr_to_keep)
                        for attr_to_keep in attrs_to_keep
                    },
                )
                for node_name, asset in mes_node_name_to_node_map.items()
            )

    return graph


def _mes_connections_to_graph_edges(
    graph: nx.MultiDiGraph | nx.MultiGraph,
    mes_connections: list[Connection],
    ignore: list[Asset] | None = None,
    is_directed: bool = True,
    edges_include_mes_objects: bool = True,
    edges_include_identifier: bool = False,
) -> nx.MultiDiGraph | nx.MultiGraph:

    if is_directed:
        connections = _generate_connection_list_for_graph(
            mes_connections,
            ignore=ignore,
            edges_include_mes_objects=edges_include_mes_objects,
            edges_include_identifier=edges_include_identifier,
        )
        graph.add_edges_from(connections)
    else:
        connections = []
        counter = 0
        for connection in mes_connections:
            if edges_include_identifier:
                connections.append(
                    (
                        connection.asset1.name,
                        connection.asset2.name,
                        (connection.asset1.commodity, counter),
                        dict(mes_object=connection),
                    )
                    if edges_include_mes_objects
                    else (
                        connection.asset1.name,
                        connection.asset2.name,
                        (connection.asset1.commodity, counter),
                        {},
                    )
                )
            else:
                connections.append(
                    (
                        connection.asset1.name,
                        connection.asset2.name,
                        dict(mes_object=connection),
                    )
                    if edges_include_mes_objects
                    else (
                        connection.asset1.name,
                        connection.asset2.name,
                        {},
                    )
                )
        counter += 1
        graph.add_edges_from(connections)

    return graph


def mes_nodes_and_connections_to_graph(
    mes_node_name_to_node_map: dict[str, Asset],
    mes_connections: list[Connection],
    ignore: list[Asset] | None = None,
    is_directed: bool = True,
    nodes_include_mes_objects: bool = True,
    attrs_to_keep: list[str] | None = None,
    edges_include_mes_objects: bool = True,
    edges_include_identifier: bool = False,
    include_distance_to_origin: bool = False,
) -> nx.MultiDiGraph | nx.MultiGraph:
    """Construct a networkx MultiGraph object from a MESNetwork object.

    MESNetwork nodes are converted to networkx nodes. MESNetwork connections are converted to networkx edges. MESNetwork
    ports are not explicitly converted.

    The name of the nodes is conserved during conversion. The tuple (asset1.name, asset2.name, (asset1.commodity, i))
    is used for the identifier of each edge, where i is an iterator of the edge number. The MESNetwork node/connection
    object is stored in the "mes_object" key in the attributes of the networkx node/edge.

    is_directed determines if the graph is directed or not. If it is directed, commodity flow is guaranteed to be
    preserved to the graph object, as well as back from the graph object to a MESNetwork using to_mes_network(). If
    it is not directed, this cannot be guaranteed. is_directed = False is intended to be used primarily for the
    production of figures.

    Args:
        mes_node_name_to_node_map: A dictionary containing the mapping of each asset name to each asset object.
        mes_connections: A list containing all Connection objects.
        ignore: List of Assets to ignore in the construction of the graph.
        is_directed: Is the output graph to be directed (True) or not (False). If True, connections in plots of the
            graph will have arrowheads signifying flow direction. If False, there will be no arrowheads.
        nodes_include_mes_object: Include the mes_object in the node. If True, all mes_object attributes are
            included if attrs_to_keep is None, whereas a subset of attributes will be included if attrs_to_keep is a
            list of strings of those attributes. This helps with issues such as pydot struggling when plotting networkx
            graphs with large amounts of additional attributes on nodes.
        attrs_to_keep: A list str of mes_object (Asset) attributes that may be associated with the networkx Node
            object. If None (default), all attributes will be included. If nodes_include_mes_object is True, then
            attrs_to_keep will be kept as an attribute of the mes_object. If nodes_include_mes_object is False, then
            attrs_to_keep will insert the attribute directly into the node dictionary (not via the mes_object
            attribute).
        edges_include_mes_objects: Include the mes_object in the networkx.MultiDiGraph edge? If False, the
            graph cannot be translated back to a MESNetwork. pydot has issues when plotting networkx graphs with
            large amounts of additional attributes on edges, setting to False helps with this.

    Returns:
        graph: Converted networkx graph object.
    """

    # Define the type of graph to be used
    if is_directed:
        graph = nx.MultiDiGraph()
    else:
        graph = nx.MultiGraph()

    # Set the callable to use for mes_object handling
    if nodes_include_mes_objects:
        if attrs_to_keep is None:
            mes_object_callable = do_not_alter_mes_object
        else:
            mes_object_callable = drop_mes_object_attributes_not_in_attrs_to_keep

    # Add nodes to the graph
    graph = _mes_nodes_to_graph_nodes(
        graph=graph,
        mes_object_callable=mes_object_callable,
        mes_node_name_to_node_map=mes_node_name_to_node_map,
        ignore=ignore,
        nodes_include_mes_objects=nodes_include_mes_objects,
        attrs_to_keep=attrs_to_keep,
    )

    # Add edges to the graph
    graph = _mes_connections_to_graph_edges(
        graph=graph,
        mes_connections=mes_connections,
        ignore=ignore,
        is_directed=is_directed,
        edges_include_mes_objects=edges_include_mes_objects,
        edges_include_identifier=edges_include_identifier,
    )

    if include_distance_to_origin:
        distance_to_origin = _distance_to_origin_map(graph=graph)
        for node_name, distance in distance_to_origin.items():
            graph.nodes[node_name]["distance_to_origin"] = distance

    return graph


class ConnectionFlowDirection(str, enum.Enum):
    """Possible flow directions between ports in a connection."""

    P1_to_P2 = "port1_to_port2"
    P2_to_P1 = "port2_to_port1"
    Bidirectional = "bidirectional"


def _get_connection_direction(connection: Connection) -> ConnectionFlowDirection:
    """Determine the commodity flow direction of a MESNetwork.Connection object.

    All possible flow combinations and required changes:
    connection.p1  |  connection.p2
    # No changes required
    export -> import
    both -> import
    export -> both
    # Change required: Swap order
    import <- export
    both <- export
    import <- both
    # Change required: duplicate connection and swap order on duplicate.
    both <-> both

    Args:
        connection: A MESNetwork connection object.
        include_mes_objects: Include the mes_object in the networkx node and connections? If False,
            the graph cannot be translated back to a MESNetwork.

    Returns:
        ConnectionFlowDirection: An enum of the flow direction.
    """

    if (connection.p1.flow_direction == 1) or (connection.p2.flow_direction == 2):
        return ConnectionFlowDirection.P2_to_P1
    elif (connection.p1.flow_direction == 2) or (connection.p2.flow_direction == 1):
        return ConnectionFlowDirection.P1_to_P2
    else:
        return ConnectionFlowDirection.Bidirectional


def _create_edge(
    connection: Connection,
    asset1: Asset,
    asset2: Asset,
    edges_include_mes_objects: bool,
    edges_include_identifier: bool,
    counter: int,
    drop_edge: bool = False,
):
    if not drop_edge:
        if edges_include_identifier:
            output_connection = (
                asset1.name,
                asset2.name,
                (connection.p1.commodity, counter),
                dict(mes_object=connection) if edges_include_mes_objects else {},
            )
        else:
            if edges_include_mes_objects:
                output_connection = (
                    asset1.name,
                    asset2.name,
                    dict(mes_object=connection),
                )
            else:
                output_connection = (asset1.name, asset2.name)
    else:
        if edges_include_identifier:
            output_connection = (
                asset1.name,
                asset2.name,
                (connection.p1.commodity, counter),
                dict(mes_object=connection, drop=True)
                if edges_include_mes_objects
                else dict(drop=True),
            )
        else:
            output_connection = (
                asset1.name,
                asset2.name,
                dict(mes_object=connection, drop=True)
                if edges_include_mes_objects
                else dict(drop=True),
            )

    return output_connection


def _generate_connection_list_for_graph(
    connections: list[Connection],
    ignore: list[Asset] | None,
    edges_include_mes_objects: bool = True,
    edges_include_identifier: bool = False,
) -> list[tuple]:
    """Encode the asset flow of each Connection object in a MESNetwork into the ordering of assets
    and ports.

    This method is to be used only to aid the generation of directional edges of MultiDiGraphs.
    Edges in these graphs can only have one direction (ie. they cannot be bidirectional edges) and
    the order of adding assets/ports defines the directionality of edge. This method ensures
    ordering matches commodity flow direction. Connections with flow_direction of both are handled
    by duplicating the edge and reversing direction.

    The key tuple of the edge is (commodity, i) where i is a unique id for each edge. This helps
    with handling parallel edges.

    Args:
        connections: List of Connection objects to have attributes ordered correctly for edge
            creation in a nx.MultiDiGraph object.
        ignore: Ignore any assets when determining connections?
        edges_include_mes_objects: Include the mes_object in the edge? If False, the
            graph cannot be translated back to a MESNetwork.

    Returns:
        output_connections: List of tuples like
        (asset.name, asset.name, (asset.commodity, i), dict(mes_object=connection) for
            edge creation in a nx.MultiDiGraph object.
    """

    output_connections = []
    counter = 0

    # Check flow direction of all the connection objects in the MESNetwork
    for connection in connections:
        # Check for connections to ignore
        if ignore is not None:
            if (connection.asset1 in ignore) or (connection.asset2 in ignore):
                continue

        direction: ConnectionFlowDirection = _get_connection_direction(connection)

        if direction == ConnectionFlowDirection.P2_to_P1:
            # Reverse direction
            output_connection = _create_edge(
                connection=connection,
                asset1=connection.asset2,
                asset2=connection.asset1,
                edges_include_mes_objects=edges_include_mes_objects,
                edges_include_identifier=edges_include_identifier,
                counter=counter,
            )
            output_connections.append(output_connection)
            counter += 1

        elif direction == ConnectionFlowDirection.P1_to_P2:
            output_connection = _create_edge(
                connection=connection,
                asset1=connection.asset1,
                asset2=connection.asset2,
                edges_include_mes_objects=edges_include_mes_objects,
                edges_include_identifier=edges_include_identifier,
                counter=counter,
            )
            output_connections.append(output_connection)
            counter += 1

        elif direction == ConnectionFlowDirection.Bidirectional:
            # Split bidirectional flow into one P1_to_P2 flow and one P2_to_P1 flow
            output_connection_1 = _create_edge(
                connection=connection,
                asset1=connection.asset1,
                asset2=connection.asset2,
                edges_include_mes_objects=edges_include_mes_objects,
                edges_include_identifier=edges_include_identifier,
                counter=counter,
            )
            output_connections.append(output_connection_1)
            counter += 1

            output_connection_2 = _create_edge(
                connection=connection,
                asset1=connection.asset2,
                asset2=connection.asset1,
                edges_include_mes_objects=edges_include_mes_objects,
                edges_include_identifier=edges_include_identifier,
                drop_edge=True,
                counter=counter,
            )
            output_connections.append(output_connection_2)
            counter += 1

    return output_connections


def _distance_to_origin_map(graph: nx.DiGraph | nx.MultiDiGraph) -> dict[str, int]:
    """Generates a dictionary of the distance to the origin node for each networkx node.

    Returns:
        dict[str, int]: The networkx node name to distance map

    Raises:
        TypeError: If graph is not a directed graph (including MultiDiGraph).
    """

    if isinstance(graph, nx.DiGraph):
        topoligical_generations = [
            sorted(generation) for generation in nx.topological_generations(graph)
        ]

        i = 0
        distance_to_origin_map = {}
        for generation in topoligical_generations:
            for node in generation:
                distance_to_origin_map[node] = i
            i += 1

    else:
        raise TypeError("Graph is not directed")

    return distance_to_origin_map
