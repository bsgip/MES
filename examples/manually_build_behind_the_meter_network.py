""" Manually build a simple behind-the-meter home electrical network including grid, connection point, load, inverter,
solar and battery.

See documentation for more details about building MESNetworks.
"""

from mes.domain import commodity_transformer, electrical
from mes.domain.configuration import Commodity, Phase, PortFlow, Units
from mes.domain.custom_types import ComplexTuple
from mes.graph_utils import graph
from mes.network import MESNetwork

# Define the ports for each asset
connection_point_ports = [
    electrical.ElectricalPort(
        name="connection_point_to_grid_port", commodity=Commodity.AC, flow_direction=PortFlow.Both
    ),
    electrical.ElectricalPort(
        name="connection_point_to_house_port", commodity=Commodity.AC, flow_direction=PortFlow.Export
    ),
    electrical.ElectricalPort(
        name="connection_point_to_inverter_port", commodity=Commodity.AC, flow_direction=PortFlow.Both
    ),
]

inverter_ports = [
    electrical.ElectricalPort(
        name="inverter_to_connection_point_port", commodity=Commodity.AC, flow_direction=PortFlow.Both
    ),
    electrical.ElectricalPort(name="inverter_to_solar_port", commodity=Commodity.DC, flow_direction=PortFlow.Import),
    electrical.ElectricalPort(name="inverter_to_battery_port", commodity=Commodity.DC, flow_direction=PortFlow.Both),
]

grid_ports = [
    electrical.ElectricalPort(
        name="grid_to_connection_point_port", commodity=Commodity.AC, flow_direction=PortFlow.Both
    )
]

house_ports = [
    electrical.ElectricalPort(
        name="house_to_connection_point_port", commodity=Commodity.AC, flow_direction=PortFlow.Import
    )
]

solar_ports = [
    electrical.ElectricalPort(name="solar_to_inverter_port", commodity=Commodity.DC, flow_direction=PortFlow.Export)
]

battery_ports = [
    electrical.ElectricalPort(name="battery_to_inverter_port", commodity=Commodity.DC, flow_direction=PortFlow.Both)
]

# Define each asset
connection_point = electrical.ElectricalBus(
    name="connection_point",
    ports=connection_point_ports,
    commodity=Commodity.AC,
    phases=[Phase.A, Phase.N],
)

grid = electrical.ElectricalGrid(name="grid", ports=grid_ports, phases=[Phase.A, Phase.N], v_setpoint=(240, Units.V))

inverter = commodity_transformer.Inverter(
    name="inverter",
    ports=inverter_ports,
    phases=[Phase.A, Phase.N],
    ac_to_dc_efficiency=0.95,
    dc_to_ac_efficiency=0.95,
    p_ac_max=(5e3, Units.W),
    p_dc_max=(5000, Units.W),
)

solar = electrical.PV(
    name="solar",
    ports=solar_ports,
    phases=[Phase.A, Phase.N],
    p_max=(6600, Units.W),
    v_max=(17, Units.V),
    p_coeff=0.89,
    efficiency=0.17,
)

house = electrical.ElectricalLoad(
    name="my_home",
    ports=house_ports,
    phases=[Phase.A, Phase.N],
    s_nominal=(ComplexTuple(10e3, 10), Units.W),
)

battery = electrical.ElectricBattery(
    name="battery",
    ports=battery_ports,
    phases=[Phase.A, Phase.N],
    capacity=(400, Units.Ah),
    dod_limit=10,
    p_charge_max=(5000, Units.W),
    p_discharge_max=(5000, Units.W),
    charging_efficiency=0.9,
)

# Define connections between ports of assets
connection_point_grid_conn = electrical.ElectricalConnection(
    asset1=connection_point,
    asset2=grid,
    p1=connection_point.ports_name_dict["connection_point_to_grid_port"],
    p2=grid.ports_name_dict["grid_to_connection_point_port"],
)

connection_point_house_conn = electrical.ElectricalConnection(
    asset1=connection_point,
    asset2=house,
    p1=connection_point.ports_name_dict["connection_point_to_house_port"],
    p2=house.ports_name_dict["house_to_connection_point_port"],
)

connection_point_inverter_conn = electrical.ElectricalConnection(
    asset1=connection_point,
    asset2=inverter,
    p1=connection_point.ports_name_dict["connection_point_to_inverter_port"],
    p2=inverter.ports_name_dict["inverter_to_connection_point_port"],
)

inverter_solar_conn = electrical.ElectricalConnection(
    asset1=inverter,
    asset2=solar,
    p1=inverter.ports_name_dict["inverter_to_solar_port"],
    p2=solar.ports_name_dict["solar_to_inverter_port"],
)

inverter_battery_conn = electrical.ElectricalConnection(
    asset1=inverter,
    asset2=battery,
    p1=inverter.ports_name_dict["inverter_to_battery_port"],
    p2=battery.ports_name_dict["battery_to_inverter_port"],
)

connections = [
    connection_point_grid_conn,
    connection_point_house_conn,
    inverter_solar_conn,
    inverter_battery_conn,
    connection_point_inverter_conn,
]

# Create the network
btm_network = MESNetwork(nodes=[grid, connection_point, inverter, solar, house, battery], connections=connections)

# Create a graph object
btm_graph = graph.from_mes_network(btm_network)

# View the graph
graph.plot_graph(btm_graph, short_names=True)
