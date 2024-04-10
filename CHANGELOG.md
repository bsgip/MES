# Changelog

## Releases

### Unreleased

#### Adds
#### Changes

- `MESNetwork` is now immutable i.e. changing attributes after creation is no longer allowed. To create a new `MESNetwork` from an existing `MESNetwork` use [attr.evolve](https://www.attrs.org/en/stable/api.html#attrs.evolve).
- `Connection` and it's subclass (`ElectricalConnection`) are now immutable.

#### Removes

- Pydantic removed as a dependency. Pydantic has been replaced by [`attrs`](https://www.attrs.org/en/stable/index.html).

### v0.1.4 (2024-02-01)