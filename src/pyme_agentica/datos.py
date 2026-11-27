"""Localiza los archivos de datos versionados (requisitos, esquemas, ejemplos)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

_PKG = Path(__file__).resolve().parent


def raiz_datos() -> Path:
    """Raíz del repositorio clonado (el proyecto está pensado para clonarse, no para pip)."""
    return _PKG.parent.parent


def ruta(*partes: str) -> Path:
    return raiz_datos().joinpath(*partes)


@lru_cache
def requisitos(version: str = "2027") -> dict[str, Any]:
    with ruta("requisitos", f"{version}.yaml").open(encoding="utf-8") as f:
        return yaml.safe_load(f)


@lru_cache
def pipeline() -> dict[str, Any]:
    with ruta("requisitos", "pipeline-sas.yaml").open(encoding="utf-8") as f:
        return yaml.safe_load(f)
