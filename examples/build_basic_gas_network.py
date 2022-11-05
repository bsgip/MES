"""Build a very basic gas network, connecting a load to a source via a pipe.

Note that order of connection is important. The connect_to function has other keywords detailing
ports from each object to be connected. In most cases this will need to be use as the assumptions
made to automatically connect things aren't robust.
"""

from mes import network
from mes.domain import gas
from mes.domain.configuration import Commodity, PortFlow

# Define the assets
source = gas.GasSource()
pipe = gas.GasLine()
load = gas.GasLoad()

# Define the connections
connection1 = source.connect_to(pipe)
connection2 = pipe.connect_to(load)

# Build the MESNetwork
netw = network.MESNetwork(nodes=[source, pipe, load], connections=[connection1, connection2])

# Plot the network graph
netw.plot_graph

# Let's build the connections and network again, this time being explicit about port connections.

# Define the ports
source_ports = [
    gas.GasPort(
        name="source_to_pipe_port",
        commodity=Commodity.Gas,
        flow_direction=PortFlow.Export,
    )
]

pipe_ports = [
    gas.GasPort(
        name="pipe_to_source_port",
        commodity=Commodity.Gas,
        flow_direction=PortFlow.Both,
    ),
    gas.GasPort(
        name="pipe_to_load_port",
        commodity=Commodity.Gas,
        flow_direction=PortFlow.Both,
    ),
]

load_ports = [
    gas.GasPort(
        name="load_to_pipe_port",
        commodity=Commodity.Gas,
        flow_direction=PortFlow.Import,
    )
]

# Define the assets
source = gas.GasSource(ports=source_ports)
pipe = gas.GasLine(ports=pipe_ports)
load = gas.GasLoad(ports=load_ports)

# Define the connections
connection1 = source.connect_to(
    to_asset=pipe,
    self_port=source.ports_name_dict["source_to_pipe_port"],
    to_port=pipe.ports_name_dict["pipe_to_source_port"],
)
connection2 = pipe.connect_to(
    to_asset=load,
    self_port=pipe.ports_name_dict["pipe_to_load_port"],
    to_port=load.ports_name_dict["load_to_pipe_port"],
)

# Build the MESNetwork
netw = network.MESNetwork(nodes=[source, pipe, load], connections=[connection1, connection2])

# Plot the network graph
netw.plot_graph
