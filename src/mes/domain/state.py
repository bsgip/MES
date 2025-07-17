import enum
from typing import List, Optional

import pandas as pd
from pydantic import Field

from mes.domain.base import DomainObject
from mes.domain.configuration import Commodity, PortFlow
from mes.network import MESNetwork

@enum.unique
class StateCommodity(str, enum.Enum):
    """List of Commodities currently supported in the model."""

    State = "change_of_state"


class StateDomainObject(DomainObject):
    commodity: Commodity = Field(default=StateCommodity.State, description="Change of state between topologies.")


class StatePort(StateDomainObject):
    transform: Optional[pd.DataFrame]
    flow_direction: Optional[PortFlow] = Field(default=PortFlow.Both, description="Supported flow direction")

    class Config:
        arbitrary_types_allowed = True


class StateNode(StateDomainObject):
    """Node of a StateNetwork represents a MESNetwork"""

    ports: List[StatePort] = Field(default=[], description="List of StatePorts")
    network: Optional[MESNetwork]
    connectivity: Optional[pd.DataFrame]
    is_origin: bool = Field(default=False, description="Is this StateNode the origin StateNode?")

    class Config:
        arbitrary_types_allowed = True


class StateConnection(StateDomainObject):
    """Connection object holds information on how two MESNetwork states are connected."""

    asset1: StateNode = Field(description="First StateNode")
    asset2: StateNode = Field(description="Second StateNode")
    p1: StatePort = Field(description="Port on the first StateNode")
    p2: StatePort = Field(description="Port on the second StateNode")


