"""Automatically build a simple behind-the-meter home electrical network including grid, connection point, load,
inverter, solar and battery using a MESNetworkBuilder.

See documentation for more details about building MESNetworks.
"""

from mes.network import MESNetworkBuilder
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
connections = [
    (grid, connection_point),
    (connection_point, house),
    (connection_point, inverter),
    (inverter, solar),
    (inverter, battery),
]

# Instantiate a MESNetworkBuilder
builder = MESNetworkBuilder()

# Create the network
auto_mes_network = builder.build_network(nodes=nodes, connections=connections)

# View the graph
auto_mes_network.plot_network_topology()
