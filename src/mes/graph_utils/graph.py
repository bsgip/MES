from typing import List

import matplotlib.pyplot as plt
import networkx as nx

from mes.domain.base import Connection
from mes.network import MESNetwork


def from_mes_network(mes_network: MESNetwork) -> nx.MultiGraph:
    """Construct a networkx MultiGraph object from a MESNetwork object.

    MESNetwork nodes are converted to networkx nodes. MESNetwork connections are converted to
    networkx edges. MESNetwork ports are not explicitly converted.

    The name of the node will be used as the name of the node. The tuple asset1 and asset2 of the
    connection is used as the name from the edge. The MESNetwork node/connection object is stored in
    the "obj" key in the attributes of the networkx node/edge.

    Args:
        mes_network: The MESNetwork object to be converted to a networkx graph object.

    Returns:
        graph: Converted networkx graph object.

    """
    graph = nx.MultiDiGraph()
    graph.add_nodes_from((k, dict(obj=v)) for k, v, in mes_network.nodes_name_dict.items())
    graph.add_edges_from(
        [
            (connection.asset1.name, connection.asset2.name, connection.p1.commodity, dict(obj=connection))
            for connection in _prepare_mes_network_connections_directions(mes_network.connections)
        ]
    )

    return graph


def to_mes_network(graph: nx.MultiGraph) -> MESNetwork:
    """Convert a networkx graph object to a MESNetwork object.

    Attributes of the nodes and edges of the networkx graph need to be valid MESNetwork objects.

    Args:
        graph: A networkx graph object to be converted.

    Returns:
        netw: Converted MESNetwork object.

    """
    netw = MESNetwork(
        nodes=[graph.nodes[node]["obj"] for node in graph.nodes],
        connections=[graph.edges[edge]["obj"] for edge in graph.edges],
    )

    return netw


def plot_graph(graph: nx.Graph, short_names: bool = False):
    """Displays simple plot of the networkx graph object.

    Args:
        graph: The networkx graph object to plot.
        short_names: Use long names (False) or short names (True) for nodes.

    Returns:
        None

    """

    if short_names:
        node_labels = {node: graph.nodes[node]["obj"].object_type_id() for node in graph.nodes}
    else:
        node_labels = {k: k for k in graph.nodes}
    nx.draw_networkx(graph, labels=node_labels, with_labels=True)
    ax = plt.gca()
    ax.margins(0.20)
    plt.axis("off")
    plt.show()


def _prepare_mes_network_connections_directions(connections: List[Connection]) -> List[Connection]:
    """Encode the asset flow of each Connection object in a MESNetwork into the ordering of assets
    and ports.

    This method is to be used only to aid the generation of directional edges of MultiDiGraphs.
    Edges in these graphs can only have one direction (ie. they cannot be bidirectional edges) and
    the order of adding assets/ports defines the directionality of edge. This method ensures
    ordering matches commodity flow direction.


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
        connections: List of Connection objects to have attributes ordered correctly for edge
        creation in a nx.MultiDiGraph object.

    Returns:
        connections: List of updated Connection objects that have attributes ordered correctly for
            edge creation in a nx.MultiDiGraph object.
    """
    connections_to_add = []

    # Go through all the connection objects in the MESNetwork
    for connection in connections:
        # If flow direction is from p1 to p0, flip
        if (connection.p1.flow_direction == 1) or (connection.p2.flow_direction == 2):
            connection.asset1, connection.asset2 = connection.asset2, connection.asset1
            connection.p1, connection.p2 = connection.p2, connection.p1
        # if flow direction is from p0 to p1, do nothing
        elif (connection.p1.flow_direction == 2) or (connection.p2.flow_direction == 1):
            pass
        # if both flow directions are possible (ie. two both ports), remove both and create two
        # directional connections
        else:
            # Copy the existing connection
            connection_to_add = connection.copy()

            # Swap around assets and ports and append to list
            connection_to_add.asset1, connection_to_add.asset2 = connection_to_add.asset2, connection_to_add.asset1
            connection_to_add.p1, connection_to_add.p2 = connection_to_add.p2, connection_to_add.p1
            connections_to_add.append(connection_to_add)

    connections = connections + connections_to_add

    return connections
