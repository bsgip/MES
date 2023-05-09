""" Definition of the base Electrical Domain Object and Electrical Port. Library of the Electrical Domain Assets
with relevant validators. Allowed commodities for Electrical Domain are AC and DC electricity
([Commodity.AC, Commodity.DC]).
"""
from typing import Dict, List, Optional

from pydantic import Field, PositiveFloat, PositiveInt, confloat, conlist, root_validator, validator, NonNegativeFloat

from mes.domain.base import Asset
from mes.domain.base import Connection as BaseConnection
from mes.domain.base import Port
from mes.domain.configuration import Commodity, Phase, PortFlow, Units, VectorGroup, Wiring
from mes.domain.custom_types import ComplexTuple

__all__ = [
    "ElectricalPort",
    "ElectricalDomainObject",
    "ElectricalConnection",
    "ElectricalLine",
    "ElectricBattery",
    "ElectricalGrid",
    "ElectricalLoad",
    "ElectricalBus",
    "PV",
    "PowerTransformer",
]

# Commodities allowed for Electrical Domain objects
_allowed_commodities = [Commodity.AC, Commodity.DC]


def _set_up_electrical_ports(
    values: dict = {}, number_of_ports: int = 1, flow_direction: PortFlow = PortFlow.Both, custom_ports: list = None
) -> Dict:
    """Create a list of ElectricalPorts for an Asset when not supplied by user.
    To be used with an Asset model root_validator.

    values: dictionary of a pydantic model attributes.
    number_of_ports: Number of Ports to create, default is one.
    flow_direction: Optional flow direction for the Ports.
    custom_ports: Custom List of Ports allowing greater flexibility for default port setup if required.
    """
    commodity = values.get("commodity", Commodity.AC)
    phases = values.get("phases", None)  # All Ports' phases set to Asset's phases
    if not values.get("ports", None):
        if custom_ports:
            values["ports"] = custom_ports
        else:
            values["ports"] = [
                ElectricalPort(commodity=commodity, flow_direction=flow_direction, phases=phases)
                for i in range(number_of_ports)
            ]
    return values


class ElectricalPort(Port):
    """Electrical Port model, allows to include phases for detailed modelling"""

    commodity: Commodity = Field(default=Commodity.AC, description="Commodity of the Port")
    phases: conlist(Phase, min_items=1, max_items=4) = Field(default=None, description="List of phases on the Port")


class ElectricalDomainObject(Asset):
    """Abstract class for electrical domain objects. Includes common electrical attributes:
    phases, base voltage, and thermal ratings
    """

    commodity: Commodity = Field(default=Commodity.AC, description="Commodity of an asset")
    phases: conlist(Phase, min_items=1, max_items=4) = Field(default=None, description="Phase of an electrical asset")
    v_base: Optional[tuple[PositiveFloat, Units]] = Field(description="Base voltage of object in V")
    rating_va: Optional[tuple[PositiveFloat, Units]] = Field(
        description="Maximum rated apparent power capacity of asset in VA"
    )
    rating_a: Optional[tuple[PositiveFloat, Units]] = Field(description="Maximum rated current of asset in A")

    @validator("commodity", allow_reuse=True)
    def _commodity_is_allowed(cls, v):
        if v and v not in _allowed_commodities:
            raise ValueError("Commodity is not allowed")
        return v

    @validator("v_base", allow_reuse=True)
    def _v_base_units_is_v(cls, v):
        if v and v[1] != Units.V:
            raise ValueError("v_base units is not V (Units.V)")
        return v

    @validator("rating_va", allow_reuse=True)
    def _rating_va_units_is_va(cls, v):
        if v and v[1] != Units.VA:
            raise ValueError("rating_va unit is not VA (Units.VA)")
        return v

    @validator("rating_a", allow_reuse=True)
    def _rating_a_units_is_a(cls, v):
        if v and v[1] != Units.A:
            raise ValueError("rating_a units is not A (Units.A)")
        return v


class ElectricalConnection(BaseConnection):
    """Electrical Connection object that inherits from base.Connection. For electrical connection specific
    validation.
    """

    # TODO: Add phase permutation

    @root_validator(allow_reuse=True)
    def _check_port_phases_match(cls, values):
        """
        Check that intersection of phase sets on Connection ports is not empty.
        Only when phases on both ports are defined.
        """
        if values["p1"].phases and values["p2"].phases:
            if not len(set(values["p1"].phases).intersection(set(values["p2"].phases))):
                raise ValueError(
                    f"There are no matching phases between Connection ports p1 {values['p1'].phases} "
                    f"and p2 {values['p2'].phases}."
                )
        return values


