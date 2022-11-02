""" Definition of the base ElectricalDomain Objects and Por. Library of the ElectricalDomain Assets
"""
from typing import Optional, List, Dict
from mes.domain.configuration import Commodity, PortFlow, Phase, Wiring, VectorGroup
from mes.domain.custom_types import ComplexTuple
from src.mes.domain.base import Port, Asset, Connection as BaseConnection
from pydantic import Field, conlist, validator, root_validator

# All defined Electrical Domain objects
# __all__ = [
#     "ElectricalPort",
#     "ElectricalLine",
#     "ElectricalLoad",
#     "ElectricalBus",
#     "ElectricalGrid",
#     "PowerTransformer",
#     "PV",
#     "ElectricBattery",
#     "EV",
# ]

## Commodities allowed for Electrical Domain objects
_allowed_commodities = [Commodity.AC, Commodity.DC]


def _set_up_electrical_ports(
    values: dict = {},
    number_of_ports: int = 1,
    flow_direction: PortFlow = PortFlow.Both,
) -> Dict:
    """Create a list of ElectricalPorts for an Asset when not supplied by user.
    To be used with an Asset model root_validator.

    values: dictionary of a pydantic model attributes.
    number_of_ports: Number of Ports to create, default is one.
    flow_direction: Optional flow direction for the Ports.
    """
    commodity = values.get("commodity", Commodity.AC)
    phases = values.get("phases", None)
    if not values.get("ports", None):
        values["ports"] = [
            ElectricalPort(
                commodity=commodity, flow_direction=flow_direction, phases=phases
            )
            for i in range(number_of_ports)
        ]
    return values


class ElectricalPort(Port):
    """Electrical Port model, allows to include phases for detailed modelling"""

    commodity: Commodity = Field(
        default=Commodity.AC, description="Commodity of the Port"
    )
    phases: conlist(Phase, min_items=1, max_items=4) = Field(
        default=None, description="Phases on the Port"
    )


class ElectricalDomainObject(Asset):
    """Abstract class for electrical network objects"""

    commodity: Commodity = Field(
        default=Commodity.AC, description="Commodity of an asset"
    )
    phases: conlist(Phase, min_items=1, max_items=4) = Field(
        default=None, description="Phase of an electrical asset"
    )
    v_base: Optional[float] = Field(description="Base voltage of object (in V)")
    rating_va: Optional[float] = Field(
        description="Maximum rated apparent power capacity of asset (in VA)"
    )
    rating_a: Optional[float] = Field(
        description="Maximum rated current of asset (in A)"
    )

    def connect_to(
        self, to_asset: object, self_port: Port = None, to_port: Port = None
    ):
        """Create a Connection between self and another Asset.

        Optionally define which ports to connect. Default connection is created between self's last Port
        and to_asset's first port.

        This method is overwriting Asset.connect_to() as we need to refer to the Connection object
        here and not in base.
        """
        if not self_port:
            self_port = self.ports[-1]
        if not to_port:
            to_port = to_asset.ports[0]

        return ElectricalConnection(
            asset1=self, asset2=to_asset, p1=self_port, p2=to_port
        )

    @validator("commodity", allow_reuse=True)
    def _commodity_is_allowed(cls, v):
        if v and v not in _allowed_commodities:
            raise ValueError("Commodity is not allowed")
        return v


class ElectricalConnection(BaseConnection):
    """Electrical Connection object that inherits from base.Connection. For electrical connection specific
    validation.
    """

    # TODO: Add phase permutation

    @root_validator
    def _check_port_phases_match(cls, values):
        """
        Check that intersection of phase sets on Connection ports is not empty.
        Only when phases on both ports are defined.
        """
        if values["p1"].phases and values["p2"].phases:
            if not len(set(values["p1"].phases).intersection(set(values["p2"].phases))):
                raise ValueError(
                    f"There are no matching phases between Connection ports p1 {values['p1'].phases} and p2 {values['p2'].phases}."
                )
        return values


