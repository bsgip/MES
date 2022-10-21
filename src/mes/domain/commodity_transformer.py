""" Library of the cross commodity objects or commodity-transformers.
"""
import numpy as np
from typing import Optional, List, Dict
from pydantic import Field, conlist, validator, root_validator
from mes.domain.configuration import Commodity, PortFlow
from mes.domain.base import Asset, Connection
from mes.domain.gas import GasPort
from mes.domain.electrical import ElectricalPort
from mes.domain.thermal import ThermalPort

## All defined Gas Domain objects
# __all__ = [
#     "Boiler",
#     "Chiller" ,
#     "HeatPump",
#     # "InputOutputNode",
#     # "Generator",
#     # "Inverter",
#     # "Electrolyser",
# ]


## Commodities allowed for Gas Domain objects
_allowed_commodities = [
    Commodity.Gas,
    Commodity.Hydrogen,
    Commodity.Thermal,
    Commodity.AC,
    # Commodity.DC,
]

class CommodityTransformerDomainObject(Asset):
    """Abstract class for commodity transformer objects"""

    commodity: conlist(Commodity, min_items=2) = Field(default=None, description="Commodities of an asset")

    @validator('commodity', allow_reuse = True)
    def _commodity_is_allowed(cls, v):
        for val in v:
            if val and val not in _allowed_commodities:
                raise ValueError('Commodity is not allowed')
        return v


class Boiler(CommodityTransformerDomainObject):
    """A Boiler converts Gas to Heat
    """
    coefficient_of_performance: Optional[float] = Field(
        description = "Useful heating provided to work (energy) required ratio."
                      "Unitless."
    )

    @root_validator(pre=True, allow_reuse = True)
    def _set_commodity(cls, values):
        """Set commodity to Gas and Thermal
        """
        values["commodity"] = [Commodity.Gas, Commodity.Thermal]
        return values


    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user.

        Boiler by default has 1 importing GasPort and 1 exporting ThermalPort."""
        if not values.get('ports', None):
            values['ports'] = [
                GasPort(commodity=Commodity.Gas, flow_direction=PortFlow.Import),
                ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Export)
            ]
        return values


class Chiller(CommodityTransformerDomainObject):
    """A Chiller converts Electricity to negative Heat
    """
    coefficient_of_performance: Optional[float] = Field(
        description = "Useful cooling provided to work (energy) required ratio."
                      "Unitless."
    )

    @root_validator(pre=True, allow_reuse = True)
    def _set_commodity(cls, values):
        """Set commodity to Gas and Thermal
        """
        values["commodity"] = [Commodity.AC, Commodity.Thermal]
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user.

        Boiler by default has 1 importing ElectricalPort and 1 exporting ThermalPort."""
        if not values.get('ports', None):
            values['ports'] = [
                ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Import),
                ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Import),
                ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Export),
            ]
        return values


class HeatPump(CommodityTransformerDomainObject):
    """A HeatPump uses Electricity to move Heat from one thermal reservoir to another.

    It needs two coefficients of performance, one for heating and one for cooling, as they are
    usually different values.
    """
    heating_coefficient_of_performance: Optional[float] = Field(
        description = "Useful heating provided to work (energy) required ratio."
                      "Unitless."
    )
    cooling_coefficient_of_performance: Optional[float] = Field(
        description = "Useful cooling provided to work (energy) required ratio."
                      "Unitless."
    )

    @root_validator(pre=True, allow_reuse = True)
    def _set_commodity(cls, values):
        """Set commodity to Gas and Thermal
        """
        values["commodity"] = [Commodity.AC, Commodity.Thermal]
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user.

        Boiler by default has 1 importing ElectricalPort and 2 Both ThermalPort."""
        if not values.get('ports', None):
            values['ports'] = [
                ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Import),
                ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Both),
                ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Both),
            ]
        return values

