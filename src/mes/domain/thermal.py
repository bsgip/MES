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


class ThermalLine(ThermalDomainObject):
    """Representation of a thermal line or pipe."""

    length: Optional[float] = Field(description = 'Line length in meters')

    @root_validator(pre=True, allow_reuse = True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. Line has 2 Ports."""
        return _set_up_thermal_ports(values, number_of_ports = 2, flow_direction = PortFlow.Both)

class AbstractThermalObject(ThermalDomainObject):
    """This class abstracts models of thermal sources and loads that would otherwise be modelled
    as a commodity transformer.
    """

class AbstractThermalLoad(AbstractThermalObject):
    """A pure thermal load. Energy disappears into thin air."""
    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. GasLoad has 1 exporting Port."""
        return _set_up_thermal_ports(values, number_of_ports=1, flow_direction=PortFlow.Import)

class AbstractThermalSource(AbstractThermalObject):
    """A pure thermal source. Energy is created from thin air.
    """
    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. GasLoad has 1 exporting Port."""
        return _set_up_thermal_ports(values, number_of_ports=1, flow_direction=PortFlow.Export)

class NetFlowThermalObject(ThermalDomainObject):
    """ A thermal object where energy can flow in both directions between two ports at the same time
    but only the net flow is required.
    """

    @root_validator(pre=True, allow_reuse = True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. Line has 2 Ports."""
        return _set_up_thermal_ports(values, number_of_ports = 1, flow_direction = PortFlow.Both)

class NetFlowThermalLoad(NetFlowThermalObject):
    """Model of net flow thermal Load.

    Convenience object for things that are traditionally thought of as loads, but are actually
    reversible. Eg. pre-heater for reverse cycle aircondition - it can pre-cool as well.
    """


class NetFlowThermalSource(NetFlowThermalObject):
    """Model of reversible thermal source.

    Convenience object for things that are traditionally thought of as sources, but are actually
    reversible. Eg. pre-heater for reverse cycle aircondition - it can pre-cool as well.
    """


class NetFlowThermalStorage(NetFlowThermalObject):
    """Model of reversible thermal Storage.

    Convenience object for things that are traditionally thought of as sources, but are actually
    reversible. Eg. pre-heater for reverse cycle airconditioning - it can pre-cool as well.
    """
    rating_energy: Optional[float] = Field(
        description='Maximum rated energy stored in the asset (in kWh)'
    )

class NetFlowThermalGrid(NetFlowThermalStorage):
    """Model of an amorphous gas grid with net flow in and out of it.

    Currently this is a storage device with infinitely big storage.
    """
    @root_validator(pre=True, allow_reuse = True)
    def _set_rating_energy_to_inf(cls, values):
        """Set up default ports if not provided by user.

        ReversibleThermalObject has one import and one export port.
        """
        values["rating_energy"] = np.inf
        return values


class ExplicitFlowThermalObject(ThermalDomainObject):
    """An ExplicitThermalObject is an object where modelling energy flows in and out of the object
    concurrently is required. i.e. modelling net flow in and out is not sufficient

    It is best to think of this in terms of energy flow, which can be opposite in direction
    of flow of the medium transporting the energy. When a hot medium (with high energy) can flows in
    and a cold medium (with low energy) flows out (cold), this is heating. When a cold medium
    (with low energy) flows in and a hot medium (with high energy) flows out (hot), this is cooling.

    An example of this would be a pre-heater for a reverse cycle airconditioner. When it is
    required to heat, heat will flow into the pre-heater (and cold will flow out). When it is
    required to cool, heat will flow out of the pre-heater (and cold will flow in). The properties
    of the inflow and outflow can be treated separately.
    """

    @root_validator(pre=True, allow_reuse = True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user.

        ReversibleThermalObject has one import and one export port.
        """
        commodity = values.get('commodity', Commodity.Thermal)
        if not values.get('ports', None):
            values['ports'] = [
                ThermalPort(commodity=commodity, flow_direction=PortFlow.Both),
                ThermalPort(commodity=commodity, flow_direction=PortFlow.Both),
            ]
        return values


class ExplicitFlowThermalLoad(ExplicitFlowThermalObject):
    """Model of reversible thermal Load.

    Convenience object for things that are traditionally thought of as loads, but are actually
    reversible. Eg. pre-heater for reverse cycle aircondition - it can pre-cool as well.
    """

class ExplicitFlowThermalSource(ExplicitFlowThermalObject):
    """Model of reversible thermal source.

    Convenience object for things that are traditionally thought of as sources, but are actually
    reversible. Eg. pre-heater for reverse cycle aircondition - it can pre-cool as well.
    """

class ExplicitFlowThermalStorage(ExplicitFlowThermalObject):
    """Model of a revsible thermal storage device."""
    rating_energy: Optional[float] = Field(
        description='Maximum rated energy stored in the asset (in kWh)'
    )

class ExplicitFlowThermalGrid(ExplicitFlowThermalStorage):
    """Model of an amorphous gas grid with net flow in and out of it.

    Currently this is a storage device with infinitely big storage.
    """

    @root_validator(pre=True, allow_reuse = True)
    def _set_rating_energy_to_inf(cls, values):
        """Set up default ports if not provided by user.

        ReversibleThermalObject has one import and one export port.
        """
        values["rating_energy"] = np.inf
        return values

class NetFlowThermalExchanger(ThermalDomainObject):
    """Model of a thermal exchange (heat exchanger).

    Default ports are set manually as it has two Import and two Export ports.

    ----side1:p1--|~|--side2:p1-----
    """

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user.

        ThermalExchanger has two sides, with two Both ports on each side.
        """
        commodity = values.get('commodity', Commodity.Thermal)

        if not values.get('ports', None):
            values['ports'] = [
                ThermalPort(name="side1", commodity=commodity, flow_direction=PortFlow.Both),
                ThermalPort(name="side2", commodity=commodity, flow_direction=PortFlow.Both),
            ]
        return values


class ExplicitFlowThermalExchanger(ThermalDomainObject):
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


