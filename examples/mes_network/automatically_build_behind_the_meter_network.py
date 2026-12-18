"""Automatically build a simple behind-the-meter home electrical network including grid, connection point, load,
inverter, solar and battery using a MESNetworkBuilder.

See documentation for more details about building MESNetworks.
"""

from mes.domain.base import Asset


from mes.domain.commodity_transformer import Inverter
from mes.domain.electrical import (
    ElectricBattery,
    ElectricalBus,
    ElectricalGrid,
    ElectricalLoad,
    PV,
)
from mes.graph_utils.plot import NetworkPlotLayoutType
from mes.network import MESNetworkBuilder


# We first want to define all the nodes/assets that compose our network. There are many properties we can define for
# each node, but for now we'll keep it simple and only define a name for each.
connection_point = ElectricalBus(name="house")
grid = ElectricalGrid(name="grid")
inverter = Inverter(name="house_inverter")
solar = PV(name="house_solar")
load = ElectricalLoad(name="house_load")
battery = ElectricBattery(name="house_battery")

# We can put all these nodes into a list for convenience
nodes: list[Asset] = [
    connection_point,
    grid,
    inverter,
    solar,
    load,
    battery,
]

# Now we want to describe which nodes are connected to other nodes. As we're using the MESNetworkBuilder to building
# the MESNetwork, we can simply define a list of tuple pairs of nodes to connect.
connections: list[tuple[Asset, Asset]] = [
    (grid, connection_point),
    (connection_point, load),
    (connection_point, inverter),
    (inverter, solar),
    (inverter, battery),
]

# The MESNetworkBuilder can be used to automatically build our network. Let's instantiate a builder:
builder = MESNetworkBuilder()

# And then use the builder to create the network
mes_network = builder.build_network(nodes=nodes, connections=connections)

# Now we have our network. The MESNetwork has a function to view the network toplogy graph.
# Try playing around the the different layouts to see different ways of representing the network graph.
layout = NetworkPlotLayoutType.Default
mes_network.plot_network_topology(
    layout=layout,
    title=layout.value,
    show_node_names=True,
    show_node_types=True,
)
