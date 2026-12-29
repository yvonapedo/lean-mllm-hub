"""Shared helpers: arXiv client, text utilities, JSON storage. Standard library only."""
import html
import json
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
API = "https://export.arxiv.org/api/query"
NS = {"a": "http://www.w3.org/2005/Atom", "x": "http://arxiv.org/schemas/atom"}
DELAY = 3.2  # arXiv asks for at most one request every three seconds
_last_call = 0.0


def load(name, default):
    path = DATA / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def save(name, value):
    text = json.dumps(value, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    (DATA / name).write_text(text, encoding="utf-8")


def squash(text):
    return re.sub(r"\s+", " ", text or "").strip()


def title_key(title):
    """Title reduced to letters and digits, for duplicate detection."""
    text = unicodedata.normalize("NFKD", title.lower())
    return re.sub(r"[^a-z0-9]", "", text)


def _get(params, attempts=5):
    global _last_call
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(attempts):
        time.sleep(max(0.0, DELAY - (time.time() - _last_call)))
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "lean-mllm-hub/1.0"})
            with urllib.request.urlopen(request, timeout=60) as response:
                return ET.fromstring(response.read())
        except (urllib.error.URLError, TimeoutError, ConnectionError, ET.ParseError) as error:
            if attempt == attempts - 1:
                raise RuntimeError("arXiv request failed: %s" % error)
            wait = 10 * 2 ** attempt
            print("  arXiv: %s, retrying in %ds" % (error, wait), flush=True)
            time.sleep(wait)
        finally:
            _last_call = time.time()


def _entry(node):
    def text(path):
        return squash(node.findtext(path, "", NS))

    match = re.search(r"abs/(.+?)(v\d+)?$", text("a:id"))
    if not match or not text("a:title"):
        return None
    return {
        "arxiv": match.group(1),
        "title": text("a:title"),
        "authors": [squash(n.text) for n in node.findall("a:author/a:name", NS)],
        "date": text("a:published")[:10],
        "abstract": text("a:summary"),
        "comment": text("x:comment"),
        "journal": text("x:journal_ref"),
        "doi": text("x:doi"),
    }


def _entries(feed):
    return [e for e in map(_entry, feed.findall("a:entry", NS)) if e]


def search(query, page=200, limit=2000):
    """All results for an arXiv query, newest first."""
    found, start = [], 0
    while start < limit:
        feed = _get({"search_query": query, "start": start, "max_results": page,
                     "sortBy": "submittedDate", "sortOrder": "descending"})
        total = int(feed.findtext("{http://a9.com/-/spec/opensearch/1.1/}totalResults", "0"))
        batch = _entries(feed)
        found += batch
        start += page
        if start >= total:
            break
        if not batch:
            raise RuntimeError("arXiv returned an empty page before the end of the results")
    return found


def by_ids(ids):
    """Metadata for known arXiv ids, as {id: entry}."""
    found, ids = {}, list(ids)
    for i in range(0, len(ids), 100):
        feed = _get({"id_list": ",".join(ids[i:i + 100]), "max_results": 100})
        found.update({e["arxiv"]: e for e in _entries(feed)})
    return found


VENUE = re.compile(
    r"\b(CVPR|ICCV|ECCV|WACV|BMVC|NeurIPS|ICLR|ICML|AAAI|IJCAI|ACL|EMNLP|NAACL|EACL|COLM|TMLR|CoRL|ICRA|IROS|RSS"
    r"|ACM MM|ACM Multimedia|ICASSP|ICME|MICCAI|TPAMI|IJCV|KDD|MLSys)\b['’ ]*((?:20)?2\d)?\b")


def venue(entry):
    """Venue stated by the authors in the arXiv comment or journal reference."""
    if entry.get("journal"):
        match = VENUE.search(entry["journal"])
        if match:
            return " ".join(filter(None, [match.group(1), _year(match.group(2))]))
    comment = entry.get("comment", "")
    if not re.search(r"accept|appear|publish|camera|oral|spotlight|poster|findings|^\W*[A-Z]{3,}", comment, re.I):
        return ""
    if re.search(r"submitted|under review|in review", comment, re.I):
        return ""
    match = VENUE.search(comment)
    if not match:
        return ""
    if re.search(r"workshop", comment, re.I):
        return " ".join(filter(None, [match.group(1), _year(match.group(2)), "Workshop"]))
    return " ".join(filter(None, [match.group(1), _year(match.group(2))]))


def _year(text):
    return "" if not text else text if len(text) == 4 else "20" + text


def code_url(entry):
    text = entry.get("abstract", "") + " " + entry.get("comment", "")
    match = re.search(r"https?://(?:www\.)?github\.com/[\w.-]+/[\w.-]+", text)
    return match.group(0).rstrip(".") if match else ""


def key_sentence(abstract):
    """The sentence of the abstract that states the contribution, quoted unchanged."""
    text = re.sub(r"\b(e\.g|i\.e|et al|vs|Fig|w\.r\.t|cf)\.", lambda m: m.group(0).replace(".", "\0"), abstract)
    sentences = [s.replace("\0", ".") for s in re.split(r"(?<=[.!?])\s+(?=[A-Z\[(])", text)]
    strong = re.compile(r"\b(we|this (paper|work|report|article)|our work)\b.{0,60}\b(propos|introduc|present|develop|design|releas)", re.I)
    weak = re.compile(r"\b(we|this (paper|work|survey|study))\b.{0,40}\b(show|find|study|investigat|review|revisit|analy|argue|demonstrat)", re.I)
    for pattern in (strong, weak):
        for sentence in sentences:
            if pattern.search(sentence):
                return sentence
    return sentences[0] if sentences else ""


def clean_tex(text):
    """Small LaTeX remnants in arXiv metadata and BibTeX, as plain text."""
    text = text.replace("``", "“").replace("''", "”").replace("~", " ")
    text = re.sub(r"\\(?:textbf|textit|emph|texttt|textsc|text|underline|mathbf|mathrm|url)\s*\{([^{}]*)\}", r"\1", text)
    text = re.sub(r"\$\\times\$|\\times\b", "×", text)
    text = re.sub(r"\\([%&_#$])", r"\1", text)
    text = re.sub(r"\$([^$]{1,40})\$", r"\1", text)
    return squash(html.unescape(text.replace("{", "").replace("}", "")))
