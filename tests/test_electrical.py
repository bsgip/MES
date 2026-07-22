import pytest

from mes.domain import electrical
from mes.domain.configuration import Commodity, Phase, PortFlow, Units
from mes.domain.electrical import ElectricalConnection
from tests import constants

electrical_domain_object_attrs = list(
    electrical.ElectricalDomainObject.schema()["properties"]
)


def test_electrical_port_default_construction():
    port = electrical.ElectricalPort()
    assert port.commodity is Commodity.AC
    assert port.phases == {Phase.UNKNOWN}


@pytest.mark.parametrize(
    "commodity, phases, expected_phases",
    [
        (Commodity.AC, {Phase.UNKNOWN}, {Phase.UNKNOWN}),
        (Commodity.AC, {Phase.A}, {Phase.A}),
        (Commodity.DC, {Phase.UNKNOWN}, {Phase.UNKNOWN}),
        (
            Commodity.DC,
            {Phase.A},
            {Phase.UNKNOWN},
        ),  # DC ports can only ever have phases set to {Phase.Unknown}
        (Commodity.AC, [Phase.A, Phase.C], {Phase.A, Phase.C}),
    ],
)
def test_electrical_port_construction(commodity, phases, expected_phases):
    port = electrical.ElectricalPort(commodity=commodity, phases=phases)
    assert port.commodity is commodity
    assert port.phases == expected_phases


@pytest.mark.parametrize(
    "commodity, phases",
    [
        (
            Commodity.Thermal,
            {Phase.UNKNOWN},
        ),  # Thermal Commodity not allowed on ElectricalPort
        ("AC", {Phase.UNKNOWN}),  # "AC" not a Commodity instance
        (Commodity.AC, {"not-a-phase"}),  # Not a valid phase
        (Commodity.AC, Phase.UNKNOWN),  # Not a set of phases
    ],
)
def test_electrical_port_contruction_raises_validation_error(commodity, phases):
    with pytest.raises(ValueError):
        _ = electrical.ElectricalPort(commodity=commodity, phases=phases)


def test_electrical_line_construction():
    line_attrs = list(electrical.ElectricalLine.schema()["properties"])
    line = electrical.ElectricalLine(name="line")
    assert line.name == "line"
    assert isinstance(line.uid, str)
    assert line.commodity == "ac_electricity"
    assert len(line.ports) == 2
    assert line.ports[0].commodity == "ac_electricity"
    assert line.ports[1].commodity == "ac_electricity"
    assert line.ports[0].flow_direction == 3
    assert line.ports[1].flow_direction == 3
    for attr in line_attrs:
        assert hasattr(line, attr)


def test_electrical_load_construction():
    load_attrs = list(electrical.ElectricalLoad.schema()["properties"])
    load = electrical.ElectricalLoad(name="load")
    assert load.name == "load"
    assert isinstance(load.uid, str)
    assert load.commodity == "ac_electricity"
    assert len(load.ports) == 1
    assert load.ports[0].commodity == "ac_electricity"
    assert load.ports[0].flow_direction == 1
    for attr in load_attrs:
        assert hasattr(load, attr)


def test_electrical_bus_construction():
    bus_attrs = list(electrical.ElectricalBus.schema()["properties"])
    bus = electrical.ElectricalBus(name="bus", phases={Phase.A})
    assert bus.name == "bus"
    assert isinstance(bus.uid, str)
    assert bus.commodity == "ac_electricity"
    assert len(bus.ports) == 1
    assert bus.ports[0].commodity == "ac_electricity"
    assert bus.ports[0].phases == {Phase.A}
    assert bus.ports[0].flow_direction == 3
    for attr in bus_attrs:
        assert hasattr(bus, attr)


def test_electrical_grid_construction():
    grid_attrs = list(electrical.ElectricalGrid.schema()["properties"])
    grid = electrical.ElectricalGrid(name="grid")
    assert grid.name == "grid"
    assert isinstance(grid.uid, str)
    assert grid.commodity == "ac_electricity"
    assert len(grid.ports) == 1
    assert grid.ports[0].commodity == "ac_electricity"
    assert grid.ports[0].flow_direction == 3
    for attr in grid_attrs:
        assert hasattr(grid, attr)


def test_power_transformer_construction():
    transformer_attrs = list(electrical.PowerTransformer.schema()["properties"])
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
    for attr in transformer_attrs:
        assert hasattr(transformer, attr)


def test_pv_construction():
    pv_attrs = list(electrical.PV.schema()["properties"])
    pv = electrical.PV(name="pv")
    assert pv.name == "pv"
    assert isinstance(pv.uid, str)
    assert pv.commodity == "dc_electricity"
    assert len(pv.ports) == 1
    assert pv.ports[0].commodity == "dc_electricity"
    assert pv.ports[0].flow_direction == 2
    for attr in pv_attrs:
        assert hasattr(pv, attr)


def test_electric_battery_construction():
    battery_attrs = list(electrical.ElectricBattery.schema()["properties"])
    battery = electrical.ElectricBattery(name="battery")
    assert battery.name == "battery"
    assert isinstance(battery.uid, str)
    assert battery.commodity == "dc_electricity"
    assert len(battery.ports) == 1
    assert battery.ports[0].commodity == "dc_electricity"
    assert battery.ports[0].flow_direction == 3
    for attr in battery_attrs:
        assert hasattr(battery, attr)


def test_ev_construction():
    ev_attrs = list(electrical.EV.schema()["properties"])
    ev = electrical.EV(name="ev")
    assert ev.name == "ev"
    assert isinstance(ev.uid, str)
    assert ev.commodity == "ac_electricity"
    assert len(ev.ports) == 1
    assert ev.ports[0].commodity == "ac_electricity"
    assert ev.ports[0].flow_direction == 3
    for attr in ev_attrs:
        assert hasattr(ev, attr)


