"""Generate reproducible synthetic inputs for two paired prediction domains."""
import csv
from pathlib import Path

ROOT = Path(__file__).parent

# collection, readable, unreadable, false alerts (old/new), detections (old/new)
COLLECTIONS = (
    ("photo archive", 16, 4, 0, 3, 1, 3),
    ("local papers", 14, 7, 1, 4, 2, 5),
    ("rare books", 8, 10, 2, 4, 5, 8),
    ("Периодика", 20, 2, 1, 5, 0, 2),
    ("posters", 9, 6, 1, 2, 4, 5),
    ("clean pamphlets", 11, 0, 0, 2, 0, 0),
    ("damaged reels", 0, 5, 0, 0, 1, 4),
)

# route, total complete pairs, candidate minus baseline absolute error (minutes)
ROUTES = (
    ("R02", 2, -4.0), ("R/11", 3, -3.5), ("М12", 4, -4.5),
    ("R 19", 4, -3.0), ("R23", 5, -5.0), ("Ring-E", 6, -4.0),
    ("Night x", 7, -4.5), ("Central 1", 64, 3.0), ("Central 2", 80, 3.5),
)


def library_rows():
    for group, n_good, n_bad, old_fp, new_fp, old_tp, new_tp in COLLECTIONS:
        for i in range(n_good):
            yield group, i, 0, int(i < old_fp), int(i < new_fp)
        for i in range(n_bad):
            yield group, n_good+i, 1, int(i < old_tp), int(i < new_tp)
    yield "photo archive", 400, 0, 0, ""
    yield "damaged reels", 400, "", 1, 1


def transport_rows():
    for route, n, shift in ROUTES:
        for i in range(n):
            actual = 20 + i % 16 + (i % 3)/4
            base_error = 6 + (i % 5)/2
            sign = (-1)**i
            yield route, i, actual, actual + sign*base_error, actual - sign*(base_error+shift)
    yield "R02", 400, 28, "", 26
    yield "Central 1", 400, "", 31, 29


def write_csv(name, fields, rows):
    with (ROOT/name).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(rows)


if __name__ == "__main__":
    write_csv("library.csv", ["collection", "page", "audit_unreadable", "current_review", "trial_review"], library_rows())
    write_csv("transport.csv", ["route", "trip", "actual_minutes", "current_eta", "trial_eta"], transport_rows())
