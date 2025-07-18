# Convert firm model to MESNetwork and then to echo
from mes import network
from mes.custom_types import FirmInputFiles
from mes.graph_utils import graph
from mes.network import MESNetworkBuilder
import cProfile


def run():
    firm_input_files = FirmInputFiles(
        lines="/home/pickle/code/MES/tests/firm_test_networks/lines.csv",
        loads="/home/pickle/code/MES/tests/firm_test_networks/lines.csv",
        generators="/home/pickle/code/MES/tests/firm_test_networks/generators.csv",
        storages="/home/pickle/code/MES/tests/firm_test_networks/storages.csv",
    )

    mes_network = network.from_firm(firm_input_files=firm_input_files)

    # Check for None or 0 values that echo won't like and remove those nodes.
    nodes_to_remove = []

    for node in mes_network.nodes:
        if hasattr(node, "p_max"):
            if node.p_max in [0, None]:
                nodes_to_remove.append(node)

        if hasattr(node, "p_charge_max"):
            if node.dod_limit in [0, None]:
                nodes_to_remove.append(node)


    connections_to_remove = mes_network.get_object_connection_pairs_containing_specific_nodes(nodes=nodes_to_remove)

    builder = MESNetworkBuilder()

    mes_network = builder.remove_elements(
        mes_network=mes_network,
        nodes=nodes_to_remove,
        connections=connections_to_remove
    )

    echo_network = mes_network.to_echo()

    # Create a graph object
    g = graph.from_mes_network(mes_network)

    # View the graph
    graph.plot_graph(g, defined_names=True)


cProfile.run('run()')