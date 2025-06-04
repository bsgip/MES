# """Definitions of MESNetwork class."""
from collections import Counter
from logging.config import IDENTIFIER
from typing import Any, Dict, Iterable, List, Optional, Protocol, Set, Tuple, Union, cast, runtime_checkable

import numpy as np
import pandas as pd
from echo.models.base import OptimisationGraph
from iteration_utilities import duplicates
from pydantic import Field, root_validator

from mes.custom_types import NetworkBuilderConnection
from mes.domain.base import Asset
from mes.domain.base import BaseModel as PydanticBaseModel
from mes.domain.base import Connection, Port, validate
from mes.domain.configuration import Commodity, Mobility, Phase, PortFlow, Identifier
from mes.domain.electrical import ElectricalPort
from mes.domain.mappings import commodity_to_connection_type, commodity_to_port_type
from mes.parser.parser import Parser


@runtime_checkable
class Phasic(Protocol):
    phases: List[Phase]


def from_ejson(ejson_filename: str):
    # Get the nodes and connections
    nodes, connections = Parser.from_ejson(ejson_filename=ejson_filename)

    # build the MESNetworkObject
    builder = MESNetworkBuilder()
    mes_network = builder.build_network(
        nodes=nodes,
        connections=connections,
    )

    return mes_network


class NoUniqueMesNetworkError(Exception):
    pass


