import numpy as np
import pytest

from mes.domain import commodity_transformer, electrical, gas, thermal
from mes.domain.configuration import Units
from mes.domain.custom_types import ComplexTuple


def test_electrical_line_units_are_correct():
    eline = electrical.ElectricalLine(
        name="line",
        v_base=(10, Units.V),
        rating_va=(10e10, Units.VA),
        rating_a=(1.2e4, Units.A),
        length=(5, Units.M),
        impedance_r=(3.1415, Units.OHM),
        impedance_x=(1, Units.OHM),
        impedance_r0=(1.23, Units.OHM),
        impedance_x0=(1.34, Units.OHM),
    )
    assert eline.v_base == (10, Units.V)
    assert eline.rating_va == (10e10, Units.VA)
    assert eline.rating_a == (1.2e4, Units.A)
    assert eline.impedance_r == (3.1415, Units.OHM)
    assert eline.impedance_x == (1.0, Units.OHM)
    assert eline.impedance_r0 == (1.23, Units.OHM)
    assert eline.impedance_x0 == (1.34, Units.OHM)


def test_electrical_line_detects_negative_float_value():
    with pytest.raises(Exception) as e_info:
        electrical.ElectricalLine(
            name="line",
            v_base=(-10, Units.V),
            rating_va=(10e10, Units.VA),
            rating_a=(1.2e4, Units.A),
        )
    assert e_info


def test_electrical_line_detect_incorrect_units():
    for unit in Units:
        with pytest.raises(Exception) as e_info:
            electrical.ElectricalLine(
                name="line",
                v_base=(10, unit),
                rating_va=(10e10, unit),
                rating_a=(1.2e4, unit),
            )
        assert e_info


def test_electrical_load_units_are_correct():
    load = electrical.ElectricalLoad(
        name="load",
        s_nominal=(ComplexTuple(1, 2), Units.W),
    )
    assert load.s_nominal == (ComplexTuple(1, 2), Units.W)


def test_electrical_grid_units_are_correct():
    grid = electrical.ElectricalGrid(
        name="grid",
        v_setpoint=(256, Units.V),
    )
    assert grid.v_setpoint == (256, Units.V)


def test_electrical_source_units_are_correct():
    source = electrical.ElectricalSource(
        v_setpoint=(256, Units.V),
        p_min_output=(0, Units.W),
        p_max_output=(2000, Units.W),
        power_factor=0.1,
    )

    assert source.v_setpoint == (256, Units.V)
    assert source.p_min_output == (0, Units.W)
    assert source.p_max_output == (2000, Units.W)
    assert source.power_factor == 0.1


def test_electrical_source_p_min_less_than_p_max():
    with pytest.raises(Exception) as e_info:
        electrical.ElectricalSource(
            v_setpoint=(256, Units.V),
            p_min_output=(10, Units.W),
            p_max_output=(9, Units.W),
            power_factor=0.1,
        )
    assert e_info


def test_pv_units_are_correct():
    pv = electrical.PV(p_max=(5000, Units.W), v_max=(2000, Units.V), p_coeff=0.1, efficiency=50)

    assert pv.p_max == (5000, Units.W)
    assert pv.v_max == (2000, Units.V)
    assert pv.p_coeff == 0.1
    assert pv.efficiency == 50


def test_electric_battery_units_are_correct():
    battery = electrical.ElectricBattery(
        capacity=(100, Units.Ah),
        dod_limit=25,
        p_charge_max=(5000, Units.W),
        p_discharge_max=(5000, Units.W),
        charging_efficiency=90,
    )

    assert battery.capacity == (100, Units.Ah)
    assert battery.dod_limit == 25
    assert battery.p_charge_max == (5000, Units.W)
    assert battery.p_discharge_max == (5000, Units.W)
    assert battery.charging_efficiency == 90


def test_ev_units_are_correct():
    ev = electrical.EV(
        nominal_consumption=(5000, Units.WhpM),
    )

    assert ev.nominal_consumption == (5000, Units.WhpM)


def test_gas_line_units_are_correct():
    line = gas.GasLine(
        length=(10, Units.M),
        rating_pressure=(1e6, Units.Pa),
        rating_flow=(1e3, Units.M3pS),
    )

    assert line.length == (10, Units.M)
    assert line.rating_pressure == (1e6, Units.Pa)
    assert line.rating_flow == (1e3, Units.M3pS)


def test_gas_storage_units_are_correct():
    storage = gas.GasStorage(
        rating_energy=(1.2e3, Units.J),
        rating_volume=(3.2e1, Units.M3),
    )

    assert storage.rating_energy == (1.2e3, Units.J)
    assert storage.rating_volume == (3.2e1, Units.M3)


def test_gas_grid_units_are_correct():
    grid = gas.GasGrid()

    assert grid.rating_energy == (np.inf, Units.J)
    assert grid.rating_volume == (np.inf, Units.M3)


def test_thermal_line_units_are_correct():
    line = thermal.ThermalLine(
        rating_temperature=(400, Units.K),
        rating_flow=(41e3, Units.W),
        specific_heat_capacity=(9e9, Units.JpKGK),
        loss_factor=(1253, Units.WpM2S),
        length=(1000, Units.M),
        loss_per_unit_length=(9, Units.WpM),
    )

    assert line.rating_temperature == (400, Units.K)
    assert line.rating_flow == (41e3, Units.W)
    assert line.specific_heat_capacity == (9e9, Units.JpKGK)
    assert line.loss_factor == (1253, Units.WpM2S)
    assert line.length == (1000, Units.M)
    assert line.loss_per_unit_length == (9, Units.WpM)


def test_reservoir_units_are_correct():
    reservoir = thermal.Reservoir(surface_area=(3.214e12, Units.M2))
    assert reservoir.surface_area == (3.214e12, Units.M2)


def test_environmental_reservoir_units_are_correct():
    reservoir = thermal.EnvironmentReservoir()

    assert reservoir.specific_heat_capacity == (np.inf, Units.JpKGK)
    assert reservoir.loss_factor == (0, Units.WpM2S)


def test_heat_exchanger_units_are_correct():
    ex = thermal.HeatExchanger(
        heat_transfer_coefficient=(1111.2222, Units.WpM2K),
    )

    assert ex.heat_transfer_coefficient == (1111.2222, Units.WpM2K)


def test_boiler_units_are_correct():
    boiler = commodity_transformer.Boiler(min_input_power=(1000, Units.W), max_input_power=(2000, Units.W))

    assert boiler.min_input_power == (1000, Units.W)
    assert boiler.max_input_power == (2000, Units.W)
    assert boiler.min_input_power[0] < boiler.max_input_power[0]


def test_chiller_units_are_correct():
    chiller = commodity_transformer.Boiler(min_input_power=(1000, Units.W), max_input_power=(2000, Units.W))

    assert chiller.min_input_power == (1000, Units.W)
    assert chiller.max_input_power == (2000, Units.W)
    assert chiller.min_input_power[0] < chiller.max_input_power[0]


def test_heat_pump_units_are_correct():
    pump = commodity_transformer.Boiler(min_input_power=(1000, Units.W), max_input_power=(2000, Units.W))

    assert pump.min_input_power == (1000, Units.W)
    assert pump.max_input_power == (2000, Units.W)
    assert pump.min_input_power[0] < pump.max_input_power[0]


def test_inverter_units_are_correct():
    inverter = commodity_transformer.Inverter(
        p_ac_max=(1000, Units.W),
        p_dc_max=(2000, Units.W),
    )

    assert inverter.p_ac_max == (1000, Units.W)
    assert inverter.p_dc_max == (2000, Units.W)
