# """Definitions of MESNetwork class."""
import pickle
from collections import Counter
from typing import Dict, List

import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
from iteration_utilities import duplicates
from pydantic import BaseModel, Field, root_validator

from src.mes.domain.base import Asset, Port, Connection


class MESNetwork(BaseModel):
    # _allowed_node_types = objects
    nodes: List[Asset] = Field(description="List of energy network Assets")
    connections: List[Connection] = Field(description="List of connections between network Assets")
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
        """Check that for each commodity in the network there are at least two ports to create an edge for commodity flow.
        """

        if not values.get("ports_one_to_one"):
            return values

        port_commodities = [port.commodity for node in values.get("nodes") for port in node.ports]

        for commodity, count in Counter(port_commodities):
            if count == 1:
                raise ValueError(f"Commodity {commodity} has only one port in total. Needs at least two.")

        return values

    @root_validator()
    def _check_port_flows_set_is_valid(cls, values):
        """Check for port flow matching. n(both) - np.abs(n(import)-n(export)) => 0 to be a valid set
        of port flow combinations.
        """

        if not values.get("ports_one_to_one"):
            return values

        port_flows = [port.flow_direction for node in values.get("nodes") for port in node.ports]
        port_flows_freq = Counter(port_flows)

        if port_flows_freq[3] - np.abs(port_flows[1] - port_flows_freq[2]) < 0:
            raise ValueError("The set of port flows are incompatible")

        return values

    def add_node(self, node: Asset):
        pass

    def add_connection(self, connection: Connection):
        pass

    def connect_nodes(self, node_1: Asset, node_2: Asset, port_1: Port = None, port_2: Port = None):
        pass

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
        nx.draw_networkx(self.graph, labels=node_labels, with_labels = True)
        ax = plt.gca()
        ax.margins(0.20)
        plt.axis("off")
        plt.show()