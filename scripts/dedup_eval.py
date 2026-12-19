"""Score the dedup matcher against the hand-labelled pairs."""

import csv
from pathlib import Path

from job_agent.dedup import JobKey, make_key, same_job

PAIRS_PATH = Path("evals/dedup_pairs.csv")


def side_key(row: dict[str, str], side: str) -> JobKey:
    """Build the key for one side of a pair, treating a blank location as missing."""
    location = row[f"{side}_location"] or None
    return make_key(row[f"{side}_company"], row[f"{side}_title"], location)


def describe(row: dict[str, str]) -> str:
    """Return a short one-line view of a pair."""
    return f"{row['a_company']} | {row['a_title']}  vs  {row['b_company']} | {row['b_title']}"


def main() -> None:
    """Print precision, recall and every pair the matcher got wrong."""
    true_pos = false_pos = false_neg = 0
    total = 0
    with PAIRS_PATH.open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            total += 1
            expected = row["label"].strip() == "1"
            predicted = same_job(side_key(row, "a"), side_key(row, "b"))
            if predicted and expected:
                true_pos += 1
            elif predicted:
                false_pos += 1
                print(f"WRONG MERGE: {describe(row)}")
            elif expected:
                false_neg += 1
                print(f"MISSED:      {describe(row)}")

    precision = true_pos / (true_pos + false_pos) if true_pos + false_pos else 1.0
    recall = true_pos / (true_pos + false_neg) if true_pos + false_neg else 1.0
    print(f"\n{total} pairs, precision {precision:.0%}, recall {recall:.0%}")


if __name__ == "__main__":
    main()
