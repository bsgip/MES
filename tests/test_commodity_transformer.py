from collections import defaultdict

import constants
import pytest

from mes.domain import commodity_transformer, electrical, gas, thermal, hydro
from mes.domain.base import Connection as BaseConnection
from mes.domain.configuration import Commodity, Phase, PortFlow, Units
from mes.domain.electrical import ElectricalPort, ElectricalConnection
from mes.domain.hydro import HydroPort
from mes.network import MESNetwork, MESNetworkBuilder

commodity_transformer_domain_object_attrs = ["commodity"]
allowed_commodities = [commodity for commodity in Commodity.__members__.values() if commodity != Commodity.NA]


def test_boiler_construction():
    boiler = commodity_transformer.Boiler(name="fred")
    assert boiler.name == "fred"
    assert isinstance(boiler.uid, str)
    assert boiler.commodity == ["natural_gas", "thermal_energy"]
    assert len(boiler.ports) == 2
    assert boiler.ports[0].commodity == "natural_gas"
    assert boiler.ports[1].commodity == "thermal_energy"
    assert boiler.ports[0].flow_direction == 1
    assert boiler.ports[1].flow_direction == 2
    for attr in commodity_transformer_domain_object_attrs:
        assert hasattr(boiler, attr)
    for attr in ["coefficient_of_performance"]:
        assert hasattr(boiler, attr)


@pytest.mark.parametrize("phases", [{Phase.A}, {Phase.B}, {Phase.C}, {Phase.A, Phase.B, Phase.C}])
def test_chiller_construction(phases):
    chiller = commodity_transformer.Chiller(name="ice_cold", phases=phases)
    assert chiller.name == "ice_cold"
    assert isinstance(chiller.uid, str)
    assert chiller.commodity == ["ac_electricity", "thermal_energy"]
    assert len(chiller.ports) == 2
    assert chiller.ports[0].commodity == "ac_electricity"
    assert chiller.ports[1].commodity == "thermal_energy"
    assert chiller.ports[0].flow_direction == 1
    assert chiller.ports[1].flow_direction == 1
    assert chiller.ports[0].phases == phases
    for attr in commodity_transformer_domain_object_attrs:
        assert hasattr(chiller, attr)
    for attr in ["coefficient_of_performance"]:
        assert hasattr(chiller, attr)


@pytest.mark.parametrize("phases", [{Phase.A}, {Phase.B}, {Phase.C}, {Phase.A, Phase.B, Phase.C}])
def test_heat_pump_construction(phases):
    heat_pump = commodity_transformer.HeatPump(name="heat_pump", phases=phases)
    assert heat_pump.name == "heat_pump"
    assert isinstance(heat_pump.uid, str)
    assert heat_pump.commodity == ["ac_electricity", "thermal_energy"]
    assert len(heat_pump.ports) == 3
    assert heat_pump.ports[0].commodity == "ac_electricity"
    assert heat_pump.ports[1].commodity == "thermal_energy"
    assert heat_pump.ports[2].commodity == "thermal_energy"
    assert heat_pump.ports[0].flow_direction == 1
    assert heat_pump.ports[1].flow_direction == 3
    assert heat_pump.ports[2].flow_direction == 3
    assert heat_pump.ports[0].phases == phases
    for attr in commodity_transformer_domain_object_attrs:
        assert hasattr(heat_pump, attr)
    for attr in ["heating_coefficient_of_performance", "cooling_coefficient_of_performance"]:
        assert hasattr(heat_pump, attr)


def test_multicommodity_bus():
    bus = commodity_transformer.MultiCommodityBus(name="bus")
    assert bus.name == "bus"
    assert isinstance(bus.uid, str)
    assert bus.commodity == allowed_commodities
    assert len(bus.ports) == len(allowed_commodities) * 2

    for i in range(len(allowed_commodities * 2)):
        assert bus.ports[i].commodity in allowed_commodities
        assert bus.ports[i].flow_direction == 3

    for attr in commodity_transformer_domain_object_attrs:
        assert hasattr(bus, attr)


@pytest.mark.parametrize(
    "partitions, expected_num_ports, commodity",
    [
        (None, len(allowed_commodities) * 2, allowed_commodities),
        ({"partition1": {Commodity.AC, Commodity.Thermal}}, 4, [Commodity.AC, Commodity.Thermal]),
        (
            {"partition1": {Commodity.AC, Commodity.Thermal}, "partition2": {Commodity.Thermal}},
            6,
            [Commodity.AC, Commodity.Thermal],
        ),
        (
            {
                "partition1": {Commodity.AC, Commodity.Thermal},
                "partition2": {Commodity.Thermal},
                "partition3": {Commodity.Gas},
            },
            8,
            [Commodity.AC, Commodity.Thermal, Commodity.Gas],
        ),
    ],
)
def test_partitionedmulticommodity_bus(partitions, expected_num_ports, commodity):
    bus = commodity_transformer.PartitionedMultiCommodityBus(name="bus", partitions=partitions)
    assert bus.name == "bus"
    assert isinstance(bus.uid, str)
    assert len(bus.ports) == expected_num_ports
    for attr in commodity_transformer_domain_object_attrs:
        assert hasattr(bus, attr)

    # Check we have the expected number of default ports based on the partitions
    partition_to_ports = defaultdict(list)
    for port in bus.ports:
        partition_to_ports[port.partition].append(port)

    for partition in bus.partitions.keys():
        assert len(partition_to_ports[partition]) == len(bus.partitions[partition]) * 2

    # Check the commodity is assigned correctly
    assert set(bus.commodity) == set(commodity)


@pytest.mark.parametrize("phases", [{Phase.A}, {Phase.B}, {Phase.C}, {Phase.A, Phase.B, Phase.C}])
def test_inverter(phases):
    inverter = commodity_transformer.Inverter(name="inverter", phases=phases)
    assert inverter.name == "inverter"
    assert isinstance(inverter.uid, str)
    assert inverter.commodity == ["ac_electricity", "dc_electricity"]
    assert len(inverter.ports) == 2
    assert inverter.ports[0].commodity == "ac_electricity"
    assert inverter.ports[1].commodity == "dc_electricity"
    assert inverter.ports[0].phases == phases
    assert inverter.ports[1].phases == {Phase.UNKNOWN}
    assert inverter.ports[0].flow_direction == 3
    assert inverter.ports[1].flow_direction == 3
    for attr in commodity_transformer_domain_object_attrs:
        assert hasattr(inverter, attr)


@pytest.mark.parametrize("phases", [{Phase.A}, {Phase.B}, {Phase.C}, {Phase.A, Phase.B, Phase.C}])
def test_inverter_predefined_ports(phases):
    ports = [
        ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Both, phases=phases),
        ElectricalPort(commodity=Commodity.DC, flow_direction=PortFlow.Both),
    ]
    inverter = commodity_transformer.Inverter(name="inverter", ports=ports)
    assert inverter.name == "inverter"
    assert isinstance(inverter.uid, str)
    assert inverter.commodity == ["ac_electricity", "dc_electricity"]
    assert inverter.phases == phases
    assert len(inverter.ports) == 2
    assert inverter.ports[0].commodity == "ac_electricity"
    assert inverter.ports[1].commodity == "dc_electricity"
    assert inverter.ports[0].phases == phases
    assert inverter.ports[1].phases == {Phase.UNKNOWN}
    assert inverter.ports[0].flow_direction == 3
    assert inverter.ports[1].flow_direction == 3
    for attr in commodity_transformer_domain_object_attrs:
        assert hasattr(inverter, attr)


def test_boiler_connection():
    """Connect an electrical grid to a chiller to a building and the thermal environment"""
    gas_grid = gas.GasGrid(name="gas_grid")
    boiler = commodity_transformer.Boiler(name="fred")
    building = thermal.Reservoir(name="CSIT")

    grid_boiler_connection = BaseConnection(asset1=gas_grid, asset2=boiler, p1=gas_grid.ports[0], p2=boiler.ports[0])
    boiler_building_connection = BaseConnection(
        asset1=boiler, asset2=building, p1=boiler.ports[1], p2=building.ports[-1]
    )

    for attr in constants.port_attrs:
        assert hasattr(grid_boiler_connection.p1, attr)
    for attr in constants.port_attrs:
        assert hasattr(grid_boiler_connection.p2, attr)
    assert isinstance(grid_boiler_connection.asset1, gas.GasGrid)
    assert isinstance(grid_boiler_connection.asset2, commodity_transformer.Boiler)

    for attr in constants.port_attrs:
        assert hasattr(boiler_building_connection.p1, attr)
    for attr in constants.port_attrs:
        assert hasattr(boiler_building_connection.p2, attr)
    assert isinstance(boiler_building_connection.asset1, commodity_transformer.Boiler)
    assert isinstance(boiler_building_connection.asset2, thermal.Reservoir)


def test_chiller_connection():
    """Connect a gas source to a boiler to a thermal load"""
    grid = electrical.ElectricalGrid(name="electrical_grid")
    chiller = commodity_transformer.Chiller(name="ice_cold")
    building = thermal.Reservoir(name="CSIT")
    atmosphere = thermal.EnvironmentReservoir(name="atmosphere")

    chiller.ports.append(thermal.ThermalPort(flow_direction=PortFlow.Export))

    grid_chiller_connection = BaseConnection(asset1=grid, asset2=chiller, p1=grid.ports[0], p2=chiller.ports[0])
    chiller_building_connection = BaseConnection(
        asset1=chiller, asset2=building, p1=chiller.ports[1], p2=building.ports[-1]
    )
    # Is this connection on the same Port?? Need to check and possibly update the test
    chiller_atmosphere_connection = BaseConnection(
        asset1=chiller, asset2=atmosphere, p1=chiller.ports[2], p2=atmosphere.ports[-1]
    )

    for attr in constants.port_attrs:
        assert hasattr(grid_chiller_connection.p1, attr)
    for attr in constants.port_attrs:
        assert hasattr(grid_chiller_connection.p2, attr)
    assert isinstance(grid_chiller_connection.asset1, electrical.ElectricalGrid)
    assert isinstance(grid_chiller_connection.asset2, commodity_transformer.Chiller)

    for attr in constants.port_attrs:
        assert hasattr(chiller_building_connection.p1, attr)
    for attr in constants.port_attrs:
        assert hasattr(chiller_building_connection.p2, attr)
    assert isinstance(chiller_building_connection.asset1, commodity_transformer.Chiller)
    assert isinstance(chiller_building_connection.asset2, thermal.Reservoir)

    for attr in constants.port_attrs:
        assert hasattr(chiller_atmosphere_connection.p1, attr)
    for attr in constants.port_attrs:
        assert hasattr(chiller_atmosphere_connection.p2, attr)
    assert isinstance(chiller_atmosphere_connection.asset1, commodity_transformer.Chiller)
    assert isinstance(chiller_atmosphere_connection.asset2, thermal.EnvironmentReservoir)


def test_heat_pump_connection():
    """Connect an electrical grid to heat pump to a building and atmosphere. Connect the building
    to the atmosphere too.
    """

    # List ports. Need this for explicit port connection, other we get a lot of 2 connections from
    # 1 port using automated connections.
    pump_ports = [
        electrical.ElectricalPort(
            name="heat_pump_to_grid_port", commodity=Commodity.AC, flow_direction=PortFlow.Import
        ),
        thermal.ThermalPort(
            name="heat_pump_to_building_port", commodity=Commodity.Thermal, flow_direction=PortFlow.Both
        ),
        thermal.ThermalPort(
            name="heat_pump_to_atmosphere_port", commodity=Commodity.Thermal, flow_direction=PortFlow.Both
        ),
    ]

    building_ports = [
        thermal.ThermalPort(
            name="building_to_heat_pump_port", commodity=Commodity.Thermal, flow_direction=PortFlow.Both
        ),
        thermal.ThermalPort(
            name="building_to_atmosphere_port", commodity=Commodity.Thermal, flow_direction=PortFlow.Both
        ),
    ]

    atmosphere_ports = [
        thermal.ThermalPort(
            name="atmosphere_to_heat_pump_port", commodity=Commodity.Thermal, flow_direction=PortFlow.Both
        ),
        thermal.ThermalPort(
            name="atmosphere_to_building_port", commodity=Commodity.Thermal, flow_direction=PortFlow.Both
        ),
    ]

    # Instantiate assets
    grid = electrical.ElectricalGrid(name="electrical_grid")
    pump = commodity_transformer.HeatPump(name="pumpy_mc_pumpface", ports=pump_ports)
    building = thermal.Reservoir(name="CSIT", ports=building_ports)
    atmosphere = thermal.EnvironmentReservoir(name="atmosphere", ports=atmosphere_ports)

    # Form connections, being explicit about port connections
    grid_pump_connection = BaseConnection(
        asset1=grid, asset2=pump, p1=grid.ports[0], p2=pump.ports_name_dict["heat_pump_to_grid_port"]
    )
    pump_building_connection = BaseConnection(
        asset1=pump,
        asset2=building,
        p1=pump.ports_name_dict["heat_pump_to_building_port"],
        p2=building.ports_name_dict["building_to_heat_pump_port"],
    )
    pump_atmosphere_connection = BaseConnection(
        asset1=pump,
        asset2=atmosphere,
        p1=pump.ports_name_dict["heat_pump_to_atmosphere_port"],
        p2=atmosphere.ports_name_dict["atmosphere_to_heat_pump_port"],
    )
    building_atmosphere_connection = BaseConnection(
        asset1=building,
        asset2=atmosphere,
        p1=building.ports_name_dict["building_to_atmosphere_port"],
        p2=atmosphere.ports_name_dict["atmosphere_to_building_port"],
    )
    for attr in constants.port_attrs:
        assert hasattr(grid_pump_connection.p1, attr)
    for attr in constants.port_attrs:
        assert hasattr(grid_pump_connection.p2, attr)
    assert isinstance(grid_pump_connection.asset1, electrical.ElectricalGrid)
    assert isinstance(grid_pump_connection.asset2, commodity_transformer.HeatPump)

    for attr in constants.port_attrs:
        assert hasattr(pump_building_connection.p1, attr)
    for attr in constants.port_attrs:
        assert hasattr(pump_building_connection.p2, attr)
    assert isinstance(pump_building_connection.asset1, commodity_transformer.HeatPump)
    assert isinstance(pump_building_connection.asset2, thermal.Reservoir)

    for attr in constants.port_attrs:
        assert hasattr(pump_atmosphere_connection.p1, attr)
    for attr in constants.port_attrs:
        assert hasattr(pump_atmosphere_connection.p2, attr)
    assert isinstance(pump_atmosphere_connection.asset1, commodity_transformer.HeatPump)
    assert isinstance(pump_atmosphere_connection.asset2, thermal.EnvironmentReservoir)

    for attr in constants.port_attrs:
        assert hasattr(building_atmosphere_connection.p1, attr)
    for attr in constants.port_attrs:
        assert hasattr(building_atmosphere_connection.p2, attr)
    assert isinstance(building_atmosphere_connection.asset1, thermal.Reservoir)
    assert isinstance(building_atmosphere_connection.asset2, thermal.EnvironmentReservoir)

    # check to see if all ports on building and atmosphere connections are unique
    ports = [
        pump_building_connection.p1.name,
        pump_building_connection.p2.name,
        pump_atmosphere_connection.p1.name,
        pump_atmosphere_connection.p2.name,
        building_atmosphere_connection.p1.name,
        building_atmosphere_connection.p2.name,
    ]
    assert len(ports) == len(set(ports)), (
        "Ports on connections should be unique, there's probably "
        "2 connections connected to 1 port if you're seeing this."
    )


def test_parameterised_chiller_default():
    chiller = commodity_transformer.ParameterisedChiller()
    assert chiller.commodity == [Commodity.AC, Commodity.Thermal]
    assert len(chiller.ports) == 2
    assert [_port.commodity for _port in chiller.ports] == [Commodity.AC, Commodity.Thermal]
    assert [_port.flow_direction for _port in chiller.ports] == [PortFlow.Import, PortFlow.Import]


def test_parameterised_chiller_with_attributes():
    chiller = commodity_transformer.ParameterisedChiller(
        nominal_coefficient_of_performance=2.5,
        max_cooling_capacity=(15, Units.WT),
        partial_load_cop={0: 0, 0.5: 1, 1: 0.9},
        temperature_dependent_cop={-10: 1, 10: 0.9, 50: 0.2},
        add_heat_rejection_port=True,
        heat_rejection_coefficient=1,
    )
    assert chiller.commodity == [Commodity.AC, Commodity.Thermal]
    assert len(chiller.ports) == 3
    assert [_port.commodity for _port in chiller.ports] == [Commodity.AC, Commodity.Thermal, Commodity.Thermal]
    assert [_port.flow_direction for _port in chiller.ports] == [PortFlow.Import, PortFlow.Import, PortFlow.Export]


def test_parameterised_chiller_partial_load_cop_error():
    """partial_load_cop dictionary values must be between 0 and 1"""
    with pytest.raises(ValueError):
        commodity_transformer.ParameterisedChiller(
            partial_load_cop={0: 0, 0.5: 2, 1: 0.9},
        )


