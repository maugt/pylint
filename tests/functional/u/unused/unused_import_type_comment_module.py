"""Test for unused-import with module names used in type comments.

Regression test for: https://github.com/PyCQA/pylint/issues/4604
"""
# pylint: disable=missing-docstring

import abc
from abc import ABC

# Used via type comment with dotted name
X = ...  # type: abc.ABC

# Used via type comment with direct name
Y = ...  # type: ABC
