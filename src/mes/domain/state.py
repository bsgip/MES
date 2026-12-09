from typing import Optional

from pydantic import Field, validator

from mes.domain.base import Connection, Node, Port
from mes.domain.configuration import Commodity, PortFlow
from mes.network import MESNetwork

_allowed_commodities = [Commodity.State]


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

    commodity: Commodity = Commodity.State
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

    @validator("commodity", allow_reuse=True)
    def _commodity_is_allowed(cls, v: Commodity) -> Commodity:
        if v and v not in _allowed_commodities:
            raise ValueError("Commodity is not allowed")
        return v


class StateConnection(Connection):
    """Connection object holds information on how two MESNetwork states are connected."""

    commodity: Commodity = Commodity.State
    asset1: StateNode = Field(description="First StateNode")
    asset2: StateNode = Field(description="Second StateNode")
    p1: StatePort = Field(description="Port on the first StateNode")
    p2: StatePort = Field(description="Port on the second StateNode")

    @validator("commodity", allow_reuse=True)
    def _commodity_is_allowed(cls, v: Commodity) -> Commodity:
        if v and v not in _allowed_commodities:
            raise ValueError("Commodity is not allowed")
        return v
