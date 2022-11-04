""" Definitions of custom variable types.
"""
from typing import NamedTuple


class ComplexTuple(NamedTuple):
    """Tuple representing complex number"""

    re: float
    im: float


class LocationTuple(NamedTuple):
    """Tuple representing object's location on a plane (x,y) or (lat, lon)"""

    x: float
    y: float
