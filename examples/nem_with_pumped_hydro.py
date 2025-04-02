from mes import prebuilt_networks
from mes.domain import hydro, commodity_transformer
from mes.domain.base import Connection
from mes.domain.configuration import Units, Commodity, PortFlow
from mes.domain.hydro import HydroPort
from mes.graph_utils import graph
from mes.network import MESNetworkBuilder

# Get the region level nem electrical network
nem = prebuilt_networks.build_nem_region_level_network()

# Instantiate the builder
builder = MESNetworkBuilder()

# --- Scenario 1: Add hydro to nem ---
# # Define the nodes required in a hydro facility
turbine = commodity_transformer.HydroTurbine(
    name="turbine",
    generation_coefficient_of_performance=0.9,
    start_up_generation_coefficient_of_performance=0.7,
    min_water_input=(0, Units.M3pS),
    max_water_input=(100, Units.M3pS),
    max_electrical_output=(10 ** 6, Units.W),
)
upper_reservoir = hydro.HydroReservoir(
    name="upper_reservoir",
    rating_volume=(1000, Units.M3),
    ports=[HydroPort(flow_direction=PortFlow.Export)],
)
lower_reservoir = hydro.HydroReservoir(
    name="lower_reservoir",
    rating_volume=(1100, Units.M3),
    ports=[HydroPort(flow_direction=PortFlow.Import)]
)

# Place all the pumped hydro nodes in a list
nodes = [turbine, upper_reservoir, lower_reservoir]

# Define intra-hydro connections and where the power outputs to - NSW bus
connections = [
    (upper_reservoir, turbine),
    (turbine, lower_reservoir),
    (turbine, nem.get_node_name_to_node_mapping()["NSW"])
]

# Add the hydro elements to nem
nem_with_hydro = builder.add_elements(
    mes_network=nem,
    nodes = nodes,
    connections = connections,
    ports_one_to_one=True,
)


# --- Scenario 2 - add a pumped hydro system to NSW ---
# Define the nodes required in a pumped hydro facility
turbine = commodity_transformer.HydroReversibleTurbine(
    name="reversible_turbine",
    generation_coefficient_of_performance=0.9,
    start_up_generation_coefficient_of_performance=0.7,
    pumping_coefficient_of_performance=0.8,
    start_up_pumping_coefficient_of_performance=0.6,
    min_water_input=(0, Units.M3pS),
    max_water_input=(100, Units.M3pS),
    max_eletrical_input=(10 ** 6, Units.W),
    max_electrical_output=(10 ** 6, Units.W),
)
upper_reservoir = hydro.HydroReservoir(name="upper_reservoir", rating_volume=(1000, Units.M3))
lower_reservoir = hydro.HydroReservoir(name="lower_reservoir", rating_volume=(1100, Units.M3))

# Place all the pumped hydro nodes in a list
nodes = [turbine, upper_reservoir, lower_reservoir]

# Define intra-pumped hydro connections and where the power inputs/outputs from - NSW bus
connections = [
    (upper_reservoir, turbine),
    (turbine, lower_reservoir),
    (turbine, nem.get_node_name_to_node_mapping()["NSW"])
]

# Add the pumped hydro elements to nem
nem_with_pumped_hydro = builder.add_elements(
    mes_network=nem,
    nodes = nodes,
    connections = connections,
    ports_one_to_one=True,
)

# --- Scenario 3: Add hydro to nem with no lower reservoir, and inflow node ---
# # Define the nodes required in a hydro facility
turbine = commodity_transformer.HydroTurbine(
    name="turbine",
    generation_coefficient_of_performance=0.9,
    start_up_generation_coefficient_of_performance=0.7,
    min_water_input=(0, Units.M3pS),
    max_water_input=(100, Units.M3pS),
    max_electrical_output=(10 ** 6, Units.W),
)
water_inflow = hydro.HydroSource(name="water_inflow")
upper_reservoir = hydro.HydroReservoir(
    name="upper_reservoir",
    rating_volume=(1000, Units.M3),
)
water_outflow = hydro.EnvironmentalHydroReservoir(name="water_outflow")

# Place all the pumped hydro nodes in a list
nodes = [water_inflow, upper_reservoir, turbine, water_outflow]

# Define intra-hydro connections and where the power outputs to - NSW bus
connections = [
    (water_inflow, upper_reservoir),
    (upper_reservoir, turbine),
    (turbine, water_outflow),
    (turbine, nem.get_node_name_to_node_mapping()["NSW"])
]

# Add the hydro elements to nem
nem_with_hydro = builder.add_elements(
    mes_network=nem,
    nodes=nodes,
    connections=connections,
    ports_one_to_one=True,
)

# # --- Plot the resulting graphs ---
# # Plot the nem graph
# nem_graph = graph.from_mes_network(nem)
# graph.plot_graph(graph=nem_graph)
#
# # Plot the nem with pumped hydro
# nem_with_hydro_graph = graph.from_mes_network(nem_with_hydro)
# graph.plot_graph(graph=nem_with_hydro_graph)
#
# # Plot the nem with pumped hydro
# nem_with_pumped_hydro_graph = graph.from_mes_network(nem_with_pumped_hydro)
# graph.plot_graph(graph=nem_with_pumped_hydro_graph)
