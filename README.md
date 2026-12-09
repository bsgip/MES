[![security: bandit](https://img.shields.io/badge/security-bandit-yellow.svg)](https://github.com/PyCQA/bandit)

# MES

Multi Energy System modelling framework implemented in Python using `pydantic`.

## Installation

```
git clone git@github.com:bsgip/MES.git
cd MES
pip install .
```

or for active development on this repo:

```
git clone git@github.com:bsgip/MES.git
cd MES
pip install -e .[dev,test]
```

## Roadmap

| Item                              | Status      | Reference                                | Completion Date |
| --------------------------------- | ----------- | ---------------------------------------- | --------------- |
| Change to uv, ruff and ty         | Not Started |                                          | Oct 2026        |
| Refactor state network generation | Not Started |                                          | Nov 2026        |
| Upgrade to pydantic v2            | Not Started | <https://github.com/bsgip/MES/issues/42> | Dec 2026        |

## Module Functionality

Module implements the following core functionality:

- Hold representation of energy network as a set of Assets (with Ports) and Connections.
- Validate Asset specific data based on defined attributes.
- Validate Connection data (e.g. do Commodities of the connected Ports match? Does number of Connections at a Port exceeds Port’s constraints?)
- Support Serialisation and deserialisation
- Read from e-JSON, read from database

## MES Data model (design philosophy)

A MES model is built around four fundamental definitions: _Asset, Commodity, Port_ and _Connection_.

An _Asset_ is any piece of Energy network equipment/infrastructure at various levels of granularity. Examples of an asset include cable, EV (Electric Vehicle), pipe, gas storage tank, water heater.

A _Commodity_ is any Energy network resource, flow of which we want to model. Examples of a commodity are electricity, gas, hot water, CO2 etc.

A _Port_ represents a physical connection point to an Asset. Every Assest must have at least one Port. Each Port must have a Commodity associated with it.
A _Connection_ is an abstract object standing for a link between any two Assets, or more specifically between Ports on two assets. A Connection is defined by a pair of IDs of the Assets it connects, along with Port IDs corresponding to each Asset.

### Assets and Ports

An _Asset_ can be defined with as little as a unique ID and list of Ports. Each Asset has at least one Port.

_Ports_ exist as a static/predefined part of each Asset in the MES Model, independent of how many (if any) edges are connected. Ports essentially describe the structure of interconnections that can occur between Assets in the network.
Ports can also be used to define constraints on in/out flow, as well as to write out any commodity flow transformations that happen within the given Asset: energy conversion, energy loss, etc.

### Connections

We see a set of Connection objects as dynamic/changing within the MES Network instance lifetime, while the set of Assests is static. That is, a particular Asset (such as an EV) can be connected in the different points in the Network at different time, or we can choose to study different possible sets of Connections for the same set of Assets.

Assets always exist independent of Connections, while Connections are fully defined by the Assets they link together. Each Connection requires a unique ID, formed of two Asset IDs it connects (Asset_id1, Asset_id2) and a port tuple (port_on_Asset1, port_on_Asset2).  \*

MES module holds a software representation of Energy Network Assests as Python classes, aligned with MES data model described above.
Basic classes in the core of MES software model are:

- **Asset**:
  - _required_: id, list of ports
  - _optional_: Asset type specific attributes
- **Port**:
  - _required_: id, commodity
  - _optional_: capacity, direction (in/out)
- **Connection**:
  - _required_: id (Asset id pair), ports
  - _optional_: auxiliary connection information (user defined)

### Commodities and Domains

For convenience Assets can be separated by Domain such as: Electrical, Gas, Water and other Domains of interest. Each Domain holds multiple Commodities. For example,

**Electrical Domain**:

- AC electricity
- DC electricity

**Gas Domain**:

- Natural Gas
- Hydrogen
- Carbon dioxide
- Any other gas of interest

MES module has a library of Assets split by Domain, with list of optional attributes. An Asset only requires an id and a list of Ports. But if an asset of a particular type has attributes, they should be given in the specified format. For example, if an ACLine object has length, it must be a float value. List and types of attributes are used for validation purposes.

MES module also contains enumeration of Commodities for each defined Domain.

### Commodity Transformers

Multiple Domain and multiple Commodity objects are of particular interest. We call them Commodity Transformers. Examples include: any type of a generator (solar, gas, wind turbine), inverter, Electrolyzer.

Commodity Transformers always have ports of different commodity types and generally strict direction of commodity flow.

### Graph representation

Set of Assets and Connections can be used to build a graph representation of the MES Network. Assets map onto graph Nodes and Connections map onto graph Edges. The mapping is one-to-one.
Information about Asset’s ports and commodities are stored in the corresponding Graph Node’s dictionary.
Edges are generally attribute free and only represent links between assets. Some auxiliary information about Connection characteristics can be stored on the Edge at creation (such are phasing, wiring configuration, etc). Orientation of an Edge is arbitrary and doesn’t imply any physical notion of upstream or downstream.
The following requirements apply to Commodity Flow between any two Ports:

- Commodity type for any two connected ports should agree, e.g., we can’t connect a gas flow port to an electrical port.
- Flow into an edge from the first port equals flow out of an edge into the second port and is called the “edge flow” from port 1 to port 2. Edges conserve resources.
- The total flow into a port is equal to the sum of the edge flows into that port.

MES has graph utility functions that allow the create of graph representations of the MES Network using the _networkx_ package. The graph model supports serialisation based on the networkx serialisation format.
A user can choose to create a multi-commodity graph representation of the complete set of Assets and Connections in the MES Network or a single Commodity graph (e.g. only AC Electrical network graph).
A single Commodity graph does not support multi-edges. Meaning, that there no multiple edges between the same pair on Nodes and Ports. Note. That there still could be multiple connections to any given Port (given that the number of connections doesn’t breach Port constraints).

## Usage

### Create a Simple Gas Network

```
from mes.domain import gas
from mes import network

# Instantiate gas assets
load = gas.GasLoad()
pipe = gas.GasLine()
source = gas.GasSource()

# Define the connections between assets
connection1 = load.connect_to(pipe)
connection2 = pipe.connect_to(source)

netw = network.MESNetwork(
    nodes=[load, pipe, source],
    connections=[connection1, connection2]
)
```

### Create a Simple Gas Network using add_elements()

```
from mes.domain import gas
from mes import network

# Instantiate an empty network
netw = network.MESNetwork(
    ports_one_to_one=True,
    all_ports_must_have_connections=False,
)

# Instantiate gas assets
source = gas.GasSource()
pipe = gas.GasLine()
load = gas.GasLoad()

# Add assets and their connections to the network.
# Setting all_ports_must_have_connections to True performs additional checks.
netw = netw.add_elements(
    nodes=[source, pipe, load],
    connections=[
        netw.connect_nodes(node_1=source, node_2=pipe),
        netw.connect_nodes(node_1=pipe, node_2=load),
        ],
    ports_one_to_one=True,
    all_ports_must_have_connections=True,
    )
```

## Additional Documentation

## pytest

```
python -m pytest
```

## Contribution to project documentation

To start working on mes documentation you’ll need to install sphinx module:

```
pip install sphinx
pip install sphinx-rtd-theme
pip install autodoc_pydantic
```

To manually edit documentation, go into `MES/docs/source`, open and edit the relevant `.rst` file.

Information on `.rst` syntax can be found here:

[reStructuredText syntax](https://www.sphinx-doc.org/en/master/usage/restructuredtext/basics.html)

To access the docs, first build any changes:

```
cd docs
make clean
make html
```

then view them by opening any html file in `MES/docs/build/html` in your web browser.

## Roadmap

MES is being actively developed...

| Item                           | Status   | Reference                              | Completion Date |
| ------------------------------ | -------- | -------------------------------------- | --------------- |
| EV Updates                     | Underway | <https://github.com/bsgip/MES/pull/78> | Dec 2026        |
| Add StateNetwork functionality | Underway | <https://github.com/bsgip/MES/pull/78> | Dec 2026        |
| Intergrate Griphos             | Underway | <https://github.com/bsgip/MES/pull/79> | Dec 2026        |
| Add ruff and uv                | To Start |                                        | Jan 2026        |
| Migrate from Pydantic to Attrs | To Start |                                        | Feb 2026        |
| Add ty                         | To Start |                                        | Feb 2026        |
| Documentation update           | To Start |                                        | Feb 2026        |
| Examples update                | To Start |                                        | Feb 2026        |
