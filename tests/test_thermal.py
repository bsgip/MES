import constants
import numpy as np
import pytest

from mes.domain import thermal
from mes.domain.base import Connection as BaseConnection
from mes.domain.configuration import Units, Commodity, PortFlow

thermal_domain_object_attrs = list(thermal.ThermalDomainObject.schema()["properties"])


def test_thermal_line_construction():
    line = thermal.ThermalLine(name="thermal_pipe")
    assert line.name == "thermal_pipe"
    assert isinstance(line.uid, str)
    assert line.commodity == "thermal_energy"
    assert len(line.ports) == 2
    assert line.ports[0].commodity == "thermal_energy"
    assert line.ports[1].commodity == "thermal_energy"
    assert line.ports[0].flow_direction == 3
    assert line.ports[1].flow_direction == 3
    for attr in thermal_domain_object_attrs:
        assert hasattr(line, attr)


def test_reservoir_construction():
    res = thermal.Reservoir(name="reservoir")
    assert res.name == "reservoir"
    assert isinstance(res.uid, str)
    assert res.commodity == "thermal_energy"
    assert len(res.ports) == 2
    assert res.ports[0].commodity == "thermal_energy"
    assert res.ports[1].commodity == "thermal_energy"
    assert res.ports[0].flow_direction == 3
    assert res.ports[1].flow_direction == 3
    for attr in thermal_domain_object_attrs:
        assert hasattr(res, attr)


def test_environment_reservoir_construction():
    res = thermal.EnvironmentReservoir(name="env_reservoir")
    assert res.name == "env_reservoir"
    assert isinstance(res.uid, str)
    assert res.commodity == "thermal_energy"
    assert len(res.ports) == 2
    assert res.ports[0].commodity == "thermal_energy"
    assert res.ports[1].commodity == "thermal_energy"
    assert res.ports[0].flow_direction == 3
    assert res.ports[1].flow_direction == 3
    assert res.specific_heat_capacity == (np.inf, Units.JpKGK)
    assert res.loss_factor == (0, Units.WpM2S)
    for attr in thermal_domain_object_attrs:
        assert hasattr(res, attr)


def test_heat_exchanger_construction():
    ex = thermal.HeatExchanger(name="ex")
    assert ex.name == "ex"
    assert isinstance(ex.uid, str)
    assert ex.commodity == "thermal_energy"
    assert len(ex.ports) == 4
    assert ex.ports[0].commodity == "thermal_energy"
    assert ex.ports[1].commodity == "thermal_energy"
    assert ex.ports[0].flow_direction == 3
    assert ex.ports[1].flow_direction == 3
    for attr in thermal_domain_object_attrs:
        assert hasattr(ex, attr)


def test_magic_resistive_heater_construction():
    heater = thermal.MagicResistiveHeater(name="heater")
    assert heater.name == "heater"
    assert isinstance(heater.uid, str)
    assert heater.commodity == "thermal_energy"
    assert len(heater.ports) == 1
    assert heater.ports[0].commodity == "thermal_energy"
    assert heater.ports[0].flow_direction == 2
    assert heater.coefficient_of_performance == np.inf
    for attr in thermal_domain_object_attrs:
        assert hasattr(heater, attr)


def test_magic_heat_pump_construction():
    pump = thermal.MagicHeatPump(name="pump")
    assert pump.name == "pump"
    assert isinstance(pump.uid, str)
    assert pump.commodity == "thermal_energy"
    assert len(pump.ports) == 4
    assert pump.ports[0].commodity == "thermal_energy"
    assert pump.ports[0].flow_direction == 3
    assert pump.ports[1].commodity == "thermal_energy"
    assert pump.ports[1].flow_direction == 3
    assert pump.ports[2].commodity == "thermal_energy"
    assert pump.ports[2].flow_direction == 3
    assert pump.ports[3].commodity == "thermal_energy"
    assert pump.ports[3].flow_direction == 3
    assert pump.coefficient_of_performance == np.inf
    for attr in thermal_domain_object_attrs:
        assert hasattr(pump, attr)


def test_connect_two_reservoirs():
    res = thermal.Reservoir(name="reservoir")
    env_res = thermal.EnvironmentReservoir(name="env_reservoir")
    connection = BaseConnection(asset1=res, asset2=env_res, p1=res.ports[0], p2=env_res.ports[-1])

    for attr in constants.port_attrs:
        assert hasattr(connection.p1, attr)
    for attr in constants.port_attrs:
        assert hasattr(connection.p2, attr)
    assert isinstance(connection.asset1, thermal.Reservoir)
    assert isinstance(connection.asset2, thermal.EnvironmentReservoir)


def test_connect_two_reservoirs_via_magic_heat_pump():
    res = thermal.Reservoir(name="reservoir")
    env_res = thermal.EnvironmentReservoir(name="env_reservoir")
    heat_pump = thermal.MagicHeatPump(name="heat_pump")
    connection1 = BaseConnection(asset1=res, asset2=heat_pump, p1=res.ports[0], p2=heat_pump.ports[-1])
    connection2 = BaseConnection(asset1=heat_pump, asset2=env_res, p1=heat_pump.ports[0], p2=env_res.ports[-1])

    for attr in constants.port_attrs:
        assert hasattr(connection1.p1, attr)
    for attr in constants.port_attrs:
        assert hasattr(connection1.p2, attr)
    for attr in constants.port_attrs:
        assert hasattr(connection2.p1, attr)
    for attr in constants.port_attrs:
        assert hasattr(connection2.p2, attr)

    assert isinstance(connection1.asset1, thermal.Reservoir)
    assert isinstance(connection1.asset2, thermal.MagicHeatPump)
    assert isinstance(connection2.asset1, thermal.MagicHeatPump)
    assert isinstance(connection2.asset2, thermal.EnvironmentReservoir)


