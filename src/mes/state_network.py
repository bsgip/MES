# TODO Currently uses name as an identifier in a lot of places. Probably want to change this to uid

import itertools
from typing import Dict, List, Optional, Tuple

import networkx as nx
import numpy as np
import pandas as pd
import shortuuid
from pydantic import BaseModel as PydanticBaseModel
from pydantic import Field

from mes.domain.base import Asset
from mes.domain.configuration import PortFlow
from mes.domain.state import StateConnection, StateNode, StatePort
from mes.network import MESNetwork

ConnectionPair = tuple[tuple[Asset, Asset], tuple[Asset, Asset]]


# TODO: Make this inherit from MESNetwork for the checks
class StateNetwork(PydanticBaseModel):
    nodes: list[StateNode] = Field(default=[], description="List of state network states.")
    connections: list[StateConnection] = Field(
        default=[],
        description="List of StateConnections between StateNodes, or list of tuples of StateNodes to be connected.",
    )
    ports_one_to_one: bool = Field(
        default=False, description="True if all ports are connected one-to-one, False if one-to-many or many-to-many."
    )
    all_ports_must_have_connections: bool = Field(
        default=True,
        description="True if all ports must have at least one connection, False if they may have no connections.",
    )
    origin_state: Optional[pd.DataFrame]

    class Config:
        arbitrary_types_allowed = True

    def get_node_name_to_node_mapping(self) -> Dict:
        """returns a dictionary of nodes with name key and object as value."""
        return {node.name: node for node in self.nodes}

    def to_graph(self) -> nx.MultiGraph:
        """Parses the StateNetwork into a networkx Multigraph object.

        TODO: Extend to MultiDiGraph

        Returns:
            networkx.MultiGraph

        """

        g = nx.MultiGraph()
        g.add_nodes_from((k, dict(mes_object=v)) for k, v, in self.get_node_name_to_node_mapping().items())
        connections = [(connection.asset1.name, connection.asset2.name) for connection in self.connections]
        g.add_edges_from(connections)

        return g


