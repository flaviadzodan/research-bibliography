# Flavia Dzodan • Research Bibliography

An independent, metadata-only research bibliography. It connects original publications, presentations and translations to existing preservation records without treating a 2026 deposit date as the date the original work was made public.

[The Research Papers](https://theresearchpapers.org/about.html) · [ORCID](https://orcid.org/0009-0000-7887-4419) · [Research dispatches](https://buttondown.com/dzodan) · [Transversal Media](https://buttondown.com/dzodan/archive/dispatch-009-latent-mournings-notes-on/)

## Bibliography

[Browse the bibliography](https://flaviadzodan.github.io/research-bibliography/) or open `docs/index.html` locally. Browse by chronology or research constellation.

- [BibTeX / BibLaTeX](docs/exports/bibliography.bib)
- [CSL-JSON](docs/exports/bibliography.csl.json)
- [CSV](docs/exports/bibliography.csv)
- [Schema.org graph](docs/exports/schema.jsonld)
- [GitHub profile README](PROFILE-README.md)
- [Publishing and reciprocal links](DEPLOYMENT.md)
- [Rights and credit policy](RIGHTS.md)
- [Evidence, coverage and metadata rules](DATA-GUIDE.md)

## Maintenance

Edit only `data/catalogue.json` for bibliography entries, dates, source links, profile identity and constellations. Then run:

```sh
python3 scripts/build.py --release --base-url https://flaviadzodan.github.io/research-bibliography/
python3 scripts/check.py --release
```

For a single-file review preview, run `python3 scripts/preview.py > bibliography-preview.html` outside the generated docs folder.

The Python standard library is sufficient. All of `docs/` is generated. Do not edit the export files, HTML, JSON-LD or sitemap by hand. Keep each stable ID across corrections. A catalogue ID identifies a row in this project, not a DOI or an external authority record. Nothing in this repository automatically updates GitHub, ORCID or Zenodo.
