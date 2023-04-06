MES graph utils
=============================

The graph package is a series of function to convert MESNetwork objects to and
from networkx graph objects. This allows for graph functionality already present
in the networkx page to be applied to MESNetwork objects.

The Graph Object
----------------------------
Each graph is instantiated as a `networkx.MultiDiGraph <https://networkx
.org/documentation/stable/reference/classes/multidigraph.html>`_ when converting
from a MESNetwork object. This allows for commodity flow direction and parallel
edges to be represented in the graph.

.. automodule:: mes.graph_utils.graph
   :members:
   :undoc-members:
   :show-inheritance:
