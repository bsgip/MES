from mes.domain.configuration import Commodity, PortFlow
from mes.domain import base

port_attrs = list(base.Port.schema()['properties'])  # ["uid", "name", "commodity", "flow_direction"]

base_domain_object_attrs = list(base.DomainObject.schema()['properties'])

def test_port_construction():
    """Test construction of default and custom Port"""
    commodity = Commodity.AC
    flow = PortFlow.Import
    name = 'new_port'
    default_port = base.Port()
    custom_port = base.Port(name=name,
                            commodity=commodity,
                            flow_direction=flow)
    assert default_port.object_type_id() == custom_port.object_type_id()
    assert default_port.object_type_id() == 'port'
    assert default_port.name == f'{default_port.object_type_id()}_{default_port.uid}'
    assert default_port.commodity == Commodity.NA
    assert default_port.flow_direction == PortFlow.Both
    assert default_port.uid != custom_port.uid
    assert custom_port.name == name
    assert custom_port.name != f'{custom_port.object_type_id()}_{custom_port.uid}'
    assert custom_port.commodity == commodity
    assert custom_port.flow_direction == flow
    for attr in port_attrs:
        assert hasattr(default_port, attr)
        assert hasattr(custom_port, attr)
