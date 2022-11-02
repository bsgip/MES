import numpy as np
from typing import Optional, List, Dict
from mes.domain.configuration import Commodity, PortFlow
from src.mes.domain.base import Port, Asset
from pydantic import Field, conlist, validator, root_validator
from src.mes.domain.thermal import ThermalPort
from src.mes.domain.electrical import ElectricalPort
from src.mes.domain.gas import GasPort

# All defined CommodityTransformer Domain objects
# __all__ = [
#     "Boiler",
#     "Chiller",
#     "HeatPump",
# ]

## Commodities allowed for Thermal Domain objects
_allowed_commodities = [Commodity.Thermal, Commodity.Gas, Commodity.AC, Commodity.DC]


class CommodityTransformerDomainObject(Asset):
    """Abstract class for thermal domain objects.

    Energy (heat) is considered the object of flow for thermal objects, not the medium
    mediating the flow. Cooling 'supply' to an object may align with the flow of the medium (e.g. cold water),
    but the flow of energy is of opposite sign to that (for object to be cool thermal energy must with withdrawn).
    """

    commodity: conlist(Commodity, min_items=2) = Field(
        default=None, description="Commodities of an asset"
    )

    @validator("commodity", allow_reuse=True)
    def _commodity_is_allowed(cls, v):
        for val in v:
            if val and val not in _allowed_commodities:
                raise ValueError("Commodity is not allowed")
        return v


class Boiler(CommodityTransformerDomainObject):
    """Representation of a thermal reservoir.

    Examples of reservoirs are buildings, storage devices and the environment.
    """

    coefficient_of_performance: Optional[float] = Field(
        description="Useful heating provided to work (energy) required ratio."
        "Unitless."
    )
    min_input_power: Optional[float] = Field(
        description="Minimimum power input required for boiler to function (in kW)."
    )
    max_input_power: Optional[float] = Field(
        description="Maximum power input of the boiler (in kW)."
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_commodity(cls, values):
        """Set commodity to Gas and Thermal"""
        values["commodity"] = [Commodity.Gas, Commodity.Thermal]
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user.

        Boiler by default has 1 importing GasPort and 1 exporting ThermalPort."""
        if not values.get("ports", None):
            values["ports"] = [
                GasPort(commodity=Commodity.Gas, flow_direction=PortFlow.Import),
                ThermalPort(
                    commodity=Commodity.Thermal, flow_direction=PortFlow.Export
                ),
            ]
        return values


class Chiller(CommodityTransformerDomainObject):
    """A Chiller converts Electricity to negative Heat"""

    coefficient_of_performance: Optional[float] = Field(
        description="Useful cooling provided to work (energy) required ratio."
        "Unitless."
    )
    min_input_power: Optional[float] = Field(
        description="Minimimum power input required for chiller to function (in kW)."
    )
    max_input_power: Optional[float] = Field(
        description="Maximum power input of the chiller (in kW)."
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_commodity(cls, values):
        """Set commodity to Gas and Thermal"""
        values["commodity"] = [Commodity.AC, Commodity.Thermal]
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user.

        Boiler by default has 1 importing ElectricalPort and 1 exporting ThermalPort."""
        if not values.get("ports", None):
            values["ports"] = [
                ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Import),
                ThermalPort(
                    commodity=Commodity.Thermal, flow_direction=PortFlow.Import
                ),
                ThermalPort(
                    commodity=Commodity.Thermal, flow_direction=PortFlow.Export
                ),
            ]
        return values


class HeatPump(CommodityTransformerDomainObject):
    """A HeatPump uses Electricity to move Heat from one thermal reservoir to another.

    It needs two coefficients of performance, one for heating and one for cooling, as they are
    usually different values.
    """

    heating_coefficient_of_performance: Optional[float] = Field(
        description="Useful heating provided to work (energy) required ratio."
        "Unitless."
    )
    cooling_coefficient_of_performance: Optional[float] = Field(
        description="Useful cooling provided to work (energy) required ratio."
        "Unitless."
    )
    min_input_power: Optional[float] = Field(
        description="Minimimum power input required for heat pump to function (in kW)."
    )
    max_input_power: Optional[float] = Field(
        description="Maximum power input of the heat pump (in kW)."
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_commodity(cls, values):
        """Set commodity to Gas and Thermal"""
        values["commodity"] = [Commodity.AC, Commodity.Thermal]
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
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
    """A MultiCommodityBus is the multicommodity equivalent of an electrical bus or gas junction.

    The sum of the Import and Export of a particular commodity through a MultiCommodityBus shall be
    zero.

    It can be used for useful groupings of commoditities, eg. buildings.
    """

    @root_validator(pre=True, allow_reuse=True)
    def _set_commodity(cls, values):
        """Set commodity to AC, Gas and Thermal"""
        if not values.get("commodity", None):
            values["commodity"] = [Commodity.AC, Commodity.Gas]
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user.

        Boiler by default has 1 importing ElectricalPort and 2 Both ThermalPort."""
        if not values.get("ports", None):
            values["ports"] = [
                ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Both),
                GasPort(commodity=Commodity.Gas, flow_direction=PortFlow.Import),
                ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Both),
                GasPort(commodity=Commodity.Gas, flow_direction=PortFlow.Export),
            ]
        return values


class Inverter(CommodityTransformerDomainObject):
    @root_validator(pre=True, allow_reuse=True)
    def _set_commodity(cls, values):
        """Set commodity to AC, Gas and Thermal"""
        if not values.get("commodity", None):
            values["commodity"] = [Commodity.AC, Commodity.DC]
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user.

        Boiler by default has 1 importing ElectricalPort and 2 Both ThermalPort."""
        if not values.get("ports", None):
            values["ports"] = [
                ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Both),
                ElectricalPort(commodity=Commodity.DC, flow_direction=PortFlow.Both),
            ]
        return values
