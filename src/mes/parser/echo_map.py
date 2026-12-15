from typing import Callable, Dict, Type, Union
from warnings import warn

from echo.configuration import EVChargeMode, FlowConstraint, Flows
from echo.configuration import Units as EchoUnits
from echo.models.agnostic import AggregationNode as EchoAggregationNode
from echo.models.agnostic import FlexPort as EchoFlexPort
from echo.models.agnostic import FlexSink as EchoFlexSink
from echo.models.agnostic import FlexSource as EchoFlexSource
from echo.models.agnostic import (
    MultiCommodityTellegenNode as EchoMultiCommodityTellegenNode,
)
from echo.models.agnostic import OffOrConstrainedPort as EchoOffOrConstrainedPort
from echo.models.agnostic import (
    PartitionedMultiCommodityTellegenNode as EchoPartitionedMultiCommodityTellegenNode,
)
from echo.models.agnostic import Sink as EchoSink
from echo.models.agnostic import Source as EchoSource
from echo.models.agnostic import (
    TellegenNode,
)
from echo.models.agnostic import ThreeWayValveNode as EchoThreeWayValveNode
from echo.models.base import Edge, Node, OptimisationGraph
from echo.models.electrical import EV as EchoEV
from echo.models.electrical import EVV0G as EchoEVV0G
from echo.models.electrical import EVV1G as EchoEVV1G
from echo.models.electrical import EVV2G as EchoEVV2G
from echo.models.electrical import ElectricalDemand, ElectricalGeneration
from echo.models.electrical import ElectricalPort as EchoElectricalPort
from echo.models.electrical import ElectricalStorage
from echo.models.electrical import EVWithProfile as EchoEVWithProfile
from echo.models.electrical import Inverter as EchoInverter
from echo.models.gas import FixedGasPort as EchoFixedGasPort
from echo.models.gas import FlexGasPort as EchoFlexGasPort
from echo.models.gas import GasBoilerFixedCOP as EchoGasBoiler
from echo.models.thermal import ParameterisedChiller as EchoParameterisedChiller
from echo.models.thermal import ParameterisedHeatPump as EchoParameterisedHeatPump
from echo.models.thermal import SimpleChiller as EchoSimpleChiller
from echo.models.thermal import SimpleHeatPump as EchoSimpleHeatPump
from echo.models.thermal import ThermalStorage as EchoThermalStorage

from mes.domain.base import Asset, Connection
from mes.domain.commodity_transformer import (
    Inverter,
    MultiCommodityBus,
    ParameterisedChiller,
    ParameterisedHeatPump,
    PartitionedMultiCommodityBus,
    SimpleChiller,
    SimpleGasBoiler,
    SimpleHeatPump,
)
from mes.domain.configuration import Commodity, PortFlow
from mes.domain.electrical import (
    EV,
    PV,
    ElectricalBus,
    ElectricalGrid,
    ElectricalLine,
    ElectricalLoad,
    ElectricalSource,
    ElectricBattery,
    PowerTransformer,
)
from mes.domain.gas import GasGrid, GasLoad, GasSource
from mes.domain.thermal import (
    HeatAggregationNode,
    HeatingDemand,
    HeatingSource,
    SimpleThermalStorage,
    ThermalBus,
    ThermalThreeWayValve,
)


def map_electrical_bus(mes_object: ElectricalBus) -> Union[Node, TellegenNode]:
    # A node needs at least two ports to be a functional tellegen node. If the electrical bus only has one port,
    # instantiate a Node, instead of a TellegenNode
    if len(mes_object.ports) == 1:
        echo_object = Node(
            node_name=mes_object.name,
            uid=mes_object.uid,
        )
    elif len(mes_object.ports) > 1:
        echo_object = TellegenNode(
            node_name=mes_object.name,
            uid=mes_object.uid,
        )

    # For each MES port on the MES node, get the equivalent echo port and add it to the echo node
    for mes_port in mes_object.ports:
        echo_object.ports[mes_port.name] = EchoElectricalPort(
            port_name=mes_port.name,
            uid=mes_port.uid,
            flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
        )

    return echo_object


def map_electrical_load(mes_object: ElectricalLoad) -> Node:
    echo_object = Node(
        node_name=mes_object.name,
        uid=mes_object.uid,
    )

    # For each MES port on the MES node, get the equivalent echo port and add it to the echo node
    for mes_port in mes_object.ports:
        echo_object.ports[mes_port.name] = ElectricalDemand(
            port_name=mes_port.name,
            uid=mes_port.uid,
            flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
        )

    return echo_object


def map_electrical_source(mes_object: ElectricalSource) -> ElectricalGeneration:
    echo_object = Node(
        node_name=mes_object.name,
        uid=mes_object.uid,
    )

    # For each MES port on the MES node, get the equivalent echo port and add it to the echo node
    for mes_port in mes_object.ports:
        echo_object.ports[mes_port.name] = ElectricalGeneration(
            port_name=mes_port.name,
            uid=mes_port.uid,
            flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
        )

    return echo_object


def map_electrical_line(mes_object: ElectricalLine) -> TellegenNode:
    """Lossless electrical line"""
    echo_object = TellegenNode(
        node_name=mes_object.name,
        uid=mes_object.uid,
    )

    # For each MES port on the MES node, get the equivalent echo port and add it to the echo node
    for mes_port in mes_object.ports:
        echo_object.ports[mes_port.name] = EchoElectricalPort(
            port_name=mes_port.name,
            uid=mes_port.uid,
            flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
        )

    return echo_object


def map_electrical_grid(mes_object: ElectricalGrid) -> Node:
    echo_object = Node(
        node_name=mes_object.name,
        uid=mes_object.uid,
    )

    # For each MES port on the MES node, get the equivalent echo port and add it to the echo node
    for mes_port in mes_object.ports:
        echo_object.ports[mes_port.name] = EchoElectricalPort(
            port_name=mes_port.name,
            uid=mes_port.uid,
            flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
        )

    return echo_object


def map_power_transformer(mes_object: PowerTransformer) -> Node:
    echo_object = TellegenNode(
        node_name=mes_object.name,
        uid=mes_object.uid,
    )

    # For each MES port on the MES node, get the equivalent echo port and add it to the echo node
    for mes_port in mes_object.ports:
        echo_object.ports[mes_port.name] = EchoElectricalPort(
            port_name=mes_port.name,
            uid=mes_port.uid,
            flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
        )

    return echo_object


def map_pv(mes_object: PV) -> Node:
    echo_object = Node(
        node_name=mes_object.name,
        uid=mes_object.uid,
    )

    # For each MES port on the MES node, get the equivalent echo port and add it to the echo node
    for mes_port in mes_object.ports:
        echo_object.ports[mes_port.name] = ElectricalGeneration(
            port_name=mes_port.name,
            uid=mes_port.uid,
            flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
        )

    return echo_object


def map_inverter(mes_object: Inverter) -> EchoInverter:
    """Map inverter mes to echo. Currently implementing as node, as I want to preserve port uids."""
    # There should be only one AC port on an inverter in echo
    sum_ac_ports = 0

    for port in mes_object.ports:
        if port.commodity == Commodity.AC:
            sum_ac_ports += 1

    if sum_ac_ports > 1:
        raise ValueError(
            f"There should only be 1 AC port on inverter {mes_object.name}"
        )

    # Get max import and exports
    max_export = None
    max_import = None

    if (
        mes_object.p_ac_max is not None
        and mes_object.p_dc_max is not None
        and mes_object.p_ac_min is not None
        and mes_object.p_dc_min is not None
    ):
        max_export = min(mes_object.p_ac_min[0], mes_object.p_dc_min[0])
        max_import = max(mes_object.p_ac_max[0], mes_object.p_dc_max[0])

    echo_object = EchoInverter(
        node_name=mes_object.name,
        uid=mes_object.uid,
        max_import=max_import,
        max_export=max_export,
        dc_ac_efficiency=mes_object.dc_to_ac_efficiency,
        ac_dc_efficiency=mes_object.ac_to_dc_efficiency,
    )

    # For each MES port on the MES node, get the equivalent echo port and add it to the echo node
    for mes_port in mes_object.ports:
        # Add ac_port
        if mes_port.commodity == Commodity.AC:
            echo_object.add_ac_port(port_name=mes_port.name, uid=mes_port.uid)
        # Add dc port/s
        if mes_port.commodity == Commodity.DC:
            echo_object.add_dc_port(port_name=mes_port.name, uid=mes_port.uid)

    return echo_object


def map_simple_heatpump(mes_object: SimpleHeatPump) -> Node:
    # Default values for echo object attributes
    cooling_cop_constant = mes_object.nominal_coefficient_of_performance_cooling or 1
    heating_cop_constant = mes_object.nominal_coefficient_of_performance_heating or 1
    max_cooling_capacity = None
    max_heating_capacity = None
    thermal_import_constraint = FlowConstraint.NA
    thermal_export_constraint = FlowConstraint.NA
    thermal_import_constraint_value = None
    thermal_export_constraint_value = None
    if mes_object.max_cooling_capacity:
        # If max_cooling_capacity override default values and set fixed thermal_import flow constraint
        max_cooling_capacity = mes_object.max_cooling_capacity[0]
        thermal_import_constraint = FlowConstraint.Fixed
        thermal_import_constraint_value = max_cooling_capacity
    if mes_object.max_heating_capacity:
        # If max_heating_capacity override default values and set fixed thermal_export flow constraint
        max_heating_capacity = mes_object.max_heating_capacity[0]
        thermal_export_constraint = FlowConstraint.Fixed
        thermal_export_constraint_value = -max_heating_capacity
    echo_object = EchoSimpleHeatPump(
        node_name=mes_object.name,
        uid=mes_object.uid,
        max_cooling_capacity=max_cooling_capacity,
        max_heating_capacity=max_heating_capacity,
        cooling_cop_constant=cooling_cop_constant,
        heating_cop_constant=heating_cop_constant,
    )

    for mes_port in mes_object.ports:
        match mes_port.commodity:
            case Commodity.AC:
                input_port = EchoFlexSink(
                    port_name=mes_port.name,
                    uid=mes_port.uid,
                    flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
                    units=EchoUnits.KW,
                )
            case Commodity.Thermal:
                output_port = EchoFlexPort(
                    port_name=mes_port.name,
                    uid=mes_port.uid,
                    flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
                    units=EchoUnits.KWT,
                    import_constraint=thermal_import_constraint,
                    import_constraint_value=thermal_import_constraint_value,
                    export_constraint=thermal_export_constraint,
                    export_constraint_value=thermal_export_constraint_value,
                )
    echo_object.set_ports(
        electrical_input_port=input_port, thermal_output_port=output_port
    )

    return echo_object


