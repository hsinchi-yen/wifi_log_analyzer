from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional


@dataclass(frozen=True)
class Record:
    date: str
    time: str
    sn: str
    mac1: str
    mac2: str
    result: str
    source_file: str

    @property
    def sn_int(self) -> Optional[int]:
        return int(self.sn) if self.sn.isdigit() else None

    @property
    def time_padded(self) -> str:
        # Defensive: ensure lexical ordering matches chronological ordering.
        # Expected format is HHMMSS (6 digits).
        return self.time.zfill(6)

    @property
    def dt_key(self) -> tuple[str, str]:
        # Sort/compare by date then time.
        return (self.date, self.time_padded)


def parse_filename(file_path: Path) -> Optional[Record]:
    """Parse filename in format: date_time_SN_MAC1_MAC2_Result(.txt)

    Example:
        20260108_143234_513126020739_001F7B6BD584_001F7B6BD585_PASS.txt
    """

    stem = file_path.stem
    parts = stem.split("_")

    # Need at least: date, time, sn, mac1, mac2, result
    if len(parts) < 6:
        return None

    date, time, sn, mac1, mac2 = parts[0], parts[1], parts[2], parts[3], parts[4]
    result = "_".join(parts[5:])

    return Record(
        date=date,
        time=time,
        sn=sn,
        mac1=mac1,
        mac2=mac2,
        result=result,
        source_file=file_path.name,
    )


def iter_txt_files(folder: Path) -> Iterable[Path]:
    for p in folder.iterdir():
        if p.is_file() and p.suffix.lower() == ".txt":
            yield p


def sort_key(record: Record) -> tuple:
    # Sort by SN increasing; if SN is not numeric, sort after numeric ones.
    sn_int = record.sn_int
    return (
        0 if sn_int is not None else 1,
        sn_int if sn_int is not None else record.sn,
        record.date,
        record.time_padded,
        record.mac1,
        record.mac2,
        record.result,
        record.source_file,
    )


def sort_key_sn_only(sn: str) -> tuple:
    if sn.isdigit():
        return (0, int(sn))
    return (1, sn)


def read_sorted_csv(input_csv: Path) -> list[Record]:
    with input_csv.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        required = {"date", "time", "sn", "mac1", "mac2", "result"}
        if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
            raise ValueError(
                f"CSV missing required headers {sorted(required)}. Found: {reader.fieldnames}"
            )

        records: list[Record] = []
        for row in reader:
            records.append(
                Record(
                    date=(row.get("date") or "").strip(),
                    time=(row.get("time") or "").strip(),
                    sn=(row.get("sn") or "").strip(),
                    mac1=(row.get("mac1") or "").strip(),
                    mac2=(row.get("mac2") or "").strip(),
                    result=(row.get("result") or "").strip(),
                    source_file="",
                )
            )
    return records


def latest_by_sn(records: Iterable[Record]) -> dict[str, Record]:
    latest: dict[str, Record] = {}
    for r in records:
        if not r.sn:
            continue
        prev = latest.get(r.sn)
        if prev is None or r.dt_key >= prev.dt_key:
            latest[r.sn] = r
    return latest


def _open_csv_for_write(output_csv: Path):
    """Open a CSV for writing.

    On Windows, the file may be locked (e.g., opened in Excel). In that case,
    write to a fallback file next to it.
    """

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    try:
        return output_csv.open("w", newline="", encoding="utf-8"), output_csv
    except PermissionError:
        fallback = output_csv.with_name(f"{output_csv.stem}_NEW{output_csv.suffix}")
        return fallback.open("w", newline="", encoding="utf-8"), fallback


def write_csv_records(records: Iterable[Record], output_csv: Path) -> None:
    f, actual_path = _open_csv_for_write(output_csv)
    with f:
        writer = csv.writer(f)
        writer.writerow(["date", "time", "sn", "mac1", "mac2", "result"])
        for r in records:
            writer.writerow([r.date, r.time_padded, r.sn, r.mac1, r.mac2, r.result])

    if actual_path != output_csv:
        print(f"WARNING: Could not write {output_csv.name} (file in use). Wrote: {actual_path.name}")


def write_csv_terminated(records: Iterable[Record], has_pass: set[str], has_fail: set[str], output_csv: Path) -> None:
    f, actual_path = _open_csv_for_write(output_csv)
    with f:
        writer = csv.writer(f)
        writer.writerow(["date", "time", "sn", "mac1", "mac2", "result", "has_pass", "has_fail"])
        for r in records:
            writer.writerow(
                [
                    r.date,
                    r.time_padded,
                    r.sn,
                    r.mac1,
                    r.mac2,
                    r.result,
                    "Y" if r.sn in has_pass else "",
                    "Y" if r.sn in has_fail else "",
                ]
            )

    if actual_path != output_csv:
        print(f"WARNING: Could not write {output_csv.name} (file in use). Wrote: {actual_path.name}")


