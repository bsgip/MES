import enum
from copy import deepcopy

import networkx as nx

from mes.domain.base import Asset, Connection, DomainObject
from mes.network import MESNetwork


def do_not_alter_mes_object(mes_object: DomainObject):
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


def from_mes_network(
    mes_network: MESNetwork,
    ignore: list[Asset] = None,
    is_directed: bool = True,
    nodes_include_mes_objects: bool = True,
    attrs_to_keep: list[str] | None = None,
    directed_edges_include_mes_objects: bool = True,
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
        mes_network: The MESNetwork object to be converted to a networkx graph object.
        ignore: List of Assets to ignore in the construction of the graph.
        is_directed: Is the output graph to be directed (True) or not (False). If True, connections in plots of the
            graph will have arrowheads signifying flow direction. If False, there will be no arrowheads.
        nodes_include_mes_object: Include all attributes of the mes_object? If True, all mes_object attributes are
            included. If False, a subset of attributes may be included using attrs_to_keep. pydot has issues
            when plotting networkx graphs with large amounts of additional attributes on nodes, setting to False
            helps with this. If True, the entire mes_object will be included, and attrs_to_keep must be None.
        attrs_to_keep: A list str of mes_object (Asset) attributes that may be associated with the networkx Node
            object. Must be None if nodes_include_mes_objects is True.
        directed_edges_include_mes_objects: Include the mes_object in the networkx.MultiDiGraph edge? If False, the
            graph cannot be translated back to a MESNetwork. pydot has issues when plotting networkx graphs with
            large amounts of additional attributes on edges, setting to False helps with this.

    Returns:
        graph: Converted networkx graph object.
    """

    # If nodes_include_mes_objects is True, attrs_to_keep should be None
    if nodes_include_mes_objects and (attrs_to_keep is not None):
        raise ValueError("If nodes_include_mes_objects is True, attrs_to_keep must be None")

    # If nodes_include_mes_objects is True, attrs_to_keep should be None
    if (not nodes_include_mes_objects) and (attrs_to_keep is None):
        raise ValueError("If nodes_include_mes_objects is False, attrs_to_keep must not be None")

    # Define the type of graph to be used
    if is_directed:
        graph = nx.MultiDiGraph()
    else:
        graph = nx.MultiGraph()

    # Set the callable to use for mes_object handling
    if nodes_include_mes_objects:
        mes_object_callable = do_not_alter_mes_object
    else:
        mes_object_callable = drop_mes_object_attributes_not_in_attrs_to_keep

    # Add nodes to the graph
    if ignore is not None:
        graph.add_nodes_from(
            (node_name, dict(mes_object=mes_object_callable(node)))
            for node_name, node, in mes_network.get_node_name_to_node_mapping().items()
            if node not in ignore
        )
    else:
        graph.add_nodes_from(
            (node_name, dict(mes_object=mes_object_callable(asset)))
            for node_name, asset, in mes_network.get_node_name_to_node_mapping().items()
        )

    # Add edges to the graph
    if is_directed:
        connections = _generate_connection_list_for_graph(
            mes_network.connections,
            ignore=ignore,
            directed_edges_include_mes_objects=directed_edges_include_mes_objects,
        )
        graph.add_edges_from(connections)
    else:
        connections = []
        counter = 0
        for connection in mes_network.connections:
            connections.append(
                (
                    connection.asset1.name,
                    connection.asset2.name,
                    (connection.asset1.commodity, counter),
                    dict(mes_object=connection),
                )
            )
        counter += 1
        graph.add_edges_from(connections)

    return graph


def check_graph_contains_mes_object_data(graph: nx.MultiGraph | nx.MultiDiGraph) -> None:
    """Checks a networkx MultiGraph or MultiDiGraph for mes_object node and edge data.

    Args:
        graph (nx.MultiGraph | nx.MultiDiGraph): The networkx graph to check.

    Raises:
        KeyError: If "mes_object" not found in graph.nodes.data().
        ValueError: If the value of "mes_object" is None in graph.nodes.data().
        KeyError: If "mes_object" not found in graph.edges.data().
        ValueError: If the value of "mes_object" is None in graph.edges.data().
    """

    # Ensure there is information in the "mes_network" graph.nodes.data()
    for node_data in graph.nodes.data():
        if "mes_object" not in node_data[-1]:
            raise KeyError(f"The networkx graph node {node_data[0]} does not contain a 'mes_object' key.")
        if node_data[-1]["mes_object"] is None:
            raise ValueError(f"The networkx graph node {node_data[0]} contains no 'mes_object' information.")

    # Ensure there is information in the "mes_network" graph.edges.data()
    for edge_data in graph.edges.data():
        if "mes_object" not in edge_data[-1]:
            raise KeyError(f"The networkx graph edges {edge_data[0], edge_data[1]} do not contain 'mes_object' data.")
        if edge_data[-1]["mes_object"] is None:
            raise ValueError(
                f"The networkx graph edge {edge_data[0], edge_data[1]} contains no 'mes_object' information."
            )


def to_mes_network(graph: nx.MultiDiGraph) -> MESNetwork:
    """Convert a networkx graph object to a MESNetwork object.

    Attributes of the nodes and edges of the networkx graph need to be valid MESNetwork objects.

    Args:
        graph: A networkx graph object to be converted.

    Returns:
        mes_network: Converted MESNetwork object.
    """

    # Ensure this only works on directed graphs for now.
    if not isinstance(graph, nx.MultiDiGraph):
        raise TypeError("Graph needs to be directed to ensure flow direction is preserved.")

    # Check all the node and edge data is present
    check_graph_contains_mes_object_data(graph)

    # Ensure edges are sorted
    sorted_edges_keys = sorted(list(graph.edges.keys()), key=lambda key: key[2][1])
    sorted_edges = [graph.edges[edge] for edge in sorted_edges_keys]

    # Add check to ensure graph contains mes_objects. If not, raise error.
    # Create MESNetwork object
    mes_network = MESNetwork(
        nodes=[graph.nodes[node]["mes_object"] for node in graph.nodes],
        connections=[edge["mes_object"] for edge in sorted_edges if "drop" not in edge],
    )

    return mes_network


def _generate_connection_list_for_graph(
    connections: list[Connection],
    ignore: list[Asset] | None,
    directed_edges_include_mes_objects: bool = True,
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
        directed_edges_include_mes_objects: Include the mes_object in the edge? If False, the
            graph cannot be translated back to a MESNetwork.

    Returns:
        output_connections: List of tuples like
        (asset.name, asset.name, (asset.commodity, i), dict(mes_object=connection) for
            edge creation in a nx.MultiDiGraph object.
    """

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

    output_connections = []
    counter = 0

    # Check flow direction of all the connection objects in the MESNetwork
    for connection in connections:
        # Check for connections to ignore
        if ignore is not None:
            if (connection.asset1 in ignore) or (connection.asset2 in ignore):
                continue

        direction = _get_connection_direction(connection)

        if direction == ConnectionFlowDirection.P2_to_P1:
            # Reverse direction
            output_connection = (
                connection.asset2.name,
                connection.asset1.name,
                (connection.p1.commodity, counter),
                dict(mes_object=connection if directed_edges_include_mes_objects else None),
            )
            output_connections.append(output_connection)
            counter += 1

        elif direction == ConnectionFlowDirection.P1_to_P2:
            output_connection = (
                connection.asset1.name,
                connection.asset2.name,
                (connection.p1.commodity, counter),
                dict(mes_object=connection if directed_edges_include_mes_objects else None),
            )
            output_connections.append(output_connection)
            counter += 1

        elif direction == ConnectionFlowDirection.Bidirectional:
            # Split bidirectional flow into one P1_to_P2 flow and one P2_to_P1 flow
            output_connection_1 = (
                connection.asset1.name,
                connection.asset2.name,
                (connection.p1.commodity, counter),
                dict(mes_object=connection if directed_edges_include_mes_objects else None),
            )
            output_connections.append(output_connection_1)
            counter += 1

            output_connection_2 = (
                connection.asset2.name,
                connection.asset1.name,
                (connection.p1.commodity, counter),
                dict(mes_object=connection if directed_edges_include_mes_objects else None, drop=True),
            )
            output_connections.append(output_connection_2)
            counter += 1

    return output_connections
