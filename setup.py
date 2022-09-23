from setuptools import setup

setup(
    name='mes',
    version='0.1',
    package_dir={'': 'src'},
    packages=['mes', 'mes.domain', 'mes.graph_utils'],
    url='',
    license='',
    author='BSGIP',
    author_email='anna.skobeleva@anu.edu.au, michael.thomas@anu.edu.au',
    description='Multi Energy System modelling framework',
    long_description=open('README.md').read(),
    install_requires=['pydantic', 'pandas', 'inflection'],
)
