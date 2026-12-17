"""Výměna parametrů mezi studentským agentem, tréninkem a závodem."""
from __future__ import annotations

from collections.abc import Iterable
from io import BytesIO
from pathlib import Path
from typing import Any

import numpy as np


def load_parameters(brain: Any, path: Path) -> None:
    """Zavřít archiv i při chybě. O struktuře dat rozhoduje pouze daný agent."""
    try:
        with np.load(path, allow_pickle=False) as archive:
            _apply(brain, archive)
    except Exception as exc:
        raise ValueError(f"{type(brain).__name__} · {path.name} · {exc}") from exc


def _check_keys(keys: Iterable[str]) -> None:
    # NpzFile["x.npy"] upřednostní soubor x.npy před x.npy.npy.
    # Při výskytu obou klíčů by tak dvě různé váhy dostaly stejnou hodnotu.
    seen = set()
    for key in keys:
        if not isinstance(key, str) or "\0" in key:
            raise ValueError(f"Neplatný název parametru {key!r}. Použijte text bez nulového znaku.")
        if key in seen:
            raise ValueError(f"Parametr {key!r} je v NPZ vícekrát.")
        seen.add(key)
    for key in seen:
        if key + ".npy" in seen:
            raise ValueError(f"Nejednoznačné parametry {key!r} a {key + '.npy'!r}.")


def _apply(brain: Any, archive: np.lib.npyio.NpzFile) -> None:
    _check_keys(archive.files)
    mode = getattr(brain, "PARAMETER_FORMAT", "npz")
    if mode == "npz":
        data = archive
    elif mode == "dict":
        data = {key: archive[key] for key in archive.files}
    else:
        raise ValueError("PARAMETER_FORMAT musí být 'npz' nebo 'dict'.")
    accepted = brain.set_parameters(data)
    if isinstance(accepted, (bool, np.bool_)) and not accepted:
        raise ValueError("set_parameters odmítl parametry.")


def snapshot(brain: Any) -> bytes:
    """Jediný přenositelný snímek pro dědění, průběžný rekord i zápis na disk."""
    params = brain.get_parameters()
    if not isinstance(params, dict):
        raise ValueError("get_parameters musí vrátit slovník.")
    _check_keys(params)
    for key, value in params.items():
        if key in ("file", "allow_pickle"):
            raise ValueError(f"Klíč {key!r} používá numpy.savez. Zvolte jiný název parametru.")
        if np.asarray(value).dtype.hasobject:
            raise ValueError(f"Položku {key!r} nelze načíst bez pickle.")
    buffer = BytesIO()
    np.savez(buffer, **params)
    return buffer.getvalue()


def restore_snapshot(brain: Any, data: bytes) -> None:
    """Každé auto získá vlastní pole a svou čistou historii jízdy."""
    with np.load(BytesIO(data), allow_pickle=False) as archive:
        _apply(brain, archive)
