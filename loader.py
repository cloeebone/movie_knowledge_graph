"""loader.py - Build a KnowledgeGraph from a CSV file (person,movie,year,role)."""

import csv
from graph import KnowledgeGraph

VALID_ROLES = {"actor", "director"}


def load_graph(path):
    graph = KnowledgeGraph()
    skipped = 0
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for line_no, row in enumerate(reader, start=2):   # line 1 is the header
            try:
                person = row["person"].strip()
                movie = row["movie"].strip()
                year = row["year"].strip()
                role = row["role"].strip().lower()
                if not (person and movie and year.isdigit() and role in VALID_ROLES):
                    raise ValueError
            except (KeyError, AttributeError, ValueError):
                print(f"  (skipping bad row on line {line_no})")
                skipped += 1
                continue
            graph.add_credit(person, movie, year, role)
    return graph
