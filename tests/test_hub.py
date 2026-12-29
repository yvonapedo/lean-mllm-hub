"""Offline checks: python3 -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import build_site
import hub
import import_survey
import rules


def paper(title, abstract):
    return {"title": title, "abstract": abstract}


class Classify(unittest.TestCase):
    def test_topics(self):
        cases = [
            ("DropFast: Visual Token Pruning for Multimodal LLMs", "We prune visual tokens in vision-language models.", "image-pruning"),
            ("Token Merging for Faster Video LLMs", "We present video token merging for video large language models.", "video-pruning"),
            ("Visual Token Pruning for Efficient VLA Models", "Robot manipulation with vision-language-action models.", "vla-pruning"),
            ("TinyThing: A Compact Vision-Language Model", "A 500M parameter model for edge devices.", "compact-vlm"),
            ("QuantX: 4-bit Quantization of Vision-Language Models", "Lower memory footprint.", "distill-quant"),
            ("Lite: A Lightweight Vision-Language-Action Model", "Runs on edge devices in real time on a robot.", "compact-vla"),
        ]
        for title, abstract, topic in cases:
            self.assertEqual(rules.classify(paper(title, abstract)), topic, title)

    def test_out_of_scope(self):
        for title, abstract in [
            ("Construction Hazard Detection with Small VLMs", "We use lightweight models on edge devices."),
            ("Token Pruning for BERT", "We prune tokens in a text encoder."),
            ("Efficient Text-to-Image Generation with Multimodal LLMs", "Lower computational cost."),
        ]:
            self.assertIsNone(rules.classify(paper(title, abstract)), title)

    def test_rule_names_match_survey(self):
        views = {v["name"]: v["categories"] for v in hub.load("survey.json", {})["views"]}
        for view, entries in rules.LABEL_RULES.items():
            for category, _ in entries:
                self.assertIn(category, views[view])


class Parsing(unittest.TestCase):
    def test_bib_survives_broken_entry(self):
        bib = import_survey.parse_bib('@article{a,\n title={One {T}wo},\n year={2025}\\begin{figure}\n\n@misc{b,\n title={B},\n eprint={2501.00001}\n}\n@misc{b, title={Other}, note={x}}')
        self.assertEqual(bib["a"]["title"], "One {T}wo")
        self.assertEqual(bib["b"], {"title": "B", "eprint": "2501.00001", "note": "x"})

    def test_tree(self):
        rows = import_survey.parse_tree(r"""\begin{forest} taxstyle [Root, fill=x, [View [Cat [{A~\cite{a}, kind: B~\cite{b}$^\dagger$}]]
            %[Old [{C~\cite{c}}]]
            [Cat 2 [{A~\cite{a}}]]]] \end{forest}""")
        self.assertEqual(rows, [("View", "Cat", "A", "a", False), ("View", "Cat", "B", "b", True), ("View", "Cat 2", "A", "a", False)])

    def test_venue(self):
        self.assertEqual(hub.venue({"comment": "Accepted to CVPR 2026"}), "CVPR 2026")
        self.assertEqual(hub.venue({"comment": "Submitted to CVPR 2026"}), "")
        self.assertEqual(hub.venue({"comment": "15 pages"}), "")

    def test_key_sentence(self):
        text = "Tokens are many, e.g. 576. We propose X, a pruner. It works."
        self.assertEqual(hub.key_sentence(text), "We propose X, a pruner.")


class Data(unittest.TestCase):
    def test_collection(self):
        views, papers = build_site.collect()
        ids = [p["id"] for p in papers]
        self.assertEqual(len(ids), len(set(ids)))
        for p in papers:
            self.assertIn(p["topic"], rules.FAMILY)
            self.assertTrue(p["title"] and p["authors"] and p["date"], p["id"])


if __name__ == "__main__":
    unittest.main()
