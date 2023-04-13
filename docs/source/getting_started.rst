Getting started
================

**MES** Multi Energy System modelling tool is implemented in Python, using `pydantic <https://docs.pydantic.dev/>`_ package
to validate input data on model's creation.

Installation
----------------
1. clone this repo
``git clone git@github.com:bsgip/MES.git``

2. go into *MES* directory
``cd MES``

3. with your virtual environment active install using pip
``pip install .``

Module Functionality
_____________________
MES module is designed to implement the following core functionality:

 - Create and hold representation of energy network data as a set of Assets (with Ports) and Connections.
 - Validate Asset specific data based on defined attributes.
 - Validate Connections are valid (e.g. commodities of the connected Ports match, number of Connections at a Port does not exceed Port’s constraints and more)
 - Support Serialisation and deserialisation of the Network model
 - Create graph representation of the Network model
 - Parse to/from e-JSON, read from database
