"""Turn the survey's LaTeX taxonomies and BibTeX file into data/survey.json.

    python3 scripts/import_survey.py ../VLM_pruning_Survey_special_issues

Run it locally whenever the paper changes. The LaTeX sources stay out of the website repository.
"""
import difflib
import re
import sys
from pathlib import Path

import hub
import rules

TREES = [("2_pruning.tex", "pruning"), ("3_compact.tex", "compact")]
# On-topic references that the survey cites or lists but has not placed in a tree yet.
EXTRA = {"liu2026crisprune": "CrisPrune", "pact2025": "PACT", "jeddi2025saint": "SAINT",
         "gopalkrishnan2024multi": "EM-VLM4AD"}
# arXiv ids for references whose .bib entry lacks one and whose title differs on arXiv.
ARXIV_BY_KEY = {"wang2025PDrop": "2410.17247", "cai2025llavakd": "2410.16236"}
TOPIC_BY_KEY = {
    "li2023blip2": "token-compression", "zhang2025llava": "token-compression", "cai2024matryoshka": "token-compression",
    "ye2025voco": "token-compression", "peng2026vlvlm": "token-compression",
    "shen2025fastvid": "video-pruning", "shao2025holitom": "video-pruning", "chen2026streamingtom": "video-pruning",
    "xu2025vlacache": "vla-pruning", "jiang2025lightvla": "vla-pruning", "wang2025specprunevla": "vla-pruning",
    "yang2025efficientvla": "vla-pruning", "tan2025think": "vla-pruning",
    "lin2025evo": "compact-vla", "liu2024robomamba": "compact-vla",
    "wang2023efficientvlm": "distill-quant", "cai2025llavakd": "distill-quant",
}


