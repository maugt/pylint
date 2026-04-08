"""Test case for type comment with module access."""

import abc
from abc import ABC

X = ...  # type: abc.ABC
Y = ...  # type: ABC
