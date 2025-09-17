import enum
from typing import Dict, List, Optional, Type, Union

import matplotlib.pyplot as plt
import networkx as nx

from mes.domain.base import Asset, Connection
from mes.domain.commodity_transformer import (
    Chiller,
    HeatPump,
    Inverter,
    MultiCommodityBus,
    PartitionedMultiCommodityBus,
)
from mes.domain.electrical import (  # SmartHotWater,
    PV,
    ElectricalBus,
    ElectricalGrid,
    ElectricalLine,
    ElectricalLoad,
    ElectricBattery,
    EVCharger,
    PowerTransformer,
)
from mes.network import MESNetwork


def from_mes_network(
    mes_network: MESNetwork,
    ignore: Optional[List[Asset]] = None,
    is_directed: bool = True,
    nodes_include_mes_objects: bool = True,
    edges_include_mes_objects: bool = True,
) -> Union[nx.MultiDiGraph, nx.MultiGraph]:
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
        nodes_include_mes_objects: Include the mes_object in the networkx node? If False, the graph cannot be
            translated back to a MESNetwork.
        edges_include_mes_objects: Include the mes_object in the networkx edge? If False, the graph cannot be
            translated back to  a MESNetwork.

    Returns:
        graph: Converted networkx graph object.

    """
    # Define the type of graph to be used
    if is_directed:
        graph = nx.MultiDiGraph()
    else:
        graph = nx.MultiGraph()

    # Add nodes to the graph
    if ignore is not None:
        graph.add_nodes_from(
            (node_name, dict(mes_object=node) if nodes_include_mes_objects else None)
            for node_name, node, in mes_network.get_node_name_to_node_mapping().items()
            if node not in ignore
        )
    else:
        graph.add_nodes_from(
            (node_name, dict(mes_object=asset) if nodes_include_mes_objects else None)
            for node_name, asset, in mes_network.get_node_name_to_node_mapping().items()
        )

    # Add edges to the graph
    if is_directed:
        connections = _generate_connection_list_for_graph(
            mes_network.connections,
            ignore=ignore,
            include_mes_objects=edges_include_mes_objects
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
                    dict(mes_object=connection) if edges_include_mes_objects else None,
                )
            )
        counter += 1
        graph.add_edges_from(connections)

    return graph


def to_mes_network(graph: nx.MultiDiGraph) -> MESNetwork:
    """Convert a networkx graph object to a MESNetwork object.

    Attributes of the nodes and edges of the networkx graph need to be valid MESNetwork objects.

    Args:
        graph: A networkx graph object to be converted.

    Returns:
        network: Converted MESNetwork object.

    """
    # Ensure this only works on directed graphs for now.
    if not isinstance(graph, nx.MultiDiGraph):
        raise TypeError("Graph needs to be directed to ensure flow direction is preserved.")

    # Ensure edges are sorted
    sorted_edges_keys = sorted(list(graph.edges.keys()), key=lambda key: key[2][1])
    sorted_edges = [graph.edges[edge] for edge in sorted_edges_keys]

    # Add check to ensure graph contains mes_objects. If not, raise error.
    if "mes_object" in graph.nodes[list(graph.nodes)[0]]:
        # Create MESNetwork object
        network = MESNetwork(
            nodes=[graph.nodes[node]["mes_object"] for node in graph.nodes],
            connections=[edge["mes_object"] for edge in sorted_edges if "drop" not in edge],
        )
    else:
        raise KeyError("The graph does not contain mes_objects.")

    return network


def plot_graph(
    graph: nx.Graph,
    short_names: bool = False,
    defined_names: bool = False,
    colors: Dict[Type[Asset], str] = None,
) -> None:
    """Displays simple plot of the networkx graph object.

    Args:
        graph: The networkx graph object to plot.
        short_names: Use long names (False) or short names (True) for nodes.
        defined_names: If True, the node.name is used as node labels.
        colors: Input a custom color scheme for nodes.

    Returns:
        None

    """
    if short_names and defined_names:
        raise ValueError("short_names and defined_names both can't be True.")

    if colors is None:
        colors = {
            ElectricalBus: "blue",
            ElectricalLine: "lightblue",
            ElectricalGrid: "purple",
            PowerTransformer: "red",
            ElectricalLoad: "green",
            PV: "yellow",
            EVCharger: "orange",
            ElectricBattery: "pink",
            # SmartHotWater: "gray",
            Inverter: "lightgreen",
            HeatPump: "tomato",
            Chiller: "cornflowerblue",
            MultiCommodityBus: "mediumvioletred",
            PartitionedMultiCommodityBus: "mediumorchid",
        }

    if short_names:
        node_labels = {node: graph.nodes[node]["mes_object"].object_type_id() for node in graph.nodes}
    elif defined_names:
        node_labels = {node: graph.nodes[node]["mes_object"].name for node in graph.nodes}
    else:
        node_labels = {k: k for k in graph.nodes}
    nx.draw_networkx(
        graph,
        labels=node_labels,
        with_labels=True,
        pos=nx.kamada_kawai_layout(graph),
        node_color=[colors.get(type(graph.nodes[_n]["mes_object"]), "grey") for _n in graph.nodes],
    )
    ax = plt.gca()
    ax.margins(0.20)
    plt.axis("off")
    plt.show()


def plot_state_graph(
    graph,
    node_labels: dict[str, str] | None = None,
    node_colors: list[str] | list[tuple[float, float, float]] | None = None,
    pos: dict[str, list[float, float]] | None = None,
) -> None:
    """Plots the networkx.MultiGraph of the StateNetwork object.

    Returns:
        None

    """
    if node_labels is None:
        node_labels = {k: k for k in graph.nodes}

    if node_colors is None:
        node_colors = "#1f78b4"

    if pos is None:
        pos = nx.kamada_kawai_layout(graph)

    nx.draw_networkx(
        graph,
        labels=node_labels,
        with_labels=True,
        pos=pos,
        node_color=node_colors,
        edge_color="gray",
    )
    ax = plt.gca()
    ax.margins(0.20)
    plt.axis("off")
    plt.show()


def _generate_connection_list_for_graph(
    connections: List[Connection],
    ignore: Union[List[Asset], None],
    include_mes_objects: bool = True,
) -> List[tuple]:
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
        include_mes_objects: Include the mes_object in the networkx node and connections? If False,
            the graph cannot be translated back to a MESNetwork.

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
                dict(mes_object=connection) if include_mes_objects else None,
            )
            output_connections.append(output_connection)
            counter += 1

        elif direction == ConnectionFlowDirection.P1_to_P2:
            output_connection = (
                connection.asset1.name,
                connection.asset2.name,
                (connection.p1.commodity, counter),
                dict(mes_object=connection) if include_mes_objects else None,
            )
            output_connections.append(output_connection)
            counter += 1

        elif direction == ConnectionFlowDirection.Bidirectional:
            # Split bidirectional flow into one P1_to_P2 flow and one P2_to_P1 flow
            output_connection_1 = (
                connection.asset1.name,
                connection.asset2.name,
                (connection.p1.commodity, counter),
                dict(mes_object=connection) if include_mes_objects else None,
            )
            output_connections.append(output_connection_1)
            counter += 1

            output_connection_2 = (
                connection.asset2.name,
                connection.asset1.name,
                (connection.p1.commodity, counter),
                dict(mes_object=connection, drop=True) if include_mes_objects else None,
            )
            output_connections.append(output_connection_2)
            counter += 1

    return output_connections
