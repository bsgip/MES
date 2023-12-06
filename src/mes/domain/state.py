from typing import List, Optional

import pandas as pd
from pydantic import Field

from mes.domain.base import BaseModel as PydanticBaseModel, DomainObject, Port
from mes.domain.configuration import Commodity
from mes.network import MESNetwork


class StateTransform(DomainObject):
    ...


class StatePort(DomainObject):
    transforms: Optional[List[StateTransform]]


class StateNode(DomainObject):
    """Node of a StateNetwork represents a MESNetwork"""
    ports: List[StatePort] = Field(default=[], description="List of StatePorts")
    network: Optional[MESNetwork]
    connectivity: Optional[pd.DataFrame]

    class Config:
        arbitrary_types_allowed = True


class StateConnection(DomainObject):
    """Connection object holds information on how two MESNetwork states are connected."""

    asset1: StateNode = Field(description="First StateNode")
    asset2: StateNode = Field(description="Second StateNode")
    p1: StatePort = Field(description="Port on the first StateNode")
    p2: StatePort = Field(description="Port on the second StateNode")
