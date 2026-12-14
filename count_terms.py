"""Count literal AI terms in UTF-8 reports and write CSV to standard output."""
import argparse
import csv
import re
import sys
from collections import Counter
from pathlib import Path


def load_terms(path):
    terms = [line.strip() for line in path.read_text(encoding="utf-8-sig").splitlines()]
    lookup = {term.casefold(): term for term in terms if term}
    if not lookup:
        raise ValueError("The dictionary is empty.")
    if len(lookup) != sum(bool(term) for term in terms):
        raise ValueError("The dictionary contains duplicate terms.")
    patterns = []
    for term in sorted(lookup.values(), key=len, reverse=True):
        pattern = re.escape(term)
        if term[0].isascii() and term[0].isalnum():
            pattern = r"(?<![A-Za-z0-9_])" + pattern
        if term[-1].isascii() and term[-1].isalnum():
            pattern += r"(?![A-Za-z0-9_])"
        patterns.append(pattern)
    return lookup, re.compile("|".join(patterns), re.IGNORECASE | re.ASCII)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", type=Path, help="Directory containing UTF-8 .txt reports")
    parser.add_argument("--terms", type=Path, default=Path(__file__).with_name("terms.txt"))
    args = parser.parse_args()
    try:
        lookup, matcher = load_terms(args.terms)
        paths = sorted(p for p in args.reports.glob("*.txt") if p.is_file() and p.resolve() != args.terms.resolve())
        if not paths:
            parser.error("No .txt reports in the input directory.")
        rows = []
        for path in paths:
            body = path.read_text(encoding="utf-8-sig")
            counts = Counter(m.group().casefold() for m in matcher.finditer(body))
            for key, label in lookup.items():
                rows.append((path.name, label, counts[key]))
    except (OSError, UnicodeError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    writer = csv.writer(sys.stdout)
    writer.writerow(["file", "term", "count"])
    writer.writerows(rows)


if __name__ == "__main__":
    main()
