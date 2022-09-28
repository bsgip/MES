import pytest
from mes.domain import electrical
from tests import constants

electrical_domain_object_attrs = [
    "commodity",
    "phases",
    "v_base",
    "rating_va",
    "rating_a",
]

def test_electrical_line_construction():
    line = electrical.ElectricalLine(name="line")
    assert line.name == "line"
    assert isinstance(line.uid, str)
    assert line.commodity == "ac_electricity"
    assert len(line.ports) == 2
    assert line.ports[0].commodity == "ac_electricity"
    assert line.ports[1].commodity == "ac_electricity"
    assert line.ports[0].flow_direction == 3
    assert line.ports[1].flow_direction == 3
    for attr in electrical_domain_object_attrs: assert hasattr(line, attr)
    for attr in ["length", "impedance_r", "impedance_x", "impedance_r0", "impedance_x0"]: assert hasattr(line, attr)

def test_electrical_load_construction():
    load = electrical.ElectricalLoad(name="load")
    assert load.name == "load"
    assert isinstance(load.uid, str)
    assert load.commodity == "ac_electricity"
    assert len(load.ports) == 1
    assert load.ports[0].commodity == "ac_electricity"
    assert load.ports[0].flow_direction == 1
    for attr in electrical_domain_object_attrs: assert hasattr(load, attr)
    for attr in ["wiring", "s_nominal"]: assert hasattr(load, attr)

def test_electrical_bus_construction():
    bus = electrical.ElectricalBus(name="bus")
    assert bus.name == "bus"
    assert isinstance(bus.uid, str)
    assert bus.commodity == "ac_electricity"
    assert len(bus.ports) == 1
    assert bus.ports[0].commodity == "ac_electricity"
    assert bus.ports[0].flow_direction == 3
    for attr in electrical_domain_object_attrs: assert hasattr(bus, attr)
    for attr in ["customer_ids"]: assert hasattr(bus, attr)

def test_electrical_grid_construction():
    grid = electrical.ElectricalGrid(name="grid")
    assert grid.name == "grid"
    assert isinstance(grid.uid, str)
    assert grid.commodity == "ac_electricity"
    assert len(grid.ports) == 1
    assert grid.ports[0].commodity == "ac_electricity"
    assert grid.ports[0].flow_direction == 3
    for attr in electrical_domain_object_attrs: assert hasattr(grid, attr)
    for attr in ["v_setpoint"]: assert hasattr(grid, attr)

def test_power_transformer_construction():
    transformer = electrical.PowerTransformer(name="transformer")
    assert transformer.name == "transformer"
    assert isinstance(transformer.uid, str)
    assert transformer.commodity == "ac_electricity"
    assert len(transformer.ports) == 2
    assert transformer.ports[0].commodity == "ac_electricity"
    assert transformer.ports[0].flow_direction == 3
    assert transformer.ports[1].commodity == "ac_electricity"
    assert transformer.ports[1].flow_direction == 3
    assert transformer.num_primary_windings == 1
    assert transformer.num_secondary_windings == 1
    for attr in electrical_domain_object_attrs: assert hasattr(transformer, attr)
    for attr in ["vector_group", "num_primary_windings", "num_secondary_windings", "is_auto"]: assert hasattr(transformer, attr)

def test_pv_construction():
    pv = electrical.PV(name="pv")
    assert pv.name == "pv"
    assert isinstance(pv.uid, str)
    assert pv.commodity == "dc_electricity"
    assert len(pv.ports) == 1
    assert pv.ports[0].commodity == "dc_electricity"
    assert pv.ports[0].flow_direction == 2
    for attr in electrical_domain_object_attrs: assert hasattr(pv, attr)
    for attr in ["commodity", "p_max", "v_max", "p_coeff", "efficiency"]: assert hasattr(pv, attr)

def test_electric_battery_construction():
    battery = electrical.ElectricBattery(name="battery")
    assert battery.name == "battery"
    assert isinstance(battery.uid, str)
    assert battery.commodity == "dc_electricity"
    assert len(battery.ports) == 1
    assert battery.ports[0].commodity == "dc_electricity"
    assert battery.ports[0].flow_direction == 3
    for attr in electrical_domain_object_attrs: assert hasattr(battery, attr)
    for attr in ["commodity", "capacity", "dod_limit", "p_charge_max", "p_discharge_max", "charging_efficiency"]: assert hasattr(battery, attr)

def test_ev_construction():
    ev = electrical.EV(name="ev")
    assert ev.name == "ev"
    assert isinstance(ev.uid, str)
    assert ev.commodity == "dc_electricity"
    assert len(ev.ports) == 1
    assert ev.ports[0].commodity == "dc_electricity"
    assert ev.ports[0].flow_direction == 3
    for attr in electrical_domain_object_attrs: assert hasattr(ev, attr)
    for attr in ["commodity", "capacity", "dod_limit", "p_charge_max", "p_discharge_max", "charging_efficiency", "nominal_consumption"]: assert hasattr(ev, attr)


#TODO: Write connection tests