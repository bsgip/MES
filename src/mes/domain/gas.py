import numpy as np
from typing import Optional, List, Dict
from mes.domain.configuration import Commodity, PortFlow
from src.mes.domain.base import Port, Asset
from pydantic import Field, conlist, validator, root_validator

# All defined Gas Domain objects
# __all__ = [
#     "GasPort",
#     "GasSource",
#     "GasLoad" ,
#     "GasLine",
#     "GasStorage",
#     "GasGrid",
#     "GasConnector"
# ]

## Commodities allowed for Gas Domain objects
_allowed_commodities = [Commodity.Gas, Commodity.Hydrogen]


def _set_up_gas_ports(
    values: dict = {},
    number_of_ports: int = 1,
    flow_direction: PortFlow = PortFlow.Both,
) -> Dict:
    """Create a list of GasPorts for an Asset when not supplied by user.
    To be used with an Asset model root_validator.

    values: dictionary of a pydantic model attributes.
    number_of_ports: Number of Ports to create, default is one.
    flow_direction: Optional flow direction for the Ports.
    """
    commodity = values.get("commodity", Commodity.Gas)
    if not values.get("ports", None):
        values["ports"] = [
            GasPort(commodity=commodity, flow_direction=flow_direction)
            for i in range(number_of_ports)
        ]
    return values


class GasDomainObject(Asset):
    """Abstract class for gas network objects"""

    commodity: Commodity = Field(
        default=Commodity.Gas, description="Commodity of an asset"
    )
    rating_pressure: Optional[float] = Field(
        description="Maximum rated pressure of asset (in Pa)"
    )
    rating_flow: Optional[float] = Field(
        description="Maximum rated gas flow in and/or out of asset in cms (cubic meter per second)"
    )

    @validator("commodity", allow_reuse=True)
    def _commodity_is_allowed(cls, v):
        if v and v not in _allowed_commodities:
            raise ValueError("Commodity is not allowed")
        return v


class GasPort(Port):
    """Gas Port model"""

    commodity: Commodity = Field(
        default=Commodity.Gas, description="Commodity of the Port"
    )


class GasLine(GasDomainObject):
    """Representation of a gas line or pipe."""

    length: Optional[float] = Field(description="Line length in meters")

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. Gas line has 2 Ports."""
        return _set_up_gas_ports(
            values, number_of_ports=2, flow_direction=PortFlow.Both
        )


class GasLoad(GasDomainObject):
    """Model of a gas Load."""

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. GasLoad has 1 importing Port."""
        return _set_up_gas_ports(
            values, number_of_ports=1, flow_direction=PortFlow.Import
        )


class GasSource(GasDomainObject):
    """Model of a gas source."""

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. GasSource has 1 exporting Port."""
        return _set_up_gas_ports(
            values, number_of_ports=1, flow_direction=PortFlow.Export
        )


class GasStorage(GasDomainObject):
    """Model of a gas storage device/tank."""

    rating_energy: Optional[float] = Field(
        description="Maximum rated energy stored in the asset (in kWh)"
    )
    rating_volume: Optional[float] = Field(
        description="Maximum rated volume of asset (in m^3)"
    )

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

    rating_energy: Optional[float] = Field(
        description="Maximum rated energy stored in the asset (in kWh)"
    )
    rating_volume: Optional[float] = Field(
        description="Maximum rated volume of asset (in m^3)"
    )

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
        values["rating_energy"] = np.inf
        values["rating_volume"] = np.inf
        return values


class GasConnector(GasDomainObject):
    """Model of a lossless interconnection in the gas network."""

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user.
        By default has two Ports but maximum number of Ports and connections are not limited."""
        return _set_up_gas_ports(
            values, number_of_ports=2, flow_direction=PortFlow.Both
        )
