"""Tests for what can be imported from `openpaygo`."""

import openpaygo
from openpaygo import TokenType


def test_star_import():
    namespace = {}
    exec("from openpaygo import *", namespace)

    assert namespace["TokenType"] is TokenType
    assert set(openpaygo.__all__) <= set(namespace)
