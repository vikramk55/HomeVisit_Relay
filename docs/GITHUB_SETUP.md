# Repository publication and documentation deployment

[Project overview](../README.md) · [Security boundaries](../SECURITY.md)

## 1. Keep source and presentation separate

Markdown is the canonical documentation in the repository. GitHub renders it when someone browses the repository. The static application documentation website uses generated HTML under `docs/guides/` so it also renders professionally in a browser, locally or on GitHub Pages, with no backend, CDN or external Markdown renderer.

The source script `scripts/build_docs.py` uses the existing pinned development dependency markdown-it-py. It converts the current README and selected documentation Markdown files plus the evaluation/capture JSON into styled pages. The existing screenshot gallery and PNG files remain in `docs/workflow-demo/`; only its report/manifest navigation links are updated. The stylesheet is `docs/assets/guide.css`.

Edit the Markdown files, not the generated guide HTML. After documentation changes or regenerating the capture gallery, rerun the documentation builder from the repository root:

~~~powershell
.\.venv\Scripts\python.exe scripts/build_docs.py
.\.venv\Scripts\python.exe scripts/build_docs.py --check
Start-Process (Resolve-Path "docs/index.html").Path
~~~

Expect 12 generated documentation pages. The builder fails for missing source files or unresolved local links; restore/fix the referenced source or evidence rather than fabricate output. The check option rejects stale generated pages. The capture gallery must already be present, including its screenshot report and manifest. Keep `docs/guides/` tracked because Pages deploys the static files; it does not run the Python generator when serving the site.

## 2. Review your Git repository

Use your own personal repository. Verify local author and remote; do not accidentally push to an unrelated account.

~~~powershell
git status --short
git remote -v
git config --local user.name
git config --local user.email
~~~

If not initialized, create the repo once with `git init -b main`, set personal local Git author name/email, create an empty GitHub repository and use the actual supplied URL with `git remote add origin`. For an existing repo, retain its intended branch and remote.

Keep credentials, runtime DBs, dependencies, model weights and temporary artifacts out of Git. Publish only original synthetic evidence and source. Verify screenshots contain no real data or tokens.

## 3. Stage the documentation update

~~~powershell
git add docs/ENGINEERING_STANDARDS.md docs/GITHUB_SETUP.md docs/index.html docs/assets/guide.css scripts/build_docs.py
git add docs/guides docs/workflow-demo/index.html
git diff --cached --stat
git diff --cached --check
git status --short
git commit -m "Update engineering documentation and static documentation website"
git push
~~~

For a new branch with no configured upstream, use the actual intended branch name with `git push -u origin`. Stage other files only if intentionally changed.

## 4. GitHub Pages

After pushing and checking the repository, configure Pages to deploy from the intended branch (typically main) and the /docs directory. Retain docs/.nojekyll. Wait for successful deployment, then open the published Pages URL. Click Engineering quality, Technical guide, Verification, Screenshot report and other navigation. Each documentation button opens a styled HTML page rather than a raw Markdown file.

The Pages site is a static documentation website, not a publicly exposed live backend or healthcare system. To run HomeVisit Relay, follow the [local setup](../README.md#quick-start--windows).
