import pytest
from mes.domain import thermal

def test_ThermalLine_construction():
    line = thermal.ThermalLine(name="thermal_pipe")
    assert line.name == "thermal_pipe"
    assert isinstance(line.uid, str)
    assert line.commodity == "thermal"
    assert len(line.ports) == 2
    assert line.ports[0].commodity == "thermal"
    assert line.ports[1].commodity == "thermal"
    assert line.ports[0].flow_direction == 3
    assert line.ports[1].flow_direction == 3

def test_AbstractThermalLoad_construction():
    # Connect a gas load and source together
    load = thermal.AbstractThermalLoad(name="pre_heater")
    assert load.name == "pre_heater"
    assert isinstance(load.uid, str)
    assert load.commodity == "thermal"
    assert len(load.ports) == 1
    assert load.ports[0].commodity == "thermal"
    assert load.ports[0].flow_direction == 1

def test_AbstractThermalSource_construction():
    source = thermal.AbstractThermalSource(name="supercomputer")
    assert source.name == "supercomputer"
    assert isinstance(source.uid, str)
    assert source.commodity == "thermal"
    assert len(source.ports) == 1
    assert source.ports[0].commodity == "thermal"
    assert source.ports[0].flow_direction == 2

def test_NetFlowThermalLoad_construction():
    # Connect a gas load and source together
    load = thermal.NetFlowThermalLoad(name="pre_heater")
    assert load.name == "pre_heater"
    assert isinstance(load.uid, str)
    assert load.commodity == "thermal"
    assert len(load.ports) == 1
    assert load.ports[0].commodity == "thermal"
    assert load.ports[0].flow_direction == 3

def test_NetFlowThermalSource_construction():
    source = thermal.NetFlowThermalSource(name="supercomputer")
    assert source.name == "supercomputer"
    assert isinstance(source.uid, str)
    assert source.commodity == "thermal"
    assert len(source.ports) == 1
    assert source.ports[0].commodity == "thermal"
    assert source.ports[0].flow_direction == 3


def test_NetFlowThermalStorage_construction():
    store = thermal.NetFlowThermalStorage(name="store")
    assert store.name == "store"
    assert isinstance(store.uid, str)
    assert store.commodity == "thermal"
    assert len(store.ports) == 1
    assert store.ports[0].commodity == "thermal"
    assert store.ports[0].flow_direction == 3


def test_ExplicitFlowThermalLoad_construction():
    # Connect a gas load and source together
    load = thermal.ExplicitFlowThermalLoad(name="pre_heater")
    assert load.name == "pre_heater"
    assert isinstance(load.uid, str)
    assert load.commodity == "thermal"
    assert len(load.ports) == 2
    assert load.ports[0].commodity == "thermal"
    assert load.ports[0].flow_direction == 3
    assert load.ports[1].commodity == "thermal"
    assert load.ports[1].flow_direction == 3

def test_ExplicitFlowThermalSource_construction():
    source = thermal.ExplicitFlowThermalSource(name="supercomputer")
    assert source.name == "supercomputer"
    assert isinstance(source.uid, str)
    assert source.commodity == "thermal"
    assert len(source.ports) == 2
    assert source.ports[0].commodity == "thermal"
    assert source.ports[0].flow_direction == 3
    assert source.ports[0].commodity == "thermal"
    assert source.ports[0].flow_direction == 3

def test_ExplicitFlowThermalStorage_construction():
    store = thermal.ExplicitFlowThermalStorage(name="store")
    assert store.name == "store"
    assert isinstance(store.uid, str)
    assert store.commodity == "thermal"
    assert len(store.ports) == 2
    assert store.ports[0].commodity == "thermal"
    assert store.ports[0].flow_direction == 3
    assert store.ports[1].commodity == "thermal"
    assert store.ports[1].flow_direction == 3


def test_NetFlowFlowThermalExchanger_construction():
    ex = thermal.NetFlowThermalExchanger(name="ex")
    assert ex.name == "ex"
    assert isinstance(ex.uid, str)
    assert ex.commodity == "thermal"
    assert len(ex.ports) == 2
    assert ex.ports[0].commodity == "thermal"
    assert ex.ports[0].flow_direction == 3
    assert ex.ports[0].name == "side1"
    assert ex.ports[1].commodity == "thermal"
    assert ex.ports[1].flow_direction == 3
    assert ex.ports[1].name == "side2"


