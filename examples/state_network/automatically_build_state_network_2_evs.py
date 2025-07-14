"""All assets can either be 'static' or 'mobile' attribute. The default for this attribute is static. EVs are by
their very nature mobile assets on the time scales that we tend to think of them on.

See what happens when you to the StateNetwork plot when you change mobility=Mobility.Static to Mobility.Mobile on
line 27.
"""
from mes.domain.commodity_transformer import Inverter
from mes.domain.configuration import Mobility
from mes.domain.electrical import PV, ElectricalBus, ElectricalGrid, ElectricalLoad, ElectricBattery, PowerTransformer, \
    EV
from mes.graph_utils import graph
from mes.network import MESNetworkBuilder
from mes.state_network import ConnectionPair, DependentConcurrentConnections, SimpleConnection, StateNetworkBuilder


# Define each asset
grid = ElectricalGrid(name="grid")
transformer = PowerTransformer(name="transformer")

house_0 = ElectricalBus(name="house_0", max_number_of_ports=3)
load_0 = ElectricalLoad(name="load_0")

house_1 = ElectricalBus(name="house_1", max_number_of_ports=3)
load_1 = ElectricalLoad(name="load_1")

# To ensure that the EV can only connect to one house at a time, max_number_of_ports must be set to 1
ev_0 = EV(name="ev_0", mobility=Mobility.Mobile, max_number_of_ports=1)
ev_1 = EV(name="ev_0", mobility=Mobility.Mobile, max_number_of_ports=1)

nodes = [
    grid,
    transformer,
    house_0,
    load_0,
    house_1,
    load_1,
    ev_0,
    ev_1,
]

# Define connected assets
connections = [
    (grid, transformer),
    (transformer, house_0),
    (house_0, load_0),
    (transformer, house_1),
    (house_1, load_1),
]

# Instantiate a MESNetworkBuilder
builder = MESNetworkBuilder()

# Create the network. all_ports_must_have_connections must be set to False
mes_network = builder.build_network(nodes=nodes, connections=connections, all_ports_must_have_connections=False)

# Plot the electrical network
g = graph.from_mes_network(mes_network)
graph.plot_graph(g)

# Instantiate the state network building
state_network_builder = StateNetworkBuilder()

# Define connections (attachments) from each node and disallowed concurrent connections
attachments = {}
attachments[house_0] = [ev_0, ev_1]
attachments[house_1] = [ev_0, ev_1]

# Build the state network
state_network = state_network_builder.build_network(
    mes_network=mes_network,
    attachments=attachments,
    disallowed_concurrent_connections=None,
    dependent_concurrent_connections=None,
    generate_mes_networks_at_nodes=False,
)

state_graph = graph.from_mes_network(state_network)

node_color_map = {
    0: "red",
    1: "yellow",
    2: "green",
}

# Define plot layout and namings
node_labels = {}
node_layers = {0: [], 1: [], 2:[]}
node_colors = []

# Define node names
for node_name, node in state_graph.nodes.items():
    label = str(node["mes_object"].connectivity.loc["house_0", "ev"]) + str(
        node["mes_object"].connectivity.loc["house_1", "ev"]
    )
    node_progress = (
        node["mes_object"].connectivity.loc["house_0", "ev"]
        + node["mes_object"].connectivity.loc["house_1", "ev"]
    )

    node_labels[node_name] = label
    node_layers[node_progress].append(node_name)
    node_colors.append(node_color_map[node_progress])

# Define node positions in graph
pos = {}

for layer, node_names in node_layers.items():
    i = 0
    # Define column and row
    for node_name in node_names:
        pos[node_name] = [layer, i]
        i += 1
    # Centre align each column
    for node_name in node_names:
        pos[node_name][1] = pos[node_name][1] - (i / 2)


state_graph = graph.from_mes_network(state_network)
graph.plot_state_graph(state_graph, node_labels=node_labels, node_colors=node_colors, pos=pos)
