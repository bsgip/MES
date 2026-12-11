from mes.domain.commodity_transformer import Inverter
from mes.domain.electrical import (
    PV,
    ElectricalBus,
    ElectricalGrid,
    ElectricalLoad,
    ElectricBattery,
)
from mes.network import MESNetwork, MESNetworkBuilder


def build_btm_network() -> MESNetwork:
    """Builds a basic behind the meter electrical network with a load, and PV and battery connected via an inverter."""

    # Define each asset
    connection_point = ElectricalBus()
    grid = ElectricalGrid()
    inverter = Inverter()
    solar = PV()
    house = ElectricalLoad()
    battery = ElectricBattery()

    nodes = [connection_point, grid, inverter, solar, house, battery]

    # Define connected assets
    connections = [
        (grid, connection_point),
        (connection_point, house),
        (connection_point, inverter),
        (inverter, solar),
        (inverter, battery),
    ]

    builder = MESNetworkBuilder()
    mes_network = builder.build_network(nodes=nodes, connections=connections)

    return mes_network
