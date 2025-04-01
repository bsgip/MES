from mes import prebuilt_networks
from mes.domain import commodity_transformer, hydro
from mes.domain.configuration import Units, Commodity, PortFlow
from mes.domain.electrical import ElectricBattery
from mes.domain.hydro import HydroPort
from mes.network import MESNetworkBuilder


def test_build_nem_region_level_network():
    nem = prebuilt_networks.build_nem_region_level_network()

    assert len(nem.nodes) == 15
    assert len(nem.connections) == 14


def test_build_nem_region_level_network_hydro():
    # Get the prebuilt electrical region based NEM network
    nem = prebuilt_networks.build_nem_region_level_network()

    # Define the nodes required in a pumped hydro facility
    turbine = commodity_transformer.HydroTurbine(
        name="turbine",
        generation_coefficient_of_performance=0.9,
        start_up_generation_coefficient_of_performance=0.7,
        min_water_input=(0, Units.M3pS),
        max_water_input=(100, Units.M3pS),
        max_electrical_output=(10 ** 6, Units.W),
    )
    upper_reservoir = hydro.HydroReservoir(
        name="upper_reservoir", rating_volume=(1000, Units.M3),
        ports=[HydroPort(commodity=Commodity.Water, flow_direction=PortFlow.Export)]
    )
    lower_reservoir = hydro.HydroReservoir(
        name="lower_reservoir",
        rating_volume=(1100, Units.M3),
        ports=[HydroPort(commodity=Commodity.Water, flow_direction=PortFlow.Import)]
    )

    nodes = [turbine, upper_reservoir, lower_reservoir]

    # Define intra-pumped hydro connections and where it attaches too (NSW bus)
    connections = [
        (upper_reservoir, turbine),
        (turbine, lower_reservoir),
        (turbine, nem.get_node_name_to_node_mapping()["NSW"])
    ]

    builder = MESNetworkBuilder()

    # Add the pumped hydro to nem
    nem_with_pumped_hydro = builder.add_elements(
        mes_network=nem,
        nodes = nodes,
        connections = connections,
        ports_one_to_one=True,
    )

    assert len(nem_with_pumped_hydro.nodes) == 18
    assert len(nem_with_pumped_hydro.connections) == 17


def test_build_nem_region_level_network_and_pumped_hydro():
    # Get the prebuilt electrical region based NEM network
    nem = prebuilt_networks.build_nem_region_level_network()

    # Define the nodes required in an on river hydro facility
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

    nodes = [turbine, upper_reservoir, lower_reservoir]

    # Define intra-pumped hydro connections and where it attaches too (NSW bus)
    connections = [
        (upper_reservoir, turbine),
        (turbine, lower_reservoir),
        (turbine, nem.get_node_name_to_node_mapping()["NSW"])
    ]

    builder = MESNetworkBuilder()

    # Add the pumped hydro to nem
    nem_with_pumped_hydro = builder.add_elements(
        mes_network=nem,
        nodes = nodes,
        connections = connections,
        ports_one_to_one=True,
    )

    assert len(nem_with_pumped_hydro.nodes) == 18
    assert len(nem_with_pumped_hydro.connections) == 17

