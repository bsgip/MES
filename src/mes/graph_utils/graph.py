import matplotlib.pyplot as plt
import networkx as nx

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
    graph = nx.MultiGraph()
    graph.add_nodes_from((k, dict(obj=v)) for k, v, in mes_network.nodes_name_dict.items())
    graph.add_edges_from(
        [
            (connection.asset1.name, connection.asset2.name, connection.p1.commodity, dict(obj=connection))
            for connection in mes_network.connections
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
