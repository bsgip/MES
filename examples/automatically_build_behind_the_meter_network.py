""" Automatically build a simple behind-the-meter home electrical network including grid, connection point, load,
inverter, solar and battery using a MESNetworkBuilder.

See documentation for more details about building MESNetworks.
"""

from mes import network
from mes.domain import commodity_transformer, electrical
from mes.graph_utils import graph

# Define each asset
connection_point = electrical.ElectricalBus()
grid = electrical.ElectricalGrid()
inverter = commodity_transformer.Inverter()
solar = electrical.PV()
house = electrical.ElectricalLoad()
battery = electrical.ElectricBattery()

nodes = [connection_point, grid, inverter, solar, house, battery]

# Define connected assets
connections: list[network.NetworkBuilderConnection] = [
    (grid, connection_point),
    (connection_point, house),
    (connection_point, inverter),
    (inverter, solar),
    (inverter, battery),
]

# Instantiate a MESNetworkBuilder
builder = network.MESNetworkBuilder()

# Create the network
auto_mes_network = builder.build_network(nodes=nodes, connections=connections)

# Create a graph object
btm_graph = graph.from_mes_network(auto_mes_network)

# View the graph
graph.plot_graph(btm_graph, short_names=True)
