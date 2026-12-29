"""Find new papers on arXiv, keep the relevant ones, label them, and store them in data/auto.json.

    python3 scripts/update_papers.py                 # everything since the last successful run
    python3 scripts/update_papers.py --since 2023-01-01   # backfill
"""
import argparse
import datetime as dt
import sys

import hub
import rules

OVERLAP_DAYS = 10  # re-read recent days: arXiv announces papers some days after submission


def make_record(entry, today, old=None):
    paper = {k: hub.clean_tex(entry[k]) for k in ("title", "abstract")}
    paper.update(arxiv=entry["arxiv"], authors=entry["authors"], date=entry["date"], doi=entry["doi"],
                 venue=hub.venue(entry), code=hub.code_url(entry), source="auto",
                 added=(old or {}).get("added", today))
    topic = rules.classify(paper)
    if topic is None:
        return None
    paper["topic"] = topic
    paper["labels"] = rules.label(paper, topic)
    return paper


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--since", help="YYYY-MM-DD")
    args = parser.parse_args()
    today = dt.datetime.now(dt.timezone.utc).date()
    state = hub.load("state.json", {})
    start = args.since or (dt.date.fromisoformat(state.get("last_success", str(today - dt.timedelta(days=30))))
                           - dt.timedelta(days=OVERLAP_DAYS)).isoformat()
    window = " AND submittedDate:[%s0000 TO %s2359]" % (start.replace("-", ""), today.strftime("%Y%m%d"))

    survey = hub.load("survey.json", {"papers": []})["papers"]
    known_ids = {p["arxiv"] for p in survey if p["arxiv"]}
    known_titles = {hub.title_key(p["title"]) for p in survey}
    auto = {p["arxiv"]: p for p in hub.load("auto.json", [])}
    before, seen, failures = set(auto), {}, 0
    for number, query in enumerate(rules.QUERIES, 1):
        try:
            results = hub.search(query + window)
        except RuntimeError as error:
            failures += 1
            print("Query %d failed: %s" % (number, error), file=sys.stderr)
            continue
        print("Query %d: %d results since %s" % (number, len(results), start), flush=True)
        seen.update({e["arxiv"]: e for e in results})

    for arxiv_id, entry in seen.items():
        if arxiv_id in known_ids or hub.title_key(hub.clean_tex(entry["title"])) in known_titles:
            continue
        paper = make_record(entry, str(today), auto.get(arxiv_id))
        if paper:
            auto[arxiv_id] = paper
    # A paper that has since been added to the survey belongs to the survey.
    auto = {i: p for i, p in auto.items() if i not in known_ids and hub.title_key(p["title"]) not in known_titles}

    hub.save("auto.json", sorted(auto.values(), key=lambda p: (p["date"], p["arxiv"]), reverse=True))
    if not failures:
        state["last_success"] = str(today)
        hub.save("state.json", state)
    new = [p for i, p in auto.items() if i not in before]
    print("%d new, %d collected in total" % (len(new), len(auto)))
    for paper in new[:40]:
        print("  + [%s] %s" % (paper["topic"], paper["title"]))
    if failures:
        # Saved papers are kept; the unchanged date makes the next run cover this window again.
        sys.exit("%d of %d queries failed" % (failures, len(rules.QUERIES)))


if __name__ == "__main__":
    main()
