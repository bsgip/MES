"""This example explores a use case for infrastructure planning.

There are four buildings, represented by a connection point and load:
1. cp0_0 and load0_0
2. cp0_1 and load0_1
3. cp1_0 and load0_0
4. cp1_1 and load1_1

1 and 2 are constitute one 'hub', 3 and 4 constitute another 'hub'.

The heating for each building is currently being serviced by gas. This will be removed and replace with one of two
electrical heating options:
1. An individual heating device for each building in the hub.
2. A heating hub that services both buildings in that hub.

From an MESNetwork diagrammatic perspective, the situation looks like the below. Note that ~~ indicates an option of
placing a connection there.

Base Network:
                    load0_1   load1_1
                       |          |
                     cp0_1      cp1_1
                       |          |
                      cp0--grid--cp1
                       |          |
                     cp0_2      cp1_2
                      |           |
                    load0_2    load1_2


Individual Building Heating Option:

                    load0_1   load1_1
                      |          |
    load0_1_heating~~cp0_1      cp1_1~~load1_1_heating
                      |          |
                     cp0--grid--cp1
                      |          |
    load0_2_heating~~cp0_2      cp1_2~~load1_2_heating
                      |          |
                    load0_2    load1_2


Heating Hub Option:

                      load0_1   load1_1
                        |          |
                      cp0_1      cp1_1
                        |          |
    load0_heating_hub~~cp0--grid--cp1~~load1_heating_hub
                        |          |
                      cp0_2      cp1_2
                        |           |
                      load0_2    load1_2


In this situation, it doesn't make any sense to have a building's heating serviced by both an individual device and a
hub.

What end states are possible? How many pathways exist to get to these end states?
"""

from mes.domain.electrical import EV, ElectricalBus, ElectricalGrid, ElectricalLoad
from mes.graph_utils import graph
from mes.network import MESNetwork, MESNetworkBuilder
from mes.state_network import StateNetwork, StateNetworkBuilder

# Define the node and connections
n_hubs = 2
grid = ElectricalGrid(name="grid")
m0_nodes = {"grid": grid}
m0_connections = []

for i in range(n_hubs):
    m0_nodes[f"cp{i}"] = ElectricalBus(name=f"cp{i}", max_number_of_ports=4)
    m0_nodes[f"cp{i}_1"] = ElectricalBus(name=f"cp{i}_1", max_number_of_ports=3)
    m0_nodes[f"cp{i}_2"] = ElectricalBus(name=f"cp{i}_2", max_number_of_ports=3)
    m0_nodes[f"load{i}_1"] = ElectricalLoad(name=f"load{i}_1", max_number_of_ports=1)
    m0_nodes[f"load{i}_2"] = ElectricalLoad(name=f"load{i}_2", max_number_of_ports=1)
    m0_nodes[f"load{i}_heating_hub"] = ElectricalLoad(name=f"load{i}_heating_hub", max_number_of_ports=1)
    m0_nodes[f"load{i}_1_heating"] = ElectricalLoad(name=f"load{i}_1_heating", max_number_of_ports=1)
    m0_nodes[f"load{i}_2_heating"] = ElectricalLoad(name=f"load{i}_2_heating", max_number_of_ports=1)
    m0_connections.append((m0_nodes["grid"], m0_nodes[f"cp{i}"]))
    m0_connections.append((m0_nodes[f"cp{i}"], m0_nodes[f"cp{i}_1"]))
    m0_connections.append((m0_nodes[f"cp{i}"], m0_nodes[f"cp{i}_2"]))
    m0_connections.append((m0_nodes[f"cp{i}_1"], m0_nodes[f"load{i}_1"]))
    m0_connections.append((m0_nodes[f"cp{i}_2"], m0_nodes[f"load{i}_2"]))

# Instantiate a MESNetworkBuilder
builder = MESNetworkBuilder()

# Create the electrical network
mes_network: MESNetwork = builder.build_network(
    nodes=list(m0_nodes.values()), connections=m0_connections, all_ports_must_have_connections=False
)

# Plot the electrical network
g = graph.from_mes_network(mes_network)
graph.plot_graph(g)

# Instantiate the state network building
state_network_builder = StateNetworkBuilder()

# Define connections (attachments) from each node and disallowed concurrent connections
attachments = {}
disallowed_concurrent_connections = []

for i in range(n_hubs):
    attachments[m0_nodes[f"load{i}_heating_hub"]] = [m0_nodes[f"cp{i}"]]
    attachments[m0_nodes[f"load{i}_1_heating"]] = [m0_nodes[f"cp{i}_1"]]
    attachments[m0_nodes[f"load{i}_2_heating"]] = [m0_nodes[f"cp{i}_2"]]
    disallowed_concurrent_connections.append(
        ((m0_nodes[f"cp{i}"], m0_nodes[f"load{i}_heating_hub"]), (m0_nodes[f"cp{i}_1"], m0_nodes[f"load{i}_1_heating"]))
    )
    disallowed_concurrent_connections.append(
        ((m0_nodes[f"cp{i}"], m0_nodes[f"load{i}_heating_hub"]), (m0_nodes[f"cp{i}_2"], m0_nodes[f"load{i}_2_heating"]))
    )

# Build the state network
state_network: StateNetwork = state_network_builder.build_network(
    mes_network=mes_network,
    attachments=attachments,
    disallowed_concurrent_connections=disallowed_concurrent_connections,
    generate_mes_networks_at_nodes=False,
)

# --- Everything below here is to set up things for plotting the state network

# Define the colour map for nodes by how many 'buildings' are being serviced
node_color_map = {
    0: "red",
    1: "orange",
    2: "yellow",
    3: "blue",
    4: "green",
}

node_labels = {}
node_layers = {0: [], 1: [], 2: [], 3: [], 4: []}
node_colors = []
g = state_network.to_graph()

heating_cp_strings = []
for node_name, node in g.nodes.items():
    heating_hub_str = str(node["mes_object"].connectivity.loc["cp0", f"load0_heating_hub"]) + str(
        node["mes_object"].connectivity.loc["cp1", f"load1_heating_hub"]
    )
    heating_cp0_str = str(node["mes_object"].connectivity.loc["cp0_1", f"load0_1_heating"]) + str(
        node["mes_object"].connectivity.loc["cp0_2", f"load0_2_heating"]
    )
    heating_cp1_str = str(node["mes_object"].connectivity.loc["cp1_1", f"load1_1_heating"]) + str(
        node["mes_object"].connectivity.loc["cp1_2", f"load1_2_heating"]
    )

    node_progress = 0
    for i in range(n_hubs):
        node_progress = (
            node_progress
            + 2 * node["mes_object"].connectivity[f"load{i}_heating_hub"].sum()
            + node["mes_object"].connectivity[f"load{i}_1_heating"].sum()
            + node["mes_object"].connectivity[f"load{i}_2_heating"].sum()
        )
    node_labels[node_name] = f"[HH]{heating_hub_str}_[I1]{heating_cp0_str}_[I2]{heating_cp1_str}"
    node_layers[node_progress].append(node_name)
    node_colors.append(node_color_map[node_progress])

pos = {}

# Define node positions in graph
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
