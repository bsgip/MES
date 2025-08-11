"""In this example, we look at two connected behind the meter networks with the option for each to attach a solar
asset and a battery. All assets are related by an 'or' relation, ie. each behind the meter network must have neither
attached, or both solar and battery attached - however the decision of each behind the meter network is independent
of the other behind the meter network.
"""

from mes.domain.commodity_transformer import Inverter
from mes.domain.electrical import PV, ElectricalBus, ElectricalGrid, ElectricalLoad, ElectricBattery, PowerTransformer
from mes.graph_utils import graph
from mes.network import MESNetworkBuilder
from mes.state_network import (
    ConnectionPair,
    DependentConcurrentConnections,
    SimpleConnection,
    StateNetworkBuilder,
)

# Define each asset
grid = ElectricalGrid(name="grid")
transformer = PowerTransformer(name="transformer")

house_0 = ElectricalBus(name="house_0", max_number_of_ports=3)
load_0 = ElectricalLoad(name="load_0")
inverter_0 = Inverter(name="inverter_0", max_number_of_ports=3)
solar_0 = PV(name="solar_0", max_number_of_ports=1)
battery_0 = ElectricBattery(name="battery_0", max_number_of_ports=1)

house_1 = ElectricalBus(name="house_1", max_number_of_ports=3)
load_1 = ElectricalLoad(name="load_1")
inverter_1 = Inverter(name="inverter_1", max_number_of_ports=3)
solar_1 = PV(name="solar_1", max_number_of_ports=1)
battery_1 = ElectricBattery(name="battery_1", max_number_of_ports=1)


nodes = [
    grid,
    transformer,
    house_0,
    load_0,
    inverter_0,
    solar_0,
    battery_0,
    house_1,
    load_1,
    inverter_1,
    solar_1,
    battery_1,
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
attachments[house_0] = [inverter_0]
attachments[inverter_0] = [solar_0, battery_0]
attachments[house_1] = [inverter_1]
attachments[inverter_1] = [solar_1, battery_1]

# Define the connections
house_0_inverter_0 = SimpleConnection(asset1=house_0, asset2=inverter_0)
inverter_0_solar_0 = SimpleConnection(asset1=inverter_0, asset2=solar_0)
inverter_0_battery_0 = SimpleConnection(asset1=inverter_0, asset2=battery_0)
house_1_inverter_1 = SimpleConnection(asset1=house_1, asset2=inverter_1)
inverter_1_solar_1 = SimpleConnection(asset1=inverter_1, asset2=solar_1)
inverter_1_battery_1 = SimpleConnection(asset1=inverter_1, asset2=battery_1)

# Define simple connections for checking dependent concurrent connections
dependent_concurrent_connections = DependentConcurrentConnections(
    or_relation=[
        [
            ConnectionPair(connection1=house_0_inverter_0, connection2=inverter_0_solar_0),
            ConnectionPair(connection1=house_0_inverter_0, connection2=inverter_0_battery_0),
        ],
        [ConnectionPair(connection1=house_1_inverter_1, connection2=inverter_1_solar_1)],
        [ConnectionPair(connection1=house_1_inverter_1, connection2=inverter_1_battery_1)],
    ]
)

# The DependentConcurrentConnections object can also be built by instantiating it with no inputs, and then add one
# 'and' relation at a time.
dependent_concurrent_connections = DependentConcurrentConnections()
dependent_concurrent_connections.add_and_relation(
    [
        ConnectionPair(connection1=house_0_inverter_0, connection2=inverter_0_solar_0),
        ConnectionPair(connection1=house_0_inverter_0, connection2=inverter_0_battery_0),
    ]
)
dependent_concurrent_connections.add_and_relation(
    [ConnectionPair(connection1=house_1_inverter_1, connection2=inverter_1_solar_1)]
)
dependent_concurrent_connections.add_and_relation(
    [ConnectionPair(connection1=house_1_inverter_1, connection2=inverter_1_battery_1)]
)

# Build the state network
state_network = state_network_builder.build_network(
    mes_network=mes_network,
    attachments=attachments,
    disallowed_concurrent_connections=None,
    dependent_concurrent_connections=dependent_concurrent_connections,
    generate_mes_networks_at_nodes=False,
)

state_graph = graph.from_mes_network(state_network)

node_color_map = {
    0: "red",
    1: "orange",
    2: "yellow",
    3: "blue",
    4: "green",
}

# Define plot layout and namings
node_labels = {}
node_layers = {0: [], 1: [], 2: [], 3: [], 4: []}
node_colors = []

# Define node names
for node_name, node in state_graph.nodes.items():
    house_0_str = str(node["mes_object"].connectivity.loc["inverter_0", "solar_0"]) + str(
        node["mes_object"].connectivity.loc["inverter_0", "battery_0"]
    )
    house_1_str = str(node["mes_object"].connectivity.loc["inverter_1", "solar_1"]) + str(
        node["mes_object"].connectivity.loc["inverter_1", "battery_1"]
    )

    node_progress = (
        node["mes_object"].connectivity.loc["inverter_0", "solar_0"]
        + node["mes_object"].connectivity.loc["inverter_0", "battery_0"]
        + node["mes_object"].connectivity.loc["inverter_1", "solar_1"]
        + node["mes_object"].connectivity.loc["inverter_1", "battery_1"]
    )

    node_labels[node_name] = f"{house_0_str}{house_1_str}"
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
