""" Definition of CommodityTransformer objects. CommodityTransformers have Ports of different Commodities.
"""

from typing import Literal, Optional

from pydantic import Field, NegativeFloat, NonNegativeFloat, PositiveFloat, root_validator, validator

from mes.domain import mappings
from mes.domain.base import Asset
from mes.domain.configuration import Commodity, Phase, PortFlow, Units
from mes.domain.electrical import ElectricalPort
from mes.domain.gas import GasPort
from mes.domain.hydro import HydroPort
from mes.domain.partitioning import DEFAULT_PARTITION, Partition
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

    @root_validator(pre=True, allow_reuse=True)
    def _check_p_min_less_than_p_max(cls, values: dict) -> dict:
        if ("min_input_power" in values) and ("max_input_power" in values):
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
        """Set commodity to AC and Thermal"""
        values["commodity"] = [Commodity.AC, Commodity.Thermal]
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _check_p_min_less_than_p_max(cls, values: dict) -> dict:
        if ("min_input_power" in values) and ("max_input_power" in values):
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

        Chiller by default has 1 importing ElectricalPort and 1 exporting ThermalPort."""
        if not values.get("ports", None):
            values["ports"] = [
                ElectricalPort(
                    commodity=Commodity.AC, flow_direction=PortFlow.Import, phases=values.get("phases", {Phase.UNKNOWN})
                ),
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
        """Set commodity to AC and Thermal"""
        values["commodity"] = [Commodity.AC, Commodity.Thermal]
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _check_p_min_less_than_p_max(cls, values: dict) -> dict:
        if ("min_input_power" in values) and ("max_input_power" in values):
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

        Heatpump by default has 1 importing ElectricalPort and 2 ThermalPorts."""
        if not values.get("ports", None):
            values["ports"] = [
                ElectricalPort(
                    commodity=Commodity.AC, flow_direction=PortFlow.Import, phases=values.get("phases", {Phase.UNKNOWN})
                ),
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
                PortType = mappings.commodity_to_port_type[_commodity]
                values["ports"].extend(
                    [
                        PortType(commodity=_commodity, flow_direction=PortFlow.Both),
                        PortType(commodity=_commodity, flow_direction=PortFlow.Both),
                    ]
                )
        return values


class PartitionedMultiCommodityBus(MultiCommodityBus):
    """A MultiCommodityBus in which commodity can be segregated into different partitions.

    Within a partition the net flow of each commodity is zero.
    Partitions can have the same commodity, with flows in one partition not affected by
    flows of the same commodity in other partitions.
    """

    partitions: dict[Partition, set[Commodity]] = Field(default_factory=dict)
    # partition_map: dict[Partition, list[Port]]

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user. Overrides the validator from MultiCommodityBus"""

        # Add ports if not already defined
        if not values.get("ports", None):
            # Use user defined partitions or if not defined create a default partition DEFAULT_PARTITION
            # with all allowed commodities
            partitions = values.get("partitions", None)
            values["partitions"] = partitions if partitions else {DEFAULT_PARTITION: set(_allowed_commodities)}

            # Create two bidirectional ports for each commodity respecting the partitions
            values["ports"] = []
            commodities = set()
            for partition_name, partition_commodities in values["partitions"].items():
                commodities.update(partition_commodities)
                for commodity in partition_commodities:
                    PortType = mappings.commodity_to_port_type[commodity]
                    values["ports"].extend(
                        [
                            PortType(commodity=commodity, flow_direction=PortFlow.Both, partition=partition_name),
                            PortType(commodity=commodity, flow_direction=PortFlow.Both, partition=partition_name),
                        ]
                    )

            # Update the list of commodity used by the above ports
            values["commodity"] = list(commodities)

        # Validate that ports and partitions are compatible
        for port in values["ports"]:
            if port.partition not in values["partitions"]:
                raise ValueError(f"Port '{port.name}' has a partition '{port.partition} not partitions.")
            if port.commodity not in values["partitions"][port.partition]:
                raise ValueError(
                    f"Port '{port.name} has a commodity not in partition '{values['partitions'][port.partition]}"
                )
            pass

        return values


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

        Inverter by default has 1 DC ElectricalPort and 1 AC Electrical Port with flows allowed in both directions.
        """
        if not values.get("ports", None):
            values["ports"] = [
                ElectricalPort(
                    commodity=Commodity.AC, flow_direction=PortFlow.Both, phases=values.get("phases", {Phase.UNKNOWN})
                ),
                ElectricalPort(commodity=Commodity.DC, flow_direction=PortFlow.Both),
            ]
        else:
            # We received custom ports from user
            # Ensure the phases of the ports match the phases on the Inverter
            # Though we need to prevent this from happening after the network builder has discarded the original ports
            if not values.get("discarded_default_ports", None):
                for port in values["ports"]:
                    if port.commodity == Commodity.AC:
                        values["phases"] = port.phases
        return values


class SimpleChiller(CommodityTransformerDomainObject):
    """A simple chiller model that uses predefined COP (coefficient of performance) values for cooling.

    Simple Chiller has one input electrical port, and one cooling_output (thermal Sink) thermal port.

    The conversion of input electrical energy to cooling output depends on provided nominal constant coefficient of
    performance (COP).
    """

    nominal_coefficient_of_performance: Optional[PositiveFloat] = Field(
        description="Nominal COP. Ratio of useful cooling provided to electrical energy consumed." "Unitless."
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

        Chiller by default has 1 importing ElectricalPort and 1 importing ThermalPort."""
        if not values.get("ports", None):
            values["ports"] = [
                ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Import),
                ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Import),
            ]
        return values


class ParameterisedChiller(CommodityTransformerDomainObject):
    """ParameterisedChiller is an input/output piecewise node, with a single set of input/output breakpoints
    representing chiller COP (Coefficient Of Performance = Output/Input=Cooling_delivered/Electricity_consumed) used
    for all time periods.
    """

    nominal_coefficient_of_performance: Optional[PositiveFloat] = Field(
        description="Nominal COP. Ratio of useful cooling provided to electrical energy consumed." "Unitless."
    )
    max_cooling_capacity: Optional[tuple[PositiveFloat, Literal[Units.WT]]] = Field(
        description="Maximum cooling output of the chiller (in Watt Thermal)."
    )
    partial_load_cop: Optional[dict[NonNegativeFloat, NonNegativeFloat]] = Field(
        default={
            0: 0,
            0.25: 0.8,
            0.5: 0.9,
            0.75: 1,
            1: 0.85,
        },
        description="Scaling factor for the nominal coefficient of performance depending on the partial load value."
        "Keys and values of this dictionary must be between 0 and 1, "
        "{partial_load_value(% of max cooling capacity): cop_scaling_factor(0-1)}",
    )
    temperature_dependent_cop: Optional[dict[float, NonNegativeFloat]] = Field(
        default={
            0: 0.7,
            10: 1,
            20: 0.5,
            30: 0.35,
            45: 0.2,
        },
        description="Scaling factor for the nominal coefficient of performance depending on the condenser"
        " side temperature value. Values of this dictionary must be between 0 and 1, "
        "{temperature(degree C): cop_scaling_factor(0-1)} ",
    )
    add_heat_rejection_port: Optional[bool] = Field(
        default=False,
        description="Add extra port for waste heat rejection tracking",
    )
    heat_rejection_coefficient: Optional[PositiveFloat] = Field(
        default=1,
        description="Heat rejection coefficient is ratio of cooling_delivered/heat_rejected",
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_commodity(cls, values: dict) -> dict:
        """Set commodity to AC Electricity and Thermal"""
        values["commodity"] = [Commodity.AC, Commodity.Thermal]
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user.

        ParameterisedChiller by default has 1 importing ElectricalPort and 1 importing ThermalPort.
        If add_heat_rejection_port set to True, additional exporting Thermal port is created for the waste heat.
        """
        if not values.get("ports", None):
            values["ports"] = [
                ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Import),
                ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Import, name="cooling_out_port"),
            ]
            if values.get("add_heat_rejection_port", False):
                values["ports"].append(
                    ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Export, name="heat_rejection_port")
                )
        return values

    @validator("partial_load_cop")
    def _check_partial_load_cop_values(
        cls, v: Optional[dict[PositiveFloat, PositiveFloat]]
    ) -> Optional[dict[PositiveFloat, PositiveFloat]]:
        if v:
            for _key, _value in v.items():
                if not 0 <= _key <= 1:
                    raise ValueError(
                        "All keys in partial load cop dictionary of ParameterisedChiller must be "
                        f"float values between 0 and 1,offending key {_key}"
                    )
                if not 0 <= _value <= 1:
                    raise ValueError(
                        "All values in partial load cop dictionary of ParameterisedChiller must be "
                        f"float values between 0 and 1,offending value {_value}"
                    )
        return v

    @validator("temperature_dependent_cop")
    def _check_temperature_dependent_cop_values(
        cls, v: Optional[dict[float, PositiveFloat]]
    ) -> Optional[dict[float, PositiveFloat]]:
        if v:
            for _key, _value in v.items():
                if not 0 <= _value <= 1:
                    raise ValueError(
                        "All values in  in temperature dependent cop dictionary of ParameterisedChiller "
                        f"must be float values between 0 and 1,offending value {_value} for the key {_key}"
                    )
        return v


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

        Chiller by default has 1 importing ElectricalPort and 1 bidirectional ThermalPort."""
        if not values.get("ports", None):
            values["ports"] = [
                ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Import),
                ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Both),
            ]
        return values


class ParameterisedHeatPump(CommodityTransformerDomainObject):
    """A Parameterised heat pump model.

    This model is different to simple heatpump model in that it uses piecewise linear partial load COP factor
    (coefficient of performance) and piecewise linear temperature COP factor to calculate actual values for heating
    and cooling at each step.

    HeatPumpTwoPipe has one input electrical port and one bidirectional thermal port.
    The heat pump can do heating or cooling, but not both simultaneously.
    """

    nominal_coefficient_of_performance_heating: Optional[PositiveFloat] = Field(
        description="Nominal coefficient of performance in heating mode COP = output/input. Unitless."
    )
    nominal_coefficient_of_performance_cooling: Optional[PositiveFloat] = Field(
        description="Nominal coefficient of performance in cooling mode COP = output/input. Unitless."
    )
    max_heating_capacity: Optional[tuple[PositiveFloat, Literal[Units.WT]]] = Field(
        description="Maximum cooling output of the heatpump (in Watt Thermal)."
    )
    max_cooling_capacity: Optional[tuple[PositiveFloat, Literal[Units.WT]]] = Field(
        description="Maximum cooling output of the heatpump (in Watt Thermal)."
    )
    partial_load_cop_heating: Optional[dict[NonNegativeFloat, NonNegativeFloat]] = Field(
        default={
            0: 0,
            0.25: 0.8,
            0.5: 0.9,
            0.75: 1,
            1: 0.85,
        },
        description="Scaling factor for the nominal coefficient of performance depending on the partial load value "
        "in heating mode. Keys and values of this dictionary must be between 0 and 1, "
        "{partial_load_value(% of max heating capacity): cop_scaling_factor(0-1)}",
    )
    partial_load_cop_cooling: Optional[dict[NonNegativeFloat, NonNegativeFloat]] = Field(
        default={
            0: 0,
            0.25: 0.8,
            0.5: 0.9,
            0.75: 1,
            1: 0.85,
        },
        description="Scaling factor for the nominal coefficient of performance depending on the partial load value "
        "in cooling mode. Keys and values of this dictionary must be between 0 and 1, "
        "{partial_load_value(% of max cooling capacity): cop_scaling_factor(0-1)}",
    )
    temperature_dependent_cop_heating: Optional[dict[float, NonNegativeFloat]] = Field(
        default={
            -10: 0.4,
            0: 0.6,
            10: 0.7,
            20: 0.9,
            30: 1,
            45: 1,
        },
        description="Scaling factor for the nominal coefficient of performance depending on the evaporator"
        " side temperature value in heating mode"
        "{temperature(degree C): cop_scaling_factor(0-1)} ",
    )
    temperature_dependent_cop_cooling: Optional[dict[float, NonNegativeFloat]] = Field(
        default={
            0: 0.7,
            10: 1,
            20: 0.5,
            30: 0.35,
            45: 0.2,
        },
        description="Scaling factor for the nominal coefficient of performance depending on the condenser"
        " side temperature value in cooling mode, {temperature(degree C): cop_scaling_factor(0-1)} ",
    )
    add_heat_intake_rejection_port: Optional[bool] = Field(
        default=False,
        description="Add extra port for heat intake and waste heat rejection tracking",
    )
    heat_intake_rejection_coefficient: Optional[PositiveFloat] = Field(
        default=1,
        description="Heat intake coefficient  = heating_delivered_to_load/heat_intake_from_source."
        "Heat rejection coefficient = cooling_delivered_to_load/heat_rejected_to_source (environment)",
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_commodity(cls, values: dict) -> dict:
        """Set commodity to AC Electricity and Thermal"""
        values["commodity"] = [Commodity.AC, Commodity.Thermal]
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user.

        ParameterisedHeatPump by default has 1 importing ElectricalPort and bidirectional ThermalPort.
        If add_heat_rejection_port set to True, additional bidirectional Thermal port is created.
        """
        if not values.get("ports", None):
            values["ports"] = [
                ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Import),
                ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Both, name="heating_out_port"),
            ]
            if values.get("add_heat_intake_rejection_port", False):
                values["ports"].append(
                    ThermalPort(
                        name="heat_intake_rejection_port", commodity=Commodity.Thermal, flow_direction=PortFlow.Both
                    )
                )
        return values

    @validator("partial_load_cop_heating")
    def _check_partial_load_cop_values_heating(
        cls, v: Optional[dict[PositiveFloat, PositiveFloat]]
    ) -> Optional[dict[PositiveFloat, PositiveFloat]]:
        if v:
            for _key, _value in v.items():
                if not 0 <= _key <= 1:
                    raise ValueError(
                        "All keys in partial load cop (heating) dictionary of ParameterisedHeatPump must be "
                        f"float values between 0 and 1,offending key {_key}"
                    )
                if not 0 <= _value <= 1:
                    raise ValueError(
                        "All values in partial load cop (heating) dictionary of ParameterisedHeatPump must be "
                        f"float values between 0 and 1,offending value {_value}"
                    )
        return v

    @validator("partial_load_cop_cooling")
    def _check_partial_load_cop_values_cooling(
        cls, v: Optional[dict[PositiveFloat, PositiveFloat]]
    ) -> Optional[dict[PositiveFloat, PositiveFloat]]:
        if v:
            for _key, _value in v.items():
                if not 0 <= _key <= 1:
                    raise ValueError(
                        "All keys in partial load cop (cooling) dictionary of ParameterisedHeatPump must be "
                        f"float values between 0 and 1,offending key {_key}"
                    )
                if not 0 <= _value <= 1:
                    raise ValueError(
                        "All values in partial load cop (cooling) dictionary of ParameterisedHeatPump must be "
                        f"float values between 0 and 1,offending value {_value}"
                    )
        return v

    @validator("temperature_dependent_cop_heating")
    def _check_temperature_dependent_cop_values_heating(
        cls, v: Optional[dict[float, PositiveFloat]]
    ) -> Optional[dict[float, PositiveFloat]]:
        if v:
            for _key, _value in v.items():
                if not 0 <= _value <= 1:
                    raise ValueError(
                        "All values in  in temperature dependent cop (heating) dictionary of ParameterisedHeatPump"
                        f"must be float values between 0 and 1,offending value {_value} for the key {_key}"
                    )
        return v

    @validator("temperature_dependent_cop_cooling")
    def _check_temperature_dependent_cop_values_cooling(
        cls, v: Optional[dict[float, PositiveFloat]]
    ) -> Optional[dict[float, PositiveFloat]]:
        if v:
            for _key, _value in v.items():
                if not 0 <= _value <= 1:
                    raise ValueError(
                        "All values in  in temperature dependent cop (cooling) dictionary of ParameterisedHeatPump "
                        f"must be float values between 0 and 1,offending value {_value} for the key {_key}"
                    )
        return v


