import pytest

from mes.domain import electrical
from mes.domain.configuration import Commodity, Phase, PortFlow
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
    for attr in electrical_domain_object_attrs:
        assert hasattr(line, attr)
    for attr in [
        "length",
        "impedance_r",
        "impedance_x",
        "impedance_r0",
        "impedance_x0",
    ]:
        assert hasattr(line, attr)


def test_electrical_load_construction():
    load = electrical.ElectricalLoad(name="load")
    assert load.name == "load"
    assert isinstance(load.uid, str)
    assert load.commodity == "ac_electricity"
    assert len(load.ports) == 1
    assert load.ports[0].commodity == "ac_electricity"
    assert load.ports[0].flow_direction == 1
    for attr in electrical_domain_object_attrs:
        assert hasattr(load, attr)
    for attr in ["wiring", "s_nominal"]:
        assert hasattr(load, attr)


def test_electrical_bus_construction():
    bus = electrical.ElectricalBus(name="bus")
    assert bus.name == "bus"
    assert isinstance(bus.uid, str)
    assert bus.commodity == "ac_electricity"
    assert len(bus.ports) == 1
    assert bus.ports[0].commodity == "ac_electricity"
    assert bus.ports[0].flow_direction == 3
    for attr in electrical_domain_object_attrs:
        assert hasattr(bus, attr)
    for attr in ["customer_ids"]:
        assert hasattr(bus, attr)


def test_electrical_grid_construction():
    grid = electrical.ElectricalGrid(name="grid")
    assert grid.name == "grid"
    assert isinstance(grid.uid, str)
    assert grid.commodity == "ac_electricity"
    assert len(grid.ports) == 1
    assert grid.ports[0].commodity == "ac_electricity"
    assert grid.ports[0].flow_direction == 3
    for attr in electrical_domain_object_attrs:
        assert hasattr(grid, attr)
    for attr in ["v_setpoint"]:
        assert hasattr(grid, attr)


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
    for attr in electrical_domain_object_attrs:
        assert hasattr(transformer, attr)
    for attr in [
        "vector_group",
        "num_primary_windings",
        "num_secondary_windings",
        "is_auto",
    ]:
        assert hasattr(transformer, attr)


def test_pv_construction():
    pv = electrical.PV(name="pv")
    assert pv.name == "pv"
    assert isinstance(pv.uid, str)
    assert pv.commodity == "dc_electricity"
    assert len(pv.ports) == 1
    assert pv.ports[0].commodity == "dc_electricity"
    assert pv.ports[0].flow_direction == 2
    for attr in electrical_domain_object_attrs:
        assert hasattr(pv, attr)
    for attr in ["commodity", "p_max", "v_max", "p_coeff", "efficiency"]:
        assert hasattr(pv, attr)


def test_electric_battery_construction():
    battery = electrical.ElectricBattery(name="battery")
    assert battery.name == "battery"
    assert isinstance(battery.uid, str)
    assert battery.commodity == "dc_electricity"
    assert len(battery.ports) == 1
    assert battery.ports[0].commodity == "dc_electricity"
    assert battery.ports[0].flow_direction == 3
    for attr in electrical_domain_object_attrs:
        assert hasattr(battery, attr)
    for attr in [
        "commodity",
        "capacity",
        "dod_limit",
        "p_charge_max",
        "p_discharge_max",
        "charging_efficiency",
    ]:
        assert hasattr(battery, attr)


def test_ev_construction():
    ev = electrical.EV(name="ev")
    assert ev.name == "ev"
    assert isinstance(ev.uid, str)
    assert ev.commodity == "dc_electricity"
    assert len(ev.ports) == 1
    assert ev.ports[0].commodity == "dc_electricity"
    assert ev.ports[0].flow_direction == 3
    for attr in electrical_domain_object_attrs:
        assert hasattr(ev, attr)
    for attr in [
        "commodity",
        "capacity",
        "dod_limit",
        "p_charge_max",
        "p_discharge_max",
        "charging_efficiency",
        "nominal_consumption",
    ]:
        assert hasattr(ev, attr)


# TODO: Write connection tests
def test_two_electrical_line_connection():
    line1 = electrical.ElectricalLine(name="line1")
    line2 = electrical.ElectricalLine(name="line2")
    connection1 = line1.connect_to(line2)
    for attr in constants.port_attrs:
        assert hasattr(connection1.p1, attr)
    for attr in constants.port_attrs:
        assert hasattr(connection1.p2, attr)
    assert isinstance(connection1.asset1, electrical.ElectricalLine)
    assert isinstance(connection1.asset2, electrical.ElectricalLine)


