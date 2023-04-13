""" Definition of the base GasDomain Object and Port. Library of the GasDomain Assets
"""

from typing import Dict, Optional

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
    rating_pressure: Optional[tuple[PositiveFloat, Units]] = Field(
        description="Maximum rated pressure of asset (in Pa)"
    )
    rating_flow: Optional[tuple[PositiveFloat, Units]] = Field(
        description="Maximum rated gas flow in and/or out of asset in cms (cubic meter per second)"
    )

    @validator("rating_pressure", allow_reuse=True)
    def _rating_pressure_units_is_v(cls, v):
        if v and v[1] != Units.Pa:
            raise ValueError("rating_pressure units is not Pa (Units.Pa)")
        return v

    @validator("rating_flow", allow_reuse=True)
    def _rating_pressure_units_is_v(cls, v):
        if v and v[1] != Units.M3pS:
            raise ValueError("rating_pressure units is not meters cubed per second, M3/s (Units.M3pS)")
        return v

    @validator("commodity", allow_reuse=True)
    def _commodity_is_allowed(cls, v):
        if v and v not in _allowed_commodities:
            raise ValueError("Commodity is not allowed")
        return v


class GasPort(Port):
    """Gas Port model"""

    commodity: Commodity = Field(default=Commodity.Gas, description="Commodity of the Port")


class GasLine(GasDomainObject):
    """Representation of a gas line or pipe."""

    length: Optional[tuple[PositiveFloat, Units]] = Field(description="Line length in meters")

    @validator("length", allow_reuse=True)
    def _length_units_is_m(cls, v):
        if v and v[1] != Units.M:
            raise ValueError("length units is not meters (Units.M)")
        return v

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. Gas line has 2 Ports."""
        return _set_up_gas_ports(values, number_of_ports=2, flow_direction=PortFlow.Both)


class GasLoad(GasDomainObject):
    """Model of a gas Load."""

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. GasLoad has 1 importing Port."""
        return _set_up_gas_ports(values, number_of_ports=1, flow_direction=PortFlow.Import)


class GasSource(GasDomainObject):
    """Model of a gas source."""

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. GasSource has 1 exporting Port."""
        return _set_up_gas_ports(values, number_of_ports=1, flow_direction=PortFlow.Export)


class GasStorage(GasDomainObject):
    """Model of a gas storage device/tank."""

    rating_energy: Optional[tuple[PositiveFloat, Units]] = Field(
        description="Maximum rated energy stored in the asset (in Wh)"
    )
    rating_volume: Optional[tuple[PositiveFloat, Units]] = Field(description="Maximum rated volume of asset (in m^3)")

    @validator("rating_energy", allow_reuse=True)
    def _rating_energy_units_is_wh_or_j(cls, v):
        if v and v[1] not in [Units.Wh, Units.J]:
            raise ValueError("rating_energy units is not Wh (Units.Wh) or J (Units.J).")
        return v

    @validator("rating_volume", allow_reuse=True)
    def _rating_volume_units_is_v(cls, v):
        if v and v[1] != Units.M3:
            raise ValueError("rating_volume units is not meters cubed, M3 (Units.M3)")
        return v

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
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
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. GasStorage has 1 importing Port and 1
        exporting Port."""
        commodity = values.get("commodity", Commodity.Gas)
        if not values.get("ports", None):
            values["ports"] = [
                GasPort(commodity=commodity, flow_direction=PortFlow.Import),
                GasPort(commodity=commodity, flow_direction=PortFlow.Export),
            ]
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _set_cop_to_inf(cls, values):
        """A GasGrid object has infinite capacity to give and receive gas."""
        values["rating_energy"] = (np.inf, Units.J)
        values["rating_volume"] = (np.inf, Units.M3)
        return values


class GasConnector(GasDomainObject):
    """Model of a lossless interconnection in the gas network."""

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user.
        By default has two Ports but maximum number of Ports and connections are not limited."""
        return _set_up_gas_ports(values, number_of_ports=2, flow_direction=PortFlow.Both)
