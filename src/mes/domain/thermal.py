""" Definition of the base ThermalDomain Object and Port. Library of the ThermalDomain Assets.

Energy (heat) is considered the object of flow for thermal objects, not the medium mediating the flow.
Cooling 'supply' to an object may align with the flow of the medium (e.g. cold water),
but the flow of energy is of opposite sign to that (for object to be cool thermal energy must with withdrawn).
"""

from typing import Dict, Optional

import numpy as np
from pydantic import Field, root_validator, validator

from mes.domain.configuration import Commodity, PortFlow
from src.mes.domain.base import Asset, Port

# Commodities allowed for Thermal Domain objects
_allowed_commodities = [Commodity.Thermal, Commodity.Water]


def _set_up_thermal_ports(
    values: dict = {},
    number_of_ports: int = 1,
    flow_direction: PortFlow = PortFlow.Both,
) -> Dict:
    """Create a list of ThermalPorts for an Asset when not supplied by user.
    To be used with an Asset model root_validator.

    values: dictionary of a pydantic model attributes.
    number_of_ports: Number of Ports to create, default is one.
    flow_direction: Optional flow direction for the Ports.
    """
    commodity = values.get("commodity", Commodity.Thermal)
    if not values.get("ports", None):
        values["ports"] = [
            ThermalPort(commodity=commodity, flow_direction=flow_direction) for i in range(number_of_ports)
        ]
    return values


class ThermalPort(Port):
    """Thermal Port model"""

    commodity: Commodity = Field(default=Commodity.Thermal, description="Commodity of the Port")


class ThermalDomainObject(Asset):
    """Abstract class for thermal domain objects.

    Energy (heat) is considered the object of flow for thermal objects, not the medium
    mediating the flow. Cooling 'supply' to an object may align with the flow of the medium (e.g. cold water),
    but the flow of energy is of opposite sign to that (for object to be cool thermal energy must with withdrawn).
    """

    commodity: Commodity = Field(default=Commodity.Thermal, description="Commodity of an asset")
    rating_temperature: Optional[float] = Field(description="Maximum rated temperature of asset (in K)")
    rating_flow: Optional[float] = Field(description="Maximum rated power flow in and/or out of asset (in kW)")

    specific_heat_capacity: Optional[float] = Field(
        description="The specific heat capacity of the material in J/(kg.K)"
    )
    loss_factor: Optional[float] = Field(description="Power dissipation per unit area per unit time in W/(m^2.s)")

    @validator("commodity", allow_reuse=True)
    def _commodity_is_allowed(cls, v):
        if v and v not in _allowed_commodities:
            raise ValueError("Commodity is not allowed")
        return v


class ThermalLine(ThermalDomainObject):
    """Representation of a thermal line or pipe."""

    length: Optional[float] = Field(description="Line length in meters")
    loss_per_unit_length: Optional[float] = Field(
        description="Thermal energy loss in kW per unit length on thermal line"
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. Line has 2 Ports."""
        return _set_up_thermal_ports(values, number_of_ports=2, flow_direction=PortFlow.Both)


class Reservoir(ThermalDomainObject):
    """Representation of a thermal reservoir.

    Examples of reservoirs are buildings, storage devices and the environment."""

    surface_area: Optional[float] = Field(description="Surface area in m2")

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. Line has 2 Ports."""
        return _set_up_thermal_ports(values, number_of_ports=2, flow_direction=PortFlow.Both)


class EnvironmentReservoir(ThermalDomainObject):
    """An EnvironmentReservoir is a Reservoir wherein temperature is not altered by the addition
    or subtraction of thermal energy.

    The specific heat capacity of this object is np.inf.
    """

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. Line has 2 Ports."""
        return _set_up_thermal_ports(values, number_of_ports=2, flow_direction=PortFlow.Both)

    @root_validator(pre=True, allow_reuse=True)
    def _set_specific_heat_capacity_to_inf(cls, values):
        """A GasGrid object has infinite capacity to give and receive gas."""
        values["specific_heat_capacity"] = np.inf
        values["loss_factor"] = 0
        return values


class HeatExchanger(ThermalDomainObject):
    """Model of a heat exchanger."""

    heat_transfer_coefficient: Optional[float] = Field(
        description="How well heat is conducted through over a resistant asset. " "Units are W/(m^2.K)."
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. HeatExchanger has 4 Both Ports."""
        return _set_up_thermal_ports(values, number_of_ports=4, flow_direction=PortFlow.Both)


class MagicResistiveHeater(ThermalDomainObject):
    """An unrealistic, single commodity resistive heater.

    A resistive heater should be a commodity transformer object, but this object is here for testing
    and validation purposes when operating in only the thermal commodity domain. Eg. there is no
    power/gas supply (heat is created by magic).

    Physically, a MagicResistiveHeater represents a system that is able to heat without doing any
    work, ie. the coefficient of performance is np.inf.

    WARNING: To be used for testing and validation purposes only.
    """

    coefficient_of_performance: Optional[float] = Field(
        description="Useful heating or cooling provided to work (energy) required ratio." "Unitless."
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user to 1 Output Port"""
        return _set_up_thermal_ports(values, number_of_ports=1, flow_direction=PortFlow.Export)

    @root_validator(pre=True, allow_reuse=True)
    def _set_cop_to_inf(cls, values):
        """A MagicResistiveHeater object has an infinite coeffecient of performance. ie. It can
        create heat for zero work.
        """
        values["coefficient_of_performance"] = np.inf
        return values


class MagicHeatPump(ThermalDomainObject):
    """An unrealistic, single commodity heat pump.

    A heat pump should be a commodity transformer object, but this object is here for testing
    and validation purposes when operating in only the thermal commodity domain. Eg. there is no
    power/gas supply (heat is created by magic).

    Physically, a MagicHeatPump represents a system that is able to cool or heat without doing any
    work, ie. the coefficient of performance is np.inf.

    WARNING: To be used for testing and validation purposes only.
    """

    coefficient_of_performance: Optional[float] = Field(
        description="Useful heating or cooling provided to work (energy) required ratio." "Unitless."
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user to 4 Both Ports."""
        return _set_up_thermal_ports(values, number_of_ports=4, flow_direction=PortFlow.Both)

    @root_validator(pre=True, allow_reuse=True)
    def _set_cop_to_inf(cls, values):
        """A MagicResistiveHeater object has an infinite coeffecient of performance. ie. It can
        create and move heat for zero work.
        """
        values["coefficient_of_performance"] = np.inf
        return values
