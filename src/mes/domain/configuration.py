"""Enumeration objects for easy configuration of MES objects"""

import enum

from echo.configuration import EVChargeMode

__all__ = [
    "Commodity",
    "EVChargeMode",
    "Identifier",
    "Mobility",
    "Phase",
    "PortFlow",
    "UnitPrefix",
    "Units",
    "VectorGroup",
    "Wiring",
]


@enum.unique
class Commodity(str, enum.Enum):
    """List of Commodities currently supported in the model."""

    NA = "not_defined"
    DC = "dc_electricity"
    AC = "ac_electricity"
    Gas = "natural_gas"
    Thermal = "thermal_energy"
    Hydrogen = "hydrogen_fuel"
    Water = "water_in_energy_systems"
    Carbon = "carbon_dioxide_and_equivalents"
    State = "configuration_state"


@enum.unique
class PortFlow(enum.IntEnum):
    """Commodity Flow direction supported at the given Port."""

    Import = 1
    """Commodity can only flow into the Port"""
    Export = 2
    """Commodity can only flow out of the Port"""
    Both = 3
    """Commodity can flow both in and out of the Port"""


@enum.unique
class Phase(str, enum.Enum):
    """Electrical phase enumeration for Electrical domain objects."""

    UNKNOWN = "UNKNOWN"
    A = "A"
    B = "B"
    C = "C"
    N = "N"


@enum.unique
class Wiring(str, enum.Enum):
    """Wiring configuration for electrical Source or Load."""

    Delta = "delta"
    Wye = "wye"


@enum.unique
class UnitPrefix(enum.IntEnum):
    """Unit Prefixes with multipliers to get to base SI units."""

    base = 1
    """Base SI units"""
    kilo = 1e3
    """Kilo- """
    mega = 1e6
    """Mega- """
    giga = 1e9
    """Giga-"""
    tera = 1e12
    """Tera-"""


class Units(enum.Enum):
    # (Active) Power in Watts
    W = "watt"
    # Reactive power in volt-amperes-reactive
    VAR = "volt_amperes_reactive"
    # Apparent power in volt-amperes
    VA = "volt_amperes"
    # Phase angle in degrees
    DEG = "degrees"
    # Energy in Watthours
    Wh = "watt_hour"
    # Energy in Joules
    J = "joules"
    # Heat flow in Watt Thermal
    WT = "watt thermal"
    # Voltage in volts
    V = "volts"
    # Current in amps
    A = "amperes"
    # Battery capacity amp hours
    Ah = "ampere hours"
    # Impedance, resistance, reactance in ohms
    OHM = "ohm"
    # Pressure in pascals
    Pa = "pascals"
    # Length in m
    M = "meters"
    # Surface area in meters cubed
    M2 = "meters_squared"
    # Volume in meters cubed
    M3 = "meters_cubed"
    # Temperature in K
    K = "kelvin"
    # Temperature in Celsius
    C = "celsius"
    # Loss per unit length in watts per meter
    WpM = "watts_per_meter"
    # Loss per unit surface area in watts per meter squared
    WpM2 = "watts_per_meter_squared"
    # EV energy consumption per length, Wh/m
    WhpM = "watt_hours_per_meter"
    # Gas flow in meters cubed per second
    M3pS = "meters_cubed_per_second"
    # Specific heat capacity, J/(kg.K)
    JpKGK = "joules per kilogram kelvin"
    # Heat loss factor, W/(m^2.s)
    WpM2S = "watts per meter squared second"
    # Thermal transmittance, W/(m^2.K)
    WpM2K = "watts per meter squared kelvin"
    # Weight in kilograms
    KG = "kilograms"
    # Joules per Second
    JPS = "joules per second"


@enum.unique
class VectorGroup(str, enum.Enum):
    """Vector group of a power Transformer"""

    NA = "unknown"
    DYN1 = "dyn1"
    DYN5 = "dyn5"
    DYN7 = "dyn7"
    DYN11 = "dyn11"
    DD0 = "dd0"
    DZ0 = "dz0"
    DZN0 = "dzn0"
    YNY0 = "yny0"
    YNYN0 = "ynyn0"
    YY0 = "yy0"
    YYN0 = "yyn0"
    ZD0 = "zd0"
    ZND0 = "znd0"
    DZ1 = "dz1"
    DZN1 = "dzn1"
    YD1 = "yd1"
    YND1 = "ynd1"
    YNZN1 = "ynzn1"
    YZ1 = "yz1"
    YZN1 = "yzn1"
    ZD1 = "zd1"
    ZND1 = "znd1"
    ZNYN1 = "znyn1"
    ZY1 = "zy1"
    ZYN1 = "zyn1"
    DY5 = "dy5"
    YD5 = "yd5"
    YND5 = "ynd5"
    YNZ5 = "ynz5"
    YNZN5 = "ynzn5"
    YZ5 = "yz5"
    YZN5 = "yzn5"
    ZNY5 = "zny5"
    ZNYN5 = "znyn5"
    ZY5 = "zy5"
    ZYN5 = "zyn5"
    DD6 = "dd6"
    DZ6 = "dz6"
    DZN6 = "dzn6"
    YNY6 = "yny6"
    YNYN6 = "ynyn6"
    YY6 = "yy6"
    YYN6 = "yyn6"
    ZD6 = "zd6"
    ZND6 = "znd6"
    DY7 = "dy7"
    DZ7 = "dz7"
    DZN7 = "dzn7"
    YD7 = "yd7"
    YND7 = "ynd7"
    YNZN7 = "ynzn7"
    YZ7 = "yz7"
    YZN7 = "yzn7"
    ZD7 = "zd7"
    ZND7 = "znd7"
    ZNYN7 = "znyn7"
    ZY7 = "zy7"
    ZYN7 = "zyn7"
    DY11 = "dy11"
    YD11 = "yd11"
    YND11 = "ynd11"
    YNZ11 = "ynz11"
    YNZN11 = "ynzn11"
    YZ11 = "yz11"
    YZN11 = "yzn11"
    ZNY11 = "zny11"
    ZNYN11 = "znyn11"
    ZY11 = "zy11"
    ZYN11 = "zyn11"
    DY1 = "dy1"
    Y0 = "y0"
    YN0 = "yn0"
    D0 = "d0"
    ZNY1 = "zny1"
    ZNY7 = "zny7"
    DDN0 = "ddn0"
    DND0 = "dnd0"
    DNYN1 = "dnyn1"
    DNYN11 = "dnyn11"
    YNDN1 = "yndn1"
    YNDN11 = "yndn11"
    TTN11 = "ttn11"


@enum.unique
class Mobility(str, enum.Enum):
    """Once an asset is connected to a network, can it be removed or moved (mobile), eg. an EV, or must it stay
    connected (static), eg. infrastructure planning. The timescale of permanence is deliberately not defined.
    """

    Static = "permanently_connected"
    Mobile = "dynamically_connected"


@enum.unique
class Identifier(str, enum.Enum):
    """List of identifiers that can be used for asset identification.

    Please note that only UID is guaranteed to be unique. Name can be non-unique if input as such by a user. Name is
    useful for human readability.
    """

    Name = "name"
    UID = "uid"
