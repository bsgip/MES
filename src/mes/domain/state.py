from typing import Optional

from pydantic import Field, validator

from mes.domain.base import Connection, Node, Port
from mes.domain.configuration import Commodity, PortFlow
from mes.network import MESNetwork

_allowed_commodities = [Commodity.State]


def _set_up_state_ports(
    values: dict = {},
    number_of_ports: int = 1,
    flow_direction: PortFlow = PortFlow.Both,
    custom_ports: Optional[list] = None,
) -> dict:
    """Create a list of StatePorts for a StateNode when not supplied by user.
    To be used with an Node model root_validator.

    values: dictionary of a pydantic model attributes.
    number_of_ports: Number of Ports to create, default is one.
    flow_direction: Optional flow direction for the Ports.
    custom_ports: Custom List of Ports allowing greater flexibility for default port setup if required.
    """
    commodity = values.get("commodity", Commodity.State)
    if not values.get("ports", None):
        if custom_ports:
            values["ports"] = custom_ports
        else:
            values["ports"] = [
                StatePort(commodity=commodity, flow_direction=flow_direction)
                for i in range(number_of_ports)
            ]
    return values


class StatePort(Port):
    """Equivalent of a Port in a MESNetwork.

    StatePort inherits from Port. StatePort.transform holds the numpy array to transform the StateNode its
    associated with to the StateNode at the other end of the connection.
    """

    commodity: Commodity = Commodity.State
    transform: Optional[object]
    flow_direction: Optional[PortFlow] = Field(
        default=PortFlow.Both, description="Supported flow direction."
    )

    class Config:
        arbitrary_types_allowed = True

    @validator("commodity", allow_reuse=True)
    def _commodity_is_allowed(cls, v: Commodity) -> Commodity:
        if v and v not in _allowed_commodities:
            raise ValueError("Commodity is not allowed")
        return v


class StateNode(Node):
    """Node of a StateNetwork represents a MESNetwork"""

    ports: list[StatePort] = Field(default=[], description="List of StatePorts")
    network: Optional[MESNetwork] = Field(
        default=None, description="The MESNetwork that this StateNode represents."
    )
    connectivity: Optional[object] = Field(
        default=None, description="The adjacency matrix of this configuration state."
    )  # np.ndarray
    is_origin: bool = Field(
        default=False, description="Is this StateNode the origin StateNode?"
    )
    interventions: Optional[int] = Field(
        default=False, description="Number of interventions at this StateNode."
    )
    discarded_default_ports: Optional[list[StatePort]] = Field(
        description="Keeps default ports discarded from StateNetworkBuilder"
    )


class StateConnection(Connection):
    """Connection object holds information on how two MESNetwork states are connected."""

    commodity: Commodity = Commodity.State
    asset1: StateNode = Field(description="First StateNode")
    asset2: StateNode = Field(description="Second StateNode")
    p1: StatePort = Field(description="Port on the first StateNode")
    p2: StatePort = Field(description="Port on the second StateNode")
