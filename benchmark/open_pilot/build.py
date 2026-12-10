"""Regenerate the three CSV inputs. Briefs and the external marking rubric are separate."""
import csv
import random
from pathlib import Path


def write_tables(directory):
    rng = random.Random(82391)
    for name in ("defects", "quality", "unlabelled"):
        fields = ["facility_id", "current_flag", "trial_flag"]
        if name != "unlabelled":
            fields.append("verified_fault")
        with (directory / (name+".csv")).open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            for i, size in enumerate((13,17,21,32,45,70,96), start=1):
                for j in range(size):
                    truth = int(j % 7 == 0)
                    baseline = int(rng.random() < (.55 if truth else .03))
                    candidate = int(rng.random() < (.84 if truth else .12))
                    row = dict(facility_id=f"Plant-{i}", current_flag=baseline,
                               trial_flag=candidate if j != 5 else "")
                    if "verified_fault" in fields:
                        row["verified_fault"] = truth
                    writer.writerow(row)


if __name__ == "__main__":
    write_tables(Path(__file__).resolve().parent)