def test_ExplicitFlowThermalExchanger_construction():
    ex = thermal.ExplicitFlowThermalExchanger(name="ex")
    assert ex.name == "ex"
    assert isinstance(ex.uid, str)
    assert ex.commodity == "thermal"
    assert len(ex.ports) == 4
    assert ex.ports[0].commodity == "thermal"
    assert ex.ports[0].flow_direction == 3
    assert ex.ports[0].name == "side1_p1"
    assert ex.ports[1].commodity == "thermal"
    assert ex.ports[1].flow_direction == 3
    assert ex.ports[1].name == "side1_p2"
    assert ex.ports[2].commodity == "thermal"
    assert ex.ports[2].flow_direction == 3
    assert ex.ports[2].name == "side2_p1"
    assert ex.ports[3].commodity == "thermal"
    assert ex.ports[3].flow_direction == 3
    assert ex.ports[3].name == "side2_p2"

def test_NetFlowThermalGrid_construction():
    grid = thermal.NetFlowThermalGrid(name="grid")
    assert grid.name == "grid"
    assert isinstance(grid.uid, str)
    assert grid.commodity == "thermal"
    assert len(grid.ports) == 1
    assert grid.ports[0].commodity == "thermal"
    assert grid.ports[0].flow_direction == 3


def test_ExplicitFlowThermalGrid_construction():
    grid = thermal.ExplicitFlowThermalGrid(name="grid")
    assert grid.name == "grid"
    assert isinstance(grid.uid, str)
    assert grid.commodity == "thermal"
    assert len(grid.ports) == 2
    assert grid.ports[0].commodity == "thermal"
    assert grid.ports[0].flow_direction == 3
    assert grid.ports[1].commodity == "thermal"
    assert grid.ports[1].flow_direction == 3


def test_connection_construction_between_abstract_objects():
     load = thermal.AbstractThermalLoad(name="pre_heater")
     source = thermal.AbstractThermalSource(name="boiler")
     connection = load.connect_to(source)

     assert connection.asset1 == load
     assert connection.asset2 == source
     assert isinstance(connection.p1, thermal.ThermalPort)
     assert isinstance(connection.p2, thermal.ThermalPort)

def test_connection_flow_mismatch_from_asset():
    load1 = thermal.AbstractThermalLoad(name="pre_heater1")
    load2 = thermal.AbstractThermalLoad(name="pre_heater2")
    source1 = thermal.AbstractThermalSource(name="supercomputer")
    source2 = thermal.AbstractThermalSource(name="supercomputer")

    with pytest.raises(Exception) as e_info:
        load1.connect_to(load2)

    with pytest.raises(Exception) as e_info:
        source1.connect_to(source2)

def test_connection_construction_between_net_flow_objects():
    load = thermal.NetFlowThermalLoad(name="pre_heater")
    pipe = thermal.ThermalLine(name="pipe")
    store = thermal.NetFlowThermalStorage(name="store")

    load_store_connection = load.connect_to(store)
    assert load_store_connection.asset1 == load
    assert load_store_connection.asset2 == store
    assert isinstance(load_store_connection.p1, thermal.ThermalPort)
    assert isinstance(load_store_connection.p2, thermal.ThermalPort)

    load_pipe_connection = load.connect_to(pipe)
    pipe_store_connection = pipe.connect_to(store)
    assert load_pipe_connection.asset1 == load
    assert load_pipe_connection.asset2 == pipe
    assert isinstance(load_store_connection.p1, thermal.ThermalPort)
    assert isinstance(load_store_connection.p2, thermal.ThermalPort)
    assert pipe_store_connection.asset1 == pipe
    assert pipe_store_connection.asset2 == store
    assert isinstance(pipe_store_connection.p1, thermal.ThermalPort)
    assert isinstance(pipe_store_connection.p2, thermal.ThermalPort)


