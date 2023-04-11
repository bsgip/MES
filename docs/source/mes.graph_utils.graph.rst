MES graph utils
=============================

The graph package is a set of functions to convert MESNetwork objects to and
from networkx graph objects. This allows for graph functionality already present
in the networkx package to be applied to MESNetwork objects.

The Graph Object
----------------------------
When a graph is created from a MESNetwork, it is instantiated as a `networkx.MultiDiGraph <https://networkx
.org/documentation/stable/reference/classes/multidigraph.html>`_. This allows
for commodity flow direction and parallel edges to be represented in the graph.

Each networkx edge is directional, flowing from from asset1 to asset2, and so
ordering is important upon creation. Ordering is not a requirement for a
MESNetwork Connection, and so order will be detected using the
flow_direction of each Port of the Connection, and accounted for when
creating a graph. If each port has flow_direction=PortFlow.Both, then the
Connection is represented as two networkx directional edges, as networkx
directional edges do not have a concept of bidirectionality.

Conversion of a MESNetwork to a networkx graph, then to a MESNetwork will
result in two identical MESNetwork objects.



.. automodule:: mes.graph_utils.graph
   :members:
   :undoc-members:
   :show-inheritance:
