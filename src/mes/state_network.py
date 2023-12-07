import itertools
from typing import List, Dict, Optional, TypeVar

import shortuuid
import numpy as np
import pandas as pd
from pydantic import BaseModel as PydanticBaseModel
from pydantic import Field

from mes.domain.base import Asset
from mes.network import MESNetwork
from mes.domain.state import StateNode, StateConnection, StateTransform, StatePort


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
        """ Build a StateNetwork given one MESNetwork and a dictionary of what assets can have multiple configurations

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




        # Instantiate arrays
        state_nodes = []
        state_connections = []

        # Add the original mes_network to state_nodes
        origin_node = StateNode(connectivity=origin_state_df)

        for asset_to_attach in attachments.keys():
            for asset in attachments[asset_to_attach]:
                transform_df = origin_state_df.copy()
                transform_df *= 0
                transform_df.loc[asset_to_attach.name, asset.name] += 1

                # Add the new state node
                new_node_port = StatePort(name=origin_node.uid, transforms=[-1*transform_df])
                new_node = StateNode(
                    ports=[new_node_port],
                    connectivity=origin_state_df + -1*transform_df,
                )

                state_nodes.append(new_node)

                # Add a port to the origin node
                new_origin_port = StatePort(name=new_node.uid, transforms=[transform_df])
                origin_node.ports += [new_origin_port]

                # Add the connection
                state_connections.append(
                    StateConnection(
                        asset1=origin_node,
                        asset2=new_node,
                        p1=new_origin_port,
                        p2=new_node_port,
                    )
                )

        state_nodes.append(origin_node)

        state_network = StateNetwork(
            nodes=state_nodes,
            connections=state_connections,
            ports_one_to_one=True,
            all_ports_must_have_connections=False,
            origin_state=origin_state_df,
        )

        return state_network

    def _calculate_possible_state_transitions(
            self,
            attachments: Dict[Asset, List[Asset]],
            origin_state_df: pd.DataFrame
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
                list(non_zero_indices) + [None] * non_zero_indices.shape[0],
                r=non_zero_indices.shape[0]
            )
        )

        # Turn everything in the list index_combinations into a tuple otherwise not hashable errors will result
        index_combinations = [tuple([tuple(y) if isinstance(y, np.ndarray) else y for y in x]) for x in
                              index_combinations]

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
        invalid:bool = assets_max_connection_df.lt(total_state_connections_df).any().values[0]

        return invalid

    def _check_and_get_max_connections(
            self,
            attachments: Dict[Asset, List[Asset]],
            origin_state_df: pd.DataFrame
    ) -> pd.DataFrame:
        # We need to use the max_number_of_ports attribute in all assets to ensure a limit on how many connections
        # can be made between assets in attachments. Check that each asset in attachments has a valid
        # max_number_of_ports
        assets_max_connections = []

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
