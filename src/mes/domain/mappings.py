from mes.domain.configuration import Commodity
from mes.domain.electrical import ElectricalPort, ElectricalConnection
from mes.domain.gas import GasPort
from mes.domain.thermal import ThermalPort
from mes.domain.base import Connection as BaseConnection


# A map between commodity and port type
commodity_to_port_type = {
    Commodity.AC: ElectricalPort,
    Commodity.DC: ElectricalPort,
    Commodity.Gas: GasPort,
    Commodity.Thermal: ThermalPort,
}

# A map between commodity and connection type
commodity_to_connection_type = {
    Commodity.AC: ElectricalConnection,
    Commodity.DC: ElectricalConnection,
    Commodity.Gas: BaseConnection,
    Commodity.Thermal: BaseConnection,
}