class MESNetwork(PydanticBaseModel):
    # _allowed_node_types = objects
    nodes: List[Asset] = Field(default=[], description="List of energy network Assets")
    connections: List[Connection] = Field(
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

    @root_validator()
    def _check_port_uniqueness(cls, values: dict[str, Any]) -> dict[str, Any]:
        """All ports must be unique."""
        if "nodes" not in values:
            raise ValueError("There are no nodes in this network.")

        nodes: List[Asset] = values.get("nodes", [])
        node_ports = [port.name for node in nodes for port in node.ports]
        if len(list(duplicates(node_ports))) > 0:
            raise ValueError(
                f"Ports in this network are not unique. Offending ports are: " f"{set(duplicates(node_ports))}"
            )

        return values

    @root_validator()
    def _check_all_ports_have_connections(cls, values: dict) -> dict:
        """Make sure all ports are associated with a connection object."""
        if values.get("all_ports_must_have_connections") and ("nodes" in values):
            # Get set of all port names from nodes
            node_ports = set([port.name for node in values.get("nodes", []) for port in node.ports])

            # Get set of all port names from connections
            connection_ports = []

            for connection in values.get("connections", []):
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
    def _check_ports_are_one_to_one(cls, values: dict) -> dict:
        """Only check if ports are connected to other ports with a one-to-one mapping."""
        if values.get("ports_one_to_one") and ("connections" in values):
            # Get all ports in connections
            connection_ports = []

            for connection in values.get("connections", []):
                connection_ports.append(connection.p1.name)
                connection_ports.append(connection.p2.name)

            many_to_one_ports = list(duplicates(connection_ports))

            if len(many_to_one_ports) != 0:
                raise ValueError(f"Ports are not connected one-to-one. Offending ports are: {many_to_one_ports}")

        return values

    @root_validator()
    def _check_more_than_one_port_for_each_commodity(cls, values: dict) -> dict:
        """Check that for each commodity in the network there are at least two ports to create an
        edge for commodity flow.
        """
        # No point in running this check if ports_one_to_one is False
        if not values.get("ports_one_to_one"):
            return values

        # Get the frequency of the commodities of each port
        port_commodities = [port.commodity for node in values.get("nodes", []) for port in node.ports]
        commodity_freq = Counter(port_commodities)

        # Check to see if there is only 1 port for any specific commodity. If there is raise an error.
        for commodity in commodity_freq:
            if commodity_freq[commodity] == 1:
                raise ValueError(f"Commodity {commodity} has only one port in total. Needs at least two.")

        return values

    @root_validator()
    def _check_port_flows_set_is_valid(cls, values: dict) -> dict:
        """Check for port flow matching. n(both) - np.abs(n(import)-n(export)) => 0 to be a valid set
        of port flow combinations.
        """
        if not values.get("ports_one_to_one"):
            return values

        if not values.get("all_ports_must_have_connections"):
            return values

        # Get all port flows
        port_flows = [port.flow_direction for node in values.get("nodes", []) for port in node.ports]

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

    def get_node_name_to_node_mapping(self) -> Dict:
        """returns a dictionary of nodes with name key and object as value."""
        return {node.name: node for node in self.nodes}

    def get_node_uid_to_node_mapping(self) -> Dict:
        """returns a dictionary of nodes with name key and object as value."""
        return {node.uid: node for node in self.nodes}

    def get_port_uid_to_node_uid_mapping(self) -> Dict:
        """Returns a dictionary of Port.uid: Asset.uid"""
        return {port.uid: node.uid for node in self.nodes for port in node.ports}

    def get_node_name_to_port_names_mapping(self) -> Dict:
        """Returns a dictionary of Asset.name: [Port.name]"""
        return {node.name: [port.name for port in node.ports] for node in self.nodes}

    def get_asset_object_connection_pairs(self) -> List[NetworkBuilderConnection]:
        """List of tuples of connections between assets."""
        return [(connection.asset1, connection.asset2) for connection in self.connections]

    def get_asset_name_connection_pairs(self) -> List[tuple[Optional[str], Optional[str]]]:
        """List of tuples of connections between assets."""
        return [(connection.asset1.name, connection.asset2.name) for connection in self.connections]

    def get_port_name_connection_pairs(self) -> List[tuple[Optional[str], Optional[str]]]:
        """List of tuples of connections between ports."""
        return [(connection.p1.name, connection.p2.name) for connection in self.connections]

    def get_asset_connection_pair_to_connection_mapping(self) -> Dict[tuple[str, str], Connection]:
        """Dictionary of nodes with name key and object as value."""
        return {(connection.asset1.name, connection.asset2.name): connection for connection in self.connections}

    def get_connection_port_uid_to_port_uid_mapping(self) -> Dict[str, str]:
        """Dictionary of the port to port mapping of each Connection object."""
        return {connection.p1.uid: connection.p2.uid for connection in self.connections} | {
            connection.p2.uid: connection.p1.uid for connection in self.connections
        }

    def get_port_uid_to_port_mapping(self) -> Dict[str, Port]:
        """Dictionary of the port name to port object mapping of each Connection object."""
        port_uid_to_port_map = dict()

        for connection in self.connections:
            if connection.p1.uid not in port_uid_to_port_map:
                port_uid_to_port_map[connection.p1.uid] = connection.p1
            if connection.p2.uid not in port_uid_to_port_map:
                port_uid_to_port_map[connection.p2.uid] = connection.p2

        return port_uid_to_port_map

    def get_port_to_connected_nodes_map_for_nodes(self, nodes: Iterable[Asset]) -> Dict[Asset, Dict[Port, Asset]]:
        """Dictionary of node to dictionaries of the node's ports to the connected node object.

        Example:
           |------p0,0----p1,1----n1
          n0------p0,1----p2,1----n2
           |------p0,2----p3,1----n3

        Input [n0], and get back the dictionary  {n0: {p(0,0): n1, p(0,1): n2, p(0,2): n3}} where n is a node object and
        p is a port object.
        """
        connected_nodes = dict()
        port_uid_to_port_uid_map = self.get_connection_port_uid_to_port_uid_mapping()
        port_uid_to_node_uid_map = self.get_port_uid_to_node_uid_mapping()
        node_uid_to_node_map = self.get_node_uid_to_node_mapping()

        for node in nodes:
            # Get ports of nodes
            ports = node.ports
            ports_to_connected_nodes = dict()

            for port in ports:
                # Get the connected port
                connected_port_uid = port_uid_to_port_uid_map[port.uid]
                # Get the node connected to the connected port
                connected_node_uid = port_uid_to_node_uid_map[connected_port_uid]
                # Get the connected node object from the connected node uid
                connected_node = node_uid_to_node_map[connected_node_uid]
                # Add port and connected node object to dictionary
                ports_to_connected_nodes[port] = connected_node

            # Add ports_to_connected_nodes to connected_nodes dictionary
            connected_nodes[node] = ports_to_connected_nodes

        return connected_nodes

    def get_connectivity_dataframe(self, identifier: Identifier) -> pd.DataFrame:
        """Return a dataframe version of a connectivity array with index/column names as node.name or name.uid."""
        if identifier == Identifier.Name:
            return self.get_name_connectivity_dataframe()

        elif identifier == Identifier.UID:
            return self.get_uid_connectivity_dataframe()

        else:
            raise ValueError(f"The identifier {identifier} is not a valid. It should be Identifier.Name or "
                             f"Identifier.UID.")

    def get_name_connectivity_dataframe(self) -> pd.DataFrame:
        """Return a dataframe version of a connectivity array with index/column names node.name."""

        # Instantiate a zero dataframe
        df = pd.DataFrame(0, index=[node.name for node in self.nodes], columns=[node.name for node in self.nodes])

        # Fill with a 1 for a connected set of assets
        for connection in self.connections:
            df.loc[connection.asset1.name, connection.asset2.name] += 1
            df.loc[connection.asset2.name, connection.asset1.name] += 1

        return df

    def get_uid_connectivity_dataframe(self) -> pd.DataFrame:
        """Return a dataframe version of a connectivity array with index/column names node.uid."""

        # Instantiate a zero dataframe
        df = pd.DataFrame(0, index=[node.uid for node in self.nodes], columns=[node.uid for node in self.nodes])

        # Fill with a 1 for a connected set of assets
        for connection in self.connections:
            df.loc[connection.asset1.uid, connection.asset2.uid] += 1
            df.loc[connection.asset2.uid, connection.asset1.uid] += 1

        return df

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

    def get_mobile_assets(self, identifier: Identifier) -> dict[str, Asset]:
        """Gets a dictionary of the mobile assets on the network

        Returns:
            Dictionary of asset name and Asset.

        """

        mobile_assets = {}

        for node in self.nodes:
            if node.mobility == Mobility.Mobile:
                if identifier == Identifier.Name:
                    mobile_assets[node.name] = node
                elif identifier == Identifier.UID:
                    mobile_assets[node.uid] = node

        return mobile_assets

    def to_echo(self) -> OptimisationGraph:
        return Parser.to_echo(nodes=self.nodes, connections=self.connections)


class MESNetworkBuilder:
    def __init__(self) -> None:
        pass

    @staticmethod
    def _get_common_commodities_between_two_assets(asset1: Asset, asset2: Asset) -> list[Commodity]:
        # Check common commodities between the two assets. commodity can be an enum or a list of enum
        commodities_0 = asset1.commodity if isinstance(asset1.commodity, list) else [asset1.commodity]
        commodities_1 = asset2.commodity if isinstance(asset2.commodity, list) else [asset2.commodity]
        common_commodities = list(set(commodities_0).intersection(set(commodities_1)))
        return common_commodities

    @staticmethod
    def _get_port_flow_directions_of_asset_for_particular_commodity(
        asset: Asset, commodity: Commodity
    ) -> list[Optional[PortFlow]]:
        flow_directions = []

        # Have to check if the asset has previously been built into a network. If it has,
        # check asset.unused_default_ports. If it hasn't, use asset.ports.
        if asset.discarded_default_ports is None:
            for port in asset.ports:
                if port.commodity == commodity:
                    flow_directions.append(port.flow_direction)
            # Set default ports to unused_default_ports
            asset.discarded_default_ports = asset.ports
        else:
            for port in asset.discarded_default_ports:
                if port.commodity == commodity:
                    flow_directions.append(port.flow_direction)

        return flow_directions

    @staticmethod
    def _check_nodes_type(nodes: List[Asset]) -> None:
        # Check nodes is not empty
        if not nodes:
            raise ValueError("The list of nodes is empty")

        # Ensure nodes are of correct type
        for node in nodes:
            if not isinstance(node, Asset):
                raise TypeError("nodes is not of correct type, List[Asset]. Offending connection is: \n" f"{node}")

    @staticmethod
    def _check_connections_type(connections: list[NetworkBuilderConnection]) -> None:
        def _raise_type_error_for_connection(item: NetworkBuilderConnection) -> None:
            raise TypeError(
                "connections is not of correct type, List[Tuple[Asset, Asset]] or "
                "List[Tuple[Asset, Asset, Commodity]]. Offending connection is: \n"
                f"{item}"
            )

        # Check connections is not empty
        if not connections:
            raise ValueError("The list of connections of connections is empty")

        # Ensure connections are of correct type
        for connection in connections:
            if not (isinstance(connection, tuple)):
                _raise_type_error_for_connection(connection)

            if not (isinstance(connection[0], Asset)):
                _raise_type_error_for_connection(connection)

            if not (isinstance(connection[1], Asset)):
                _raise_type_error_for_connection(connection)

            if len(connection) == 3:
                connection = cast(tuple[Asset, Asset, Commodity], connection)
                if not (isinstance(connection[2], Commodity)):
                    _raise_type_error_for_connection(connection)

    def _auto_build_nodes_and_connections(
        self, nodes: List[Asset], connections: list[NetworkBuilderConnection]
    ) -> Tuple[List[Asset], List[Connection]]:
        # Check inputs
        self._check_nodes_type(nodes)
        self._check_connections_type(connections)

        # Define the list to collect connection objects
        new_connections = []

        # Get number of default ports on each node
        n_default_ports = {}
        for node in nodes:
            # Get number of default ports on each node
            n_default_ports[node.name] = len(node.ports)

        for pair in connections:
            common_commodities = self._get_common_commodities_between_two_assets(pair[0], pair[1])

            # If there's no common commodities between the two assets, raise an error
            if not common_commodities:
                raise NoUniqueMesNetworkError(
                    f"The following two assets to be connected do not have any commodities in common: \n"
                    f"asset1: {pair[0].name} \n"
                    f"asset2: {pair[1].name} \n"
                    f"asset1 commodity: {pair[0].commodity} \n"
                    f"asset1 commodity: {pair[1].commodity} \n"
                )
            # If there's more than 1 common_commodity, there is ambiguity, so request commodity information.
            elif len(common_commodities) > 1:
                if len(pair) == 3:
                    pair = cast(tuple[Asset, Asset, Commodity], pair)
                    # Check that the inputted commodity is common to both
                    if pair[2] not in common_commodities:
                        raise NoUniqueMesNetworkError(
                            f"The inputted commodity is not shared between both assets. \n"
                            f"asset1: {pair[0].name} \n"
                            f"asset2: {pair[1].name} \n"
                            f"inputted commodity: {pair[2]} \n"
                            f"shared commodities across assets: {common_commodities}"
                        )
                    # If the commodity is already specified, set this to common_commodities
                    common_commodities = [pair[2]]
                else:
                    raise NoUniqueMesNetworkError(
                        f"Ambiguity connecting assets as two or more connections of different commodities "
                        f"are possible: \n"
                        f"asset1: {pair[0].name} \n"
                        f"asset2: {pair[1].name} \n"
                        f"commodities: {common_commodities} \n "
                        f"Please specify which commodity you would like to use for this connection in the "
                        f"'connected' keyword. Ie: \n"
                        f"(asset_1, asset_2, commodity)"
                    )

            # Set commodity to the only commodity that should be remaining in common_commodities
            commodity = common_commodities[0]

            # Create a new port on each node, based on the default ports of that node, and connect them
            # Name the new ports
            new_pair_0_port_name = f"{pair[0].name}_to_{pair[1].name}_{commodity.name.lower()}"
            new_pair_1_port_name = f"{pair[1].name}_to_{pair[0].name}_{commodity.name.lower()}"

            # Get flow direction from defaults of each port
            pair_0_flow_directions = self._get_port_flow_directions_of_asset_for_particular_commodity(
                pair[0], commodity
            )
            pair_1_flow_directions = self._get_port_flow_directions_of_asset_for_particular_commodity(
                pair[1], commodity
            )

            if (len(set(pair_0_flow_directions)) != 1) or (len(set(pair_1_flow_directions)) != 1):
                # Can probably work out flow_direction if one of the above is 1, but will do later
                raise NoUniqueMesNetworkError(
                    f"Ambiguity connecting asset {pair[0].name} and {pair[1].name}. \n"
                    f"No unique solution for: \n"
                    f"{commodity}\n"
                    f"{pair[0].name}: {pair_0_flow_directions} \n"
                    f"{pair[1].name}: {pair_1_flow_directions} \n"
                )

            # Create and append the ports to each node
            pair[0].ports.append(
                commodity_to_port_type[commodity](
                    name=new_pair_0_port_name, commodity=commodity, flow_direction=pair_0_flow_directions[0]
                )
            )
            pair[1].ports.append(
                commodity_to_port_type[commodity](
                    name=new_pair_1_port_name, commodity=commodity, flow_direction=pair_1_flow_directions[0]
                )
            )

            # Validate the new ports
            validate(pair[0].ports[0])
            validate(pair[1].ports[0])

            # Create a connection between these ports
            connection = commodity_to_connection_type[commodity](
                asset1=pair[0],
                asset2=pair[1],
                p1=pair[0].ports_name_dict[new_pair_0_port_name],
                p2=pair[1].ports_name_dict[new_pair_1_port_name],
            )

            # Append connection to connections list
            new_connections.append(connection)

        # Remove unused default ports that are now superfluous
        for node in nodes:
            del node.ports[: n_default_ports[node.name]]
            validate(node)

        # Return the nodes and new_connections
        return nodes, new_connections

    def build_network(
        self,
        nodes: list[Asset],
        connections: list[NetworkBuilderConnection],
        ports_one_to_one: bool = False,
        all_ports_must_have_connections: bool = True,
    ) -> MESNetwork:
        mes_nodes, mes_connections = self._auto_build_nodes_and_connections(nodes=nodes, connections=connections)

        mes_network = MESNetwork(
            nodes=mes_nodes,
            connections=mes_connections,
            ports_one_to_one=ports_one_to_one,
            all_ports_must_have_connections=all_ports_must_have_connections,
        )

        # If electrical nodes in the mes_network, check if phase information can be propagated from nodes to ports.
        mes_network = self._parse_port_phase_from_node(mes_network)

        return mes_network

    def add_elements(
        self,
        mes_network: MESNetwork,
        nodes: Optional[List[Asset]] = None,
        connections: Optional[List[NetworkBuilderConnection]] = None,
        ports_one_to_one: bool = None,
        all_ports_must_have_connections: bool = None,
    ) -> MESNetwork:
        """Add new nodes and connections to the network.

        This works by creating a new MESNetwork object from the current one and adding the required
        nodes and connections to it. This is done to ensure checks are run on the new network.
        ports_one_to_one and all_ports_must_have connections can be updated to reflect the new
        network's properties.
        """

        # Set nodes and connections to empty lists if they are None
        if nodes is None:
            nodes = []

        if connections is None:
            connections = []

        new_network = self.build_network(
            nodes=mes_network.nodes + nodes,
            connections=mes_network.get_asset_object_connection_pairs() + connections,
            ports_one_to_one=ports_one_to_one if ports_one_to_one is not None else mes_network.ports_one_to_one,
            all_ports_must_have_connections=(
                all_ports_must_have_connections
                if all_ports_must_have_connections is not None
                else mes_network.all_ports_must_have_connections
            ),
        )

        return new_network

    def remove_elements(
        self,
        mes_network: MESNetwork,
        nodes: Optional[List[Asset]] = None,
        connections: Optional[List[NetworkBuilderConnection]] = None,
        ports_one_to_one: Optional[bool] = None,
        all_ports_must_have_connections: Optional[bool] = None,
    ) -> MESNetwork:
        """Remove nodes and connections to the network.

        This works by creating a new MESNetwork object from the current one and removing the
        specified nodes and connections to it. This is done to ensure checks are run on the new
        network. ports_one_to_one and all_ports_must_have connections can be updated to reflect the
        new network's properties.
        """

        # Set nodes and connections to empty lists if they are None
        if nodes is None:
            nodes = []

        if connections is None:
            connections = []

        # Remove nodes one by one
        new_node_list = mes_network.nodes.copy()

        for node in nodes:
            new_node_list.remove(node)

        # Remove connection one by one
        new_connections_list = mes_network.get_asset_object_connection_pairs()

        for connection in connections:
            new_connections_list.remove(connection)

        new_network = self.build_network(
            nodes=new_node_list,
            connections=new_connections_list,
            ports_one_to_one=ports_one_to_one if ports_one_to_one is not None else mes_network.ports_one_to_one,
            all_ports_must_have_connections=(
                all_ports_must_have_connections
                if all_ports_must_have_connections is not None
                else mes_network.all_ports_must_have_connections
            ),
        )

        return new_network

    def _parse_port_phase_from_node(self, mes_network: MESNetwork) -> MESNetwork:
        """Checks if there are ElectricalPorts without phase information and fills if possible.

        Args:
            mes_network: The MESNetwork to check and fill missing phase information on ElectricalPorts.

        Returns:
            mes_network: The MESNetwork that has been checked and filled with missing phase information on
            ElectricalPorts.

        """
        port_uid_to_port_uid_map = mes_network.get_connection_port_uid_to_port_uid_mapping()
        port_uid_to_port_map = mes_network.get_port_uid_to_port_mapping()
        port_uid_to_node_uid_map = mes_network.get_port_uid_to_node_uid_mapping()
        node_uid_to_node_map = mes_network.get_node_uid_to_node_mapping()

        # Check each node
        for node in mes_network.nodes:
            # If node doesn't have a phases attribute, skip node.
            if not isinstance(node, Phasic):
                continue

            # Make mypy stop complaining about node not being an asset anymore
            node: Union[Asset, Phasic]
            # If node doesn't have phase information, skip node.
            if node.phases is None:
                continue

            # Check each port on a node
            for port in node.ports:
                # If the port is not an ElectricalPort, skip port.
                if not isinstance(port, ElectricalPort):
                    continue

                # If there are already phases, skip port.
                if port.phases:
                    continue

                common_phases: List[Phase] = list()

                # Determine what other node this port is connected to
                connected_port_uid: str = port_uid_to_port_uid_map[port.uid]
                connected_port: ElectricalPort = port_uid_to_port_map[connected_port_uid]

                # If the connected port uid has phases, then use that. If not, check if node phases exist
                if connected_port.phases:
                    # Get set of phases at the connected port
                    connected_port_phases: Set[Phase] = set(Phase(phase) for phase in connected_port.phases)

                    # Get the set of phases at the node
                    node_phases: Set[Phase] = set(Phase(phase) for phase in node.phases)

                    # Get the phases common to the connected port and the node
                    common_phases: List[Phase] = list(set.intersection(connected_port_phases, node_phases))

                    # assign these phases
                    port.phases = common_phases

                    continue

                # Get the connected node object
                connected_node_uid = port_uid_to_node_uid_map[connected_port_uid]
                connected_node = node_uid_to_node_map[connected_node_uid]

                # If the connected port doesn't have phase information, check if the connected node does
                if connected_node.phases:
                    # Get set of phases at the connected node
                    connected_node_phases: Set[Phase] = set(Phase(phase) for phase in connected_node.phases)

                    # Get the set of phases at the node
                    node_phases: Set[Phase] = set(Phase(phase) for phase in node.phases)

                    # Get the phases common to the connected port and the node
                    common_phases: List[Phase] = list(set.intersection(connected_node_phases, node_phases))

                    # assign these phases
                    port.phases = common_phases

                    continue

        return mes_network
