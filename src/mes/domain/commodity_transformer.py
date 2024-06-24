""" Definition of CommodityTransformer objects. CommodityTransformers have Ports of different Commodities.
"""

from collections import Counter
from typing import Literal, Optional

from pydantic import Field, NegativeFloat, PositiveFloat, root_validator, validator, NonNegativeFloat

from mes.domain.base import Asset, Port
from mes.domain.configuration import Commodity, Phase, PortFlow, Units
from mes.domain.electrical import ElectricalPort
from mes.domain.gas import GasPort
from mes.domain.thermal import ThermalPort

# All defined Commodity types are allowed except Commodity.NA
_allowed_commodities = [commodity for commodity in Commodity.__members__.values() if commodity != Commodity.NA]


class CommodityTransformerDomainObject(Asset):
    """Abstract class for a CommodityTransformer.

    CommodityTransformer has a list of commodities associated with it.
    """

    commodity: list[Commodity] = Field(default=None, description="Commodities of an asset", min_items=2)

    @validator("commodity", allow_reuse=True)
    def _commodity_is_allowed(cls, v: list[Commodity]) -> list[Commodity]:
        for val in v:
            if val and val not in _allowed_commodities:
                raise ValueError("Commodity is not allowed")
        return v


class Boiler(CommodityTransformerDomainObject):
    """Representation of a Gas Boiler.

    This Node models a boiler that converts gas to heat at a fixed coefficient of performance (COP)
    """

    coefficient_of_performance: Optional[PositiveFloat] = Field(
        description="Coefficient of Performance, representing output/input energy ratio. Unitless."
    )
    min_input_power: Optional[tuple[PositiveFloat, Literal[Units.W]]] = Field(
        description="Minimum power input required for boiler to function (in W)."
    )
    max_input_power: Optional[tuple[PositiveFloat, Literal[Units.W]]] = Field(
        description="Maximum power input of the boiler (W)."
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_commodity(cls, values: dict) -> dict:
        """Set commodity to Gas and Thermal"""
        values["commodity"] = [Commodity.Gas, Commodity.Thermal]
        return values

    @root_validator()
    def _check_p_min_less_than_p_max(cls, values: dict) -> dict:
        if values["min_input_power"] is not None and values["max_input_power"] is not None:
            if values["min_input_power"][0] > values["max_input_power"][0]:
                raise ValueError(
                    f"min_input_power {values['min_input_power'][0]} is greater than max_input_power "
                    f"{values['max_input_power'][0]}"
                )
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user.

        Boiler by default has 1 importing GasPort and 1 exporting ThermalPort."""
        if not values.get("ports", None):
            values["ports"] = [
                GasPort(commodity=Commodity.Gas, flow_direction=PortFlow.Import),
                ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Export),
            ]
        return values


class Chiller(CommodityTransformerDomainObject):
    """A Chiller converts Electricity to negative Heat"""

    coefficient_of_performance: Optional[PositiveFloat] = Field(
        description="Useful cooling provided to work (energy) required ratio." "Unitless."
    )
    min_input_power: Optional[tuple[PositiveFloat, Literal[Units.W]]] = Field(
        description="Minimum power input required for chiller to function (in W)."
    )
    max_input_power: Optional[tuple[PositiveFloat, Literal[Units.W]]] = Field(
        description="Maximum power input of the chiller (in W)."
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_commodity(cls, values: dict) -> dict:
        """Set commodity to Gas and Thermal"""
        values["commodity"] = [Commodity.AC, Commodity.Thermal]
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _check_p_min_less_than_p_max(cls, values: dict) -> dict:
        if ("min_input_power" in values) and ("max_input_power" in values):
            if values["min_input_power"][0] > values["max_input_power"][0]:
                raise ValueError(
                    f"min_input_power {values['min_input_power'][0]} is greater than max_input_power "
                    f"{values['max_input_power'][0]}"
                )
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user.

        Chiller by default has 1 importing ElectricalPort and 1 exporting ThermalPort."""
        if not values.get("ports", None):
            values["ports"] = [
                ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Import),
                ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Import),
            ]
        return values