class ElectricalLine(ElectricalDomainObject):
    """Representation of an electrical conductor"""

    length: Optional[tuple[PositiveFloat, Units]] = Field(description="Line length in meters")
    impedance_r: Optional[tuple[PositiveFloat, Units]] = Field(description="Resistance per unit length")
    impedance_x: Optional[tuple[PositiveFloat, Units]] = Field(description="Reactance per unit length")
    impedance_r0: Optional[tuple[PositiveFloat, Units]] = Field(description="Zero sequence resistance per unit length")
    impedance_x0: Optional[tuple[PositiveFloat, Units]] = Field(description="Zero sequence reactance per unit length")

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. Line has 2 Ports."""
        return _set_up_electrical_ports(values, number_of_ports=2)

    @validator("length")
    def _length_is_valid(cls, length):
        """Expecting a single line length to be within 10cm 100km bounds"""
        if length[0] and not 0.10 <= round(length[0], 2) <= 100000.00:
            raise ValueError(f"Line length {length[0]} meters out of expected bounds 10cm-10km")
        return length

    @validator("length", allow_reuse=True)
    def _length_units_is_m(cls, v):
        if v and v[1] != Units.M:
            raise ValueError("length unit is not m (Units.M)")
        return v

    @validator("impedance_x", allow_reuse=True)
    def _impedance_x_units_is_ohm(cls, v):
        if v and v[1] != Units.OHM:
            raise ValueError("impedance_x unit is not ohm (Units.OHM)")
        return v

    @validator("impedance_r0", allow_reuse=True)
    def _impedance_r0_units_is_ohm(cls, v):
        if v and v[1] != Units.OHM:
            raise ValueError("impedance_r0 unit is not ohm (Units.OHM)")
        return v

    @validator("impedance_x0", allow_reuse=True)
    def _impedance_x0_units_is_ohm(cls, v):
        if v and v[1] != Units.OHM:
            raise ValueError("impedance_x0 unit is not ohm (Units.OHM)")
        return v


class ElectricalLoad(ElectricalDomainObject):
    """Model of electrical Load."""

    wiring: Optional[Wiring] = Field(description="Wiring configuration of the Load, Delta or Wye")
    s_nominal: Optional[tuple[ComplexTuple, Units]] = Field(
        description="Nominal complex power of the Load. "
        "For multiphase loads represents total power across all phases."
    )

    @validator("s_nominal", allow_reuse=True)
    def _s_nominal_units_is_w(cls, v):
        if v and v[1] != Units.W:
            raise ValueError("s_nominal units is not W (Units.W)")
        return v

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. Load has 1 importing Port."""
        return _set_up_electrical_ports(values, number_of_ports=1, flow_direction=PortFlow.Import)


class ElectricalBus(ElectricalDomainObject):
    """Model of electrical Bus Junction."""

    customer_ids: Optional[List[str]] = Field(
        default=None,
        description="List of Customer IDs (such as NMI) connected to the Bus,"
        " for Buses representing a Connection Point",
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Set up default ports if not provided by user. Bus will have at least 1 Port."""
        return _set_up_electrical_ports(values, number_of_ports=1)


class ElectricalGrid(ElectricalDomainObject):
    """Model of electrical Upstream Grid."""

    v_setpoint: Optional[tuple[PositiveFloat, Units]] = Field(description="Setpoint (slack) voltage in V")

    @validator("v_setpoint", allow_reuse=True)
    def _v_setpoint_units_is_v(cls, v):
        if v and v[1] != Units.V:
            raise ValueError("v_setpoint units is not V (Units.V)")
        return v

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Upstream bulk Grid has 1 Bidirectional Port."""
        return _set_up_electrical_ports(values, number_of_ports=1)


class ElectricalSource(ElectricalDomainObject):
    """Model of an abstract electrical Source with optional min and max power output."""

    v_setpoint: Optional[tuple[PositiveFloat, Units]] = Field(description="Setpoint voltage in V")
    p_min_output: Optional[tuple[NonNegativeFloat, Units]] = Field(description="Minimum active power output in W")
    p_max_output: Optional[tuple[PositiveFloat, Units]] = Field(description="Maximum active power output in W")
    power_factor: Optional[confloat(ge=0, le=1)] = Field(description="Power factor of the Source")

    @validator("v_setpoint", allow_reuse=True)
    def _v_setpoint_units_is_v(cls, v):
        if v and v[1] != Units.V:
            raise ValueError("v_setpoint units is not V (Units.V)")
        return v

    @validator("p_min_output", allow_reuse=True)
    def _p_min_output_units_is_w(cls, v):
        if v and v[1] != Units.W:
            raise ValueError("p_min_output units is not W (Units.W)")
        return v

    @validator("p_max_output", allow_reuse=True)
    def _p_max_output_units_is_w(cls, v):
        if v and v[1] != Units.W:
            raise ValueError("p_max_output units is not W (Units.W)")
        return v

    @root_validator(pre=True, allow_reuse=True)
    def _check_p_min_less_than_p_max(cls, values):
        if ("p_min_output" in values) and ("p_max_output" in values):
            if values["p_min_output"][0] > values["p_max_output"][0]:
                raise ValueError(
                    f"p_max_input {values['p_min_output'][0]} is greater than p_max_output "
                    f"{values['p_max_output'][0]}"
                )
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Electrical Source has 1 Exporting Port."""
        return _set_up_electrical_ports(values, number_of_ports=1, flow_direction=PortFlow.Export)


class PowerTransformer(ElectricalDomainObject):
    """PowerTransformer model"""

    # TODO: more work needed on windings and validators

    num_primary_windings: Optional[PositiveInt] = Field(
        description="Number of primary windings of the PowerTransformer"
    )
    num_secondary_windings: Optional[int] = Field(description="Number of secondary windings of the PowerTransformer")
    vector_group: Optional[VectorGroup] = Field(description="Vector group of the PowerTransformer")
    # TODO auto-transformer modelling
    is_auto: Optional[bool] = Field(default=False, description="Is this an auto-transformer")

    @root_validator(pre=True, allow_reuse=True)
    def _autotransformer_windings(cls, values):
        if ("is_auto" in values) and values["is_auto"]:
            if ("num_primary_windings" in values) and ("num_secondary_windings" in values):
                total_windings = values["num_primary_windings"] + values["num_secondary_windings"]
                if total_windings != 1:
                    raise ValueError(
                        f"Auto-transformer must have exactly one winding. "
                        f'{values["num_primary_windings"]} primary and {values["num_secondary_windings"]} '
                        f"secondary windings given."
                    )
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """This function also sets the default number of windings - putting this elsewhere makes
        pydantic not validate everything it's supposed to and makes me cry.
        """
        if values.get("num_primary_windings") is None:
            values["num_primary_windings"] = 1
        if values.get("num_secondary_windings") is None:
            values["num_secondary_windings"] = 1

        total_windings = values.get("num_primary_windings") + values.get("num_secondary_windings")

        return _set_up_electrical_ports(values, number_of_ports=total_windings)


class PV(ElectricalDomainObject):
    """PV array model"""

    commodity: Commodity = Field(default=Commodity.DC, description="DC Electricity")
    p_max: Optional[tuple[PositiveFloat, Units]] = Field(description="Nameplate capacity of solar PV system in W")
    v_max: Optional[tuple[PositiveFloat, Units]] = Field(description="Voltage at maximum power in V")
    p_coeff: Optional[confloat(gt=0, le=1)] = Field(
        description="Power output coefficient fraction of p_max, depends on installation parameters, age, dust etc"
    )
    efficiency: Optional[confloat(gt=0, le=100)] = Field(
        description="PV cells efficiency, percentage of input sunlight power is converted to electrical power"
    )

    @validator("p_max", allow_reuse=True)
    def _p_max_units_is_w(cls, v):
        if v and v[1] != Units.W:
            raise ValueError("p_max units is not W (Units.W)")
        return v

    @validator("v_max", allow_reuse=True)
    def _v_max_units_is_v(cls, v):
        if v and v[1] != Units.V:
            raise ValueError("v_max_output units is not V (Units.V)")
        return v

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """PV array has 1 exporting DC Port."""
        values["commodity"] = "dc_electricity"
        return _set_up_electrical_ports(values, number_of_ports=1, flow_direction=PortFlow.Export)


class ElectricBattery(ElectricalDomainObject):
    """Electrical Battery model"""

    commodity: Commodity = Field(default=Commodity.DC, description="DC Electricity")
    capacity: Optional[tuple[PositiveFloat, Units]] = Field(description="Nominal (maximum) capacity in Ah")
    dod_limit: Optional[confloat(ge=0, le=100)] = Field(description="Maximum allowed/recommended depth of discharge")
    p_charge_max: Optional[tuple[PositiveFloat, Units]] = Field(description="Maximum charging power in W")
    p_discharge_max: Optional[tuple[PositiveFloat, Units]] = Field(description="Maximum discharging power in W")
    charging_efficiency: Optional[PositiveFloat] = Field(
        description="Energy added to the battery divided by the energy used by the charger"
    )

    @validator("capacity", allow_reuse=True)
    def _capacity_units_is_ah(cls, v):
        if v and v[1] != Units.Ah:
            raise ValueError("capacity units is not Ah (Units.Ah)")
        return v

    @validator("p_charge_max", allow_reuse=True)
    def _p_charge_max_units_is_w(cls, v):
        if v and v[1] != Units.W:
            raise ValueError("p_charge_max units is not W (Units.W)")
        return v

    @validator("p_discharge_max", allow_reuse=True)
    def _p_discharge_max_units_is_w(cls, v):
        if v and v[1] != Units.W:
            raise ValueError("p_discharge_max units is not W (Units.W)")
        return v

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values):
        """Battery has 1 bidirectional DC Port."""
        values["commodity"] = "dc_electricity"
        return _set_up_electrical_ports(values, number_of_ports=1, flow_direction=PortFlow.Both)


class EV(ElectricBattery):
    """Electric Vehicle model.
    EV uses Electric Battery as a base class"""

    nominal_consumption: Optional[tuple[PositiveFloat, Units]] = Field(description="Nominal energy consumption Wh/m")

    @validator("nominal_consumption", allow_reuse=True)
    def _p_max_units_is_whpm(cls, v):
        if v and v[1] != Units.WhpM:
            raise ValueError("p_max units is not Wh/m (Units.WhpM)")
        return v