def test_ev_discharging_and_usage_discharging_power_handled():

    ev = electrical.EV(
        name="ev", p_discharge_max=(-10, Units.W), p_usage_discharge_max=(-99, Units.W)
    )

    assert ev.p_discharge_max[0] == -10
    assert ev.p_usage_discharge_max[0] == -99


# TODO: Write connection tests
def test_two_electrical_line_connection():
    line1 = electrical.ElectricalLine(name="line1")
    line2 = electrical.ElectricalLine(name="line2")
    connection1 = ElectricalConnection(
        asset1=line1, asset2=line2, p1=line1.ports[0], p2=line2.ports[-1]
    )
    for attr in constants.port_attrs:
        assert hasattr(connection1.p1, attr)
    for attr in constants.port_attrs:
        assert hasattr(connection1.p2, attr)
    assert isinstance(connection1.asset1, electrical.ElectricalLine)
    assert isinstance(connection1.asset2, electrical.ElectricalLine)


def test_house_to_grid_connections():
    commodity = Commodity.AC

    # Define assets
    load = electrical.ElectricalLoad(name="load", commodity=commodity, phases={Phase.A})
    grid = electrical.ElectricalGrid(name="grid", commodity=commodity, phases={Phase.A})

    # Define ports explicitly for the bus
    bus_ports = [
        electrical.ElectricalPort(
            name="port_to_load",
            commodity=commodity,
            flow_direction=PortFlow.Export,
            phases={Phase.A},
        ),
        electrical.ElectricalPort(
            name="port_to_grid",
            commodity=commodity,
            flow_direction=PortFlow.Both,
            phases={Phase.A},
        ),
    ]

    # Define bus
    bus = electrical.ElectricalBus(name="bus", commodity=commodity, ports=bus_ports)

    # Define connections
    connection_load = ElectricalConnection(
        asset1=bus,
        asset2=load,
        p1=bus.ports_name_dict["port_to_load"],
        p2=load.ports[-1],
    )
    connection_grid = ElectricalConnection(
        asset1=grid,
        asset2=bus,
        p1=grid.ports[0],
        p2=bus.ports_name_dict["port_to_grid"],
    )

    for attr in constants.port_attrs:
        assert hasattr(connection_load.p1, attr), f"Connection Port mission attr {attr}"
    for attr in constants.port_attrs:
        assert hasattr(connection_load.p2, attr), f"Connection Port mission attr {attr}"
    assert isinstance(connection_load.asset1, electrical.ElectricalBus), (
        "Wrong asset1 type on Connection_load "
    )
    assert isinstance(connection_load.asset2, electrical.ElectricalLoad), (
        "Wrong asset2 type on Connection_load "
    )

    for attr in constants.port_attrs:
        assert hasattr(connection_grid.p1, attr), f"Connection Port mission attr {attr}"
    for attr in constants.port_attrs:
        assert hasattr(connection_grid.p2, attr), f"Connection Port mission attr {attr}"
    assert isinstance(connection_grid.asset1, electrical.ElectricalGrid), (
        "Wrong asset1 type on Connection_load "
    )
    assert isinstance(connection_grid.asset2, electrical.ElectricalBus), (
        "Wrong asset1 type on Connection_load "
    )


def test_house_to_grid_flow_direction_mismatch():
    commodity = Commodity.AC

    # Define assets
    load = electrical.ElectricalLoad(name="load", commodity=commodity)
    grid = electrical.ElectricalGrid(name="grid", commodity=commodity)

    # Define ports explicitly for the bus. Incorrectly define port1 to be import
    bus_ports = [
        electrical.ElectricalPort(
            name="port_to_load", commodity=commodity, flow_direction=PortFlow.Import
        ),
        electrical.ElectricalPort(
            name="port_to_grid", commodity=commodity, flow_direction=PortFlow.Both
        ),
    ]

    # Define bus
    bus = electrical.ElectricalBus(name="bus", commodity=commodity, ports=bus_ports)

    # Define connections
    with pytest.raises(Exception):
        ElectricalConnection(
            asset1=bus,
            asset2=load,
            p1=bus.ports_name_dict["port_to_load"],
            p2=load.ports[-1],
        )

    connection_grid = ElectricalConnection(
        asset1=bus,
        asset2=grid,
        p1=bus.ports_name_dict["port_to_grid"],
        p2=grid.ports[-1],
    )
    assert connection_grid


def test_house_to_grid_phase_mismatch():
    commodity = Commodity.AC

    # Define assets
    load = electrical.ElectricalLoad(name="load", commodity=commodity, phases={Phase.B})
    grid = electrical.ElectricalGrid(name="grid", commodity=commodity, phases={Phase.C})

    # Define ports explicitly for the bus
    bus_ports = [
        electrical.ElectricalPort(
            name="port_to_load",
            commodity=commodity,
            flow_direction=PortFlow.Export,
            phases={Phase.A},
        ),
        electrical.ElectricalPort(
            name="port_to_grid",
            commodity=commodity,
            flow_direction=PortFlow.Both,
            phases={Phase.A},
        ),
    ]

    # Define bus
    bus = electrical.ElectricalBus(name="bus", commodity=commodity, ports=bus_ports)

    # Define connections, should through a phase mismatch error. Check that error exists.
    with pytest.raises(Exception):
        ElectricalConnection(
            asset1=bus,
            asset2=load,
            p1=bus.ports_name_dict["port_to_load"],
            p2=load.ports[-1],
        )

    with pytest.raises(Exception):
        ElectricalConnection(
            asset1=bus,
            asset2=grid,
            p1=bus.ports_name_dict["port_to_grid"],
            p2=grid.ports[-1],
        )
