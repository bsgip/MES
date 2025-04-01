from mes.domain.configuration import Commodity, PortFlow
from mes.domain.electrical import ElectricalBus, ElectricalLoad, ElectricalSource, ElectricalPort
from mes.network import MESNetwork, MESNetworkBuilder


def build_nem_region_level_network() -> MESNetwork:
    # # Define ports
    # nsw_ports = [
    #     ElectricalPort(name="NSW_to_VIC", commodity=Commodity.AC, flow_direction=PortFlow.Both),  # To VIC
    #     ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Export),  # To load
    #     ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Import),  # From generation
    # ]
    # qld_ports = [
    #     ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Both),  # To NSW
    #     ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Export),  # To load
    #     ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Import),  # From generation
    # ]
    # sa_ports = [
    #     ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Both),  # To SA
    #     ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Export),  # To load
    #     ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Import),  # From generation
    # ]
    # tas_ports = [
    #     ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Both),  # To VIC
    #     ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Export),  # To load
    #     ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Import),  # From generation
    # ]
    # vic_ports = [
    #     ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Both),  # To TAS
    #     ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Export),  # To load
    #     ElectricalPort(commodity=Commodity.AC, flow_direction=PortFlow.Import),  # From generation
    # ]
    #
    # # "Regions"
    # nsw = ElectricalBus(name="NSW", ports=nsw_ports)
    # qld = ElectricalBus(name="QLD", ports=qld_ports)
    # sa = ElectricalBus(name="SA", ports=sa_ports)
    # tas = ElectricalBus(name="TAS", ports=tas_ports)
    # vic = ElectricalBus(name="VIC", ports=vic_ports)

    nsw = ElectricalBus(name="NSW")
    qld = ElectricalBus(name="QLD")
    sa = ElectricalBus(name="SA")
    tas = ElectricalBus(name="TAS")
    vic = ElectricalBus(name="VIC")

    # Region Loads
    nsw_load = ElectricalLoad(name="NSW_load")
    qld_load = ElectricalLoad(name="QLD_load")
    sa_load = ElectricalLoad(name="SA_load")
    tas_load = ElectricalLoad(name="TAS_load")
    vic_load = ElectricalLoad(name="VIC_load")

    # Region generation
    nsw_source = ElectricalSource(name="NSW_source")
    qld_source = ElectricalSource(name="QLD_source")
    sa_source = ElectricalSource(name="SA_source")
    tas_source = ElectricalSource(name="TAS_source")
    vic_source = ElectricalSource(name="VIC_source")


    nodes = [
        nsw, qld, sa, tas, vic,
        nsw_load, qld_load, sa_load, tas_load, vic_load,
        nsw_source, qld_source, sa_source, tas_source, vic_source,
    ]

    connections = [
        (nsw, qld), (nsw, vic), (sa, vic), (tas, vic),
        (nsw, nsw_load), (nsw, nsw_source),
        (qld, qld_load), (qld, qld_source),
        (sa, sa_load), (sa, sa_source),
        (tas, tas_load), (tas, tas_source),
        (vic, vic_load), (vic, vic_source),
    ]

    builder = MESNetworkBuilder()

    nem = builder.build_network(nodes=nodes, connections=connections, ports_one_to_one=True)

    return nem

