"""Pruebas de validación de RUT."""

import pytest

from pcp.domain.errors import InvalidRut
from pcp.domain.rut import Rut, compute_dv


def test_dv_conocido():
    # 12.345.678-5 es un RUT con DV correcto.
    assert compute_dv(12_345_678) == "5"


def test_dv_k():
    assert compute_dv(11_111_111) == "1"


def test_parse_con_puntos_y_guion():
    rut = Rut.parse("12.345.678-5")
    assert rut.number == 12_345_678
    assert rut.dv == "5"
    assert rut.normalized == "12345678-5"
    assert rut.format() == "12.345.678-5"


def test_parse_dv_invalido():
    with pytest.raises(InvalidRut):
        Rut.parse("12.345.678-9")


def test_is_valid():
    assert Rut.is_valid("12.345.678-5")
    assert not Rut.is_valid("12.345.678-0")
    assert not Rut.is_valid("x")


def test_rut_con_dv_k():
    body = 7_654_321
    dv = compute_dv(body)
    assert Rut.is_valid(f"{body}-{dv}")
