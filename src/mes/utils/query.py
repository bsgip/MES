# This module implements a simple query language inspired by Language Integrated Queries (LINQ), a feature available
# in the C# language (https://learn.microsoft.com/en-us/dotnet/csharp/linq/)

from collections import defaultdict
from typing import Any, Callable, Optional, Sequence

# There a four parts to the implementation of the query language
# 1. Descriptor classes for each of the query clauses
# 2. The "protocol" `QueryProtocol`
# 3. Implementations of the query clauses (WhereClause, OrderbyClause, SelectClause)
# 4. The `Select` class which is how we start a query (and from which we chain query clauses)
#
# See below for a further explanation of each of these parts of the query language, and how they fit together


# 1. Descriptor classes for each of the query clauses
#
# Recap: Attributes are accessed using the dot syntax e.g. myobject.myattribute
# This causes a look-up of the attribute `myattribute` on the object `myobject`.
#
# We can intercept this look-up using a python descriptor object with the __get__ descriptor method defined on it.
# In the __get__ method we are free to return any object we want.
#
# In our query language, our __get__ descriptors methods return instances of other classes, namely the query clauses
# themselves.
# For example, the `_Where` classes __get__ descriptor returns an instance of `WhereClause`.
# Why go to all this trouble? The reason is it allows to chain the query operations through the dot operator
# instead of having to make an awkward series of nested calls.
# In other words, instead of having to write the query in the normal way,
#   OrderbyClause(WhereClause(Select([1,2,3]),...), ...)
# we can write a query in a much more natural and readable way,
#   Select([1,2,3]).where(...).orderby(...)
#
# All this is possible because through the __get__ descriptor method, the query clauses receive the object `obj`. `obj`
# is the object that is having the attribute lookup performed on it. All this means we can take a series of
# operations that are chained through the dot operator and roll them up into a series of nested calls behind the scenes
# so python can execute them.
#
# Further Information:
# Python descriptors are briefly mentioned here in the datamodel reference
# https://docs.python.org/3/reference/datamodel.html#descriptors
# There is a very detailed guide about descriptors in the python documentation if you want to learn more.
# https://docs.python.org/3.12/howto/descriptor.html
class _Where:
    def __get__(self, obj, objtype=None):
        return WhereClause(obj=obj)


class _Orderby:
    def __get__(self, obj, objtype=None):
        return OrderByClause(obj=obj)


class _Select:
    def __get__(self, obj, objtype=None):
        return SelectClause(obj=obj)


class _All:
    def __get__(self, obj, objtype=None):
        return AllClause(obj=obj)


class _Contains:
    def __get__(self, obj, objtype=None):
        return ContainsClause(obj=obj)


class _Groupby:
    def __get__(self, obj, objtype=None):
        return GroupbyClause(obj=obj)


# 2. The "protocol" `QueryProtocol`
#
# The QueryProtocol implements all the query clauses (where, orderby etc)
# so that any object that inherits from QueryProtocol can respond to any further query clauses chained to it.
#
# The names of the attributes ('where' 'orderby' etc.) are important since these are what the user needs to type
# when building up a query.
class QueryProtocol:
    where = _Where()
    orderby = _Orderby()
    select = _Select()
    all = _All()
    contains = _Contains()
    groupby = _Groupby()