def test_parameterised_chiller_partial_load_cop_error_2():
    """partial_load_cop dictionary keys must be between 0 and 1"""
    with pytest.raises(ValueError):
        commodity_transformer.ParameterisedChiller(
            partial_load_cop={0: 0, 1.5: 1, 1: 0.9},
        )


def test_parameterised_chiller_temperature_cop_error():
    """temperature_dependent_cop dictionary values must be between 0 and 1"""
    with pytest.raises(ValueError):
        commodity_transformer.ParameterisedChiller(
            temperature_dependent_cop={-10: 2, 10: 0.9, 50: 0.2},
        )


def test_parameterised_heatpump_default():
    heatpump = commodity_transformer.ParameterisedHeatPump()
    assert heatpump.commodity == [Commodity.AC, Commodity.Thermal]
    assert len(heatpump.ports) == 2
    assert [_port.commodity for _port in heatpump.ports] == [Commodity.AC, Commodity.Thermal]
    assert [_port.flow_direction for _port in heatpump.ports] == [PortFlow.Import, PortFlow.Both]


def test_parameterised_heatpump_with_attributes():
    heatpump = commodity_transformer.ParameterisedHeatPump(
        nominal_coefficient_of_performance_heating=2.5,
        nominal_coefficient_of_performance_cooling=1.5,
        max_heating_capacity=(10, Units.WT),
        max_cooling_capacity=(15, Units.WT),
        partial_load_cop_heating={0: 0, 0.5: 1, 1: 0.9},
        partial_load_cop_cooling={0: 0, 0.5: 1, 1: 0.9},
        temperature_dependent_cop_heating={-10: 1, 10: 0.9, 50: 0.2},
        temperature_dependent_cop_cooling={-10: 1, 10: 0.9, 50: 0.2},
        add_heat_intake_rejection_port=True,
        heat_intake_rejection_coefficient=1,
    )
    assert heatpump.commodity == [Commodity.AC, Commodity.Thermal]
    assert len(heatpump.ports) == 3
    assert [_port.commodity for _port in heatpump.ports] == [Commodity.AC, Commodity.Thermal, Commodity.Thermal]
    assert [_port.flow_direction for _port in heatpump.ports] == [PortFlow.Import, PortFlow.Both, PortFlow.Both]


def test_new_gas_boiler_no_attributes():
    boiler = commodity_transformer.SimpleGasBoiler()
    assert boiler.commodity == ["natural_gas", "thermal_energy"]
    assert len(boiler.ports) == 2
    assert boiler.ports[0].commodity == "natural_gas"
    assert boiler.ports[1].commodity == "thermal_energy"
    assert boiler.ports[0].flow_direction == 1
    assert boiler.ports[1].flow_direction == 2


def test_new_gas_boiler_with_attributes():
    boiler = commodity_transformer.SimpleGasBoiler(
        coefficient_of_performance=0.85,
        start_up_coefficient_of_performance=0.7,
        min_input=(100, Units.JPS),
        max_input=(2000, Units.JPS),
    )
    for attr in ["coefficient_of_performance", "start_up_coefficient_of_performance"]:
        assert hasattr(boiler, attr)


def test_hydro_turbine_with_attributes():
    turbine = commodity_transformer.HydroTurbine(
        coefficient_of_performance = 0.8,
        start_up_coefficient_of_performance = 0.6,
        min_water_input = (0, Units.M3pS),
        max_water_input = (100, Units.M3pS),
        max_power_output = (10**6, Units.W),
    )
    for attr in [
        "coefficient_of_performance",
        "start_up_coefficient_of_performance",
        "min_water_input",
        "max_water_input",
        "max_power_output",
    ]:
        assert hasattr(turbine, attr)


def test_hydro_reversible_turbine_with_attributes():
    turbine = commodity_transformer.HydroReversibleTurbine(
        generation_coefficient_of_performance = 0.9,
        start_up_generation_coefficient_of_performance = 0.7,
        pumping_coefficient_of_performance = 0.8,
        start_up_pumping_coefficient_of_performance = 0.6,
        min_water_input = (0, Units.M3pS),
        max_water_input = (100, Units.M3pS),
        max_eletrical_input = (10**6, Units.W),
        max_electrical_output = (10**6, Units.W),
    )
    for attr in [
        "generation_coefficient_of_performance",
        "start_up_generation_coefficient_of_performance",
        "pumping_coefficient_of_performance",
        "start_up_pumping_coefficient_of_performance",
        "min_water_input",
        "max_water_input",
        "max_electrical_input",
        "max_electrical_output",
    ]:
        print(attr)
        assert hasattr(turbine, attr)


