import networkx as nx

from mes.domain import electrical, thermal
from mes.domain.commodity_transformer import CommodityTransformerDomainObject
from mes.graph_utils import graph
from mes.network import MESNetwork
from src.mes.domain.base import Commodity, Connection, PortFlow


def test_parallel_edges_diff_commodities():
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

    g = graph.from_mes_network(mes_network)

    # Test graph nodes
    assert len(g.edges) == 2
    assert isinstance(g, nx.classes.multidigraph.MultiDiGraph)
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
        bus2, self_port=bus1.ports_name_dict["bus1_ac_import_port"], to_port=bus2.ports_name_dict["bus2_ac_export_port"]
    )

    electrical_conn2 = bus1.connect_to(
        bus2,
        self_port=bus1.ports_name_dict["bus1_ac_export_port"],
        to_port=bus2.ports_name_dict["bus2_ac_import_port"],
    )

    mes_network = MESNetwork()
    mes_network = mes_network.add_elements(
        nodes=[bus1, bus2],
        connections=[electrical_conn1, electrical_conn2],
    )

    g = graph.from_mes_network(mes_network)

    assert len(g.edges) == 2


def test_edge_same_commodity_both_to_both_flow_direction():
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
            name="bus1_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Both,
        ),
    ]

    bus2_ports = [
        electrical.ElectricalPort(
            name="bus2_port",
            commodity=Commodity.AC,
            flow_direction=PortFlow.Both,
        ),
    ]

    bus1 = CommodityTransformerDomainObject(ports=bus1_ports, name="ctdo_1")
    bus2 = CommodityTransformerDomainObject(ports=bus2_ports, name="ctdo_2")

    electrical_conn1 = bus1.connect_to(
        bus2, self_port=bus1.ports_name_dict["bus1_port"], to_port=bus2.ports_name_dict["bus2_port"]
    )

    mes_network = MESNetwork()
    mes_network = mes_network.add_elements(
        nodes=[bus1, bus2],
        # connections=connections
        connections=[electrical_conn1],
    )

    g = graph.from_mes_network(mes_network)

    # Check len of connection/edge arrays
    assert len(mes_network.connections) == 1
    assert len(g.edges) == 2
