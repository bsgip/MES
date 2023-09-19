from typing import Dict, Type, Union

from echo.echo_models import ElectricalDemand, ElectricalGeneration
from echo.echo_models import ElectricalPort as EchoElectricalPort
from echo.echo_models import Flows
from echo.echo_models import Inverter as EchoInverter
from echo.echo_models import Node, OptimisationGraph
from echo.echo_models import Port as EchoPort
from echo.echo_models import TellegenNode

from mes.domain.base import Asset, Connection
from mes.domain.base import Port as MESPort
from mes.domain.commodity_transformer import Inverter as MESInverter
from mes.domain.configuration import PortFlow
from mes.domain.electrical import PV, ElectricalBus, ElectricalGrid, ElectricalLine, ElectricalLoad
from mes.domain.electrical import ElectricalPort as MESElectricalPort
from mes.domain.electrical import PowerTransformer

mes_to_echo_object_map: Dict[Type[Asset], Type[Node]] = {
    ElectricalBus: TellegenNode,
    ElectricalLoad: Node,
    ElectricalLine: TellegenNode,
    ElectricalGrid: Node,
    PowerTransformer: TellegenNode,
    PV: Node,
    MESInverter: EchoInverter,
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


def mes_port_type_to_echo_type_map(mes_port: MESPort, mes_node: Asset) -> Type[EchoPort]:
    """Returns the echo port type that the mes port should map to

    Args:
        mes_port: The MES Port.
        mes_node: The MES Asset the mes_port is associated with.

    Returns:
        EchoPort type to be instantiated.
    """

    # If in the electrical domain:
    if isinstance(mes_port, MESElectricalPort):
        if isinstance(mes_node, Union[ElectricalBus, ElectricalLine, PowerTransformer, ElectricalGrid, MESInverter]):
            return EchoElectricalPort
        elif isinstance(mes_node, Union[ElectricalLoad]):
            return ElectricalDemand
        elif isinstance(mes_node, Union[PV]):
            return ElectricalGeneration
        else:
            raise NotImplementedError(
                f"The MES to echo asset port conversion of  {mes_node.name}:{type(mes_node)} and"
                f" port {mes_port.name}:{type(mes_port)} has not yet been implemented."
            )
    else:
        raise NotImplementedError(
            f"The MES to echo asset port conversion of  {mes_node.name}:{type(mes_node)} and "
            f"port {mes_port.name}:{type(mes_port)} has not yet been implemented."
        )


def mes_port_to_echo_port(mes_port: MESPort, mes_node: Asset) -> EchoPort:
    """Converts a MES Port object to an echo Port object.

    Args:
        mes_port: The MES Port object to be converted.
        mes_node: The MES node object that the mes_port is associated with.

    Returns:
        echo_port: The converted echo port object.

    """

    echo_port = mes_port_type_to_echo_type_map(mes_port, mes_node)(
        port_name=mes_port.name,
        uid=mes_port.uid,
        flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
    )

    return echo_port


def mes_node_to_echo_node(mes_node: Asset, echo_network: OptimisationGraph) -> None:
    """Converts a mes node to an echo node and adds it to the echo_network

    Args:
        mes_node: The MES node to convert to an echo node .
        echo_network: the Optimisation Graph to add the echo node to.

    Returns:
        None

    """
    # Create an echo node to represent the node
    echo_node = mes_to_echo_object_map[type(mes_node)](node_name=mes_node.name)

    # For each MES port on the MES node, get the equivalent echo port and add it to the echo node
    for mes_port in mes_node.ports:
        echo_port = mes_port_to_echo_port(mes_port=mes_port, mes_node=mes_node)
        echo_node.ports[echo_port.port_name] = echo_port

    # print(mes_node.dict(exclude_unset=False))
    # Add nodes to echo model system. There's no connection on Node objects
    echo_network.add_node_obj(echo_node)


def mes_connection_to_echo_connection(mes_connection: Connection, echo_network: OptimisationGraph) -> None:
    """Converts a MES connections to an echo edge object and adds it to the echo_network

    Args:
        mes_connection: The MES connection to be converted to an echo edge.
        echo_network: The OptimisationGraph to add the echo edge to.

    Returns:
        None

    """
    port_1_name = mes_connection.p1.name
    port_2_name = mes_connection.p2.name

    echo_port_1 = echo_network.node_obj[mes_connection.asset1.name].ports[port_1_name]
    echo_port_2 = echo_network.node_obj[mes_connection.asset2.name].ports[port_2_name]

    echo_network.connect_ports_and_create_edge(
        port1=echo_port_1, port2=echo_port_2, nodes=(mes_connection.asset1.name, mes_connection.asset2.name)
    )