class HeatPump(CommodityTransformerDomainObject):
    """A HeatPump uses Electricity to move Heat from one thermal reservoir to another.

    SimpleHeatPump has one input electrical port, and one bidirectional thermal port. In this configuration the heatpump
    can do heating or cooling, but not both simultaneously.

    The conversion of input electrical energy to heating or cooling output depends on provided coefficients of
    performance (COP) for heating and cooling.

    Coefficient of performance can be
    """

    heating_coefficient_of_performance: Optional[float] = Field(
        description="Useful heating provided to work (energy) required ratio." "Unitless."
    )
    cooling_coefficient_of_performance: Optional[float] = Field(
        description="Useful cooling provided to work (energy) required ratio." "Unitless."
    )
    min_input_power: Optional[tuple[PositiveFloat, Literal[Units.W]]] = Field(
        description="Minimum power input required for heat pump to function (in W)."
    )
    max_input_power: Optional[tuple[PositiveFloat, Literal[Units.W]]] = Field(
        description="Maximum power input of the heat pump (in W)."
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_commodity(cls, values: dict) -> dict:
        """Set commodity to Gas and Thermal"""
        values["commodity"] = [Commodity.AC, Commodity.Thermal]
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _check_p_min_less_than_p_max(cls, values: dict) -> dict:
        if ("min_input_power" in values) and ("max_input_power" in values):
            if values["min_input_power"][0] > values["max_input_power"][0]:
                raise ValueError(
                    f"min_input_power {values['min_input_power'][0]} is greater than max_input_power "
                    f"{values['max_input_power'][0]}"
                )
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user.

        Boiler by default has 1 importing ElectricalPort and 2 Both ThermalPort."""
        if not values.get("ports", None):
            values["ports"] = [
                ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Import),
                ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Both),
                ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Both),
            ]
        return values


class MultiCommodityBus(CommodityTransformerDomainObject):
    """A MultiCommodityBus is the multi commodity equivalent of an electrical bus or gas junction.

    The sum of the Import and Export flows of a particular commodity through a MultiCommodityBus shall be
    zero. It can be used for useful groupings of commodities, eg. buildings.
    """

    @root_validator(pre=True, allow_reuse=True)
    def _set_commodity(cls, values: dict) -> dict:
        """Set commodity to AC, Gas and Thermal"""
        if not values.get("commodity", None):
            values["commodity"] = _allowed_commodities
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user.

        By default, we set up 2 bidirectional Ports for each commodity on the Bus."""
        if not values.get("ports", None):
            values["ports"] = []
            for _commodity in values.get("commodity", _allowed_commodities):
                values["ports"].extend(
                    [
                        Port(commodity=_commodity, flow_direction=PortFlow.Both),
                        Port(commodity=_commodity, flow_direction=PortFlow.Both),
                    ]
                )
        return values

    @validator("ports", allow_reuse=True)
    def _at_least_two_ports(cls, v: list[Port]) -> list[Port]:
        if v and len(v) < 2:
            raise ValueError("MultiCommodityBus must have at least 2 Ports")
        if v:
            commodity_counts = dict(Counter([_p.commodity for _p in v]))

            if any(counts < 2 for counts in commodity_counts.values()):
                raise ValueError(
                    f"MultiCommodityBus must have at least 2 Ports of each Bus commodity."
                    f"Not enough Ports for {[(k,i) for k,i in commodity_counts.items() if i<2]}"
                )
        return v


class Inverter(CommodityTransformerDomainObject):
    """Representation of a DC/AC Inverter.

    This Node models an Inverter that converts DC Electricity to AC Electricity and vice versa.
    """

    phases: set[Phase] = Field(
        default_factory=lambda: {Phase.UNKNOWN},
        description="Phase of an electrical asset",
        min_items=1,
        max_items=4,
    )
    ac_to_dc_efficiency: Optional[float] = Field(
        default=1, description="Conversion efficiency when converting AC to DC. Unitless.", gt=0, le=1
    )
    dc_to_ac_efficiency: Optional[float] = Field(
        default=1, description="Conversion efficiency when converting AC to DC. Unitless.", gt=0, le=1
    )
    p_ac_max: Optional[tuple[PositiveFloat, Literal[Units.W]]] = Field(description="Maximum AC side power, in W")
    p_ac_min: Optional[tuple[NegativeFloat, Literal[Units.W]]] = Field(description="Minimum AC side power, in W")
    p_dc_max: Optional[tuple[PositiveFloat, Literal[Units.W]]] = Field(description="Maximum DC side power, in W")
    p_dc_min: Optional[tuple[NegativeFloat, Literal[Units.W]]] = Field(description="Minimum DC side power, in W")

    @root_validator(pre=True, allow_reuse=True)
    def _set_commodity(cls, values: dict) -> dict:
        """Set commodity to AC, Gas and Thermal"""
        if not values.get("commodity", None):
            values["commodity"] = [Commodity.AC, Commodity.DC]
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user.

        Inverter by default has 1 DC ElectricalPort and 1 AC Electrical Port with flow allowed in both directions."""
        if not values.get("ports", None):
            values["ports"] = [
                ElectricalPort(
                    commodity=Commodity.AC, flow_direction=PortFlow.Both, phases=values.get("phases", {Phase.UNKNOWN})
                ),
                ElectricalPort(commodity=Commodity.DC, flow_direction=PortFlow.Both),
            ]
        return values


class SimpleChiller(CommodityTransformerDomainObject):
    """A simple chiller model that uses predefined COP (coefficient of performance) values for cooling.

    Simple Chiller has one input electrical port, and one cooling_output (thermal Sink) thermal port.

    The conversion of input electrical energy to cooling output depends on provided nominal constant coefficient of
    performance (COP).
    """

    nominal_coefficient_of_performance: Optional[PositiveFloat] = Field(
        description="Nominal COP. Ratio of useful cooling provided to electrical energy consumed."
                    "Unitless."
    )
    max_cooling_capacity: Optional[tuple[PositiveFloat, Literal[Units.WT]]] = Field(
        description="Maximum cooling output of the chiller (in Watt Thermal)."
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_commodity(cls, values: dict) -> dict:
        """Set commodity to AC Electricity and Thermal"""
        values["commodity"] = [Commodity.AC, Commodity.Thermal]
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user.

        Chiller by default has 1 importing ElectricalPort and 1 exporting ThermalPort."""
        if not values.get("ports", None):
            values["ports"] = [
                ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Import),
                ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Import),
            ]
        return values


