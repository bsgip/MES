""" Definition of the base HydroDomain Object and Port. Library of the HydroDomain Assets
"""

from typing import Dict, Literal, Optional

import numpy as np
from pydantic import Field, PositiveFloat, root_validator, validator

from mes.domain.base import Asset, Port
from mes.domain.configuration import Commodity, PortFlow, Units

# Commodities allowed for Gas Domain objects
_allowed_commodities = [Commodity.Water]


def _set_up_hydro_ports(values: dict = {}, number_of_ports: int = 1, flow_direction: PortFlow = PortFlow.Both) -> Dict:
    """Create a dictionary of GasPorts for an Asset when not supplied by user.
    To be used with an Asset model root_validator.

    values: dictionary of a pydantic model attributes.
    number_of_ports: Number of Ports to create, default is one.
    flow_direction: Optional flow direction for the Ports.
    """
    commodity = values.get("commodity", Commodity.Water)
    if not values.get("ports", None):
        values["ports"] = [HydroPort(commodity=commodity, flow_direction=flow_direction) for i in range(number_of_ports)]
    return values


class HydroDomainObject(Asset):
    """Abstract class for gas network objects"""

    commodity: Commodity = Field(default=Commodity.Water, description="Commodity of an asset")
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


class HydroPort(Port):
    """Gas Port model"""

    commodity: Commodity = Field(default=Commodity.Water, description="Commodity of the Port")


class HydroLine(HydroDomainObject):
    """Representation of a gas line or pipe."""

    length: Optional[tuple[PositiveFloat, Literal[Units.M]]] = Field(description="Line length in meters")

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user. Gas line has 2 Ports."""
        return _set_up_hydro_ports(values, number_of_ports=2, flow_direction=PortFlow.Both)


class HydroLoad(HydroDomainObject):
    """Model of a gas Load."""

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user. GasLoad has 1 importing Port."""
        return _set_up_hydro_ports(values, number_of_ports=1, flow_direction=PortFlow.Import)


class HydroSource(HydroDomainObject):
    """Model of a hydro source."""

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user. GasSource has 1 exporting Port."""
        return _set_up_hydro_ports(values, number_of_ports=1, flow_direction=PortFlow.Export)


class HydroReservoir(HydroDomainObject):
    """Representation of a hydro reservoir.

    Examples of reservoirs are lower and upper reservoirs in a pumped hydro system."""

    rating_volume: tuple[PositiveFloat, Literal[Units.M3]] = Field(description="Maximum rated storage volume in m3")
    surface_area: Optional[tuple[PositiveFloat, Literal[Units.M2]]] = Field(description="Surface area in m2")

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user. Reservoir has 2 Ports."""
        return _set_up_hydro_ports(values, number_of_ports=1, flow_direction=PortFlow.Both)


class EnvironmentalHydroReservoir(HydroDomainObject):
    """Model of a bulk hydro grid.

    The hydro grid has infinite volume and energy stored.
    """

    rating_volume: Optional[tuple[PositiveFloat, Units]] = Field(description="Maximum rated volume of asset (in m^3)")

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user. EnvironmentalHydroReservoir has 1 both Port."""
        commodity = values.get("commodity", Commodity.Water)
        if not values.get("ports", None):
            values["ports"] = [
                HydroPort(commodity=commodity, flow_direction=PortFlow.Both),
            ]
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _set_cop_to_inf(cls, values: dict) -> dict:
        """A EnvironmentalHydroReservoir object has infinite capacity to give and receive water."""
        values["rating_volume"] = (np.inf, Units.M3)
        return values