def test_two_off_river_reservoir_reversible_turbine_pumped_hydro():
    turbine = commodity_transformer.HydroReversibleTurbine(
        generation_coefficient_of_performance=0.9,
        start_up_generation_coefficient_of_performance=0.7,
        pumping_coefficient_of_performance=0.8,
        start_up_pumping_coefficient_of_performance=0.6,
        min_water_input=(0, Units.M3pS),
        max_water_input=(100, Units.M3pS),
        max_eletrical_input=(10 ** 6, Units.W),
        max_electrical_output=(10 ** 6, Units.W),
    )

    upper_reservoir = hydro.HydroReservoir(name="upper_reservoir", rating_volume=(1000, Units.M3))
    lower_reservoir = hydro.HydroReservoir(name="lower_reservoir", rating_volume=(1100, Units.M3))
    grid = electrical.ElectricalGrid(name="grid")

    nodes = [turbine, upper_reservoir, lower_reservoir, grid]

    upper_reservoir_turbine_connection = BaseConnection(
        asset1=upper_reservoir,
        asset2=turbine,
        p1=upper_reservoir.ports[0],
        p2=turbine.ports[0],
    )

    turbine_lower_reservoir_connection = BaseConnection(
        asset1=turbine,
        asset2=lower_reservoir,
        p1=turbine.ports[1],
        p2=lower_reservoir.ports[0],
    )

    turbine_grid_connection = ElectricalConnection(
        asset1=turbine,
        asset2=grid,
        p1=turbine.ports[-1],
        p2=grid.ports[0],
    )

    connections = [upper_reservoir_turbine_connection, turbine_lower_reservoir_connection, turbine_grid_connection]
    mes_network = MESNetwork(nodes=nodes, connections=connections, ports_one_to_one=True)


def test_two_off_river_reservoir_reversible_turbine_pumped_hydro_autobuild():
    turbine = commodity_transformer.HydroReversibleTurbine(
        name="reversible_turbine",
        generation_coefficient_of_performance=0.9,
        start_up_generation_coefficient_of_performance=0.7,
        pumping_coefficient_of_performance=0.8,
        start_up_pumping_coefficient_of_performance=0.6,
        min_water_input=(0, Units.M3pS),
        max_water_input=(100, Units.M3pS),
        max_eletrical_input=(10 ** 6, Units.W),
        max_electrical_output=(10 ** 6, Units.W),
    )

    upper_reservoir = hydro.HydroReservoir(name="upper_reservoir", rating_volume=(1000, Units.M3))
    lower_reservoir = hydro.HydroReservoir(name="lower_reservoir", rating_volume=(1100, Units.M3))
    grid = electrical.ElectricalGrid(name="grid")

    nodes = [turbine, upper_reservoir, lower_reservoir, grid]

    connections = [
        (upper_reservoir, turbine),
        (turbine, lower_reservoir),
        (turbine, grid)
    ]

    builder = MESNetworkBuilder()
    mes_network = builder.build_network(nodes=nodes, connections=connections, ports_one_to_one=True)




def test_two_off_river_reservoir_turbine_pumped_hydro_autobuild():
    turbine = commodity_transformer.HydroTurbine(
        name="turbine",
        generation_coefficient_of_performance=0.9,
        start_up_generation_coefficient_of_performance=0.7,
        min_water_input=(0, Units.M3pS),
        max_water_input=(100, Units.M3pS),
        max_electrical_output=(10 ** 6, Units.W),
    )

    upper_reservoir = hydro.HydroReservoir(name="upper_reservoir", rating_volume=(1000, Units.M3), ports=[HydroPort(commodity=Commodity.Water, flow_direction=PortFlow.Export)])
    lower_reservoir = hydro.HydroReservoir(name="lower_reservoir", rating_volume=(1100, Units.M3), ports=[HydroPort(commodity=Commodity.Water, flow_direction=PortFlow.Import)])
    grid = electrical.ElectricalGrid(name="grid")

    nodes = [turbine, upper_reservoir, lower_reservoir, grid]

    connections = [
        (upper_reservoir, turbine),
        (turbine, lower_reservoir),
        (turbine, grid)
    ]

    builder = MESNetworkBuilder()
    mes_network = builder.build_network(nodes=nodes, connections=connections, ports_one_to_one=True)