class ParametrisedChiller(CommodityTransformerDomainObject):
    """ParametrisedChiller is an input/output piecewise node, with a single set of input/output breakpoints representing
    chiller COP (Coefficient Of Performance = Output/Input=Cooling_delivered/Electricity_consumed) used
    for all time periods.
    """


class SimpleHeatPump(CommodityTransformerDomainObject):
    """A simple heat pump model that uses predefined COP (coefficient of performance) values for heating and cooling.

    SimpleHeatPump has one input electrical port, and one bidirectional thermal port. In this configuration the heatpump
    can do heating or cooling, but not both simultaneously.

    The conversion of input electrical energy to heating or cooling output depends on constant nominal coefficients of
    performance (COP)."""

    nominal_coefficient_of_performance_heating: Optional[PositiveFloat] = Field(
        description="Nominal COP in heating mode."
                    "Ratio of useful heating provided to electrical energy consumed. "
                    "Unitless."
    )
    nominal_coefficient_of_performance_cooling: Optional[PositiveFloat] = Field(
        description="Nominal COP in cooling mode."
                    "Ratio of useful cooling provided to electrical energy consumed. "
                    "Unitless."
    )
    max_cooling_capacity: Optional[tuple[PositiveFloat, Literal[Units.WT]]] = Field(
        description="Maximum cooling output of the chiller (in Watt Thermal)."
    )
    max_heating_capacity: Optional[tuple[PositiveFloat, Literal[Units.WT]]] = Field(
        description="Maximum heating output of the chiller (in Watt Thermal)."
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_commodity(cls, values: dict) -> dict:
        """Set commodity to AC Electricity and Thermal"""
        values["commodity"] = [Commodity.AC, Commodity.Thermal]
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user.

        Chiller by default has 1 importing ElectricalPort and 1 exporting ThermalPort."""
        if not values.get("ports", None):
            values["ports"] = [
                ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Import),
                ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Both),
            ]
        return values
