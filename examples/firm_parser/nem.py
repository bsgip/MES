from mes import network
from mes.graph_utils import graph
from mes.network import FirmInputFiles

# Specify where to find the firm model files
firm_input_files = FirmInputFiles(
    lines="tests/firm_test_networks/lines.csv",
    loads="tests/firm_test_networks/lines.csv",
    generators="tests/firm_test_networks/generators.csv",
    storages="tests/firm_test_networks/storages.csv",
)

# Parse the firm model to a MESNetwork
mes_network = network.from_firm(firm_input_files=firm_input_files)

# Create a graph object
g = graph.from_mes_network(mes_network)

# View the graph
graph.plot_graph(g, defined_names=True)
