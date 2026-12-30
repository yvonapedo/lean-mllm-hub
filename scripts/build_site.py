"""Build the static website into _site/ from the JSON files in data/."""
import datetime as dt
import html
import json
import os
import shutil

import hub
import rules

OUT = hub.ROOT / "_site"


def collect():
    survey = hub.load("survey.json", {"views": [], "papers": []})
    overrides = hub.load("overrides.json", {})
    auto = hub.load("auto.json", [])
    taken = {hub.title_key(p["title"]) for p in survey["papers"]} | {p["arxiv"] for p in survey["papers"] if p["arxiv"]}
    papers = survey["papers"] + [p for p in auto if p["arxiv"] not in taken and hub.title_key(p["title"]) not in taken]
    result, unknown = [], set(overrides)
    for paper in papers:
        ident = paper.get("key") or paper["arxiv"]
        change = overrides.get(ident, {})
        unknown.discard(ident)
        if change.get("hide"):
            continue
        paper = dict(paper, **{k: v for k, v in change.items() if k not in ("hide", "labels")})
        paper["labels"] = dict(paper["labels"], **change.get("labels", {}))
        # A label counts as checked if the survey gives it without a dagger, or a person set it.
        checked = set(change.get("labels", {}))
        if paper["source"] == "auto":
            provisional = [v for v in paper["labels"] if v not in checked]
        else:
            provisional = [v for v in paper.get("provisional", []) if v not in checked]
        result.append({
            "id": ident, "name": paper.get("name", ""), "title": paper["title"], "authors": paper["authors"],
            "date": paper["date"], "venue": paper.get("venue", ""), "arxiv": paper.get("arxiv", ""),
            "doi": paper.get("doi", ""), "url": paper.get("url", ""), "code": paper.get("code", ""),
            "abstract": paper.get("abstract", ""), "summary": hub.key_sentence(paper.get("abstract", "")),
            "topic": paper["topic"], "labels": paper["labels"], "provisional": provisional, "source": paper["source"],
        })
    for ident in sorted(unknown):
        print("overrides.json: no paper with id " + ident)
    result.sort(key=lambda p: (p["date"], p["id"]), reverse=True)
    return survey["views"], result


def link(url, text):
    return '<a href="%s" target="_blank" rel="noopener">%s <span aria-hidden="true">↗</span></a>' % (html.escape(url), text) if url else ""


def fallback(papers):
    parts = []
    for topic, _, name, _ in rules.TOPICS:
        items = "".join('<li><a href="%s">%s</a> (%s)</li>' % (
            html.escape("https://arxiv.org/abs/" + p["arxiv"] if p["arxiv"] else p["url"] or "https://doi.org/" + p["doi"]),
            html.escape(p["title"]), p["date"][:4]) for p in papers if p["topic"] == topic)
        parts.append("<h2>%s</h2><ul>%s</ul>" % (html.escape(name), items))
    return "".join(parts)


def main():
    site = hub.load("site.json", {})
    if os.environ.get("GITHUB_REPOSITORY"):
        site["repo_url"] = site.get("repo_url") or "https://github.com/" + os.environ["GITHUB_REPOSITORY"]
    views, papers = collect()
    updated = hub.load("state.json", {}).get("last_success", str(dt.date.today()))
    data = {
        "updated": updated, "views": views, "papers": papers,
        "topics": [dict(zip(("id", "family", "name", "question"), t)) for t in rules.TOPICS],
    }
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(hub.ROOT / "static", OUT / "static")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    (OUT / "static" / "papers.js").write_text("window.HUB=" + payload + ";\n", encoding="utf-8")
    (OUT / "papers.json").write_text(payload, encoding="utf-8")
    page = (hub.ROOT / "static" / "index.template.html").read_text(encoding="utf-8")
    (OUT / "static" / "index.template.html").unlink()
    repo = site.get("repo_url", "")
    for token, value in {
        "NAME": html.escape(site["name"]), "DESCRIPTION": html.escape(site["description"]),
        "PAPER": link(site.get("survey_url"), "Paper") or '<a href="#">Paper (coming soon)</a>',
        "TOOL": link(site.get("tool_url"), "Compare models"),
        "SUGGEST": link(repo and repo + "/issues/new", "Suggest a paper"),
        "COUNT": str(len(papers)), "UPDATED": dt.date.fromisoformat(updated).strftime("%-d %B %Y"),
        "VERSION": updated.replace("-", "") + "-" + str(len(payload)), "FALLBACK": fallback(papers),
    }.items():
        page = page.replace("{{%s}}" % token, value)
    (OUT / "index.html").write_text(page, encoding="utf-8")
    print("Built %s with %d papers (%d from the survey)" % (
        OUT / "index.html", len(papers), sum(p["source"] == "survey" for p in papers)))


if __name__ == "__main__":
    main()