def map_simple_chiller(mes_object: SimpleChiller) -> Node:
    # Default values for echo object attributes
    cooling_cop_constant = mes_object.nominal_coefficient_of_performance or 1
    max_cooling_capacity = None
    thermal_import_constraint = FlowConstraint.NA
    thermal_import_constraint_value = None
    if mes_object.max_cooling_capacity:
        # If max_cooling_capacity override default values and set fixed thermal_import flow constraint
        max_cooling_capacity = mes_object.max_cooling_capacity[0]
        thermal_import_constraint = FlowConstraint.Fixed
        thermal_import_constraint_value = max_cooling_capacity
    echo_object = EchoSimpleChiller(
        node_name=mes_object.name,
        uid=mes_object.uid,
        max_cooling_capacity=max_cooling_capacity,
        cooling_cop_constant=cooling_cop_constant,
    )
    for mes_port in mes_object.ports:
        match mes_port.commodity:
            case Commodity.AC:
                input_port = EchoFlexSink(
                    port_name=mes_port.name,
                    uid=mes_port.uid,
                    flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
                    units=EchoUnits.KW,
                )
            case Commodity.Thermal:
                output_port = EchoFlexSink(
                    port_name=mes_port.name,
                    uid=mes_port.uid,
                    flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
                    units=EchoUnits.KWT,
                    import_constraint=thermal_import_constraint,
                    import_constraint_value=thermal_import_constraint_value,
                )
    echo_object.set_ports(
        electrical_input_port=input_port, thermal_output_port=output_port
    )

    return echo_object


def map_electric_battery(mes_object: ElectricBattery) -> Node:
    # There should only be one port on the battery
    if len(mes_object.ports) > 1:
        raise ValueError(
            f"There should only be one port on the battery {mes_object.name}"
        )

    echo_object = Node(
        node_name=mes_object.name,
        uid=mes_object.uid,
    )

    mes_port = mes_object.ports[0]

    echo_object.ports[mes_object.ports[0].name] = ElectricalStorage(
        max_capacity=mes_object.capacity[0],
        uid=mes_port.uid,
        flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
        depth_of_discharge_limit=mes_object.dod_limit,
        charging_power_limit=mes_object.p_charge_max[0],
        discharging_power_limit=mes_object.p_discharge_max[0],
        charging_efficiency=mes_object.charging_efficiency
        if mes_object.charging_efficiency is not None
        else 1,
        discharging_efficiency=(
            mes_object.discharging_efficiency
            if mes_object.discharging_efficiency is not None
            else 1
        ),
        # Setting this to zero as echo has no defaults. Other programs will set this value.
        initial_state_of_charge=mes_object.capacity[0],
    )

    return echo_object


