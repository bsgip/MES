from typing import Any, Optional, List, Union, AbstractSet, Dict, Mapping, Type
import abc
import inflection
from pydantic import BaseModel as PydanticBaseModel, Field, validator, schema, conlist
import uuid
import logging
from configuration import Commodity, PortFlow

logger = logging.getLogger(__name__)


class BaseModel(PydanticBaseModel):
    """ Global config for Pydantic BaseModel.
    """
    class Config:
        allow_population_by_field_name = True
        extra = 'ignore' # 'allow' ## Allow new attributes to be added
        use_enum_values = 'False' # 'True'


class DomainObject(BaseModel, abc.ABC):
    """An abstract class for a Domain object.
    """
    uid: str = Field(default_factory=uuid.uuid4, alias="uid",
                     description="The globally unique id for the object instance")
    name: Optional[str] = Field(description="Object name")
    @classmethod
    def object_type_id(cls):
        return inflection.underscore(cls.__name__)


class Port(DomainObject):
    """Base class for a Port object, requires a specific Commodity.
    Flow direction can optionally be set, but default Ports are bidirectional.
    """
    commodity: Commodity = Field(default=Commodity.NA, alias="commodity", description="Commodity for the Port")
    flow_direction: Optional[PortFlow] = Field(default=PortFlow.Both, alias="flow",
                                               description="Supported commodity flow direction")


class Asset(DomainObject):
    """Base class for an Asset object, each Asset requires at least one Port.
    Max number of ports can be specified.
    """
    ports: conlist(Port, min_items=1) = Field(default_factory=_default_port_list)
    max_number_of_ports: Optional[int] = Field(alias="max_ports",
                                               description="Maximum allowed number of Ports on a given Asset")
    def ports_dict(self):
        """Dictionary of Asset's ports.
        """
        return {p.uid: p for p in self.ports}

    def connect_to(self, to_asset: Asset, self_port: Port = None, to_port: Port = None):
        """Create a Connection between self and another Asset.

        Optionally define which ports to connect. Default connection is created between self's last Port
        and to_asset's first port.
        """
        if not self_port:
            self_port = self.ports[-1]
        if not to_port:
            to_port = self.ports[0]
        return Connection(self, to_asset, self_port, to_port)


class Connection(BaseModel):
    """Connection object holding information on how two assets are connected.
    """
    asset1: Asset
    asset2: Asset
    p1: Port
    p2: Port
    connection_info: dict
    # class Config:
    #     extra = 'allow'
    @validator
    def _port_commodity_match(self):
        return p1.commodity == p2.commodity


## util functions to use for default_factory
def _default_port_list():
    """ Return a list with one default Port item"""
    return [Port()]