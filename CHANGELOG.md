# Changelog

## Unreleased

- Adds support for partitioning:
    - Partitioning allows commodities to be treated separately within an asset. Currently only supported 
    by `PartitionedMultiCommodityBus` asset.
    - `Port` objects now have optional `partition` attribute.
    - NetworkBuilder respects partitioning and allows specifying connections with an optional partition parameter.
- Adds `PartitionedMultiCommodityBus` asset.

## Releases

### v0.1.5 (2024-06-17)

- Fixes how phases are handled on `ElectricalPort`s.
- Improves handling of phases of ejson components.
- Creates correct (concrete) ports of `MultiCommodityBus` objects (rather than default to generic `Port`s).
- Adds phase handling to `Inverter`, `HeatPump` and `Chiller` objects.
- Makes use of default ports in connecting assets more robust (`NetworkBuilder`).
- Changes the default ports on `GasStorage` from 2 single unidirectional ports to 1 bidirectional port.
- Adds `strict_phase_matching` option to the `NetworkBuilder` (defaults False). Setting the option to True only allows ports to be connected if they have phases in common.

### v0.1.4 (2024-02-01)

- Adds `is_directed` to MESNetwork (default True). This determines whether a directed or undirected Multigraph is produced when converting to networkx.
- Bumps pinned echo version from v2.0.3 to v2.0.4.
- Adds optional `tags` attribute to `Asset` class.
- Stores ejson `user_data` under the `user_data` tag on assets.
- Converts mes electrical buses to either a generic echo Node or echo TellegenNode (depends on the number of ports present on the bus).
