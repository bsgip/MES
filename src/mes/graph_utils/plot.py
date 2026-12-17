import enum
from shutil import which

import networkx as nx
import plotly.graph_objects as go

from mes.domain.base import Asset
from mes.plotting_config import mes_network_plotting_config


class MissingExecutableError(Exception):
    pass


@enum.unique
class NetworkPlotLayoutType(str, enum.Enum):
    """The node coordinates in the network plot can be laid out in different ways.

    Attributes:
        AttributeTree: Layout is horizontally grouped by an attribute in the graph
        Default: Layout is ok for most networks.
        Energy: Layout minimised global energy function.
        Tree: Layout is a tree structure.
        Radial: Layout is concentrentic circles.
        Circles: Layout emphasis cyclic structures.
        Random: Layout is random.
        Default3D: A 3D layout that is ok for most networks.
        Energy3D: A 3D energy minimised structure.
        Random3D: A random 3D layout.
        Spectral3D: Nodes are positioned using the eigenvectors of the graph Laplacian in 3D.
        Spring3D: Nodes are attached by springs in 3D.
    """

    AttributeTree = "attribute_tree"
    Circles = "circles"
    Default = "default"
    Energy = "energy"
    Radial = "radial"
    Random = "random"
    Tree = "tree"
    Default3D = "default_3d"
    Energy3D = "energy_3d"
    Random3D = "random_3d"
    Spectral3D = "spectral_3d"
    Spring3D = "spring_3d"


def is_graphviz_installed() -> bool:
    """Returns True if Graphviz is installed on the current system, False if it isn't.

    Some network topology plotting layouts requires Graphviz to be installed on the system. On ubuntu this is done with
    apt-get install Graphviz. This function uses shutil.which to check for 'dot', the installation name of Graphviz.

    Returns:
        bool: True if Graphviz install. False if it is not install.
    """

    if which("dot") is None:
        return False
    else:
        return True


