# """Definitions of MESNetwork class."""
from collections import Counter
from typing import Dict, List

import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
from iteration_utilities import duplicates
from pydantic import BaseModel, Field, root_validator

from src.mes.domain.base import Asset, Connection, Port


class MESNetwork(BaseModel):
    # _allowed_node_types = objects
    nodes: List[Asset] = Field(default=[], description="List of energy network Assets")
    connections: List[Connection] = Field(default=[], description="List of connections between network Assets")
    ports_one_to_one: bool = Field(
        default=False,
        description="True if all ports are connected one-to-one, False if one-to-many or many-to-many.",
    )
    all_ports_must_have_connections: bool = Field(
        default=True,
        description="True if all ports must have at least one connection, False if they may have no " "connections.",
    )

    @root_validator()
    def _check_port_uniqueness(cls, values):
        """All ports must be unique."""
        if "nodes" not in values:
            raise ValueError("There are no nodes in this network.")

        node_ports = [port.name for node in values.get("nodes") for port in node.ports]
        if len(list(duplicates(node_ports))) > 0:
            raise ValueError(
                f"Ports in this network are not unique. Offending ports are: " f"{set(duplicates(node_ports))}"
            )

        return values

    @root_validator()
    def _check_all_ports_have_connections(cls, values):
        """Make sure all ports are associated with a connection object."""
        if values.get("all_ports_must_have_connections") and ("nodes" in values):
            # Get set of all port names from nodes
            node_ports = set([port.name for node in values.get("nodes") for port in node.ports])

            # Get set of all port names from connections
            connection_ports = []

            for connection in values.get("connections"):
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
    def _check_ports_are_one_to_one(cls, values):
        """Only check if ports are connected to other ports with a one-to-one mapping."""
        if values.get("ports_one_to_one") and ("connections" in values):
            # Get all ports in connections
            connection_ports = []

            for connection in values.get("connections"):
                connection_ports.append(connection.p1.name)
                connection_ports.append(connection.p2.name)

            many_to_one_ports = list(duplicates(connection_ports))

            if len(many_to_one_ports) != 0:
                raise ValueError(f"Ports are not connected one-to-one. Offending ports are: {many_to_one_ports}")

        return values

    @root_validator()
    def _check_more_than_one_port_for_each_commodity(cls, values):
        """Check that for each commodity in the network there are at least two ports to create an
        edge for commodity flow.
        """
        # No point in running this check if ports_one_to_one is False
        if not values.get("ports_one_to_one"):
            return values

        # Get the frequency of the commodities of each port
        port_commodities = [port.commodity for node in values.get("nodes") for port in node.ports]
        commodity_freq = Counter(port_commodities)

        # Check to see if there is only 1 port for any specific commodity. If there is raise an error.
        for commodity in commodity_freq:
            if commodity_freq[commodity] == 1:
                raise ValueError(f"Commodity {commodity} has only one port in total. Needs at least two.")

        return values

    @root_validator()
    def _check_port_flows_set_is_valid(cls, values):
        """Check for port flow matching. n(both) - np.abs(n(import)-n(export)) => 0 to be a valid set
        of port flow combinations.
        """
        if not values.get("ports_one_to_one"):
            return values

        if not values.get("all_ports_must_have_connections"):
            return values

        # Get all port flows
        port_flows = [port.flow_direction for node in values.get("nodes") for port in node.ports]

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

    @property
    def nodes_name_dict(self):
        """Dictionary of nodes with name key and object as value."""
        return {node.name: node for node in self.nodes}

    def port_to_node_dict(self) -> Dict:
        """Returns a dictionary of Port.uid: Asset.uid"""
        return {port.uid: node.uid for node in self.nodes for port in node.ports}

    def list_connections_tuples(self):
        """Dictionary of connections with name key and object as value."""
        return [(connection.asset1.name, connection.asset2.name) for connection in self.connections]

    @property
    def graph(self):
        """Dictionary of Asset's ports with name key."""
        graph = nx.Graph()
        graph.add_nodes_from(self.nodes_name_dict)
        graph.add_edges_from(self.list_connections_tuples())
        return graph

    def plot_graph(self, short_names=False):
        """Dictionary of Asset's ports with name key."""
        if short_names:
            node_labels = {k: v.object_type_id() for k, v in self.nodes_name_dict.items()}
        else:
            node_labels = {k: k for k in self.graph.nodes}
        nx.draw_networkx(self.graph, labels=node_labels, with_labels=True)
        ax = plt.gca()
        ax.margins(0.20)
        plt.axis("off")
        plt.show()

    def add_elements(
        self,
        nodes: list = [],
        connections: list = [],
        ports_one_to_one: bool = None,
        all_ports_must_have_connections: bool = None,
    ):
        """Add new nodes and connections to the network.

        This works by creating a new MESNetwork object from the current one and adding the required
        nodes and connections to it. This is done to ensure checks are run on the new network.
        ports_one_to_one and all_ports_must_have connections can be updated to reflect the new
        network's properties.
        """
        new_network = MESNetwork(
            nodes=self.nodes + nodes,
            connections=self.connections + connections,
            ports_one_to_one=ports_one_to_one if ports_one_to_one is not None else self.ports_one_to_one,
            all_ports_must_have_connections=all_ports_must_have_connections
            if all_ports_must_have_connections is not None
            else self.all_ports_must_have_connections,
        )

        return new_network

    def remove_elements(
        self,
        nodes: list = [],
        connections: list = [],
        ports_one_to_one: bool = None,
        all_ports_must_have_connections: bool = None,
    ):
        """Remove nodes and connections to the network.

        This works by creating a new MESNetwork object from the current one and removing the
        specified nodes and connections to it. This is done to ensure checks are run on the new
        network. ports_one_to_one and all_ports_must_have connections can be updated to reflect the
        new network's properties.
        """
        # Remove nodes one by one
        new_node_list = self.nodes.copy()
        for node in nodes:
            new_node_list.remove(node)

        # Remove connection one by one
        new_connections_list = self.connections.copy()
        for connection in connections:
            new_connections_list.remove(connection)

        new_network = MESNetwork(
            nodes=new_node_list,
            connections=new_connections_list,
            ports_one_to_one=ports_one_to_one if ports_one_to_one is not None else self.ports_one_to_one,
            all_ports_must_have_connections=all_ports_must_have_connections
            if all_ports_must_have_connections is not None
            else self.all_ports_must_have_connections,
        )

        return new_network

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

    def connect_nodes(self, node_1: Asset, node_2: Asset, port_1: Port = None, port_2: Port = None):
        connection = node_1.connect_to(
            to_asset=node_2,
            self_port=port_1,
            to_port=port_2,
        )
        return connection
