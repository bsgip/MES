""" Manually build a model of a building connected to the electrical and gas grid that has an electrical load, and a
thermal heating and cooling demand serviced by a gas boiler and a chiller.

See documentation for more details about building MESNetworks.
"""

from mes.domain import commodity_transformer, electrical, gas, thermal
from mes.domain.base import Connection as BaseConnection
from mes.domain.configuration import Commodity, Phase, PortFlow, Units, VectorGroup
from mes.domain.custom_types import ComplexTuple
from mes.graph_utils import graph
from mes.network import MESNetwork

# Define the ports for each asset
electrical_grid_ports = [
    electrical.ElectricalPort(
        name="electrical_grid_to_tx_port",
        commodity=Commodity.AC,
        flow_direction=PortFlow.Both,
        phases=[Phase.A, Phase.B, Phase.C, Phase.N],
    ),
]

gas_grid_ports = [
    gas.GasPort(
        name="gas_grid_to_building_port",
        commodity=Commodity.Gas,
        flow_direction=PortFlow.Export,
    ),
]

tx_ports = [
    electrical.ElectricalPort(
        name="tx_to_electrical_grid_port",
        commodity=Commodity.AC,
        flow_direction=PortFlow.Both,
        phases=[Phase.A, Phase.B, Phase.C, Phase.N],
    ),
    electrical.ElectricalPort(
        name="tx_to_building_port",
        commodity=Commodity.AC,
        flow_direction=PortFlow.Both,
        phases=[Phase.A, Phase.B, Phase.C, Phase.N],
    ),
]

building_ports = [
    electrical.ElectricalPort(
        name="building_to_tx_port",
        commodity=Commodity.AC,
        flow_direction=PortFlow.Both,
        phases=[Phase.A, Phase.B, Phase.C, Phase.N],
    ),
    electrical.ElectricalPort(
        name="building_to_electrical_load_port",
        commodity=Commodity.AC,
        flow_direction=PortFlow.Export,
        phases=[Phase.A, Phase.B, Phase.C, Phase.N],
    ),
    electrical.ElectricalPort(
        name="building_to_chiller_port",
        commodity=Commodity.AC,
        flow_direction=PortFlow.Export,
        phases=[Phase.A, Phase.B, Phase.C, Phase.N],
    ),
    gas.GasPort(
        name="building_to_gas_grid_port",
        commodity=Commodity.Gas,
        flow_direction=PortFlow.Import,
    ),
    gas.GasPort(
        name="building_to_boiler_port",
        commodity=Commodity.Gas,
        flow_direction=PortFlow.Export,
    ),
]

electrical_load_ports = [
    electrical.ElectricalPort(
        name="electrical_load_to_building_port",
        commodity=Commodity.AC,
        flow_direction=PortFlow.Import,
        phases=[Phase.A, Phase.B, Phase.C, Phase.N],
    ),
]

chiller_ports = [
    electrical.ElectricalPort(
        name="chiller_to_building_port",
        commodity=Commodity.AC,
        flow_direction=PortFlow.Import,
        phases=[Phase.A, Phase.B, Phase.C, Phase.N],
    ),
    thermal.ThermalPort(
        name="chiller_to_thermal_load_port",
        commodity=Commodity.Thermal,
        flow_direction=PortFlow.Import,
    ),
]

boiler_ports = [
    gas.GasPort(
        name="boiler_to_building_port",
        commodity=Commodity.Gas,
        flow_direction=PortFlow.Import,
    ),
    thermal.ThermalPort(
        name="boiler_to_thermal_load_port",
        commodity=Commodity.Thermal,
        flow_direction=PortFlow.Export,
    ),
]

thermal_load_ports = [
    thermal.ThermalPort(
        name="thermal_load_to_chiller_port",
        commodity=Commodity.Thermal,
        flow_direction=PortFlow.Export,
    ),
    thermal.ThermalPort(
        name="thermal_load_to_boiler_port",
        commodity=Commodity.Thermal,
        flow_direction=PortFlow.Import,
    ),
]

# Define each asset
electrical_grid = electrical.ElectricalGrid(
    name="MV_grid", ports=electrical_grid_ports, phases=[Phase.A, Phase.B, Phase.C, Phase.N], v_setpoint=(11e3, Units.V)
)

gas_grid = gas.GasGrid(
    name="gas_mains",
    ports=gas_grid_ports,
    rating_pressure=(3e3, Units.Pa),
    rating_flow=(1, Units.M3pS),
)