# 3. Implementations of the query clauses (WhereClause, OrderbyClause, SelectClause)
#
# Each clause implements the behaviour required by the clause, for example `WhereClause` provides filtering
#
# Despite looking quite simple there's quite a lot going on in each Clause to make the query language work
# - Each clause inherits from `QueryProtocol`. That means each clause can have any of the other query clauses chained
#   after it, without having to implement the clauses themselves.
# - Each clause's __init__ method receives `obj` which is an iterable object for the preceding step in the query.
#   This way each clause can add-on to the query and build off the previous step. The __init__ gets called through the
#   __get__ descriptor methods
# - Each clause's __call__ method receives the parameters that the clause needs to do it job. For example, WhereClause
#   receives a filter function much like the python built-in filter function.
# - The interplay of __init__ (receiving an object for the preceding step of the preceding step of the query) and
#   __call__ (returning an object representing the current step), along with `QueryProtocol` providing access building
#   subsequent steps is critical to how the chaining of operations in the query works.
# - Query clauses fall into two groups: deferred execution clauses and immediate execution clauses
# - Deferred Execution Clauses (WhereClause, OrderByClause, SelectClause)
#   These don't evaluation anything when the query is built hence deferred execution.
#   They are characterised by __call__ methods that just store the clause parameters for later use and do the work only
#   when iterated over (say in a for loop). To do this they implement python iterator protocol (the __iter__() and
#   __next__() methods).
# - Immediate Execution Clauses (AllClause, ContainsClause, GroupbyClause)
#   Ideally all the clauses would perform deferred execution. However unlike the above clause that work on each
#   element of the iterable independantly, the immediate execution clauses need to look at *all* the values in the
#   iterable before they call return anything. These clauses are not implemented as iterators but do all of their work
#   in the __call__ method and thus execute immediate when the query is built.
class WhereClause(QueryProtocol):
    def __init__(self, obj):
        self.obj = obj

    def __call__(self, filter: Callable):
        self.filter = filter
        return self

    def __iter__(self):
        return self

    def __next__(self):
        while True:
            value = next(self.obj)
            if self.filter(value):
                return value


class OrderByClause(QueryProtocol):
    def __init__(self, obj):
        self.obj = obj

    def __call__(self, key_selector: Callable = lambda x: x, reverse: Optional[bool] = False):
        self.key_selector = key_selector
        self.reverse = reverse
        return self

    def __iter__(self):
        # Eager evaluation
        self.obj = iter(sorted(self.obj, key=self.key_selector, reverse=self.reverse))
        return self

    def __next__(self):
        return next(self.obj)


class SelectClause(QueryProtocol):
    def __init__(self, obj):
        self.obj = obj

    def __call__(self, transform: Callable = lambda x: x):
        self.transform = transform
        return self

    def __iter__(self):
        return self

    def __next__(self):
        return self.transform(next(self.obj))


class AllClause(QueryProtocol):
    def __init__(self, obj):
        self.obj = obj

    def __call__(self, predicate: Callable):
        # Immediate evaluation
        for item in self.obj:
            if not predicate(item):
                return False
        return True


class ContainsClause(QueryProtocol):
    def __init__(self, obj):
        self.obj = obj

    def __call__(self, item_to_find: Any):
        # Immediate evaluation
        return item_to_find in self.obj


class GroupbyClause(QueryProtocol):
    def __init__(self, obj):
        self.obj = obj

    def __call__(self, key_selector: Callable, value_selector: Callable = lambda x: x):
        # Immediate evaluation
        result = defaultdict(list)
        for item in self.obj:
            result[key_selector(item)].append(value_selector(item))
        return dict(result)


# 4. The `Select` class which is how we start a query (and from which we chain query clauses)
#
# `Select` implements the same behaviour as the `SelectClause` and does so by also implementing the python iterator
# protocol (__iter__, __next__). Like the `SelectClause`, `Select` defers execution until iterated over.
# The difference between them is `Select`` can only be used to start a query - it does all of it's initialisation
# in its __init__ method. It can do this because it is not instantiated by a __get__ descriptor method but is just
# called by the user when they want to start a query.
#
# It inherits from QueryProtocol which allows any other query clause to be chained after it.
class Select(QueryProtocol):

    def __init__(self, s: Sequence, transform: Callable = lambda x: x):
        self._sequence = s
        self._transform = transform
        self._index = 0

    def __iter__(self):
        return self

    def __next__(self):
        if self._index < len(self._sequence):
            item = self._sequence[self._index]
            self._index += 1
            return self._transform(item)
        else:
            raise StopIteration
