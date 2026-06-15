"""Dependencias compartidas de la API (contenedor de aplicación)."""

from __future__ import annotations

from pcp.container import Container, build_container

_container: Container | None = None


def get_container() -> Container:
    global _container
    if _container is None:
        _container = build_container()
    return _container


def reset_container() -> None:
    """Reinicia el estado (útil en pruebas)."""
    global _container
    _container = None
