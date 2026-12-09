# Publishing the bibliography

The repository is [flaviadzodan/research-bibliography](https://github.com/flaviadzodan/research-bibliography). GitHub Pages serves the generated `docs/` folder at [the bibliography site](https://flaviadzodan.github.io/research-bibliography/).

Edit `data/catalogue.json`, then build and check the release before committing it to main.

```sh
python3 scripts/build.py --release --base-url https://flaviadzodan.github.io/research-bibliography/
python3 scripts/check.py --release
```

In repository Settings → Pages, select **Deploy from a branch**, **main** and **/docs**. After deployment, check the homepage, an individual work, the downloads and [the sitemap](https://flaviadzodan.github.io/research-bibliography/sitemap.xml). The build uses the existing Zenodo identifiers. Keep automatic Zenodo release archiving disabled.

## Reciprocal links

The Research Papers and ORCID can link to the public bibliography once it is live. The bibliography links back to the research profile, ORCID and preservation records. The separate GitHub profile README can be copied to the account profile repository as its README. Keep source and publication rights with the respective rightsholders as described in RIGHTS.md.
