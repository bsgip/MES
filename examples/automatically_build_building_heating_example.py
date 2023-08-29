""" Automatically build a model of a building connected to the electrical and gas grid that has an electrical load, and
a thermal heating and cooling demand serviced by a gas boiler and a chiller using a MESNetworkBuilder.

See documentation for more details about building MESNetworks.
"""

from mes import network
from mes.domain import commodity_transformer, electrical, gas, thermal
from mes.domain.configuration import Commodity
from mes.graph_utils import graph

# Define each asset
electrical_grid = electrical.ElectricalGrid()
gas_grid = gas.GasGrid()
tx = electrical.PowerTransformer()
building = commodity_transformer.MultiCommodityBus()
electrical_load = electrical.ElectricalLoad()
chiller = commodity_transformer.Chiller()
boiler = commodity_transformer.Boiler()
thermal_load = thermal.Reservoir()

nodes = [electrical_grid, tx, gas_grid, building, electrical_load, chiller, boiler, thermal_load]

connections: list[network.NetworkBuilderConnection] = [
    (electrical_grid, tx),
    (tx, building),
    (building, electrical_load),
    (building, chiller, Commodity.AC),
    (gas_grid, building),
    (building, boiler, Commodity.Gas),
    (boiler, thermal_load),
    (chiller, thermal_load),
]

# Instantiate a MESNetworkBuilder
builder = network.MESNetworkBuilder()

# Create the network
building_network = builder.build_network(nodes=nodes, connections=connections)

# Create a graph object
building_graph = graph.from_mes_network(building_network)

# View the graph
graph.plot_graph(building_graph, short_names=True)
