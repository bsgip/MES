from typing import Union

from mes.domain.base import Asset
from mes.domain.configuration import Commodity
from mes.domain.partitioning import Partition

# Represents a shorthand hint for the MESNetworkBuilder that will be used to generate fully fledged Connections
# between assets. Including a Commodity in the tuple will tell the builder to ONLY connect that commodity
NetworkBuilderConnection = Union[
    tuple[Asset, Asset, Commodity, Partition], tuple[Asset, Asset, Commodity], tuple[Asset, Asset]
]
