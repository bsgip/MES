""" Build a model of a building connected to the electrical and gas grid that has an electrical load, and a thermal
heating and cooling demand serviced by a gas boiler and a chiller using the auto_build function.
"""

from mes.domain import commodity_transformer, electrical, gas, thermal
from mes.graph_utils import graph
from mes import network
from mes.domain.configuration import Commodity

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

connected = [
    (electrical_grid, tx),
    (tx, building),
    (building, electrical_load),
    (building, chiller, Commodity.AC),
    (gas_grid, building),
    (building, boiler, Commodity.Gas),
    (boiler, thermal_load),
    (chiller, thermal_load),
]

# Create the network
building_network = network.auto_build(nodes=nodes, connected=connected)

# Create a graph object
building_graph = graph.from_mes_network(building_network)

# View the graph
graph.plot_graph(building_graph, short_names=True)
