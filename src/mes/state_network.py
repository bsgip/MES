# TODO: Implement generate mes networks at StateNodes
import enum
import itertools
from dataclasses import dataclass

import networkx as nx
import numpy as np
import pandas as pd
import shortuuid
from pydantic import Field

from mes.custom_types import NetworkBuilderConnection
from mes.domain.base import Asset, BaseModel, DomainObject
from mes.domain.configuration import Identifier, PortFlow
from mes.domain.state import StateConnection, StateNode, StatePort
from mes.graph_utils.plot import NetworkPlotLayoutType
from mes.network import MESNetwork, MESNetworkBuilder

AllowedStateTransitions = dict[str, dict[str, pd.DataFrame]]


class ConditionError(Exception):
    pass


@enum.unique
class StateNetworkBuildMethod(enum.StrEnum):
    """Method of generating the state network."""

    NodesAndConnections = "nodes_and_connections"
    HolePunch = "hole_punch"
    BreadthFirstSearch = "breadth_first_search"


class StateNetwork(MESNetwork):
    nodes: list[StateNode] = Field(
        default=[], description="List of state network states."
    )
    connections: list[StateConnection] = Field(
        default=[],
        description="List of StateConnections between StateNodes, or list of tuples of StateNodes to be connected.",
    )
    origin_state: pd.DataFrame | StateNode | None
    index_to_asset_map: dict[int, Asset] | None = Field(
        default=None, description="Mapping of numpy array index to MES Asset."
    )  # TODO: Plumb this into the various construction methods

    class Config:
        arbitrary_types_allowed = True

    def get_max_number_of_interventions(self) -> None | int:
        all_interventions = [
            state_node.interventions
            for state_node in self.nodes
            if state_node.interventions is not None
        ]

        if len(all_interventions) == 0:
            return None
        else:
            return max(all_interventions)

    plotting_config = {
        "default_layout_callable": nx.kamada_kawai_layout,
        "color_by_node_type": {
            StateNode: "firebrick",
        },
        "short_name_by_node_type": {
            StateNode: "Configuration",
        },
        "size_by_node_type": {
            StateNode: 20,
        },
        "ignore_node_types": {},
    }

    def plot_network_topology(
        self,
        layout: NetworkPlotLayoutType = NetworkPlotLayoutType.Default,
        colorscale: str | None = None,
        is_3d_plot: bool = False,
    ) -> None:
        """Plots a 2 or 3-dimensional graph of the configuration state topology.

        Args:
            layout (NetworkPlotLayoutType, optional): The layout of the network topology plot. For 2-dimensional plots,
                choose from "circles", "default", "radial", "random" and "tree". For 3-dimensional plots, choose from
                "default", "energy", "random", "spectral", "spring". Both 2D and 3D default to "default".
            colorscale (str, optional): A valid plotly continuous colorscale name (see
                https://plotly.com/python/builtin-colorscales for more detail). Can also handle a custom plotly color
                palette as described at
                https://plotly.com/python/colorscales/#custom-heatmap-color-scale-with-graph-objects.
            is_plot_3d (bool, optional): Is the plot 3-dimensional? If True, a 3-dimensional plot is constructed. If
                False, a 2-dimensional plot is constructed. Default is False (2-dimensional).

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
            nodes_include_mes_objects=False,
            attrs_to_keep=["name", "uid", "interventions"],
            directed_edges_include_mes_objects=False,
            include_distance_to_origin=True,
        )

        # Define the plotting options
        plotting_options = {
            "add_legend": False,
            "show_node_names": False,
            "color_by_node_attribute": "distance_to_origin",  # "interventions",
            "colorscale": colorscale,
        }

        # Plot the graph
        self._plot_network_topology_with_fallback(
            graph=graph,
            layout=layout,
            plotting_options=plotting_options,
            is_3d_plot=is_3d_plot,
        )


class SimpleConnection(DomainObject):
    """Connection object holds information on how two assets are connected."""

    asset1: Asset = Field(description="First Asset")
    asset2: Asset = Field(description="Second Asset")


class ConnectionPair(BaseModel):
    """ConnectionPair is an association of two SimpleConnection objects."""

    connection1: SimpleConnection = Field(description="First SimpleConnection")
    connection2: SimpleConnection = Field(description="Second SimpleConnection")


class ConnectionPairPresence(ConnectionPair):
    """ConnectionPairPresence extends ConnectionPair by including the presence of each connection in the pair."""

    connection1_present: bool = Field(
        description="Is the first SimpleConnection present?"
    )
    connection2_present: bool = Field(
        description="Is the second SimpleConnection present?"
    )


AndRelationship = list[ConnectionPair]


class DependentConcurrentConnections(BaseModel):
    or_relation: list[AndRelationship] = Field(
        default=[],
        description="List of 'and' relations related by an 'or' relation.",
    )

    def description(self) -> None:

        if self.or_relation is None:
            print("DependentConcurrentConnections has not been set")

        else:
            for and_relation in self.or_relation:
                and_relation_description = []
                for connection_pair in and_relation:
                    and_relation_description.append(
                        (
                            (
                                connection_pair.connection1.asset1.name,
                                connection_pair.connection1.asset2.name,
                            ),
                            (
                                connection_pair.connection2.asset1.name,
                                connection_pair.connection2.asset2.name,
                            ),
                        )
                    )

    def add_and_relation(self, and_relationship: AndRelationship) -> None:
        self.or_relation.append(and_relationship)


@enum.unique
class Validity(enum.StrEnum):
    """The validity of dependent concurrent connection pairs."""

    Base = "same_as_base_network"
    Valid = "valid"
    Invalid = "invalid"
    ConditionallyValid = "conditionally_valid"
    ConditionallyInvalid = "conditionally_invalid"


class InvalidInputError(Exception):
    pass


@dataclass
class HolePunchInputs:
    mes_network: MESNetwork
    attachments: dict[Asset, list[Asset]]
    disallowed_concurrent_connections: list[ConnectionPair] | None = None
    dependent_concurrent_connections: DependentConcurrentConnections | None = None
    generate_mes_networks_at_nodes: bool = False
    identifier: Identifier = Identifier.Name


@dataclass
class NodesAndConnectionsInputs:
    state_nodes: list[StateNode]
    state_connections: list[NetworkBuilderConnection]


@dataclass
class BreadthFirstSearchInputs:
    pass


class StateNetworkBuilder(MESNetworkBuilder):
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)

        # self.commodity_to_connection_type = {Commodity.State, StateConnection}

    def build_state_network(
        self,
        build_inputs: HolePunchInputs
        | NodesAndConnectionsInputs
        | BreadthFirstSearchInputs,
        method: StateNetworkBuildMethod,
    ) -> StateNetwork:

        match method:
            case StateNetworkBuildMethod.NodesAndConnections:
                if not isinstance(build_inputs, NodesAndConnectionsInputs):
                    raise InvalidInputError(
                        "build_inputs for method StateNetworkBuildMethod.NodesAndConnections must be of "
                        "type NodesAndConnectionsInputs."
                    )

                state_network = self._build_network_with_state_nodes_state_connections(
                    state_nodes=build_inputs.state_nodes,
                    state_connections=build_inputs.state_connections,
                )

            case StateNetworkBuildMethod.HolePunch:
                if not isinstance(build_inputs, HolePunchInputs):
                    raise InvalidInputError(
                        "build_inputs for method StateNetworkBuildMethod.HolePunch must be of type HolePunchInputs."
                    )

                state_network = self.build_network_with_hole_punch(
                    mes_network=build_inputs.mes_network,
                    attachments=build_inputs.attachments,
                    disallowed_concurrent_connections=build_inputs.disallowed_concurrent_connections,
                    dependent_concurrent_connections=build_inputs.dependent_concurrent_connections,
                    generate_mes_networks_at_nodes=build_inputs.generate_mes_networks_at_nodes,
                    identifier=build_inputs.identifier,
                )

            case StateNetworkBuildMethod.BreadthFirstSearch:
                raise NotImplementedError()

        return state_network

    def _build_network_with_state_nodes_state_connections(
        self,
        state_nodes: list[StateNode],
        state_connections: list[NetworkBuilderConnection],
    ) -> StateNetwork:
        """_summary_

        Args:
            state_nodes (list[StateNode]): _description_
            state_connections (list[NetworkBuilderConnection]): _description_

        Returns:
            StateNetwork: _description_
        """

        # Use the builder to build a mes network using state nodes and state connections
        mes_network = self.build_network(
            nodes=state_nodes,
            connections=state_connections,
            ports_one_to_one=True,
            all_ports_must_have_connections=True,
        )

        state_network = StateNetwork(
            nodes=mes_network.nodes,
            connections=mes_network.connections,
        )

        return state_network

    def build_network_with_hole_punch(
        self,
        mes_network: MESNetwork,
        attachments: dict[Asset, list[Asset]],
        disallowed_concurrent_connections: list[ConnectionPair] | None = None,
        dependent_concurrent_connections: DependentConcurrentConnections | None = None,
        generate_mes_networks_at_nodes: bool = False,
        identifier: Identifier = Identifier.Name,
    ) -> StateNetwork:
        """Build a StateNetwork given one MESNetwork and a dictionary of which assets can have multiple configurations.

        Transformations between one state and another are stored in ports connecting those two states.

        Handling of transitions between states that include mixtures of static and dynamic mes.domain.base.Asset is
        included.

        Please note: this method scales O(2^n), where n is the number of interventions. It blows up very quickly and so
        should only be used for small numbers of interventions.

        Args:
            mes_network: The base MESNetwork from which all other states are constructed.
            attachments: A dictionary of assets (keys) and a list of assets that may be connected to them (values).
            disallowed_concurrent_connections: Mutually exclusive pairs of connections. For example, an EV can't be
                connected to two EV chargers concurrently.
            dependent_concurrent_connections: If one connection pair is present in a MESNetwork, the other connection
                pair must be present too.
            generate_mes_networks_at_nodes: If True, a MESNetwork will be generated at each StateNode. If False,
                they will not.
            identifier: Which Asset attribute to use as the identifier. Must be either Identifier.Name or
                Identifier.UID. Uniqueness is enforced for uid, but not for name.

        Returns:
            The StateNetwork object containing all possible states, the allowed transitions between them and (
            optionally), the MESNetwork for each state.

        Raises:
            NotImplementedError: If generate_mes_networks_at_nodes is True.
        """

        # We will assume for the moment that each key in attachments can only be attached to one other asset
        # states =
        if generate_mes_networks_at_nodes:
            raise NotImplementedError

        origin_state_df = mes_network.get_connectivity_dataframe(identifier=identifier)

        # Check that each asset in attachments has a valid max_number_of_ports attribute and return it
        assets_max_connections_df = self._check_and_get_max_connections(
            attachments=attachments,
            origin_state_df=origin_state_df,
            identifier=identifier,
        )

        # Calculate all possible combinations of connections
        possible_transitions_df = self._calculate_possible_state_transitions(
            attachments=attachments,
            origin_state_df=origin_state_df,
            identifier=identifier,
        )

        # Calculate states that don't break number of max connections attribute for each asset in attachments
        allowed_states = self._calculate_allowed_states(
            possible_transitions_df=possible_transitions_df,
            origin_state_df=origin_state_df,
            assets_max_connection_df=assets_max_connections_df,
            identifier=identifier,
            disallowed_concurrent_connections=disallowed_concurrent_connections,
            dependent_concurrent_connections=dependent_concurrent_connections,
        )

        # Get any mobile assets in the network
        mobile_assets = mes_network.get_mobile_assets(identifier=identifier)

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

    @staticmethod
    def _calculate_possible_state_transitions(
        attachments: dict[Asset, list[Asset]],
        origin_state_df: pd.DataFrame,
        identifier: Identifier,
    ) -> pd.DataFrame:
        """Calculates a matrix representation of possible attachments between MESNetwork nodes.

        This function returns a symmetric matrix with each row and corresponding column representing one asset in
        the origin_state_df. Entries with a non-zero are combinations of assets that can be attached to one
        another (ie. a connection may be formed about between the two assets). A zero entry indicates these assets
        cannot be attached to one another.

        Args:
            attachments: A dictionary defining a 'movable' asset as the key, and a list of assets it can be
                attached to as the value.
            origin_state_df: The dataframe describing the connectivity of the origin state. Use
                MESNetwork.get_connectivity to derive this.
            identifier: Which Asset attribute to use as the identifier. Must be either "name" or "uid". Uniqueness is
                enforced for uid, but not for name.

        Returns:
            possible_transitions_df: A symmetric matrix as a dataframe containing all asset combinations that can be
                made. The rows and columns of the dataframe is the identifier of each asset.
        """

        # Instantiate a new dataframe to hold all the possible transitions
        possible_transitions_df = origin_state_df.copy()
        possible_transitions_df *= 0

        for attachable_asset, receiving_assets in attachments.items():
            for receiving_asset in receiving_assets:
                possible_transitions_df.loc[
                    getattr(attachable_asset, identifier),
                    getattr(receiving_asset, identifier),
                ] += 1
                possible_transitions_df.loc[
                    getattr(receiving_asset, identifier),
                    getattr(attachable_asset, identifier),
                ] += 1

        return possible_transitions_df

    @staticmethod
    def _get_all_unique_transitions(
        possible_transitions_df: pd.DataFrame,
    ) -> set[tuple[tuple[int, int] | None, ...]]:
        """Permutes all transitions that can be made from all connections that can be made.

        Args:
            possible_transitions_df: A matrix representation of possible connections that can be made.

        Returns:
            The set of all possible transitions that can be made. Possible transitions are identified as a tuple of
            row and column indices. Example output:
            {((6, 2), None, None, None, None, None), ((7, 4), (8, 6), None, None, None, None))}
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
                list(non_zero_indices) + [None] * non_zero_indices.shape[0],
                r=non_zero_indices.shape[0],
            )
        )

        # Turn everything in the list index_combinations into a tuple otherwise not hashable errors will result
        index_combinations = [
            tuple([tuple(y) if isinstance(y, np.ndarray) else y for y in x])
            for x in index_combinations
        ]

        # Get unique entries in index_combinations
        index_combinations = set(index_combinations)

        return index_combinations

    def _calculate_allowed_states(
        self,
        possible_transitions_df: pd.DataFrame,
        origin_state_df: pd.DataFrame,
        assets_max_connection_df: pd.DataFrame,
        identifier: Identifier,
        disallowed_concurrent_connections: list[ConnectionPair] | None = None,
        dependent_concurrent_connections: DependentConcurrentConnections | None = None,
    ) -> dict[str, pd.DataFrame]:
        """Takes possible state transitions dataframe and permutes over each combination to create the set of all
        valid states.

        Args:
            possible_transitions_df: A matrix representation of possible connections that can be made.
            origin_state_df: The connectivity matrix of the origin (base) MESNetwork.
            assets_max_connection_df: A matrix representing maximum allowable number of connections for each MESNetwork
                Node.
            identifier: Which Asset attribute to use as the identifier. Must be either "name" or "uid". Uniqueness is
                enforced for uid, but not for name.
            disallowed_concurrent_connections: Mutually exclusive pairs of connections. For example, an EV can't be
                connected to two EV chargers concurrently.
            dependent_concurrent_connections: A logic group of ConnectionPairs where both connections must either be
                present or absent.

        Returns:
            allowed_states: A dictionary containing the  (key) and connectivity matrix (value) of each state.
        """

        # Generate allowed states
        allowed_states = {}

        # Get all unique
        index_combinations = self._get_all_unique_transitions(possible_transitions_df)

        for index_combination in index_combinations:
            # Define a new dataframe detailing the connectivity of the new state
            new_state_df = origin_state_df.copy()

            for index in index_combination:
                if index is not None:
                    new_state_df.iloc[index[0], index[1]] += 1
                    new_state_df.iloc[index[1], index[0]] += 1

            # Check if the new state is valid by checking maximum number of connection each asset has. If it isn't,
            # don't add to dictionary and restart loop.
            if self._is_state_invalid_by_number_of_asset_connections(
                new_state_df, assets_max_connection_df
            ):
                continue

            # Check if the new state is not in the disallowed_concurrent_connections. If it isn't, don't add to
            # dictionary and restart loop.
            if disallowed_concurrent_connections is not None:
                if self._is_state_invalid_by_disallowed_concurrent_connections(
                    state_df=new_state_df,
                    disallowed_concurrent_connections=disallowed_concurrent_connections,
                    identifier=identifier,
                ):
                    continue

            if dependent_concurrent_connections is not None:
                if self._is_state_invalid_by_dependent_concurrent_connections(
                    state_df=new_state_df,
                    dependent_concurrent_connections=dependent_concurrent_connections,
                    identifier=identifier,
                ):
                    continue

            # Add new state to the dictionary of states. Key will be a uid, unless it is the origin, then it will be
            # "origin"
            if not any(index_combination):
                allowed_states["origin"] = new_state_df
            else:
                allowed_states[str(shortuuid.uuid())] = new_state_df

        return allowed_states

    @staticmethod
    def _is_state_invalid_by_number_of_asset_connections(
        state_df: pd.DataFrame,
        assets_max_connection_df: pd.DataFrame,
    ) -> bool:
        """Checks the validity of the number of connections for each asset in a state.

        Args:
            state_df: The connectivity matrix of the state to be checked.
            assets_max_connection_df: A matrix representing the max number of connections for each Asset in the state.

        Returns:
            invalid: True if the state is invalid, False if it is valid.
        """

        # Get the total number of connections per asset in the state
        total_state_connections_df = pd.DataFrame(
            state_df.sum(axis=1), columns=["n_connections"]
        )

        # If max number of connections < actual number of connections for any asset, return True. Else False.
        invalid: bool = (
            assets_max_connection_df.lt(total_state_connections_df).any().values[0]
        )

        return invalid

    @staticmethod
    def _is_state_invalid_by_disallowed_concurrent_connections(
        state_df: pd.DataFrame,
        disallowed_concurrent_connections: list[ConnectionPair],
        identifier: Identifier,
    ) -> bool:
        """Checks the validity concurrent connections in a state.

        Args:
            state_df: The connectivity matrix of the state to be checked.
            disallowed_concurrent_connections: Mutually exclusive pairs of connections. For example, an EV can't be
                connected to two EV chargers concurrently.
            identifier: Which Asset attribute to use as the identifier. Must be either "name" or "uid". Uniqueness is
                enforced for uid, but not for name.

        Returns:
            True if the state is invalid, False if the state is valid.
        """

        for disallowed_concurrent_connection in disallowed_concurrent_connections:
            connection_sum = (
                state_df.loc[
                    getattr(
                        disallowed_concurrent_connection.connection1.asset1, identifier
                    ),
                    getattr(
                        disallowed_concurrent_connection.connection1.asset2, identifier
                    ),
                ]
                + state_df.loc[
                    getattr(
                        disallowed_concurrent_connection.connection2.asset1, identifier
                    ),
                    getattr(
                        disallowed_concurrent_connection.connection2.asset2, identifier
                    ),
                ]
            )

            if connection_sum > 1:
                return True

        return False

    @staticmethod
    def _get_duplicate_connections_from_dependent_concurrent_connections(
        dependent_concurrent_connections: DependentConcurrentConnections,
    ) -> list[SimpleConnection]:
        """Identify the SimpleConnections that appear two or more times in a DependentConcurrentConnections object.

        Args:
            dependent_concurrent_connections: A logic group of ConnectionPairs where both connections must either be
                present or absent.
        Returns:
            mutual_connections: A list of duplicate SimpleConnections. There is only one entry for each duplicate
                connection, ie. triplicates will only be on the list once.
        """

        connections = []

        # Get a list of all the connections in or_connections
        for and_relation in dependent_concurrent_connections.or_relation:
            for connection_pair in and_relation:
                connections.append(connection_pair.connection1)
                connections.append(connection_pair.connection2)

        # If there are no duplicate connections, return an empty list. If there are duplicates, construct a listdict
        # with the duplicate connection as key, and all the other connections it has a dependence on (as a list of
        # connections) as the value
        if len(connections) == len(set(connections)):
            return []
        else:
            # Sort the list of connections. Don't really care how, as long as identical connections end up next to
            # each other
            uids = []
            mutual_connections = []
            for connection in connections:
                if connection.uid in uids:
                    mutual_connections.append(connection)
                else:
                    uids.append(connection.uid)

            return list(set(mutual_connections))

    def _get_mutual_connection_pairs(
        self,
        dependent_concurrent_connections: DependentConcurrentConnections,
    ) -> dict[SimpleConnection, list[SimpleConnection]]:
        """Returns all pairs of connections in dependent_concurrent_connections that share a connection.

        Args:
            dependent_concurrent_connections: A logic group of ConnectionPairs where both connections must either be
                present or absent.

        Returns:
            mutual_connection_pairs: A dict with the mutual connection as key and all the connections in a list as
                the value.
        """

        # Get a list of connections that appear multiple times
        mutual_connections: list[SimpleConnection] = (
            self._get_duplicate_connections_from_dependent_concurrent_connections(
                dependent_concurrent_connections=dependent_concurrent_connections
            )
        )

        # Go through each connection pair and add it to a dictionary if it shares connections with another
        # connection pair
        mutual_connection_pairs = {}

        # If there are no mutual connections to check, just return an empty dictionary
        if len(mutual_connections) == 0:
            return mutual_connection_pairs

        # Go through each connection pair and see if the connections are in the mutual connection list. If one of
        # them is, add the connections to the mutual_connection_pairs dict.
        for and_relation in dependent_concurrent_connections.or_relation:
            for connection_pair in and_relation:
                if connection_pair.connection1 in mutual_connections:
                    mutual_connection_pairs.setdefault(
                        connection_pair.connection1, []
                    ).append(connection_pair.connection2)
                elif connection_pair.connection2 in mutual_connections:
                    mutual_connection_pairs.setdefault(
                        connection_pair.connection2, []
                    ).append(connection_pair.connection1)
                else:
                    continue

        return mutual_connection_pairs

    @staticmethod
    def _is_connection_in_mutual_connection_pairs(
        connection_pair: ConnectionPairPresence,
        mutual_connection_pairs: dict[SimpleConnection, list[SimpleConnection]],
    ) -> bool:
        """Checks if connection pair is in mutual connection pair dict.

        Args:
            connection_pair: Check the presence of these two connections.
            mutual_connection_pairs: The dictionary containing all other connection pairs that contain a connection
                that is also in connection_pair.

        Returns:
            True if connection_pair is in mutual_connection_pairs. False if connection_pair is not in
            mutual_connection_pairs. Returns False if mutual_connection_pairs is empty.
        """

        # Check if mutual_connection_pairs is empty. Return False if it is.
        if len(mutual_connection_pairs) == 0:
            return False

        # If one connection is present, and the other is not, and if the present connection is a key in the
        # mutual_connection_pairs, and the not present connection is in the list of that present connection
        # list of mutual connections, then the connection pair is valid
        if (
            connection_pair.connection1_present
            and not connection_pair.connection2_present
        ):
            if connection_pair.connection1 in mutual_connection_pairs.keys():
                if (
                    connection_pair.connection2
                    in mutual_connection_pairs[connection_pair.connection1]
                ):
                    # This return True below covers the or statements.
                    return True

        return False

    @staticmethod
    def _get_connection_pair_presence(
        connection_pair: ConnectionPair,
        state_df: pd.DataFrame,
        identifier: Identifier,
    ) -> ConnectionPairPresence:
        """Determines whether each connection in connection_pair is present or not in this state.

        Args:
            connection_pair: Check the presence of these two connections.
            state_df: The connectivity dataframe of the current state.
            identifier: Which Asset attribute to use as the identifier. Must be either "name" or "uid". Uniqueness is
                enforced for uid, but not for name.state_df:

        Returns:
            A ConnectionPairPresence containing the connection pair and a bool attribute describing each connections
            presence (True if present, False if not present).
        """

        connection_pair_presence = ConnectionPairPresence(
            connection1=connection_pair.connection1,
            connection2=connection_pair.connection2,
            connection1_present=bool(
                state_df.loc[
                    getattr(connection_pair.connection1.asset1, identifier),
                    getattr(connection_pair.connection1.asset2, identifier),
                ]
            ),
            connection2_present=bool(
                state_df.loc[
                    getattr(connection_pair.connection2.asset1, identifier),
                    getattr(connection_pair.connection2.asset2, identifier),
                ]
            ),
        )

        return connection_pair_presence

    def _get_validity_of_mutual_connection_pairs(
        self,
        connection_pair: ConnectionPairPresence,
        mutual_connection_pairs: dict[SimpleConnection, list[SimpleConnection]],
        state_df: pd.DataFrame,
        identifier: Identifier,
    ) -> Validity:
        """Checks if a connection pair is valid in context to other connection pairs with shared connections.

        Args:
            connection_pair: Check the validity of this connection pair.
            mutual_connection_pairs: The dictionary containing all other connection pairs that contain a connection
                that is also in connection_pair.
            state_df: The connectivity dataframe of the current state.
            identifier: Which Asset attribute to use as the identifier. Must be either "name" or "uid". Uniqueness is
                enforced for uid, but not for name.

        Returns:
            Validity.ConditionallyValid of Validity.ConditionallyInvalid.

        Raises:
            ValueError: Raised if an element of mutual_connection_pairs.values() dict (which is a list) has zero
                length.
        """

        if len(mutual_connection_pairs[connection_pair.connection1]) == 0:
            raise ValueError(
                f"Mutual connections for {mutual_connection_pairs[connection_pair.connection1.name]} don't exist."
            )

        # Search through other connections in the value list to see if any are present. If they are,
        # return True/Valid. If not, return False, Invalid.
        for connection in mutual_connection_pairs[connection_pair.connection1]:
            other_connection_present = self._get_connection_pair_presence(
                connection_pair=ConnectionPair(
                    connection1=connection_pair.connection1, connection2=connection
                ),
                state_df=state_df,
                identifier=identifier,
            ).connection2_present

            if connection != connection_pair.connection2 and other_connection_present:
                return Validity.ConditionallyValid

        return Validity.ConditionallyInvalid

    def _get_all_connection_pair_presences(
        self,
        dependent_concurrent_connections: DependentConcurrentConnections,
        state_df: pd.DataFrame,
        identifier: Identifier,
    ) -> list[list[ConnectionPairPresence]]:

        or_relation_pair_presences = []
        for and_relation in dependent_concurrent_connections.or_relation:
            and_relation_pair_presences = []

            for connection_pair in and_relation:
                and_relation_pair_presences.append(
                    self._get_connection_pair_presence(
                        connection_pair=connection_pair,
                        state_df=state_df,
                        identifier=identifier,
                    )
                )

            or_relation_pair_presences.append(and_relation_pair_presences)

        return or_relation_pair_presences

    def _calculate_connection_pair_validities(
        self,
        connection_pair_presences: list[list[ConnectionPairPresence]],
        mutual_connection_pairs: dict[SimpleConnection, list[SimpleConnection]],
        state_df: pd.DataFrame,
        identifier: Identifier,
    ) -> list[list[Validity]]:
        """Construct a list of lists (outer is ors, inner is ands) detailing the Validity of each connection pair.

        Args:
            connection_pair_presences: A list of lists of the connection pairs presences. Inner lists represent AND
                relationships. Outer lists represent OR relationships.
            mutual_connection_pairs: The dictionary containing all other connection pairs that contain a connection
                that is also in connection_pair.
            state_df: The connectivity dataframe of the current state.
            identifier: Which Asset attribute to use as the identifier. Must be either "name" or "uid". Uniqueness is
                enforced for uid, but not for name.

        Returns:
            A list of lists of the validities of the connection pairs. Inner lists represent AND relationships. Outer
            lists represent OR relationships.
        """

        # Loop over all connection pairs in each AND relation
        connection_pair_validities = []

        for and_connection_pair_presences in connection_pair_presences:
            # Loop over all connection pairs in each AND relationship
            and_validities = []
            for connection_pair_presence in and_connection_pair_presences:
                # If both connections are present
                if (
                    connection_pair_presence.connection1_present
                    and connection_pair_presence.connection2_present
                ):
                    and_validities.append(Validity.Valid)
                # If both connections are not present
                elif (not connection_pair_presence.connection1_present) and (
                    not connection_pair_presence.connection2_present
                ):
                    and_validities.append(Validity.Base)
                # If one connection is present, and the other is not, and if the present connection is a key in the
                # mutual_connection_pairs, and the not present connection is in the list of that present connection
                # list of mutual connections, then the connection pair is valid
                elif self._is_connection_in_mutual_connection_pairs(
                    connection_pair=connection_pair_presence,
                    mutual_connection_pairs=mutual_connection_pairs,
                ):
                    and_validities.append(
                        self._get_validity_of_mutual_connection_pairs(
                            connection_pair=connection_pair_presence,
                            mutual_connection_pairs=mutual_connection_pairs,
                            state_df=state_df,
                            identifier=identifier,
                        )
                    )
                else:
                    and_validities.append(Validity.Invalid)

            connection_pair_validities.append(and_validities)

        return connection_pair_validities

    @staticmethod
    def _calculate_and_validities(
        connection_pair_validities: list[list[Validity]],
    ) -> list[Validity]:
        """Calculates the validity across each AND relationship of validities.

        Args:
            connection_pair_validities: A list of lists of the validities of the connection pairs. Inner lists represent
            AND relationships. Elements in the outer list represent OR relationships.

        Returns:
            A list of Validity objects with each element representing the validity of each AND relationship.
        """

        or_validities = []
        for and_validities in connection_pair_validities:
            and_validities_set = set(and_validities)

            # To be valid, all the ands must be either all Valid or Base. To be ConditionallyValid, there must be
            # only one element in the and_validities list and this one element must be ConditionallyValid. Any other
            # combinations lead to invalids. For more information, see the doco:
            if (len(and_validities_set) == 1) and (
                Validity.Valid in and_validities_set
            ):
                # Contains only valid - state across this AND is valid
                or_validities.append(Validity.Valid)

            elif (len(and_validities_set) == 1) and (
                Validity.Base in and_validities_set
            ):
                # Contains only base - state across this AND is valid
                or_validities.append(Validity.Base)

            elif (
                (and_validities.count(Validity.ConditionallyValid) == 1)
                and (len(and_validities_set) == 1)
                and (Validity.ConditionallyValid in and_validities_set)
            ):
                # If there is one and only one conditionally valid - state across this AND is valid
                or_validities.append(Validity.ConditionallyValid)
            else:
                # Any other combination - state across this and is invalid
                or_validities.append(Validity.Invalid)

        return or_validities

    @staticmethod
    def _calculate_or_validity(or_validities: list[Validity]) -> Validity:
        """Calculates the validity across OR relationships of validities.

        Args:
            or_validities: A list of Validity objects with each element representing the validity of each AND
            relationship.

        Returns:
            The validity of the state: either valid or invalid or raises an error.

        Raises:
            ConditionError: If a set of validity conditions is encountered that is not currently handled.
        """

        # Check across ors
        # If there are any invalids in the or_validities, the state is invalid. If the or_validities is a
        # combination of any number of Valids and Bases, including 0, then the state is Valid.
        or_validities_set = set(or_validities)

        # Contains only invalids - state is invalid across this OR
        if Validity.Invalid in or_validities_set:
            state_validity = Validity.Invalid

        # Contains only valids - state is valid across this OR
        elif (len(or_validities_set) == 1) and (Validity.Valid in or_validities_set):
            state_validity = Validity.Valid

        # Contains only base - state is valid across this OR
        elif (len(or_validities_set) == 1) and (Validity.Base in or_validities_set):
            state_validity = Validity.Valid

        # Contains mix of valid and base - state is valid across this OR
        elif (
            (len(or_validities_set) == 2)
            and (Validity.Valid in or_validities_set)
            and (Validity.Base in or_validities_set)
        ):
            state_validity = Validity.Valid

        # Contains only conditionally valid - state is invalid across this OR
        elif (len(or_validities_set) == 1) and (
            Validity.ConditionallyValid in or_validities_set
        ):
            state_validity = Validity.Invalid

        # Contains only base and conditionally valid state is valid across this OR
        elif (
            (len(or_validities_set) == 2)
            and (Validity.ConditionallyValid in or_validities_set)
            and (Validity.Base in or_validities_set)
        ):
            state_validity = Validity.Invalid

        # Contains only valid and conditionally valid - state is valid across this OR
        elif (
            (len(or_validities_set) == 2)
            and (Validity.ConditionallyValid in or_validities_set)
            and (Validity.Valid in or_validities_set)
        ):
            state_validity = Validity.Valid

        # Contains at least one of base, valid and conditionally valid - state is valid across this OR
        elif (len(or_validities_set) == 3) and (
            Validity.Invalid not in or_validities_set
        ):
            state_validity = Validity.Valid

        else:
            raise ConditionError("Condition not currently handled.")

        return state_validity

    def _calculate_state_validity(
        self, connection_pair_validities: list[list[Validity]]
    ) -> Validity:
        """Calculates the validity of the state across the connection pair validities.

        Args:
            connection_pair_validities: A list of lists of the validities of the connection pairs. Inner lists represent
            AND relationships. Elements in the outer list represent OR relationships.

        Returns:
            Validity.Valid or Validity.Invalid
        """

        # Calculate the validity of each AND relationship
        or_validities = self._calculate_and_validities(
            connection_pair_validities=connection_pair_validities
        )

        # Calculate validity across the OR relationships
        state_validity = self._calculate_or_validity(or_validities=or_validities)

        return state_validity

    def _is_state_invalid_by_dependent_concurrent_connections(
        self,
        state_df: pd.DataFrame,
        dependent_concurrent_connections: DependentConcurrentConnections,
        identifier: Identifier,
    ) -> bool:
        """Checks the validity of dependent connections in a state.

        If both sets of connections aren't valid, then state is not valid.

        Args:
            state_df: The connectivity matrix of the state to be checked.
            dependent_concurrent_connections: Dependent pairs of connections. For example, a PV system can't be
                connected if an inverter not present.
            identifier: Which Asset attribute to use as the identifier. Must be either "name" or "uid". Uniqueness is
                enforced for uid, but not for name.

        Returns:
            True if the state is invalid, False if the state is valid.

        Raises:
            ConditionError: If state_validity is not Validity.Valid or Validity.Invalid.
        """

        # Get connection pairs that share a common connection
        mutual_connection_pairs = self._get_mutual_connection_pairs(
            dependent_concurrent_connections=dependent_concurrent_connections
        )

        # Determine if each connection in each connection pair in dependent_concurrent_connections is present or not
        connection_pair_presences = self._get_all_connection_pair_presences(
            dependent_concurrent_connections=dependent_concurrent_connections,
            state_df=state_df,
            identifier=identifier,
        )

        # Calculate the validities of all connection pairs
        connection_pair_validities = self._calculate_connection_pair_validities(
            connection_pair_presences=connection_pair_presences,
            mutual_connection_pairs=mutual_connection_pairs,
            state_df=state_df,
            identifier=identifier,
        )

        # Calculate the validity of the state
        state_validity = self._calculate_state_validity(
            connection_pair_validities=connection_pair_validities
        )

        # Return bool for invalidity. Raise error if state_validity is neither Validity.Valid or Validity.Invalid
        if state_validity == Validity.Invalid:
            # If state is invalid, return True (that state is invalid)
            return True
        elif state_validity == Validity.Valid:
            # If state is valid, return False (that state is invalid)
            return False
        else:
            raise ConditionError("State is neither valid or invalid")

    @staticmethod
    def _check_and_get_max_connections(
        attachments: dict[Asset, list[Asset]],
        origin_state_df: pd.DataFrame,
        identifier: Identifier,
    ) -> pd.DataFrame:
        """Checks each asset in each connection of attachments has max_number_of_ports set.

        Args:
            attachments: A dictionary of assets (keys) and a list of assets that may be connected to them (values).
            origin_state_df: The connectivity matrix of the origin (base) MESNetwork.
            identifier: Which Asset attribute to use as the identifier. Must be either "name" or "uid". Uniqueness is
                enforced for uid, but not for name.

        Returns:
            A single column dataframe containing the max number of connections for each asset.
        """

        # We need to use the max_number_of_ports attribute in all assets to ensure a limit on how many connections
        # can be made between assets in attachments. Check that each asset in attachments has a valid
        # max_number_of_ports
        assets_max_connections = list()

        for key, values in attachments.items():
            if key.max_number_of_ports is None:
                raise ValueError(
                    f"max_number_of_ports needs to be set to create a state network. Offending asset is:"
                    f"name: {key.name}\n"
                    f"uid: {key.uid}\n"
                )

            assets_max_connections.append(
                (getattr(key, identifier), key.max_number_of_ports)
            )

            for asset in values:
                if asset.max_number_of_ports is None:
                    raise ValueError(
                        f"max_number_of_ports needs to be set to create a state network. Offending asset is:\n"
                        f"name: {asset.name}\n"
                        f"uid: {asset.uid}\n"
                    )
                assets_max_connections.append(
                    (getattr(asset, identifier), asset.max_number_of_ports)
                )

        assets_max_connections = set(assets_max_connections)

        # Create a new dataframe
        assets_max_connections_df = pd.DataFrame(
            index=origin_state_df.index, columns=["n_connections"]
        )

        # Add values to it
        for item in assets_max_connections:
            assets_max_connections_df.loc[item[0]] = item[1]

        return assets_max_connections_df

    def _calculate_allowed_state_transitions(
        self,
        allowed_states: dict[str, pd.DataFrame],
        mobile_assets: dict[str, Asset],
    ) -> AllowedStateTransitions:
        """Calculates the transitions allowed between allowed states.

        Transitions are different if an Asset is Mobility.Static or Mobility.Static.

        Args:
            allowed_states: A dictionary containing the identifier (key) and connectivity matrix (value) of each state.
            mobile_assets: A dictionary containing the identifier (key) and Asset (value) of each asset where
                Asset.mobility is Mobility.Mobile.

        Returns:
            A dictionary containing the identifier of the initial state (key), and a dictionary of the identifier of
            the final state and the transition matrix from the initial to the final state (value).
        """

        # If there is mobile assets
        if mobile_assets:
            return self._calculate_allowed_state_transitions_any_dynamic_assets(
                allowed_states=allowed_states,
                mobile_assets=mobile_assets,
            )

        # If there are no mobile assets
        else:
            return self._calculate_allowed_state_transitions_only_static_assets(
                allowed_states=allowed_states
            )

    @staticmethod
    def _calculate_allowed_state_transitions_only_static_assets(
        allowed_states: dict[str, pd.DataFrame],
    ) -> AllowedStateTransitions:
        """Calculates the transitions allowed between allowed states if only Mobility.Static assets are present in the
        origin (base) MESNetwork.

        Args:
            allowed_states: A dictionary containing the identifier (key) and connectivity matrix (value) of each state.

        Returns:
            A dictionary containing the identifier of the initial state (key), and a dictionary of the identifier of
            the final state and the transition matrix from the initial to the final state (value).
        """

        allowed_state_transitions = {}

        # Loop over all possible state transitions
        for state_identifier_i, state_i in allowed_states.items():
            for state_identifier_j, state_j in allowed_states.items():
                # Skip checking if a state can transition to itself. It cannot.
                if state_identifier_i == state_identifier_j:
                    continue

                # Calculate the transition df
                transition_df = state_j - state_i

                # Check for negative values in the transition df, ie. something has been removed. Disallow this
                # transition as things can only be added to the base network, not removed.
                if (transition_df < 0).any().any():
                    continue

                allowed_state_transitions.setdefault(state_identifier_i, {}).update(
                    {state_identifier_j: transition_df}
                )

        return allowed_state_transitions

    @staticmethod
    def _calculate_allowed_state_transitions_any_dynamic_assets(
        allowed_states: dict[str, pd.DataFrame],
        mobile_assets: dict[str, Asset],
    ) -> AllowedStateTransitions:
        """Calculates the transitions allowed between allowed states if there are any Mobility.Mobile assets are
        present in the origin (base) MESNetwork.

        Args:
            allowed_states: A dictionary containing the identifier (key) and connectivity matrix (value) of each state.
            mobile_assets: A dictionary containing the identifier (key) and Asset (value) of each asset where
                Asset.mobility is Mobility.Mobile.

        Returns:
            A dictionary containing the identifier of the initial state (key) and dictionary of the identifier of the
            final state and the transition matrix from the initial to the final state.
        """

        allowed_state_transitions = {}

        # Loop over all possible state transitions
        for state_identifier_i, state_i in allowed_states.items():
            for state_identifier_j, state_j in allowed_states.items():
                # Skip checking if a state can transition to itself. It cannot.
                if state_identifier_i == state_identifier_j:
                    continue

                # Calculate the transition df
                transition_df: pd.DataFrame = state_j - state_i

                # Get a list of the static asset identifiers
                static_asset_identifiers: list[str] = list(
                    set(list(transition_df)) - set(mobile_assets.keys())
                )

                # Check that there are no negative transition values for static assets
                if (
                    (
                        transition_df.loc[
                            static_asset_identifiers, static_asset_identifiers
                        ]
                        < 0
                    )
                    .any()
                    .any()
                ):
                    continue

                # Add this transition to the dictionary of allowed transitions
                allowed_state_transitions.setdefault(state_identifier_i, {}).update(
                    {state_identifier_j: transition_df}
                )

        return allowed_state_transitions

    @staticmethod
    def _convert_allowed_state_transitions_to_connection_pairs(
        allowed_state_transitions: AllowedStateTransitions,
    ) -> list[tuple[str, str]]:
        """Convert the allowed states dictionary to a list of allowed state transition tuples.

        Args:
            allowed_state_transitions: dictionary of state identifier and state allowed to transition to, along with the
            associated transition matrix.

        Returns:
            A list of allowed transitions from one state to another.
        """

        state_connection_pairs = []

        for state_identifier_i, value in allowed_state_transitions.items():
            for item in value:
                state_connection_pairs.append((state_identifier_i, item))

        return state_connection_pairs

    @staticmethod
    def _create_state_ports_from_state_connection_pairs(
        state_connection_pairs: list[tuple[str, str]],
        allowed_state_transitions: AllowedStateTransitions,
    ) -> dict[str, dict[str, StatePort]]:
        """Creates all StatePorts required for constructing a StateNetwork.

        Args:
            state_connection_pairs: Pairs of state strings defining state connections.
            allowed_state_transitions: dictionary of state identifier and state allowed to transition to, along with the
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
                        name=f"{state_1}_to_{state_2}",
                        transform=transform_1,
                        flow_direction=port_flow_1,
                    )
                }
            )

            # Add a port at the second end of the connection
            state_ports.setdefault(state_2, {}).update(
                {
                    state_1: StatePort(
                        name=f"{state_2}_to_{state_1}",
                        transform=transform_2,
                        flow_direction=port_flow_2,
                    )
                }
            )

            ports_already_added.append((state_1, state_2))

        return state_ports

    @staticmethod
    def _create_state_nodes_from_allowed_states(
        allowed_states: dict[str, pd.DataFrame],
        state_ports: dict[str, dict[str, StatePort]],
        origin_mes_network: MESNetwork,
    ) -> dict[str, StateNode]:
        """Creates all StateNodes required for constructing a StateNetwork.

        Args:
            allowed_states: A dictionary with a key of the str id of the state and the connection matrix.
            state_ports: A dictionary with a key of the str of the state_node the port is attached to,
                and value of the str of the state_node the port is going to as well as the StatePort.
            origin_mes_network: The base MESNetwork of the origin StateNode.

        Returns:
            A dictionary of the StateNode id and StateNode.
        """

        state_nodes = {}

        origin_state = allowed_states["origin"]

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
                interventions=(state - origin_state).abs().sum().sum(),
            )

            state_nodes[state_node.name] = state_node

        return state_nodes

    def _create_state_connections_from_state_connection_pairs(
        self,
        state_connection_pairs: list[tuple[str, str]],
        state_nodes: dict[str, StateNode],
        state_ports: dict[str, dict[str, StatePort]],
    ) -> list[StateConnection]:
        """Creates all StateConnections required for constructing a StateNetwork.

        Args:
            state_connection_pairs: Pairs of state strings defining state connections.
            state_nodes: A dictionary of the StateNode id and StateNode.
            state_ports: A dictionary with a key of the str of the state_node the port is attached to,
                and value of the str of the state_node the port is going to as well as the StatePort.

        Returns:
            A list of StateConnections.
        """

        # Find the unique set of state connections ignoring the ordering of the tuple pairs
        state_connection_pairs = list(
            set(
                [
                    tuple(sorted(connection_pair))
                    for connection_pair in state_connection_pairs
                ]
            )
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
        allowed_state_transitions: AllowedStateTransitions,
        origin_mes_network: MESNetwork,
        origin_state_df: pd.DataFrame,
    ) -> StateNetwork:
        """Create a StateNetwork from allowed states and allowed transitions.

        Args:
            allowed_states: A dictionary containing the identifier (key) and connectivity matrix (value) of each state.
            allowed_state_transitions: A dictionary containing the identifier of the initial state (key) and dictionary
                of the identifier of the final state and the transition matrix from the initial to the final state.
            origin_mes_network: The base MESNetwork of the origin StateNode.
            origin_state_df: The dataframe describing the connectivity of the origin state.

        Returns:
            A StateNetwork that describes all allowed states as nodes (StateNode) and all allowed transitions between
            allowed states as edges (StateConnection).
        """

        # First construct a list of all valid transitions between states.
        state_connection_pairs = (
            self._convert_allowed_state_transitions_to_connection_pairs(
                allowed_state_transitions
            )
        )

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
