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
                    load0_0   load1_0
                       |          |
                     cp0_0      cp1_0
                       |          |
                      cp0--grid--cp1
                       |          |
                     cp0_1      cp1_1
                      |           |
                    load0_1    load1_1


Individual Building Heating Option:

                    load0_0   load1_0
                      |          |
    load0_0_heating~~cp0_0      cp1_0~~load1_0_heating
                      |          |
                     cp0--grid--cp1
                      |          |
    load0_1_heating~~cp0_1      cp1_1~~load1_1_heating
                      |          |
                    load0_1    load1_1


Heating Hub Option:

                      load0_0   load1_0
                        |          |
                      cp0_0      cp1_0
                        |          |
    load0_heating_hub~~cp0--grid--cp1~~load1_heating_hub
                        |          |
                      cp0_1      cp1_1
                        |           |
                      load0_1    load1_1


In this situation, it doesn't make any sense to have a building's heating serviced by both an individual device and a
hub.

What end states are possible? How many pathways exist to get to these end states?
"""

from mes.domain.electrical import ElectricalBus, ElectricalGrid, ElectricalLoad
from mes.network import MESNetwork, MESNetworkBuilder
from mes.plotting_config import colorscales
from mes.state_network import (
    ConnectionPair,
    HolePunchInputs,
    SimpleConnection,
    StateNetworkBuilder,
)

# Define the node and connections
nodes = []
connections = []

# The grid
grid = ElectricalGrid(name="grid")

# The "0" hub buildings
cp0 = ElectricalBus(name="cp0", max_number_of_ports=4)
cp0_0 = ElectricalBus(name="cp0_0", max_number_of_ports=3)
cp0_1 = ElectricalBus(name="cp0_1", max_number_of_ports=3)
load0_0 = ElectricalLoad(name="load0_0", max_number_of_ports=1)
load0_1 = ElectricalLoad(name="load0_1", max_number_of_ports=1)
load0_heating_hub = ElectricalLoad(name="load0_heating_hub", max_number_of_ports=1)
load0_0_heating = ElectricalLoad(name="load0_0_heating", max_number_of_ports=1)
load0_1_heating = ElectricalLoad(name="load0_1_heating", max_number_of_ports=1)

# The "1" hub buildings
cp1 = ElectricalBus(name="cp1", max_number_of_ports=4)
cp1_0 = ElectricalBus(name="cp1_0", max_number_of_ports=3)
cp1_1 = ElectricalBus(name="cp1_1", max_number_of_ports=3)
load1_0 = ElectricalLoad(name="load1_0", max_number_of_ports=1)
load1_1 = ElectricalLoad(name="load1_1", max_number_of_ports=1)
load1_heating_hub = ElectricalLoad(name="load1_heating_hub", max_number_of_ports=1)
load1_0_heating = ElectricalLoad(name="load1_heating", max_number_of_ports=1)
load1_1_heating = ElectricalLoad(name="load1_1_heating", max_number_of_ports=1)

nodes = [
    grid,
    cp0,
    cp0_0,
    cp0_1,
    load0_0,
    load0_1,
    load0_heating_hub,
    load0_0_heating,
    load0_1_heating,
    cp1,
    cp1_0,
    cp1_1,
    load1_0,
    load1_1,
    load1_heating_hub,
    load1_0_heating,
    load1_1_heating,
]

# Define connections for "0" hub
grid_cp0 = SimpleConnection(asset1=grid, asset2=cp0)
cp0_cp0_0 = SimpleConnection(asset1=cp0, asset2=cp0_0)
cp0_cp0_1 = SimpleConnection(asset1=cp0, asset2=cp0_1)
cp0_0_load0_0 = SimpleConnection(asset1=cp0_0, asset2=load0_0)
cp0_1_load0_1 = SimpleConnection(asset1=cp0_1, asset2=load0_1)

# Define connections for "1" hub
grid_cp1 = SimpleConnection(asset1=grid, asset2=cp1)
cp1_cp1_0 = SimpleConnection(asset1=cp1, asset2=cp1_0)
cp1_cp1_1 = SimpleConnection(asset1=cp1, asset2=cp1_1)
cp1_0_load1_0 = SimpleConnection(asset1=cp1_0, asset2=load1_0)
cp1_1_load1_1 = SimpleConnection(asset1=cp1_1, asset2=load1_1)

# connections = [
#   grid_cp0,
#   cp0_cp0_0,
#   cp0_cp0_1,
#   cp0_0_load0_0,
#   cp0_1_load0_1,
#   grid_cp1,
#   cp1_cp1_0,
#   cp1_cp1_1,
#   cp1_0_load1_0,
#   cp1_1_load1_1,
# ]

connections = [
    (grid, cp0),
    (cp0, cp0_0),
    (cp0, cp0_1),
    (cp0_0, load0_0),
    (cp0_1, load0_1),
    (grid, cp1),
    (cp1, cp1_0),
    (cp1, cp1_1),
    (cp1_0, load1_0),
    (cp1_1, load1_1),
]


# Define connections for attachments
cp0_0_load0_0_heating = SimpleConnection(asset1=cp0_0, asset2=load0_0_heating)
cp0_1_load0_1_heating = SimpleConnection(asset1=cp0_1, asset2=load0_1_heating)
cp0_load0_heating_hub = SimpleConnection(asset1=cp0, asset2=load0_heating_hub)

# Define connections for attachments
cp1_0_load1_0_heating = SimpleConnection(asset1=cp1_0, asset2=load1_0_heating)
cp1_1_load1_1_heating = SimpleConnection(asset1=cp1_1, asset2=load1_1_heating)
cp1_load1_heating_hub = SimpleConnection(asset1=cp1, asset2=load1_heating_hub)

# Instantiate a MESNetworkBuilder
builder = MESNetworkBuilder()

# connection_tuples = [(con.asset1, con.asset2) for con in connections]

# Create the electrical network
mes_network: MESNetwork = builder.build_network(
    nodes=nodes, connections=connections, all_ports_must_have_connections=False
)

# Plot the electrical network
mes_network.plot_network_topology(layout="tree")

# Define connections (attachments) from each node and disallowed concurrent connections
attachments = {}
dependent_concurrent_connections = []
disallowed_concurrent_connections = []

# Define attachments
attachments[load0_heating_hub] = [cp0]
attachments[load0_0_heating] = [cp0_0]
attachments[load0_1_heating] = [cp0_1]
attachments[load1_heating_hub] = [cp1]
attachments[load1_0_heating] = [cp1_0]
attachments[load1_1_heating] = [cp1_1]

# Add ConnectionPairs to the disallowed concurrent connections list
disallowed_concurrent_connections.append(
    ConnectionPair(
        connection1=cp0_load0_heating_hub,
        connection2=cp0_0_load0_0_heating,
    )
)
disallowed_concurrent_connections.append(
    ConnectionPair(
        connection1=cp0_load0_heating_hub,
        connection2=cp0_1_load0_1_heating,
    )
)
disallowed_concurrent_connections.append(
    ConnectionPair(
        connection1=cp1_load1_heating_hub,
        connection2=cp1_0_load1_0_heating,
    )
)
disallowed_concurrent_connections.append(
    ConnectionPair(
        connection1=cp1_load1_heating_hub,
        connection2=cp1_1_load1_1_heating,
    )
)

# Create the inputs for the state_network_builder
build_inputs = HolePunchInputs(
    mes_network=mes_network,
    attachments=attachments,
    disallowed_concurrent_connections=disallowed_concurrent_connections,
    generate_mes_networks_at_nodes=False,
)

# Instantiate the state network building
state_network_builder = StateNetworkBuilder()

# Build the state network
state_network = state_network_builder.build_state_network(
    method="hole_punch",
    build_inputs=build_inputs,
)

# Plot the state network in 2D
state_network.plot_network_topology(layout="tree", colorscale=colorscales["roygb"], is_3d_plot=True)


# Plot the state network in 3D
state_network.plot_network_topology(layout="energy", colorscale=colorscales["roygb"], is_3d_plot=True)
