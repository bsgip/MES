import matplotlib.pyplot as plt
import networkx as nx

from mes.domain.base import Asset
from mes.domain.commodity_transformer import (
    Chiller,
    HeatPump,
    Inverter,
    MultiCommodityBus,
    PartitionedMultiCommodityBus,
)
from mes.domain.electrical import (
    PV,
    ElectricalBus,
    ElectricalGrid,
    ElectricalLine,
    ElectricalLoad,
    ElectricBattery,
    EVCharger,
    PowerTransformer,
)


def plot_graph(
    graph: nx.Graph,
    short_names: bool = False,
    defined_names: bool = False,
    colors: dict[type[Asset], str] = None,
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