def parse_bib(text):
    """{key: fields}. Repeated keys are merged, the first occurrence winning."""
    entries = {}
    for match in re.finditer(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", text):
        depth, i = 1, match.end()
        while i < len(text) and depth and not re.match(r"\n\s*@\w+\s*\{", text[i:i + 40]):
            depth += {"{": 1, "}": -1}.get(text[i], 0)
            i += 1
        body, fields = text[match.end():i], {}
        for field in re.finditer(r"([\w-]+)\s*=\s*", body):
            j = field.end()
            if j >= len(body) or (field.start() and body[:field.start()].count("{") != body[:field.start()].count("}")):
                continue
            if body[j] == "{":
                level, k = 1, j + 1
                while k < len(body) and level:
                    level += {"{": 1, "}": -1}.get(body[k], 0)
                    k += 1
                value = body[j + 1:k - 1]
            elif body[j] == '"':
                value = body[j + 1:body.find('"', j + 1)]
            else:
                value = re.match(r"[^,}\n]*", body[j:]).group(0)
            fields[field.group(1).lower()] = hub.squash(value)
        for name, value in fields.items():
            entries.setdefault(match.group(2), {}).setdefault(name, value)
    return entries


def parse_tree(tex):
    """[(view, category, name, key, provisional)] from a forest environment."""
    tex = re.sub(r"(?<!\\)%.*", "", tex)
    tex = tex[tex.index("\\begin{forest}"):tex.index("\\end{forest}")]
    tex = tex[tex.index("["):]
    rows, stack, i = [], [], 0
    while i < len(tex):
        if tex[i] == "[":
            depth, j = 0, i + 1
            while j < len(tex) and not (depth == 0 and tex[j] in "[]"):
                depth += {"{": 1, "}": -1}.get(tex[j], 0)
                j += 1
            stack.append(hub.squash(tex[i + 1:j]))
            if len(stack) == 4:
                leaf = stack[3].strip("{}") + "}"
                for name, key, tail in re.findall(r"([^,;:{}]+?)~\\cite\{([^}]+)\}([^,;]*)", leaf):
                    rows.append((stack[1], stack[2], name.strip(), key, "dagger" in tail))
            i = j
            continue
        if tex[i] == "]":
            stack.pop()
        i += 1
    return rows


def find_arxiv(fields):
    text = " ".join(fields.get(k, "") for k in ("eprint", "journal", "note", "url"))
    match = re.search(r"\b(\d{4}\.\d{4,5})\b", text)
    return match.group(1) if match else ""


def similar(a, b):
    return difflib.SequenceMatcher(None, hub.title_key(a), hub.title_key(b)).ratio()


def bib_authors(text):
    names = []
    for name in re.split(r"\s+and\s+", text):
        parts = [p.strip() for p in hub.clean_tex(name).split(",")]
        names.append(" ".join(reversed(parts)) if len(parts) == 2 else parts[0])
    return [n for n in names if n]


def short_venue(fields):
    text = fields.get("booktitle", "") or fields.get("journal", "")
    for pattern, short in [
            (r"arxiv", ""), (r"Findings.*(EMNLP|ACL)", "Findings"), (r"Empirical Methods|EMNLP", "EMNLP"),
            (r"Neural Information|NeurIPS", "NeurIPS"), (r"Learning Representation", "ICLR"),
            (r"Conference on Machine Learning", "ICML"), (r"AAAI", "AAAI"), (r"European Conference on Computer", "ECCV"),
            (r"International Conference\s+on Computer Vision|ICCV", "ICCV"),
            (r"Computer Vision\s+and Pattern|CVPR", "CVPR"), (r"Transactions on Machine", "TMLR"),
            (r"Circuits and Systems", "IEEE TCSVT"), (r"Robotics and Automation Letters", "IEEE RA-L")]:
        match = re.search(pattern, text, re.I)
        if match:
            if not short:
                return ""
            return "%s %s" % (short + (" of " + match.group(1).upper() if short == "Findings" else ""), fields.get("year", ""))
    return "%s %s" % (hub.clean_tex(text), fields.get("year", "")) if text else ""


def main():
    source = Path(sys.argv[1] if len(sys.argv) > 1 else hub.ROOT.parent / "VLM_pruning_Survey_special_issues")
    bib = parse_bib((source / "bibliography.bib").read_text(encoding="utf-8"))
    papers, views = {}, []
    for filename, family in TREES:
        for view, category, name, key, provisional in parse_tree((source / "section" / filename).read_text(encoding="utf-8")):
            entry = next((v for v in views if v["name"] == view), None)
            if entry is None:
                entry = {"name": view, "family": family, "categories": []}
                views.append(entry)
            if category not in entry["categories"]:
                entry["categories"].append(category)
            paper = papers.setdefault(key, {"key": key, "name": name, "labels": {}, "provisional": [], "family": family})
            if len(name) < len(paper["name"]):
                paper["name"] = name
            labels = paper["labels"].setdefault(view, [])
            if category not in labels:
                labels.append(category)
            if provisional and view not in paper["provisional"]:
                paper["provisional"].append(view)
    for key, name in EXTRA.items():
        if key in bib and key not in papers:
            papers[key] = {"key": key, "name": name, "labels": {}, "provisional": [], "family": ""}

    problems = ["cited in a tree but missing from the .bib: " + k for k in papers if k not in bib]
    papers = {k: p for k, p in papers.items() if k in bib or k in ARXIV_BY_KEY}
    # Ids found by title search in an earlier import are reused, so only new references are searched.
    earlier = {p["key"]: p for p in hub.load("survey.json", {"papers": []})["papers"]}
    known = {k: ARXIV_BY_KEY.get(k) or find_arxiv(bib[k]) or earlier.get(k, {}).get("arxiv", "") for k in papers}
    print("Checking %d arXiv ids" % sum(map(bool, known.values())))
    entries = hub.by_ids([i for i in known.values() if i])
    for key, paper in papers.items():
        fields = bib.get(key, {})
        entry = entries.get(known[key])
        title = hub.clean_tex(fields.get("title", "")) or entry["title"]
        renamed = False
        if known[key] and not entry:
            problems.append("%s: arXiv:%s not found" % (key, known[key]))
        elif entry and similar(entry["title"], title) < 0.75:
            renamed = True
            problems.append("%s: arXiv:%s is titled “%s”, the .bib says “%s”" % (key, known[key], entry["title"], title))
        if not entry and key not in earlier:
            words = re.sub(r"[^\w\s-]", " ", title)
            print("  searching: " + title[:80], flush=True)
            hits = hub._entries(hub._get({"search_query": 'ti:"%s"' % hub.squash(words), "max_results": 5}))
            hits += [] if hits else hub._entries(hub._get(
                {"search_query": " AND ".join("ti:" + w for w in re.findall(r"[A-Za-z]{5,}", words)[:7]), "max_results": 5}))
            entry = max(hits, key=lambda h: similar(h["title"], title), default=None)
            if entry and similar(entry["title"], title) < 0.85:
                entry = None
        if not entry:
            problems.append("%s: no arXiv version found, linked by DOI or URL instead" % key)
        paper.update({
            "arxiv": entry["arxiv"] if entry else "",
            "title": hub.clean_tex(entry["title"]) if entry and not renamed else title,
            "authors": entry["authors"] if entry else bib_authors(fields.get("author", "")),
            "date": entry["date"] if entry else fields.get("year", ""),
            "abstract": hub.clean_tex(entry["abstract"]) if entry else "",
            "venue": short_venue(fields) or (hub.venue(entry) if entry else ""),
            "doi": fields.get("doi", ""), "url": fields.get("url", ""),
            "code": hub.code_url(entry) if entry else "", "source": "survey",
        })
        vla = "VLA Coupling and Execution" in paper["labels"] or "VLA" in paper["name"] or "Action head (VLA only)" in sum(paper["labels"].values(), [])
        paper["topic"] = TOPIC_BY_KEY.get(key) or ("compact-vla" if vla else None) or {
            "pruning": "image-pruning", "compact": "compact-vlm"}.get(paper.pop("family", "")) or \
            ("compact-vlm" if key == "gopalkrishnan2024multi" else "image-pruning")
        paper.pop("family", None)
    hub.save("survey.json", {"views": views, "papers": sorted(papers.values(), key=lambda p: p["key"])})
    print("\nWrote %d papers in %d views" % (len(papers), len(views)))
    print("\n".join(["\nTo check in the paper sources:"] + ["  - " + p for p in problems]) if problems else "No problems found")


if __name__ == "__main__":
    main()
