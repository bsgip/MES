from dataclasses import dataclass
from typing import Optional, Union

from mes.domain.base import Asset
from mes.domain.configuration import Commodity
from mes.domain.partitioning import Partition


# NamedPortConnections were introduced primarily as a way to deal with ParameterisedChiller and
# ParameterisedHeatPump assets. These assets can have two thermal ports
# (when 'add_heat_rejection_port' is set) which need to be differentiated in connection definitions.
# We do this using NamedPortConnections.
# These connection definitions use names 'port_1_name' and 'port_2_name' to specify ports explicitly
# by name rather than finding matches based on compatibility.
@dataclass
class NamedPortConnection:
    asset_1: Asset
    asset_2: Asset
    port_name_1: Optional[str]
    port_name_2: Optional[str]


# Represents a shorthand hint for the MESNetworkBuilder that will be used to generate fully fledged Connections
# between assets. Including a Commodity in the tuple will tell the builder to ONLY connect that commodity
NetworkBuilderConnection = Union[
    NamedPortConnection, tuple[Asset, Asset, Commodity, Partition], tuple[Asset, Asset, Commodity], tuple[Asset, Asset]
]


# This an interim measure to read the firm model form csv files. Aim to pass things around internally.
@dataclass
class FirmInputFiles:
    lines: str
    loads: str | None
    generators: str | None
    storages: str | None
