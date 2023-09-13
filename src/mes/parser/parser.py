import json
from typing import Dict, ClassVar
from dataclasses import dataclass
from mes.network import MESNetwork
from mes.domain.electrical import (ElectricalDomainObject, ElectricalBus, ElectricalLoad, ElectricalLine, EV,
                                   PowerTransformer, PV, ElectricBattery, ElectricalGrid)
from mes.domain.commodity_transformer import Inverter
import ejson

@dataclass
class MESObjectMap:
    ejson_to_mes: ClassVar[Dict[str, ElectricalDomainObject]] = {
        "node": ElectricalBus,
        "load": ElectricalLoad,
        "line": ElectricalLine,
        "infeeder": ElectricalGrid,
        "transformer": PowerTransformer,
        "inverter": Inverter,
        "solar": PV,
        "battery": ElectricBattery,
        "ev_charger": EV,
        "smart_hot_water": ElectricBattery,
    }


class Parser:
    """ Class to parse to and from MESNetwork object
    """

    @classmethod
    def from_ejson(cls, ejson_filename: str) -> MESNetwork:
        """

        Args:
            ejson_filename:

        Returns:

        """

        # load the ejson file loop over each component and extract components
        ejson_components = ejson.util.netw_components(json.load(open(ejson_filename)))

        # Loop over each ejson component to get asset details and connections
        for name, kind, data in ejson.util.netw_components(network_ejson):

            # Check ejson_component kind is in the map
            if kind.lower() not in MESObjectMap.ejson_to_mes.keys():
                raise ValueError(f"ejson type {kind} is not in MESObjectMap.ejson_to_mes.keys()")

