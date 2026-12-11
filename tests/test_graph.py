import networkx as nx
import pytest

from mes.domain import commodity_transformer, electrical, thermal
from mes.domain.base import Connection as BaseConnection
from mes.domain.configuration import Commodity, PortFlow
from mes.network import MESNetwork, MESNetworkBuilder, from_graph
from mes.state_network import HolePunchInputs, StateNetworkBuilder
from tests.test_state_network import build_mes_network_with_mutually_exclusivity


def build_mes_network_1():
    """Build a simple MESNetwork object for testing purposes"""
    grid = electrical.ElectricalGrid()
    load_1 = electrical.ElectricalLoad()
    load_2 = electrical.ElectricalLoad()
    load_3 = electrical.ElectricalLoad()
    load_4 = electrical.ElectricalLoad()

    nodes = [grid, load_1, load_2, load_3, load_4]

    connections = [
        (grid, load_1),
        (grid, load_2),
        (grid, load_3),
        (grid, load_4),
    ]

    builder = MESNetworkBuilder()
    mes_network = builder.build_network(nodes=nodes, connections=connections)

    return mes_network


def test_mes_network_to_graph_to_mes_network():
    """
    Test that a simple MESNetwork object can be converted to a networkx MultiDiGraph and back.
    """

    grid_ports = [
        electrical.ElectricalPort(
            name="grid_port", commodity=Commodity.AC, flow_direction=PortFlow.Export
        )
    ]
    load_ports = [
        electrical.ElectricalPort(
            name="load_port", commodity=Commodity.AC, flow_direction=PortFlow.Import
        )
    ]

    grid = electrical.ElectricalGrid(name="grid", ports=grid_ports)
    load = electrical.ElectricalLoad(name="load", ports=load_ports)

    conn = BaseConnection(
        asset1=grid,
        asset2=load,
        p1=grid.ports_name_dict["grid_port"],
        p2=load.ports_name_dict["load_port"],
    )
    mes_network = MESNetwork(nodes=[grid, load], connections=[conn])

    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 1
    assert isinstance(mes_network.nodes[0], electrical.ElectricalGrid)
    assert isinstance(mes_network.nodes[1], electrical.ElectricalLoad)
    assert isinstance(mes_network.connections[0], BaseConnection)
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

    g = mes_network.to_graph(edges_include_identifier=True)

    assert isinstance(g, nx.MultiDiGraph)
    assert len(g.nodes) == 2
    assert isinstance(g.nodes["grid"]["mes_object"], electrical.ElectricalGrid)
    assert isinstance(g.nodes["load"]["mes_object"], electrical.ElectricalLoad)
    assert isinstance(g.nodes["grid"]["mes_object"].ports[0], electrical.ElectricalPort)
    assert isinstance(g.nodes["load"]["mes_object"].ports[0], electrical.ElectricalPort)
    assert g.nodes["grid"]["mes_object"].ports[0].flow_direction == 2
    assert g.nodes["load"]["mes_object"].ports[0].flow_direction == 1
    assert len(g.edges) == 1
    assert isinstance(
        g.edges[("grid", "load", ("ac_electricity", 0))]["mes_object"], BaseConnection
    )
    with pytest.raises(KeyError):
        assert isinstance(
            g.edges[("load", "grid", ("ac_electricity", 0))], BaseConnection
        )

    assert (
        g.edges[("grid", "load", ("ac_electricity", 0))]["mes_object"].p1.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("grid", "load", ("ac_electricity", 0))]["mes_object"].p2.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("grid", "load", ("ac_electricity", 0))]["mes_object"].p1.flow_direction
        == 2
    )
    assert (
        g.edges[("grid", "load", ("ac_electricity", 0))]["mes_object"].p2.flow_direction
        == 1
    )

    m = from_graph(graph=g)

    assert isinstance(m, MESNetwork)
    assert mes_network == m
    assert len(m.nodes) == 2
    assert len(m.connections) == 1
    assert isinstance(m.nodes[0], electrical.ElectricalGrid)
    assert isinstance(m.nodes[1], electrical.ElectricalLoad)
    assert isinstance(m.connections[0], BaseConnection)
    assert isinstance(m.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(m.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(m.connections[0].asset1, electrical.ElectricalGrid)
    assert isinstance(m.connections[0].asset2, electrical.ElectricalLoad)
    assert m.connections[0].p1.commodity == Commodity.AC
    assert m.connections[0].p2.commodity == Commodity.AC
    assert m.connections[0].asset1.commodity == Commodity.AC
    assert m.connections[0].asset2.commodity == Commodity.AC
    assert m.connections[0].p1.flow_direction == 2
    assert m.connections[0].p2.flow_direction == 1
    assert isinstance(m.connections[0], BaseConnection)


def test_mes_network_to_graph_to_mes_network_preserves_connection_type():
    grid_ports = [
        electrical.ElectricalPort(
            name="grid_port", commodity=Commodity.AC, flow_direction=PortFlow.Export
        )
    ]
    load_ports = [
        electrical.ElectricalPort(
            name="load_port", commodity=Commodity.AC, flow_direction=PortFlow.Import
        )
    ]

    grid = electrical.ElectricalGrid(name="grid", ports=grid_ports)
    load = electrical.ElectricalLoad(name="load", ports=load_ports)

    conn = electrical.ElectricalConnection(
        asset1=grid,
        asset2=load,
        p1=grid.ports_name_dict["grid_port"],
        p2=load.ports_name_dict["load_port"],
    )
    mes_network = MESNetwork(nodes=[grid, load], connections=[conn])
    assert isinstance(mes_network.connections[0], electrical.ElectricalConnection)
    assert isinstance(mes_network.connections[0], BaseConnection)

    g = mes_network.to_graph()
    m = from_graph(graph=g)

    assert isinstance(m.connections[0], electrical.ElectricalConnection)
    assert isinstance(m.connections[0], BaseConnection)


def test_mes_network_to_graph_to_mes_network_reverse_connection():
    """
    Test that a simple MESNetwork object can be converted to a networkx MultiDiGraph and back if
    the MESNetwork connection object node order is the opposite of flow direction.
    """

    grid_ports = [
        electrical.ElectricalPort(
            name="grid_port", commodity=Commodity.AC, flow_direction=PortFlow.Export
        )
    ]
    load_ports = [
        electrical.ElectricalPort(
            name="load_port", commodity=Commodity.AC, flow_direction=PortFlow.Import
        )
    ]

    grid = electrical.ElectricalGrid(name="grid", ports=grid_ports)
    load = electrical.ElectricalLoad(name="load", ports=load_ports)

    conn = BaseConnection(
        asset1=load,
        asset2=grid,
        p1=load.ports_name_dict["load_port"],
        p2=grid.ports_name_dict["grid_port"],
    )
    mes_network = MESNetwork(nodes=[load, grid], connections=[conn])

    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 1
    assert isinstance(mes_network.nodes[0], electrical.ElectricalLoad)
    assert isinstance(mes_network.nodes[1], electrical.ElectricalGrid)
    assert isinstance(mes_network.connections[0], BaseConnection)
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

    g = mes_network.to_graph()

    assert isinstance(g, nx.MultiDiGraph)
    assert len(g.nodes) == 2
    assert isinstance(g.nodes["grid"]["mes_object"], electrical.ElectricalGrid)
    assert isinstance(g.nodes["load"]["mes_object"], electrical.ElectricalLoad)
    assert isinstance(g.nodes["grid"]["mes_object"].ports[0], electrical.ElectricalPort)
    assert isinstance(g.nodes["load"]["mes_object"].ports[0], electrical.ElectricalPort)
    assert g.nodes["load"]["mes_object"].ports[0].flow_direction == 1
    assert g.nodes["grid"]["mes_object"].ports[0].flow_direction == 2
    assert len(g.edges) == 1
    assert isinstance(
        g.edges[("grid", "load", ("ac_electricity", 0))]["mes_object"], BaseConnection
    )
    with pytest.raises(KeyError):
        g.edges[("load", "grid", ("ac_electricity", 0))]

    assert (
        g.edges[("grid", "load", ("ac_electricity", 0))]["mes_object"].p1.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("grid", "load", ("ac_electricity", 0))]["mes_object"].p2.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("grid", "load", ("ac_electricity", 0))]["mes_object"].p1.flow_direction
        == 1
    )
    assert (
        g.edges[("grid", "load", ("ac_electricity", 0))]["mes_object"].p2.flow_direction
        == 2
    )

    m = from_graph(graph=g)

    assert isinstance(m, MESNetwork)
    assert mes_network == m
    assert len(m.nodes) == 2
    assert len(m.connections) == 1
    assert isinstance(m.nodes[0], electrical.ElectricalLoad)
    assert isinstance(m.nodes[1], electrical.ElectricalGrid)
    assert isinstance(m.connections[0], BaseConnection)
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
    """
    Test that a simple MESNetwork object can be converted to a networkx MultiDiGraph and back if
    the MESNetwork connection object connections two ports with flow direction of both.
    """

    grid_ports = [
        electrical.ElectricalPort(
            name="grid_port", commodity=Commodity.AC, flow_direction=PortFlow.Both
        )
    ]
    load_ports = [
        electrical.ElectricalPort(
            name="load_port", commodity=Commodity.AC, flow_direction=PortFlow.Both
        )
    ]

    grid = electrical.ElectricalGrid(name="grid", ports=grid_ports)
    load = electrical.ElectricalLoad(name="load", ports=load_ports)

    conn = BaseConnection(
        asset1=load,
        asset2=grid,
        p1=load.ports_name_dict["load_port"],
        p2=grid.ports_name_dict["grid_port"],
    )

    mes_network = MESNetwork(nodes=[load, grid], connections=[conn])

    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 1
    assert isinstance(mes_network.nodes[0], electrical.ElectricalLoad)
    assert isinstance(mes_network.nodes[1], electrical.ElectricalGrid)
    assert isinstance(mes_network.connections[0], BaseConnection)
    assert isinstance(mes_network.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[0].asset1, electrical.ElectricalLoad)
    assert isinstance(mes_network.connections[0].asset2, electrical.ElectricalGrid)
    assert mes_network.connections[0].p1.commodity == Commodity.AC
    assert mes_network.connections[0].p2.commodity == Commodity.AC
    assert mes_network.connections[0].asset1.commodity == Commodity.AC
    assert mes_network.connections[0].asset2.commodity == Commodity.AC
    assert mes_network.connections[0].p1.flow_direction == 3
    assert mes_network.connections[0].p2.flow_direction == 3

    g = mes_network.to_graph()

    assert isinstance(g, nx.MultiDiGraph)
    assert len(g.nodes) == 2
    assert isinstance(g.nodes["grid"]["mes_object"], electrical.ElectricalGrid)
    assert isinstance(g.nodes["load"]["mes_object"], electrical.ElectricalLoad)
    assert isinstance(g.nodes["grid"]["mes_object"].ports[0], electrical.ElectricalPort)
    assert isinstance(g.nodes["load"]["mes_object"].ports[0], electrical.ElectricalPort)
    assert g.nodes["grid"]["mes_object"].ports[0].flow_direction == 3
    assert g.nodes["load"]["mes_object"].ports[0].flow_direction == 3
    assert len(g.edges) == 2
    assert isinstance(
        g.edges[("load", "grid", ("ac_electricity", 0))]["mes_object"], BaseConnection
    )
    assert isinstance(
        g.edges[("grid", "load", ("ac_electricity", 1))]["mes_object"], BaseConnection
    )
    assert (
        g.edges[("load", "grid", ("ac_electricity", 0))]["mes_object"].p1.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("load", "grid", ("ac_electricity", 0))]["mes_object"].p2.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("grid", "load", ("ac_electricity", 1))]["mes_object"].p1.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("grid", "load", ("ac_electricity", 1))]["mes_object"].p2.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("load", "grid", ("ac_electricity", 0))]["mes_object"].p1.flow_direction
        == 3
    )
    assert (
        g.edges[("load", "grid", ("ac_electricity", 0))]["mes_object"].p2.flow_direction
        == 3
    )
    assert (
        g.edges[("grid", "load", ("ac_electricity", 1))]["mes_object"].p1.flow_direction
        == 3
    )
    assert (
        g.edges[("grid", "load", ("ac_electricity", 1))]["mes_object"].p2.flow_direction
        == 3
    )

    m = from_graph(graph=g)

    assert isinstance(m, MESNetwork)
    assert mes_network == m
    assert len(m.nodes) == 2
    assert len(m.connections) == 1
    assert isinstance(m.nodes[0], electrical.ElectricalLoad)
    assert isinstance(m.nodes[1], electrical.ElectricalGrid)
    assert isinstance(m.connections[0], BaseConnection)
    assert isinstance(m.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(m.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(m.connections[0].asset1, electrical.ElectricalLoad)
    assert isinstance(m.connections[0].asset2, electrical.ElectricalGrid)
    assert m.connections[0].p1.commodity == Commodity.AC
    assert m.connections[0].p2.commodity == Commodity.AC
    assert m.connections[0].asset1.commodity == Commodity.AC
    assert m.connections[0].asset2.commodity == Commodity.AC
    assert m.connections[0].p1.flow_direction == 3
    assert m.connections[0].p2.flow_direction == 3


def test_parallel_edges_different_commodities():
    """
    Test that a simple MESNetwork object can be converted to a networkx MultiDiGraph and back if
    the MESNetwork has two connection of different commodities parallel to each other.
    """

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

    bus1 = commodity_transformer.CommodityTransformerDomainObject(
        ports=bus1_ports, name="ctdo_1"
    )
    bus2 = commodity_transformer.CommodityTransformerDomainObject(
        ports=bus2_ports, name="ctdo_2"
    )

    electrical_conn = BaseConnection(
        asset1=bus1,
        asset2=bus2,
        p1=bus1.ports_name_dict["bus1_ac_import_port"],
        p2=bus2.ports_name_dict["bus2_ac_export_port"],
    )
    thermal_conn = BaseConnection(
        asset1=bus1,
        asset2=bus2,
        p1=bus1.ports_name_dict["bus1_thermal_import_port"],
        p2=bus2.ports_name_dict["bus2_thermal_export_port"],
    )
    mes_network = MESNetwork(
        nodes=[bus1, bus2], connections=[electrical_conn, thermal_conn]
    )

    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 2
    assert isinstance(
        mes_network.nodes[0], commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(
        mes_network.nodes[1], commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(mes_network.connections[0], BaseConnection)
    assert isinstance(mes_network.connections[1], BaseConnection)
    assert isinstance(mes_network.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[1].p1, thermal.ThermalPort)
    assert isinstance(mes_network.connections[1].p2, thermal.ThermalPort)
    assert isinstance(
        mes_network.connections[0].asset1,
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert isinstance(
        mes_network.connections[0].asset2,
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert isinstance(
        mes_network.connections[1].asset1,
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert isinstance(
        mes_network.connections[1].asset2,
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert mes_network.connections[0].p1.commodity == Commodity.AC
    assert mes_network.connections[0].p2.commodity == Commodity.AC
    assert mes_network.connections[1].p1.commodity == Commodity.Thermal
    assert mes_network.connections[1].p2.commodity == Commodity.Thermal
    assert mes_network.connections[0].p1.flow_direction == 1
    assert mes_network.connections[0].p2.flow_direction == 2
    assert mes_network.connections[1].p1.flow_direction == 1
    assert mes_network.connections[1].p2.flow_direction == 2

    g = mes_network.to_graph()

    # Test graph nodes
    assert len(g.nodes) == 2
    assert isinstance(g, nx.MultiDiGraph)
    assert isinstance(
        g.nodes["ctdo_1"]["mes_object"],
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert isinstance(
        g.nodes["ctdo_2"]["mes_object"],
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert isinstance(
        g.nodes["ctdo_1"]["mes_object"].ports[0], electrical.ElectricalPort
    )
    assert isinstance(g.nodes["ctdo_1"]["mes_object"].ports[1], thermal.ThermalPort)
    assert isinstance(
        g.nodes["ctdo_2"]["mes_object"].ports[0], electrical.ElectricalPort
    )
    assert isinstance(g.nodes["ctdo_2"]["mes_object"].ports[1], thermal.ThermalPort)
    assert g.nodes["ctdo_1"]["mes_object"].ports[0].flow_direction == 1
    assert g.nodes["ctdo_1"]["mes_object"].ports[1].flow_direction == 1
    assert g.nodes["ctdo_2"]["mes_object"].ports[0].flow_direction == 2
    assert g.nodes["ctdo_2"]["mes_object"].ports[1].flow_direction == 2

    # Test graph edges
    assert len(g.edges) == 2
    assert isinstance(
        g.edges[("ctdo_2", "ctdo_1", ("ac_electricity", 0))]["mes_object"],
        BaseConnection,
    )
    assert isinstance(
        g.edges[("ctdo_2", "ctdo_1", ("thermal_energy", 1))]["mes_object"],
        BaseConnection,
    )
    assert (
        g.edges[("ctdo_2", "ctdo_1", ("ac_electricity", 0))]["mes_object"].p1.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("ctdo_2", "ctdo_1", ("ac_electricity", 0))]["mes_object"].p2.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("ctdo_2", "ctdo_1", ("thermal_energy", 1))]["mes_object"].p1.commodity
        == "thermal_energy"
    )
    assert (
        g.edges[("ctdo_2", "ctdo_1", ("thermal_energy", 1))]["mes_object"].p2.commodity
        == "thermal_energy"
    )
    assert (
        g.edges[("ctdo_2", "ctdo_1", ("ac_electricity", 0))][
            "mes_object"
        ].p1.flow_direction
        == 1
    )
    assert (
        g.edges[("ctdo_2", "ctdo_1", ("ac_electricity", 0))][
            "mes_object"
        ].p2.flow_direction
        == 2
    )
    assert (
        g.edges[("ctdo_2", "ctdo_1", ("thermal_energy", 1))][
            "mes_object"
        ].p1.flow_direction
        == 1
    )
    assert (
        g.edges[("ctdo_2", "ctdo_1", ("thermal_energy", 1))][
            "mes_object"
        ].p2.flow_direction
        == 2
    )

    m = from_graph(graph=g)

    assert isinstance(m, MESNetwork)
    assert mes_network == m
    assert len(m.nodes) == 2
    assert len(m.connections) == 2
    assert isinstance(
        m.nodes[0], commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(
        m.nodes[1], commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(m.connections[0], BaseConnection)
    assert isinstance(m.connections[1], BaseConnection)
    assert isinstance(m.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(m.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(m.connections[1].p1, thermal.ThermalPort)
    assert isinstance(m.connections[1].p2, thermal.ThermalPort)
    assert isinstance(
        m.connections[0].asset1, commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(
        m.connections[0].asset2, commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(
        m.connections[1].asset1, commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(
        m.connections[1].asset2, commodity_transformer.CommodityTransformerDomainObject
    )
    assert m.connections[0].p1.commodity == Commodity.AC
    assert m.connections[0].p2.commodity == Commodity.AC
    assert m.connections[1].p1.commodity == Commodity.Thermal
    assert m.connections[1].p2.commodity == Commodity.Thermal
    assert m.connections[0].p1.flow_direction == PortFlow.Import
    assert m.connections[0].p2.flow_direction == PortFlow.Export
    assert m.connections[1].p1.flow_direction == PortFlow.Import
    assert m.connections[1].p2.flow_direction == PortFlow.Export
    assert mes_network.connections[0].p1.uid == m.connections[0].p1.uid
    assert mes_network.connections[0].p2.uid == m.connections[0].p2.uid
    assert mes_network.connections[1].p1.uid == m.connections[1].p1.uid
    assert mes_network.connections[1].p2.uid == m.connections[1].p2.uid


def test_parallel_edges_same_commodity_different_directions():
    """
    Test that a simple MESNetwork object can be converted to a networkx MultiDiGraph and back if
    the MESNetwork has two parallel connections of the same commodity but different flow directions.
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

    bus1 = commodity_transformer.CommodityTransformerDomainObject(
        ports=bus1_ports, name="ctdo_1"
    )
    bus2 = commodity_transformer.CommodityTransformerDomainObject(
        ports=bus2_ports, name="ctdo_2"
    )

    electrical_conn1 = BaseConnection(
        asset1=bus1,
        asset2=bus2,
        p1=bus1.ports_name_dict["bus1_ac_export_port"],
        p2=bus2.ports_name_dict["bus2_ac_import_port"],
    )

    electrical_conn2 = BaseConnection(
        asset1=bus1,
        asset2=bus2,
        p1=bus1.ports_name_dict["bus1_ac_import_port"],
        p2=bus2.ports_name_dict["bus2_ac_export_port"],
    )

    mes_network = MESNetwork(
        nodes=[bus1, bus2], connections=[electrical_conn1, electrical_conn2]
    )
    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 2
    assert isinstance(
        mes_network.nodes[0], commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(
        mes_network.nodes[1], commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(mes_network.connections[0], BaseConnection)
    assert isinstance(mes_network.connections[1], BaseConnection)
    assert isinstance(mes_network.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[1].p1, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[1].p2, electrical.ElectricalPort)
    assert isinstance(
        mes_network.connections[0].asset1,
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert isinstance(
        mes_network.connections[0].asset2,
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert isinstance(
        mes_network.connections[1].asset1,
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert isinstance(
        mes_network.connections[1].asset2,
        commodity_transformer.CommodityTransformerDomainObject,
    )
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

    g = mes_network.to_graph()

    # Test graph nodes
    assert len(g.nodes) == 2
    assert isinstance(g, nx.MultiDiGraph)
    assert isinstance(
        g.nodes["ctdo_1"]["mes_object"],
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert isinstance(
        g.nodes["ctdo_2"]["mes_object"],
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert isinstance(
        g.nodes["ctdo_1"]["mes_object"].ports[0], electrical.ElectricalPort
    )
    assert isinstance(
        g.nodes["ctdo_1"]["mes_object"].ports[1], electrical.ElectricalPort
    )
    assert isinstance(
        g.nodes["ctdo_2"]["mes_object"].ports[0], electrical.ElectricalPort
    )
    assert isinstance(
        g.nodes["ctdo_2"]["mes_object"].ports[1], electrical.ElectricalPort
    )
    assert g.nodes["ctdo_1"]["mes_object"].ports[0].flow_direction == 1
    assert g.nodes["ctdo_1"]["mes_object"].ports[1].flow_direction == 2
    assert g.nodes["ctdo_2"]["mes_object"].ports[0].flow_direction == 2
    assert g.nodes["ctdo_2"]["mes_object"].ports[1].flow_direction == 1

    # Test graph edges
    assert len(g.edges) == 2
    assert isinstance(
        g.edges[("ctdo_1", "ctdo_2", ("ac_electricity", 0))]["mes_object"],
        BaseConnection,
    )
    assert isinstance(
        g.edges[("ctdo_2", "ctdo_1", ("ac_electricity", 1))]["mes_object"],
        BaseConnection,
    )
    assert (
        g.edges[("ctdo_1", "ctdo_2", ("ac_electricity", 0))]["mes_object"].p1.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("ctdo_1", "ctdo_2", ("ac_electricity", 0))]["mes_object"].p2.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("ctdo_2", "ctdo_1", ("ac_electricity", 1))]["mes_object"].p1.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("ctdo_2", "ctdo_1", ("ac_electricity", 1))]["mes_object"].p2.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("ctdo_1", "ctdo_2", ("ac_electricity", 0))][
            "mes_object"
        ].p1.flow_direction
        == 2
    )
    assert (
        g.edges[("ctdo_1", "ctdo_2", ("ac_electricity", 0))][
            "mes_object"
        ].p2.flow_direction
        == 1
    )
    assert (
        g.edges[("ctdo_2", "ctdo_1", ("ac_electricity", 1))][
            "mes_object"
        ].p1.flow_direction
        == 1
    )
    assert (
        g.edges[("ctdo_2", "ctdo_1", ("ac_electricity", 1))][
            "mes_object"
        ].p2.flow_direction
        == 2
    )

    m = from_graph(graph=g)

    assert isinstance(m, MESNetwork)
    assert mes_network == m
    assert len(m.nodes) == 2
    assert len(m.connections) == 2
    assert isinstance(
        m.nodes[0], commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(
        m.nodes[1], commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(m.connections[0], BaseConnection)
    assert isinstance(m.connections[1], BaseConnection)
    assert isinstance(m.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(m.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(m.connections[1].p1, electrical.ElectricalPort)
    assert isinstance(m.connections[1].p2, electrical.ElectricalPort)
    assert isinstance(
        m.connections[0].asset1, commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(
        m.connections[0].asset2, commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(
        m.connections[1].asset1, commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(
        m.connections[1].asset2, commodity_transformer.CommodityTransformerDomainObject
    )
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


def test_parallel_edges_same_commodity_different_directions_reverse_one_connection():
    """
    Test that a simple MESNetwork object can be converted to a networkx MultiDiGraph and back if
    the MESNetwork has two parallel connections of the same commodity but different flow directions
    and the node order is opposite to the direction of flow for one connection.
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

    bus1 = commodity_transformer.CommodityTransformerDomainObject(
        ports=bus1_ports, name="ctdo_1"
    )
    bus2 = commodity_transformer.CommodityTransformerDomainObject(
        ports=bus2_ports, name="ctdo_2"
    )

    electrical_conn1 = BaseConnection(
        asset1=bus1,
        asset2=bus2,
        p1=bus1.ports_name_dict["bus1_ac_export_port"],
        p2=bus2.ports_name_dict["bus2_ac_import_port"],
    )

    electrical_conn2 = BaseConnection(
        asset1=bus1,
        asset2=bus2,
        p1=bus1.ports_name_dict["bus1_ac_import_port"],
        p2=bus2.ports_name_dict["bus2_ac_export_port"],
    )

    mes_network = MESNetwork(
        nodes=[bus1, bus2], connections=[electrical_conn1, electrical_conn2]
    )

    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 2
    assert isinstance(
        mes_network.nodes[0], commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(
        mes_network.nodes[1], commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(mes_network.connections[0], BaseConnection)
    assert isinstance(mes_network.connections[1], BaseConnection)
    assert isinstance(mes_network.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[1].p1, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[1].p2, electrical.ElectricalPort)
    assert isinstance(
        mes_network.connections[0].asset1,
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert isinstance(
        mes_network.connections[0].asset2,
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert isinstance(
        mes_network.connections[1].asset1,
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert isinstance(
        mes_network.connections[1].asset2,
        commodity_transformer.CommodityTransformerDomainObject,
    )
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

    g = mes_network.to_graph()

    # Test graph nodes
    assert len(g.nodes) == 2
    assert isinstance(g, nx.MultiDiGraph)
    assert isinstance(
        g.nodes["ctdo_1"]["mes_object"],
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert isinstance(
        g.nodes["ctdo_2"]["mes_object"],
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert isinstance(
        g.nodes["ctdo_1"]["mes_object"].ports[0], electrical.ElectricalPort
    )
    assert isinstance(
        g.nodes["ctdo_1"]["mes_object"].ports[1], electrical.ElectricalPort
    )
    assert isinstance(
        g.nodes["ctdo_2"]["mes_object"].ports[0], electrical.ElectricalPort
    )
    assert isinstance(
        g.nodes["ctdo_2"]["mes_object"].ports[1], electrical.ElectricalPort
    )
    assert g.nodes["ctdo_1"]["mes_object"].ports[0].flow_direction == 1
    assert g.nodes["ctdo_1"]["mes_object"].ports[1].flow_direction == 2
    assert g.nodes["ctdo_2"]["mes_object"].ports[0].flow_direction == 2
    assert g.nodes["ctdo_2"]["mes_object"].ports[1].flow_direction == 1

    # Test graph edges
    assert len(g.edges) == 2
    assert isinstance(
        g.edges[("ctdo_1", "ctdo_2", ("ac_electricity", 0))]["mes_object"],
        BaseConnection,
    )
    assert isinstance(
        g.edges[("ctdo_2", "ctdo_1", ("ac_electricity", 1))]["mes_object"],
        BaseConnection,
    )
    assert (
        g.edges[("ctdo_1", "ctdo_2", ("ac_electricity", 0))]["mes_object"].p1.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("ctdo_1", "ctdo_2", ("ac_electricity", 0))]["mes_object"].p2.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("ctdo_2", "ctdo_1", ("ac_electricity", 1))]["mes_object"].p1.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("ctdo_2", "ctdo_1", ("ac_electricity", 1))]["mes_object"].p2.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("ctdo_1", "ctdo_2", ("ac_electricity", 0))][
            "mes_object"
        ].p1.flow_direction
        == 2
    )
    assert (
        g.edges[("ctdo_1", "ctdo_2", ("ac_electricity", 0))][
            "mes_object"
        ].p2.flow_direction
        == 1
    )
    assert (
        g.edges[("ctdo_2", "ctdo_1", ("ac_electricity", 1))][
            "mes_object"
        ].p1.flow_direction
        == 1
    )
    assert (
        g.edges[("ctdo_2", "ctdo_1", ("ac_electricity", 1))][
            "mes_object"
        ].p2.flow_direction
        == 2
    )

    m = from_graph(graph=g)

    assert isinstance(m, MESNetwork)
    assert mes_network == m
    assert len(m.nodes) == 2
    assert len(m.connections) == 2
    assert isinstance(
        m.nodes[0], commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(
        m.nodes[1], commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(m.connections[0], BaseConnection)
    assert isinstance(m.connections[1], BaseConnection)
    assert isinstance(m.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(m.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(m.connections[1].p1, electrical.ElectricalPort)
    assert isinstance(m.connections[1].p2, electrical.ElectricalPort)
    assert isinstance(
        m.connections[0].asset1, commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(
        m.connections[0].asset2, commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(
        m.connections[1].asset1, commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(
        m.connections[1].asset2, commodity_transformer.CommodityTransformerDomainObject
    )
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


def test_parallel_edges_same_commodity_different_directions_reverse_two_connections():
    """
    Test that a simple MESNetwork object can be converted to a networkx MultiDiGraph and back if
    the MESNetwork has two parallel connections of the same commodity but different flow directions
    and the node order is opposite to the direction of flow for both connections.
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

    bus1 = commodity_transformer.CommodityTransformerDomainObject(
        ports=bus1_ports, name="ctdo_1"
    )
    bus2 = commodity_transformer.CommodityTransformerDomainObject(
        ports=bus2_ports, name="ctdo_2"
    )

    electrical_conn1 = BaseConnection(
        asset1=bus1,
        asset2=bus2,
        p1=bus1.ports_name_dict["bus1_ac_export_port"],
        p2=bus2.ports_name_dict["bus2_ac_import_port"],
    )

    electrical_conn2 = BaseConnection(
        asset1=bus1,
        asset2=bus2,
        p1=bus1.ports_name_dict["bus1_ac_import_port"],
        p2=bus2.ports_name_dict["bus2_ac_export_port"],
    )

    mes_network = MESNetwork(
        nodes=[bus1, bus2], connections=[electrical_conn1, electrical_conn2]
    )

    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 2
    assert isinstance(
        mes_network.nodes[0], commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(
        mes_network.nodes[1], commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(mes_network.connections[0], BaseConnection)
    assert isinstance(mes_network.connections[1], BaseConnection)
    assert isinstance(mes_network.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[1].p1, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[1].p2, electrical.ElectricalPort)
    assert isinstance(
        mes_network.connections[0].asset1,
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert isinstance(
        mes_network.connections[0].asset2,
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert isinstance(
        mes_network.connections[1].asset1,
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert isinstance(
        mes_network.connections[1].asset2,
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert mes_network.connections[0].p1.commodity == Commodity.AC
    assert mes_network.connections[0].p2.commodity == Commodity.AC
    assert mes_network.connections[1].p1.commodity == Commodity.AC
    assert mes_network.connections[1].p2.commodity == Commodity.AC
    assert mes_network.connections[0].p1.flow_direction == PortFlow.Export
    assert mes_network.connections[0].p2.flow_direction == PortFlow.Import
    assert mes_network.connections[1].p1.flow_direction == PortFlow.Import
    assert mes_network.connections[1].p2.flow_direction == PortFlow.Export
    assert mes_network.connections[0].p1.name == "bus1_ac_export_port"
    assert mes_network.connections[0].p2.name == "bus2_ac_import_port"
    assert mes_network.connections[1].p1.name == "bus1_ac_import_port"
    assert mes_network.connections[1].p2.name == "bus2_ac_export_port"

    g = mes_network.to_graph()

    # Test graph nodes
    assert len(g.nodes) == 2
    assert isinstance(g, nx.MultiDiGraph)
    assert isinstance(
        g.nodes["ctdo_1"]["mes_object"],
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert isinstance(
        g.nodes["ctdo_2"]["mes_object"],
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert isinstance(
        g.nodes["ctdo_1"]["mes_object"].ports[0], electrical.ElectricalPort
    )
    assert isinstance(
        g.nodes["ctdo_1"]["mes_object"].ports[1], electrical.ElectricalPort
    )
    assert isinstance(
        g.nodes["ctdo_2"]["mes_object"].ports[0], electrical.ElectricalPort
    )
    assert isinstance(
        g.nodes["ctdo_2"]["mes_object"].ports[1], electrical.ElectricalPort
    )
    assert g.nodes["ctdo_1"]["mes_object"].ports[0].flow_direction == 1
    assert g.nodes["ctdo_1"]["mes_object"].ports[1].flow_direction == 2
    assert g.nodes["ctdo_2"]["mes_object"].ports[0].flow_direction == 2
    assert g.nodes["ctdo_2"]["mes_object"].ports[1].flow_direction == 1

    # Test graph edges
    assert len(g.edges) == 2
    assert isinstance(
        g.edges[("ctdo_1", "ctdo_2", ("ac_electricity", 0))]["mes_object"],
        BaseConnection,
    )
    assert isinstance(
        g.edges[("ctdo_2", "ctdo_1", ("ac_electricity", 1))]["mes_object"],
        BaseConnection,
    )
    assert (
        g.edges[("ctdo_1", "ctdo_2", ("ac_electricity", 0))]["mes_object"].p1.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("ctdo_1", "ctdo_2", ("ac_electricity", 0))]["mes_object"].p2.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("ctdo_2", "ctdo_1", ("ac_electricity", 1))]["mes_object"].p1.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("ctdo_2", "ctdo_1", ("ac_electricity", 1))]["mes_object"].p2.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("ctdo_1", "ctdo_2", ("ac_electricity", 0))][
            "mes_object"
        ].p1.flow_direction
        == PortFlow.Export
    )
    assert (
        g.edges[("ctdo_1", "ctdo_2", ("ac_electricity", 0))][
            "mes_object"
        ].p2.flow_direction
        == PortFlow.Import
    )
    assert (
        g.edges[("ctdo_2", "ctdo_1", ("ac_electricity", 1))][
            "mes_object"
        ].p1.flow_direction
        == 1
    )
    assert (
        g.edges[("ctdo_2", "ctdo_1", ("ac_electricity", 1))][
            "mes_object"
        ].p2.flow_direction
        == 2
    )

    m = from_graph(graph=g)

    assert isinstance(m, MESNetwork)
    assert mes_network == m
    assert len(m.nodes) == 2
    assert len(m.connections) == 2
    assert isinstance(
        m.nodes[0], commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(
        m.nodes[1], commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(m.connections[0], BaseConnection)
    assert isinstance(m.connections[1], BaseConnection)
    assert isinstance(m.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(m.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(m.connections[1].p1, electrical.ElectricalPort)
    assert isinstance(m.connections[1].p2, electrical.ElectricalPort)
    assert isinstance(
        m.connections[0].asset1, commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(
        m.connections[0].asset2, commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(
        m.connections[1].asset1, commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(
        m.connections[1].asset2, commodity_transformer.CommodityTransformerDomainObject
    )
    assert m.connections[0].p1.commodity == Commodity.AC
    assert m.connections[0].p2.commodity == Commodity.AC
    assert m.connections[1].p1.commodity == Commodity.AC
    assert m.connections[1].p2.commodity == Commodity.AC
    assert m.connections[0].p1.flow_direction == PortFlow.Export
    assert m.connections[0].p2.flow_direction == PortFlow.Import
    assert m.connections[1].p1.flow_direction == PortFlow.Import
    assert m.connections[1].p2.flow_direction == PortFlow.Export
    assert m.connections[0].p1.name == "bus1_ac_export_port"
    assert m.connections[0].p2.name == "bus2_ac_import_port"
    assert m.connections[1].p1.name == "bus1_ac_import_port"
    assert m.connections[1].p2.name == "bus2_ac_export_port"
    assert mes_network.connections[0].p1.uid == m.connections[0].p1.uid
    assert mes_network.connections[0].p2.uid == m.connections[0].p2.uid
    assert mes_network.connections[1].p1.uid == m.connections[1].p1.uid
    assert mes_network.connections[1].p2.uid == m.connections[1].p2.uid


def test_parallel_edges_same_commodity_same_flow_directions():
    """
    Test that a simple MESNetwork object can be converted to a networkx MultiDiGraph and back if
    the MESNetwork has two parallel connections of the same commodity with same flow directions.
    """

    bus1_ports = [
        electrical.ElectricalPort(
            name="bus1_export_port_1",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Export,
        ),
        electrical.ElectricalPort(
            name="bus1_export_port_2",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Export,
        ),
    ]

    bus2_ports = [
        electrical.ElectricalPort(
            name="bus2_import_port_1",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Import,
        ),
        electrical.ElectricalPort(
            name="bus2_import_port_2",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Import,
        ),
    ]

    bus1 = commodity_transformer.CommodityTransformerDomainObject(
        ports=bus1_ports, name="ctdo_1"
    )
    bus2 = commodity_transformer.CommodityTransformerDomainObject(
        ports=bus2_ports, name="ctdo_2"
    )

    electrical_conn1 = BaseConnection(
        asset1=bus1,
        asset2=bus2,
        p1=bus1.ports_name_dict["bus1_export_port_1"],
        p2=bus2.ports_name_dict["bus2_import_port_1"],
    )

    electrical_conn2 = BaseConnection(
        asset1=bus1,
        asset2=bus2,
        p1=bus1.ports_name_dict["bus1_export_port_2"],
        p2=bus2.ports_name_dict["bus2_import_port_2"],
    )

    mes_network = MESNetwork(
        nodes=[bus1, bus2], connections=[electrical_conn1, electrical_conn2]
    )

    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 2
    assert isinstance(
        mes_network.nodes[0], commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(
        mes_network.nodes[1], commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(mes_network.connections[0], BaseConnection)
    assert isinstance(mes_network.connections[1], BaseConnection)
    assert isinstance(mes_network.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[1].p1, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[1].p2, electrical.ElectricalPort)
    assert isinstance(
        mes_network.connections[0].asset1,
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert isinstance(
        mes_network.connections[0].asset2,
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert isinstance(
        mes_network.connections[1].asset1,
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert isinstance(
        mes_network.connections[1].asset2,
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert mes_network.connections[0].p1.commodity == Commodity.AC
    assert mes_network.connections[0].p2.commodity == Commodity.AC
    assert mes_network.connections[1].p1.commodity == Commodity.AC
    assert mes_network.connections[1].p2.commodity == Commodity.AC
    assert mes_network.connections[0].p1.flow_direction == 2
    assert mes_network.connections[0].p2.flow_direction == 1
    assert mes_network.connections[1].p1.flow_direction == 2
    assert mes_network.connections[1].p2.flow_direction == 1
    assert mes_network.connections[0].p1.name == "bus1_export_port_1"
    assert mes_network.connections[0].p2.name == "bus2_import_port_1"
    assert mes_network.connections[1].p1.name == "bus1_export_port_2"
    assert mes_network.connections[1].p2.name == "bus2_import_port_2"

    g = mes_network.to_graph()

    # Test graph nodes
    assert len(g.nodes) == 2
    assert isinstance(g, nx.MultiDiGraph)
    assert isinstance(
        g.nodes["ctdo_1"]["mes_object"],
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert isinstance(
        g.nodes["ctdo_2"]["mes_object"],
        commodity_transformer.CommodityTransformerDomainObject,
    )
    assert isinstance(
        g.nodes["ctdo_1"]["mes_object"].ports[0], electrical.ElectricalPort
    )
    assert isinstance(
        g.nodes["ctdo_1"]["mes_object"].ports[1], electrical.ElectricalPort
    )
    assert isinstance(
        g.nodes["ctdo_2"]["mes_object"].ports[0], electrical.ElectricalPort
    )
    assert isinstance(
        g.nodes["ctdo_2"]["mes_object"].ports[1], electrical.ElectricalPort
    )
    assert g.nodes["ctdo_1"]["mes_object"].ports[0].flow_direction == 2
    assert g.nodes["ctdo_1"]["mes_object"].ports[1].flow_direction == 2
    assert g.nodes["ctdo_2"]["mes_object"].ports[0].flow_direction == 1
    assert g.nodes["ctdo_2"]["mes_object"].ports[1].flow_direction == 1

    # Test graph edges
    assert len(g.edges) == 2
    assert isinstance(
        g.edges[("ctdo_1", "ctdo_2", ("ac_electricity", 0))]["mes_object"],
        BaseConnection,
    )
    assert isinstance(
        g.edges[("ctdo_1", "ctdo_2", ("ac_electricity", 1))]["mes_object"],
        BaseConnection,
    )
    assert (
        g.edges[("ctdo_1", "ctdo_2", ("ac_electricity", 0))]["mes_object"].p1.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("ctdo_1", "ctdo_2", ("ac_electricity", 0))]["mes_object"].p2.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("ctdo_1", "ctdo_2", ("ac_electricity", 1))]["mes_object"].p1.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("ctdo_1", "ctdo_2", ("ac_electricity", 1))]["mes_object"].p2.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("ctdo_1", "ctdo_2", ("ac_electricity", 0))][
            "mes_object"
        ].p1.flow_direction
        == 2
    )
    assert (
        g.edges[("ctdo_1", "ctdo_2", ("ac_electricity", 0))][
            "mes_object"
        ].p2.flow_direction
        == 1
    )
    assert (
        g.edges[("ctdo_1", "ctdo_2", ("ac_electricity", 1))][
            "mes_object"
        ].p1.flow_direction
        == 2
    )
    assert (
        g.edges[("ctdo_1", "ctdo_2", ("ac_electricity", 1))][
            "mes_object"
        ].p2.flow_direction
        == 1
    )

    m = from_graph(graph=g)

    assert isinstance(m, MESNetwork)
    assert mes_network == m
    assert len(m.nodes) == 2
    assert len(m.connections) == 2
    assert isinstance(
        m.nodes[0], commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(
        m.nodes[1], commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(m.connections[0], BaseConnection)
    assert isinstance(m.connections[1], BaseConnection)
    assert isinstance(m.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(m.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(m.connections[1].p1, electrical.ElectricalPort)
    assert isinstance(m.connections[1].p2, electrical.ElectricalPort)
    assert isinstance(
        m.connections[0].asset1, commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(
        m.connections[0].asset2, commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(
        m.connections[1].asset1, commodity_transformer.CommodityTransformerDomainObject
    )
    assert isinstance(
        m.connections[1].asset2, commodity_transformer.CommodityTransformerDomainObject
    )
    assert m.connections[0].p1.commodity == Commodity.AC
    assert m.connections[0].p2.commodity == Commodity.AC
    assert m.connections[1].p1.commodity == Commodity.AC
    assert m.connections[1].p2.commodity == Commodity.AC
    assert m.connections[0].p1.flow_direction == 2
    assert m.connections[0].p2.flow_direction == 1
    assert m.connections[1].p1.flow_direction == 2
    assert m.connections[1].p2.flow_direction == 1
    assert m.connections[0].p1.name == "bus1_export_port_1"
    assert m.connections[0].p2.name == "bus2_import_port_1"
    assert m.connections[1].p1.name == "bus1_export_port_2"
    assert m.connections[1].p2.name == "bus2_import_port_2"
    assert mes_network.connections[0].p1.uid == m.connections[0].p1.uid
    assert mes_network.connections[0].p2.uid == m.connections[0].p2.uid
    assert mes_network.connections[1].p1.uid == m.connections[1].p1.uid
    assert mes_network.connections[1].p2.uid == m.connections[1].p2.uid


def test_parallel_edges_same_commodity_both_to_both_connections_with_unique_port_names():
    """
    Test that a simple MESNetwork object can be converted to a networkx MultiDiGraph and back if
    the MESNetwork has two parallel connections of the same commodity but different flow directions
    and the node order is opposite to the direction of flow for both connections.
    """

    grid_ports = [
        electrical.ElectricalPort(
            name="grid_port_1", commodity=Commodity.AC, flow_direction=PortFlow.Both
        ),
        electrical.ElectricalPort(
            name="grid_port_2", commodity=Commodity.AC, flow_direction=PortFlow.Both
        ),
    ]
    load_ports = [
        electrical.ElectricalPort(
            name="load_port_1", commodity=Commodity.AC, flow_direction=PortFlow.Both
        ),
        electrical.ElectricalPort(
            name="load_port_2", commodity=Commodity.AC, flow_direction=PortFlow.Both
        ),
    ]

    grid = electrical.ElectricalGrid(name="grid", ports=grid_ports)
    load = electrical.ElectricalLoad(name="load", ports=load_ports)

    conn_1 = BaseConnection(
        asset1=load,
        asset2=grid,
        p1=load.ports_name_dict["load_port_1"],
        p2=grid.ports_name_dict["grid_port_2"],
    )

    conn_2 = BaseConnection(
        asset1=load,
        asset2=grid,
        p1=load.ports_name_dict["load_port_2"],
        p2=grid.ports_name_dict["grid_port_1"],
    )

    mes_network = MESNetwork(nodes=[load, grid], connections=[conn_1, conn_2])

    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 2
    assert isinstance(mes_network.nodes[0], electrical.ElectricalLoad)
    assert isinstance(mes_network.nodes[1], electrical.ElectricalGrid)
    assert isinstance(mes_network.connections[0], BaseConnection)
    assert isinstance(mes_network.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[1], BaseConnection)
    assert isinstance(mes_network.connections[1].p1, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[1].p2, electrical.ElectricalPort)
    assert isinstance(mes_network.connections[0].asset1, electrical.ElectricalLoad)
    assert isinstance(mes_network.connections[0].asset2, electrical.ElectricalGrid)
    assert isinstance(mes_network.connections[1].asset1, electrical.ElectricalLoad)
    assert isinstance(mes_network.connections[1].asset2, electrical.ElectricalGrid)
    assert mes_network.connections[0].p1.commodity == Commodity.AC
    assert mes_network.connections[0].p2.commodity == Commodity.AC
    assert mes_network.connections[1].p1.commodity == Commodity.AC
    assert mes_network.connections[1].p2.commodity == Commodity.AC
    assert mes_network.connections[0].asset1.commodity == Commodity.AC
    assert mes_network.connections[0].asset2.commodity == Commodity.AC
    assert mes_network.connections[1].asset1.commodity == Commodity.AC
    assert mes_network.connections[1].asset2.commodity == Commodity.AC
    assert mes_network.connections[0].p1.flow_direction == 3
    assert mes_network.connections[0].p2.flow_direction == 3
    assert mes_network.connections[1].p1.flow_direction == 3
    assert mes_network.connections[1].p2.flow_direction == 3

    g = mes_network.to_graph()

    assert isinstance(g, nx.MultiDiGraph)
    assert len(g.nodes) == 2
    assert isinstance(g.nodes["grid"]["mes_object"], electrical.ElectricalGrid)
    assert isinstance(g.nodes["load"]["mes_object"], electrical.ElectricalLoad)
    assert isinstance(g.nodes["grid"]["mes_object"].ports[0], electrical.ElectricalPort)
    assert isinstance(g.nodes["load"]["mes_object"].ports[0], electrical.ElectricalPort)
    assert g.nodes["grid"]["mes_object"].ports[0].flow_direction == 3
    assert g.nodes["load"]["mes_object"].ports[0].flow_direction == 3
    assert len(g.edges) == 4
    # First both connection
    assert isinstance(
        g.edges[("load", "grid", ("ac_electricity", 0))]["mes_object"], BaseConnection
    )
    assert isinstance(
        g.edges[("grid", "load", ("ac_electricity", 1))]["mes_object"], BaseConnection
    )
    # Second both connection
    assert isinstance(
        g.edges[("load", "grid", ("ac_electricity", 2))]["mes_object"], BaseConnection
    )
    assert isinstance(
        g.edges[("grid", "load", ("ac_electricity", 3))]["mes_object"], BaseConnection
    )

    assert (
        g.edges[("load", "grid", ("ac_electricity", 0))]["mes_object"].p1.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("load", "grid", ("ac_electricity", 0))]["mes_object"].p2.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("grid", "load", ("ac_electricity", 1))]["mes_object"].p1.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("grid", "load", ("ac_electricity", 1))]["mes_object"].p2.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("load", "grid", ("ac_electricity", 2))]["mes_object"].p1.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("load", "grid", ("ac_electricity", 2))]["mes_object"].p2.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("grid", "load", ("ac_electricity", 3))]["mes_object"].p1.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("grid", "load", ("ac_electricity", 3))]["mes_object"].p2.commodity
        == "ac_electricity"
    )

    assert (
        g.edges[("load", "grid", ("ac_electricity", 0))]["mes_object"].p1.flow_direction
        == 3
    )
    assert (
        g.edges[("load", "grid", ("ac_electricity", 0))]["mes_object"].p2.flow_direction
        == 3
    )
    assert (
        g.edges[("grid", "load", ("ac_electricity", 1))]["mes_object"].p1.flow_direction
        == 3
    )
    assert (
        g.edges[("grid", "load", ("ac_electricity", 1))]["mes_object"].p2.flow_direction
        == 3
    )
    assert (
        g.edges[("load", "grid", ("ac_electricity", 2))]["mes_object"].p1.flow_direction
        == 3
    )
    assert (
        g.edges[("load", "grid", ("ac_electricity", 2))]["mes_object"].p2.flow_direction
        == 3
    )
    assert (
        g.edges[("grid", "load", ("ac_electricity", 3))]["mes_object"].p1.flow_direction
        == 3
    )
    assert (
        g.edges[("grid", "load", ("ac_electricity", 3))]["mes_object"].p2.flow_direction
        == 3
    )

    m = from_graph(graph=g)

    assert isinstance(m, MESNetwork)
    assert mes_network == m
    assert len(m.nodes) == 2
    assert len(m.connections) == 2
    assert isinstance(m.nodes[0], electrical.ElectricalLoad)
    assert isinstance(m.nodes[1], electrical.ElectricalGrid)
    assert isinstance(m.connections[0], BaseConnection)
    assert isinstance(m.connections[1], BaseConnection)
    assert isinstance(m.connections[0].p1, electrical.ElectricalPort)
    assert isinstance(m.connections[0].p2, electrical.ElectricalPort)
    assert isinstance(m.connections[0].asset1, electrical.ElectricalLoad)
    assert isinstance(m.connections[0].asset2, electrical.ElectricalGrid)
    assert isinstance(m.connections[1].asset1, electrical.ElectricalLoad)
    assert isinstance(m.connections[1].asset2, electrical.ElectricalGrid)
    assert isinstance(m.connections[1].p1, electrical.ElectricalPort)
    assert isinstance(m.connections[1].p2, electrical.ElectricalPort)
    assert m.connections[0].p1.commodity == Commodity.AC
    assert m.connections[0].p2.commodity == Commodity.AC
    assert m.connections[1].p1.commodity == Commodity.AC
    assert m.connections[1].p2.commodity == Commodity.AC
    assert m.connections[0].asset1.commodity == Commodity.AC
    assert m.connections[0].asset2.commodity == Commodity.AC
    assert m.connections[1].asset1.commodity == Commodity.AC
    assert m.connections[1].asset2.commodity == Commodity.AC
    assert m.connections[0].p1.flow_direction == 3
    assert m.connections[0].p2.flow_direction == 3
    assert m.connections[1].p1.flow_direction == 3
    assert m.connections[1].p2.flow_direction == 3
    assert m.connections[0].p1.name == "load_port_1"
    assert m.connections[0].p2.name == "grid_port_2"
    assert m.connections[1].p1.name == "load_port_2"
    assert m.connections[1].p2.name == "grid_port_1"
    assert mes_network.connections[0].p1.uid == m.connections[0].p1.uid
    assert mes_network.connections[0].p2.uid == m.connections[0].p2.uid
    assert mes_network.connections[1].p1.uid == m.connections[1].p1.uid
    assert mes_network.connections[1].p2.uid == m.connections[1].p2.uid


def test_btm_example():
    """
    Build a simple behind the meter home electrical network including grid, connection point, load,
    inverter, solar and battery.
    Also checks that upon rebuilding the MESNetwork object, connections are ordered by edge key id.
    """
    connection_point_ports = [
        electrical.ElectricalPort(
            name="connection_point_to_grid_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Both,
        ),
        electrical.ElectricalPort(
            name="connection_point_to_house_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Export,
        ),
        electrical.ElectricalPort(
            name="connection_point_to_inverter_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Both,
        ),
    ]

    inverter_ports = [
        electrical.ElectricalPort(
            name="inverter_to_connection_point_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Both,
        ),
        electrical.ElectricalPort(
            name="inverter_to_solar_port",
            commodity=Commodity.DC,
            flow_direction=PortFlow.Import,
        ),
        electrical.ElectricalPort(
            name="inverter_to_battery_port",
            commodity=Commodity.DC,
            flow_direction=PortFlow.Both,
        ),
    ]

    grid_ports = [
        electrical.ElectricalPort(
            name="grid_to_connection_point_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Both,
        )
    ]

    house_ports = [
        electrical.ElectricalPort(
            name="house_to_connection_point_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Import,
        )
    ]

    solar_ports = [
        electrical.ElectricalPort(
            name="solar_to_inverter_port",
            commodity=Commodity.DC,
            flow_direction=PortFlow.Export,
        )
    ]

    battery_ports = [
        electrical.ElectricalPort(
            name="battery_to_inverter_port",
            commodity=Commodity.DC,
            flow_direction=PortFlow.Both,
        )
    ]

    connection_point = electrical.ElectricalBus(ports=connection_point_ports)
    grid = electrical.ElectricalGrid(ports=grid_ports)
    inverter = commodity_transformer.Inverter(ports=inverter_ports)
    solar = electrical.PV(ports=solar_ports)
    house = electrical.ElectricalLoad(ports=house_ports)
    battery = electrical.ElectricBattery(ports=battery_ports)

    connection_point_grid_conn = BaseConnection(
        asset1=connection_point,
        asset2=grid,
        p1=connection_point.ports_name_dict["connection_point_to_grid_port"],
        p2=grid.ports_name_dict["grid_to_connection_point_port"],
    )

    connection_point_house_conn = BaseConnection(
        asset1=connection_point,
        asset2=house,
        p1=connection_point.ports_name_dict["connection_point_to_house_port"],
        p2=house.ports_name_dict["house_to_connection_point_port"],
    )

    connection_point_inverter_conn = BaseConnection(
        asset1=connection_point,
        asset2=inverter,
        p1=connection_point.ports_name_dict["connection_point_to_inverter_port"],
        p2=inverter.ports_name_dict["inverter_to_connection_point_port"],
    )

    inverter_solar_conn = BaseConnection(
        asset1=inverter,
        asset2=solar,
        p1=inverter.ports_name_dict["inverter_to_solar_port"],
        p2=solar.ports_name_dict["solar_to_inverter_port"],
    )

    inverter_battery_conn = BaseConnection(
        asset1=inverter,
        asset2=battery,
        p1=inverter.ports_name_dict["inverter_to_battery_port"],
        p2=battery.ports_name_dict["battery_to_inverter_port"],
    )

    connections = [
        connection_point_grid_conn,
        connection_point_house_conn,
        inverter_solar_conn,
        inverter_battery_conn,
        connection_point_inverter_conn,
    ]

    btm_network = MESNetwork(
        nodes=[grid, connection_point, inverter, solar, house, battery],
        connections=connections,
    )

    assert isinstance(btm_network, MESNetwork)
    assert len(btm_network.nodes) == 6
    assert len(btm_network.connections) == 5

    g = btm_network.to_graph()

    assert isinstance(g, nx.MultiDiGraph)
    assert len(g.nodes) == 6
    assert len(g.edges) == 8

    m = from_graph(graph=g)

    assert btm_network == m


def test_mes_network_to_undirected_graph():
    """
    Test that a simple MESNetwork object can be converted to a networkx MultiGraph.
    """

    grid_ports = [
        electrical.ElectricalPort(
            name="grid_port", commodity=Commodity.AC, flow_direction=PortFlow.Export
        )
    ]
    load_ports = [
        electrical.ElectricalPort(
            name="load_port", commodity=Commodity.AC, flow_direction=PortFlow.Import
        )
    ]

    grid = electrical.ElectricalGrid(name="grid", ports=grid_ports)
    load = electrical.ElectricalLoad(name="load", ports=load_ports)

    conn = BaseConnection(
        asset1=grid,
        asset2=load,
        p1=grid.ports_name_dict["grid_port"],
        p2=load.ports_name_dict["load_port"],
    )
    mes_network = MESNetwork(nodes=[grid, load], connections=[conn])

    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 1
    assert isinstance(mes_network.nodes[0], electrical.ElectricalGrid)
    assert isinstance(mes_network.nodes[1], electrical.ElectricalLoad)
    assert isinstance(mes_network.connections[0], BaseConnection)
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

    g = mes_network.to_graph(is_directed=False)

    assert isinstance(g, nx.MultiGraph)
    assert len(g.nodes) == 2
    assert isinstance(g.nodes["grid"]["mes_object"], electrical.ElectricalGrid)
    assert isinstance(g.nodes["load"]["mes_object"], electrical.ElectricalLoad)
    assert isinstance(g.nodes["grid"]["mes_object"].ports[0], electrical.ElectricalPort)
    assert isinstance(g.nodes["load"]["mes_object"].ports[0], electrical.ElectricalPort)
    assert g.nodes["grid"]["mes_object"].ports[0].flow_direction == 2
    assert g.nodes["load"]["mes_object"].ports[0].flow_direction == 1
    assert len(g.edges) == 1
    assert isinstance(
        g.edges[("grid", "load", ("ac_electricity", 0))]["mes_object"], BaseConnection
    )
    assert isinstance(
        g.edges[("load", "grid", ("ac_electricity", 0))]["mes_object"], BaseConnection
    )

    assert (
        g.edges[("grid", "load", ("ac_electricity", 0))]["mes_object"].p1.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("grid", "load", ("ac_electricity", 0))]["mes_object"].p2.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("grid", "load", ("ac_electricity", 0))]["mes_object"].p1.flow_direction
        == 2
    )
    assert (
        g.edges[("grid", "load", ("ac_electricity", 0))]["mes_object"].p2.flow_direction
        == 1
    )


def test_mes_network_to_undirected_graph_reverse_connection():
    """
    Test that a simple MESNetwork object can be converted to a networkx MultiGraph if the MESNetwork connection object
    node order is the opposite of flow direction.
    """

    grid_ports = [
        electrical.ElectricalPort(
            name="grid_port", commodity=Commodity.AC, flow_direction=PortFlow.Export
        )
    ]
    load_ports = [
        electrical.ElectricalPort(
            name="load_port", commodity=Commodity.AC, flow_direction=PortFlow.Import
        )
    ]

    grid = electrical.ElectricalGrid(name="grid", ports=grid_ports)
    load = electrical.ElectricalLoad(name="load", ports=load_ports)

    conn = BaseConnection(
        asset1=load,
        asset2=grid,
        p1=load.ports_name_dict["load_port"],
        p2=grid.ports_name_dict["grid_port"],
    )
    mes_network = MESNetwork(nodes=[load, grid], connections=[conn])

    assert len(mes_network.nodes) == 2
    assert len(mes_network.connections) == 1
    assert isinstance(mes_network.nodes[0], electrical.ElectricalLoad)
    assert isinstance(mes_network.nodes[1], electrical.ElectricalGrid)
    assert isinstance(mes_network.connections[0], BaseConnection)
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

    g = mes_network.to_graph(is_directed=False)

    assert isinstance(g, nx.MultiGraph)
    assert len(g.nodes) == 2
    assert isinstance(g.nodes["grid"]["mes_object"], electrical.ElectricalGrid)
    assert isinstance(g.nodes["load"]["mes_object"], electrical.ElectricalLoad)
    assert isinstance(g.nodes["grid"]["mes_object"].ports[0], electrical.ElectricalPort)
    assert isinstance(g.nodes["load"]["mes_object"].ports[0], electrical.ElectricalPort)
    assert g.nodes["load"]["mes_object"].ports[0].flow_direction == 1
    assert g.nodes["grid"]["mes_object"].ports[0].flow_direction == 2
    assert len(g.edges) == 1
    assert isinstance(
        g.edges[("grid", "load", ("ac_electricity", 0))]["mes_object"], BaseConnection
    )
    assert isinstance(
        g.edges[("load", "grid", ("ac_electricity", 0))]["mes_object"], BaseConnection
    )
    assert (
        g.edges[("grid", "load", ("ac_electricity", 0))]["mes_object"].p1.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("grid", "load", ("ac_electricity", 0))]["mes_object"].p2.commodity
        == "ac_electricity"
    )
    assert (
        g.edges[("grid", "load", ("ac_electricity", 0))]["mes_object"].p1.flow_direction
        == 1
    )
    assert (
        g.edges[("grid", "load", ("ac_electricity", 0))]["mes_object"].p2.flow_direction
        == 2
    )


def test_mes_network_to_directed_graph_contains_mes_object_info():
    """Check that MESNetwork node and connection information is passed to the directed networkx graph"""

    # Build the MESNetwork
    mes_network = build_mes_network_1()

    # Build the networkx graph
    g = mes_network.to_graph(is_directed=True)

    # Check node information is in each networkx node
    for node_name in g.nodes:
        assert "mes_object" in g.nodes[node_name].keys()
        assert None not in g.nodes[node_name].values()

    # Check connection information is in each networkx edge
    for edge_name in g.edges:
        assert "mes_object" in g.edges[edge_name].keys()
        assert None not in g.edges[edge_name].values()


def test_mes_network_ro_undirected_graph_contains_mes_object_info():
    """Check that MESNetwork node and connection information is passed to the undirected networkx graph"""

    # Build the MESNetwork
    mes_network = build_mes_network_1()

    # Build the networkx graph
    g = mes_network.to_graph(is_directed=True)

    # Check node information is in each networkx node
    for node_name in g.nodes:
        assert "mes_object" in g.nodes[node_name].keys()
        assert None not in g.nodes[node_name].values()

    # Check connection information is in each networkx edge
    for edge_name in g.edges:
        assert "mes_object" in g.edges[edge_name].keys()
        assert None not in g.edges[edge_name].values()


def test_edges_include_mes_objects_effects_undirected_graphs():
    """Check that MESNetwork node and connection information is passed to the directed networkx graph only if
    edges_include_mes_objects is True.
    """

    # Build the MESNetwork
    mes_network: MESNetwork = build_mes_network_1()

    # Build the networkx graph
    g = mes_network.to_graph(is_directed=False, edges_include_mes_objects=True)

    # Check node information is in each networkx node
    for node_name in g.nodes:
        assert "mes_object" in g.nodes[node_name].keys()
        assert None not in g.nodes[node_name].values()

    # Check connection information is in each networkx edge
    for edge_name in g.edges:
        assert "mes_object" in g.edges[edge_name].keys()
        assert None not in g.edges[edge_name].values()

    # Build the networkx graph
    g = mes_network.to_graph(is_directed=False, edges_include_mes_objects=False)

    # Check node information is in each networkx node
    for node_name in g.nodes:
        assert "mes_object" in g.nodes[node_name].keys()
        assert None not in g.nodes[node_name].values()

    # Check connection information is not in each networkx edge
    for edge_name in g.edges:
        assert "mes_object" not in g.edges[edge_name].keys()


def test_edges_include_mes_objects_effects_directed_graphs():
    """Check that MESNetwork connection information is passed to the directed networkx graph only when
    edges_include_mes_objects is True. Node information should be passed whether True or not.
    """

    # Build the MESNetwork
    mes_network: MESNetwork = build_mes_network_1()

    # Check when edges_include_mes_objects is True
    # Build the networkx graph
    g = mes_network.to_graph(is_directed=True, edges_include_mes_objects=True)

    # Check node information is in each networkx node
    for node_name in g.nodes:
        assert "mes_object" in g.nodes[node_name].keys()
        assert None not in g.nodes[node_name].values()

    # Check connection information is in each networkx edge
    for edge_name in g.edges:
        assert "mes_object" in g.edges[edge_name].keys()
        assert None not in g.edges[edge_name].values()

    # Check when edges_include_mes_objects is False
    # Build the networkx graph
    g = mes_network.to_graph(
        is_directed=True,
        edges_include_mes_objects=False,
        edges_include_identifier=True,
    )

    # Check node information is in each networkx node
    for node_name in g.nodes:
        assert "mes_object" in g.nodes[node_name].keys()
        assert None not in g.nodes[node_name].values()

    # Check connection information is not each networkx edge
    for edge_name in g.edges:
        values = g.edges[edge_name].values()
        assert "mes_object" not in g.edges[edge_name].keys()
        assert len(set(values)) == 0

    g = mes_network.to_graph(
        is_directed=True,
        edges_include_mes_objects=False,
        edges_include_identifier=False,
    )

    # Check node information is in each networkx node
    for node_name in g.nodes:
        assert "mes_object" in g.nodes[node_name].keys()
        assert None not in g.nodes[node_name].values()

    # Check connection information is not each networkx edge
    for edge_name in g.edges:
        values = g.edges[edge_name].values()
        assert "mes_object" not in g.edges[edge_name].keys()
        assert len(set(values)) == 0


def test_generating_mes_network_from_undirected_graph_raises_type_error():
    # Build the MESNetwork
    mes_network = build_mes_network_1()

    # Check when directed_edges_include_mes_objects is True
    # Build the networkx graph
    g = mes_network.to_graph(is_directed=False)

    with pytest.raises(TypeError):
        from_graph(graph=g)


def test_generating_mes_network_from_graph_without_node_mes_network_key_raises_key_error():
    # Build the MESNetwork
    mes_network = build_mes_network_1()

    # Check when directed_edges_include_mes_objects is True
    # Build the networkx graph
    g = mes_network.to_graph(is_directed=True)

    for node in g.nodes._nodes.values():
        node.pop("mes_object")

    with pytest.raises(KeyError):
        from_graph(graph=g)


def test_generating_mes_network_from_graph_without_node_mes_network_info_raises_value_error():
    # Build the MESNetwork
    mes_network = build_mes_network_1()

    # Check when edges_include_mes_objects is False
    # Build the networkx graph
    g = mes_network.to_graph(is_directed=True, edges_include_mes_objects=True)

    # Add a dummy node with missing "mes_object" data to the graph
    g.add_nodes_from((node_name, dict(mes_object=None)) for node_name in ["moo", "baa"])

    with pytest.raises(ValueError):
        from_graph(graph=g)


def test_generating_mes_network_from_graph_without_edge_mes_network_key_raises_key_error():
    # Build the MESNetwork
    mes_network = build_mes_network_1()

    # Check when edges_include_mes_objects is True
    # Build the networkx graph
    g = mes_network.to_graph(is_directed=True)

    node_names = list(g.nodes.data()._nodes.keys())[1:3]

    g.add_edge(node_names[0], node_names[1], (Commodity.AC, 99))

    with pytest.raises(KeyError):
        from_graph(graph=g)


def test_generating_mes_network_from_graph_without_edge_mes_network_info_raises_value_error():
    # Build the MESNetwork
    mes_network = build_mes_network_1()

    # Check when edges_include_mes_objects is False
    # Build the networkx graph
    g = mes_network.to_graph(is_directed=True, edges_include_mes_objects=False)

    with pytest.raises(expected_exception=KeyError):
        from_graph(graph=g)


def test_mes_network_to_graph_ignore():
    # Build the MESNetwork
    mes_network = build_mes_network_1()

    g = mes_network.to_graph(
        ignore=[
            node
            for node in mes_network.nodes
            if isinstance(node, electrical.ElectricalLoad)
        ],
    )

    assert len(g.nodes) == 1


def test_distance_to_origin_map():
    """Test generating distance to origin for each node in a graph.

    This is to be used to generate a colormap for plotting the statenetwork topology.
    """

    mes_network, attachments, disallowed_concurrent_connections = (
        build_mes_network_with_mutually_exclusivity(n_hubs=1)
    )

    # Instantiate the state network building
    state_network_builder = StateNetworkBuilder()

    # Define the inputs
    build_inputs = HolePunchInputs(
        mes_network=mes_network,
        attachments=attachments,
        disallowed_concurrent_connections=disallowed_concurrent_connections,
        dependent_concurrent_connections=None,
        generate_mes_networks_at_nodes=False,
    )

    # Build the state network
    state_network = state_network_builder.build_state_network(
        build_inputs=build_inputs,
        method="hole_punch",
    )

    state_graph = state_network.to_graph(include_distance_to_origin=True)

    assert "origin" in state_graph.nodes
    assert "distance_to_origin" in state_graph.nodes["origin"]
    assert state_graph.nodes["origin"]["distance_to_origin"] == 0

    distances = []

    for node_name in state_graph.nodes:
        distances.append(state_graph.nodes[node_name]["distance_to_origin"])

    assert len(state_graph.nodes) == 5
    assert len(set(distances)) == 3