class Plotter:
    def __init__(
        self, graph: nx.Graph, plotting_config: dict = mes_network_plotting_config
    ) -> None:
        """Initialises Plotter for a given MESNetwork or StateNetwork

        Args:
            network: MESNetwork or StateNetwork instance
        """

        self.graph = graph
        self.plotting_config = plotting_config

    def plot(
        self,
        title: str = None,
        add_legend: bool = False,
        show_node_types: bool = False,
        show_node_names: bool = False,
        color_connection_point_type: bool = False,
        color_by_node_attribute: str | None = None,
        colorscale: str | None = None,
        template: str = "plotly_white",
        layout: callable = None,
        layout_options: dict[str, str] | None = None,
        is_3d_plot: bool = False,
    ) -> None:
        """Plot the network topology graph.

        Layouts include:
            - networkx.arf_layout
            - networkx.bipartite_layout
            - networkx.bfs_layout
            - networkx.circular_layout
            - networkx.forceatlas2_layout
            - networkx.kamada_kawai_layout (default)
            - networkx.planar_layout
            - networkx.random_layout
            - networkx.rescale_layout
            - networkx.rescale_layout_dict
            - networkx.shell_layout
            - networkx.spring_layout
            - networkx.spectral_layout
            - networkx.spiral_layout
            - networkx.multipartite_layout
        More information can be found at:
        https://networkx.org/documentation/stable/reference/drawing.html#module-networkx.drawing.layout

        Extra layouts if graphviz is installed (apt-get install graphviz):
            - networkx.nx_pydot.graphviz_layout
        More information can be found at:
        https://networkx.org/documentation/stable/reference/generated/networkx.drawing.nx_pydot.graphviz_layout.html

        Using layout_options, more graphviz layouts can be accessed with the "prog" key:
            - "dot"
            - "neato" (default if layout=networkx.nx_pydot.graphviz_layout)
            - "fdp"
            - "sfdp"
            - "circo"
            - "twopi"
            - "nop"
            - "nop2"
            - "osage"
            - "patchwork"
        Another key "root" can be specified, which is the name of the root node used by some graphviz layouts, most
        notably "twopi". In most cases the name of the root node will be "grid". More information can be found at:
        https://graphviz.org/docs/layouts/

        For 3D plots, the current functional layouts are:
            - networkx.forceatlas2_layout
            - networkx.kamada_kawai_layout (default)
            - networkx.random_layout
            - networkx.spring_layout
            - networkx.spectral_layout
        networkx.circular_layout works, but each point has the same z value, ie. all points lie on the same plane. No
        graphviz layouts are currently functional.
        """

        # TODO: add x,y to MES Asset to avoid generating new positions every time we need to plot
        if layout is None:
            if is_3d_plot:
                positions = self.plotting_config["default_layout_callable"](
                    self.graph, dim=3
                )
            else:
                positions = self.plotting_config["default_layout_callable"](self.graph)
        else:
            # Check that graphviz is installed on the system (ubuntu: apt-get install graphviz). If not, raise error.
            if layout == nx.nx_pydot.graphviz_layout:
                if not is_graphviz_installed():
                    raise MissingExecutableError(
                        "Graphviz executable not found. In ubuntu, please use 'sudo apt-get install graphviz' to "
                        "install graphviz. Please see https://www.graphviz.org/download/ for more installation "
                        "instructions."
                    )
            # Get node positions if no layout options are given
            if layout_options is None:
                if is_3d_plot:
                    positions = layout(self.graph, dim=3)
                else:
                    positions = layout(self.graph)

            else:
                if is_3d_plot:
                    positions = layout(self.graph, dim=3, **layout_options)
                else:
                    positions = layout(self.graph, **layout_options)
        if is_3d_plot:
            self._3d_plot_with_plotly(
                self.graph,
                positions,
                title=title,
                add_legend=add_legend,
                show_node_types=show_node_types,
                show_node_names=show_node_names,
                color_connection_point_type=color_connection_point_type,
                color_by_node_attribute=color_by_node_attribute,
                colorscale=colorscale,
                template=template,
            )
        else:
            self._plot_with_plotly(
                self.graph,
                positions,
                title=title,
                add_legend=add_legend,
                show_node_types=show_node_types,
                show_node_names=show_node_names,
                color_connection_point_type=color_connection_point_type,
                color_by_node_attribute=color_by_node_attribute,
                colorscale=colorscale,
                template=template,
            )

    def _get_plotting_color(
        self, asset: Asset, color_connection_point_type: bool = False
    ):
        color = self.plotting_config["color_by_node_type"].get(type(asset), 0)
        return color

    def _plot_with_plotly(
        self,
        _g: nx.Graph,
        positions: dict,
        title: str = None,
        add_legend: bool = False,
        show_node_types: bool = False,
        show_node_names: bool = False,
        color_connection_point_type: bool = False,
        color_by_node_attribute: str | None = None,
        color_by_distance_from_origin: bool = False,
        colorscale: str | None = None,
        template: str = "plotly_white",
    ) -> None:
        # Set node display mode
        if show_node_names or show_node_types:
            node_mode = "text+markers"
        else:
            node_mode = "markers"

        # Build edge trace
        edge_x = []
        edge_y = []
        for edge in _g.edges():
            x0, y0 = positions[edge[0]]
            x1, y1 = positions[edge[1]]
            edge_x.append(x0)
            edge_x.append(x1)
            edge_x.append(None)
            edge_y.append(y0)
            edge_y.append(y1)
            edge_y.append(None)
        edge_trace = go.Scatter(
            x=edge_x,
            y=edge_y,
            line=dict(width=0.5, color="#888"),
            hoverinfo="none",
            mode="lines",
            showlegend=False,
        )

        # Build node trace
        node_x = []
        node_y = []
        node_text = []
        node_sizes = []
        node_colors = []
        annotations = []

        for node, val in _g.nodes.items():
            asset = val["mes_object"]
            x, y = positions[node]
            node_x.append(x)
            node_y.append(y)

            # Show node types and names if flagged
            if show_node_names and show_node_types:
                node_text.append(f"<b>{asset.__class__.__name__}</b><br> {asset.name}")
            elif show_node_names and (not show_node_types):
                node_text.append(f"{asset.name}")
            elif (not show_node_names) and show_node_types:
                node_text.append(f"<b>{asset.__class__.__name__}</b>")
            else:
                node_text.append("")

            annotations_text = (
                f"<b>{asset.__repr_name__()}</b><br>" + asset.__repr_str__("<br>")
            )
            annotations.append(
                dict(
                    x=x,
                    y=y,
                    hovertext=annotations_text,
                    xanchor="left",
                    xshift=0,
                    yshift=0,
                    showarrow=False,
                    text="",
                )
            )

            if color_by_node_attribute is None:
                node_colors.append(
                    self._get_plotting_color(
                        asset, color_connection_point_type=color_connection_point_type
                    )
                )
            else:
                if color_by_node_attribute in dict(asset):
                    node_colors.append(dict(asset)[color_by_node_attribute])
                elif color_by_node_attribute in _g.nodes[node]:
                    node_colors.append(_g.nodes[node][color_by_node_attribute])
                else:
                    node_keys = list(_g.nodes[node].keys())
                    node_keys.remove("mes_object")
                    raise KeyError(
                        f"color_by_node_attribute: '{color_by_node_attribute}' is not in the node data, "
                        "nor in the mes_object of the node. Options are: "
                        f"{list(dict(asset).keys()) + node_keys}"
                    )

            node_sizes.append(
                self.plotting_config["size_by_node_type"].get(type(asset), 0)
            )

        marker_dict = dict(
            reversescale=True, color=node_colors, size=node_sizes, line_width=2
        )

        if color_by_node_attribute is not None:
            marker_dict = marker_dict | {"showscale": True, "colorscale": colorscale}

        node_trace = go.Scatter(
            x=node_x,
            y=node_y,
            mode=node_mode,
            hoverinfo="none",
            text=node_text,
            showlegend=False,
            marker=marker_dict,
        )

        trace_data = [edge_trace, node_trace]
        if add_legend:
            trace_data.extend(
                self._generate_custom_legend(
                    _g, color_connection_point_type=color_connection_point_type
                )
            )

        fig = go.Figure(
            data=trace_data,
            layout=go.Layout(
                title=_g.name,
                titlefont_size=16,
                showlegend=True,
                hovermode=False,  # "closest",
                annotations=annotations,
                margin=dict(b=20, l=5, r=5, t=40),
                xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                template=template,
            ),
        )
        if title:
            fig.update_layout(title=dict(text=title, font=dict(size=20)))
        fig.show()

    def _generate_custom_legend(
        self, _graph: nx.Graph, color_connection_point_type: bool = False
    ) -> list:
        # Custom Legend
        color_dict = dict()
        for val in _graph.nodes.values():
            asset = val["mes_object"]
            color = self.plotting_config["color_by_node_type"].get(type(asset), None)
            type_name = self.plotting_config["short_name_by_node_type"].get(
                type(asset), None
            )
            if color and type_name:
                color_dict[type_name] = color

        custom_legend_trace = [
            go.Scatter(
                x=[None],
                y=[None],
                mode="markers",
                name=_asset_type,
                marker=dict(size=15, color=_asset_type_color, symbol="circle"),
            )
            for _asset_type, _asset_type_color in color_dict.items()
        ]
        return custom_legend_trace

    def _3d_plot_with_plotly(
        self,
        _g: nx.Graph,
        positions: dict,
        title: str = None,
        add_legend: bool = False,
        show_node_types: bool = False,
        show_node_names: bool = False,
        color_connection_point_type: bool = False,
        color_by_node_attribute: str | None = None,
        color_by_distance_from_origin: bool = False,
        colorscale: str | None = None,
        template: str = "plotly_white",
    ) -> None:
        # Set node display mode
        if show_node_names or show_node_types:
            node_mode = "text+markers"
        else:
            node_mode = "markers"

        # Build edge trace
        edge_x = []
        edge_y = []
        edge_z = []
        for edge in _g.edges():
            x0, y0, z0 = positions[edge[0]]
            x1, y1, z1 = positions[edge[1]]
            edge_x.append(x0)
            edge_x.append(x1)
            edge_x.append(None)
            edge_y.append(y0)
            edge_y.append(y1)
            edge_y.append(None)
            edge_z.append(z0)
            edge_z.append(z1)
            edge_z.append(None)
        edge_trace = go.Scatter3d(
            x=edge_x,
            y=edge_y,
            z=edge_z,
            line=dict(width=0.5, color="#888"),
            hoverinfo="none",
            mode="lines",
            showlegend=False,
        )

        # Build node trace
        node_x: list[float] = []
        node_y: list[float] = []
        node_z: list[float] = []
        node_text: list[str] = []
        node_sizes = []
        node_colors = []
        annotations = []

        for node, val in _g.nodes.items():
            asset = val["mes_object"]
            x, y, z = positions[node]
            node_x.append(x)
            node_y.append(y)
            node_z.append(z)

            # Show node types and names if flagged
            if show_node_names and show_node_types:
                node_text.append(f"<b>{asset.__class__.__name__}</b><br> {asset.name}")
            elif show_node_names and (not show_node_types):
                node_text.append(f"{asset.name}")
            elif (not show_node_names) and show_node_types:
                node_text.append(f"<b>{asset.__class__.__name__}</b>")
            else:
                node_text.append("")

            annotations_text = (
                f"<b>{asset.__repr_name__()}</b><br>" + asset.__repr_str__("<br>")
            )
            annotations.append(
                dict(
                    x=x,
                    y=y,
                    z=z,
                    hovertext=annotations_text,
                    xanchor="left",
                    xshift=0,
                    yshift=0,
                    showarrow=False,
                    text="",
                )
            )

            if color_by_node_attribute is None:
                node_colors.append(
                    self._get_plotting_color(
                        asset, color_connection_point_type=color_connection_point_type
                    )
                )
            else:
                if color_by_node_attribute in dict(asset):
                    node_colors.append(dict(asset)[color_by_node_attribute])
                elif color_by_node_attribute in _g.nodes[node]:
                    node_colors.append(_g.nodes[node][color_by_node_attribute])
                else:
                    node_keys = list(_g.nodes[node].keys())
                    node_keys.remove("mes_object")
                    raise KeyError(
                        f"color_by_node_attribute: '{color_by_node_attribute}' is not in the node data, "
                        "nor in the mes_object of the node. Options are: "
                        f"{list(dict(asset).keys()) + node_keys}"
                    )

            node_sizes.append(
                self.plotting_config["size_by_node_type"].get(type(asset), 0)
            )

        marker_dict = dict(
            reversescale=True, color=node_colors, size=node_sizes, line_width=2
        )

        if color_by_node_attribute is not None:
            marker_dict = marker_dict | {"showscale": True, "colorscale": colorscale}

        node_trace = go.Scatter3d(
            x=node_x,
            y=node_y,
            z=node_z,
            mode=node_mode,
            hoverinfo="none",
            text=node_text,
            showlegend=False,
            marker=marker_dict,
        )

        trace_data = [edge_trace, node_trace]

        if add_legend:
            trace_data.extend(
                self._generate_custom_legend(
                    _g, color_connection_point_type=color_connection_point_type
                )
            )

        fig = go.Figure(
            data=trace_data,
            layout=go.Layout(
                title=_g.name,
                titlefont_size=16,
                showlegend=True,
                hovermode=False,  # "closest",
                # annotations=annotations,
                margin=dict(b=20, l=5, r=5, t=40),
                xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                template=template,
            ),
        )
        if title:
            fig.update_layout(title=dict(text=title, font=dict(size=20)))
        fig.show()
