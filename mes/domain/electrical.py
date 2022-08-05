""" Definition of the base ElectricalDomain Object and Port. Library of the ElectricalDomain Assets
"""

from mes.domain.configuration import Commodity, PortFlow
from mes.domain.base import Port, Asset, Connection
from pydantic import Field, validator, schema, conlist

_allowed_commodities = [Commodity.AC, Commodity.DC]

class ElectricalPort(Port):
    """Base class for an Electrical Port object, requires a specific Commodity.
    Flow direction can optionally be set, but default Ports are bidirectional.
    """
    commodity: Commodity = Field(default = Commodity.AC, alias="commodity", description="Commodity for the Port")
    flow_direction: Optional[PortFlow] = Field(default=PortFlow.Both, alias="flow",
                                               description="Supported commodity flow direction")
    @validator(commodity)
    def commodity_type_is_allowed(cls, v):
        if v not in _allowed_commodities:
            raise ValueError(f'Allowed commodities for an ElectricalPort are '
                             f'{allowed_commodities}')
        return v



def _ac_port():
    return Port(commodity = Commodity.AC)
