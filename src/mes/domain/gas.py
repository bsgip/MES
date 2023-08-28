""" Definition of the base GasDomain Object and Port. Library of the GasDomain Assets
"""

from typing import Dict, Literal, Optional

import numpy as np
from pydantic import Field, PositiveFloat, root_validator, validator

from mes.domain.base import Asset, Port
from mes.domain.configuration import Commodity, PortFlow, Units

# Commodities allowed for Gas Domain objects
_allowed_commodities = [Commodity.Gas, Commodity.Hydrogen, Commodity.Carbon]


def _set_up_gas_ports(values: dict = {}, number_of_ports: int = 1, flow_direction: PortFlow = PortFlow.Both) -> Dict:
    """Create a dictionary of GasPorts for an Asset when not supplied by user.
    To be used with an Asset model root_validator.

    values: dictionary of a pydantic model attributes.
    number_of_ports: Number of Ports to create, default is one.
    flow_direction: Optional flow direction for the Ports.
    """
    commodity = values.get("commodity", Commodity.Gas)
    if not values.get("ports", None):
        values["ports"] = [GasPort(commodity=commodity, flow_direction=flow_direction) for i in range(number_of_ports)]
    return values


class GasDomainObject(Asset):
    """Abstract class for gas network objects"""

    commodity: Commodity = Field(default=Commodity.Gas, description="Commodity of an asset")
    rating_pressure: Optional[tuple[PositiveFloat, Literal[Units.Pa]]] = Field(
        description="Maximum rated pressure of asset (in Pa)"
    )
    rating_flow: Optional[tuple[PositiveFloat, Literal[Units.M3pS]]] = Field(
        description="Maximum rated gas flow in and/or out of asset in m3/s (meters cubed per second)"
    )

    @validator("commodity", allow_reuse=True)
    def _commodity_is_allowed(cls, v: Commodity) -> Commodity:
        if v and v not in _allowed_commodities:
            raise ValueError("Commodity is not allowed")
        return v


class GasPort(Port):
    """Gas Port model"""

    commodity: Commodity = Field(default=Commodity.Gas, description="Commodity of the Port")


class GasLine(GasDomainObject):
    """Representation of a gas line or pipe."""

    length: Optional[tuple[PositiveFloat, Literal[Units.M]]] = Field(description="Line length in meters")

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user. Gas line has 2 Ports."""
        return _set_up_gas_ports(values, number_of_ports=2, flow_direction=PortFlow.Both)


class GasLoad(GasDomainObject):
    """Model of a gas Load."""

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user. GasLoad has 1 importing Port."""
        return _set_up_gas_ports(values, number_of_ports=1, flow_direction=PortFlow.Import)


class GasSource(GasDomainObject):
    """Model of a gas source."""

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user. GasSource has 1 exporting Port."""
        return _set_up_gas_ports(values, number_of_ports=1, flow_direction=PortFlow.Export)


class GasStorage(GasDomainObject):
    """Model of a gas storage device/tank."""

    rating_energy: Optional[tuple[PositiveFloat, Literal[Units.J]]] = Field(
        description="Maximum rated energy stored in the asset (in J)"
    )
    rating_volume: Optional[tuple[PositiveFloat, Literal[Units.M3]]] = Field(
        description="Maximum rated volume of asset (in m^3)"
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user. GasStorage has 1 importing Port and 1
        exporting Port."""
        commodity = values.get("commodity", Commodity.Gas)
        if not values.get("ports", None):
            values["ports"] = [
                GasPort(commodity=commodity, flow_direction=PortFlow.Import),
                GasPort(commodity=commodity, flow_direction=PortFlow.Export),
            ]
        return values


class GasGrid(GasDomainObject):
    """Model of a bulk gas grid.

    The gas grid has infinite volume and energy stored.
    """

    rating_energy: Optional[tuple[PositiveFloat, Units]] = Field(
        description="Maximum rated energy stored in the asset (in Wh or J)"
    )
    rating_volume: Optional[tuple[PositiveFloat, Units]] = Field(description="Maximum rated volume of asset (in m^3)")

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user. GasGrid 1 both Port."""
        commodity = values.get("commodity", Commodity.Gas)
        if not values.get("ports", None):
            values["ports"] = [
                GasPort(commodity=commodity, flow_direction=PortFlow.Both),
            ]
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _set_cop_to_inf(cls, values: dict) -> dict:
        """A GasGrid object has infinite capacity to give and receive gas."""
        values["rating_energy"] = (np.inf, Units.J)
        values["rating_volume"] = (np.inf, Units.M3)
        return values


class GasConnector(GasDomainObject):
    """Model of a lossless interconnection in the gas network."""

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user.
        By default has two Ports but maximum number of Ports and connections are not limited."""
        return _set_up_gas_ports(values, number_of_ports=2, flow_direction=PortFlow.Both)
