import itertools

import networkx as nx
import numpy as np

from mes.custom_types import NetworkBuilderConnection
from mes.domain.base import Asset
from mes.domain.configuration import Commodity, PortFlow
from mes.domain.state import StateConnection, StateNode, StatePort
from mes.network import MESNetwork, MESNetworkBuilder
from mes.state_network import StateNetwork


class StateNetworkParser:
    @classmethod
    def from_nx(cls, graph: nx.Graph) -> StateNetwork:

        # Ensure graph is directed.
        if not (isinstance(graph, nx.DiGraph) or isinstance(graph, nx.MultiDiGraph)):
            raise TypeError(
                f"'graph' is not a directed graph (type nx.DiGraph or nx.MultiDiGraph). It is of type {type(graph)}"
            )

        # Maps StateNode name to StateNode
        nodes: dict[str, StateNode] = {}

        # Maps StatePort name to StatePort
        ports: dict[str, StatePort] = {}

        # Keep of track of which node each port is associated with
        port_to_node_map: dict[str, str] = {}

        # Gather the StateConnections in a list
        connections: list[StateConnection] = []

        # Build nodes
        for node in graph.nodes:
            # Extract data form the networkx node
            node_name = node
            node_data = graph.nodes[node]

            # Construct state nodes. Ports will be added later. Origin network will be added later.
            state_node = StateNode(
                name=node_name,
                commodity=Commodity.State,
                ports=[],
                connectivity=node_data["connectivity"],
                interventions=node_data["interventions"],
                is_origin=True if node_data["interventions"] == 0 else False,
            )

            nodes[node_name] = state_node

        # Add ports
        for edge in graph.edges:
            # Extract data from the networkx edge
            node1_name = edge[0]
            node2_name = edge[1]
            port1_name = f"{node1_name}_to_{node2_name}"
            port2_name = f"{node2_name}_to_{node1_name}"

            # Check if these ports already exist in the ports map, then go to the next edge
            if port1_name in ports.keys():
                # If they already exist, we're finding bi-directional edges. Update flow_direction
                # TODO: This might break some thing cos of pydantic stuff
                ports[port1_name].flow_direction = PortFlow.Both
                ports[port2_name].flow_direction = PortFlow.Both
                continue

            # First port
            port1 = StatePort(
                name=port1_name,
                commodity=Commodity.State,
                transform=nodes[node2_name].connectivity
                - nodes[node1_name].connectivity,
                flow_direction=PortFlow.Export,
            )

            # Second port
            port2 = StatePort(
                name=port2_name,
                commodity=Commodity.State,
                transform=nodes[node1_name].connectivity
                - nodes[node2_name].connectivity,
                flow_direction=PortFlow.Import,
            )

            # Add ports to ports maps
            ports = ports | {port1.name: port1, port2.name: port2}

            # Add port and node to port to node map
            port_to_node_map[port1_name] = node1_name
            port_to_node_map[port2_name] = node2_name

        # Add ports to their associated node
        for port_name, port in ports.items():
            nodes[port_to_node_map[port_name]].ports.append(port)

        # Add connections
        # This needs to be done after everything else as we need to ensure that the modifications to ports have be
        # finalised otherwise we'll end up with pydantic objection replication issues
        for edge in graph.edges:
            # Extract data from the networkx edge
            node1_name = edge[0]
            node2_name = edge[1]
            port1_name = f"{node1_name}_to_{node2_name}"
            port2_name = f"{node2_name}_to_{node1_name}"

            connections.append(
                StateConnection(
                    commodity=Commodity.State,
                    asset1=nodes[node1_name],
                    asset2=nodes[node2_name],
                    p1=ports[port1_name],
                    p2=ports[port2_name],
                )
            )

        # Create the state network
        state_network = StateNetwork(
            nodes=list(nodes.values()),
            connections=connections,
            ports_one_to_one=True,
            all_ports_must_have_connections=True,
            origin_state=None,  # TODO: Update this later
        )

        return state_network

    def _get_index_tuples_from_connectivity(
        connectivity: np.ndarray,
    ) -> tuple[tuple[int, int]]:

        # Check that connectivity it a 2d array. Raise error if it isn't 2.
        if np.ndim(connectivity) != 2:
            raise ValueError(
                f"The connectivity array should have dimension of 2, it has {np.ndim(connectivity)}."
            )

        raw_indices = np.nonzero(connectivity)
        indices = []
        for i in range(np.shape(raw_indices[0])[0]):
            current_index = (raw_indices[0][i], raw_indices[1][i])
            if (current_index[1], current_index[0]) in indices:
                continue
            else:
                indices.append(current_index)

        return tuple(indices)

    def _get_asset_list_from_index_tuples(
        index_tuples: tuple[tuple[int, int]], index_to_asset_map: dict[str, Asset]
    ) -> list[Asset]:
        index_list = []
        for indices in index_tuples:
            index_list.append(list(indices))

        # Flatten the index_list
        index_list = [indices for indices in index_list]
        index_list = list(set((itertools.chain.from_iterable(index_list))))

        mes_nodes = [index_to_asset_map[index] for index in index_list]

        return mes_nodes

    def _get_mes_connections_from_index_tuples(
        index_tuples: tuple[tuple[int, int]],
        index_to_asset_map: dict[str, Asset],
    ) -> NetworkBuilderConnection:

        mes_connections = []
        for indices in index_tuples:
            mes_connections.append(
                (index_to_asset_map[indices[0]], index_to_asset_map[indices[1]])
            )

        return mes_connections

    @classmethod
    def state_node_to_mes_network(
        cls, state_node: StateNode, index_to_asset_map: dict[str, Asset]
    ) -> MESNetwork:
        index_tuples = cls._get_index_tuples_from_connectivity(
            connectivity=state_node.connectivity
        )
        mes_nodes = cls._get_asset_list_from_index_tuples(
            index_tuples=index_tuples,
            index_to_asset_map=index_to_asset_map,
        )
        mes_connections = cls._get_mes_connections_from_index_tuples(
            index_tuples=index_tuples,
            index_to_asset_map=index_to_asset_map,
        )

        mes_network_builder = MESNetworkBuilder()
        mes_network = mes_network_builder.build_network(
            nodes=mes_nodes, connections=mes_connections
        )

        return mes_network
