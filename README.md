# LeanMLLM Hub

A searchable collection of papers on visual token pruning and compact architectures for multimodal large language models. A GitHub Action searches arXiv every day, adds the relevant papers and republishes the site.

## Publish it

1. Create a **public** GitHub repository and push this folder to its `main` branch.
2. In the repository, open **Settings → Pages** and set **Source** to **GitHub Actions**.
3. Open **Actions → Update papers and publish** and choose **Run workflow**.

The site appears at `https://<user>.github.io/<repository>/`. No API key or server is needed.

GitHub pauses scheduled workflows in a public repository after 60 days without activity. The daily commits normally prevent that; if it happens, re-enable the workflow in the Actions tab.

## How papers get in

| Source | File | Updated by |
| --- | --- | --- |
| Papers placed in the survey | `data/survey.json` | `import_survey.py`, run by you |
| Papers found on arXiv | `data/auto.json` | `update_papers.py`, run daily |
| Your corrections | `data/overrides.json` | you |

Automatic papers are selected and labelled by the keyword rules in `scripts/rules.py`. Nobody checks them before they appear, so the site marks them "Added automatically" and draws their labels with a dashed outline. The survey's † placements get the same outline.

### Correct a paper

Edit `data/overrides.json`. Use the arXiv ID for automatic papers and the BibTeX key for survey papers:

```json
{
 "2612.01234": {"hide": true},
 "2612.05678": {"topic": "compact-vlm", "labels": {"Lifecycle (when)": ["Post-training (training-free)"]}}
}
```

Labels set here count as checked. Topic IDs are listed in `scripts/rules.py`.

### After changing the survey

```sh
python3 scripts/import_survey.py ../VLM_pruning_Survey_special_issues
```

This reads the two taxonomy trees and the `.bib` file, and prints citation problems it notices. The LaTeX sources are not copied.

## Run it locally

Python 3.9 or later, no packages to install.

```sh
python3 scripts/update_papers.py                      # new papers since the last run
python3 scripts/update_papers.py --since 2023-01-01   # search again from a date
python3 scripts/build_site.py                         # then open _site/index.html
python3 -m unittest discover tests
```

Site name, survey link and other links are in `data/site.json`. The header shows "Paper (coming soon)" until you set `survey_url`.
