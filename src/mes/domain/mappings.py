from mes.domain.base import Connection as BaseConnection
from mes.domain.configuration import Commodity
from mes.domain.electrical import ElectricalConnection, ElectricalPort
from mes.domain.gas import GasPort
from mes.domain.hydro import HydroPort
from mes.domain.thermal import ThermalPort

# A map between commodity and port type
commodity_to_port_type = {
    Commodity.AC: ElectricalPort,
    Commodity.DC: ElectricalPort,
    Commodity.Carbon: GasPort,
    Commodity.Gas: GasPort,
    Commodity.Hydrogen: GasPort,
    Commodity.Thermal: ThermalPort,
    Commodity.Water: HydroPort,
}

# A map between commodity and connection type
commodity_to_connection_type = {
    Commodity.AC: ElectricalConnection,
    Commodity.DC: ElectricalConnection,
    Commodity.Gas: BaseConnection,
    Commodity.Thermal: BaseConnection,
    Commodity.Water: BaseConnection,
}
