"""Definition of the base ThermalDomain Object and Port. Library of the ThermalDomain Assets.

Energy (heat) is considered the object of flow for thermal objects, not the medium mediating the flow.
Cooling 'supply' to an object may align with the flow of the medium (e.g. cold water),
but the flow of energy is of opposite sign to that (for object to be cool thermal energy must with withdrawn).
"""

from typing import Dict, Literal, Optional, Union

import numpy as np
from pydantic import Field, PositiveFloat, root_validator, validator

from mes.domain.base import Asset, Port
from mes.domain.configuration import Commodity, PortFlow, Units

# Commodities allowed for Thermal Domain objects
_allowed_commodities = [Commodity.Thermal, Commodity.Water]


def _set_up_thermal_ports(
    values: dict = {},
    number_of_ports: int = 1,
    flow_direction: PortFlow = PortFlow.Both,
    custom_ports: Optional[list[Port]] = None,
) -> Dict:
    """Create a dictionary of ThermalPorts for an Asset when not supplied by user.
    To be used with an Asset model root_validator.

    values: dictionary of a pydantic model attributes.
    number_of_ports: Number of Ports to create, default is one.
    flow_direction: Optional flow direction for the Ports.
    """
    commodity = values.get("commodity", Commodity.Thermal)
    if not values.get("ports", None):
        if custom_ports:
            values["ports"] = custom_ports
        else:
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
    rating_temperature: Optional[tuple[PositiveFloat, Literal[Units.K]]] = Field(
        description="Maximum rated temperature of asset (in K)"
    )
    rating_flow: Optional[tuple[PositiveFloat, Literal[Units.W]]] = Field(
        description="Maximum rated power flow in and/or out of asset (in W)"
    )

    specific_heat_capacity: Optional[tuple[float, Literal[Units.JpKGK]]] = Field(
        description="The specific heat capacity of the material in J/(kg.K)"
    )
    # TODO: Change units
    loss_factor: Optional[tuple[float, Literal[Units.WpM2S]]] = Field(
        description="Heat loss/gain per unit area per unit of temperature differential between the object "
        "and the environment in W/(m^2.K)"
    )

    @validator("commodity", allow_reuse=True)
    def _commodity_is_allowed(cls, v: Commodity) -> Commodity:
        if v and v not in _allowed_commodities:
            raise ValueError("Commodity is not allowed")
        return v


class ThermalBus(ThermalDomainObject):
    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user. Defaults to a single bidirectional port."""
        return _set_up_thermal_ports(values, number_of_ports=1, flow_direction=PortFlow.Both)


class ThermalThreeWayValve(ThermalDomainObject):
    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user.
        ThermalThreeWayValve by default has 1 importing Thermal port and 2 exporting ThermalPorts.
        """
        if not values.get("ports", None):
            values["ports"] = [
                ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Import, name="input_port"),
                ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Export, name="output_port_1"),
                ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Export, name="output_port_2"),
            ]
        return values

    @validator("ports", allow_reuse=True)
    def _all_ports_have_the_same_commodity(cls, v: Commodity) -> Commodity:
        if len(set([port.commodity for port in v])) != 1:
            raise ValueError("All ports must have the same commodity")
        return v

    @validator("ports", allow_reuse=True)
    def _must_have_three_ports(cls, v: Commodity) -> Commodity:
        if len(v) != 3:
            raise ValueError(f"ThermalThreeWayValve must have exactly 3 ports, received {len(v)}")
        return v

    @validator("ports", allow_reuse=True)
    def _ports_have_correct_flow(cls, v: Commodity) -> Commodity:
        input_ports = [port for port in v if port.flow_direction == PortFlow.Import]
        output_ports = [port for port in v if port.flow_direction == PortFlow.Export]
        if len(input_ports) != 1:
            raise ValueError(f"ThermalThreeWayValve must have exactly 1 input port, received {len(input_ports)}")
        if len(output_ports) != 2:
            raise ValueError(f"ThermalThreeWayValve must have exactly 2 out ports, received {len(output_ports)}")
        return v


