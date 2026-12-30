"""Accès aux seules pièces de recette exclues de la distribution publique."""
from pathlib import Path
from unittest import SkipTest


def require_fixture(path: Path) -> Path:
    try:
        path.stat()
    except FileNotFoundError:
        raise SkipTest(f"pièce non distribuée dans le dépôt public : {path.name}") from None
    return path
