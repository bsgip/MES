"""Definitions of base DomainObjects Asset, Port and Connection."""

import abc
from typing import Any, Dict, Optional, Union

import inflection
import shortuuid
from pydantic import BaseModel as PydanticBaseModel
from pydantic import Field, root_validator, validate_model, validator

from mes.domain.configuration import Commodity, PortFlow
from mes.domain.custom_types import LocationTuple
from mes.domain.partitioning import Partition

__all__ = ["Asset", "BaseModel", "Connection", "DomainObject", "Port", "validate"]


def validate(model: PydanticBaseModel) -> None:
    """Helper function to manually ask for validation on a pydantic object.

    This is really helpful for validating pydantic objects after instantiation and alteration.
    """
    *_, validation_error = validate_model(model.__class__, model.__dict__)
    if validation_error:
        raise validation_error


def _str_uid() -> str:
    """String UUID4 to use with default_factory"""
    return str(shortuuid.uuid())


class BaseModel(PydanticBaseModel):
    """Global config for Pydantic BaseModel."""

    class Config:
        allow_population_by_field_name = False
        extra = "ignore"  # 'allow' ## Allow new attributes to be added
        validate_assignment = True


class DomainObject(BaseModel, abc.ABC):
    """An abstract class for a Domain object."""

    uid: str = Field(
        default_factory=_str_uid,
        description="The globally unique id for the object instance",
    )
    name: Optional[str] = Field(default=None, description="Object name")

    @classmethod
    def object_type_id(cls) -> str:
        """Return object's class name all low case"""
        return inflection.underscore(cls.__name__)

    @validator("name", always=True)
    def _validate_name_not_none(cls, name: str, values: dict[str, Any]) -> str:
        """Assert that name is not None, else set it to a combination of class_name and uid"""
        return name or f"{cls.object_type_id()}_{str(values['uid'])}"

    def __hash__(self) -> int:
        """Return the hash of the object's uid"""
        return int.from_bytes(self.uid.encode(), "big")


class Port(DomainObject):
    """Base class for a Port object, requires a specific Commodity.
    Flow direction can optionally be set, but default Ports are bidirectional.
    """

    commodity: Commodity = Field(
        default=Commodity.NA, description="Commodity for the Port"
    )
    flow_direction: Optional[PortFlow] = Field(
        default=PortFlow.Both, description="Supported commodity flow direction"
    )
    partition: Optional[Partition] = Field(
        default=None, description="Partition to which the port belongs"
    )


class Node(DomainObject):
    """Parent class of an Asset in a MESNetwork, and a StateNode in a StateNetwork"""

    commodity: Union[Commodity, list[Commodity]] = Commodity.NA
    ports: list[Port] = Field(description="List of Asset Ports", min_items=1)
    max_number_of_ports: Optional[int] = Field(
        description="Maximum allowed number of Ports on a given Asset"
    )
    discarded_default_ports: Optional[list[Port]] = Field(
        description="Keeps default ports discarded from any NetworkBuilder"
    )
    tags: Optional[Dict] = Field(description="Useful tags or labels for the Node.")

    @property
    def ports_dict(self) -> dict[str, Port]:
        """Dictionary of Asset's ports with uid key."""
        return {p.uid: p for p in self.ports}

    @property
    def ports_name_dict(self) -> dict[str, Port]:
        """Dictionary of Asset's ports with name key."""
        return {p.name: p for p in self.ports if p.name is not None}

    @validator("max_number_of_ports")
    def _check_max_number_of_ports(
        cls, v: Optional[int], values: dict[str, Any]
    ) -> Optional[int]:
        if v and "ports" in values:
            if values["ports"] and len(values["ports"]) > v:
                raise ValueError("Maximum number of ports exceeded.")
        return v

    @validator("ports")
    def _check_ports_are_unique(cls, v: list[Port]) -> list[Port]:
        if v:
            port_uids = [p.uid for p in v]
            if not len(set(port_uids)) == len(port_uids):
                raise ValueError(f"Ports IDs are not unique {port_uids}.")
        return v


class Asset(Node):
    """Base class for an Asset object, each Asset requires at least one Port.
    Max number of ports can be specified.
    """

    in_service: Optional[bool] = Field(default=True, description="Is Asset in service")
    location: Optional[LocationTuple] = Field(
        description="Location of the Asset as x,y coordinates or lat,lon"
    )


class Connection(BaseModel):
    """Connection object holds information on how two assets are connected."""

    asset1: Asset = Field(description="First Asset")
    asset2: Asset = Field(description="Second Asset")
    p1: Port = Field(description="Port on the first Asset")
    p2: Port = Field(description="Port on the second Asset")
    # TODO: connection_info: dict (for extra information like phase permutations) instead of allowing extra attrs

    class Config:
        extra = "allow"

    @root_validator
    def _assets_are_unique(cls, values: dict) -> dict:
        """Assert that Assets are unique. Can not connect an Asset to itself"""
        if (
            "asset1" in values
            and "asset2" in values
            and values["asset1"].uid == values["asset2"].uid
        ):
            raise ValueError(
                f"Can only connect two distinct Assets, was given {values['asset1'].name} "
                f"and {values['asset2'].name}."
            )
        return values

    @root_validator
    def _ports_are_valid(cls, values: dict) -> dict:
        """Assert that ports belong on the assets we are trying to connect, and Ports are unique"""
        if values["p1"] not in values["asset1"].ports:
            raise ValueError(
                f"Port p1 {values['p1'].name} is not a valid Port of asset1 {values['asset1'].name}."
            )
        if values["p2"] not in values["asset2"].ports:
            raise ValueError(
                f"Port p2 {values['p2'].name} is not a valid Port of asset2 {values['asset2'].name}."
            )
        if values["p1"].uid == values["p2"]:
            raise ValueError(
                f"Connection ports must be distinct, was given p1 {values['p1'].name} and p2 {values['p2'].name}."
            )
        return values

    @root_validator
    def _port_commodity_match(cls, values: dict) -> dict:
        """Assert that commodities match on connection ports"""
        if values["p1"].commodity != values["p2"].commodity:
            raise ValueError(
                f"Can only connect Ports of the same commodity. Offending ports are {values['p1'].name} "
                f"and {values['p2'].name}."
            )
        return values

    @root_validator
    def _port_flows_match(cls, values: dict) -> dict:
        """Asset that flows in and out of ports should make sense. Can't connect two import ports.
        Can't connect two export ports."""
        if values["p1"].flow_direction == 1 and values["p2"].flow_direction == 1:
            raise ValueError(
                f"Cannot connect import Port to import Port. Offending ports are {values['p1'].name} "
                f"and {values['p2'].name}."
            )
        if values["p1"].flow_direction == 2 and values["p2"].flow_direction == 2:
            raise ValueError(
                f"Cannot connect export Port to export Port. Offending ports are {values['p1'].name} "
                f"and {values['p2'].name}."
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
        values["ports"] = [
            Port(commodity=commodity, flow_direction=flow_direction)
            for i in range(number_of_ports)
        ]
    return values
