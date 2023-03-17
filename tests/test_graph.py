import networkx as nx
import pytest

from mes.domain import electrical, thermal
from mes.domain.commodity_transformer import CommodityTransformerDomainObject
from mes.graph_utils import graph
from mes.network import MESNetwork
from src.mes.domain.base import Commodity, Connection, PortFlow


def test_mes_network_to_graph_to_mes_network():
    grid_ports = [
        electrical.ElectricalPort(
            name="grid_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Export,
        ),
    ]
    load_ports = [
        electrical.ElectricalPort(
            name="load_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Import,
        ),
    ]

    grid = electrical.ElectricalGrid(name="grid", ports=grid_ports)
    load = electrical.ElectricalLoad(name="load", ports=load_ports)

    conn = grid.connect_to(load, self_port=grid.ports_name_dict["grid_port"], to_port=load.ports_name_dict["load_port"])

    mes_network = MESNetwork()
    mes_network = mes_network.add_elements(nodes=[grid, load], connections=[conn])

    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 1
    assert isinstance(mes_network.nodes[0], electrical.ElectricalGrid)
    assert isinstance(mes_network.nodes[1], electrical.ElectricalLoad)
    assert isinstance(mes_network.connections[0], Connection)
    assert isinstance(mes_network.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[0].asset1, electrical.ElectricalGrid)
    assert isinstance(mes_network.connections[0].asset2, electrical.ElectricalLoad)
    assert mes_network.connections[0].p1.commodity == Commodity.AC
    assert mes_network.connections[0].p2.commodity == Commodity.AC
    assert mes_network.connections[0].asset1.commodity == Commodity.AC
    assert mes_network.connections[0].asset2.commodity == Commodity.AC
    assert mes_network.connections[0].p1.flow_direction == 2
    assert mes_network.connections[0].p2.flow_direction == 1

    g = graph.from_mes_network(mes_network)
    assert isinstance(g, nx.MultiDiGraph)
    assert len(g.nodes) == 2
    assert isinstance(g.nodes["grid"]["obj"], electrical.ElectricalGrid)
    assert isinstance(g.nodes["load"]["obj"], electrical.ElectricalLoad)
    assert isinstance(g.nodes["grid"]["obj"].ports[0], electrical.ElectricalPort)
    assert isinstance(g.nodes["load"]["obj"].ports[0], electrical.ElectricalPort)
    assert g.nodes["grid"]["obj"].ports[0].flow_direction == 2
    assert g.nodes["load"]["obj"].ports[0].flow_direction == 1
    assert len(g.edges) == 1
    assert isinstance(g.edges[("grid", "load", "ac_electricity")]["obj"], Connection)
    with pytest.raises(KeyError):
        g.edges[("load", "grid", "ac_electricity")]
    assert g.edges[("grid", "load", "ac_electricity")]["obj"].p1.commodity == "ac_electricity"
    assert g.edges[("grid", "load", "ac_electricity")]["obj"].p2.commodity == "ac_electricity"
    assert g.edges[("grid", "load", "ac_electricity")]["obj"].p1.flow_direction == 2
    assert g.edges[("grid", "load", "ac_electricity")]["obj"].p2.flow_direction == 1

    m = graph.to_mes_network(g)
    assert isinstance(m, MESNetwork)
    assert mes_network == m
    assert len(m.nodes) == 2
    assert len(m.connections) == 1
    assert isinstance(m.nodes[0], electrical.ElectricalGrid)
    assert isinstance(m.nodes[1], electrical.ElectricalLoad)
    assert isinstance(m.connections[0], Connection)
    assert isinstance(m.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(m.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(m.connections[0].asset1, electrical.ElectricalGrid)
    assert isinstance(m.connections[0].asset2, electrical.ElectricalLoad)
    assert m.connections[0].p1.commodity == Commodity.AC
    assert m.connections[0].p2.commodity == Commodity.AC
    assert m.connections[0].asset1.commodity == Commodity.AC
    assert m.connections[0].asset2.commodity == Commodity.AC
    assert m.connections[0].p1.flow_direction == PortFlow.Export or 2
    assert m.connections[0].p2.flow_direction == PortFlow.Import or 1


def test_mes_network_to_graph_to_mes_network_reverse_connection():
    grid_ports = [
        electrical.ElectricalPort(
            name="grid_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Export,
        ),
    ]
    load_ports = [
        electrical.ElectricalPort(
            name="load_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Import,
        ),
    ]

    grid = electrical.ElectricalGrid(name="grid", ports=grid_ports)
    load = electrical.ElectricalLoad(name="load", ports=load_ports)

    conn = load.connect_to(grid, self_port=load.ports_name_dict["load_port"], to_port=grid.ports_name_dict["grid_port"])

    mes_network = MESNetwork()
    mes_network = mes_network.add_elements(nodes=[load, grid], connections=[conn])

    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 1
    assert isinstance(mes_network.nodes[0], electrical.ElectricalLoad)
    assert isinstance(mes_network.nodes[1], electrical.ElectricalGrid)
    assert isinstance(mes_network.connections[0], Connection)
    assert isinstance(mes_network.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[0].asset1, electrical.ElectricalLoad)
    assert isinstance(mes_network.connections[0].asset2, electrical.ElectricalGrid)
    assert mes_network.connections[0].p1.commodity == Commodity.AC
    assert mes_network.connections[0].p2.commodity == Commodity.AC
    assert mes_network.connections[0].asset1.commodity == Commodity.AC
    assert mes_network.connections[0].asset2.commodity == Commodity.AC
    assert mes_network.connections[0].p1.flow_direction == 1
    assert mes_network.connections[0].p2.flow_direction == 2

    g = graph.from_mes_network(mes_network)
    assert isinstance(g, nx.MultiDiGraph)
    assert len(g.nodes) == 2
    assert isinstance(g.nodes["grid"]["obj"], electrical.ElectricalGrid)
    assert isinstance(g.nodes["load"]["obj"], electrical.ElectricalLoad)
    assert isinstance(g.nodes["grid"]["obj"].ports[0], electrical.ElectricalPort)
    assert isinstance(g.nodes["load"]["obj"].ports[0], electrical.ElectricalPort)
    assert g.nodes["load"]["obj"].ports[0].flow_direction == 1
    assert g.nodes["grid"]["obj"].ports[0].flow_direction == 2
    assert len(g.edges) == 1
    assert isinstance(g.edges[("grid", "load", "ac_electricity")]["obj"], Connection)
    with pytest.raises(KeyError):
        g.edges[("load", "grid", "ac_electricity")]
    assert g.edges[("grid", "load", "ac_electricity")]["obj"].p1.commodity == "ac_electricity"
    assert g.edges[("grid", "load", "ac_electricity")]["obj"].p2.commodity == "ac_electricity"
    assert g.edges[("grid", "load", "ac_electricity")]["obj"].p1.flow_direction == 1
    assert g.edges[("grid", "load", "ac_electricity")]["obj"].p2.flow_direction == 2

    m = graph.to_mes_network(g)
    assert isinstance(m, MESNetwork)
    assert mes_network == m
    assert len(m.nodes) == 2
    assert len(m.connections) == 1
    assert isinstance(m.nodes[0], electrical.ElectricalLoad)
    assert isinstance(m.nodes[1], electrical.ElectricalGrid)
    assert isinstance(m.connections[0], Connection)
    assert isinstance(m.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(m.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(m.connections[0].asset1, electrical.ElectricalLoad)
    assert isinstance(m.connections[0].asset2, electrical.ElectricalGrid)
    assert m.connections[0].p1.commodity == Commodity.AC
    assert m.connections[0].p2.commodity == Commodity.AC
    assert m.connections[0].asset1.commodity == Commodity.AC
    assert m.connections[0].asset2.commodity == Commodity.AC
    assert m.connections[0].p1.flow_direction == 1
    assert m.connections[0].p2.flow_direction == 2


def test_mes_network_to_graph_to_mes_network_both_to_both_connection():
    grid_ports = [
        electrical.ElectricalPort(
            name="grid_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Both,
        ),
    ]
    load_ports = [
        electrical.ElectricalPort(
            name="load_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Both,
        ),
    ]

    grid = electrical.ElectricalGrid(name="grid", ports=grid_ports)
    load = electrical.ElectricalLoad(name="load", ports=load_ports)

    conn = load.connect_to(grid, self_port=load.ports_name_dict["load_port"], to_port=grid.ports_name_dict["grid_port"])

    mes_network = MESNetwork()
    mes_network = mes_network.add_elements(nodes=[load, grid], connections=[conn])

    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 1
    assert isinstance(mes_network.nodes[0], electrical.ElectricalLoad)
    assert isinstance(mes_network.nodes[1], electrical.ElectricalGrid)
    assert isinstance(mes_network.connections[0], Connection)
    assert isinstance(mes_network.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[0].asset1, electrical.ElectricalLoad)
    assert isinstance(mes_network.connections[0].asset2, electrical.ElectricalGrid)
    assert mes_network.connections[0].p1.commodity == Commodity.AC
    assert mes_network.connections[0].p2.commodity == Commodity.AC
    assert mes_network.connections[0].asset1.commodity == Commodity.AC
    assert mes_network.connections[0].asset2.commodity == Commodity.AC
    assert mes_network.connections[0].p1.flow_direction == PortFlow.Both or 3
    assert mes_network.connections[0].p2.flow_direction == PortFlow.Both or 3

    g = graph.from_mes_network(mes_network)
    assert isinstance(g, nx.MultiDiGraph)
    assert len(g.nodes) == 2
    assert isinstance(g.nodes["grid"]["obj"], electrical.ElectricalGrid)
    assert isinstance(g.nodes["load"]["obj"], electrical.ElectricalLoad)
    assert isinstance(g.nodes["grid"]["obj"].ports[0], electrical.ElectricalPort)
    assert isinstance(g.nodes["load"]["obj"].ports[0], electrical.ElectricalPort)
    assert g.nodes["grid"]["obj"].ports[0].flow_direction == 3
    assert g.nodes["load"]["obj"].ports[0].flow_direction == 3
    assert len(g.edges) == 2
    assert isinstance(g.edges[("grid", "load", "ac_electricity")]["obj"], Connection)
    assert isinstance(g.edges[("load", "grid", "ac_electricity")]["obj"], Connection)
    assert g.edges[("grid", "load", "ac_electricity")]["obj"].p1.commodity == "ac_electricity"
    assert g.edges[("grid", "load", "ac_electricity")]["obj"].p2.commodity == "ac_electricity"
    assert g.edges[("load", "grid", "ac_electricity")]["obj"].p1.commodity == "ac_electricity"
    assert g.edges[("load", "grid", "ac_electricity")]["obj"].p2.commodity == "ac_electricity"
    assert g.edges[("grid", "load", "ac_electricity")]["obj"].p1.flow_direction == 3
    assert g.edges[("grid", "load", "ac_electricity")]["obj"].p2.flow_direction == 3
    assert g.edges[("load", "grid", "ac_electricity")]["obj"].p1.flow_direction == 3
    assert g.edges[("load", "grid", "ac_electricity")]["obj"].p2.flow_direction == 3

    m = graph.to_mes_network(g)
    assert isinstance(m, MESNetwork)
    assert mes_network == m
    assert len(m.nodes) == 2
    assert len(m.connections) == 1
    assert isinstance(m.nodes[0], electrical.ElectricalLoad)
    assert isinstance(m.nodes[1], electrical.ElectricalGrid)
    assert isinstance(m.connections[0], Connection)
    assert isinstance(m.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(m.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(m.connections[0].asset1, electrical.ElectricalLoad)
    assert isinstance(m.connections[0].asset2, electrical.ElectricalGrid)
    assert m.connections[0].p1.commodity == Commodity.AC
    assert m.connections[0].p2.commodity == Commodity.AC
    assert m.connections[0].asset1.commodity == Commodity.AC
    assert m.connections[0].asset2.commodity == Commodity.AC
    assert m.connections[0].p1.flow_direction == PortFlow.Both or 3
    assert m.connections[0].p2.flow_direction == PortFlow.Both or 3


def test_parallel_edges_different_commodities():
    # Test case 1. Two assets, parallel edges, different commodities
    bus1_ports = [
        electrical.ElectricalPort(
            name="bus1_ac_import_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Import,
        ),
        thermal.ThermalPort(
            name="bus1_thermal_import_port",
            commodity=Commodity.Thermal,
            flow_direction=PortFlow.Import,
        ),
    ]

    bus2_ports = [
        electrical.ElectricalPort(
            name="bus2_ac_export_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Export,
        ),
        thermal.ThermalPort(
            name="bus2_thermal_export_port",
            commodity=Commodity.Thermal,
            flow_direction=PortFlow.Export,
        ),
    ]

    bus1 = CommodityTransformerDomainObject(ports=bus1_ports, name="ctdo_1")
    bus2 = CommodityTransformerDomainObject(ports=bus2_ports, name="ctdo_2")

    electrical_conn = bus1.connect_to(
        bus2, self_port=bus1.ports_name_dict["bus1_ac_import_port"], to_port=bus2.ports_name_dict["bus2_ac_export_port"]
    )

    thermal_conn = bus1.connect_to(
        bus2,
        self_port=bus1.ports_name_dict["bus1_thermal_import_port"],
        to_port=bus2.ports_name_dict["bus2_thermal_export_port"],
    )

    mes_network = MESNetwork()
    mes_network = mes_network.add_elements(nodes=[bus1, bus2], connections=[electrical_conn, thermal_conn])

    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 2
    assert isinstance(mes_network.nodes[0], CommodityTransformerDomainObject)
    assert isinstance(mes_network.nodes[1], CommodityTransformerDomainObject)
    assert isinstance(mes_network.connections[0], Connection)
    assert isinstance(mes_network.connections[1], Connection)
    assert isinstance(mes_network.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[1].p1, thermal.ThermalPort)
    assert isinstance(mes_network.connections[1].p2, thermal.ThermalPort)
    assert isinstance(mes_network.connections[0].asset1, CommodityTransformerDomainObject)
    assert isinstance(mes_network.connections[0].asset2, CommodityTransformerDomainObject)
    assert isinstance(mes_network.connections[1].asset1, CommodityTransformerDomainObject)
    assert isinstance(mes_network.connections[1].asset2, CommodityTransformerDomainObject)
    assert mes_network.connections[0].p1.commodity == Commodity.AC
    assert mes_network.connections[0].p2.commodity == Commodity.AC
    assert mes_network.connections[1].p1.commodity == Commodity.Thermal
    assert mes_network.connections[1].p2.commodity == Commodity.Thermal
    assert mes_network.connections[0].p1.flow_direction == 1
    assert mes_network.connections[0].p2.flow_direction == 2
    assert mes_network.connections[1].p1.flow_direction == 1
    assert mes_network.connections[1].p2.flow_direction == 2

    g = graph.from_mes_network(mes_network)

    # Test graph nodes
    assert len(g.edges) == 2
    assert isinstance(g, nx.MultiDiGraph)
    assert isinstance(g.nodes["ctdo_1"]["obj"], CommodityTransformerDomainObject)
    assert isinstance(g.nodes["ctdo_2"]["obj"], CommodityTransformerDomainObject)
    assert isinstance(g.nodes["ctdo_1"]["obj"].ports[0], electrical.ElectricalPort)
    assert isinstance(g.nodes["ctdo_1"]["obj"].ports[1], thermal.ThermalPort)
    assert isinstance(g.nodes["ctdo_2"]["obj"].ports[0], electrical.ElectricalPort)
    assert isinstance(g.nodes["ctdo_2"]["obj"].ports[1], thermal.ThermalPort)
    assert g.nodes["ctdo_1"]["obj"].ports[0].flow_direction == 1
    assert g.nodes["ctdo_1"]["obj"].ports[1].flow_direction == 1
    assert g.nodes["ctdo_2"]["obj"].ports[0].flow_direction == 2
    assert g.nodes["ctdo_2"]["obj"].ports[1].flow_direction == 2

    # Test graph edges
    assert len(g.edges) == 2
    assert isinstance(g.edges[("ctdo_2", "ctdo_1", "ac_electricity")]["obj"], Connection)
    assert isinstance(g.edges[("ctdo_2", "ctdo_1", "thermal_energy")]["obj"], Connection)
    assert g.edges[("ctdo_2", "ctdo_1", "ac_electricity")]["obj"].p1.commodity == "ac_electricity"
    assert g.edges[("ctdo_2", "ctdo_1", "ac_electricity")]["obj"].p2.commodity == "ac_electricity"
    assert g.edges[("ctdo_2", "ctdo_1", "thermal_energy")]["obj"].p1.commodity == "thermal_energy"
    assert g.edges[("ctdo_2", "ctdo_1", "thermal_energy")]["obj"].p2.commodity == "thermal_energy"

    m = graph.to_mes_network(g)
    assert isinstance(m, MESNetwork)
    assert mes_network == m
    assert len(m.nodes) == 2
    assert len(m.connections) == 2
    assert isinstance(m.nodes[0], CommodityTransformerDomainObject)
    assert isinstance(m.nodes[1], CommodityTransformerDomainObject)
    assert isinstance(m.connections[0], Connection)
    assert isinstance(m.connections[1], Connection)
    assert isinstance(m.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(m.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(m.connections[1].p1, thermal.ThermalPort)
    assert isinstance(m.connections[1].p2, thermal.ThermalPort)
    assert isinstance(m.connections[0].asset1, CommodityTransformerDomainObject)
    assert isinstance(m.connections[0].asset2, CommodityTransformerDomainObject)
    assert isinstance(m.connections[1].asset1, CommodityTransformerDomainObject)
    assert isinstance(m.connections[1].asset2, CommodityTransformerDomainObject)
    assert m.connections[0].p1.commodity == Commodity.AC
    assert m.connections[0].p2.commodity == Commodity.AC
    assert m.connections[1].p1.commodity == Commodity.Thermal
    assert m.connections[1].p2.commodity == Commodity.Thermal
    assert m.connections[0].p1.flow_direction == 1
    assert m.connections[0].p2.flow_direction == 2
    assert m.connections[1].p1.flow_direction == 1
    assert m.connections[1].p2.flow_direction == 2
    assert mes_network.connections[0].p1.uid == m.connections[0].p1.uid
    assert mes_network.connections[0].p2.uid == m.connections[0].p2.uid
    assert mes_network.connections[1].p1.uid == m.connections[1].p1.uid
    assert mes_network.connections[1].p2.uid == m.connections[1].p2.uid


def test_parallel_edges_same_commodity_different_directions():
    """MESNetwork Connection objects are agnostic to the order of connection, as it's detailed in
    the flow_direction attribute. However networkx MultiDiGraph edge objects define direction of
    flow by the order of the connections being fed into add_edges_from(). So there needs to be a
    function to check if flow is correct, and if not, flip the order when being fed into
    add_edges_from().

    Returns:
        None

    """

    bus1_ports = [
        electrical.ElectricalPort(
            name="bus1_ac_import_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Import,
        ),
        electrical.ElectricalPort(
            name="bus1_ac_export_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Export,
        ),
    ]

    bus2_ports = [
        electrical.ElectricalPort(
            name="bus2_ac_export_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Export,
        ),
        electrical.ElectricalPort(
            name="bus2_ac_import_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Import,
        ),
    ]

    bus1 = CommodityTransformerDomainObject(ports=bus1_ports, name="ctdo_1")
    bus2 = CommodityTransformerDomainObject(ports=bus2_ports, name="ctdo_2")

    electrical_conn1 = bus1.connect_to(
        bus2,
        self_port=bus1.ports_name_dict["bus1_ac_export_port"],
        to_port=bus2.ports_name_dict["bus2_ac_import_port"],
    )

    electrical_conn2 = bus2.connect_to(
        bus1, self_port=bus2.ports_name_dict["bus2_ac_export_port"], to_port=bus1.ports_name_dict["bus1_ac_import_port"]
    )

    mes_network = MESNetwork()
    mes_network = mes_network.add_elements(
        nodes=[bus1, bus2],
        connections=[electrical_conn1, electrical_conn2],
    )
    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 2
    assert isinstance(mes_network.nodes[0], CommodityTransformerDomainObject)
    assert isinstance(mes_network.nodes[1], CommodityTransformerDomainObject)
    assert isinstance(mes_network.connections[0], Connection)
    assert isinstance(mes_network.connections[1], Connection)
    assert isinstance(mes_network.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[1].p1, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[1].p2, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[0].asset1, CommodityTransformerDomainObject)
    assert isinstance(mes_network.connections[0].asset2, CommodityTransformerDomainObject)
    assert isinstance(mes_network.connections[1].asset1, CommodityTransformerDomainObject)
    assert isinstance(mes_network.connections[1].asset2, CommodityTransformerDomainObject)
    assert mes_network.connections[0].p1.commodity == Commodity.AC
    assert mes_network.connections[0].p2.commodity == Commodity.AC
    assert mes_network.connections[1].p1.commodity == Commodity.AC
    assert mes_network.connections[1].p2.commodity == Commodity.AC
    assert mes_network.connections[0].p1.flow_direction == 2
    assert mes_network.connections[0].p2.flow_direction == 1
    assert mes_network.connections[1].p1.flow_direction == 2
    assert mes_network.connections[1].p2.flow_direction == 1
    assert mes_network.connections[0].p1.name == "bus1_ac_export_port"
    assert mes_network.connections[0].p2.name == "bus2_ac_import_port"
    assert mes_network.connections[1].p1.name == "bus2_ac_export_port"
    assert mes_network.connections[1].p2.name == "bus1_ac_import_port"

    g = graph.from_mes_network(mes_network)

    # Test graph nodes
    assert len(g.edges) == 2
    assert isinstance(g, nx.MultiDiGraph)
    assert isinstance(g.nodes["ctdo_1"]["obj"], CommodityTransformerDomainObject)
    assert isinstance(g.nodes["ctdo_2"]["obj"], CommodityTransformerDomainObject)
    assert isinstance(g.nodes["ctdo_1"]["obj"].ports[0], electrical.ElectricalPort)
    assert isinstance(g.nodes["ctdo_1"]["obj"].ports[1], electrical.ElectricalPort)
    assert isinstance(g.nodes["ctdo_2"]["obj"].ports[0], electrical.ElectricalPort)
    assert isinstance(g.nodes["ctdo_2"]["obj"].ports[1], electrical.ElectricalPort)
    assert g.nodes["ctdo_1"]["obj"].ports[0].flow_direction == 1
    assert g.nodes["ctdo_1"]["obj"].ports[1].flow_direction == 2
    assert g.nodes["ctdo_2"]["obj"].ports[0].flow_direction == 2
    assert g.nodes["ctdo_2"]["obj"].ports[1].flow_direction == 1

    # Test graph edges
    assert len(g.edges) == 2
    assert isinstance(g.edges[("ctdo_2", "ctdo_1", "ac_electricity")]["obj"], Connection)
    assert isinstance(g.edges[("ctdo_2", "ctdo_1", "ac_electricity")]["obj"], Connection)
    assert g.edges[("ctdo_2", "ctdo_1", "ac_electricity")]["obj"].p1.commodity == "ac_electricity"
    assert g.edges[("ctdo_2", "ctdo_1", "ac_electricity")]["obj"].p2.commodity == "ac_electricity"
    assert g.edges[("ctdo_2", "ctdo_1", "ac_electricity")]["obj"].p1.commodity == "ac_electricity"
    assert g.edges[("ctdo_2", "ctdo_1", "ac_electricity")]["obj"].p2.commodity == "ac_electricity"

    m = graph.to_mes_network(g)

    assert isinstance(m, MESNetwork)
    assert mes_network == m
    assert len(m.nodes) == 2
    assert len(m.connections) == 2
    assert isinstance(m.nodes[0], CommodityTransformerDomainObject)
    assert isinstance(m.nodes[1], CommodityTransformerDomainObject)
    assert isinstance(m.connections[0], Connection)
    assert isinstance(m.connections[1], Connection)
    assert isinstance(m.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(m.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(m.connections[1].p1, electrical.ElectricalPort)
    assert isinstance(m.connections[1].p2, electrical.ElectricalPort)
    assert isinstance(m.connections[0].asset1, CommodityTransformerDomainObject)
    assert isinstance(m.connections[0].asset2, CommodityTransformerDomainObject)
    assert isinstance(m.connections[1].asset1, CommodityTransformerDomainObject)
    assert isinstance(m.connections[1].asset2, CommodityTransformerDomainObject)
    assert m.connections[0].p1.commodity == Commodity.AC
    assert m.connections[0].p2.commodity == Commodity.AC
    assert m.connections[1].p1.commodity == Commodity.AC
    assert m.connections[1].p2.commodity == Commodity.AC
    assert m.connections[0].p1.flow_direction == 2
    assert m.connections[0].p2.flow_direction == 1
    assert m.connections[1].p1.flow_direction == 2
    assert m.connections[1].p2.flow_direction == 1
    assert m.connections[0].p1.name == "bus1_ac_export_port"
    assert m.connections[0].p2.name == "bus2_ac_import_port"
    assert m.connections[1].p1.name == "bus2_ac_export_port"
    assert m.connections[1].p2.name == "bus1_ac_import_port"
    assert mes_network.connections[0].p1.uid == m.connections[0].p1.uid
    assert mes_network.connections[0].p2.uid == m.connections[0].p2.uid
    assert mes_network.connections[1].p1.uid == m.connections[1].p1.uid
    assert mes_network.connections[1].p2.uid == m.connections[1].p2.uid


def test_parallel_edges_same_commodity_different_directions_reverse_one_connection():
    """MESNetwork Connection objects are agnostic to the order of connection, as it's detailed in
    the flow_direction attribute. However networkx MultiDiGraph edge objects define direction of
    flow by the order of the connections being fed into add_edges_from(). So there needs to be a
    function to check if flow is correct, and if not, flip the order when being fed into
    add_edges_from().

    Returns:
        None

    """

    bus1_ports = [
        electrical.ElectricalPort(
            name="bus1_ac_import_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Import,
        ),
        electrical.ElectricalPort(
            name="bus1_ac_export_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Export,
        ),
    ]

    bus2_ports = [
        electrical.ElectricalPort(
            name="bus2_ac_export_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Export,
        ),
        electrical.ElectricalPort(
            name="bus2_ac_import_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Import,
        ),
    ]

    bus1 = CommodityTransformerDomainObject(ports=bus1_ports, name="ctdo_1")
    bus2 = CommodityTransformerDomainObject(ports=bus2_ports, name="ctdo_2")

    electrical_conn1 = bus1.connect_to(
        bus2,
        self_port=bus1.ports_name_dict["bus1_ac_export_port"],
        to_port=bus2.ports_name_dict["bus2_ac_import_port"],
    )

    electrical_conn2 = bus1.connect_to(
        bus2,
        self_port=bus1.ports_name_dict["bus1_ac_import_port"],
        to_port=bus2.ports_name_dict["bus2_ac_export_port"],
    )

    mes_network = MESNetwork()
    mes_network = mes_network.add_elements(
        nodes=[bus1, bus2],
        connections=[electrical_conn1, electrical_conn2],
    )

    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 2
    assert isinstance(mes_network.nodes[0], CommodityTransformerDomainObject)
    assert isinstance(mes_network.nodes[1], CommodityTransformerDomainObject)
    assert isinstance(mes_network.connections[0], Connection)
    assert isinstance(mes_network.connections[1], Connection)
    assert isinstance(mes_network.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[1].p1, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[1].p2, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[0].asset1, CommodityTransformerDomainObject)
    assert isinstance(mes_network.connections[0].asset2, CommodityTransformerDomainObject)
    assert isinstance(mes_network.connections[1].asset1, CommodityTransformerDomainObject)
    assert isinstance(mes_network.connections[1].asset2, CommodityTransformerDomainObject)
    assert mes_network.connections[0].p1.commodity == Commodity.AC
    assert mes_network.connections[0].p2.commodity == Commodity.AC
    assert mes_network.connections[1].p1.commodity == Commodity.AC
    assert mes_network.connections[1].p2.commodity == Commodity.AC
    assert mes_network.connections[0].p1.flow_direction == 2
    assert mes_network.connections[0].p2.flow_direction == 1
    assert mes_network.connections[1].p1.flow_direction == 1
    assert mes_network.connections[1].p2.flow_direction == 2
    assert mes_network.connections[0].p1.name == "bus1_ac_export_port"
    assert mes_network.connections[0].p2.name == "bus2_ac_import_port"
    assert mes_network.connections[1].p1.name == "bus1_ac_import_port"
    assert mes_network.connections[1].p2.name == "bus2_ac_export_port"

    g = graph.from_mes_network(mes_network)

    # Test graph nodes
    assert len(g.edges) == 2
    assert isinstance(g, nx.MultiDiGraph)
    assert isinstance(g.nodes["ctdo_1"]["obj"], CommodityTransformerDomainObject)
    assert isinstance(g.nodes["ctdo_2"]["obj"], CommodityTransformerDomainObject)
    assert isinstance(g.nodes["ctdo_1"]["obj"].ports[0], electrical.ElectricalPort)
    assert isinstance(g.nodes["ctdo_1"]["obj"].ports[1], electrical.ElectricalPort)
    assert isinstance(g.nodes["ctdo_2"]["obj"].ports[0], electrical.ElectricalPort)
    assert isinstance(g.nodes["ctdo_2"]["obj"].ports[1], electrical.ElectricalPort)
    assert g.nodes["ctdo_1"]["obj"].ports[0].flow_direction == 1
    assert g.nodes["ctdo_1"]["obj"].ports[1].flow_direction == 2
    assert g.nodes["ctdo_2"]["obj"].ports[0].flow_direction == 2
    assert g.nodes["ctdo_2"]["obj"].ports[1].flow_direction == 1

    # Test graph edges
    assert len(g.edges) == 2
    assert isinstance(g.edges[("ctdo_2", "ctdo_1", "ac_electricity")]["obj"], Connection)
    assert isinstance(g.edges[("ctdo_2", "ctdo_1", "ac_electricity")]["obj"], Connection)
    assert g.edges[("ctdo_2", "ctdo_1", "ac_electricity")]["obj"].p1.commodity == "ac_electricity"
    assert g.edges[("ctdo_2", "ctdo_1", "ac_electricity")]["obj"].p2.commodity == "ac_electricity"
    assert g.edges[("ctdo_2", "ctdo_1", "ac_electricity")]["obj"].p1.commodity == "ac_electricity"
    assert g.edges[("ctdo_2", "ctdo_1", "ac_electricity")]["obj"].p2.commodity == "ac_electricity"

    m = graph.to_mes_network(g)

    assert isinstance(m, MESNetwork)
    assert mes_network == m
    assert len(m.nodes) == 2
    assert len(m.connections) == 2
    assert isinstance(m.nodes[0], CommodityTransformerDomainObject)
    assert isinstance(m.nodes[1], CommodityTransformerDomainObject)
    assert isinstance(m.connections[0], Connection)
    assert isinstance(m.connections[1], Connection)
    assert isinstance(m.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(m.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(m.connections[1].p1, electrical.ElectricalPort)
    assert isinstance(m.connections[1].p2, electrical.ElectricalPort)
    assert isinstance(m.connections[0].asset1, CommodityTransformerDomainObject)
    assert isinstance(m.connections[0].asset2, CommodityTransformerDomainObject)
    assert isinstance(m.connections[1].asset1, CommodityTransformerDomainObject)
    assert isinstance(m.connections[1].asset2, CommodityTransformerDomainObject)
    assert m.connections[0].p1.commodity == Commodity.AC
    assert m.connections[0].p2.commodity == Commodity.AC
    assert m.connections[1].p1.commodity == Commodity.AC
    assert m.connections[1].p2.commodity == Commodity.AC
    assert m.connections[0].p1.flow_direction == 2
    assert m.connections[0].p2.flow_direction == 1
    assert m.connections[1].p1.flow_direction == 1
    assert m.connections[1].p2.flow_direction == 2
    assert m.connections[0].p1.name == "bus1_ac_export_port"
    assert m.connections[0].p2.name == "bus2_ac_import_port"
    assert m.connections[1].p1.name == "bus1_ac_import_port"
    assert m.connections[1].p2.name == "bus2_ac_export_port"
    assert mes_network.connections[0].p1.uid == m.connections[0].p1.uid
    assert mes_network.connections[0].p2.uid == m.connections[0].p2.uid
    assert mes_network.connections[1].p1.uid == m.connections[1].p1.uid
    assert mes_network.connections[1].p2.uid == m.connections[1].p2.uid