class StateNetworkBuilder:
    def __init__(self) -> None:
        pass

    def build_network(
        self,
        mes_network: MESNetwork,
        attachments: dict[Asset, list[Asset]],
        disallowed_concurrent_connections: list[tuple[tuple[Asset, Asset], tuple[Asset, Asset]]] | None = None,
        generate_mes_networks_at_nodes: bool = False,
    ) -> StateNetwork:
        """Build a StateNetwork given one MESNetwork and a dictionary of what assets can have multiple configurations

        Transformations between one state and another are stored in ports connecting those two states.

        Args:
            mes_network:
            attachments:
            generate_mes_networks_at_nodes: If True, a MESNetwork will be generated at each StateNode. If False,
                they will not.

        Returns:
            StateNetwork

        """
        # We will assume for the moment that each key in attachments can only be attached to one other asset
        # states =
        if generate_mes_networks_at_nodes:
            raise NotImplementedError

        origin_state_df = mes_network.get_connectivity_dataframe(identifier="name")

        # Check that each asset in attachments has a valid max_number_of_ports attribute and return it
        assets_max_connections_df = self._check_and_get_max_connections(attachments, origin_state_df)

        # Calculate all possible combinations of connections
        possible_transitions_df = self._calculate_possible_state_transitions(attachments, origin_state_df)

        # Calculate states that don't break number of max connections attribute for each asset in attachments
        allowed_states = self._calculate_allowed_states(
            possible_transitions_df=possible_transitions_df,
            origin_state_df=origin_state_df,
            assets_max_connection_df=assets_max_connections_df,
            disallowed_concurrent_connections=disallowed_concurrent_connections,
        )

        # Get any mobile assets in the network
        mobile_assets = mes_network.get_mobile_assets()

        # Calculate the allow state transitions, taking into account mobile assets
        allowed_state_transitions = self._calculate_allowed_state_transitions(
            allowed_states=allowed_states,
            mobile_assets=mobile_assets,
        )

        # Use allowed states and allowed transitions to build the StateNetwork
        state_network = self._convert_allowed_states_and_transitions_into_state_network(
            allowed_states=allowed_states,
            allowed_state_transitions=allowed_state_transitions,
            origin_mes_network=mes_network,
            origin_state_df=origin_state_df,
        )

        return state_network

    def _calculate_possible_state_transitions(
        self,
        attachments: dict[Asset, list[Asset]],
        origin_state_df: pd.DataFrame,
    ) -> pd.DataFrame:
        """Calculates a matrix representation of attachments in a dataframe.

        This function returns a symmetric matrix with each row and corresponding column representing one asset in
        the origin_state_df. Entries with a non-zero are combinations of assets that can be attached to one
        another (ie. a connection may be formed about between the two assets). A zero entry indicates these assets
        cannot be attached to one another.


        Args:
            attachments: A dictionary defining a 'movable' asset as the key, and a list of assets it can be
                attached to as the value.
            origin_state_df: The dataframe describing the connectivity of the origin state. Use
                MESNetwork.get_connectivity to derive this.

        Returns:
            possible_transitions_df: A symmetric matrix as a dataframe containing all asset combinations that can be
                 made. The rows and columns of the dataframe is the identifier of each asset.

        """
        # Instantiate a new dataframe to hold all the possible transitions
        possible_transitions_df = origin_state_df.copy()
        possible_transitions_df *= 0

        for attachable_asset, receiving_assets in attachments.items():
            for receiving_asset in receiving_assets:
                possible_transitions_df.loc[attachable_asset.name, receiving_asset.name] += 1
                possible_transitions_df.loc[receiving_asset.name, attachable_asset.name] += 1

        return possible_transitions_df

    def _calculate_allowed_states(
        self,
        possible_transitions_df: pd.DataFrame,
        origin_state_df: pd.DataFrame,
        assets_max_connection_df: pd.DataFrame,
        disallowed_concurrent_connections: list[tuple[tuple[Asset, Asset], tuple[Asset, Asset]]] | None = None,
    ) -> dict[str, pd.DataFrame]:
        """Takes possible state transitions dataframe and permutes over each combination to create the set of all
        valid states.

        Args:
            possible_transitions_df:
            origin_state_df:

        Returns:

        """

        # Find indices of all the non-zero entries in possible_transitions_df
        possible_transitions = possible_transitions_df.to_numpy()
        non_zero_indices = np.transpose(np.nonzero(possible_transitions))

        # Drop the symmetric pair (in the upper right - as a random choice)
        temp = list()
        for row in non_zero_indices:
            if row[0] > row[1]:
                temp.append(list(row))
        non_zero_indices = np.array(temp)

        # Permute the non-zero indices. Need to include and equal length of Nones to allow for all
        # possible combinations of asset/s being connected (on not) to receiving asset/s
        index_combinations = list(
            itertools.combinations(
                list(non_zero_indices) + [None] * non_zero_indices.shape[0], r=non_zero_indices.shape[0]
            )
        )

        # Turn everything in the list index_combinations into a tuple otherwise not hashable errors will result
        index_combinations = [
            tuple([tuple(y) if isinstance(y, np.ndarray) else y for y in x]) for x in index_combinations
        ]

        # Get unique entries in index_combinations
        index_combinations = set(index_combinations)

        # Generate allowed states
        allowed_states = {}
        for index_combination in index_combinations:
            # Define a new dataframe detailing the connectivity of the new state
            new_state_df = origin_state_df.copy()

            for index in index_combination:
                if index is not None:
                    new_state_df.iloc[index[0], index[1]] += 1
                    new_state_df.iloc[index[1], index[0]] += 1

            # Check if the new state is valid. If it isn't, don't add to dictionary and restart loop
            if self._is_state_invalid(new_state_df, assets_max_connection_df):
                continue

            # Check if the new state is not in the disallowed_concurrent_connections. If it isn't, don't add to
            # dictionary and restart loop
            if disallowed_concurrent_connections is not None:
                if self._is_state_invalid_by_disallowed_concurrent_connections(
                    new_state_df, disallowed_concurrent_connections
                ):
                    continue

            # Add new state to the dictionary of states. Key will be a uid, unless it is the origin, then it will be
            # "origin"
            if not any(index_combination):
                allowed_states["origin"] = new_state_df
            else:
                allowed_states[str(shortuuid.uuid())] = new_state_df

        return allowed_states

    def _is_state_invalid(
        self,
        state_df: pd.DataFrame,
        assets_max_connection_df: pd.DataFrame,
    ) -> bool:
        # Get the total number of connections per asset in the state
        total_state_connections_df = pd.DataFrame(state_df.sum(axis=1), columns=["n_connections"])

        # If max number of connections < actual number of connections for any asset, return True. Else False.
        invalid: bool = assets_max_connection_df.lt(total_state_connections_df).any().values[0]

        return invalid

    def _is_state_invalid_by_disallowed_concurrent_connections(
        self,
        new_state_df: pd.DataFrame,
        disallowed_concurrent_connections: list[tuple[tuple[Asset, Asset], tuple[Asset, Asset]]],
    ) -> bool:
        for disallowed_concurrent_connection in disallowed_concurrent_connections:
            connection_sum = (
                new_state_df.loc[
                    disallowed_concurrent_connection[0][0].name, disallowed_concurrent_connection[0][1].name
                ]
                + new_state_df.loc[
                    disallowed_concurrent_connection[1][0].name, disallowed_concurrent_connection[1][1].name
                ]
            )

            if connection_sum > 1:
                return True

        return False

    def _check_and_get_max_connections(
        self,
        attachments: Dict[Asset, List[Asset]],
        origin_state_df: pd.DataFrame,
    ) -> pd.DataFrame:
        # We need to use the max_number_of_ports attribute in all assets to ensure a limit on how many connections
        # can be made between assets in attachments. Check that each asset in attachments has a valid
        # max_number_of_ports
        assets_max_connections = list()

        for key, values in attachments.items():
            if key.max_number_of_ports is None:
                raise ValueError(
                    f"max_number_of_ports needs to be set to create a state network. Offending asset is:"
                    f"name: {key.name}"
                    f"uid: {key.uid}"
                )
            assets_max_connections.append((key.name, key.max_number_of_ports))

            for asset in values:
                if asset.max_number_of_ports is None:
                    raise ValueError(
                        f"max_number_of_ports needs to be set to create a state network. Offending asset is:"
                        f"name: {key.name}"
                        f"uid: {key.uid}"
                    )
                assets_max_connections.append((asset.name, asset.max_number_of_ports))

        assets_max_connections = set(assets_max_connections)

        # Create a new dataframe
        assets_max_connections_df = pd.DataFrame(index=origin_state_df.index, columns=["n_connections"])

        # Add values to it
        for item in assets_max_connections:
            assets_max_connections_df.loc[item[0]] = item[1]

        return assets_max_connections_df

    def _calculate_allowed_state_transitions(
        self,
        allowed_states: dict[str, pd.DataFrame],
        mobile_assets: dict[str, Asset],
    ) -> dict[str, dict[str, pd.DataFrame]]:
        # If there's no mobile assets
        if mobile_assets:
            return self._calculate_allowed_state_transitions_any_dynamic_assets(
                allowed_states=allowed_states,
                mobile_assets=mobile_assets,
            )
        else:
            return self._calculate_allowed_state_transitions_only_static_assets(allowed_states=allowed_states)

    def _calculate_allowed_state_transitions_only_static_assets(
        self,
        allowed_states: dict[str, pd.DataFrame],
    ) -> dict[str, dict[str, pd.DataFrame]]:
        allowed_state_transitions = {}

        # Loop over all possible state transitions
        for state_name_i, state_i in allowed_states.items():
            for state_name_j, state_j in allowed_states.items():
                # Skip checking if a state can transition to itself. It cannot.
                if state_name_i == state_name_j:
                    continue

                # Calculate the transition df
                transition_df = state_j - state_i

                # Check for negative values in the transition df, ie. something has been removed. Disallow this
                # transition as things can only be added to the base network, not removed.
                if (transition_df < 0).any().any():
                    continue

                allowed_state_transitions.setdefault(state_name_i, {}).update({state_name_j: transition_df})

        return allowed_state_transitions

    def _calculate_allowed_state_transitions_any_dynamic_assets(
        self,
        allowed_states: dict[str, pd.DataFrame],
        mobile_assets: dict[str, Asset],
    ) -> dict[str, dict[str, pd.DataFrame]]:
        allowed_state_transitions = {}

        # Loop over all possible state transitions
        for state_name_i, state_i in allowed_states.items():
            for state_name_j, state_j in allowed_states.items():
                # Skip checking if a state can transition to itself. It cannot.
                if state_name_i == state_name_j:
                    continue

                # Calculate the transition df
                transition_df: pd.DataFrame = state_j - state_i

                # Get a list of the static asset names
                static_asset_names: list[str] = list(set(list(transition_df)) - set(mobile_assets.keys()))

                # Check that there are no negative transition values for static assets
                if (transition_df.loc[static_asset_names, static_asset_names] < 0).any().any():
                    continue

                # Add this transition to the dictionary of allowed transitions
                allowed_state_transitions.setdefault(state_name_i, {}).update({state_name_j: transition_df})

        return allowed_state_transitions

    def _convert_allowed_state_transitions_to_connection_pairs(
        self,
        allowed_state_transitions: dict[str, dict[str, pd.DataFrame]],
    ) -> List[Tuple[str, str]]:
        """Convert the allowed states dictionary to a list of allowed state transition tuples.

        Args:
            allowed_state_transitions: dictionary of state name and state allowed to transition to, along with the
            associated transition matrix.

        Returns:
            A list of allowed transitions from one state to another.

        """
        state_connection_pairs = []

        for state_name_i, value in allowed_state_transitions.items():
            for item in value:
                state_connection_pairs.append((state_name_i, item))

        return state_connection_pairs

    def _create_state_ports_from_state_connection_pairs(
        self,
        state_connection_pairs: list[tuple[str, str]],
        allowed_state_transitions: dict[str, dict[str, pd.DataFrame]],
    ) -> dict[str, dict[str, StatePort]]:
        """

        Args:
            state_connection_pairs: Pairs of state strings defining state connections.
            allowed_state_transitions: dictionary of state name and state allowed to transition to, along with the
            associated transition matrix.

        Returns:
            state_ports: A dictionary with a key of the str of the state_node the port is attached to,
                and value of the str of the state_node the port is going to as well as the StatePort.

        """
        # Create StateNodes and StatePorts dicts
        state_ports = {}
        ports_already_added: list[tuple[str, str]] = []

        for state_1, state_2 in state_connection_pairs:
            # If the port has already been added before, don't add it again
            if (state_1, state_2) in ports_already_added:
                continue

            # Check if (state_2, state_1) in state_connection_pairs
            if (state_2, state_1) in state_connection_pairs:
                port_flow_1 = PortFlow.Both
                port_flow_2 = PortFlow.Both
            else:
                port_flow_1 = PortFlow.Export
                port_flow_2 = PortFlow.Import

            # Check if the transform dataframe exists for each direction
            # state_1 to state_2 transform
            if state_1 in allowed_state_transitions:
                if state_2 in allowed_state_transitions[state_1]:
                    transform_1 = allowed_state_transitions[state_1][state_2]
                else:
                    transform_1 = None
            else:
                transform_1 = None

            # state_2 to state_1 transform
            if state_2 in allowed_state_transitions:
                if state_1 in allowed_state_transitions[state_2]:
                    transform_2 = allowed_state_transitions[state_2][state_1]
                else:
                    transform_2 = None
            else:
                transform_2 = None

            # Add the port at the first end of the connection
            state_ports.setdefault(state_1, {}).update(
                {
                    state_2: StatePort(
                        name=state_2,
                        transform=transform_1,
                        flow_direction=port_flow_1,
                    )
                }
            )

            # Add a port at the second end of the connection
            state_ports.setdefault(state_2, {}).update(
                {
                    state_1: StatePort(
                        name=state_1,
                        transform=transform_2,
                        flow_direction=port_flow_2,
                    )
                }
            )

            ports_already_added.append((state_1, state_2))

        return state_ports

    def _create_state_nodes_from_allowed_states(
        self,
        allowed_states: dict[str, pd.DataFrame],
        state_ports: dict[str, dict[str, StatePort]],
        origin_mes_network: MESNetwork,
    ) -> dict[str, StateNode]:
        """

        Args:
            allowed_states: A dictionary with a key of the str id of the state and the connection matrix.
            state_ports: A dictionary with a key of the str of the state_node the port is attached to,
                and value of the str of the state_node the port is going to as well as the StatePort.
            origin_mes_network: The base MESNetwork of the origin StateNode.

        Returns:
            A dictionary of the StateNode id and StateNode.

        """

        state_nodes = {}

        for _id, state in allowed_states.items():
            # Create the state node itself. Preserve the 'origin' name.
            if _id == "origin":
                is_origin = True
                network = origin_mes_network
            else:
                is_origin = False
                network = None

            state_node = StateNode(
                name=_id,
                network=network,
                connectivity=state,
                ports=list(state_ports[_id].values()),
                is_origin=is_origin,
            )

            state_nodes[state_node.name] = state_node

        return state_nodes

    def _create_state_connections_from_state_connection_pairs(
        self,
        state_connection_pairs: list[tuple[str, str]],
        state_nodes: dict[str, StateNode],
        state_ports: dict[str, dict[str, StatePort]],
    ) -> list[StateConnection]:
        """

        Args:
            state_connection_pairs: Pairs of state strings defining state connections.
            state_nodes: A dictionary of the StateNode id and StateNode
            state_ports: A dictionary with a key of the str of the state_node the port is attached to,
                and value of the str of the state_node the port is going to as well as the StatePort.

        Returns:
            A list of StateConnections

        """

        # Find the unique set of state connections ignoring the ordering of the tuple pairs
        state_connection_pairs = list(
            set([tuple(sorted(connection_pair)) for connection_pair in state_connection_pairs])
        )

        state_connections = list()

        for connection_pair in state_connection_pairs:
            state_connection = StateConnection(
                asset1=state_nodes[connection_pair[0]],
                asset2=state_nodes[connection_pair[1]],
                p1=state_ports[connection_pair[0]][connection_pair[1]],
                p2=state_ports[connection_pair[1]][connection_pair[0]],
            )
            state_connections.append(state_connection)

        return state_connections

    def _convert_allowed_states_and_transitions_into_state_network(
        self,
        allowed_states: dict[str, pd.DataFrame],
        allowed_state_transitions: dict[str, dict[str, pd.DataFrame]],
        origin_mes_network: MESNetwork,
        origin_state_df: pd.DataFrame,
    ) -> StateNetwork:
        # First construct a list of all valid transitions between states.
        state_connection_pairs = self._convert_allowed_state_transitions_to_connection_pairs(allowed_state_transitions)

        # For each connection pair, add two ports to the all_state_ports, one at each end of the connection
        state_ports = self._create_state_ports_from_state_connection_pairs(
            state_connection_pairs=state_connection_pairs,
            allowed_state_transitions=allowed_state_transitions,
        )

        # Create the StateNodes from allowed_states and StateNodes
        state_nodes = self._create_state_nodes_from_allowed_states(
            allowed_states=allowed_states,
            state_ports=state_ports,
            origin_mes_network=origin_mes_network,
        )

        # Create the StateConnections from the state connection pairs, the StateNodes and the StatePorts.
        state_connections = self._create_state_connections_from_state_connection_pairs(
            state_connection_pairs=state_connection_pairs,
            state_nodes=state_nodes,
            state_ports=state_ports,
        )

        # Build the state network
        state_network = StateNetwork(
            nodes=list(state_nodes.values()),
            connections=state_connections,
            ports_one_to_one=True,
            all_ports_must_have_connections=True,
            origin_state=origin_state_df,
        )

        return state_network