class ThermalLine(ThermalDomainObject):
    """Representation of a thermal line or pipe."""

    length: Optional[tuple[PositiveFloat, Literal[Units.M]]] = Field(description="Line length in meters")
    loss_per_unit_length: Optional[tuple[float, Literal[Units.WpM]]] = Field(
        description="Thermal energy loss in W per unit length on thermal line"
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user. ThermalLine has 2 Ports."""
        return _set_up_thermal_ports(values, number_of_ports=2, flow_direction=PortFlow.Both)


class Reservoir(ThermalDomainObject):
    """Representation of a thermal reservoir.

    Examples of reservoirs are buildings, storage devices and the environment."""

    surface_area: Optional[tuple[PositiveFloat, Literal[Units.M2]]] = Field(description="Surface area in m2")

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user. Reservoir has 1 Port."""
        return _set_up_thermal_ports(values, number_of_ports=2, flow_direction=PortFlow.Both)


class EnvironmentReservoir(ThermalDomainObject):
    """An EnvironmentReservoir is a Reservoir wherein temperature is not altered by the addition
    or subtraction of thermal energy.

    The specific heat capacity of this object is np.inf.
    """

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user. EnvironmentalReservoir has 2 Ports."""
        return _set_up_thermal_ports(values, number_of_ports=2, flow_direction=PortFlow.Both)

    @root_validator(pre=True, allow_reuse=True)
    def _set_specific_heat_capacity_to_inf(cls, values: dict) -> dict:
        """A GasGrid object has infinite capacity to give and receive gas."""
        values["specific_heat_capacity"] = (np.inf, Units.JpKGK)
        values["loss_factor"] = (0, Units.WpM2S)
        return values


class HeatExchanger(ThermalDomainObject):
    """Model of a heat exchanger."""

    heat_transfer_coefficient: Optional[tuple[float, Literal[Units.WpM2K]]] = Field(
        description="How well heat is conducted through over a resistant asset. Units are W/(m^2.K)."
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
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
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user to 1 Output Port"""
        return _set_up_thermal_ports(values, number_of_ports=1, flow_direction=PortFlow.Export)

    @root_validator(pre=True, allow_reuse=True)
    def _set_cop_to_inf(cls, values: dict) -> dict:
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
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user to 4 Both Ports."""
        return _set_up_thermal_ports(values, number_of_ports=4, flow_direction=PortFlow.Both)

    @root_validator(pre=True, allow_reuse=True)
    def _set_cop_to_inf(cls, values: dict) -> dict:
        """A MagicResistiveHeater object has an infinite coeffecient of performance. ie. It can
        create and move heat for zero work.
        """
        values["coefficient_of_performance"] = np.inf
        return values


class SimpleThermalStorage(ThermalDomainObject):
    """Model of sensible thermal storage with liquid or solid storage medium.

    Assumes homogeneous temperature throughout the storage volume.
    """

    max_operating_temperature: Optional[tuple[float, Union[Literal[Units.K], Literal[Units.C]]]] = Field(
        description="Maximum operational temperature of the storage that corresponds to State of Charge 100 %."
        "(in degrees K or C)"
    )
    min_operating_temperature: Optional[tuple[float, Union[Literal[Units.K], Literal[Units.C]]]] = Field(
        description="Minimum operational temperature of the storage that corresponds to State of Charge 0 %."
        "(in degrees K or C)"
    )
    storage_mass: Optional[tuple[PositiveFloat, Literal[Units.KG]]] = Field(
        description="Mass of the storage medium in kilograms"
    )
    insulation_transmittance: Optional[tuple[PositiveFloat, Literal[Units.WpM2K]]] = Field(
        description="Thermal transmittance (U-value) of the insulation material in W/sqm*K (same as W/sqm*C)."
    )
    surface_area: Optional[tuple[PositiveFloat, Literal[Units.M2]]] = Field(
        description="Surface area of thermal energy storage in square meters"
    )
    separate_in_out_ports: Optional[bool] = Field(
        default=False,
        description="Create two thermal ports for independent charge and discharge, else create one two-way port",
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports.

        If separate_in_out_ports==True create two thermal ports for independent charge and discharge,
        else create one two-way port.
        """
        if values.get("separate_in_out_ports", False):
            return _set_up_thermal_ports(
                values,
                custom_ports=[
                    ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Import, name="in_port"),
                    ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Export, name="out_port"),
                ],
            )
        else:
            return _set_up_thermal_ports(values, number_of_ports=1, flow_direction=PortFlow.Both)


class HeatingDemand(ThermalDomainObject):
    """Heating demand object that abstracts away thermal mass properties, analog to electrical load.

    Heating Demand object has one importing thermal port.
    Use rating_flow attribute to set max allowed peak demand value in Watt Thermal or Joules pre Second.
    """

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports. Heating Demand object has one importing thermal port."""
        return _set_up_thermal_ports(values, number_of_ports=1, flow_direction=PortFlow.Import)


class HeatingSource(ThermalDomainObject):
    """Heating source object that abstracts away thermal mass properties, analog to electrical source.

    Heating source can be used to represent an abstract cooling load (required heat removal).
    Heating Source object has one exporting thermal port.
    Use rating_flow attribute to set max allowed peak export value in Watt Thermal or Joules pre Second.
    """

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports. Heating Source object has one exporting thermal port."""
        return _set_up_thermal_ports(values, number_of_ports=1, flow_direction=PortFlow.Export)


class HeatAggregationNode(ThermalDomainObject):
    """Heating aggregation object that represent an abstract infinite capacity lossless reservoir that accumulates
    all in-flowing heat .

    Heating aggregation object can be used to track all rejected or lost heat into the environment.
    """

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports. Heat Aggregation object has one importing thermal port."""
        return _set_up_thermal_ports(values, number_of_ports=1, flow_direction=PortFlow.Import)