def test_house_to_grid_connections():
    commodity = Commodity.AC

    # Define assets
    load = electrical.ElectricalLoad(name="load", commodity=commodity, phases=[Phase.A])
    grid = electrical.ElectricalGrid(name="grid", commodity=commodity, phases=[Phase.A])

    # Define ports explicitly for the bus
    bus_ports = [
        electrical.ElectricalPort(
            name="port_to_load",
            commodity=commodity,
            flow_direction=PortFlow.Export,
            phases=[Phase.A],
        ),
        electrical.ElectricalPort(
            name="port_to_grid",
            commodity=commodity,
            flow_direction=PortFlow.Both,
            phases=[Phase.A],
        ),
    ]

    # Define bus
    bus = electrical.ElectricalBus(name="bus", commodity=commodity, ports=bus_ports)

    # Define connections
    connection_load = bus.connect_to(
        to_asset=load, self_port=bus.ports_name_dict["port_to_load"]
    )
    connection_grid = bus.connect_to(
        to_asset=grid, self_port=bus.ports_name_dict["port_to_grid"]
    )

    for attr in constants.port_attrs:
        assert hasattr(connection_load.p1, attr)
    for attr in constants.port_attrs:
        assert hasattr(connection_load.p2, attr)
    assert isinstance(connection_load.asset1, electrical.ElectricalBus)
    assert isinstance(connection_load.asset2, electrical.ElectricalLoad)

    for attr in constants.port_attrs:
        assert hasattr(connection_grid.p1, attr)
    for attr in constants.port_attrs:
        assert hasattr(connection_grid.p2, attr)
    assert isinstance(connection_grid.asset1, electrical.ElectricalBus)
    assert isinstance(connection_grid.asset2, electrical.ElectricalGrid)


def test_house_to_grid_flow_direction_mismatch():
    commodity = Commodity.AC

    # Define assets
    load = electrical.ElectricalLoad(name="load", commodity=commodity)
    grid = electrical.ElectricalGrid(name="grid", commodity=commodity)

    # Define ports explicitly for the bus. Incorrectly define port1 to be import
    bus_ports = [
        electrical.ElectricalPort(
            name="port_to_load",
            commodity=commodity,
            flow_direction=PortFlow.Import,
            phases=None,
        ),
        electrical.ElectricalPort(
            name="port_to_grid",
            commodity=commodity,
            flow_direction=PortFlow.Both,
            phases=None,
        ),
    ]

    # Define bus
    bus = electrical.ElectricalBus(name="bus", commodity=commodity, ports=bus_ports)

    # Define connections
    with pytest.raises(Exception) as e_info:
        connection_load = bus.connect_to(
            to_asset=load, self_port=bus.ports_name_dict["port_to_load"]
        )

    connection_grid = bus.connect_to(
        to_asset=grid, self_port=bus.ports_name_dict["port_to_grid"]
    )


def test_house_to_grid_phase_mismatch():
    commodity = Commodity.AC

    # Define assets
    load = electrical.ElectricalLoad(name="load", commodity=commodity, phases=[Phase.B])
    grid = electrical.ElectricalGrid(name="grid", commodity=commodity, phases=[Phase.C])

    # Define ports explicitly for the bus
    bus_ports = [
        electrical.ElectricalPort(
            name="port_to_load",
            commodity=commodity,
            flow_direction=PortFlow.Export,
            phases=[Phase.A],
        ),
        electrical.ElectricalPort(
            name="port_to_grid",
            commodity=commodity,
            flow_direction=PortFlow.Both,
            phases=[Phase.A],
        ),
    ]

    # Define bus
    bus = electrical.ElectricalBus(name="bus", commodity=commodity, ports=bus_ports)

    # Define connections, should through a phase mismatch error. Check that error exists.
    with pytest.raises(Exception) as e_info:
        connection_load = bus.connect_to(
            to_asset=load, self_port=bus.ports_name_dict["port_to_load"]
        )
    assert e_info

    with pytest.raises(Exception) as e_info:
        connection_grid = bus.connect_to(
            to_asset=grid, self_port=bus.ports_name_dict["port_to_grid"]
        )
    assert e_info
