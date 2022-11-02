"""Definitions of base DomainObjects Asset, Port and Connection."""

import abc
import logging
import uuid
from typing import AbstractSet, Any, Dict, List, Mapping, Optional, Type, Union

import inflection
from pydantic import BaseModel as PydanticBaseModel
from pydantic import Field, conlist, root_validator, schema, validator

from mes.domain.configuration import Commodity, PortFlow
from mes.domain.custom_types import ComplexTuple, LocationTuple

logger = logging.getLogger(__name__)


def _str_uid() -> str:
    """String UUID4 to use with default_factory"""
    return str(uuid.uuid4())


class BaseModel(PydanticBaseModel):
    """Global config for Pydantic BaseModel."""

    class Config:
        allow_population_by_field_name = True
        extra = "ignore"  # 'allow' ## Allow new attributes to be added
        use_enum_values = "False"  # 'True'


class DomainObject(BaseModel, abc.ABC):
    """An abstract class for a Domain object."""

    uid: str = Field(
        default_factory=_str_uid,
        description="The globally unique id for the object instance",
    )
    name: Optional[str] = Field(description="Object name")

    class Config:
        """Needs this for being able to set a default name if no name given in
        _validate_name_not_None
        """

        validate_assignment = True

    @classmethod
    def object_type_id(cls):
        """Return object's class name all low case"""
        return inflection.underscore(cls.__name__)

    @validator("name", always=True)
    def _validate_name_not_None(cls, name, values):
        """Assert that name is not None, else set it to a combination of class_name and uid"""
        return name or f'{cls.object_type_id()}_{str(values["uid"])}'


class Port(DomainObject):
    """Base class for a Port object, requires a specific Commodity.
    Flow direction can optionally be set, but default Ports are bidirectional.
    """

    commodity: Commodity = Field(default=Commodity.NA, description="Commodity for the Port")
    flow_direction: Optional[PortFlow] = Field(default=PortFlow.Both, description="Supported commodity flow direction")


class Asset(DomainObject):
    """Base class for an Asset object, each Asset requires at least one Port.
    Max number of ports can be specified.
    """

    ports: conlist(Port, min_items=1) = Field(default=None, description="List of Asset Ports")
    max_number_of_ports: Optional[int] = Field(description="Maximum allowed number of Ports on a given Asset")
    in_service: Optional[bool] = Field(default=True, description="Is Asset in service")
    location: Optional[LocationTuple] = Field(description="Location of the Asset as x,y coordinates or lat,lon")

    @property
    def ports_dict(self):
        """Dictionary of Asset's ports with uid key."""
        return {p.uid: p for p in self.ports}

    @property
    def ports_name_dict(self):
        """Dictionary of Asset's ports with name key."""
        return {p.name: p for p in self.ports}

    def connect_to(self, to_asset: object, self_port: Port = None, to_port: Port = None):
        """Create a Connection between self and another Asset.

        Optionally define which ports to connect. Default connection is created between self's last Port
        and to_asset's first port.
        """
        if not self_port:
            self_port = self.ports[-1]
        if not to_port:
            to_port = to_asset.ports[0]
        return Connection(asset1=self, asset2=to_asset, p1=self_port, p2=to_port)

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user"""
        return _set_up_ports(values)

    @validator("max_number_of_ports")
    def _check_max_number_of_ports(cls, v, values):
        if v and "ports" in values:
            if values["ports"] and len(values["ports"]) > v:
                raise ValueError("Maximum number of ports exceeded.")
        return v


class Connection(BaseModel):
    """Connection object holding information on how two assets are connected."""

    asset1: Asset = Field(description="First Asset")
    asset2: Asset = Field(description="Second Asset")
    p1: Port = Field(description="Port on the first Asset")
    p2: Port = Field(description="Port on the second Asset")
    # TODO: what should connection_info hold?
    # connection_info: dict

    class Config:
        extra = "allow"

    @root_validator
    def _port_commodity_match(cls, values):
        """Assert that commodities match on connection ports"""
        if values["p1"].commodity != values["p2"].commodity:
            raise ValueError(
                f"Can only connect Ports of the same commodity. Offending ports are {values['p1'].name} and {values['p2'].name}."
            )
        return values

    @root_validator
    def _port_flows_match(cls, values):
        """Asset that flows in and out of ports should make sense. Cant connect two import ports.
        Can't connect two export ports."""
        if values["p1"].flow_direction == 1 and values["p2"].flow_direction == 1:
            raise ValueError(
                f"Cannot connect import Port to import Port. Offending ports are {values['p1'].name} and {values['p2'].name}."
            )
        if values["p1"].flow_direction == 2 and values["p2"].flow_direction == 2:
            raise ValueError(
                f"Cannot connect export Port to export Port. Offending ports are {values['p1'].name} and {values['p2'].name}."
            )
        return values


def _set_up_ports(
    values: dict = {},
    number_of_ports: int = 1,
    flow_direction: PortFlow = PortFlow.Both,
) -> Dict:
    """Create a list of Ports for an Asset when not supplied by user. To be used with an Asset model root_validator.

    values: dictionary of a pydantic model attributes.
    number_of_ports: Number of Ports to create, default is one.
    flow_direction: Optional flow direction for the Ports.
    """

    commodity = values.get("commodity", Commodity.NA)
    if not values.get("ports", None):
        values["ports"] = [Port(commodity=commodity, flow_direction=flow_direction) for i in range(number_of_ports)]
    return values