def map_ev(
    mes_object: EV, use_deprecating_echo_EV: bool = False
) -> EchoEV | EchoEVWithProfile | EchoEVV0G | EchoEVV1G | EchoEVV2G:
    # Should only be one port on the EV
    if len(mes_object.ports) > 1:
        raise ValueError(f"EV: {mes_object.name} should only have one port.")

    # Deprecating the old way of instantiating an EV in echo.
    if use_deprecating_echo_EV:
        # Display deprecation warning
        warn(
            "Class EV will be deprecated in future versions. Please use EVV0G, EVV1G, EVV2G or EVWithProfile."
        )

        ev = EchoEV(
            node_name=mes_object.name,
            uid=mes_object.uid,
            charge_mode=mes_object.charge_mode,
            connection_port_name=mes_object.ports[0].name,
            max_capacity=mes_object.capacity[0],
            depth_of_discharge_limit=mes_object.dod_limit,
            charging_power_limit=mes_object.p_charge_max[0],
            discharging_power_limit=mes_object.p_discharge_max[0],
            charging_efficiency=mes_object.charging_efficiency
            if mes_object.charging_efficiency is not None
            else 1,
            discharging_efficiency=(
                mes_object.discharging_efficiency
                if mes_object.discharging_efficiency is not None
                else 1
            ),
            # Below params should be defined by other programs.
            initial_state_of_charge=mes_object.capacity[0],
            available=[1, 1],
            usage=[0, 0],
            interval_duration=1,
            trip_slack=True,
        )

        return ev

    else:
        # For EVs with a given load/gen profile
        if mes_object.charge_mode == EVChargeMode.DemandProfile:
            ev = EchoEVWithProfile(
                node_name=mes_object.name,
                uid=mes_object.uid,
                port_name=mes_object.ports[0].name,
                charging_power_limit=mes_object.p_charge_max[0]
                if mes_object.p_charge_max is not None
                else None,
                set_stateful_attrs_at_init=False,
            )

        elif mes_object.charge_mode == EVChargeMode.V0G:
            ev = EchoEVV0G(
                node_name=mes_object.name,
                uid=mes_object.uid,
                connection_port_name=mes_object.ports[0].name,
                max_capacity=mes_object.capacity[0],
                depth_of_discharge_limit=mes_object.dod_limit,
                charging_power_limit=mes_object.p_charge_max[0],
                discharging_power_limit=mes_object.p_discharge_max[0],
                usage_power_limit=(
                    mes_object.p_usage_discharge_max[0]
                    if mes_object.p_usage_discharge_max
                    else None
                ),
                charging_efficiency=mes_object.charging_efficiency
                if mes_object.charging_efficiency is not None
                else 1,
                discharging_efficiency=(
                    mes_object.charging_efficiency
                    if mes_object.charging_efficiency is not None
                    else 1
                ),
                soc_conserv=None,
                enable_trip_slack=False,
                set_stateful_attrs_at_init=False,
            )

        elif mes_object.charge_mode == EVChargeMode.V1G:
            ev = EchoEVV1G(
                node_name=mes_object.name,
                uid=mes_object.uid,
                connection_port_name=mes_object.ports[0].name,
                max_capacity=mes_object.capacity[0],
                depth_of_discharge_limit=mes_object.dod_limit,
                charging_power_limit=mes_object.p_charge_max[0],
                discharging_power_limit=mes_object.p_discharge_max[0],
                usage_power_limit=(
                    mes_object.p_usage_discharge_max[0]
                    if mes_object.p_usage_discharge_max
                    else mes_object.p_usage_discharge_max
                ),
                charging_efficiency=mes_object.charging_efficiency
                if mes_object.charging_efficiency is not None
                else 1,
                discharging_efficiency=(
                    mes_object.charging_efficiency
                    if mes_object.charging_efficiency is not None
                    else 1
                ),
                enable_trip_slack=False,
                set_stateful_attrs_at_init=False,
            )

        elif mes_object.charge_mode == EVChargeMode.V2G:
            ev = EchoEVV2G(
                node_name=mes_object.name,
                uid=mes_object.uid,
                connection_port_name=mes_object.ports[0].name,
                max_capacity=mes_object.capacity[0],
                depth_of_discharge_limit=mes_object.dod_limit,
                charging_power_limit=mes_object.p_charge_max[0],
                discharging_power_limit=mes_object.p_discharge_max[0],
                usage_power_limit=(
                    mes_object.p_usage_discharge_max[0]
                    if mes_object.p_usage_discharge_max
                    else mes_object.p_usage_discharge_max
                ),
                charging_efficiency=mes_object.charging_efficiency
                if mes_object.charging_efficiency is not None
                else 1,
                discharging_efficiency=(
                    mes_object.charging_efficiency
                    if mes_object.charging_efficiency is not None
                    else 1
                ),
                soc_conserv=None,
                soc_conserv_cost=0.0,
                tod_charging=None,
                enable_trip_slack=False,
                set_stateful_attrs_at_init=False,
            )

        return ev


def map_multicommodity_bus(
    mes_object: MultiCommodityBus,
) -> EchoMultiCommodityTellegenNode:
    echo_object = EchoMultiCommodityTellegenNode(
        node_name=mes_object.name,
        uid=mes_object.uid,
    )

    for mes_port in mes_object.ports:
        echo_object.ports[mes_port.name] = EchoFlexPort(
            port_name=mes_port.name,
            uid=mes_port.uid,
            flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
            units=mes_commodity_to_echo_units_map(mes_port.commodity),
        )

    return echo_object


def map_partitioned_multicommodity_bus(
    mes_object: PartitionedMultiCommodityBus,
) -> EchoPartitionedMultiCommodityTellegenNode:
    partitions_dictionary = dict()
    for mes_port in mes_object.ports:
        partition_name = mes_port.partition
        echo_port = EchoFlexPort(
            port_name=mes_port.name,
            uid=mes_port.uid,
            flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
            units=mes_commodity_to_echo_units_map(mes_port.commodity),
        )
        if not partitions_dictionary.get(partition_name):
            partitions_dictionary[partition_name] = [echo_port]
        else:
            partitions_dictionary[partition_name].append(echo_port)

    echo_object = EchoPartitionedMultiCommodityTellegenNode(
        node_name=mes_object.name, uid=mes_object.uid, partitions=partitions_dictionary
    )

    return echo_object


