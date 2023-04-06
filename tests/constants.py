from mes.domain import base

port_attrs = list(base.Port.schema()["properties"])  # ["uid", "name", "commodity", "flow_direction"]
