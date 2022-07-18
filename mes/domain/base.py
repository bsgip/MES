""" Definition of the base classes for MES Asset, Port and Connection objects
"""

from typing import Any, Optional, List, Union, AbstractSet, Dict, Mapping, Type
import abc
import inflection
from pydantic import BaseModel as PydanticBaseModel, Field, validator, schema
from pydantic import conlist
import uuid
import logging
from .configuration import Commodity, PortFlow

logger = logging.getLogger(__name__)


class BaseModel(PydanticBaseModel):
    """ Global config for Pydantic BaseModel.
    """
    class Config:
        allow_population_by_field_name = True
        extra = 'ignore' # 'allow'
        use_enum_values = 'False' # 'True'


class DomainObject(BaseModel, abc.ABC):
    """An abstract class for a Domain object.
    """
    uid: str = Field(default_factory = uuid.uuid4, alias="uid",
                     description="The globally unique id for the object instance")
    name: Optional[str] = Field(description="Object name")
    @classmethod
    def object_type_id(cls):
        return inflection.underscore(cls.__name__)


class Port(DomainObject):
    """Base class for a Port object, requires a specific Commodity.
    Flow direction can optionally be set, but default Ports are bidirectional.
    """
    commodity: Commodity = Field(default = Commodity.NA, alias="commodity", description="Commodity for the Port")
    flow_direction: Optional[PortFlow] = Field(default=PortFlow.Both, alias="flow",
                                               description="Supported commodity flow direction")
    def _generate_name(self):
        """Autogenerate name from class name and instance uid if name is None"""
        if not self.name:
            self.name = f'{self.object_type_id()}_{self.uid}'



class Asset(DomainObject):
    """Base class for an Asset object, each Asset requires at least one Port.
    Max number of ports can be specified.
    """
    ports: conlist(Port, min_items=1)
    max_number_of_ports: Optional[int] = Field(alias="max_ports",
                                               description="Maximum allowed number of Ports on a given Asset")
    def _generate_name(self):
        """Autogenerate name from class name and instance uid if name is None"""
        if not self.name:
            self.name = f'{self.object_type_id()}_{self.uid}'

    def port_ids(self):
        return [p.uid for p in self.ports]

    def add_port(self, new_port: Port):
        """Add Port to the Asset, if maximum namber of Ports is not exceeded.
        """
        if self.max_number_of_ports and len(self.ports) == self.max_number_of_ports:
            print(f"Can't add new Port to the Asset. "
                  f"Maximum allowed number of ports [{self.max_number_of_ports}] is exceeded.")
        else:
            self.ports.append(new_port)

    def create_port(self, **data):
        """Create a new Port instance and add it to the Asset, if maximum namber of Ports is not exceeded."""
        try:
            port = Port(**data)
            self.add_port(port)
        except:
            print("Can't create a new Port from provided input data")




class Connection(BaseModel):
    class Config:
        extra = 'allow'