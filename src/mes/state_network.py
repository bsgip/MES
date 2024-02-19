# TODO Currently uses name as an identifier in a lot of places. Probably want to change this to uid

import itertools
from typing import List, Dict, Optional, Tuple

import shortuuid
import numpy as np
import pandas as pd
from pydantic import BaseModel as PydanticBaseModel
from pydantic import Field

from mes.domain.base import Asset
from mes.network import MESNetwork
from mes.domain.state import StateNode, StateConnection, StatePort


class StateNetwork(PydanticBaseModel):
    nodes: List[StateNode] = Field(default=[], description="List of energy network Assets")
    connections: List[StateConnection] = Field(
        default=[],
        description="List of Connections between network Assets, or list of tuples of Assets to be connected ",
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


class StateNetworkBuilder:

    def __init__(self) -> None:
        pass

    def build_network(
        self,
        mes_network: MESNetwork,
        attachments: Dict[Asset, List[Asset]],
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
        )

        state_network = self._convert_allowed_states_into_state_network(allowed_states=allowed_states)

        return state_network

    def _calculate_possible_state_transitions(
        self, attachments: Dict[Asset, List[Asset]], origin_state_df: pd.DataFrame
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
    ) -> Dict[str, pd.DataFrame]:
        """Takes possible state transitions dataframe and permutes over each combination to create the set of all
        valid states.

        Args:
            possible_transitions_df:
            origin_state_df:

        Returns:

        """

        # Find indicies of all the non-zero entries in possible_transitions_df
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

    def _check_and_get_max_connections(
        self, attachments: Dict[Asset, List[Asset]], origin_state_df: pd.DataFrame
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

    def _convert_allowed_states_into_state_network(self, allowed_states: Dict[str, pd.DataFrame]) -> StateNetwork:

        # First construct a list of all valid transitions between states. While we're here, let's make the connection
        # pairs to for StateConnection objects later
        allowed_transitions: Dict[str, List[Tuple[str, pd.DataFrame]]] = dict()
        connection_pairs: List[Tuple[str, str]] = list()
        for id_i, state_i in allowed_states.items():
            for (
                id_j,
                state_j,
            ) in allowed_states.items():
                if id_i != id_j:
                    allowed_transitions.setdefault(id_i, []).append((id_j, state_j - state_i))
                    connection_pairs.append((id_i, id_j))

        # Create StateNodes and StatePorts dicts
        state_nodes: Dict[str, StateNode] = dict()
        all_state_ports: Dict[str, Dict[str, StatePort]] = dict()

        for _id, state in allowed_states.items():
            # Create all the state ports for this state node
            state_ports: List[Dict[str, StatePort]] = [
                {
                    name_transform[0]: StatePort(
                        name=name_transform[0],
                        transform=name_transform[1],
                    )
                    for name_transform in values
                }
                for state_node_name, values in allowed_transitions.items()
                if state_node_name == _id
            ]
            [state_ports] = state_ports

            # Update the all_state_ports_dict
            state_ports: Dict[str, StatePort]
            all_state_ports[_id] = state_ports

            # Create the state node itself. Preserve the 'origin' name.
            if _id == "origin":
                state_node = StateNode(name=_id, connectivity=state, ports=list(state_ports.values()), is_origin=True)
            else:
                state_node = StateNode(name=_id, uid=_id, connectivity=state, ports=list(state_ports.values()))
            state_nodes[state_node.name] = state_node

        # Find the unique set of state connections ignoring the ordering of the tuple pairs
        connection_pairs = list(set([tuple(sorted(connection_pair)) for connection_pair in connection_pairs]))

        # Create state connections
        state_connections: List[StateConnection] = list()

        for connection_pair in connection_pairs:
            state_connection = StateConnection(
                asset1=state_nodes[connection_pair[0]],
                asset2=state_nodes[connection_pair[1]],
                p1=all_state_ports[connection_pair[0]][connection_pair[1]],
                p2=all_state_ports[connection_pair[1]][connection_pair[0]],
            )
            state_connections.append(state_connection)

        # Build the state network
        state_network = StateNetwork(
            nodes=list(state_nodes.values()),
            connections=state_connections,
            ports_one_to_one=True,
            all_ports_must_have_connections=True,
        )

        return state_network
