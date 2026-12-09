#!/usr/bin/env python3
"""Write a self-contained HTML review copy to stdout from the source catalogue."""
from html import escape
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
catalogue = json.loads((root / "data/catalogue.json").read_text())
profile = catalogue["profile"]
entries = sorted(catalogue["entries"], key=lambda e: (e["issued"] or "9999", e["id"]))
archives = [entry for entry in entries if entry.get("archived")]
originals = [entry for entry in entries if not entry.get("archived")]

def link(title, target):
    return f'<a href="{escape(target, quote=True)}">{escape(title)}</a>'

def row(entry):
    date = entry["issued"] or "Undated"
    qualifier = {"public presentation": "presentation", "author-archive witness": "dated author archive",
                 "repository publication": "Zenodo deposit"}.get(entry["date_basis"])
    if qualifier:
        date += " · " + qualifier
    title = escape(entry["title"])
    if entry.get("url"):
        title = link(entry["title"], entry["url"])
    details = [entry["kind"].replace("-", " ").capitalize(), entry.get("venue")]
    if entry.get("role"):
        details.append("Flavia Dzodan · " + entry["role"])
    if entry.get("coauthor_groups"):
        details.append("With " + ", ".join(entry["coauthor_groups"]))
    if entry.get("publisher"):
        details.append("Publisher: " + entry["publisher"])
    if entry.get("funder"):
        details.append("Publication financed by " + entry["funder"])
    if entry.get("page_count"):
        details.append(f'{entry["page_count"]} pages')
    lines = [escape(" · ".join(filter(None, details)))]
    if entry.get("note"):
        lines.append(escape(entry["note"]))
    if entry.get("archived"):
        lines.append(escape(f'Source-reported issue date or range: {entry["historical_coverage"]}. '
                            f'DataCite publication year: {entry["registry_publication_year"]}. '
                            f'DOI registration date: {entry["doi_registered"]}.'))
    sources = [link(label, entry[key]) for key, label in
               (("witness", "Source"), ("corroborating_url", "Corroborating source")) if entry.get(key)]
    sources += [link("Preservation record", "https://doi.org/" + doi) for doi in entry.get("archives", [])]
    if sources:
        lines.append(" · ".join(sources))
    detail = "".join(f"<small>{line}</small>" for line in lines)
    return (f'<li class="entry" id="{escape(entry["id"])}"><span class="date">{escape(date)}</span>'
            f'<div>{title}{detail}</div></li>')

def section(anchor, title, records):
    return (f'<section id="{anchor}"><h2>{title}</h2><ul class="entries">'
            + "".join(row(entry) for entry in records) + "</ul></section>")

styles = (root / "scripts/site.css").read_text()
print(f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow"><title>Flavia Dzodan | Bibliography review</title>
<style>{styles}</style></head><body><div class="flag">Private review · metadata only</div>
<main><h1>Research bibliography</h1><p class="lead">{escape(profile["name"])} · {link("ORCID", profile["orcid"])}</p>
<p>{len(entries)} records, including {len(originals)} works, editions and presentations and {len(archives)} preservation records.</p>
<nav><a href="#chronology">Chronology</a> · <a href="#constellations">Constellations</a> · <a href="#preservation">Preservation records</a></nav>''')
print(section("chronology", "Originals and presentations", originals))
print(section("preservation", "Preservation records", archives))
print('<section id="constellations"><h2>Research constellations</h2>')
for group, name in catalogue["constellations"].items():
    print(f"<details><summary>{escape(name)}</summary><ul>")
    for entry in entries:
        if group in entry["constellations"]:
            print("<li>" + link(entry["title"], "#" + entry["id"]) + " · "
                  + escape(entry["kind"].replace("-", " ")) + "</li>")
    print("</ul></details>")
print("</section></main></body></html>")
