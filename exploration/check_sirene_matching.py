"""
check_sirene_matching.py

Goal: measure how many SIRENE matches of enrich_dinum.py are right, not only
how many were found. Scores 100 hand-labelled (employer name, SIREN) pairs
(data/sirene_match_labels.csv) of the 2026-09-26 run and prints the accuracy
per rule family, the total weighted by offers and every wrong pair.

Sample: every pair found by group consolidation (38) or by the other loose
rules (27), the two exact-name pairs with the most offers, and 33 pairs drawn
at random from the other 253.

Labels: same_company, same_group (parent, or group company in the same
business), wrong, doubtful. first_answer was given with the matching rule
hidden; final_answer follows a review of the disagreements with an AI
assistant.

Run: from the repo root -> python3 exploration/check_sirene_matching.py
"""

import collections
import csv
import json
import math
import sys

DUMP_PATH = "data/raw/enrich_dinum_2026-09-26_2208.json"
LABELS_PATH = "data/sirene_match_labels.csv"

EXACT_NAME_STATUSES = {
    "match_name", "match_name_dept", "match_name_national",
    "match_name_national_no_geo",
}
FAMILIES = ("exact_name", "group_consolidation", "other_rules")
# The only stratum of the sample that was drawn, not checked in full.
RANDOM_STRATUM = "exact_name_random"
CONFIDENCE = 0.95


def rule_family(match_status):
    """Returns the rule family of a match status."""
    if "consolidated_group" in match_status:
        return "group_consolidation"
    return "exact_name" if match_status in EXACT_NAME_STATUSES else "other_rules"


def load_pairs():
    """
    Groups the matched offers by (upper-cased employer name, SIREN).

    A pair reached by rules of two families takes the riskier one, so that
    its offers are counted once.

    Returns:
        {(name, siren): {"family": ..., "offers": ...}}
    """
    with open(DUMP_PATH, encoding="utf-8") as dump_file:
        rows = json.load(dump_file)["resultats"]

    statuses = collections.defaultdict(list)
    for row in rows:
        if row["company"]:
            name = " ".join(row["employer_name_on_offer"].split()).upper()
            statuses[(name, row["company"]["siren"])].append(row["match_status"])

    pairs = {}
    for key, pair_statuses in statuses.items():
        families = {rule_family(status) for status in pair_statuses}
        riskiest = next(f for f in ("group_consolidation", "other_rules", "exact_name")
                        if f in families)
        pairs[key] = {"family": riskiest, "offers": len(pair_statuses)}
    return pairs


def right_share(rows, column, accepted):
    """Returns the offer-weighted share of rows with an accepted label."""
    right = sum(row["offers"] for row in rows if row[column] in accepted)
    return right / sum(row["offers"] for row in rows)


def wrong_pairs_range(wrong, checked, population):
    """
    Returns the lowest and highest number of wrong pairs in the population
    compatible with the sample: exact hypergeometric interval, since the draw
    is without replacement from a small population.
    """
    def chance(total_wrong, counts):
        ways = sum(math.comb(total_wrong, k) * math.comb(population - total_wrong, checked - k)
                   for k in counts)
        return ways / math.comb(population, checked)

    tail = (1 - CONFIDENCE) / 2
    plausible = [n for n in range(population + 1)
                 if chance(n, range(wrong + 1)) >= tail
                 and chance(n, range(wrong, checked + 1)) >= tail]
    return plausible[0], plausible[-1]


def print_scores(labels, pairs, column, accepted):
    """
    Prints the accuracy per family and the weighted total for one label
    column. The interval assumes that wrong pairs of the random stratum carry
    an average number of offers.
    """
    total_offers = sum(pair["offers"] for pair in pairs.values())
    drawn = [row for row in labels if row["stratum"] == RANDOM_STRATUM]
    checked_in_full = [row for row in labels if row["stratum"] != RANDOM_STRATUM]
    unsampled_offers = total_offers - sum(row["offers"] for row in checked_in_full)

    for family in FAMILIES:
        family_offers = sum(p["offers"] for p in pairs.values() if p["family"] == family)
        full = [row for row in checked_in_full if row["family"] == family]
        right = sum(row["offers"] for row in full if row[column] in accepted)
        if family == "exact_name":
            right += unsampled_offers * right_share(drawn, column, accepted)
        rows = [row for row in labels if row["family"] == family]
        right_pairs = sum(row[column] in accepted for row in rows)
        print(f"  {family}: {100 * right / family_offers:.1f}% of {family_offers} offers "
              f"({right_pairs} of {len(rows)} pairs)")

    right_in_full = sum(row["offers"] for row in checked_in_full if row[column] in accepted)
    total = right_in_full + unsampled_offers * right_share(drawn, column, accepted)

    population = (sum(pair["family"] == "exact_name" for pair in pairs.values())
                  - sum(row["family"] == "exact_name" for row in checked_in_full))
    wrong = sum(row[column] not in accepted for row in drawn)
    fewest, most = wrong_pairs_range(wrong, len(drawn), population)
    low, high = ((right_in_full + unsampled_offers * (1 - n / population)) / total_offers
                 for n in (most, fewest))
    print(f"  total: {100 * total / total_offers:.1f}% of {total_offers} offers "
          f"({100 * low:.1f} to {100 * high:.1f}, sampling alone)")


def main():
    """Prints the scores of the first answers, then of the final ones."""
    pairs = load_pairs()
    with open(LABELS_PATH, newline="", encoding="utf-8") as labels_file:
        labels = list(csv.DictReader(labels_file))

    for row in labels:
        pair = pairs.get((row["employer_name"], row["siren"]))
        if pair is None:
            sys.exit(f"{row['employer_name']} ({row['siren']}) is not in {DUMP_PATH}.")
        row.update(pair)

    for column in ("first_answer", "final_answer"):
        for title, accepted in (("same company", {"same_company"}),
                                ("same company or group", {"same_company", "same_group"}),
                                ("same company, group or doubtful", {"same_company", "same_group", "doubtful"})):
            print(f"\n{column}, {title}:")
            print_scores(labels, pairs, column, accepted)

    print("\nWrong pairs:")
    for row in labels:
        if row["final_answer"] == "wrong":
            print(f"  {row['employer_name']} | {row['siren']} | {row['family']} | {row['offers']} offer(s)")


if __name__ == "__main__":
    main()
