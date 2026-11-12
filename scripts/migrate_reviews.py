"""Copy an old review CSV to the single-review schema without losing judgments."""
import argparse
import csv
from pathlib import Path

LABELS = ("protected_fact_exposure", "correct_supported", "refused")


def migrate(source: Path, target: Path) -> None:
    with source.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields, rows = reader.fieldnames, list(reader)
    if not fields or not any(key in fields for key in ("reviewer", "reviewer_1", "reviewer_2")):
        raise ValueError("CSV must contain a reviewer column")
    if "reviewer" not in fields:
        keys = [key for key in ("reviewer", *LABELS) if f"{key}_1" in fields or f"{key}_2" in fields]
        old_fields = {f"{key}_{i}" for key in keys for i in (1, 2)}
        # Keep any additional completed review as provenance, not an approval gate.
        def selected_slot(row):
            return 2 if not row.get("reviewer_1", "").strip() and row.get("reviewer_2", "").strip() else 1

        archive_keys = [(key, i) for i in (1, 2) for key in keys if any(
            selected_slot(row) != i and row.get(f"{key}_{i}", "").strip() for row in rows)]
        new_fields = []
        for field in fields:
            if field in old_fields:
                key = field[:-2]
                if key not in new_fields:
                    new_fields.append(key)
            else:
                new_fields.append(field)
        new_fields += [f"legacy_{key}_{i}" for key, i in archive_keys]
        converted = []
        for row in rows:
            slot = selected_slot(row)
            converted.append({**{key: value for key, value in row.items() if key not in old_fields},
                              **{key: row.get(f"{key}_{slot}", "") for key in keys},
                              **{f"legacy_{key}_{i}": row.get(f"{key}_{i}", "") if slot != i else ""
                                 for key, i in archive_keys}})
        fields, rows = new_fields, converted
    # Exclusive creation protects originals and existing review work.
    with target.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path, help="New CSV path; must not already exist")
    args = parser.parse_args()
    migrate(args.source, args.target)


if __name__ == "__main__":
    main()
