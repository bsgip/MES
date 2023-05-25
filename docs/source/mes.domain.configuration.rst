Domain Configurations
===============================

Units
-------------------------------
MES objects have attributes that require clarity around units to avoid
confusion and possible error. Values that require units are expressed using
tuples: (value, unit).

There is an enum of units that are used for this purpose:

.. code-block:: python

 from mes.domain.configuration import Units
 length = (10, Units.M)


Each attribute with units is validated to ensure the correct unit/s are
being used.

To view all the units available, please use the following:

.. code-block:: python

 from mes.domain.configuration import Units
 Units.__members__


.. automodule:: mes.domain.configuration
   :members:
   :undoc-members:
   :show-inheritance:
