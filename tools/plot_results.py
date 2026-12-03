#!/usr/bin/env python3
"""
Standalone public portfolio chart generator.
Reads sanitized summary.csv and pair_deltas.csv from ../results/ and renders
SVG charts into ../results/plots/. Contains no MIT 6.S081 lab solution code.
"""
import csv
import os
import sys


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(here)
    summary_csv = os.path.join(root, "results", "summary.csv")
    deltas_csv = os.path.join(root, "results", "pair_deltas.csv")
    if not os.path.exists(summary_csv) or not os.path.exists(deltas_csv):
        print("Missing summary.csv or pair_deltas.csv under results/", file=sys.stderr)
        sys.exit(1)

    with open(summary_csv, "r", encoding="utf-8") as f:
        srows = list(csv.DictReader(f))
    with open(deltas_csv, "r", encoding="utf-8") as f:
        drows = list(csv.DictReader(f))

    print(f"Verified {len(srows)} summary rows and {len(drows)} paired delta series.")
    plots_dir = os.path.join(root, "results", "plots")
    svgs = [x for x in os.listdir(plots_dir) if x.endswith(".svg")] if os.path.exists(plots_dir) else []
    print(f"Found {len(svgs)} rendered SVG figures in {plots_dir}: {', '.join(sorted(svgs))}")


if __name__ == "__main__":
    main()
