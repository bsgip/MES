from typing import Callable, Dict, List, Tuple

from mes.domain.base import Asset
from mes.domain.configuration import Commodity, Units, VectorGroup
from mes.domain.custom_types import ComplexTuple
from mes.domain.electrical import ElectricalBus, ElectricalGrid, ElectricalLine, ElectricalLoad, PowerTransformer

from echo.echo_models import TellegenNode, Node, OptimisationGraph


mes_to_echo_object_map: Dict[Asset, Node] = {
    ElectricalBus: TellegenNode,
    ElectricalLoad: Node,
    ElectricalLine: TellegenNode,
    ElectricalGrid: Node,
    PowerTransformer: TellegenNode,
    # "inverter": ejson_inverter_to_mes_inverter,
    # "solar": ejson_solar_to_mes_PV,
    # "battery": ejson_battery_to_mes_electricbattery,
    # "ev_charger": ejson_ev_charger_to_mes_ev,
    # "smart_hot_water": ejson_smart_hot_water_to_mes_electricbattery,
}

def mes_electrical_bus_to_echo_tellegen(electrical_bus: ElectricalBus, echo_network: OptimisationGraph) -> None:
        # Create a telligen node to represent the node.
        echo_node = echo_models.TellegenNode(node_name=ElectricalBus.name)

        # Add nodes to echo model system. There's no connection on Node objects
        system.add_node_obj(echo_node)







mes_to_echo_object_function_map: Dict[Asset, Callable] = {
    ElectricalBus: mes_electrical_bus_to_echo_tellegen_node,
    ElectricalLoad: mes_electrical_load_to_echo_node,
    ElectricalLine: mes_electrical_line_to_echo_tellegen_node,
    ElectricalGrid: mes_electrical_grid_to_echo_node,
    PowerTransformer: mes_power_transformer_to_echo_tellegen_node,
    # "inverter": ejson_inverter_to_mes_inverter,
    # "solar": ejson_solar_to_mes_PV,
    # "battery": ejson_battery_to_mes_electricbattery,
    # "ev_charger": ejson_ev_charger_to_mes_ev,
    # "smart_hot_water": ejson_smart_hot_water_to_mes_electricbattery,
}
