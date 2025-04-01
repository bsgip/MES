import constants
import pytest

from mes.domain import hydro, commodity_transformer, electrical
from mes.domain.base import Connection as BaseConnection
from mes.domain.configuration import Units, Commodity, PortFlow
from mes.domain.hydro import HydroPort

hydro_domain_object_attrs = list(hydro.HydroDomainObject.schema()["properties"])


def test_hydro_load_construction():
    hydro_load_attrs = list(hydro.HydroLoad.schema()["properties"])
    load = hydro.HydroLoad(name="boiler")
    assert load.name == "boiler"
    assert isinstance(load.uid, str)
    assert load.commodity == "water_in_energy_systems"
    assert len(load.ports) == 1
    assert load.ports[0].commodity == "water_in_energy_systems"
    assert load.ports[0].flow_direction == 1
    for attr in hydro_load_attrs:
        assert hasattr(load, attr)


def test_hydro_source_construction():
    hydro_source_attrs = list(hydro.HydroSource.schema()["properties"])
    source = hydro.HydroSource(name="hydro_tank")
    assert source.name == "hydro_tank"
    assert isinstance(source.uid, str)
    assert source.commodity == "water_in_energy_systems"
    assert len(source.ports) == 1
    assert source.ports[0].commodity == "water_in_energy_systems"
    assert source.ports[0].flow_direction == 2
    for attr in hydro_source_attrs:
        assert hasattr(source, attr)


def test_hydro_line_construction():
    hydro_line_attrs = list(hydro.HydroLine.schema()["properties"])
    line = hydro.HydroLine(name="big_pipe")
    assert line.name == "big_pipe"
    assert isinstance(line.uid, str)
    assert line.commodity == "water_in_energy_systems"
    assert len(line.ports) == 2
    assert line.ports[0].commodity == "water_in_energy_systems"
    assert line.ports[1].commodity == "water_in_energy_systems"
    assert line.ports[0].flow_direction == 3
    assert line.ports[1].flow_direction == 3
    for attr in hydro_line_attrs:
        assert hasattr(line, attr)


def test_hydro_reservoir_construction():
    reservoir = hydro.HydroReservoir(name="reservoir", rating_volume=(100, Units.M3))
    assert reservoir.name == "reservoir"
    assert isinstance(reservoir.uid, str)
    assert reservoir.commodity == "water_in_energy_systems"
    assert len(reservoir.ports) == 1
    assert reservoir.ports[0].commodity == "water_in_energy_systems"
    assert reservoir.ports[0].flow_direction == 3
    for attr in hydro_domain_object_attrs:
        assert hasattr(reservoir, attr)


def test_hydro_reservoir_construction_with_two_both_ports():
    ports = [
        HydroPort(commodity=Commodity.Water, flow_direction=PortFlow.Both),
        HydroPort(commodity=Commodity.Water, flow_direction=PortFlow.Both),
    ]

    reservoir = hydro.HydroReservoir(name="reservoir", rating_volume=(100, Units.M3), ports=ports)
    assert reservoir.name == "reservoir"
    assert isinstance(reservoir.uid, str)
    assert reservoir.commodity == "water_in_energy_systems"
    assert len(reservoir.ports) == 2
    assert reservoir.ports[0].commodity == "water_in_energy_systems"
    assert reservoir.ports[0].flow_direction == 3
    assert reservoir.ports[1].commodity == "water_in_energy_systems"
    assert reservoir.ports[1].flow_direction == 3
    for attr in hydro_domain_object_attrs:
        assert hasattr(reservoir, attr)


def test_hydro_reservoir_construction_with_one_import_and_one_export_ports():
    ports = [
        HydroPort(commodity=Commodity.Water, flow_direction=PortFlow.Export),
        HydroPort(commodity=Commodity.Water, flow_direction=PortFlow.Import),
    ]

    reservoir = hydro.HydroReservoir(name="reservoir", rating_volume=(100, Units.M3), ports=ports)
    assert reservoir.name == "reservoir"
    assert isinstance(reservoir.uid, str)
    assert reservoir.commodity == "water_in_energy_systems"
    assert len(reservoir.ports) == 2
    assert reservoir.ports[0].commodity == "water_in_energy_systems"
    assert reservoir.ports[0].flow_direction == 2
    assert reservoir.ports[1].commodity == "water_in_energy_systems"
    assert reservoir.ports[1].flow_direction == 1
    for attr in hydro_domain_object_attrs:
        assert hasattr(reservoir, attr)


def test_environment_hydro_reservoir_construction():
    reservoir = hydro.EnvironmentalHydroReservoir(name="atmosphere")
    assert reservoir.name == "atmosphere"
    assert isinstance(reservoir.uid, str)
    assert reservoir.commodity == "water_in_energy_systems"
    assert len(reservoir.ports) == 1
    assert reservoir.ports[0].commodity == "water_in_energy_systems"
    assert reservoir.ports[0].flow_direction == 3
    for attr in hydro_domain_object_attrs:
        assert hasattr(reservoir, attr)