def map_simple_thermal_storage(mes_object: SimpleThermalStorage) -> EchoThermalStorage:
    """Maps MES SimpleThermalStorage to echo ThermalStorage.

    Raises the Value error if MES object does not contain all the attributes that are required by echo class but
    are optional in MES.
    """

    # Check if optional attributes are set
    if any(
        [
            mes_object.max_operating_temperature is None,
            mes_object.min_operating_temperature is None,
            mes_object.storage_mass is None,
            mes_object.specific_heat_capacity is None,
        ]
    ):
        raise ValueError(
            f"Can not create echo ThermalStorage instance from MES SimpleStorage {mes_object.name}, "
            "due to one or more mandatory echo attributes are not defined: \n"
            f"max_operating_temperature, given {mes_object.max_operating_temperature}, \n"
            f"min_operating_temperature, given {mes_object.min_operating_temperature}, \n"
            f"storage_mass, given {mes_object.storage_mass}, \n"
            f"specific_heat_capacity, given {mes_object.specific_heat_capacity}, \n"
        )
    ins_transmittance = 0
    surface_area = 0
    if mes_object.insulation_transmittance:
        ins_transmittance = mes_object.insulation_transmittance[0]
    if mes_object.surface_area:
        surface_area = mes_object.surface_area[0]

    echo_object = EchoThermalStorage(
        node_name=mes_object.name,
        uid=mes_object.uid,
        max_temp=mes_object.max_operating_temperature[0],
        min_temp=mes_object.min_operating_temperature[0],
        storage_mass=mes_object.storage_mass[0],
        specific_heat=mes_object.specific_heat_capacity[0],
        ins_transmittance=ins_transmittance,
        surface_area=surface_area,
        separate_in_out_ports=mes_object.separate_in_out_ports,
    )

    if mes_object.separate_in_out_ports:
        if not len(mes_object.ports) == 2:
            raise ValueError(
                f"Expecting two ports on MES SimpleThermalStorage {mes_object.name} with "
                f"separate_in_out_ports {mes_object.separate_in_out_ports}."
                f"Got {len(mes_object.ports)} ports."
            )
        for mes_port in mes_object.ports:
            match mes_port.flow_direction:
                case PortFlow.Import:
                    input_port = EchoFlexSink(
                        port_name=mes_port.name,
                        uid=mes_port.uid,
                        flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
                        units=mes_commodity_to_echo_units_map(mes_port.commodity),
                    )
                case PortFlow.Export:
                    output_port = EchoFlexSource(
                        port_name=mes_port.name,
                        uid=mes_port.uid,
                        flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
                        units=mes_commodity_to_echo_units_map(mes_port.commodity),
                    )
        echo_object.set_ports(input_port=input_port, output_port=output_port)

    else:
        if not len(mes_object.ports) == 1:
            raise ValueError(
                f"Expecting one port on MES SimpleThermalStorage {mes_object.name} with "
                f"separate_in_out_ports {mes_object.separate_in_out_ports}."
                f"Got {len(mes_object.ports)} ports."
            )
        mes_port = mes_object.ports[0]
        input_output_port = EchoFlexPort(
            port_name=mes_port.name,
            uid=mes_port.uid,
            flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
            units=mes_commodity_to_echo_units_map(mes_port.commodity),
        )
        echo_object.set_port(input_output_port=input_output_port)
    return echo_object


def map_parameterised_chiller(
    mes_object: ParameterisedChiller,
) -> EchoParameterisedChiller:
    """Maps MES ParameterisedChiller to echo ParameterisedChiller.

    Raises the Value error if MES object does not contain all the attributes that are required by echo class but
    are optional in MES.
    """

    # Check if optional attributes are set
    if any(
        [
            mes_object.nominal_coefficient_of_performance is None,
            mes_object.max_cooling_capacity is None,
        ]
    ):
        raise ValueError(
            f"Can not create echo ParameterisedChiller instance from MES ParameterisedChiller {mes_object.name}, "
            "due to one or more mandatory echo attributes are not defined: \n"
            f"nominal_coefficient_of_performance, given {mes_object.nominal_coefficient_of_performance}, \n"
            f"max_cooling_capacity, given {mes_object.max_cooling_capacity}, \n"
        )

    echo_object = EchoParameterisedChiller(
        node_name=mes_object.name,
        uid=mes_object.uid,
        nominal_cop=mes_object.nominal_coefficient_of_performance,
        max_cooling_capacity=mes_object.max_cooling_capacity[0],
        partial_load_cop=mes_object.partial_load_cop,
        temperature_dependent_cop=mes_object.temperature_dependent_cop,
        heat_rejection_port=mes_object.add_heat_rejection_port,
        heat_rejection_coefficient=mes_object.heat_rejection_coefficient,
    )

    heat_rejection_port = None
    for mes_port in mes_object.ports:
        match mes_port.commodity:
            case Commodity.AC:
                electrical_input_port = EchoFlexSink(
                    port_name=mes_port.name,
                    uid=mes_port.uid,
                    flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
                    units=mes_commodity_to_echo_units_map(mes_port.commodity),
                )
            case Commodity.Thermal:
                if mes_object.add_heat_rejection_port and (
                    mes_port.name
                    == "heat_rejection_port"  # The default name assigned to the port
                    or mes_port.name.endswith(
                        "OPT_HEAT_REJECTION"
                    )  # The suffix assigned by the network builder
                ):
                    heat_rejection_port = EchoFlexSource(
                        port_name=mes_port.name,
                        uid=mes_port.uid,
                        flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
                        units=mes_commodity_to_echo_units_map(mes_port.commodity),
                    )
                else:
                    cooling_output_port = EchoFlexSink(
                        port_name=mes_port.name,
                        uid=mes_port.uid,
                        flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
                        units=mes_commodity_to_echo_units_map(mes_port.commodity),
                    )
    echo_object.set_ports(
        electrical_input_port=electrical_input_port,
        cooling_output_port=cooling_output_port,
        heat_rejection_port=heat_rejection_port,
    )
    return echo_object


