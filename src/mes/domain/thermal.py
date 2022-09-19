import numpy as np
from typing import Optional, List, Dict
from mes.domain.configuration import Commodity, PortFlow
from src.mes.domain.base import Port, Asset
from pydantic import Field, conlist, validator, root_validator

## All defined Electrical Domain objects
__all__ = [
    "ThermalLine",
    "AbstractThermalSource",
    "AbstractThermalLoad",
    "NetFlowThermalObject",
    "NetFlowThermalSource",
    "NetFlowThermalLoad",
    "NetFlowThermalStorage",
    "NetFlowThermalGrid",
    "NetFlowThermalExchanger",
    "ExplicitFlowThermalSource",
    "ExplicitFlowThermalLoad",
    "ExplicitFlowThermalStorage",
    "ExplicitFlowThermalGrid",
    "ExplicitFlowThermalExchanger",
]

## Commodities allowed for Electrical Domain objects
_allowed_commodities = [Commodity.Thermal]

def _set_up_thermal_ports(values: dict = {}, number_of_ports: int = 1,
                          flow_direction: PortFlow = PortFlow.Both) -> Dict:
    """ Create a list of ThermalPorts for an Asset when not supplied by user.
    To be used with an Asset model root_validator.

    values: dictionary of a pydantic model attributes.
    number_of_ports: Number of Ports to create, default is one.
    flow_direction: Optional flow direction for the Ports.
    """
    commodity = values.get('commodity', Commodity.Thermal)
    if not values.get('ports', None):
        values['ports'] = [ThermalPort(commodity=commodity, flow_direction = flow_direction)
                           for i in range(number_of_ports)]
    return values

class ThermalPort(Port):
    """Thermal Port model"""

    commodity: Commodity = Field(default = Commodity.Thermal, description = 'Commodity of the Port')


class ThermalDomainObject(Asset):
    """Abstract class for electrical network objects.

    Energy (heat) should be considered the object of flow for thermal objects, not the medium
    mediating the flow. Cooling an object may align with the flow of the medium, but the flow of
    energy is of opposite sign to that.
    """

    commodity: Commodity = Field(default = Commodity.Thermal, description = 'Commodity of an asset')
    rating_temperature: Optional[float] = Field(
        description='Maximum rated temperature of asset (in K)'
    )
    rating_flow: Optional[float] = Field(
        description='Maximum rated power flow in and/or out of asset (in kW)'
    )
    specific_heat_capacity = Optional[float] = Field(
        description="The specific heat capacity in J/(kg.K)"
    )
    loss: Optional[float] = Field(description="Loss per unit area per unit time in W/(m^2.s)")


    @validator('commodity', allow_reuse = True)
    def _commodity_is_allowed(cls, v):
        if v and v not in _allowed_commodities:
            raise ValueError('Commodity is not allowed')
        return v


class Line(ThermalDomainObject):
    """Representation of a thermal line or pipe."""

    length: Optional[float] = Field(description = 'Line length in meters')

    @root_validator(pre=True, allow_reuse = True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. Line has 2 Ports."""
        return _set_up_thermal_ports(values, number_of_ports = 2, flow_direction = PortFlow.Both)


class Reservoir(ThermalDomainObject):
    """Representation of a thermal reservoir.

    Examples of reservoirs are buildings, storage devices and the environment."""
    surface_area: Optional[float] = Field(description = 'Line length in meters')

    @root_validator(pre=True, allow_reuse = True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. Line has 2 Ports."""
        return _set_up_thermal_ports(values, number_of_ports = 2, flow_direction = PortFlow.Both)


class EnvironmentReservoir(Reservoir):
    """An EnvironmentReservoir is a Reservoir wherein temperature is not altered by the addition
    or subtraction of thermal energy.

    The specific heat capacity of this object is np.inf.
    """
    @root_validator(pre=True, allow_reuse = True)
    def _set_rating_energy_to_inf(cls, values):
        """A GasGrid object has infinite capacity to give and receive gas.
        """
        values["specific_heat_capacity"] = np.inf
        values["loss"] = 0
        return values

class HeatExchanger(ThermalDomainObject):
    """Model of a thermal exchange (heat exchanger).

    Default ports are set manually as it has two Import and two Export ports.

    ----side1:p1--|~|--side2:p1-----
    ----side1:p2--|~|--side2:p2----
    """

    @root_validator(pre=True, allow_reuse = True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user.

        ThermalExchanger has two sides, with two Both ports on each side.
        """
        commodity = values.get('commodity', Commodity.Thermal)

        if not values.get('ports', None):
            values['ports'] = [
                ThermalPort(name="side1_p1", commodity=commodity, flow_direction=PortFlow.Both),
                ThermalPort(name="side1_p2", commodity=commodity, flow_direction=PortFlow.Both),
                ThermalPort(name="side2_p1", commodity=commodity, flow_direction=PortFlow.Both),
                ThermalPort(name="side2_p2", commodity=commodity, flow_direction=PortFlow.Both),
            ]
        return values


