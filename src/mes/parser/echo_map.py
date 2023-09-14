from typing import Callable, Dict, List, Tuple

from mes.domain.base import Asset, Connection, Port as MESPort
from mes.domain.configuration import Commodity, PortFlow, Units, VectorGroup
from mes.domain.custom_types import ComplexTuple
from mes.domain.electrical import (
    ElectricalBus,
    ElectricalGrid,
    ElectricalLine,
    ElectricalLoad,
    PowerTransformer,
    ElectricalPort as MESElectricalPort,
)

from echo.echo_models import (
    TellegenNode,
    Node,
    OptimisationGraph,
    Flows,
    Port as EchoPort,
    ElectricalPort as EchoElectricalPort,
    FixedElectricalPort as EchoFixedElectricalPort,
    ElectricalDemand,
)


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

def mes_port_flow_to_echo_flows_map(mes_port_flow: PortFlow) -> Flows:
    """Returns the echo Flows enum from mes PortFlow enum.

    Args:
        mes_port_flow: The MES PortFlow enum

    Returns:
        echo Flows enum
    """
    if mes_port_flow == PortFlow.Import:
        return Flows.Import

    if mes_port_flow == PortFlow.Export:
        return Flows.Export

    if mes_port_flow == PortFlow.Both:
        return Flows.Both


def mes_port_type_to_echo_type_map(mes_port: MESPort, mes_node: Asset) -> EchoPort:
    """Returns the echo port type that the mes port should map to

    Args:
        mes_port: The MES Port
        mes_node: The MES Asset the mes_port is associated with.

    Returns:
        EchoPort
    """
    # If in the electrical domain:
    if type(mes_port) == MESElectricalPort:
        if type(mes_node) in [ElectricalBus, ElectricalLine, PowerTransformer, ElectricalGrid]:
            return EchoElectricalPort
        elif type(mes_node) in [ElectricalLoad]:
            return ElectricalDemand
        else:
            raise NotImplementedError(f"The MES to echo asset port conversion of  {mes_node.name}:{type(mes_node)} and"
                                       f" port {mes_port.name}:{type(mes_port)} has not yet been implemented.")
    else:
        raise NotImplementedError(f"The MES to echo asset port conversion of  {mes_node.name}:{type(mes_node)} and "
                                   f"port {mes_port.name}:{type(mes_port)} has not yet been implemented.")

def mes_port_to_echo_port(mes_port: MESPort, mes_node: Asset) -> EchoPort:
    """Converts a MES Port object to an echo Port object.

    Args:
        mes_port: The MES Port object to be converted

    Returns:
        echo_port: The converted echo port object
    """

    echo_port = mes_port_type_to_echo_type_map(mes_port, mes_node)(
        port_name = mes_port.name,
        uid = mes_port.uid,
        flows = mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
    )

    return echo_port


def mes_node_to_echo_node(mes_node: Asset, echo_network: OptimisationGraph) -> None:

        # Create an echo node to represent the node
        echo_node = mes_to_echo_object_map[type(mes_node)](node_name=mes_node.name)

        # For each MES port on the MES node, get the equivalent echo port and add it to the echo node
        for mes_port in mes_node.ports:
            echo_port = mes_port_to_echo_port(mes_port=mes_port, mes_node=mes_node)
            echo_node.ports[echo_port.port_name] = echo_port

        # Add nodes to echo model system. There's no connection on Node objects
        echo_network.add_node_obj(echo_node)



def mes_connection_to_echo_connection(mes_connection: Connection, echo_network: OptimisationGraph) -> None:

    port_1_name = mes_connection.p1.name
    port_2_name = mes_connection.p2.name

    echo_port_1 = echo_network.node_obj[mes_connection.asset1.name].ports[port_1_name]
    echo_port_2 = echo_network.node_obj[mes_connection.asset2.name].ports[port_2_name]

    echo_network.connect_ports_and_create_edge(
        port1=echo_port_1,
        port2=echo_port_2,
    )