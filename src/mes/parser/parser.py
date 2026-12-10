from echo.models.base import OptimisationGraph

from mes.domain.base import Asset, Connection
from mes.parser.echo_map import mes_connection_to_echo_connection, mes_node_to_echo_node


def to_echo(nodes: list[Asset], connections: list[Connection]) -> OptimisationGraph:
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
