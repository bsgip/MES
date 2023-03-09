"""Build a basic behind the meter network including a load, inverter, solar and battery.

Inverter ports must be defined explicitly, but all other assets only have one port, so do not need
explicitly ports.
"""

from mes import network
from mes.domain import commodity_transformer, electrical
from mes.domain.configuration import Commodity, PortFlow

inverter_ports = [
    electrical.ElectricalPort(
        name="inverter_to_grid_port",
        commodity=Commodity.AC,
        flow_direction=PortFlow.Both,
    ),
    electrical.ElectricalPort(
        name="inverter_to_house_port",
        commodity=Commodity.AC,
        flow_direction=PortFlow.Export,
    ),
    electrical.ElectricalPort(
        name="inverter_to_solar_port",
        commodity=Commodity.DC,
        flow_direction=PortFlow.Import,
    ),
    electrical.ElectricalPort(
        name="inverter_to_battery_port",
        commodity=Commodity.DC,
        flow_direction=PortFlow.Both,
    ),
]

grid = electrical.ElectricalGrid()
inverter = commodity_transformer.Inverter(ports=inverter_ports)
solar = electrical.PV()
house = electrical.ElectricalLoad()
battery = electrical.ElectricBattery()

inverter_grid_conn = inverter.connect_to(grid, self_port=inverter.ports_name_dict["inverter_to_grid_port"])
inverter_solar_conn = inverter.connect_to(solar, self_port=inverter.ports_name_dict["inverter_to_solar_port"])
inverter_house_conn = inverter.connect_to(house, self_port=inverter.ports_name_dict["inverter_to_house_port"])
inverter_battery_conn = inverter.connect_to(battery, self_port=inverter.ports_name_dict["inverter_to_battery_port"])

btm_network = network.MESNetwork(
    nodes=[grid, inverter, solar, house, battery],
    connections=[
        inverter_grid_conn,
        inverter_solar_conn,
        inverter_house_conn,
        inverter_battery_conn,
    ],
)

btm_network.plot_graph(short_names=True)