def map_parameterised_heatpump(
    mes_object: ParameterisedHeatPump,
) -> EchoParameterisedHeatPump:
    """Maps MES ParameterisedHeatPump to echo ParameterisedHeatPump.

    Raises the Value error if MES object does not contain all the attributes that are required by echo class but
    are optional in MES.
    """

    # Check if optional attributes are set
    if any(
        [
            mes_object.nominal_coefficient_of_performance_heating is None,
            mes_object.nominal_coefficient_of_performance_cooling is None,
            mes_object.max_cooling_capacity is None,
            mes_object.max_heating_capacity is None,
        ]
    ):
        raise ValueError(
            f"Can not create echo ParameterisedHeatPump instance from MES ParameterisedHeatPump {mes_object.name}, "
            "due to one or more mandatory echo attributes are not defined: \n"
            f"nominal_coefficient_of_performance_heating, "
            f"given {mes_object.nominal_coefficient_of_performance_heating}, \n"
            f"nominal_coefficient_of_performance_cooling, "
            f"given {mes_object.nominal_coefficient_of_performance_cooling}, \n"
            f"max_heating_capacity, given {mes_object.max_heating_capacity}, \n"
            f"max_cooling_capacity, given {mes_object.max_cooling_capacity}, \n"
        )

    echo_object = EchoParameterisedHeatPump(
        node_name=mes_object.name,
        uid=mes_object.uid,
        nominal_heating_cop=mes_object.nominal_coefficient_of_performance_heating,
        nominal_cooling_cop=mes_object.nominal_coefficient_of_performance_cooling,
        max_heating_capacity=mes_object.max_heating_capacity[0],
        max_cooling_capacity=mes_object.max_cooling_capacity[0],
        partial_load_cop_heating=mes_object.partial_load_cop_heating,
        partial_load_cop_cooling=mes_object.partial_load_cop_cooling,
        temperature_dependent_cop_heating=mes_object.temperature_dependent_cop_heating,
        temperature_dependent_cop_cooling=mes_object.temperature_dependent_cop_cooling,
        heat_intake_rejection_port=mes_object.add_heat_intake_rejection_port,
        heat_intake_rejection_coefficient=mes_object.heat_intake_rejection_coefficient,
    )
    heat_intake_rejection_port = None
    for mes_port in mes_object.ports:
        match mes_port.commodity:
            case Commodity.AC:
                electrical_input_port = EchoFlexSink(
                    port_name=mes_port.name,
                    uid=mes_port.uid,
                    flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
                    units=mes_commodity_to_echo_units_map(mes_port.commodity),
                )
            case Commodity.Thermal:
                if (
                    mes_object.add_heat_intake_rejection_port
                    and (
                        mes_port.name
                        == "heat_intake_rejection_port"  # The default name assigned to the port
                        or mes_port.name.endswith(
                            "OPT_HEAT_REJECTION"
                        )  # The suffix assigned by the network builder
                    )
                ):
                    heat_intake_rejection_port = EchoFlexPort(
                        port_name=mes_port.name,
                        uid=mes_port.uid,
                        flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
                        units=mes_commodity_to_echo_units_map(mes_port.commodity),
                    )
                else:
                    thermal_output_port = EchoFlexPort(
                        port_name=mes_port.name,
                        uid=mes_port.uid,
                        flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
                        units=mes_commodity_to_echo_units_map(mes_port.commodity),
                    )
    echo_object.set_ports(
        electrical_input_port=electrical_input_port,
        thermal_output_port=thermal_output_port,
        heat_intake_rejection_port=heat_intake_rejection_port,
    )
    return echo_object


def map_thermal_bus(mes_object: ThermalBus) -> TellegenNode:
    echo_object = TellegenNode(
        node_name=mes_object.name,
        uid=mes_object.uid,
    )

    # For each MES port on the MES node, get the equivalent echo port and add it to the echo node
    for mes_port in mes_object.ports:
        echo_object.ports[mes_port.name] = EchoFlexPort(
            port_name=mes_port.name,
            units=mes_commodity_to_echo_units_map(mes_port.commodity),
            uid=mes_port.uid,
            flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
        )

    return echo_object


def map_heating_demand(mes_object: HeatingDemand) -> Node:
    echo_object = Node(
        node_name=mes_object.name,
        uid=mes_object.uid,
    )

    # For each MES port on the MES node, get the equivalent echo port and add it to the echo node
    for mes_port in mes_object.ports:
        echo_object.ports[mes_port.name] = EchoSink(
            port_name=mes_port.name,
            uid=mes_port.uid,
            flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
            units=mes_commodity_to_echo_units_map(mes_port.commodity),
        )

    return echo_object


def map_heating_source(mes_object: HeatingSource) -> Node:
    echo_object = Node(
        node_name=mes_object.name,
        uid=mes_object.uid,
    )

    # For each MES port on the MES node, get the equivalent echo port and add it to the echo node
    for mes_port in mes_object.ports:
        echo_object.ports[mes_port.name] = EchoSource(
            port_name=mes_port.name,
            uid=mes_port.uid,
            flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
            units=mes_commodity_to_echo_units_map(mes_port.commodity),
        )

    return echo_object


def map_heat_aggregation_node(mes_object: HeatAggregationNode) -> EchoAggregationNode:
    echo_object = EchoAggregationNode(
        node_name=mes_object.name,
        uid=mes_object.uid,
        port_units=mes_commodity_to_echo_units_map(mes_object.commodity),
    )

    # For each MES port on the MES node, get the equivalent echo port and add it to the echo node
    for mes_port in mes_object.ports:
        echo_object.ports[mes_port.name] = EchoFlexSink(
            port_name=mes_port.name,
            uid=mes_port.uid,
            flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
            units=mes_commodity_to_echo_units_map(mes_port.commodity),
        )

    return echo_object


