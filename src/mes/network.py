# """Definitions of MESNetwork class."""
import itertools
import json
from collections import Counter
from typing import (
    Any,
    Dict,
    Iterable,
    List,
    Optional,
    Protocol,
    Tuple,
    Union,
    cast,
    runtime_checkable,
)

import networkx as nx
import numpy as np
import pandas as pd
from echo.models.base import OptimisationGraph
from pydantic import Field, root_validator

from mes.custom_types import (
    NamedPortConnection,
    NetworkBuilderConnection,
    NodesAndConnections,
)
from mes.domain.base import Asset
from mes.domain.base import BaseModel as PydanticBaseModel
from mes.domain.base import Connection, Node, Port, validate
from mes.domain.configuration import Commodity, Identifier, Mobility, Phase, PortFlow
from mes.domain.electrical import ElectricalPort
from mes.domain.mappings import commodity_to_connection_type
from mes.domain.partitioning import Partition
from mes.graph_utils.graph import mes_nodes_and_connections_to_graph
from mes.graph_utils.plot import (
    Network3DPlotLayoutType,
    NetworkPlotLayoutType,
    Plotter,
    is_graphviz_installed,
)
from mes.parser.parser import to_echo as _to_echo

# import mes.graph_utils
from mes.plotting_config import mes_network_plotting_config


@runtime_checkable
class Phasic(Protocol):
    phases: List[Phase]


class NoUniqueMesNetworkError(Exception):
    pass


class InvalidNamedPortConnectionError(Exception):
    pass


