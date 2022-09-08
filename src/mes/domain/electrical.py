""" Definition of the base ElectricalDomain Objects and Por. Library of the ElectricalDomain Assets
"""
from typing import Optional, List, Dict
from mes.domain.configuration import Commodity, PortFlow, Phase, Wiring
from mes.domain.custom_types import ComplexTuple
from src.mes.domain.base import Port, Asset
from pydantic import Field, conlist, validator, root_validator

## All defined Electrical Domain objects
__all__ = ['ElectricalDomainObject', 'ElectricalPort' , 'Line', 'Load']
# __all__ = ['ElectricalDomainObject', 'ElectricalPort' , 'Line', 'Load', 'PowerTransformer', 'Battery', 'ElectricVehicle',
#            'Inverter', 'PV', 'Busbar', 'ElectricalSource']

## Commodities allowed for Electrical Domain objects
_allowed_commodities = [Commodity.AC, Commodity.DC]

def _set_up_electrical_ports(values: dict = {}, number_of_ports: int = 1,
                            flow_direction: PortFlow = PortFlow.Both) -> Dict:
    """ Create a list of ElectricalPorts for an Asset when not supplied by user.
    To be used with an Asset model root_validator.

    values: dictionary of a pydantic model attributes.
    number_of_ports: Number of Ports to create, default is one.
    flow_direction: Optional flow direction for the Ports.
    """
    commodity = values.get('commodity', Commodity.AC)
    phases = values.get('phases', None)
    if not values.get('ports', None):
        values['ports'] = [ElectricalPort(commodity=commodity, flow_direction = flow_direction, phases=phases)
                           for i in range(number_of_ports)]
    return values


class ElectricalDomainObject(Asset):
    """Abstract class for electrical network objects"""

    commodity: Commodity = Field(default = Commodity.AC, description = 'Commodity of an asset')
    phases: conlist(Phase, min_items = 1, max_items = 4) = Field(default = None, description='Phase of an electrical asset')
    v_base: Optional[float] = Field(description='Base voltage of object (in V)')
    rating_va: Optional[float] = Field(description='Maximum rated apparent power capacity of asset (in VA)')
    rating_a: Optional[float] = Field(description='Maximum rated current of asset (in A)')
    @validator('commodity', allow_reuse = True)
    def _commodity_is_allowed(cls, v):
        if v and v not in _allowed_commodities:
            raise ValueError('Commodity is not allowed')
        return v


class ElectricalPort(Port):
    """Electrical Port model, allowes to include phases for detailed modelling"""

    commodity: Commodity = Field(default = Commodity.AC, description = 'Commodity of the Port')
    phases: conlist(Phase, min_items = 1, max_items = 4) = Field(default=None, description='Phases on the Port')


class Line(ElectricalDomainObject):
    """Representation of an electrical conductor"""

    length: Optional[float] = Field(description = 'Line length in meters')
    impedance_r: Optional[float] = Field(description = 'Resistance per unit length')
    impedance_x: Optional[float] = Field(description = 'Reactance per unit length')
    impedance_r0: Optional[float] = Field(description = 'Zero sequence resistance per unit length')
    impedance_r0: Optional[float] = Field(description = 'Zero sequence reactance per unit length')
    @root_validator(pre=True, allow_reuse = True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. Line has 2 Ports."""
        return _set_up_electrical_ports(values, number_of_ports = 2)
    ## TODO: Validators that length and impedance are within 'reasonable' bounds


class Load(ElectricalDomainObject):
    """Model of electrical Load. """

    wiring: Optional[Wiring] = Field(description = 'Wiring configuration of the Load, Delta or Wye')
    s_nominal: Optional[ComplexTuple] = Field(description = 'Nominal complex power of the Load. '
                                                           'For multiphase loads represents total power across all phases.')
    @root_validator(pre=True, allow_reuse = True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. Load has 1 importing Port."""
        return _set_up_electrical_ports(values, number_of_ports = 1, flow_direction = PortFlow.Import)


class Bus(ElectricalDomainObject):
    """Model of electrical Bus Junction. """
    customer_ids: Optional[List[str]] = Field("List of Customer IDs (such as NMI) connected to the Bus, "
                                              "for Buses representing a Connection Point")
    @root_validator(pre=True, allow_reuse = True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. Bus will have at least 2 Ports."""
        return _set_up_electrical_ports(values, number_of_ports = 2)

