"""Pruebas del motor de simulación: la consistencia debe mantenerse siempre."""

import pytest

from pcp.simulation.scenario import run_simulation


def test_simulacion_sin_fallos_es_consistente():
    # Sin fallos del banco, los únicos rechazos posibles son por fondos
    # insuficientes (pagadores que agotan su saldo). No hay fallos técnicos.
    res = run_simulation(n_operations=300, seed=1, reject_rate=0.0, tech_failure_rate=0.0)
    assert res.ok
    assert res.failed == 0
    assert res.settled + res.rejected == 300
    assert res.settled > 0


@pytest.mark.parametrize("seed", [1, 7, 42, 2026])
def test_simulacion_con_fallos_sigue_consistente(seed):
    res = run_simulation(
        n_operations=500, seed=seed, reject_rate=0.05, tech_failure_rate=0.05
    )
    assert res.ok, str(res.consistency)
    # Hubo de todo, pero el dinero se conserva y la contabilidad cuadra.
    assert res.settled + res.failed + res.rejected == 500


def test_volumen_y_revenue_positivos():
    res = run_simulation(n_operations=200, seed=3)
    assert res.gross_volume > 0
    assert res.fee_revenue > 0
    # El ingreso es una fracción razonable del volumen (< 2%).
    assert res.fee_revenue < res.gross_volume * 0.02