def map_gas_boiler(mes_object: SimpleGasBoiler) -> EchoGasBoiler:
    # Default values for echo object attributes
    coefficient_of_performance = mes_object.coefficient_of_performance or 1
    start_up_coefficient_of_performance = (
        mes_object.start_up_coefficient_of_performance or 1
    )

    # Check if optional attributes are set
    if any([mes_object.min_input is None, mes_object.max_input is None]):
        raise ValueError(
            f"Can not create echo GasBoilerFixedCOP instance from MES SimpleGasBoiler {mes_object.name}, "
            "due to one or more mandatory echo attributes are not defined: \n"
            "min_input, "
            f"given {mes_object.min_input}, \n"
            "mes_object.max_input, "
            f"given {mes_object.max_input}, \n"
        )

    echo_object = EchoGasBoiler(
        node_name=mes_object.name,
        uid=mes_object.uid,
        cop=coefficient_of_performance,
        startup_cop=start_up_coefficient_of_performance,
        min_input=mes_object.min_input[0],
        max_input=mes_object.max_input[0],
    )

    for mes_port in mes_object.ports:
        match mes_port.commodity:
            case Commodity.Gas:
                input_port = EchoOffOrConstrainedPort(
                    port_name=mes_port.name,
                    uid=mes_port.uid,
                    flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
                    units=mes_commodity_to_echo_units_map(mes_port.commodity),
                    upper_bound=mes_object.max_input[0],
                    lower_bound=mes_object.min_input[0],
                )
            case Commodity.Thermal:
                output_port = EchoFlexPort(
                    port_name=mes_port.name,
                    uid=mes_port.uid,
                    flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
                    units=mes_commodity_to_echo_units_map(mes_port.commodity),
                )
    echo_object.set_ports(gas_input_port=input_port, thermal_output_port=output_port)
    echo_object.input_port_unit = input_port.units
    echo_object.output_port_unit = output_port.units

    return echo_object


def map_gas_grid(mes_object: GasGrid) -> Node:
    echo_object = Node(
        node_name=mes_object.name,
        uid=mes_object.uid,
    )

    # For each MES port on the MES node, get the equivalent echo port and add it to the echo node
    for mes_port in mes_object.ports:
        echo_object.ports[mes_port.name] = EchoFlexGasPort(
            port_name=mes_port.name,
            uid=mes_port.uid,
            flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
        )

    return echo_object


def map_gas_source(mes_object: GasSource) -> Node:
    echo_object = Node(
        node_name=mes_object.name,
        uid=mes_object.uid,
    )

    # For each MES port on the MES node, get the equivalent echo port and add it to the echo node
    for mes_port in mes_object.ports:
        echo_object.ports[mes_port.name] = EchoFixedGasPort(
            port_name=mes_port.name,
            uid=mes_port.uid,
            flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
        )

    return echo_object


def map_gas_load(mes_object: GasLoad) -> Node:
    echo_object = Node(
        node_name=mes_object.name,
        uid=mes_object.uid,
    )

    # For each MES port on the MES node, get the equivalent echo port and add it to the echo node
    for mes_port in mes_object.ports:
        echo_object.ports[mes_port.name] = EchoFixedGasPort(
            port_name=mes_port.name,
            uid=mes_port.uid,
            flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
        )

    return echo_object


def map_thermal_threeway_valve(
    mes_object: ThermalThreeWayValve,
) -> EchoThreeWayValveNode:
    """Maps MES ThermalThreeWayValve to echo ThreeWayValveNode."""

    echo_object = EchoThreeWayValveNode(
        node_name=mes_object.name,
        uid=mes_object.uid,
        units=mes_commodity_to_echo_units_map(mes_object.commodity),
    )

    input_ports = list()
    output_ports = list()

    for mes_port in mes_object.ports:
        match mes_port.flow_direction:
            case PortFlow.Import:
                input_port = EchoFlexSink(
                    port_name=mes_port.name,
                    uid=mes_port.uid,
                    flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
                    units=mes_commodity_to_echo_units_map(mes_port.commodity),
                )
                input_ports.append(input_port)
            case PortFlow.Export:
                output_port = EchoFlexSource(
                    port_name=mes_port.name,
                    uid=mes_port.uid,
                    flows=mes_port_flow_to_echo_flows_map(mes_port.flow_direction),
                    units=mes_commodity_to_echo_units_map(mes_port.commodity),
                )
                output_ports.append(output_port)

    echo_object.set_ports(
        input_port=input_ports[0],
        output_port_1=output_ports[0],
        output_port_2=output_ports[1],
    )

    return echo_object


# Child class should come first. Eg. EVCharger before ElectricBattery
mes_to_echo_function_map: Dict[Type[Asset], Callable[[Asset], Node]] = {
    ElectricalBus: map_electrical_bus,
    ElectricalLoad: map_electrical_load,
    ElectricalLine: map_electrical_line,
    ElectricalGrid: map_electrical_grid,
    ElectricalSource: map_electrical_source,
    PowerTransformer: map_power_transformer,
    PV: map_pv,
    Inverter: map_inverter,
    EV: map_ev,
    ElectricBattery: map_electric_battery,
    SimpleHeatPump: map_simple_heatpump,
    SimpleChiller: map_simple_chiller,
    PartitionedMultiCommodityBus: map_partitioned_multicommodity_bus,
    MultiCommodityBus: map_multicommodity_bus,
    SimpleThermalStorage: map_simple_thermal_storage,
    ParameterisedChiller: map_parameterised_chiller,
    ParameterisedHeatPump: map_parameterised_heatpump,
    ThermalThreeWayValve: map_thermal_threeway_valve,
    ThermalBus: map_thermal_bus,
    HeatingSource: map_heating_source,
    HeatingDemand: map_heating_demand,
    HeatAggregationNode: map_heat_aggregation_node,
    SimpleGasBoiler: map_gas_boiler,
    GasSource: map_gas_source,
    GasLoad: map_gas_load,
    GasGrid: map_gas_grid,
}


