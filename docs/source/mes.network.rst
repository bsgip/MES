MES Network Object
==================

MESNetwork
----------

Automatic MESNetwork Builder
----------------------------

Example
^^^^^^^
There are three main steps in creating a ``MESNetwork`` using the
auto-build functionality.

 1. Define the nodes/assets
 2. Define the connections to be made
 3. Build the network

We will work through a simple example of how to use this functionally
by building a ``MESNetwork`` of a house electrically connected to the
electricity grid through a connection point.

Step 0: Import the relevant packages:

.. code-block:: python

 from mes.domain import electrical
 from mes.network import MESNetwork
 from mes.graph_utils import graph

Step 1: Define the assets in the system. For this example, defaults
for each asset will be used.

.. code-block:: python

 house = electrical.ElectricalLoad()
 connection_point = electrical.ElectricalBus()
 grid = electrical.ElectricalGrid()

 nodes = [house, connection_point, grid]

Step 2: Define the connections between the assets. Each connection is defined with a
tuple of two assets. We then store all the tuples representing connections in a list:

.. code-block:: python

 connections = [(house, connection_point), (connection_point, grid)]

Step 3: Instantiate a ``MESNetwork``:

.. code-block:: python

 auto_mes_network = MESNetwork(nodes=nodes, connections=connections, auto_build=True)

A graph of the network can be instantiate using:

.. code-block:: python

 auto_mes_graph = graph.from_mes_network(auto_mes_network)

And a simple plot of this graph can be viewed as follows:

.. code-block:: python

 graph.plot_graph(btm_graph, short_names=True)


How auto-build works
^^^^^^^^^^^^^^^^^^^^

``auto_build`` uses the default ports of each asset to automatically build
the network. It is important that when defining a new asset that the
default ports are carefully specified.

The following steps explain the internals of how the ``MESNetwork`` object is created:

 1. ``auto_build`` checks if the two assets in the connected list of tuples share a common commodity
 2. If they do, a new port on each asset will be added based on the default ports of that asset
 3. These two ports are then connected by instantiating a connection object
 4. This process occurs for each tuple of assets in the connections list
 5. A ``MESNetwork`` object is instantiated and returned


Ambiguity
^^^^^^^^^
Building a ``MESNetwork`` will fail when more than one network can be build from the assets
and their connections passed in as arguments. When a unique network cannot be found a
``NoUniqueMesNetworkError`` is raised. The most common reason is the possibility of multiple
connections across different commodities between two assets.

Consider the following example:

.. code-block:: python

 from mes.domain import commodity_transformer, thermal
 from mes.domain.configuration import Commodity
 from mes.network import MESNetwork

 building = commodity_transformer.MultiCommodityBus()
 boiler = commodity_transformer.Boiler()
 thermal_load = thermal.Reservoir()

 nodes = [building, boiler, thermal_load]

 connections = [(building, boiler), (boiler, thermal_load)]

 auto_mes_network = MESNetwork(nodes=nodes, connections=connections, auto_build=True)

An error will be raised in this circumstance as the building and boiler
both have gas and thermal ports with compatible flow directions.

::

 mes.network.NoUniqueMesNetworkError: Ambiguity connecting assets as two or more connections of different commodities are possible:
 asset1: multi_commodity_bus_c6a63b9d-564e-40ec-a4e5-add300b8753d
 asset2: boiler_8409f469-2f87-460e-9615-9dfd80680cd9
 commodities: [<Commodity.Gas: 'natural_gas'>, <Commodity.Thermal: 'thermal_energy'>]
 Please specify which commodity you would like to use for this connection in the 'connected' keyword. Ie:
 (asset_1, asset_2, commodity)

To rectify this ambiguity, the commodity of the connection between the
building and the boiler can be redefined by adding a third element:
.. code-block:: python

 connections = [(building, boiler, Commodity.Gas), (boiler, thermal_load)]


Manually Building a MESNetwork
------------------------------
In cases where you need more control over building the ``MESNetwork`` or can't rely on the
auto-build feature, there is a manual procedure for building the ``MESNetwork``. The manual
procedure relies on defining connections using ``Connection`` objects rather than a
tuple of assets, and gives you full control over the port definitions.

The process for building a ``MESNetwork`` manually is:

 1. Define the ports for each asset
 2. Define the nodes/assets
 3. Define the connections to be made
 4. Build the network

The example here is a maximally manual example.

Step 0: Import the relevant packages

.. code-block:: python

 from mes.domain import electrical
 from mes.domain.configuration import Commodity, Phase, PortFlow, Units
 from mes.domain.custom_types import ComplexTuple
 from mes.network import MESNetwork
 from mes.graph_utils import graph

Step 1: Define the ports for each asset

.. code-block:: python

 connection_point_ports = [
     electrical.ElectricalPort(
         name="connection_point_to_grid_port", commodity=Commodity.AC, flow_direction=PortFlow.Both
     ),
     electrical.ElectricalPort(
         name="connection_point_to_house_port", commodity=Commodity.AC, flow_direction=PortFlow.Export
     ),
 ]

 grid_ports = [
     electrical.ElectricalPort(
         name="grid_to_connection_point_port", commodity=Commodity.AC, flow_direction=PortFlow.Both
     )
 ]

 house_ports = [
     electrical.ElectricalPort(
         name="house_to_connection_point_port", commodity=Commodity.AC, flow_direction=PortFlow.Import
     )
 ]

Step 2: Define the assets in the network. For this example, we will set
some of the asset attributes.

.. code-block:: python

 connection_point = electrical.ElectricalBus(
     name="connection_point",
     ports=connection_point_ports,
     commodity=Commodity.AC,
     phases=[Phase.A, Phase.N],
 )

 grid = electrical.ElectricalGrid(
     name="grid",
     ports=grid_ports,
     phases=[Phase.A, Phase.N],
     v_setpoint=(240, Units.V)
 )

 house = electrical.ElectricalLoad(
     name="my_home",
     ports=house_ports,
     phases=[Phase.A, Phase.N],
     s_nominal=(ComplexTuple(10e3, 10), Units.W),
 )

 nodes = [connection_point, grid, house]

Step 3: Define the connections between assets by instantiating ``Connection``
objects.

.. code-block:: python

 connection_point_grid_conn = electrical.ElectricalConnection(
     asset1=connection_point,
     asset2=grid,
     p1=connection_point.ports_name_dict["connection_point_to_grid_port"],
     p2=grid.ports_name_dict["grid_to_connection_point_port"],
 )

 connection_point_house_conn = electrical.ElectricalConnection(
     asset1=connection_point,
     asset2=house,
     p1=connection_point.ports_name_dict["connection_point_to_house_port"],
     p2=house.ports_name_dict["house_to_connection_point_port"],
 )

 connections = [connection_point_grid_conn, connection_point_house_conn]

Step 4: Instantiate a ``MESNetwork``

.. code-block:: python

 manual_mes_network = MESNetwork(nodes=nodes, connections=connections)

A graph of the network can be instantiate using:

.. code-block:: python

 manual_mes_graph = graph.from_mes_network(manual_mes_network)

And a simple plot of this graph can be viewed as follows:

.. code-block:: python

 graph.plot_graph(manual_mes_graph, defined_names=True)


More Examples
-------------
There are additional examples available `here <build_mes_network_examples.html>`_.


.. automodule:: mes.network
   :members:
   :undoc-members:
   :show-inheritance:
