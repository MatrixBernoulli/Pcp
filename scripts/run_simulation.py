#!/usr/bin/env python3
"""Ejecuta la simulación de operaciones y muestra el reporte de consistencia.

Uso:
    python scripts/run_simulation.py [n_operaciones] [seed]
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from pcp.simulation.scenario import run_simulation  # noqa: E402


def main() -> int:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 2026

    result = run_simulation(n_operations=n, seed=seed)
    print(result.summary())

    if not result.ok:
        print("\n¡ATENCIÓN! Se detectaron inconsistencias en la infraestructura.")
        return 1
    print("\nInfraestructura consistente: todos los invariantes se cumplen. ✓")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