def mes_port_flow_to_echo_flows_map(mes_port_flow: PortFlow) -> Flows:
    """Returns the echo Flows enum from mes PortFlow enum.

    Args:
        mes_port_flow: The MES PortFlow enum

    Returns:
        echo Flows enum
    """
    if mes_port_flow == PortFlow.Import:
        return Flows.Import

    if mes_port_flow == PortFlow.Export:
        return Flows.Export

    if mes_port_flow == PortFlow.Both:
        return Flows.Both


def mes_commodity_to_echo_units_map(mes_commodity: Commodity) -> EchoUnits:
    """Returns the echo Units enum member matching the given mes Commodity enum member.

    Args:
        mes_commodity: The MES PortFlow enum

    Returns:
        echo Units enum member
    """
    match mes_commodity:
        case Commodity.NA:
            return EchoUnits.NA
        case Commodity.DC | Commodity.AC:
            return EchoUnits.KW
        case Commodity.Gas:
            return EchoUnits.JPS
        case Commodity.Thermal:
            return EchoUnits.KWT
        case Commodity.Hydrogen:
            return EchoUnits.CMS
        case Commodity.Water:
            return EchoUnits.LPS
        case Commodity.Carbon:
            return EchoUnits.CO2
        case _:
            return Commodity.NA


def mes_node_to_echo_node(mes_node: Asset, echo_network: OptimisationGraph) -> None:
    """Converts a mes node to an echo node and adds it to the echo_network

    Args:
        mes_node: The MES node to convert to an echo node .
        echo_network: the Optimisation Graph to add the echo node to.

    Returns:
        None

    """
    # Do an instance check to ensure we capture custom child classes of MES Assets (for Nueva like packages)
    mes_node_type: Union[None, Type[Asset]] = None
    for mes_node_type_key in mes_to_echo_function_map.keys():
        if isinstance(mes_node, mes_node_type_key):
            mes_node_type = mes_node_type_key
            break

    # Raise an error if the class does not inherit from a MES Asset
    if mes_node_type is None:
        raise ValueError(
            f"node: {mes_node.name} is not a child class of any MES Asset."
        )

    # Create an echo node to represent the node
    echo_node = mes_to_echo_function_map[mes_node_type](mes_node)

    # Add nodes to echo model system. There's no connection on Node objects
    echo_network.add_nodes(nodes=echo_node)


def mes_connection_to_echo_connection(
    mes_connection: Connection, echo_network: OptimisationGraph
) -> None:
    """Converts a MES connections to an echo edge object and adds it to the echo_network

    Args:
        mes_connection: The MES connection to be converted to an echo edge.
        echo_network: The OptimisationGraph to add the echo edge to.

    Returns:
        None

    """
    port_1_name = mes_connection.p1.name
    port_2_name = mes_connection.p2.name

    # Check if the echo nodes exist in the echo network
    if mes_connection.asset1.name not in echo_network.node_name_list():
        raise ValueError(
            f"Node: {mes_connection.asset1.name} is not in the echo network."
        )

    if mes_connection.asset2.name not in echo_network.node_name_list():
        raise ValueError(
            f"Node: {mes_connection.asset2.name} is not in the echo network."
        )

    node_1 = echo_network.get_node(node_name=mes_connection.asset1.name)
    node_2 = echo_network.get_node(node_name=mes_connection.asset2.name)

    if port_1_name not in node_1.ports.keys():
        raise KeyError(
            f"MES port: {port_1_name} not in echo asset ports: "
            f"{node_1.ports.keys()} for connection:"
            f"MES asset 1: {mes_connection.asset1.name}, "
            f"MES asset 2: {mes_connection.asset2.name}, "
            f"MES port 1: {port_1_name}, "
            f"MES port 2: {port_2_name}, "
            f"echo asset 1: {node_1.node_name}, "
            f"echo asset 1: {node_2.node_name}, "
        )

    if port_2_name not in node_2.ports.keys():
        raise KeyError(
            f"MES port: {port_2_name} not in echo asset ports: "
            f"{node_2.ports.keys()} for connection:"
            f"MES asset 1: {mes_connection.asset1.name}, "
            f"MES asset 2: {mes_connection.asset2.name}, "
            f"MES port 1: {port_1_name}, "
            f"MES port 2: {port_2_name}, "
            f"echo asset 1: {node_1.node_name}, "
            f"echo asset 1: {node_2.node_name}, "
        )

    echo_port_1 = node_1.ports[port_1_name]
    echo_port_2 = node_2.ports[port_2_name]

    # Create the echo edge
    echo_edge = Edge(vertices=(echo_port_1, echo_port_2))

    # Add the echo edge to the echo network
    echo_network.add_edge(edge=echo_edge, nodes=(node_1.node_name, node_2.node_name))
