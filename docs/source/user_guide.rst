User Guide
==============

Design Philosophy
---------------------
A MES model is built around four fundamental definitions: **Asset**, **Commodity**, **Port** and **Connection**.

An **Asset** is any piece of Energy network equipment/infrastructure at various levels of granularity.
Examples of an asset include cable, EV (Electric Vehicle), pipe, gas storage tank, water heater.

A **Commodity** is any Energy network resource, flow of which we want to model. Examples of a commodity are electricity, gas, hot water, CO2 etc.

A **Port** represents a physical connection point to an Asset. Every Asset must have at least one Port. Each Port must have a Commodity associated with it.

A **Connection** is an abstract object standing for a link between any two Assets, or more specifically between Ports on two assets.
A Connection is defined by a pair of IDs of the Assets it connects, along with Port IDs corresponding to each Asset.

Assets and Ports
^^^^^^^^^^^^^^^^^^^^

An **Asset** can be defined with as little as a unique ID and list of Ports. Each Asset has at least one Port.

**Ports** exist as a static/predefined part of each Asset in the MES Model, independent of how many (if any) edges are connected.
Ports essentially describe the structure of interconnections that can occur between Assets in the Network.
Ports can also be used to define constraints on in/out flow, as well as to write out any commodity flow transformations
that happen within the given Asset: energy conversion, energy loss, etc.


Connections
^^^^^^^^^^^^^^^^
Assets always exist independent of Connections, while Connections are fully defined by the Assets they link together.
Each Connection requires a unique ID, formed of two Asset IDs it connects (Asset_id1, Asset_id2) and
a port tuple (port_on_Asset1, port_on_Asset2).

For example, a particular Asset (such as an EV) can be connected in the different points in the Network at different time,
or we can choose to study different possible sets of Connections for the same set of Assets.

MES module
------------------------
MES module holds a software representation of Energy Network Assests as Python classes, aligned with MES data model described above.
MES module has a library of Assests split by Domain, with list of optional attributes and elist of allowed Commodities for each defined Domain..
An Asset (from any Domain) only requires an id and a list of Ports. But if an asset of a particular type has attributes,
they should be given in the specified format.

For example, if an ElectricalLine object has length, it must be a float value.
List and types of attributes are used for validation purposes.


Commodities and Domains
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
List of Commodities, Domains and Assets are designed to be easily extendable by a user, as required by a specific project.
Currently there are three Domains defined: Electrical, Gas and Thermal. With the following Commodities:

**Electrical Domain**:
   - DC = "dc_electricity"
   - AC = "ac_electricity"

**Gas Domain**:
    - Gas = "natural_gas"
    - Hydrogen = "hydrogen_fuel"
    - Carbon = "carbon_dioxide_and_equivalents"

**Thermal Domain**:
    - Thermal = "thermal_energy"
    - Water = "water_in_energy_systems"


Commodity Transformers
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Multiple Domain and multiple Commodity objects are of particular interest. We call them Commodity Transformers.
Examples include: any type of a generator (solar, gas, wind turbine), inverter, electrolyzer.

Commodity Transformers always have Ports of different commodity types and generally strict direction of commodity flow.

Graph representation
^^^^^^^^^^^^^^^^^^^^^^^^
Set of Assets and Connections can be used to build a graph representation of the MES Network.
Assets map onto graph Nodes and Connections map onto graph Edges. The mapping is one-to-one.
Information about Asset’s ports and commodities are stored in the corresponding Graph Node’s dictionary.
Edges are generally attribute free and only represent links between assets. Some auxiliary information about Connection characteristics can be stored on the Edge at creation
(such are phasing, wiring configuration, etc).

