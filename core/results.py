"""Jedno pořadí pro výsledkovou listinu i CSV, včetně týmů bez startu."""
from __future__ import annotations

import csv
from pathlib import Path
from constants import PATH_BENCHMARK_RESULTS
from core.roster import simple_name

FIELDS = (
    "rank", "benchmark_order", "map_name", "finish_row", "finish_col",
    "time_limit_s", "brain_name", "engine_class", "save_file", "status",
    "finish_time_s", "distance_tiles", "team", "run_id", "mode", "checkpoints",
    "checkpoints_required", "seed", "step_hz", "map_sha256", "py_sha256",
    "npz_sha256", "folder", "line", "error", "source",
)


def finish_time_format(times) -> str:
    """Zkrácený poslední krok může dělit od předchozího i méně než milisekunda."""
    values = {t for t in times if t is not None}
    values.add(0.0)  # Ani velmi krátký dojezd nesmí na obrazovce vypadat jako nula.
    for digits in range(3, 17):
        if len({f"{t:.{digits}f}" for t in values}) == len(values):
            return f".{digits}f"
    return ""  # Pro extrémní hodnoty použijeme plnou přesnost jako v CSV.


def clean_text(value: str) -> str:
    """Text od agenta musí projít vykreslením Pygame i zápisem do UTF-8."""
    return value.replace("\0", "\ufffd").encode("utf-8", "backslashreplace").decode("utf-8")


def ranked(entries, cars, run):
    by_number = {car.benchmark_order: car for car in cars}
    rows = []
    for number, entry in enumerate(entries, 1):
        car = by_number.get(number)
        rows.append(dict(
            run, team=entry.team, benchmark_order=number, folder=entry.folder, source=entry.source,
            engine_class=entry.agent, save_file=entry.save, line=entry.line,
            py_sha256=entry.py_hash, npz_sha256=entry.npz_hash,
            brain_name=car.brain.NAME if car else "", status=car.status if car else "DNS",
            finish_time_s=car.finish_time if car else None,
            distance_tiles=car.logs_distance if car else None,
            checkpoints=car.progress if car else 0, error=car.error if car else entry.error,
        ))
    rows.sort(key=lambda r: (r["status"] != "FINISHED", r["finish_time_s"] or 0,
                            r["status"], r["team"].casefold()))
    rank = last_time = None
    for pos, row in enumerate(rows, 1):
        if row["status"] == "FINISHED" and row["finish_time_s"] != last_time:
            rank, last_time = pos, row["finish_time_s"]
        row["rank"] = rank if row["status"] == "FINISHED" else None
    return rows


def csv_stem(raw: str) -> str:
    name = raw.strip()
    if not name:
        return ""
    while name.lower().endswith(".csv"):
        name = name[:-4].strip()
    if not simple_name(name) or not name.isprintable() or any(c in name for c in '*?"<>|'):
        raise ValueError("Zadejte název CSV bez složky nebo nechte pole prázdné.")
    return name


def _text(value):
    if not isinstance(value, str):
        return value
    value = clean_text(value)
    if value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def save_csv(rows, raw: str) -> Path:
    name = csv_stem(raw) or "benchmark_" + rows[0]["run_id"]
    folder = Path(PATH_BENCHMARK_RESULTS)
    if folder.is_symlink() or folder.parent.is_symlink():
        raise ValueError("Výsledky potřebují běžnou složku students/results.")
    folder.mkdir(parents=True, exist_ok=True)
    suffix = 1
    while True:
        path = folder / (name + (f"_{suffix}" if suffix > 1 else "") + ".csv")
        try:
            output = path.open("x", newline="", encoding="utf-8")
            break
        except FileExistsError:
            suffix += 1
    try:
        with output:
            writer = csv.DictWriter(output, fieldnames=FIELDS)
            writer.writeheader()
            for row in rows:
                values = {k: _text(v) for k, v in row.items()}
                if row["distance_tiles"] is not None:
                    values["distance_tiles"] = f'{row["distance_tiles"]:.6f}'
                writer.writerow(values)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return path

