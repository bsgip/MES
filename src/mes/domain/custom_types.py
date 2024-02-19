""" Definitions of custom variable types.
"""

from dataclasses import dataclass

__all__ = ["ComplexTuple", "LocationTuple"]


@dataclass
class ComplexTuple:
    """Tuple representing a complex number"""

    re: float
    im: float

    def __post_init__(self) -> None:
        self.re = float(self.re)
        self.im = float(self.im)


@dataclass
class LocationTuple:
    """Tuple representing object's location on a plane (x,y) or (lat, lon)"""

    x: float
    y: float

    def __post_init__(self) -> None:
        self.x = float(self.x)
        self.y = float(self.y)
