# Changelog

## Releases

### v1.0.0 (2026-12-18)

#### Adds

- uv as default package manager.
- ty as default type checker. This is not yet implemented in `.github/workflows/linttest.yml`.
- MIT licence.
- `CONTRIBUTING.md` for details on how to contribute to mes.
- Ability to plot

#### Changes

- Package renamed from `mes` to `eris-mes`.
- Changes linter from black to ruff.
- Changes package default package manager from pip to uv.
- Implements all fixes suggested by ruff.
- Updates `README.md` to reflect change to uv.
- Changes `README.md` to align more closely with `eris-echo`'s `README.md`.
- Updates `.github/workflows/linttest.yml` to use uv, ruff and ty (not yet implemented). Runs ruff and pytest across python versions 3.12-3.15 inclusive.
- Updates `examples/automatically_build_behind_the_meter_network.py` readability.
- Bumps `setuptools` version.
- Refactors network plotting functionality.
- Automates building and deployment of docs.
- Changes tests using `delete_edge()` due to deprecation notice in `eris-echo`.

### v0.1.18 (2026-12-14)

#### Adds

- Python 3.14 and 3.15 support.

#### Updates

- `echo` dependency to `eris-echo`.
- `numpy` version from v1 to v2.
- Parsing of mes `Connection` object to echo `Edge` objects in `mes.parser.echo_map.mes_connection_to_echo_connection` to use new echo 2.3.0 functionality.

#### Removes

- Dependency on `iteration-utilities` that was previously removed but snuck back in.
- Python 3.11 support.

### v0.1.17 (2026-12-12)

#### Adds

- Adds `MESNetwork` to e-JSON parsing.

#### Updates

- Updates the old e-JSON to the open-source e-JSON v1.0.1. This allows for `Smart Grid Toolbox` and `griphos` integration.
- Updates e-JSON to `MESNetwork` parsing.

### v0.1.16 (2026-12-11)

#### Adds

- Adds examples for building a `StateNetwork`.
- Adds plotting for `StateNetwork` topology.
- Adds basic support for `networkx.MultiGraph` and `networkx.MultiDiGraph` to `StateNetwork` parsing in `mes.parser.state_network.StateNetworkParser`.
- Adds roadmap to `README.md`.

#### Updates

- Updates `EV` parsing to echo. Echo now handles EVs as multiple objects, not just one.
- Network format parsing:
  - Parsing from ejson to a `MESNetwork` has moved from `mes.parser.parser.Parser.from_ejson` to `mes.network.from_ejson`.
  - Parsing from `MESNetwork` to `networkx.MultiGraph` and `networkx.MultiDiGraph` moved to `mes.network.MESNetwork`.
  - Convenience function `mes.network.MESNetwork.to_echo()` added.
- Updates `StateNetwork` parsing to `networkx.MultiDiGraph` and `networkx.MultiDiGraph` by allowing `mes_objects` to be retained on edges.
- Updates `networkx.MultiDiGraph` and `networkx.MultiDiGraph` to `StateNetwork` though use of retained `mes_objects` on edges.
- Plotting:
  - `MESNetwork` topology plotting simplified from a two step process to a single step using `MESNetwork.plot_network_topology()`.
  - Moves network topology plotting to `mes.graph_utils.plot`.
  - Multiple options now available for node layouts for network topology plots using `networkx` and `graphviz`.

#### Removes

- Removes `mes.parser.parser.Parser` object.

### v0.1.6 - v0.1.15 (2024-06 to 2025-07)

#### Adds

- Adds support for partitioning:
  - Partitioning allows commodities to be treated separately within an asset. Currently only supported by `PartitionedMultiCommodityBus` asset.
  - `Port` objects now have optional `partition` attribute.
  - `MESNetworkBuilder` respects partitioning and allows specifying connections with an optional partition parameter.
- Adds `PartitionedMultiCommodityBus` asset.
- Adds support for multiple `MESNetwork` configurations:
  - Adds `StateNetwork`, `StateNode` and `StateConnection` objects.
  - Adds `StateNetworkBuilder`.
- Adds support for thermal assets:
  - Adds `ThermalBus`.
  - Adds `ThermalThreeWayValve`.
  - Adds `SimpleThermalStorage`.
  - Adds `HeatingDemand`.
  - Adds `HeatingSource`.
  - Adds `HeatAggregationNode`.
  - Adds parsing to echo.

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