class SimpleGasBoiler(CommodityTransformerDomainObject):
    """Representation of a Gas Boiler.

    This Node models a boiler that converts gas to heat at a fixed coefficient of performance (COP)
    """

    coefficient_of_performance: Optional[PositiveFloat] = Field(
        description="Coefficient of Performance, representing output/input energy ratio. Unitless."
    )
    start_up_coefficient_of_performance: Optional[PositiveFloat] = Field(
        description="Coefficient of Performance at the start-up. Unitless."
    )

    min_input: Optional[tuple[PositiveFloat, Literal[Units.JPS]]] = Field(
        description="Minimum gas flow input of the boiler (in Joules per second)."
    )
    max_input: Optional[tuple[PositiveFloat, Literal[Units.JPS]]] = Field(
        description="Maximum gas flow inputt of the boiler (in Joules per second)."
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_commodity(cls, values: dict) -> dict:
        """Set commodity to Gas and Thermal"""
        values["commodity"] = [Commodity.Gas, Commodity.Thermal]
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _check_input_min_less_than_input_max(cls, values: dict) -> dict:
        if ("min_input" in values) and ("max_input" in values):
            if values["min_input"] is not None and values["max_input"] is not None:
                if values["min_input"][0] > values["max_input"][0]:
                    raise ValueError(
                        f"min_input {values['min_input'][0]} is greater than max_input " f"{values['max_input'][0]}"
                    )
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _check_start_up_cop_less_than_fixed_cop(cls, values: dict) -> dict:
        if ("coefficient_of_performance" in values) and ("start_up_coefficient_of_performance" in values):
            if (
                values["coefficient_of_performance"] is not None
                and values["start_up_coefficient_of_performance"] is not None
            ):
                if values["start_up_coefficient_of_performance"] > values["coefficient_of_performance"]:
                    raise ValueError(
                        f"start_up_coefficient_of_performance {values['start_up_coefficient_of_performance']} "
                        "is greater than coefficient_of_performance "
                        f"{values['coefficient_of_performance']}"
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


class HydroTurbine(CommodityTransformerDomainObject):
    """Representation of a hydro turbine. Can only generate electricity, it cannot pump water up a gravity potential.

    This Node models a turbine that converts water flow to electricity at a fixed coefficient of performance (COP)
    """

    coefficient_of_performance: Optional[PositiveFloat] = Field(
        description="Coefficient of Performance, representing output/input energy ratio. Unitless."
    )

    start_up_coefficient_of_performance: Optional[PositiveFloat] = Field(
        description="Coefficient of Performance at the start-up. Unitless."
    )

    min_water_input: Optional[tuple[NonNegativeFloat, Literal[Units.M3pS]]] = Field(
        description="Minimum water flow input of the boiler (in m^3 per second)."
    )
    max_water_input: Optional[tuple[PositiveFloat, Literal[Units.M3pS]]] = Field(
        description="Maximum gas flow input of the boiler (in m^3 per second)."
    )
    max_power_output: Optional[tuple[PositiveFloat, Literal[Units.W]]] = Field(
        description="Maximum electrical power output of the hydro turbine (in W)."
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_commodity(cls, values: dict) -> dict:
        """Set commodity to Gas and Thermal"""
        values["commodity"] = [Commodity.Water, Commodity.AC]
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _check_input_min_less_than_input_max(cls, values: dict) -> dict:
        if ("min_water_input" in values) and ("max_water_input" in values):
            if values["min_water_input"] is not None and values["max_water_input"] is not None:
                if values["min_water_input"][0] > values["max_water_input"][0]:
                    raise ValueError(
                        f"min_water_input {values['min_water_input'][0]} is greater than max_water_input " f"{values['max_water_input'][0]}"
                    )
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _check_start_up_cop_less_than_fixed_cop(cls, values: dict) -> dict:
        if ("coefficient_of_performance" in values) and ("start_up_coefficient_of_performance" in values):
            if (
                values["coefficient_of_performance"] is not None
                and values["start_up_coefficient_of_performance"] is not None
            ):
                if values["start_up_coefficient_of_performance"] > values["coefficient_of_performance"]:
                    raise ValueError(
                        f"start_up_coefficient_of_performance {values['start_up_coefficient_of_performance']} "
                        "is greater than coefficient_of_performance "
                        f"{values['coefficient_of_performance']}"
                    )
        return values

    #TODO: Add check for 0 <= CoPs <= 1

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user.

        HydroReversibleTurbine by default has 1 Import HydroPort, 1 Export HydroPort and 1 AC Electricity Port."""
        if not values.get("ports", None):
            values["ports"] = [
                HydroPort(commodity=Commodity.Water, flow_direction=PortFlow.Import),
                HydroPort(commodity=Commodity.Water, flow_direction=PortFlow.Export),
                ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Export),
            ]
        return values


class HydroReversibleTurbine(CommodityTransformerDomainObject):
    """Representation of a hydro turbine. Can generate electricity and pump water up a gravity potential.

    This Node models a turbine that converts water flow to electricity at a fixed coefficient of performance (COP)
    """

    generation_coefficient_of_performance: Optional[PositiveFloat] = Field(
        description="Coefficient of Performance, representing output/input energy ratio for electricity generation. "
                    "Unitless."
    )

    pumping_coefficient_of_performance: Optional[PositiveFloat] = Field(
        description="Coefficient of Performance, representing output/input energy ratio for pumping. Unitless."
    )

    start_up_generation_coefficient_of_performance: Optional[PositiveFloat] = Field(
        description="Coefficient of Performance at the start-up of electricity generation. Unitless."
    )

    start_up_pumping_coefficient_of_performance: Optional[PositiveFloat] = Field(
        description="Coefficient of Performance at the start-up of pumping. Unitless."
    )

    min_water_input: Optional[tuple[NonNegativeFloat, Literal[Units.M3pS]]] = Field(
        description="Minimum water flow input of the boiler (in m^3 per second)."
    )

    max_water_input: Optional[tuple[PositiveFloat, Literal[Units.M3pS]]] = Field(
        description="Maximum gas flow input of the boiler (in m^3 per second)."
    )

    max_electrical_input: Optional[tuple[PositiveFloat, Literal[Units.W]]] = Field(
        description="Minimum water flow input of the boiler (in m^3 per second)."
    )

    max_electrical_output: Optional[tuple[PositiveFloat, Literal[Units.W]]] = Field(
        description="Maximum gas flow input of the boiler (in m^3 per second)."
    )

    @root_validator(pre=True, allow_reuse=True)
    def _set_commodity(cls, values: dict) -> dict:
        """Set commodity to Gas and Thermal"""
        values["commodity"] = [Commodity.Water, Commodity.AC]
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _check_input_min_less_than_input_max(cls, values: dict) -> dict:
        if ("min_water_input" in values) and ("max_water_input" in values):
            if values["min_water_input"] is not None and values["max_water_input"] is not None:
                if values["min_water_input"][0] > values["max_water_input"][0]:
                    raise ValueError(
                        f"min_water_input {values['min_water_input'][0]} is greater than max_water_input " f"{values['max_water_input'][0]}"
                    )
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _check_start_up_pumping_cop_less_than_fixed_cop(cls, values: dict) -> dict:
        if ("pumping_coefficient_of_performance" in values) and ("start_up_pumping_coefficient_of_performance" in values):
            if (
                values["pumping_coefficient_of_performance"] is not None
                and values["start_up_pumping_coefficient_of_performance"] is not None
            ):
                if values["start_up_pumping_coefficient_of_performance"] > values["pumping_coefficient_of_performance"]:
                    raise ValueError(
                        f"start_up_pumping_coefficient_of_performance {values['start_up_pumping_coefficient_of_performance']} "
                        "is greater than pumping_coefficient_of_performance "
                        f"{values['coefficient_of_pumping_performance']}"
                    )
        return values

    @root_validator(pre=True, allow_reuse=True)
    def _check_start_up_generation_cop_less_than_fixed_cop(cls, values: dict) -> dict:
        if ("generation_coefficient_of_performance" in values) and ("start_up_generation_coefficient_of_performance" in values):
            if (
                values["generation_coefficient_of_performance"] is not None
                and values["start_up_generation_coefficient_of_performance"] is not None
            ):
                if values["start_up_generation_coefficient_of_performance"] > values["generation_coefficient_of_performance"]:
                    raise ValueError(
                        f"start_up_generation_coefficient_of_performance {values['start_up_generation_coefficient_of_performance']} "
                        "is greater than generation_coefficient_of_performance "
                        f"{values['coefficient_of_generation_performance']}"
                    )
        return values
    #TODO: Add check for 0 <= CoPs <= 1

    @root_validator(pre=True, allow_reuse=True)
    def _set_default_ports(cls, values: dict) -> dict:
        """Set up default ports if not provided by user.

        HydroReversibleTurbine by default has 2 Both HydroPorts and 1 AC Electricity Port."""
        if not values.get("ports", None):
            values["ports"] = [
                HydroPort(commodity=Commodity.Water, flow_direction=PortFlow.Both),
                HydroPort(commodity=Commodity.Water, flow_direction=PortFlow.Both),
                ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Both),
            ]
        return values

