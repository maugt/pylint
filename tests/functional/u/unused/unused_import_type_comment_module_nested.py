"""Test for unused-import with deeply nested module names in type comments."""
# pylint: disable=missing-docstring

import collections
from collections import OrderedDict

# Used via type comment with nested dotted name
X = ...  # type: collections.OrderedDict

# Used via direct import
Y = ...  # type: OrderedDict