def test_connect_reservoir_to_magical_resistive_heater_via_line():
    res = thermal.Reservoir(name="reservoir")
    heater = thermal.MagicResistiveHeater(name="heater")
    line = thermal.ThermalLine(name="line")
    connection1 = BaseConnection(asset1=res, asset2=line, p1=res.ports[0], p2=line.ports[-1])
    connection2 = BaseConnection(asset1=line, asset2=heater, p1=line.ports[0], p2=heater.ports[-1])

    for attr in constants.port_attrs:
        assert hasattr(connection1.p1, attr)
    for attr in constants.port_attrs:
        assert hasattr(connection1.p2, attr)
    for attr in constants.port_attrs:
        assert hasattr(connection2.p1, attr)
    for attr in constants.port_attrs:
        assert hasattr(connection2.p2, attr)

    assert isinstance(connection1.asset1, thermal.Reservoir)
    assert isinstance(connection1.asset2, thermal.ThermalLine)
    assert isinstance(connection2.asset1, thermal.ThermalLine)
    assert isinstance(connection2.asset2, thermal.MagicResistiveHeater)


def test_simple_thermal_storage_construction_default():
    storage = thermal.SimpleThermalStorage()
    assert storage.commodity == "thermal_energy"
    assert len(storage.ports) == 1
    assert storage.ports[0].commodity == "thermal_energy"
    assert storage.ports[0].flow_direction == 3


def test_simple_thermal_storage_construction_default_two_ports():
    storage = thermal.SimpleThermalStorage(separate_in_out_ports=True)
    assert len(storage.ports) == 2
    for p in storage.ports:
        assert p.commodity == "thermal_energy"
    assert set([p.flow_direction.value for p in storage.ports]) == {1, 2}


def test_simple_thermal_storage_construction_with_attributes():
    storage = thermal.SimpleThermalStorage(
        max_operating_temperature=(100, Units.C),
        min_operating_temperature=(10, Units.C),
        storage_mass=(150, Units.KG),
        insulation_transmittance=(0.5, Units.WpM2K),
        surface_area=(25, Units.M2),
        specific_heat_capacity=(4000, Units.JpKGK),
    )
    assert storage.commodity == "thermal_energy"
    assert len(storage.ports) == 1
    assert storage.ports[0].commodity == "thermal_energy"
    assert storage.ports[0].flow_direction == 3
    for attr in list(thermal.SimpleThermalStorage.schema()["properties"]):
        assert hasattr(storage, attr)


def test_thermal_three_way_valve_construction_default_ports():
    valve = thermal.ThermalThreeWayValve(name="thermal_valve")
    assert valve.name == "thermal_valve"
    assert isinstance(valve.uid, str)
    assert valve.commodity == "thermal_energy"
    assert len(valve.ports) == 3
    for p in valve.ports:
        assert p.commodity == Commodity.Thermal
    input_ports = [p for p in valve.ports if "input" in p.name]
    output_ports = [p for p in valve.ports if "output" in p.name]
    assert len(input_ports) == 1
    assert len(output_ports) == 2
    assert input_ports[0].flow_direction == PortFlow.Import
    assert output_ports[0].flow_direction == PortFlow.Export
    assert output_ports[1].flow_direction == PortFlow.Export
    for attr in thermal_domain_object_attrs:
        assert hasattr(valve, attr)


def test_thermal_three_way_valve_construction_custom_ports():
    ports = [
        thermal.ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Import, name="custom_input_port"),
        thermal.ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Export, name="custom_output_port_1"),
        thermal.ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Export, name="custom_output_port_2"),
    ]
    valve = thermal.ThermalThreeWayValve(name="thermal_valve", ports=ports)
    assert valve.name == "thermal_valve"
    assert isinstance(valve.uid, str)
    assert valve.commodity == "thermal_energy"
    assert len(valve.ports) == 3
    for p in valve.ports:
        assert p.commodity == Commodity.Thermal
    input_ports = [p for p in valve.ports if "custom_input" in p.name]
    output_ports = [p for p in valve.ports if "custom_output" in p.name]
    assert len(input_ports) == 1
    assert len(output_ports) == 2
    assert input_ports[0].flow_direction == PortFlow.Import
    assert output_ports[0].flow_direction == PortFlow.Export
    assert output_ports[1].flow_direction == PortFlow.Export
    for attr in thermal_domain_object_attrs:
        assert hasattr(valve, attr)


def test_thermal_three_way_valve_construction_custom_ports_error_commodity_1():
    ports = [
        thermal.ThermalPort(commodity=Commodity.Water, flow_direction=PortFlow.Import, name="custom_input_port"),
        thermal.ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Export, name="custom_output_port_1"),
        thermal.ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Export, name="custom_output_port_2"),
    ]
    with pytest.raises(ValueError):
        valve = thermal.ThermalThreeWayValve(name="thermal_valve", ports=ports)


def test_thermal_three_way_valve_construction_custom_ports_error_port_number():
    ports = [
        thermal.ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Import, name="custom_input_port"),
        thermal.ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Export, name="custom_output_port_1"),
    ]
    with pytest.raises(ValueError):
        valve = thermal.ThermalThreeWayValve(name="thermal_valve", ports=ports)


def test_thermal_three_way_valve_construction_custom_ports_error_port_direction():
    ports = [
        thermal.ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Import, name="custom_input_port"),
        thermal.ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Import, name="custom_input_port_2"),
        thermal.ThermalPort(commodity=Commodity.Thermal, flow_direction=PortFlow.Export, name="custom_output_port_1"),
    ]
    with pytest.raises(ValueError):
        valve = thermal.ThermalThreeWayValve(name="thermal_valve", ports=ports)