tx = electrical.PowerTransformer(
    name="building_tx",
    ports=tx_ports,
    phases=[Phase.A, Phase.B, Phase.B, Phase.N],
    num_primary_windings=1,
    num_secondary_windings=0,
    vector_group=VectorGroup.DD6,
    is_auto=True,
)

building = commodity_transformer.MultiCommodityBus(
    name="BSGIP_HQ",
    ports=building_ports,
)

electrical_load = electrical.ElectricalLoad(
    name="BSGIP_HQ_misc_electrical_load",
    ports=electrical_load_ports,
    phases=[Phase.A, Phase.B, Phase.B, Phase.N],
    s_nominal=(ComplexTuple(10e3, 10), Units.W),
)

chiller = commodity_transformer.Chiller(
    name="BSGIP_HQ_chiller",
    ports=chiller_ports,
    phases=[Phase.A, Phase.B, Phase.B, Phase.N],
    coefficient_of_performance=4.6,
    min_input_power=(1e3, Units.W),
    max_input_power=(500e3, Units.W),
)

boiler = commodity_transformer.Boiler(
    name="BSGIP_HQ_boiler",
    ports=boiler_ports,
    coefficient_of_performance=4,
    min_input_power=(10e3, Units.W),
    max_input_power=(300e3, Units.W),
)

thermal_load = thermal.Reservoir(
    name="BSGIP_HQ_thermal_load",
    ports=thermal_load_ports,
    rating_temperature=(273 + 40, Units.K),
    rating_flow=(1e3, Units.W),
    specific_heat_capacity=(1e3, Units.JpKGK),
    loss_factor=(1, Units.WpM2S),
    surface_area=(1e3, Units.M2),
)

nodes = [
    electrical_grid,
    tx,
    gas_grid,
    building,
    electrical_load,
    chiller,
    boiler,
    thermal_load,
]

# Define connections between ports of assets
electrical_grid_tx_conn = electrical.ElectricalConnection(
    asset1=electrical_grid,
    asset2=tx,
    p1=electrical_grid.ports_name_dict["electrical_grid_to_tx_port"],
    p2=tx.ports_name_dict["tx_to_electrical_grid_port"],
)

tx_building_conn = electrical.ElectricalConnection(
    asset1=tx,
    asset2=building,
    p1=tx.ports_name_dict["tx_to_building_port"],
    p2=building.ports_name_dict["building_to_tx_port"],
)

building_electrical_load_conn = electrical.ElectricalConnection(
    asset1=building,
    asset2=electrical_load,
    p1=building.ports_name_dict["building_to_electrical_load_port"],
    p2=electrical_load.ports_name_dict["electrical_load_to_building_port"],
)

building_chiller_conn = electrical.ElectricalConnection(
    asset1=building,
    asset2=chiller,
    p1=building.ports_name_dict["building_to_chiller_port"],
    p2=chiller.ports_name_dict["chiller_to_building_port"],
)

gas_grid_building_conn = BaseConnection(
    asset1=gas_grid,
    asset2=building,
    p1=gas_grid.ports_name_dict["gas_grid_to_building_port"],
    p2=building.ports_name_dict["building_to_gas_grid_port"],
)

building_boiler_conn = BaseConnection(
    asset1=building,
    asset2=boiler,
    p1=building.ports_name_dict["building_to_boiler_port"],
    p2=boiler.ports_name_dict["boiler_to_building_port"],
)

boiler_thermal_load_conn = BaseConnection(
    asset1=boiler,
    asset2=thermal_load,
    p1=boiler.ports_name_dict["boiler_to_thermal_load_port"],
    p2=thermal_load.ports_name_dict["thermal_load_to_boiler_port"],
)

chiller_thermal_load_conn = BaseConnection(
    asset1=chiller,
    asset2=thermal_load,
    p1=chiller.ports_name_dict["chiller_to_thermal_load_port"],
    p2=thermal_load.ports_name_dict["thermal_load_to_chiller_port"],
)

connections = [
    electrical_grid_tx_conn,
    tx_building_conn,
    building_electrical_load_conn,
    building_chiller_conn,
    gas_grid_building_conn,
    building_boiler_conn,
    boiler_thermal_load_conn,
    chiller_thermal_load_conn,
]


# Create the network
building_network = MESNetwork(nodes=nodes, connections=connections)

# Create a graph object
building_graph = graph.from_mes_network(building_network)

# View the graph
graph.plot_graph(building_graph, defined_names=True)
