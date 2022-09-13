from typing import Optional, List, Dict
from mes.domain.configuration import Commodity, PortFlow
from src.mes.domain.base import Port, Asset
from pydantic import Field, conlist, validator, root_validator

## All defined Electrical Domain objects
__all__ = ['ThermalSource', 'ThermalLoad' , 'ThermalLine', 'ThermalStorage']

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


class ThermalDomainObject(Asset):
    """Abstract class for electrical network objects"""

    commodity: Commodity = Field(default = Commodity.Thermal, description = 'Commodity of an asset')
    rating_temperature: Optional[float] = Field(
        description='Maximum rated temperature of asset (in C)'
    )
    rating_flow: Optional[float] = Field(
        description='Maximum rated power flow in and/or out of asset (in kW)'
    )

    @validator('commodity', allow_reuse = True)
    def _commodity_is_allowed(cls, v):
        if v and v not in _allowed_commodities:
            raise ValueError('Commodity is not allowed')
        return v

class ThermalPort(Port):
    """Thermal Port model"""

    commodity: Commodity = Field(default = Commodity.Thermal, description = 'Commodity of the Port')


class ThermalLine(ThermalDomainObject):
    """Representation of a thermal line or pipe."""

    length: Optional[float] = Field(description = 'Line length in meters')

    @root_validator(pre=True, allow_reuse = True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. Line has 2 Ports."""
        return _set_up_thermal_ports(values, number_of_ports = 2, flow_direction = PortFlow.Both)

class ThermalLoad(ThermalDomainObject):
    """Model of thermal Load."""

    @root_validator(pre=True, allow_reuse = True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. ThermalLoad has 1 importing Port."""
        return _set_up_thermal_ports(values, number_of_ports = 1, flow_direction = PortFlow.Import)


class ThermalSource(ThermalDomainObject):
    """Model of thermal Load. """

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. ThermalLoad has 1 exporting Port."""
        return _set_up_thermal_ports(values, number_of_ports=1, flow_direction=PortFlow.Export)


class ThermalStorage(ThermalDomainObject):
    """Model of a thermal storage device."""
    rating_energy: Optional[float] = Field(
        description='Maximum rated energy stored in the asset (in kWh)'
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. ThermalLoad has 1 exporting Port."""
        return _set_up_thermal_ports(values, number_of_ports=1, flow_direction=PortFlow.Both)


class HeatExchanger(ThermalDomainObject):
    """Model of a heat exchanger.

    Default ports are set mannually as it has two Import and two Export ports.

    -----in1--|~|--in2-----
    ----out1--|~|--out2----
    """


    @root_validator(pre=True, allow_reuse = True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. ThermalLoad has 1 importing Port."""
        commodity = values.get('commodity', Commodity.Thermal)
        if not values.get('ports', None):
            values['ports'] = [
                ThermalPort(name="in1", commodity=commodity, flow_direction=PortFlow.Import),
                ThermalPort(name="out1", commodity=commodity, flow_direction=PortFlow.Export),
                ThermalPort(name="in2", commodity=commodity, flow_direction=PortFlow.Import),
                ThermalPort(name="out2", commodity=commodity, flow_direction=PortFlow.Export),
            ]
        return values

