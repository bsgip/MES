import itertools
from typing import List, Dict, Optional, TypeVar

import numpy as np
import pandas as pd
from pydantic import BaseModel as PydanticBaseModel
from pydantic import Field
from itertools import permutations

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

        # We need to use the max_number_of_ports attribute in all assets to ensure a limit on how many connections
        # can be made between assets in attachments. Check that each asset in attachments has a valid
        # max_number_of_ports
        for key, values in attachments.items():
            if key.max_number_of_ports is None:
                raise ValueError(
                    f"max_number_of_ports needs to be set to create a state network. Offending asset is:"
                    f"name: {key.name}"
                    f"uid: {key.uid}"
                )
            for asset in values:
                if key.max_number_of_ports is None:
                    raise ValueError(
                        f"max_number_of_ports needs to be set to create a state network. Offending asset is:"
                        f"name: {key.name}"
                        f"uid: {key.uid}"
                    )

        origin_state_df = mes_network.get_name_connectivity_dataframe()
        print(origin_state_df)
        possible_transitions_df = origin_state_df.copy()
        possible_transitions_df *= 0

        for attachable_asset, receiving_assets in attachments.items():
            for receiving_asset in receiving_assets:
                possible_transitions_df.loc[attachable_asset.name, receiving_asset.name] += 1
                possible_transitions_df.loc[receiving_asset.name, attachable_asset.name] += 1

        # print(list(permutations(possible_transitions_df.values)))
        # Find all the non-zero entries
        possible_transitions = possible_transitions_df.to_numpy()
        non_zero_indices = np.transpose(np.nonzero(possible_transitions))

        # Drop the symmetric pair (in the upper right as a random choice)
        temp = list()
        for row in non_zero_indices:
            if row[0] > row[1]:
                temp.append(list(row))
        non_zero_indices = np.array(temp)

        # Permute the non-zero indices
        indicies_combinations = list(
            itertools.combinations(
                list(non_zero_indices) + [None]*non_zero_indices.shape[0],
                # np.append(non_zero_indices, np.zeros(non_zero_indices.shape), axis=0),
                r=non_zero_indices.shape[0]
            )
        )

        # Turn everything in the list indicies_combinations into a tuple
        indicies_combinations = [tuple([tuple(y) if isinstance(y, np.ndarray) else y for y in x]) for x in
                                indicies_combinations]

        # Make entries in indicies_permutations unique
        indicies_combinations = set(indicies_combinations)
        print(indicies_combinations)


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
                print(origin_node.ports)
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

