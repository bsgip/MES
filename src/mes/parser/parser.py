import json
from typing import Dict, List, Tuple

import ejson
from echo.models.base import OptimisationGraph

from mes.custom_types import NetworkBuilderConnection, FirmInputFiles
from mes.domain.base import Asset, Connection
from mes.parser.echo_map import mes_connection_to_echo_connection, mes_node_to_echo_node
from mes.parser.ejson_map import ejson_to_mes_object_function_map
from mes.parser.firm_map import get_firm_data, firm_node_to_mes_node, firm_connection_to_mes_connection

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
        short_node_name_count: Dict[str, int] = {}
        node_name_to_short_node_name_map: Dict[str, str] = {}

        for name, kind, data in ejson_components:
            # Check ejson_component kind is in the map
            if kind.lower() not in ejson_to_mes_object_function_map.keys():
                raise ValueError(f"ejson type {kind} is not in MESObjectMap.ejson_to_mes.keys()")

            # Make a shortened name for the MES node
            if kind.lower() in short_node_name_count:
                short_node_name_count[kind.lower()] += 1
            else:
                short_node_name_count[kind.lower()] = 1

            short_node_name: str = kind.lower() + "_" + str(short_node_name_count[kind.lower()])
            node_name_to_short_node_name_map[name] = short_node_name
            node, node_connections = ejson_to_mes_object_function_map[kind.lower()](name=short_node_name, data=data)
            nodes.append(node)

            if len(node_connections) > 0:
                network_builder_name_connections.extend(node_connections)

        # Translate the second element in the network_builder_name_connections from long to short names
        fixed_connections: List[tuple] = []
        for connection in network_builder_name_connections:
            fixed_connections.append((connection[0], node_name_to_short_node_name_map[connection[1]]))

        network_builder_name_connections = fixed_connections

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
    def to_echo(cls, nodes: List[Asset], connections: List[Connection]) -> OptimisationGraph:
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

    @classmethod
    def from_firm(cls, firm_input_files: FirmInputFiles) -> NodesAndConnections:
        """Function to parse from FIRM model input file/s to a MESNetwork object.

        Returns:
            mes_network: the MESNetwork object derived from the ejson file.
        """

        # Get the required data for building the firm model from csvs
        firm_data: dict[str, dict] = get_firm_data(firm_input_files=firm_input_files)

        # Get the mes_assets and a description of how they're connected
        mes_assets, connections = firm_node_to_mes_node(firm_data_by_type=firm_data)

        # Change the connections into a format readable for the MESNetworkBuilder
        network_builder_connections: list[NetworkBuilderConnection] = firm_connection_to_mes_connection(
            mes_assets=mes_assets,
            connections=connections,
        )

        return mes_assets, network_builder_connections

