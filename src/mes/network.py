"""Definitions of MESNetwork class."""
from typing import Iterable, List, Union, Dict
from pydantic import validator, Field
from collections import Counter
import networkx as nx

from .domain import *

class MESNetwork(BaseModel):
    #_allowed_node_types = objects
    nodes: List[Asset] = Field(description="List of energy network Assets")
    connections: List[Connection] = Field(description="List of connections between network Assets")

    def nodes_dict(self) -> Dict:
        """Returns a dictionary of Network nodes (Assets) keyed by Asset.uid"""
        return {n.uid: n for n in self.nodes}
    def port_to_node_dict(self) -> Dict:
        """Returns a dictionary of Port.uid: Asset.uid"""
        return {port.uid: node.uid for node in self.nodes for port in node.ports}


