<p align="center">
  <a href="https://github.com/bsgip/mes"><img width="400" height="120" src="https://github.com/bsgip/MES/blob/9849f9a72a620f681a5a03143e4e5d19dd5d61ca/docs/source/images/mes.png" alt='mes'></a>
</p>

<p align="center"><strong>mes</strong> <em>- An multi-commodity network model, validator, translator and configuration handler.</em></p>

<p align="center">
<a href="https://github.com/bsgip/mes/actions/">
    <img src="https://github.com/bsgip/mes/actions/workflows/linttest.yml/badge.svg" alt="Test Suite">
</a>
<a href="https://pypi.org/project/eris-mes">
    <img src="https://badge.fury.io/py/eris-mes.svg" alt="PyPI version">
</a>
</p>

mes is a python-based multi-commodity energy system topological data model, model validator, model translator and model configuration handler for answering grid integration questions.

mes is part of the [Eris](https://bsgip.github.io/eris/) collection of energy modelling tools. mes and Eris are developed and maintained by the [ANU Centre for Energy Systems (ACES)](https://energysystems.anu.edu.au/) at the Australian National University.

---

Install mes with pip:

```sh
pip install eris-mes
```

mes currently requires a third party solver for testing energy modelling scenarios. [cplex](https://www.ibm.com/products/ilog-cplex-optimization-studio) is our preferred solver. See the [documentation](https://bsgip.github.io/mes/getting_started.html#solver-executable) for details of compatible solvers and how to interface them with mes.

## Documentation

mes documentation can be found [here](https://bsgip.github.io/mes).

## Tutorials

Examples:

- [Build a behind the meter network](https://github.com/bsgip/MES/blob/b7347c921b38aed693af51e0e325ed4df57f77d7/examples/mes_network/automatically_build_behind_the_meter_network.py)

More examples can be found in the [examples directory](https://github.com/bsgip/mes/tree/8e05610958ad12f4d653a542a9f7b35e7f985381/examples).

## Contributing

The mes project welcomes [contributions](https://github.com/bsgip/mes/blob/8e05610958ad12f4d653a542a9f7b35e7f985381/CONTRIBUTING.md).

## Issues

Please log any issues in the [issue tracker](https://github.com/bsgip/mes/issues).

## Roadmap

MES is being actively developed...

| Item                           | Status   | Reference                              | Completion Date |
| ------------------------------ | -------- | -------------------------------------- | --------------- |
| EV Updates                     | Complete | <https://github.com/bsgip/MES/pull/78> | Dec 2026        |
| Add StateNetwork functionality | Complete | <https://github.com/bsgip/MES/pull/78> | Dec 2026        |
| Intergrate Griphos             | Complete | <https://github.com/bsgip/MES/pull/79> | Dec 2026        |
| Add ruff and uv                | Complete | <https://github.com/bsgip/MES/pull/84> | Dec 2026        |
| Migrate from Pydantic to Attrs | To Start |                                        | Feb 2027        |
| Add ty                         | To Start |                                        | Feb 2027        |
| Documentation update           | To Start |                                        | Feb 2027        |
| Examples update                | To Start |                                        | Feb 2027        |
