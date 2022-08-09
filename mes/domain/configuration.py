""" Enumeration objects for easy configuration of MES objects
"""

import enum

class Commodity(str, enum.Enum):
    """ List of Commodities currently supported in the model.
    """
    NA = 'not_defined'
    DC = 'dc_electricity'
    AC = 'ac_electricity'
    Gas = 'natural_gas'
    Thermal = 'thermal_energy'
    Hydrogen = 'hydrogen_fuel'
    Water = 'water_in_energy_systems'
    Carbon ='carbon_dioxide_and_equivalents'


class PortFlow(enum.Enum):
    """ Commodity Flow direction supported at the given Port.
    """
    Import = 1
    """Commodity can only flow into the Port"""
    Export = 2
    """Commodity can only flow out of the Port"""
    Both = 3
    """Commodity can flow both in and out of the Port"""

class Phase(str, enum.Enum):
    """Electrical phase enumeration for Electrical domain objects."""
    A = 'A'
    B = 'B'
    C = 'C'
    N = 'N'

class Wiring(str, enum.Enum):
    """Wiring configuration for electrical Source or Load."""
    Delta = 'delta'
    Wye = 'wye'