"""Definition of the base Electrical Domain Object and Electrical Port. Library of the Electrical Domain Assets
with relevant validators. Allowed commodities for Electrical Domain are AC and DC electricity
([Commodity.AC, Commodity.DC]).
"""

from typing import Dict, List, Literal, Optional

from pydantic import Field, NegativeFloat, NonNegativeFloat, PositiveFloat, PositiveInt, root_validator, validator

from mes.domain.base import Asset
from mes.domain.base import Connection as BaseConnection
from mes.domain.base import Port
from mes.domain.configuration import Commodity, EVChargeMode, Mobility, Phase, PortFlow, Units, VectorGroup, Wiring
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
    "EV",
    "EVCharger",
    "GasTurbine",
    "GridElectricBattery",
    "Hydro",
    "PumpedHydro",
    "PV",
    "PowerTransformer",
    "SolarFarm",
    "WindFarm",
]

# Commodities allowed for Electrical Domain objects
_allowed_commodities = [Commodity.AC, Commodity.DC]


def _set_up_electrical_ports(
    values: dict = {},
    number_of_ports: int = 1,
    flow_direction: PortFlow = PortFlow.Both,
    custom_ports: Optional[list] = None,
) -> Dict:
    """Create a list of ElectricalPorts for an Asset when not supplied by user.
    To be used with an Asset model root_validator.

    values: dictionary of a pydantic model attributes.
    number_of_ports: Number of Ports to create, default is one.
    flow_direction: Optional flow direction for the Ports.
    custom_ports: Custom List of Ports allowing greater flexibility for default port setup if required.
    """
    commodity = values.get("commodity", Commodity.AC)
    phases = values.get("phases", {Phase.UNKNOWN})  # All Ports' phases set to Asset's phases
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
    phases: set[Phase] = Field(
        default_factory=lambda: {Phase.UNKNOWN}, description="List of phases on the Port", min_items=1, max_items=4
    )

    @root_validator(allow_reuse=True)
    def _check_port_phases(cls, values: dict) -> dict:
        # DC ports can only ever have phases = Phase.Unknown
        if "commodity" in values and values["commodity"] is Commodity.DC:
            values["phases"] = {Phase.UNKNOWN}
        return values

    @validator("commodity", allow_reuse=True)
    def _commodity_is_allowed(cls, v: Commodity) -> Commodity:
        if v and v not in _allowed_commodities:
            raise ValueError("Commodity is not allowed")
        return v


class ElectricalDomainObject(Asset):
    """Abstract class for electrical domain objects. Includes common electrical attributes:
    phases, base voltage, and thermal ratings
    """

    commodity: Commodity = Field(default=Commodity.AC, description="Commodity of an asset")
    phases: set[Phase] = Field(
        default_factory=lambda: {Phase.UNKNOWN},
        description="Phase of an electrical asset",
        min_items=1,
        max_items=4,
    )
    v_base: Optional[tuple[PositiveFloat, Literal[Units.V]]] = Field(description="Base voltage of object in V")
    rating_va: Optional[tuple[PositiveFloat, Literal[Units.VA]]] = Field(
        description="Maximum rated apparent power capacity of asset in VA"
    )
    rating_a: Optional[tuple[PositiveFloat, Literal[Units.A]]] = Field(
        description="Maximum rated current of asset in A"
    )

    @validator("commodity", allow_reuse=True)
    def _commodity_is_allowed(cls, v: Commodity) -> Commodity:
        if v and v not in _allowed_commodities:
            raise ValueError("Commodity is not allowed")
        return v


class ElectricalConnection(BaseConnection):
    """Electrical Connection object that inherits from base.Connection. For electrical connection specific
    validation.
    """

    # TODO: Add phase permutation

    @root_validator(allow_reuse=True)
    def _check_port_phases_match(cls, values: dict) -> dict:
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

    length: Optional[tuple[PositiveFloat, Literal[Units.M]]] = Field(description="Line length in meters")
    impedance_r: Optional[tuple[PositiveFloat, Literal[Units.OHM]]] = Field(description="Resistance per unit length")
    impedance_x: Optional[tuple[PositiveFloat, Literal[Units.OHM]]] = Field(description="Reactance per unit length")
    impedance_r0: Optional[tuple[PositiveFloat, Literal[Units.OHM]]] = Field(
        description="Zero sequence resistance per unit length"
    )
    impedance_x0: Optional[tuple[PositiveFloat, Literal[Units.OHM]]] = Field(
        description="Zero sequence reactance per unit length"
    )
    p_max: Optional[tuple[PositiveFloat, Literal[Units.W]]] = Field(
        description="Nameplate capacity of the electrical line in W"
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user. Line has 2 Ports."""
        return _set_up_electrical_ports(values, number_of_ports=2)

    @validator("length")
    def _length_is_valid(
        cls, length: Optional[tuple[PositiveFloat, Literal[Units.M]]]
    ) -> Optional[tuple[PositiveFloat, Literal[Units.M]]]:
        """Expecting a single line length to be within 10cm 100km bounds"""
        if length and length[0] and not 0.10 <= round(length[0], 2) <= 100000.00:
            raise ValueError(f"Line length {length[0]} meters out of expected bounds 10cm-10km")
        return length


class ElectricalLoad(ElectricalDomainObject):
    """Model of electrical Load."""

    wiring: Optional[Wiring] = Field(description="Wiring configuration of the Load, Delta or Wye")
    s_nominal: Optional[tuple[ComplexTuple, Literal[Units.W]]] = Field(
        description="Nominal complex power of the Load. "
        "For multiphase loads represents total power across all phases."
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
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
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user. Bus will have at least 1 Port."""
        return _set_up_electrical_ports(values, number_of_ports=1)


class ElectricalGrid(ElectricalDomainObject):
    """Model of electrical Upstream Grid."""

    v_setpoint: Optional[tuple[PositiveFloat, Literal[Units.V]]] = Field(description="Setpoint (slack) voltage in V")

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Upstream bulk Grid has 1 Bidirectional Port."""
        return _set_up_electrical_ports(values, number_of_ports=1)


class ElectricalSource(ElectricalDomainObject):
    """Model of an abstract electrical Source with optional min and max power output."""

    v_setpoint: Optional[tuple[PositiveFloat, Literal[Units.V]]] = Field(description="Setpoint voltage in V")
    p_min_output: Optional[tuple[NonNegativeFloat, Literal[Units.W]]] = Field(
        description="Minimum active power output in W"
    )
    p_max_output: Optional[tuple[PositiveFloat, Literal[Units.W]]] = Field(
        description="Maximum active power output in W"
    )
    power_factor: Optional[float] = Field(description="Power factor of the Source", ge=0, le=1)

    @root_validator()
    def _check_p_min_less_than_p_max(cls, values: dict) -> dict:
        if values["p_min_output"] is not None and values["p_max_output"] is not None:
            if values["p_min_output"][0] > values["p_max_output"][0]:
                raise ValueError(
                    f"p_max_input {values['p_min_output'][0]} is greater than p_max_output "
                    f"{values['p_max_output'][0]}"
                )
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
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
    s_nominal: Optional[tuple[ComplexTuple, Literal[Units.W]]] = Field(
        description="Maximum complex power of the transformer. "
        "For multiphase loads represents total power across all phases."
    )
    v_nom: Optional[tuple[tuple[float, float], Literal[Units.V]]] = Field(
        description="Nominal voltage either side of the power transformer. "
        "For multiphase loads represents total power across all phases."
    )

    @root_validator(pre=True, allow_reuse=True)
    def _autotransformer_windings(cls, values: dict) -> dict:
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
    def _set_default_ports(cls, values: dict) -> dict:
        """This function also sets the default number of windings - putting this elsewhere makes
        pydantic not validate everything it's supposed to and makes me cry.
        """
        num_primary_windings: Optional[int] = values.get("num_primary_windings")
        num_secondary_windings: Optional[int] = values.get("num_secondary_windings")
        if num_primary_windings is None:
            values["num_primary_windings"] = num_primary_windings = 1
        if num_secondary_windings is None:
            values["num_secondary_windings"] = num_secondary_windings = 1

        total_windings = num_primary_windings + num_secondary_windings

        return _set_up_electrical_ports(values, number_of_ports=total_windings)


class PV(ElectricalDomainObject):
    """PV array model"""

    commodity: Commodity = Field(default=Commodity.DC, description="DC Electricity")
    p_max: Optional[tuple[PositiveFloat, Literal[Units.W]]] = Field(
        description="Nameplate capacity of solar PV system in W"
    )
    v_max: Optional[tuple[PositiveFloat, Literal[Units.V]]] = Field(description="Voltage at maximum power in V")
    p_coeff: Optional[float] = Field(
        description="Power output coefficient fraction of p_max, depends on installation parameters, age, dust etc",
        gt=0,
        le=1,
    )
    efficiency: Optional[float] = Field(
        description="PV cells efficiency, percentage of input sunlight power is converted to electrical power",
        gt=0,
        le=100,
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """PV array has 1 exporting DC Port."""
        values["commodity"] = Commodity.DC
        return _set_up_electrical_ports(values, number_of_ports=1, flow_direction=PortFlow.Export)


class SolarFarm(ElectricalDomainObject):
    """Solar farm model"""

    commodity: Commodity = Field(default=Commodity.AC, description="AC Electricity")
    p_max: Optional[tuple[PositiveFloat, Literal[Units.W]]] = Field(description="Nameplate capacity of solar farm in W")
    v_max: Optional[tuple[PositiveFloat, Literal[Units.V]]] = Field(description="Voltage at maximum power in V")
    p_coeff: Optional[float] = Field(
        description="Power output coefficient fraction of p_max, depends on installation parameters, age, dust etc",
        gt=0,
        le=1,
    )
    efficiency: Optional[float] = Field(
        description="PV cells efficiency, percentage of input sunlight power is converted to electrical power",
        gt=0,
        le=100,
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Solar farm has 1 exporting DC Port."""
        values["commodity"] = Commodity.AC
        return _set_up_electrical_ports(values, number_of_ports=1, flow_direction=PortFlow.Export)


class WindFarm(ElectricalDomainObject):
    """Wind farm model"""

    commodity: Commodity = Field(default=Commodity.AC, description="AC Electricity")
    p_max: Optional[tuple[PositiveFloat, Literal[Units.W]]] = Field(description="Nameplate capacity of wind farm in W")
    v_max: Optional[tuple[PositiveFloat, Literal[Units.V]]] = Field(description="Voltage at maximum power in V")
    p_coeff: Optional[float] = Field(
        description="Power output coefficient fraction of p_max, depends on installation parameters, age etc",
        gt=0,
        le=1,
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Wind farm has 1 exporting AC Port."""
        values["commodity"] = Commodity.AC
        return _set_up_electrical_ports(values, number_of_ports=1, flow_direction=PortFlow.Export)


class Hydro(ElectricalDomainObject):
    """Hydro facility model - Can only export"""

    commodity: Commodity = Field(default=Commodity.AC, description="AC Electricity")
    p_max: Optional[tuple[PositiveFloat, Literal[Units.W]]] = Field(
        description="Nameplate capacity of hydro facility in W"
    )
    v_max: Optional[tuple[PositiveFloat, Literal[Units.V]]] = Field(description="Voltage at maximum power in V")
    p_coeff: Optional[float] = Field(
        description="Power output coefficient fraction of p_max, depends on installation parameters, age etc",
        gt=0,
        le=1,
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Hydro facility has 1 exporting AC Port."""
        values["commodity"] = Commodity.AC
        return _set_up_electrical_ports(values, number_of_ports=1, flow_direction=PortFlow.Export)


class PumpedHydro(ElectricalDomainObject):
    """Pumped hydro facility model - can import and export"""

    commodity: Commodity = Field(default=Commodity.AC, description="AC Electricity")
    capacity: Optional[tuple[PositiveFloat, Literal[Units.Wh]]] = Field(description="Nominal (maximum) capacity in Ah")
    dod_limit: Optional[float] = Field(
        description="Maximum allowed/recommended percent depth of discharge", ge=0, le=100
    )
    p_charge_max: Optional[tuple[PositiveFloat, Literal[Units.W]]] = Field(description="Maximum charging power in W")
    p_discharge_max: Optional[tuple[NegativeFloat, Literal[Units.W]]] = Field(
        description="Maximum discharging power in W"
    )
    charging_efficiency: Optional[PositiveFloat] = Field(
        description="Energy added to the battery divided by the energy used by the charger"
    )
    discharging_efficiency: Optional[PositiveFloat] = Field(
        description="Energy added to the battery divided by the energy used by the charger"
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """PumpedHydro has 1 exporting AC Port."""
        values["commodity"] = Commodity.AC
        return _set_up_electrical_ports(values, number_of_ports=1, flow_direction=PortFlow.Both)


class ElectricBattery(ElectricalDomainObject):
    """Electrical Battery model, can import and export"""

    commodity: Commodity = Field(default=Commodity.DC, description="DC Electricity")
    capacity: Optional[tuple[PositiveFloat, Literal[Units.Wh]]] = Field(description="Nominal maximum capacity in Wh")
    dod_limit: Optional[float] = Field(
        description="Maximum allowed/recommended percent depth of discharge", ge=0, le=100
    )
    p_charge_max: Optional[tuple[PositiveFloat, Literal[Units.W]]] = Field(description="Maximum charging power in W")
    p_discharge_max: Optional[tuple[NegativeFloat, Literal[Units.W]]] = Field(
        description="Maximum discharging power in W"
    )
    charging_efficiency: Optional[PositiveFloat] = Field(
        description="Energy added to the battery divided by the energy used by the charger"
    )
    discharging_efficiency: Optional[PositiveFloat] = Field(
        description="Energy added to the battery divided by the energy used by the charger"
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user."""

        # Add the commodity here for _set_up_electrical_ports
        # The commodity is unavailable because we are running this root validator with pre=True
        # (which are forced to do to make sure the Battery has ports before any further validation)
        values["commodity"] = Commodity.DC
        return _set_up_electrical_ports(values, number_of_ports=1, flow_direction=PortFlow.Both)


class GridElectricBattery(ElectricalDomainObject):
    """Grid scale Electrical Battery model"""

    commodity: Commodity = Field(default=Commodity.AC, description="AC Electricity")
    capacity: Optional[tuple[PositiveFloat, Literal[Units.Wh]]] = Field(description="Nominal maximum capacity in Wh")
    dod_limit: Optional[float] = Field(
        description="Maximum allowed/recommended percent depth of discharge", ge=0, le=100
    )
    p_charge_max: Optional[tuple[PositiveFloat, Literal[Units.W]]] = Field(description="Maximum charging power in W")
    p_discharge_max: Optional[tuple[NegativeFloat, Literal[Units.W]]] = Field(
        description="Maximum discharging power in W"
    )
    charging_efficiency: Optional[PositiveFloat] = Field(
        description="Energy added to the battery divided by the energy used by the charger"
    )
    discharging_efficiency: Optional[PositiveFloat] = Field(
        description="Energy added to the battery divided by the energy used by the charger"
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user."""

        # Add the commodity here for _set_up_electrical_ports
        # The commodity is unavailable because we are running this root validator with pre=True
        # (which are forced to do to make sure the Battery has ports before any further validation)
        values["commodity"] = Commodity.AC
        return _set_up_electrical_ports(values, number_of_ports=1, flow_direction=PortFlow.Both)


class EV(ElectricalDomainObject):
    """Electric Vehicle model.
    EV uses Electric Battery as a base class"""

    commodity: Commodity = Field(default=Commodity.AC, description="AC Electricity")
    capacity: Optional[tuple[PositiveFloat, Literal[Units.Ah]]] = Field(description="Nominal (maximum) capacity in Ah")
    dod_limit: Optional[float] = Field(
        description="Maximum allowed/recommended percent depth of discharge", ge=0, le=100
    )
    p_charge_max: Optional[tuple[PositiveFloat, Literal[Units.W]]] = Field(description="Maximum charging power in W")
    p_discharge_max: Optional[tuple[NegativeFloat, Literal[Units.W]]] = Field(
        description="Maximum discharging power in W"
    )
    charging_efficiency: Optional[PositiveFloat] = Field(
        description="Energy added to the battery divided by the energy used by the charger"
    )
    discharging_efficiency: Optional[PositiveFloat] = Field(
        description="Energy added to the battery divided by the energy used by the charger"
    )
    nominal_consumption: Optional[tuple[PositiveFloat, Literal[Units.WhpM]]] = Field(
        description="Nominal energy consumption Wh/m"
    )
    charge_mode: EVChargeMode = Field(default=EVChargeMode.V0G, description="Charge mode of the EV")
    mobility: Mobility = Field(default=Mobility.Static, description="Is the asset topologically mobile or static.")

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user.

        EV by default has 1 AC ElectricalPort with flow allowed in both directions.

        This is a dumb way of doing this. See ElectricalBattery.
        TODO: Fix the above

        """
        return _set_up_electrical_ports(values, number_of_ports=1, flow_direction=PortFlow.Both)


class EVCharger(ElectricBattery):
    """EV Charger model"""

    charge_mode: EVChargeMode = Field(default=EVChargeMode.V0G, description="Charge mode of the charger")


class GasTurbine(ElectricalDomainObject):
    """Gas turbine facility model"""

    commodity: Commodity = Field(default=Commodity.AC, description="AC Electricity")
    p_max: Optional[tuple[PositiveFloat, Literal[Units.W]]] = Field(
        description="Nameplate capacity of gas turbine facility in W"
    )
    v_max: Optional[tuple[PositiveFloat, Literal[Units.V]]] = Field(description="Voltage at maximum power in V")
    p_coeff: Optional[float] = Field(
        description="Power output coefficient fraction of p_max, depends on installation parameters, age etc",
        gt=0,
        le=1,
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """GasTurbine has 1 exporting AC Port."""
        values["commodity"] = Commodity.AC
        return _set_up_electrical_ports(values, number_of_ports=1, flow_direction=PortFlow.Export)
