import pytest
from mes.domain.configuration import Commodity, PortFlow
from mes.domain import base
from mes.domain.configuration import *
from mes.domain.custom_types import *


port_attrs = list(base.Port.schema()['properties'])
asset_attrs = list(base.Asset.schema()['properties'])

base_domain_object_attrs = list(base.DomainObject.schema()['properties'])


def test_port_construction():
    """Test construction of default and custom Port, check that enum attributes are constructed properly by value"""
    commodity = Commodity.AC
    commodity_value = 'ac_electricity'
    flow = PortFlow.Import
    flow_value = PortFlow.Import.value
    name = 'new_port'
    default_port = base.Port()
    custom_port = base.Port(name=name,
                            commodity=commodity,
                            flow_direction=flow)
    custom_port_by_value = base.Port(name=name,
                            commodity=commodity_value,
                            flow_direction=flow_value)
    assert default_port.object_type_id() == custom_port.object_type_id()
    assert default_port.object_type_id() == 'port'
    assert default_port.name == f'{default_port.object_type_id()}_{default_port.uid}'
    assert default_port.commodity == Commodity.NA
    assert default_port.flow_direction == PortFlow.Both
    assert default_port.uid != custom_port.uid
    assert custom_port.name == name
    assert custom_port.name != f'{custom_port.object_type_id()}_{custom_port.uid}'
    assert custom_port.commodity == commodity
    assert custom_port.commodity.value == commodity_value
    assert custom_port.flow_direction == flow
    assert custom_port.flow_direction.value == flow_value
    assert custom_port_by_value.flow_direction == flow
    assert custom_port_by_value.commodity == commodity
    for attr in port_attrs:
        assert hasattr(default_port, attr)
        assert hasattr(custom_port, attr)


def test_asset_construction():
    """Test construction of default and custom Asset,
     check that exception is raised when no or too many ports are provided"""
    name = 'new_asset'
    ports = [base.Port(), base.Port()]
    max_number_of_ports = 2
    in_service = False
    location = LocationTuple(2, 3)
    with pytest.raises(Exception) as e_info:
        # Must raise exception when no Ports provided
        base.Asset()
    with pytest.raises(Exception) as e_info:
        # Must raise exception when max_number_of_ports is exceeded
        base.Asset(ports=[base.Port(), base.Port()], max_number_of_ports=1)
    default_asset = base.Asset(ports=ports)
    custom_asset = base.Asset(name=name,
                              ports=ports,
                              max_number_of_ports=max_number_of_ports,
                              in_service=in_service,
                              location=(2, 3))
    assert default_asset.object_type_id() == custom_asset.object_type_id()
    assert default_asset.uid != custom_asset.uid
    assert default_asset.object_type_id() == 'asset'
    assert default_asset.name == f'{default_asset.object_type_id()}_{default_asset.uid}'
    assert default_asset.in_service
    assert custom_asset.name == name
    assert custom_asset.name != f'{custom_asset.object_type_id()}_{custom_asset.uid}'
    assert custom_asset.in_service == in_service
    assert custom_asset.max_number_of_ports == max_number_of_ports
    assert custom_asset.location.x == location.x
    assert custom_asset.location.y == location.y
    for attr in asset_attrs:
        assert hasattr(default_asset, attr)
        assert hasattr(custom_asset, attr)


def test_base_connection():
    """Test construction of base connection object"""
    ac_port_both = base.Port(commodity=Commodity.AC, flow_direction=PortFlow.Both)
    ac_port_import = base.Port(commodity=Commodity.AC, flow_direction=PortFlow.Both)
    asset_1 = base.Asset(ports=[base.Port(commodity=Commodity.AC, flow_direction=PortFlow.Both)])
    asset_2 = base.Asset(ports=[base.Port(commodity=Commodity.DC, flow_direction=PortFlow.Both)])
    asset_3 = base.Asset(ports=[base.Port(commodity=Commodity.AC, flow_direction=PortFlow.Import)])
    asset_4 = base.Asset(ports=[base.Port(commodity=Commodity.AC, flow_direction=PortFlow.Import)])
    with pytest.raises(Exception) as e_info:
        # Must raise exception when no Ports provided
        base.Connection(asset1=asset_1, asset2=asset_1, p1=asset_1.ports[0], p2=asset_1.ports[0])