def generate_reports_from_sn_in_order_csv(input_csv: Path, output_dir: Path, prefix: str = "") -> None:
    records = read_sorted_csv(input_csv)

    has_pass: set[str] = {r.sn for r in records if r.result.upper() == "PASS" and r.sn}
    has_fail: set[str] = {r.sn for r in records if r.result.upper() == "FAIL" and r.sn}

    pass_latest = latest_by_sn(r for r in records if r.result.upper() == "PASS").values()
    fail_latest = latest_by_sn(r for r in records if r.result.upper() == "FAIL").values()
    term_latest = latest_by_sn(r for r in records if r.result.upper() == "TERMINATED").values()
    overall_latest = latest_by_sn(records).values()

    pass_sorted = sorted(pass_latest, key=lambda r: sort_key_sn_only(r.sn))
    fail_sorted = sorted(fail_latest, key=lambda r: sort_key_sn_only(r.sn))
    term_sorted = sorted(term_latest, key=lambda r: sort_key_sn_only(r.sn))
    overall_sorted = sorted(overall_latest, key=lambda r: sort_key_sn_only(r.sn))

    prefix = prefix or ""
    write_csv_records(pass_sorted, output_dir / f"{prefix}sn_pass_latest.csv")
    write_csv_records(fail_sorted, output_dir / f"{prefix}sn_fail_latest.csv")
    write_csv_terminated(
        term_sorted,
        has_pass=has_pass,
        has_fail=has_fail,
        output_csv=output_dir / f"{prefix}sn_terminated_latest.csv",
    )
    write_csv_records(overall_sorted, output_dir / f"{prefix}sn_overall_latest.csv")


def write_csv(records: list[Record], output_csv: Path) -> Path:
    f, actual_path = _open_csv_for_write(output_csv)
    with f:
        writer = csv.writer(f)
        writer.writerow(["date", "time", "sn", "mac1", "mac2", "result"])
        for r in records:
            writer.writerow([r.date, r.time_padded, r.sn, r.mac1, r.mac2, r.result])

    if actual_path != output_csv:
        print(f"WARNING: Could not write {output_csv.name} (file in use). Wrote: {actual_path.name}")

    return actual_path


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Parse filenames in a folder (date_time_SN_MAC1_MAC2_Result.txt), "
            "sort by SN increasing, export to all_sn_in_order.csv, then generate summary CSVs."
        )
    )

    parser.add_argument(
        "folder",
        nargs="?",
        type=Path,
        default=None,
        help="Folder containing the .txt files (default: current working directory)",
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=None,
        help="(Optional) Folder containing the .txt files. Overrides the positional folder.",
    )
    parser.add_argument(
        "--input-csv",
        type=Path,
        default=None,
        help=(
            "Parse an existing all_sn_in_order.csv (or sn_in_order.csv) and generate summary CSVs. "
            "If not provided, the script parses filenames from --input."
        ),
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help=(
            "Folder to write output CSVs (default: same as input folder). "
            "Ignored when --output is provided unless you also pass --out-dir."
        ),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output CSV path for the full SN-sorted list (default: <input>/all_sn_in_order.csv)",
    )

    args = parser.parse_args()

    if args.input_csv is not None:
        input_csv: Path = args.input_csv
        if not input_csv.exists() or not input_csv.is_file():
            raise SystemExit(f"Input CSV not found: {input_csv}")

        output_dir = args.out_dir if args.out_dir is not None else input_csv.parent
        generate_reports_from_sn_in_order_csv(input_csv, output_dir)
        print(f"Generated report CSVs in: {output_dir}")
        return 0

    input_dir: Path = (
        args.input
        if args.input is not None
        else (args.folder if args.folder is not None else Path.cwd())
    )
    if not input_dir.exists() or not input_dir.is_dir():
        raise SystemExit(f"Input folder not found or not a folder: {input_dir}")

    if args.output is not None:
        output_csv: Path = args.output
        output_dir = args.out_dir if args.out_dir is not None else output_csv.parent
    else:
        output_dir = args.out_dir if args.out_dir is not None else input_dir
        output_csv = output_dir / "all_sn_in_order.csv"

    records: list[Record] = []
    skipped: list[str] = []

    for file_path in iter_txt_files(input_dir):
        rec = parse_filename(file_path)
        if rec is None:
            skipped.append(file_path.name)
            continue
        records.append(rec)

    records.sort(key=sort_key)
    actual_output_csv = write_csv(records, output_csv)

    print(f"Wrote {len(records)} rows to: {actual_output_csv}")
    if skipped:
        print(f"Skipped {len(skipped)} files (unexpected filename format). Example: {skipped[0]}")

    generate_reports_from_sn_in_order_csv(actual_output_csv, output_dir)
    print(f"Generated report CSVs in: {output_dir}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
