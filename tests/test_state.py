from jsonschema import ValidationError
from mes.network import MESNetwork
from distutils.command import build
import pytest

from pydantic.error_wrappers import ValidationError as PydanticValidationError

from mes.domain.configuration import Commodity, PortFlow
from mes.domain.state import StateConnection, StateNode, StatePort
from tests.networks.network_mes import build_btm_network


def test_state_node_defaults():
    state_node = StateNode()

    assert state_node.commodity == Commodity.State
    assert isinstance(state_node.name, str)
    assert isinstance(state_node.uid, str)
    assert len(state_node.ports) == 0
    assert not state_node.is_origin


def test_state_node_with_ports():
    state_port_1 = StatePort()
    state_port_2 = StatePort()
    state_node = StateNode(ports=[state_port_1, state_port_2], is_origin=True)

    assert state_node.commodity == Commodity.State
    assert isinstance(state_node.name, str)
    assert isinstance(state_node.uid, str)
    assert len(state_node.ports) == 2
    assert isinstance(state_node.ports[0], StatePort)
    assert isinstance(state_node.ports[1], StatePort)
    assert state_node.is_origin


def test_state_node_with_mes_network():
    mes_network: MESNetwork = build_btm_network()
    state_node = StateNode(network=mes_network)

    assert isinstance(state_node.network, MESNetwork)


def test_state_node_with_invalid_commodity_raises_error():

    with pytest.raises(expected_exception=PydanticValidationError):
        StateNode(commodity=Commodity.NA)

    with pytest.raises(expected_exception=PydanticValidationError):
        StateNode(commodity=Commodity.AC)


def test_state_port():
    state_port = StatePort()

    assert state_port.commodity == Commodity.State
    assert isinstance(state_port.name, str)
    assert isinstance(state_port.uid, str)
    assert state_port.flow_direction == PortFlow.Both


def test_state_port_with_invalid_commodity_raises_error():

    with pytest.raises(expected_exception=PydanticValidationError):
        StatePort(commodity=Commodity.NA)

    with pytest.raises(expected_exception=PydanticValidationError):
        StatePort(commodity=Commodity.AC)


def test_state_connection():
    state_port_1 = StatePort()
    state_port_2 = StatePort()

    state_node_1 = StateNode(ports=[state_port_1])
    state_node_2 = StateNode(ports=[state_port_2])

    state_connection = StateConnection(
        asset1=state_node_1,
        asset2=state_node_2,
        p1=state_port_1,
        p2=state_port_2,
    )

    assert state_connection.commodity == Commodity.State
    assert isinstance(state_connection.asset1, StateNode)
    assert isinstance(state_connection.asset2, StateNode)
    assert isinstance(state_connection.p1, StatePort)
    assert isinstance(state_connection.p2, StatePort)


def test_state_connection_with_invalid_commodity_raises_error():

    state_port_1 = StatePort()
    state_port_2 = StatePort()

    state_node_1 = StateNode(ports=[state_port_1])
    state_node_2 = StateNode(ports=[state_port_2])

    with pytest.raises(expected_exception=PydanticValidationError):
        StateConnection(
            asset1=state_node_1,
            asset2=state_node_2,
            p1=state_port_1,
            p2=state_port_2,
            commodity=Commodity.NA,
        )

    with pytest.raises(expected_exception=PydanticValidationError):
        StateConnection(
            asset1=state_node_1,
            asset2=state_node_2,
            p1=state_port_1,
            p2=state_port_2,
            commodity=Commodity.AC,
        )
