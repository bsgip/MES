import json
from typing import Dict, List, Tuple

import ejson

from mes.domain.base import Asset
from mes.parser.ejson_map import ejson_to_mes_object_function_map
from mes.parser.echo_map import mes_node_to_echo_node, mes_connection_to_echo_connection
from mes.custom_types import NetworkBuilderConnection

from echo.echo_models import OptimisationGraph

NodesAndConnections = tuple[list[Asset], list[tuple[Asset, Asset]]]

class Parser:
    """Class to parse to and from MESNetwork object"""

    @classmethod
    def from_ejson(cls, ejson_filename: str) -> NodesAndConnections:
        """Function to parse from ejson file to MESNetwork object

        Args:
            ejson_filename: filename of the ejson

        Returns:
            mes_network: the MESNetwork object derived from the ejson file
        """

        # load the ejson file loop over each component and extract components
        ejson_components = ejson.util.netw_components(json.load(open(ejson_filename)))

        nodes: List[Asset] = list()
        network_builder_name_connections: List[Tuple[str, str]] = list()

        # Loop over each ejson component to get asset details and connections
        for name, kind, data in ejson_components:

            # Check ejson_component kind is in the map
            if kind.lower() not in ejson_to_mes_object_function_map.keys():
                raise ValueError(f"ejson type {kind} is not in MESObjectMap.ejson_to_mes.keys()")

            node, node_connections = ejson_to_mes_object_function_map[kind.lower()](name, data)
            nodes.append(node)

            if len(node_connections) > 0:
                network_builder_name_connections.append(node_connections)

        # Flatten the node_connections, currently list of lists
        network_builder_name_connections = [name for sublist in network_builder_name_connections for name in sublist]

        # Make a mes name to mes node map
        mes_node_name_to_node_map: Dict[str, Asset] = {node.name: node for node in nodes}

        # Convert network_builder_connections from mes_node_names to mes_nodes
        network_builder_connections: List[Tuple[Asset, Asset]] = list()

        # For each node_name connection, convert to a node connection
        for connection in network_builder_name_connections:
            network_builder_connections.append(
                (mes_node_name_to_node_map[connection[0]], mes_node_name_to_node_map[connection[1]])
            )

        return nodes, network_builder_connections

    @classmethod
    def to_echo(cls, nodes: List[Asset], connections: List[NetworkBuilderConnection]) -> OptimisationGraph:
        """Takes MES nodes and connections are constructs an equivalent echo network.

        Args:
            nodes: List of MES nodes to be parsed into echo nodes
            connections: List of MES connections to be parsed into echo edges

        Returns:
            echo_network: an echo OptimisationGraph containing echo nodes and edges
        """

        # Instantiate the echo_network
        echo_network = OptimisationGraph()

        # Convert all the nodes. mes_node_to_echo_node updates the echo_network
        for node in nodes:
            mes_node_to_echo_node(mes_node=node, echo_network=echo_network)

        # Add echo edges from mes connections. mes_connection_to_echo_connection updates the echo_network
        for connection in connections:
            mes_connection_to_echo_connection(mes_connection=connection, echo_network=echo_network)

        return echo_network
