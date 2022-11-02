import pytest
from mes.domain import commodity_transformer, gas, thermal, electrical

from mes.domain.configuration import Commodity, PortFlow, Phase
from tests import constants


commodity_transformer_domain_object_attrs = [
    "commodity",
]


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


def test_chiller_construction():
    chiller = commodity_transformer.Chiller(name="ice_cold")
    assert chiller.name == "ice_cold"
    assert isinstance(chiller.uid, str)
    assert chiller.commodity == ["ac_electricity", "thermal_energy"]
    assert len(chiller.ports) == 3
    assert chiller.ports[0].commodity == "ac_electricity"
    assert chiller.ports[1].commodity == "thermal_energy"
    assert chiller.ports[2].commodity == "thermal_energy"
    assert chiller.ports[0].flow_direction == 1
    assert chiller.ports[1].flow_direction == 1
    assert chiller.ports[2].flow_direction == 2
    for attr in commodity_transformer_domain_object_attrs:
        assert hasattr(chiller, attr)
    for attr in ["coefficient_of_performance"]:
        assert hasattr(chiller, attr)


def test_heat_pump_construction():
    heat_pump = commodity_transformer.HeatPump(name="heat_pump")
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
    for attr in commodity_transformer_domain_object_attrs:
        assert hasattr(heat_pump, attr)
    for attr in [
        "heating_coefficient_of_performance",
        "cooling_coefficient_of_performance",
    ]:
        assert hasattr(heat_pump, attr)


def test_multicommodity_bus():
    bus = commodity_transformer.MultiCommodityBus(name="bus")
    assert bus.name == "bus"
    assert isinstance(bus.uid, str)
    assert bus.commodity == ["ac_electricity", "natural_gas"]
    assert len(bus.ports) == 4
    assert bus.ports[0].commodity == "ac_electricity"
    assert bus.ports[1].commodity == "natural_gas"
    assert bus.ports[2].commodity == "ac_electricity"
    assert bus.ports[3].commodity == "natural_gas"
    assert bus.ports[0].flow_direction == 3
    assert bus.ports[1].flow_direction == 1
    assert bus.ports[2].flow_direction == 3
    assert bus.ports[3].flow_direction == 2
    for attr in commodity_transformer_domain_object_attrs:
        assert hasattr(bus, attr)


def test_inverter():
    inverter = commodity_transformer.Inverter(name="inverter")
    assert inverter.name == "inverter"
    assert isinstance(inverter.uid, str)
    assert inverter.commodity == ["ac_electricity", "dc_electricity"]
    assert len(inverter.ports) == 2
    assert inverter.ports[0].commodity == "ac_electricity"
    assert inverter.ports[1].commodity == "dc_electricity"
    assert inverter.ports[0].flow_direction == 3
    assert inverter.ports[1].flow_direction == 3
    for attr in commodity_transformer_domain_object_attrs:
        assert hasattr(inverter, attr)


def test_boiler_connection():
    """Connect an electrical grid to a chiller to a building and the thermal environment"""
    gas_grid = gas.GasGrid(name="gas_grid")
    boiler = commodity_transformer.Boiler(name="fred")
    building = thermal.Reservoir(name="CSIT")

    grid_boiler_connection = gas_grid.connect_to(boiler)
    boiler_building_connection = boiler.connect_to(building)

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

    grid_chiller_connection = grid.connect_to(chiller)
    chiller_building_connection = chiller.connect_to(building)
    chiller_atmosphere_connection = chiller.connect_to(atmosphere)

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
    assert isinstance(
        chiller_atmosphere_connection.asset1, commodity_transformer.Chiller
    )
    assert isinstance(
        chiller_atmosphere_connection.asset2, thermal.EnvironmentReservoir
    )


def test_heat_pump_connection():
    """Connect an electrical grid to heat pump to a building and atmosphere. Connect the building
    to the atmosphere too.
    """

    # List ports. Need this for explicit port connection, other we get a lot of 2 connections from
    # 1 port using automated connections.
    pump_ports = [
        electrical.ElectricalPort(
            name="heat_pump_to_grid_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Import,
        ),
        thermal.ThermalPort(
            name="heat_pump_to_building_port",
            commodity=Commodity.Thermal,
            flow_direction=PortFlow.Both,
        ),
        thermal.ThermalPort(
            name="heat_pump_to_atmosphere_port",
            commodity=Commodity.Thermal,
            flow_direction=PortFlow.Both,
        ),
    ]

    building_ports = [
        thermal.ThermalPort(
            name="building_to_heat_pump_port",
            commodity=Commodity.Thermal,
            flow_direction=PortFlow.Both,
        ),
        thermal.ThermalPort(
            name="building_to_atmosphere_port",
            commodity=Commodity.Thermal,
            flow_direction=PortFlow.Both,
        ),
    ]

    atmosphere_ports = [
        thermal.ThermalPort(
            name="atmosphere_to_heat_pump_port",
            commodity=Commodity.Thermal,
            flow_direction=PortFlow.Both,
        ),
        thermal.ThermalPort(
            name="atmosphere_to_building_port",
            commodity=Commodity.Thermal,
            flow_direction=PortFlow.Both,
        ),
    ]

    # Instantiate assets
    grid = electrical.ElectricalGrid(name="electrical_grid")
    pump = commodity_transformer.HeatPump(name="pumpy_mc_pumpface", ports=pump_ports)
    building = thermal.Reservoir(name="CSIT", ports=building_ports)
    atmosphere = thermal.EnvironmentReservoir(name="atmosphere", ports=atmosphere_ports)

    # Form connections, being explicit about port connections
    grid_pump_connection = grid.connect_to(
        to_asset=pump,
        to_port=pump.ports_name_dict["heat_pump_to_grid_port"],
    )

    pump_building_connection = pump.connect_to(
        to_asset=building,
        self_port=pump.ports_name_dict["heat_pump_to_building_port"],
        to_port=building.ports_name_dict["building_to_heat_pump_port"],
    )

    pump_atmosphere_connection = pump.connect_to(
        to_asset=atmosphere,
        self_port=pump.ports_name_dict["heat_pump_to_atmosphere_port"],
        to_port=atmosphere.ports_name_dict["atmosphere_to_heat_pump_port"],
    )

    building_atmosphere_connection = building.connect_to(
        to_asset=atmosphere,
        self_port=building.ports_name_dict["building_to_atmosphere_port"],
        to_port=atmosphere.ports_name_dict["atmosphere_to_building_port"],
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
    assert isinstance(
        building_atmosphere_connection.asset2, thermal.EnvironmentReservoir
    )

    print(grid_pump_connection.p1)
    print(grid_pump_connection.p2)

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