def test_connection_construction_between_explicit_flow_objects():
    load = thermal.ExplicitFlowThermalLoad(name="pre_heater")
    store = thermal.ExplicitFlowThermalStorage(name="store")

    # Connect source and load directly
    load_store_connection_1 = load.connect_to(store)
    load_store_connection_2 = load.connect_to(store)

    assert load_store_connection_1.asset1 == load
    assert load_store_connection_1.asset2 == store
    assert isinstance(load_store_connection_1.p1, thermal.ThermalPort)
    assert isinstance(load_store_connection_1.p2, thermal.ThermalPort)
    assert load_store_connection_2.asset1 == load
    assert load_store_connection_2.asset2 == store
    assert isinstance(load_store_connection_2.p1, thermal.ThermalPort)
    assert isinstance(load_store_connection_2.p2, thermal.ThermalPort)

    # Connect source and load via two pipes
    pipe1 = thermal.ThermalLine(name="pipe1")
    pipe2 = thermal.ThermalLine(name="pipe2")

    load_pipe1_connection = load.connect_to(pipe1)
    load_pipe2_connection = load.connect_to(pipe2)
    pipe1_store_connection = pipe1.connect_to(store)
    pipe2_store_connection = pipe2.connect_to(store)

    assert load_pipe1_connection.asset1 == load
    assert load_pipe1_connection.asset2 == pipe1
    assert isinstance(load_pipe1_connection.p1, thermal.ThermalPort)
    assert isinstance(load_pipe1_connection.p2, thermal.ThermalPort)
    assert load_pipe2_connection.asset1 == load
    assert load_pipe2_connection.asset2 == pipe2
    assert isinstance(load_pipe2_connection.p1, thermal.ThermalPort)
    assert isinstance(load_pipe2_connection.p2, thermal.ThermalPort)

    assert pipe1_store_connection.asset1 == pipe1
    assert pipe1_store_connection.asset2 == store
    assert isinstance(load_pipe1_connection.p1, thermal.ThermalPort)
    assert isinstance(load_pipe1_connection.p2, thermal.ThermalPort)
    assert pipe2_store_connection.asset1 == pipe2
    assert pipe2_store_connection.asset2 == store
    assert isinstance(pipe2_store_connection.p1, thermal.ThermalPort)
    assert isinstance(pipe2_store_connection.p2, thermal.ThermalPort)


def test_connection_construction_with_explicit_flow_heat_exchanger():
    store = thermal.ExplicitFlowThermalStorage(name="store")
    ex = thermal.ExplicitFlowThermalExchanger(name="ex")
    load = thermal.ExplicitFlowThermalLoad(name="pre_heater")

    pipe_se1 = thermal.ThermalLine(name="store_ex_pipe_1")
    pipe_se2 = thermal.ThermalLine(name="store_ex_pipe_2")
    pipe_el1 = thermal.ThermalLine(name="ex_load_pipe_1")
    pipe_el2 = thermal.ThermalLine(name="ex_load_pipe_2")

    connection_s_pse1 = store.connect_to(pipe_se1)
    connection_s_pse2 = store.connect_to(pipe_se2)
    connection_pse1_ex = pipe_se1.connect_to(ex)
    connection_pse2_ex = pipe_se2.connect_to(ex)

    connection_ex_pel1 = ex.connect_to(pipe_el1)
    connection_ex_pel2 = ex.connect_to(pipe_el2)
    connection_pel1_l = pipe_el1.connect_to(load)
    connection_pel2_l = pipe_el2.connect_to(load)

    connections = [
        connection_s_pse1,
        connection_s_pse2,
        connection_pse1_ex,
        connection_pse2_ex,
        connection_ex_pel1,
        connection_ex_pel2,
        connection_pel1_l,
        connection_pel2_l,
    ]

    for connection in connections:
        assert isinstance(connection.p1, thermal.ThermalPort)
        assert isinstance(connection.p2, thermal.ThermalPort)
        assert connection.p1.flow_direction == 3
        assert connection.p2.flow_direction == 3

def test_connection_to_net_flow_thermal_grid():
    grid = thermal.NetFlowThermalGrid(name="grid")
    load = thermal.NetFlowThermalLoad(name="pre_heater")
    connection = load.connect_to(grid)

    assert isinstance(connection.p1, thermal.ThermalPort)
    assert isinstance(connection.p2, thermal.ThermalPort)
    assert connection.p1.flow_direction == 3
    assert connection.p2.flow_direction == 3

def test_connection_to_explicit_flow_thermal_grid():
    grid = thermal.ExplicitFlowThermalGrid(name="grid")
    load = thermal.ExplicitFlowThermalLoad(name="pre_heater")
    connection1 = load.connect_to(grid)
    connection2 = load.connect_to(grid)

    assert isinstance(connection1.p1, thermal.ThermalPort)
    assert isinstance(connection1.p2, thermal.ThermalPort)
    assert connection1.p1.flow_direction == 3
    assert connection1.p2.flow_direction == 3

    assert isinstance(connection2.p1, thermal.ThermalPort)
    assert isinstance(connection2.p2, thermal.ThermalPort)
    assert connection2.p1.flow_direction == 3
    assert connection2.p2.flow_direction == 3

