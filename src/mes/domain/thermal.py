""" Definition of the base ThermalDomain Object and Port. Library of the ThermalDomain Assets.

Energy (heat) is considered the object of flow for thermal objects, not the medium mediating the flow.
Cooling 'supply' to an object may align with the flow of the medium (e.g. cold water),
but the flow of energy is of opposite sign to that (for object to be cool thermal energy must with withdrawn).
"""

from typing import Dict, Optional

import numpy as np
from pydantic import Field, PositiveFloat, root_validator, validator

from mes.domain.base import Asset, Port
from mes.domain.configuration import Commodity, PortFlow, Units

# Commodities allowed for Thermal Domain objects
_allowed_commodities = [Commodity.Thermal, Commodity.Water]


def _set_up_thermal_ports(
    values: dict = {}, number_of_ports: int = 1, flow_direction: PortFlow = PortFlow.Both
) -> Dict:
    """Create a dictionary of ThermalPorts for an Asset when not supplied by user.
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
    rating_temperature: Optional[tuple[PositiveFloat, Units]] = Field(
        description="Maximum rated temperature of asset (in K)"
    )
    rating_flow: Optional[tuple[PositiveFloat, Units]] = Field(
        description="Maximum rated power flow in and/or out of asset (in W)"
    )

    specific_heat_capacity: Optional[tuple[float, Units]] = Field(
        description="The specific heat capacity of the material in J/(kg.K)"
    )
    loss_factor: Optional[tuple[float, Units]] = Field(
        description="Power dissipation per unit area per unit time in W/(m^2.s)"
    )

    @validator("rating_temperature", allow_reuse=True)
    def _rating_temperature_units_is_k(cls, v):
        if v and v[1] != Units.K:
            raise ValueError("rating_temperature units is not K (Units.K)")
        return v

    @validator("rating_flow", allow_reuse=True)
    def _rating_flow_units_is_w(cls, v):
        if v and v[1] != Units.W:
            raise ValueError("rating_flow units is not W (Units.W)")
        return v

    @validator("specific_heat_capacity", allow_reuse=True)
    def _specific_heat_capacity_units_is_jpkgk(cls, v):
        if v and v[1] != Units.JpKGK:
            raise ValueError("rating_flow units is not J/kg.K (Units.JpKGK)")
        return v

    @validator("loss_factor", allow_reuse=True)
    def _loss_factor_units_is_wpm2s(cls, v):
        if v and v[1] != Units.WpM2S:
            raise ValueError("loss_factor units is not W/m^2.s (Units.WpM2S)")
        return v

    @validator("commodity", allow_reuse=True)
    def _commodity_is_allowed(cls, v):
        if v and v not in _allowed_commodities:
            raise ValueError("Commodity is not allowed")
        return v


class ThermalLine(ThermalDomainObject):
    """Representation of a thermal line or pipe."""

    length: Optional[tuple[PositiveFloat, Units]] = Field(description="Line length in meters")
    loss_per_unit_length: Optional[tuple[float, Units]] = Field(
        description="Thermal energy loss in W per unit length on thermal line"
    )

    @validator("length", allow_reuse=True)
    def _length_units_is_m(cls, v):
        if v and v[1] != Units.M:
            raise ValueError("length units is not meters (Units.M)")
        return v

    @validator("loss_per_unit_length", allow_reuse=True)
    def _loss_per_unit_length_units_is_wpm(cls, v):
        if v and v[1] != Units.WpM:
            raise ValueError("length units is not W/m (Units.WpM)")
        return v

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. Line has 2 Ports."""
        return _set_up_thermal_ports(values, number_of_ports=2, flow_direction=PortFlow.Both)


class Reservoir(ThermalDomainObject):
    """Representation of a thermal reservoir.

    Examples of reservoirs are buildings, storage devices and the environment."""

    surface_area: Optional[tuple[PositiveFloat, Units]] = Field(description="Surface area in m2")

    @validator("surface_area", allow_reuse=True)
    def _length_units_is_m2(cls, v):
        if v and v[1] != Units.M2:
            raise ValueError("length units is not meters (Units.M2)")
        return v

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
        values["specific_heat_capacity"] = (np.inf, Units.JpKGK)
        values["loss_factor"] = (0, Units.WpM2S)
        return values


class HeatExchanger(ThermalDomainObject):
    """Model of a heat exchanger."""

    heat_transfer_coefficient: Optional[tuple[float, Units]] = Field(
        description="How well heat is conducted through over a resistant asset. Units are W/(m^2.K)."
    )

    @validator("heat_transfer_coefficient", allow_reuse=True)
    def _heat_transfer_coeffecificient_units_is_wpm2k(cls, v):
        if v and v[1] != Units.WpM2K:
            raise ValueError("length units is not meters (Units.WpM2K)")
        return v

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