class MESNetwork(PydanticBaseModel):
    # _allowed_node_types = objects
    nodes: List[Asset] = Field(default=[], description="List of energy network Assets")
    connections: List[Connection] = Field(
        default=[],
        description="List of Connections between network Assets, or list of tuples of Assets to be connected ",
    )
    ports_one_to_one: bool = Field(
        default=False,
        description="True if all ports are connected one-to-one, False if one-to-many or many-to-many.",
    )
    all_ports_must_have_connections: bool = Field(
        default=True,
        description="True if all ports must have at least one connection, False if they may have no connections.",
    )

    @root_validator()
    def _check_port_uniqueness(cls, values: dict[str, Any]) -> dict[str, Any]:
        """All ports must be unique."""
        if "nodes" not in values:
            raise ValueError("There are no nodes in this network.")

        nodes: List[Asset] = values.get("nodes", [])
        node_ports = [port.name for node in nodes for port in node.ports]

        duplicate_nodes = np.rec.find_duplicate(node_ports)
        if len(duplicate_nodes) > 0:
            raise ValueError(
                f"Ports in this network are not unique. Offending ports are: "
                f"{duplicate_nodes}"
            )

        return values

    @root_validator()
    def _check_all_ports_have_connections(cls, values: dict) -> dict:
        """Make sure all ports are associated with a connection object."""
        if values.get("all_ports_must_have_connections") and ("nodes" in values):
            # Get set of all port names from nodes
            node_ports = set(
                [port.name for node in values.get("nodes", []) for port in node.ports]
            )

            # Get set of all port names from connections
            connection_ports = []

            for connection in values.get("connections", []):
                connection_ports.append(connection.p1.name)
                connection_ports.append(connection.p2.name)

            unconnected_ports = node_ports - set(connection_ports)

            # Compare the two sets
            if len(unconnected_ports) != 0:
                raise ValueError(
                    f"Some ports are not associated with connection objects. Offending ports are: "
                    f"{unconnected_ports}"
                )

        return values

    @root_validator()
    def _check_ports_are_one_to_one(cls, values: dict) -> dict:
        """Only check if ports are connected to other ports with a one-to-one mapping."""
        if values.get("ports_one_to_one") and ("connections" in values):
            # Get all ports in connections
            connection_ports = []

            for connection in values.get("connections", []):
                connection_ports.append(connection.p1.name)
                connection_ports.append(connection.p2.name)

            many_to_one_ports = np.rec.find_duplicate(connection_ports)

            if len(many_to_one_ports) != 0:
                raise ValueError(
                    f"Ports are not connected one-to-one. Offending ports are: {many_to_one_ports}"
                )

        return values

    @root_validator()
    def _check_more_than_one_port_for_each_commodity(cls, values: dict) -> dict:
        """Check that for each commodity in the network there are at least two ports to create an
        edge for commodity flow.
        """
        # No point in running this check if ports_one_to_one is False
        if not values.get("ports_one_to_one"):
            return values

        # Get the frequency of the commodities of each port
        port_commodities = [
            port.commodity for node in values.get("nodes", []) for port in node.ports
        ]
        commodity_freq = Counter(port_commodities)

        # Check to see if there is only 1 port for any specific commodity. If there is raise an error.
        for commodity in commodity_freq:
            if commodity_freq[commodity] == 1:
                raise ValueError(
                    f"Commodity {commodity} has only one port in total. Needs at least two."
                )

        return values

    @root_validator()
    def _check_port_flows_set_is_valid(cls, values: dict) -> dict:
        """Check for port flow matching. n(both) - np.abs(n(import)-n(export)) => 0 to be a valid set
        of port flow combinations.
        """
        if not values.get("ports_one_to_one"):
            return values

        if not values.get("all_ports_must_have_connections"):
            return values

        # Get all port flows
        port_flows = [
            port.flow_direction
            for node in values.get("nodes", [])
            for port in node.ports
        ]

        # Get frequency of occurrence of each port flow direction
        port_flows_freq = dict(Counter(port_flows))

        # If direction does not exist in port_flows_freq, add it and set to zero.
        if 1 not in port_flows_freq.keys():
            port_flows_freq[1] = 0
        if 2 not in port_flows_freq.keys():
            port_flows_freq[2] = 0
        if 3 not in port_flows_freq.keys():
            port_flows_freq[3] = 0

        if port_flows_freq[3] - np.abs(port_flows_freq[1] - port_flows_freq[2]) < 0:
            raise ValueError("The set of port flows are incompatible")

        return values

    def get_node_name_to_node_mapping(self) -> Dict:
        """returns a dictionary of nodes with name key and object as value."""
        return {node.name: node for node in self.nodes}

    def get_node_uid_to_node_mapping(self) -> Dict:
        """returns a dictionary of nodes with name key and object as value."""
        return {node.uid: node for node in self.nodes}

    def get_port_uid_to_node_uid_mapping(self) -> Dict:
        """Returns a dictionary of Port.uid: Asset.uid"""
        return {port.uid: node.uid for node in self.nodes for port in node.ports}

    def get_node_name_to_port_names_mapping(self) -> Dict:
        """Returns a dictionary of Asset.name: [Port.name]"""
        return {node.name: [port.name for port in node.ports] for node in self.nodes}

    def get_asset_object_connection_pairs(self) -> List[NetworkBuilderConnection]:
        """List of tuples of connections between assets."""
        return [
            (connection.asset1, connection.asset2) for connection in self.connections
        ]

    def get_asset_name_connection_pairs(
        self,
    ) -> List[tuple[Optional[str], Optional[str]]]:
        """List of tuples of connections between assets."""
        return [
            (connection.asset1.name, connection.asset2.name)
            for connection in self.connections
        ]

    def get_asset_id_connection_pairs(
        self,
    ) -> List[tuple[Optional[str], Optional[str]]]:
        """List of tuples of connections between assets."""
        return [
            (connection.asset1.uid, connection.asset2.uid)
            for connection in self.connections
        ]

    def get_port_name_connection_pairs(
        self,
    ) -> List[tuple[Optional[str], Optional[str]]]:
        """List of tuples of connections between ports."""
        return [
            (connection.p1.name, connection.p2.name) for connection in self.connections
        ]

    def get_asset_connection_pair_to_connection_mapping(
        self,
    ) -> Dict[tuple[str, str], Connection]:
        """Dictionary of nodes with name key and object as value."""
        return {
            (connection.asset1.name, connection.asset2.name): connection
            for connection in self.connections
        }

    def get_connection_port_uid_to_port_uid_mapping(self) -> Dict[str, str]:
        """Dictionary of the port to port mapping of each Connection object."""
        return {
            connection.p1.uid: connection.p2.uid for connection in self.connections
        } | {connection.p2.uid: connection.p1.uid for connection in self.connections}

    def get_port_uid_to_port_mapping(self) -> Dict[str, Port]:
        """Dictionary of the port name to port object mapping of each Connection object."""
        port_uid_to_port_map = dict()

        for connection in self.connections:
            if connection.p1.uid not in port_uid_to_port_map:
                port_uid_to_port_map[connection.p1.uid] = connection.p1
            if connection.p2.uid not in port_uid_to_port_map:
                port_uid_to_port_map[connection.p2.uid] = connection.p2

        return port_uid_to_port_map

    def get_port_to_connected_nodes_map_for_nodes(
        self, nodes: Iterable[Asset]
    ) -> Dict[Asset, Dict[Port, Asset]]:
        """Dictionary of node to dictionaries of the node's ports to the connected node object.

        Example:
           |------p0,0----p1,1----n1
          n0------p0,1----p2,1----n2
           |------p0,2----p3,1----n3

        Input [n0], and get back the dictionary  {n0: {p(0,0): n1, p(0,1): n2, p(0,2): n3}} where n is a node object and
        p is a port object.
        """
        connected_nodes = dict()
        port_uid_to_port_uid_map = self.get_connection_port_uid_to_port_uid_mapping()
        port_uid_to_node_uid_map = self.get_port_uid_to_node_uid_mapping()
        node_uid_to_node_map = self.get_node_uid_to_node_mapping()

        for node in nodes:
            # Get ports of nodes
            ports = node.ports
            ports_to_connected_nodes = dict()

            for port in ports:
                # Get the connected port
                connected_port_uid = port_uid_to_port_uid_map[port.uid]
                # Get the node connected to the connected port
                connected_node_uid = port_uid_to_node_uid_map[connected_port_uid]
                # Get the connected node object from the connected node uid
                connected_node = node_uid_to_node_map[connected_node_uid]
                # Add port and connected node object to dictionary
                ports_to_connected_nodes[port] = connected_node

            # Add ports_to_connected_nodes to connected_nodes dictionary
            connected_nodes[node] = ports_to_connected_nodes

        return connected_nodes

    def get_connectivity_dataframe(self, identifier: Identifier) -> pd.DataFrame:
        """Return a dataframe version of a connectivity array with index/column names as node.name or name.uid."""
        if identifier == Identifier.Name:
            return self.get_name_connectivity_dataframe()

        elif identifier == Identifier.UID:
            return self.get_uid_connectivity_dataframe()

        else:
            raise ValueError(
                f"The identifier {identifier} is not a valid. It should be Identifier.Name or "
                f"Identifier.UID."
            )

    def get_name_connectivity_dataframe(self) -> pd.DataFrame:
        """Return a dataframe version of a connectivity array with index/column names node.name."""

        # Instantiate a zero dataframe
        df = pd.DataFrame(
            0,
            index=[node.name for node in self.nodes],
            columns=[node.name for node in self.nodes],
        )

        # Fill with a 1 for a connected set of assets
        for connection in self.connections:
            df.loc[connection.asset1.name, connection.asset2.name] += 1
            df.loc[connection.asset2.name, connection.asset1.name] += 1

        return df

    def get_uid_connectivity_dataframe(self) -> pd.DataFrame:
        """Return a dataframe version of a connectivity array with index/column names node.uid."""

        # Instantiate a zero dataframe
        df = pd.DataFrame(
            0,
            index=[node.uid for node in self.nodes],
            columns=[node.uid for node in self.nodes],
        )

        # Fill with a 1 for a connected set of assets
        for connection in self.connections:
            df.loc[connection.asset1.uid, connection.asset2.uid] += 1
            df.loc[connection.asset2.uid, connection.asset1.uid] += 1

        return df

    def check_all_ports_have_connections(self) -> bool:
        """Check if all ports are connected to a Connection object."""

        if len(self.nodes) == 0:
            raise ValueError("This network has no nodes and cannot be checked.")

        # Get set of all port names from nodes
        node_ports = set([port.name for node in self.nodes for port in node.ports])

        # Get set of all port names from connections
        connection_ports = []

        for connection in self.connections:
            connection_ports.append(connection.p1.name)
            connection_ports.append(connection.p2.name)

        unconnected_ports = node_ports - set(connection_ports)

        return True if len(unconnected_ports) == 0 else False

    def get_mobile_assets(self, identifier: Identifier) -> dict[str, Asset]:
        """Gets a dictionary of the mobile assets on the network

        Returns:
            Dictionary of asset name and Asset.
        """

        mobile_assets = {}

        for node in self.nodes:
            if hasattr(node, "mobility"):
                if node.mobility == Mobility.Mobile:
                    if identifier == Identifier.Name:
                        mobile_assets[node.name] = node
                    elif identifier == Identifier.UID:
                        mobile_assets[node.uid] = node

        return mobile_assets

    def to_echo(self) -> OptimisationGraph:
        return _to_echo(nodes=self.nodes, connections=self.connections)

    def to_graph(
        self,
        ignore: list[Asset] | None = None,
        is_directed: bool = True,
        nodes_include_mes_objects: bool = True,
        attrs_to_keep: list[str] | None = None,
        edges_include_mes_objects: bool = True,
        edges_include_identifier: bool = True,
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
            ignore: List of Assets to ignore in the construction of the graph.
            is_directed: Is the output graph to be directed (True) or not (False). If True, connections in plots of the
                graph will have arrowheads signifying flow direction. If False, there will be no arrowheads.
            nodes_include_mes_object: Include the mes_object in the node. If True, all mes_object attributes are
                included if attrs_to_keep is None, whereas a subset of attributes will be included if attrs_to_keep is a
                list of strings of those attributes. pydot has issues when plotting networkx graphs with large amounts of
                additional attributes on nodes, setting to False helps with this.
            attrs_to_keep: A list str of mes_object (Asset) attributes that may be associated with the networkx Node
                object. If None (default), all attributes will be included. If nodes_include_mes_object is False, then
                attrs_to_keep has no effect.
            edges_include_mes_objects: Include the mes_object in the networkx.MultiDiGraph edge? If False, the
                graph cannot be translated back to a MESNetwork. pydot has issues when plotting networkx graphs with
                large amounts of additional attributes on edges, setting to False helps with this.

        Returns:
            graph: Converted networkx graph object.
        """
        nx_graph = mes_nodes_and_connections_to_graph(
            mes_node_name_to_node_map=self.get_node_name_to_node_mapping(),
            mes_connections=self.connections,
            ignore=ignore,
            is_directed=is_directed,
            nodes_include_mes_objects=nodes_include_mes_objects,
            attrs_to_keep=attrs_to_keep,
            edges_include_mes_objects=edges_include_mes_objects,
            edges_include_identifier=edges_include_identifier,
            include_distance_to_origin=include_distance_to_origin,
        )

        return nx_graph

    plotting_config = mes_network_plotting_config

    def _plot_network_topology_with_fallback(
        self,
        graph: nx.graph,
        layout: NetworkPlotLayoutType = NetworkPlotLayoutType.Default,
        is_3d_plot: bool = False,
        plotting_options: dict | None = None,
    ):

        # Instantiate a Plotter
        plotter = Plotter(graph=graph, plotting_config=self.plotting_config)

        def fallback_if_graphviz_not_installed() -> None:
            """If Graphviz installation is not detected, plot network topology with networkx default layout.

            Raises:
                Warning: Notifies user that Graphviz is not installed with link to installation instructions.
            """

            raise Warning(
                "Graphviz executable not found. In ubuntu, please use 'sudo apt-get install graphviz' to "
                "install graphviz. Please see https://www.graphviz.org/download/ for more installation "
                "instructions. "
                "Falling back to networkx default layout."
            )
            plotter.plot(layout=nx.kamada_kawai_layout)

        # For each NetworkPlotLayoutType, plot network topologies with fallback to networkx default layout if Graphviz
        # installation isn't detected.
        if not is_3d_plot:
            match layout:
                case NetworkPlotLayoutType.Default:
                    if is_graphviz_installed():
                        plotter.plot(
                            layout=nx.kamada_kawai_layout,
                            layout_options=None,
                            is_3d_plot=is_3d_plot,
                        )
                    else:
                        fallback_if_graphviz_not_installed()

                case NetworkPlotLayoutType.Energy:
                    if is_graphviz_installed():
                        plotter.plot(
                            layout=nx.nx_pydot.graphviz_layout,
                            layout_options={"prog": "neato"},
                            is_3d_plot=is_3d_plot,
                            **plotting_options,
                        )
                    else:
                        fallback_if_graphviz_not_installed()

                case NetworkPlotLayoutType.Tree:
                    if is_graphviz_installed():
                        plotter.plot(
                            layout=nx.nx_pydot.graphviz_layout,
                            layout_options={"prog": "dot"},
                            is_3d_plot=is_3d_plot,
                            **plotting_options,
                        )
                    else:
                        fallback_if_graphviz_not_installed()

                case NetworkPlotLayoutType.Default:
                    # 3D default layout
                    if is_3d_plot:
                        plotter.plot(
                            layout=nx.kamada_kawai_layout,
                            layout_options=None,
                            is_3d_plot=is_3d_plot,
                        )
                    # 2D default layout
                    else:
                        if is_graphviz_installed():
                            plotter.plot(
                                layout=nx.nx_pydot.graphviz_layout,
                                layout_options={"prog": "neato"},
                                is_3d_plot=is_3d_plot,
                                **plotting_options,
                            )
                        else:
                            fallback_if_graphviz_not_installed()

                case NetworkPlotLayoutType.Tree:
                    if is_graphviz_installed():
                        plotter.plot(
                            layout=nx.nx_pydot.graphviz_layout,
                            layout_options={"prog": "dot"},
                            is_3d_plot=is_3d_plot,
                            **plotting_options,
                        )
                    else:
                        fallback_if_graphviz_not_installed()

                case NetworkPlotLayoutType.Radial:
                    if is_graphviz_installed():
                        plotter.plot(
                            layout=nx.nx_pydot.graphviz_layout,
                            layout_options={"prog": "twopi", "root": "grid"},
                            **plotting_options,
                        )
                    else:
                        fallback_if_graphviz_not_installed()

                case NetworkPlotLayoutType.Circles:
                    if is_graphviz_installed():
                        plotter.plot(
                            layout=nx.nx_pydot.graphviz_layout,
                            layout_options={"prog": "circo"},
                            **plotting_options,
                        )
                    else:
                        fallback_if_graphviz_not_installed()

                case NetworkPlotLayoutType.Random:
                    plotter.plot(layout=nx.random_layout, **plotting_options)

                case NetworkPlotLayoutType.Radial:
                    if is_graphviz_installed():
                        plotter.plot(
                            layout=nx.nx_pydot.graphviz_layout,
                            layout_options={"prog": "twopi", "root": "grid"},
                            **plotting_options,
                        )
                    else:
                        fallback_if_graphviz_not_installed()

                case NetworkPlotLayoutType.Random:
                    plotter.plot(layout=nx.random_layout, **plotting_options)
        else:
            match layout:
                case Network3DPlotLayoutType.Default:
                    plotter.plot(
                        layout=nx.kamada_kawai_layout,
                        is_3d_plot=is_3d_plot,
                        **plotting_options,
                    )

                case Network3DPlotLayoutType.Energy:
                    plotter.plot(
                        layout=nx.forceatlas2_layout,
                        is_3d_plot=is_3d_plot,
                        **plotting_options,
                    )

                case Network3DPlotLayoutType.Random:
                    plotter.plot(
                        layout=nx.random_layout,
                        is_3d_plot=is_3d_plot,
                        **plotting_options,
                    )

                case Network3DPlotLayoutType.Spectral:
                    plotter.plot(
                        layout=nx.spectral_layout,
                        is_3d_plot=is_3d_plot,
                        **plotting_options,
                    )

                case Network3DPlotLayoutType.Spring:
                    plotter.plot(
                        layout=nx.spring_layout,
                        is_3d_plot=is_3d_plot,
                        **plotting_options,
                    )

    def plot_network_topology(
        self,
        layout: NetworkPlotLayoutType = NetworkPlotLayoutType.Default,
    ) -> None:
        """Plots graph of the network topology for which results were obtained.

        Args:
            layout (NetworkPlotLayoutType, optional): The layout of the network topology plot. Choose from "default",
                "tree", "circles" and "random". Defaults to "default".

        Raises:
            Warning: If Graphviz is not install, a warning is raised with install instructions and plotting falls back
                default networkx layout.
        """

        # Build the networkx graph
        graph = self.to_graph(
            [
                asset
                for asset in self.nodes
                if type(asset) in self.plotting_config["ignore_node_types"]
            ],
            is_directed=True,
            nodes_include_mes_objects=True,
            directed_edges_include_mes_objects=False,
        )

        plotting_options = {
            "add_legend": True,
            "show_node_names": True,
        }

        # Plot
        self._plot_network_topology_with_fallback(
            graph=graph, layout=layout, plotting_options=plotting_options
        )


class MESNetworkBuilder:
    def __init__(
        self,
        strict_phase_matching: bool = False,
    ) -> None:
        self.strict_phase_matching = strict_phase_matching

    @staticmethod
    def _check_nodes_type(nodes: List[Asset]) -> None:
        # Check nodes is not empty
        if not nodes:
            raise ValueError("The list of nodes is empty")

        # Ensure nodes are of correct type
        for node in nodes:
            if not isinstance(node, Node):
                raise TypeError(
                    "nodes is not of correct type, list[Asset]. Offending connection is: \n"
                    f"{node}"
                )

    @staticmethod
    def _check_connection(connection: NetworkBuilderConnection):
        def _raise_type_error_for_connection(item: NetworkBuilderConnection) -> None:
            raise TypeError(
                "connections is not of correct type: list[tuple[Asset, Asset]] or "
                "list[tuple[Asset, Asset, Commodity]] or list[tuple[Asset, Asset, Commodity, Partition]]. Offending "
                "connection is: \n"
                f"{item}"
            )

        if isinstance(connection, NamedPortConnection):
            return

        if not (isinstance(connection, tuple)):
            _raise_type_error_for_connection(connection)

        if not (isinstance(connection[0], Node)):
            _raise_type_error_for_connection(connection)

        if not (isinstance(connection[1], Node)):
            _raise_type_error_for_connection(connection)

        if len(connection) == 3:
            connection = cast(tuple[Node, Node, Commodity], connection)
            if not (isinstance(connection[2], Commodity)):
                _raise_type_error_for_connection(connection)

        if len(connection) == 4:
            connection = cast(tuple[Node, Node, Commodity, Partition], connection)
            if not (isinstance(connection[3], Partition)):
                _raise_type_error_for_connection(connection)

    @staticmethod
    def _check_connections_type(connections: list[NetworkBuilderConnection]) -> None:
        # Check connections is not empty
        if not connections:
            raise ValueError("The list of connections of connections is empty")

        # Ensure connections are of correct type
        for connection in connections:
            MESNetworkBuilder._check_connection(connection=connection)

    @staticmethod
    def _get_common_phases(p1: set[Phase], p2: set[Phase]):
        return p1.intersection(p2)

    @staticmethod
    def _flows_compatible(f1: PortFlow, f2: PortFlow) -> bool:
        """Returns True if the flows are compatible (can be connected).

        Rules:
        Import to Export            Y
        Export to Import            Y
        Both to (Import or Export)  Y
        (Import or Export) to Both  Y
        Both to Both                Y
        Import to Import            X
        Export to Export            X

        Args:
            f1 (PortFlow): First PortFlow to compare
            f2 (PortFlow): Second PortFlow to compare

        Returns:
            bool: True if the flows are compatible else False
        """

        if f1 == PortFlow.Import and f2 == PortFlow.Import:
            return False
        if f1 == PortFlow.Export and f2 == PortFlow.Export:
            return False
        return True

    @staticmethod
    def _ports_compatible(
        p1: Port,
        p2: Port,
        strict_phase_matching: bool = False,
        partition: Optional[Partition] = None,
    ) -> bool:
        """Returns True if two ports are compatible..

        Ports are considered compatible if their commodities are the same, their flow-directions are compatible
        and (if present) there's phases in common.

        Args:
            p1 (Port): First Port to compare
            p2 (Port): Second Port to compare

        Returns:
            bool: True is ports are compatible else False
        """

        if p1.commodity != p2.commodity:
            return False
        if not MESNetworkBuilder._flows_compatible(
            p1.flow_direction, p2.flow_direction
        ):
            return False
        if strict_phase_matching and hasattr(p1, "phases") and hasattr(p2, "phases"):
            if not p1.phases.intersection(p2.phases):
                return False
        if partition:
            if p1.partition and p2.partition:
                return p1.partition == partition and p2.partition == partition
            if p1.partition:
                return p1.partition == partition
            if p2.partition:
                return p2.partition == partition

        return True

    @staticmethod
    def _ports_equivalent(p1: Port, p2: Port) -> bool:
        """Return True if two ports are equivalent.

        Ports are considered equivalent if their commodities, flow-directions and (if present) phases are the same.

        Args:
            p1 (Port): First Port to compare
            p2 (Port): Second Port to compare

        Returns:
            bool: True is ports are equivalent (equal) else False
        """

        if hasattr(p1, "phases") and hasattr(p2, "phases"):
            return (
                p1.commodity == p2.commodity
                and p1.flow_direction == p2.flow_direction
                and p1.phases == p2.phases
            )
        return p1.commodity == p2.commodity and p1.flow_direction == p2.flow_direction

    @staticmethod
    def _all_port_pairs_equivalent(port_pairs: list[tuple[Port, Port]]) -> bool:
        """Return True if all port pairs are equivalent.

        Returns True if across all pairs, the first ports are all equivalent to each other, and the second ports are
        all equivalent to each other.

        Args:
            port_pairs (list[tuple[Port, Port]]): a list of port pairs.

        Returns:
            True if all the pairs are equivalent (equal to) each other else False
        """

        all_port_pairs_equivalent = True

        # Make the comparison between all pairs and the first port pair
        first_port_pair = port_pairs[0]

        for port_pair in port_pairs:
            all_port_pairs_equivalent = (
                all_port_pairs_equivalent
                and MESNetworkBuilder._ports_equivalent(
                    first_port_pair[0], port_pair[0]
                )
                and MESNetworkBuilder._ports_equivalent(
                    first_port_pair[1], port_pair[1]
                )
            )

        return all_port_pairs_equivalent

    @staticmethod
    def _get_named_default_port(asset: Asset, port_name: str) -> Optional[Port]:
        """Search an asset for a port with 'port_name'. Returns None if no such port found."""
        for port in asset.discarded_default_ports:
            if port.name == port_name:
                return port
        return None

    @staticmethod
    def _get_compatible_port_for_named_port_connection(
        connection: NamedPortConnection,
    ) -> tuple[Port, Port]:
        """Compare two assets and tries to identify a pair of ports based on port names (one on each Asset)
        that can be connected.

        Assumes the default ports have already been copied from asset.ports to asset.discarded_default_ports

        Args:
            connection: A NamedPortConnection instance which specifies two assets and optional ports names to look
            for.

        Returns:
            tuple[Port, Port]: A pair of default ports from each Asset that it would be valid to connect together.

        Raises:
            NoUniqueMesNetworkError if this function fails to find a single pair of default ports that it would be
                valid to connect between the two supplied Assets.
        """

        if connection.port_name_1 is None and connection.port_name_2 is None:
            raise InvalidNamedPortConnectionError(
                "Unable to determine connection between assets"
                f" '{connection.asset_1.name}' and '{connection.asset_2.name}'"
                " when both named ports are None."
            )

        network_error = NoUniqueMesNetworkError(
            "Zero compatible ports found for connecting assets"
            f" '{connection.asset_1.name}' and '{connection.asset_2.name}'"
        )

        # Try find the named port (if name set) for asset_1 otherwise default to discarded_default ports
        if connection.port_name_1:
            asset_1_named_port = MESNetworkBuilder._get_named_default_port(
                asset=connection.asset_1, port_name=connection.port_name_1
            )
            if asset_1_named_port is None:
                raise network_error
            asset_1_ports = [asset_1_named_port]
        else:
            asset_1_ports = connection.asset_1.discarded_default_ports

        # Try find the named port (if name set) for asset_2 otherwise default to discarded_default ports
        if connection.port_name_2:
            asset_2_named_port = MESNetworkBuilder._get_named_default_port(
                asset=connection.asset_2, port_name=connection.port_name_2
            )
            if asset_2_named_port is None:
                raise network_error
            asset_2_ports = [asset_2_named_port]
        else:
            asset_2_ports = connection.asset_2.discarded_default_ports

        # Out of the two potential lists of ports 'asset_1_ports' and 'asset_2_ports'
        # determine compatible port ports (commodity must match)
        compatible_ports = [
            (p1, p2)
            for p1, p2 in itertools.product(asset_1_ports, asset_2_ports)
            if MESNetworkBuilder._ports_compatible(p1, p2)
        ]

        # We expect there to one and only one pair of compatible ports.
        if len(compatible_ports) != 1:
            raise network_error

        # There's only one pair of compatible ports so return that pair
        return compatible_ports.pop()

    @staticmethod
    def _get_compatible_default_ports(
        asset_1: Asset,
        asset_2: Asset,
        commodity_override: Optional[Commodity],
        strict_phase_matching: bool = False,
        partition: Optional[Partition] = None,
    ) -> tuple[Port, Port]:
        """Compare two assets and tries to identify a pair of ports (one on each Asset) that can be connected.

        Assumes the default ports have already been copied from asset.ports to asset.discarded_default_ports

        Args:
            asset_1 (Asset): A MES Asset
            asset_2 (Asset): Another MES Asset
            commodity_override (Optional[Commodity]): A MES Commodity to be used as an override if there are multiple
                commodities in common between the assets.

        Returns:
            tuple[Port, Port]: A pair of default ports from each Asset that it would be valid to connect together.

        Raises:
            NoUniqueMesNetworkError if this function fails to find a single pair of default ports that it would be
                valid to connect between the two supplied Assets.
        """

        # Find all pairs of compatible ports (between the two assets)
        compatible_ports = [
            (p1, p2)
            for p1, p2 in itertools.product(
                asset_1.discarded_default_ports, asset_2.discarded_default_ports
            )
            if MESNetworkBuilder._ports_compatible(
                p1, p2, strict_phase_matching, partition
            )
        ]

        if not compatible_ports:
            raise NoUniqueMesNetworkError(
                f"Zero compatible ports found for connecting assets '{asset_1.name}' and '{asset_2.name}'"
            )

        # If there's only one pair of compatible ports return it
        if len(compatible_ports) == 1:
            return compatible_ports.pop()

        # We have multiple compatible port pairs, trying narrowing down with 'commodity_override' if available
        if commodity_override:
            compatible_ports = list(
                filter(lambda x: x[0].commodity == commodity_override, compatible_ports)
            )
            if len(compatible_ports) == 1:
                return compatible_ports.pop()

        # If all the pairs of compatible ports are equivalent (same commodity, flows, phases etc)
        # then it doesn't matter so just return the first one
        if MESNetworkBuilder._all_port_pairs_equivalent(compatible_ports):
            return compatible_ports[0]

        # We didn't manage to find or narrow down to a single pair of compatible ports between the two assets
        # so raise an exception
        raise NoUniqueMesNetworkError(
            (
                "Too many compatible ports found for connecting assets"
                f" '{asset_1.name}' and '{asset_2.name}' ({len(compatible_ports)} possibilities)"
            )
        )

    def _create_replacement_connections_and_update_assets(
        self, connections: list[NetworkBuilderConnection]
    ) -> list[Connection]:
        """
        Converts a list of desired connections (NetworkBuilderConnection instance) in to a list of MES Connection
        objects

        - Use the information in the NetworkBuilderConnection instance to identify a single pair of (discarded
        default) ports on the assets.
        - If more than a single pair of pairs is feasible a 'NoUniqueMesNetworkError' exception is raised.
        - There can be multiple ports on each asset. This means there needs to be a way to narrow down the ports to just
        - one per asset. There are roughly two schemes for this:
                Scheme 1. Find two compatible ports. Extra information that be used to narrow down compatibility,
                for example, by specifying the desired commodity in the NetworkBuilderConnection or the partition
                (only for partitioned assets)
                Scheme 2. Using NamedPortConnection we can identify a pair of ports using their default port names.
        - From the identified discarded default ports, new ports are created and added to the assets and a new list
        of MES connections are returned.
        """

        new_connections = []
        for connection in connections:
            if isinstance(connection, NamedPortConnection):
                # Unpack the assets (required to construction port names later on)
                asset_1 = connection.asset_1
                asset_2 = connection.asset_2

                # Discard the ports if the asset hasn't been built into a network before
                for asset in [asset_1, asset_2]:
                    if asset.discarded_default_ports is None:
                        asset.discarded_default_ports = asset.ports

                # Use the NamePortConnection to determine compatible ports
                (
                    asset_1_compatible_port,
                    asset_2_compatible_port,
                ) = MESNetworkBuilder._get_compatible_port_for_named_port_connection(
                    connection
                )

                # Special case handling of naming for ports associated with ParameterisedChiller and
                # ParameterisedHeatPump.
                # These assets have a optional heat rejection and a heat intake port respectively which we need
                # to identify with a name suffix so they can be handled differently by downstream processing.
                # Because these are "optional" ports they are marked with "_OPT_HEAT_REJECTION"
                port_1_name_suffix = (
                    "_OPT_HEAT_REJECTION"
                    if asset_1_compatible_port.name
                    in ["heat_rejection_port", "heat_intake_rejection_port"]
                    else ""
                )
                port_2_name_suffix = (
                    "_OPT_HEAT_REJECTION"
                    if asset_2_compatible_port.name
                    in ["heat_rejection_port", "heat_intake_rejection_port"]
                    else ""
                )
            else:
                # Unpack the connection
                asset_1 = connection[0]
                asset_2 = connection[1]
                commodity_override = None if len(connection) < 3 else connection[2]
                partition = None if len(connection) < 4 else connection[3]

                # Discard the ports if the asset hasn't been built into a network before
                for asset in [asset_1, asset_2]:
                    if asset.discarded_default_ports is None:
                        asset.discarded_default_ports = asset.ports

                # Try to determine compatible ports of assets
                asset_1_compatible_port, asset_2_compatible_port = (
                    MESNetworkBuilder._get_compatible_default_ports(
                        asset_1=asset_1,
                        asset_2=asset_2,
                        commodity_override=commodity_override,
                        strict_phase_matching=self.strict_phase_matching,
                        partition=partition,
                    )
                )

                port_1_name_suffix = ""
                port_2_name_suffix = ""

            # Determine the attributes of the new ports
            commodity = asset_1_compatible_port.commodity
            partition_1_name = (
                f"_{asset_1_compatible_port.partition}"
                if asset_1_compatible_port.partition
                else ""
            )
            partition_2_name = (
                f"_{asset_2_compatible_port.partition}"
                if asset_2_compatible_port.partition
                else ""
            )

            new_asset_1_port_name = f"{asset_1.name}_to_{asset_2.name}_{commodity.name.lower()}{partition_1_name}{port_1_name_suffix}"
            new_asset_2_port_name = f"{asset_2.name}_to_{asset_1.name}_{commodity.name.lower()}{partition_2_name}{port_2_name_suffix}"

            attributes_1 = {
                "name": new_asset_1_port_name,
                "commodity": commodity,
                "flow_direction": asset_1_compatible_port.flow_direction,
                "partition": asset_1_compatible_port.partition,
            }
            attributes_2 = {
                "name": new_asset_2_port_name,
                "commodity": commodity,
                "flow_direction": asset_2_compatible_port.flow_direction,
                "partition": asset_2_compatible_port.partition,
            }

            PortType = type(asset_1_compatible_port)
            if PortType is ElectricalPort:
                # Add phase attributes if ports are electrical
                common_phases = asset_1_compatible_port.phases.intersection(
                    asset_2_compatible_port.phases
                )

                # Only add phases attribute if we have common phases
                # There may not be common phases if strict_phase_matching is False
                if common_phases:
                    attributes_1.update(phases=common_phases)
                    attributes_2.update(phases=common_phases)

            # Create the required new ports
            asset_1_new_port = PortType(**attributes_1)
            asset_2_new_port = PortType(**attributes_2)

            # Validate and add the ports to each node
            validate(asset_1_new_port)
            validate(asset_2_new_port)
            asset_1.ports.append(asset_1_new_port)
            asset_2.ports.append(asset_2_new_port)

            # Create a connection between these ports
            connection = commodity_to_connection_type[commodity](
                asset1=asset_1,
                asset2=asset_2,
                p1=asset_1.ports_name_dict[new_asset_1_port_name],
                p2=asset_2.ports_name_dict[new_asset_2_port_name],
            )

            # Append connection to connections list
            new_connections.append(connection)

        return new_connections

    def _auto_build_nodes_and_connections(
        self, nodes: List[Asset], connections: list[NetworkBuilderConnection]
    ) -> Tuple[List[Asset], List[Connection]]:
        # Check inputs
        self._check_nodes_type(nodes)
        self._check_connections_type(connections)

        # Get map of number of existing ports on each node
        n_existing_ports_map = {node.name: len(node.ports) for node in nodes}

        # Create new connections (and associated ports) for each of the existing connections with default ports
        new_connections = self._create_replacement_connections_and_update_assets(
            connections
        )

        # Remove unused default ports that are now superfluous
        for node in nodes:
            del node.ports[: n_existing_ports_map[node.name]]
            validate(node)

        # Return the nodes and new_connections
        return nodes, new_connections

    def build_network(
        self,
        nodes: list[Asset],
        connections: list[NetworkBuilderConnection],
        ports_one_to_one: bool = False,
        all_ports_must_have_connections: bool = True,
    ) -> MESNetwork:
        """Build a MESNetwork from Nodes and Connections

        Args:
            nodes: List of assets comprising the network
            connections: List of connections that connect the assets. See NetworkBuilderConnection for accepted
            types. The simplest type is a list of tuple of two assets: list[tuple[Asset, Asset]].
            ports_one_to_one: Must all ports only be connected to one other port. Default is False.
            all_ports_must_have_connections: Must all ports be related to a connection. Default is True.

        Returns:
            A valid MESNetwork given the nodes, connections and conditions.
        """

        mes_nodes, mes_connections = self._auto_build_nodes_and_connections(
            nodes=nodes, connections=connections
        )

        mes_network = MESNetwork(
            nodes=mes_nodes,
            connections=mes_connections,
            ports_one_to_one=ports_one_to_one,
            all_ports_must_have_connections=all_ports_must_have_connections,
        )

        # If electrical nodes in the mes_network, check if phase information can be propagated from nodes to ports.
        mes_network = self._parse_port_phase_from_node(mes_network)

        return mes_network

    def add_elements(
        self,
        mes_network: MESNetwork,
        nodes: Optional[List[Asset]] = None,
        connections: Optional[List[NetworkBuilderConnection]] = None,
        ports_one_to_one: bool = None,
        all_ports_must_have_connections: bool = None,
    ) -> MESNetwork:
        """Add new nodes and connections to the network.

        This works by creating a new MESNetwork object from the current one and adding the required
        nodes and connections to it. This is done to ensure checks are run on the new network.
        ports_one_to_one and all_ports_must_have connections can be updated to reflect the new
        network's properties.
        """

        # Set nodes and connections to empty lists if they are None
        if nodes is None:
            nodes = []

        if connections is None:
            connections = []

        new_network = self.build_network(
            nodes=mes_network.nodes + nodes,
            connections=mes_network.get_asset_object_connection_pairs() + connections,
            ports_one_to_one=ports_one_to_one
            if ports_one_to_one is not None
            else mes_network.ports_one_to_one,
            all_ports_must_have_connections=(
                all_ports_must_have_connections
                if all_ports_must_have_connections is not None
                else mes_network.all_ports_must_have_connections
            ),
        )

        return new_network

    def remove_elements(
        self,
        mes_network: MESNetwork,
        nodes: Optional[List[Asset]] = None,
        connections: Optional[List[NetworkBuilderConnection]] = None,
        ports_one_to_one: Optional[bool] = None,
        all_ports_must_have_connections: Optional[bool] = None,
    ) -> MESNetwork:
        """Remove nodes and connections to the network.

        This works by creating a new MESNetwork object from the current one and removing the
        specified nodes and connections to it. This is done to ensure checks are run on the new
        network. ports_one_to_one and all_ports_must_have connections can be updated to reflect the
        new network's properties.
        """

        # Set nodes and connections to empty lists if they are None
        if nodes is None:
            nodes = []

        if connections is None:
            connections = []

        # Remove nodes one by one
        new_node_list = mes_network.nodes.copy()

        for node in nodes:
            new_node_list.remove(node)

        # Remove connection one by one
        new_connections_list = mes_network.get_asset_object_connection_pairs()

        for connection in connections:
            new_connections_list.remove(connection)

        new_network = self.build_network(
            nodes=new_node_list,
            connections=new_connections_list,
            ports_one_to_one=ports_one_to_one
            if ports_one_to_one is not None
            else mes_network.ports_one_to_one,
            all_ports_must_have_connections=(
                all_ports_must_have_connections
                if all_ports_must_have_connections is not None
                else mes_network.all_ports_must_have_connections
            ),
        )

        return new_network

    def replace_elements(
        self,
        mes_network: MESNetwork,
        nodes: List[Tuple[Asset, Asset]],
        connection_specifier: Tuple = (),
        ports_one_to_one: Optional[bool] = None,
        all_ports_must_have_connections: Optional[bool] = None,
    ):
        """Replaces nodes with new nodes and preserves the original nodes connections.

        `nodes` is a list of asset pairs. The first asset is the asset to be replaced and the second is the replacement.
        e.g. nodes = [(ElectricalBus(), PartitionedMultiCommodityBus())]
        `connection_specifier` is provides extra information for the replacement connections. Normally it is enough to
        determine a connection just by specifying the two assets that should be connected. With multicommodity nodes,
        or partitioned nodes it is sometimes necessary to provide either the commodity
        e.g. connection_specifier = (Commodity.thermal) or both the commodity and the partition name e.g.
        connection_specifier = (Commodity.AC, "ac") so the network builder knows which ports to make the connection
        with.
        """

        # Determine the new list of connections. We preserve all existing connections only replacing those that were
        # connected to asset due to be removed and adding a new equivalent connection to the replacement node.
        current_connection_list = mes_network.get_asset_object_connection_pairs()
        connections_to_remove = []
        new_connections = []

        for existing_connection in current_connection_list:
            handled_connection = False
            for node_to_remove, replacement_node in nodes:
                # Replace an existing connection (to a node being removed ) with a equivalent connection but now
                # connected to the replacement node
                if existing_connection[0] == node_to_remove:
                    connections_to_remove.append(existing_connection)
                    new_connections.append(
                        (replacement_node, existing_connection[1])
                        + connection_specifier
                    )
                    handled_connection = True
                elif existing_connection[1] == node_to_remove:
                    connections_to_remove.append(existing_connection)
                    new_connections.append(
                        (existing_connection[0], replacement_node)
                        + connection_specifier
                    )
                    handled_connection = True
            if not handled_connection:
                # Keep all existing connections that are not connected to a node being replaced
                new_connections.append(existing_connection)

        # Determine new list of nodes after replacement...
        # ...start with all the existing nodes and remove nodes that will be replaced
        nodes_to_remove = [node_to_remove for node_to_remove, _ in nodes]
        nodes_to_keep = mes_network.nodes.copy()
        for node_to_remove in nodes_to_remove:
            nodes_to_keep.remove(node_to_remove)

        # ... add the new nodes
        nodes_to_add = [node_to_add for _, node_to_add in nodes]
        new_nodes = nodes_to_keep + nodes_to_add

        # Rebuild the network
        new_network = self.build_network(
            nodes=new_nodes,
            connections=new_connections,
            ports_one_to_one=ports_one_to_one
            if ports_one_to_one is not None
            else mes_network.ports_one_to_one,
            all_ports_must_have_connections=(
                all_ports_must_have_connections
                if all_ports_must_have_connections is not None
                else mes_network.all_ports_must_have_connections
            ),
        )

        return new_network

    def _parse_port_phase_from_node(self, mes_network: MESNetwork) -> MESNetwork:
        """Checks if there are ElectricalPorts without phase information and fills if possible.

        Args:
            mes_network: The MESNetwork to check and fill missing phase information on ElectricalPorts.

        Returns:
            mes_network: The MESNetwork that has been checked and filled with missing phase information on
            ElectricalPorts.
        """

        # This doesn't make sense to run if mes_network. all_ports_must_have_connections is False as there will be
        # phases on ports of unconnected nodes that can never be resolved.
        if not mes_network.all_ports_must_have_connections:
            return mes_network

        port_uid_to_port_uid_map = (
            mes_network.get_connection_port_uid_to_port_uid_mapping()
        )
        port_uid_to_node_uid_map = mes_network.get_port_uid_to_node_uid_mapping()
        node_uid_to_node_map = mes_network.get_node_uid_to_node_mapping()

        # Check each node
        for node in mes_network.nodes:
            # If node doesn't have a phases attribute, skip node.
            if not isinstance(node, Phasic):
                continue

            # Make mypy stop complaining about node not being an asset anymore
            node: Union[Asset, Phasic]

            # Check each port on a node
            for port in node.ports:
                # If the port is not an ElectricalPort, skip port.
                if not isinstance(port, ElectricalPort):
                    continue

                # Don't assign phases to DC ports
                if port.commodity is Commodity.DC:
                    continue

                # If there are already phases, skip port.
                # This should never be the case because the current network builder creates all port from scratch
                # without assigning phases until this functions is called.
                if port.phases != {Phase.UNKNOWN}:
                    continue

                # Check if the connected node has phase information
                connected_port_uid: str = port_uid_to_port_uid_map[port.uid]
                connected_node_uid = port_uid_to_node_uid_map[connected_port_uid]
                connected_node = node_uid_to_node_map[connected_node_uid]
                if hasattr(connected_node, "phases") and connected_node.phases != {
                    Phase.UNKNOWN
                }:
                    # Get the phases common to the connected port and the node
                    common_phases: set[Phase] = set.intersection(
                        connected_node.phases, node.phases
                    )

                    # Assign these phases if present
                    if common_phases:
                        port.phases = common_phases

        return mes_network


def _get_nodes_and_connections_from_ejson(
    ejson_filename: str,
    include_loads: bool = True,
) -> NodesAndConnections:
    """Function to parse from ejson file to MESNetwork object

    Args:
        ejson_filename: filename of the ejson
        include_loads: Include any loads that are in the ejson data. Defaults to True.
    Returns:
        mes_network: the MESNetwork object derived from the ejson file
    """

    # load the ejson file loop over each component and extract components
    ejson_components = ejson.util.netw_components(json.load(open(ejson_filename)))

    nodes: list[Asset] = list()
    network_builder_name_connections: list[Tuple[str, str]] = list()

    # Loop over each ejson component to get asset details and connections
    short_node_name_count: Dict[str, int] = {}
    node_name_to_short_node_name_map: Dict[str, str] = {}

    for name, kind, data in ejson_components:
        # Check ejson_component kind is in the map
        if kind.lower() not in ejson_to_mes_object_function_map.keys():
            raise ValueError(
                f"ejson type {kind} is not in MESObjectMap.ejson_to_mes.keys()"
            )

        # If ignore_loads is True, continue
        if kind.lower() == "load" and not include_loads:
            continue

        # Make a shortened name for the MES node
        if kind.lower() in short_node_name_count:
            short_node_name_count[kind.lower()] += 1
        else:
            short_node_name_count[kind.lower()] = 1

        short_node_name: str = (
            kind.lower() + "_" + str(short_node_name_count[kind.lower()])
        )
        node_name_to_short_node_name_map[name] = short_node_name
        node, node_connections = ejson_to_mes_object_function_map[kind.lower()](
            name=short_node_name, data=data
        )
        nodes.append(node)

        if len(node_connections) > 0:
            network_builder_name_connections.extend(node_connections)

    # Translate the second element in the network_builder_name_connections from long to short names
    fixed_connections: List[tuple] = []
    for connection in network_builder_name_connections:
        fixed_connections.append(
            (connection[0], node_name_to_short_node_name_map[connection[1]])
        )

    network_builder_name_connections = fixed_connections

    # Make a mes name to mes node map
    mes_node_name_to_node_map: Dict[str, Asset] = {node.name: node for node in nodes}

    # Convert network_builder_connections from mes_node_names to mes_nodes
    network_builder_connections: List[Tuple[Asset, Asset]] = list()

    # For each node_name connection, convert to a node connection
    for connection in network_builder_name_connections:
        network_builder_connections.append(
            (
                mes_node_name_to_node_map[connection[0]],
                mes_node_name_to_node_map[connection[1]],
            )
        )

    return nodes, network_builder_connections


def _check_graph_contains_mes_object_data(
    graph: nx.MultiGraph | nx.MultiDiGraph,
) -> None:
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
            raise KeyError(
                f"The networkx graph node {node_data[0]} does not contain a 'mes_object' key."
            )
        if node_data[-1]["mes_object"] is None:
            raise ValueError(
                f"The networkx graph node {node_data[0]} contains no 'mes_object' information."
            )

    # Ensure there is information in the "mes_network" graph.edges.data()
    for edge_data in graph.edges.data():
        if "mes_object" not in edge_data[-1]:
            raise KeyError(
                f"The networkx graph edges {edge_data[0], edge_data[1]} do not contain 'mes_object' data."
            )
        if edge_data[-1]["mes_object"] is None:
            raise ValueError(
                f"The networkx graph edge {edge_data[0], edge_data[1]} contains no 'mes_object' information."
            )


def from_graph(graph: nx.MultiDiGraph) -> MESNetwork:
    """Convert a networkx graph object to a MESNetwork object.

    Attributes of the nodes and edges of the networkx graph need to be valid MESNetwork objects.

    Args:
        graph: A networkx graph object to be converted.

    Returns:
        mes_network: Converted MESNetwork object.
    """

    # Ensure this only works on directed graphs for now.
    if not isinstance(graph, nx.MultiDiGraph):
        raise TypeError(
            "Graph needs to be directed to ensure flow direction is preserved."
        )

    # Check all the node and edge data is present
    _check_graph_contains_mes_object_data(graph)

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