class ElectricalLine(ElectricalDomainObject):
    """Representation of an electrical conductor"""

    length: Optional[float] = Field(description="Line length in meters")
    impedance_r: Optional[float] = Field(description="Resistance per unit length")
    impedance_x: Optional[float] = Field(description="Reactance per unit length")
    impedance_r0: Optional[float] = Field(
        description="Zero sequence resistance per unit length"
    )
    impedance_x0: Optional[float] = Field(
        description="Zero sequence reactance per unit length"
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. Line has 2 Ports."""
        return _set_up_electrical_ports(values, number_of_ports=2)

    @validator("length")
    def _commodity_is_allowed(cls, l):
        """Expecting a single line length to be withing 10cm 100km bounds"""
        if l and not 0.10 <= round(l, 2) <= 100000.00:
            raise ValueError(f"Line length {l} meters out of expected bounds 10cm-10km")
        return l


class ElectricalLoad(ElectricalDomainObject):
    """Model of electrical Load."""

    wiring: Optional[Wiring] = Field(
        description="Wiring configuration of the Load, Delta or Wye"
    )
    s_nominal: Optional[ComplexTuple] = Field(
        description="Nominal complex power of the Load. "
        "For multiphase loads represents total power across all phases."
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. Load has 1 importing Port."""
        return _set_up_electrical_ports(
            values, number_of_ports=1, flow_direction=PortFlow.Import
        )


class ElectricalBus(ElectricalDomainObject):
    """Model of electrical Bus Junction."""

    customer_ids: Optional[List[str]] = Field(
        "List of Customer IDs (such as NMI) connected to the Bus, "
        "for Buses representing a Connection Point"
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. Bus will have at least 1 Port."""
        return _set_up_electrical_ports(values, number_of_ports=1)


class ElectricalGrid(ElectricalDomainObject):
    """Model of electrical Upstream Grid."""

    v_setpoint: Optional[float] = Field(description="Setpoint (slack) voltage in V")

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Upstream bulk Grid has 1 Port."""
        return _set_up_electrical_ports(values, number_of_ports=1)


class PowerTransformer(ElectricalDomainObject):
    """PowerTransformer model"""

    # TODO: more work needed on windings and validators

    num_primary_windings: Optional[int] = Field(
        description="Number of primary windings of the PowerTransformer"
    )
    num_secondary_windings: Optional[int] = Field(
        description="Number of secondary windings of the PowerTransformer"
    )
    vector_group: Optional[VectorGroup] = Field(
        description="Vector group of the PowerTransformer"
    )
    # TODO auto-transformer modelling
    is_auto: Optional[bool] = Field(
        default=False, description="Is this an auto-transformer"
    )

    @validator("num_primary_windings")
    def _at_least_one_primary(cls, v):
        if v and v < 1:
            raise ValueError("Every Transformer must have at least one primary winding")
        return v

    @validator("is_auto")
    def _autotransformer_windings(cls, v, values):
        total_windings = (
            values.get["num_primary_windings"] + values.get["num_secondary_windings"]
        )
        if v and total_windings != 1:
            raise ValueError(
                f"Auto-transformer must have exactly one winding. "
                f'{values["num_primary_windings"]} primary and {values["num_secondary_windings"]} secondary windings given.'
            )
        return v

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """This function also sets the default number of windings - putting this elsewhere makes
        pydantic not validate everything it's supposed to and makes me cry.
        """
        if values.get("num_primary_windings") is None:
            values["num_primary_windings"] = 1
        if values.get("num_secondary_windings") is None:
            values["num_secondary_windings"] = 1

        total_windings = values.get("num_primary_windings") + values.get(
            "num_secondary_windings"
        )

        return _set_up_electrical_ports(values, number_of_ports=total_windings)


class PV(ElectricalDomainObject):
    """PV array model"""

    commodity: Commodity = Field(default=Commodity.DC, description="DC Electricity")
    p_max: Optional[float] = Field(
        description="Nameplate capacity of solar PV system in kW"
    )
    v_max: Optional[float] = Field(description="Voltage at maximum power in V")
    p_coeff: Optional[float] = Field(
        description="Power output coefficient % of p_max, depends on installation parameters, age, dust etc"
    )
    efficiency: Optional[float] = Field(
        description="PV cells efficiency, percentage of input sunlight power is converted to electrical power"
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """PV array has 1 exporting DC Port."""
        values["commodity"] = "dc_electricity"
        return _set_up_electrical_ports(
            values, number_of_ports=1, flow_direction=PortFlow.Export
        )


class ElectricBattery(ElectricalDomainObject):
    """Electrical Battery model"""

    commodity: Commodity = Field(default=Commodity.DC, description="DC Electricity")
    capacity: Optional[float] = Field(description="Nominal (maximum) capacity in Ah")
    dod_limit: Optional[float] = Field(
        description="Maximum allowed (recommended) depth of discharge"
    )
    p_charge_max: Optional[float] = Field(description="Maximum charging power in kW")
    p_discharge_max: Optional[float] = Field(
        description="Maximum discharging power in kW"
    )
    charging_efficiency: Optional[float] = Field(
        description="Energy added to the battery divided by the energy used by the charger"
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Battery has 1 bidirectional DC Port."""
        values["commodity"] = "dc_electricity"
        return _set_up_electrical_ports(
            values, number_of_ports=1, flow_direction=PortFlow.Both
        )


class EV(ElectricBattery):
    """Electric Vehicle model.
    EV uses Electric Battery as a base class"""

    nominal_consumption: Optional[float] = Field(
        description="Nominal energy consumption kWh/km"
    )
