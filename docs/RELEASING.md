# Releasing

A release of `chaucer` is a version number, a changelog entry, a tag, and the bundle the
`release-bundle` workflow builds from that tag (wheel, sdist and the static site, as workflow
artifacts). Nothing in this checklist publishes anything: where the package and the site go is
an owner decision (below).

## Checklist (anyone with push access)

Run everything from the repository root, on an up-to-date `main`.

1. **Choose the version.** Set it in both `pyproject.toml` (`[project] version`) and
   `src/chaucer/__init__.py` (`__version__`). `tests/test_release.py` fails if they differ, and
   if the top entry of `CHANGELOG.md` does not name the same version.
2. **Write the changelog entry.** Add `## X.Y.Z` at the top of `CHANGELOG.md` listing what was
   added, changed, fixed and removed since the previous entry (the rule is in README.md,
   "Changelog").
3. **Regenerate the committed artefacts.** Every committed page that a test compares to a fresh
   render must be rebuilt from the current code and data: at least `chaucer status -o
   docs/STATUS.md` and `chaucer scoreboard -o docs/RECONSTRUCTION_SCOREBOARD.md`, and, when the
   corpus, lexicon or renderers changed, the reports, reader pages, glossary, rhyme index,
   pronunciation, vocabulary, metre, forms, course and collation outputs with the commands in
   README.md, "Use". Commit what changes; the gate below fails on any committed page that is
   stale.
4. **Run the gate.**

   ```sh
   ruff check . && ruff format --check . && PYTHONPATH=src python3 -m pytest -q
   ```

5. **Build the site and check its links.**

   ```sh
   chaucer build-site -o site     # ends with the link check; exits 1 on any problem
   ```

   The last line must say `0 problems`. `site/` is not committed.
6. **Build the wheel and the sdist.**

   ```sh
   python3 -m pip install build
   python3 -m build --outdir dist .
   ```

   Install the wheel into a fresh virtual environment and run `chaucer --version`; it must print
   `chaucer X.Y.Z`. `dist/` is not committed.
7. **Merge, then tag.** Merge the version and changelog change to `main` through a pull request,
   then tag that commit and push the tag:

   ```sh
   git tag -a vX.Y.Z -m "chaucer X.Y.Z"
   git push origin vX.Y.Z
   ```

   The `release-bundle` workflow runs on the tag, checks that the tag is `v` followed by the
   package version, repeats steps 5 and 6, and uploads `dist` and `site` as workflow artifacts.
   Download them from the run's summary page to review the release. The workflow has
   `permissions: contents: read` and publishes nothing.

## Steps only the owner can take

These are open in README.md, "Owner decisions open". Until they are decided the bundle stays a
set of workflow artifacts.

- **License.** Choose a license, add the `LICENSE` file and set `license` in `pyproject.toml`.
  Until then no license is granted and the package is not to be redistributed.
- **Repository visibility.** Whether the repository stays private. The workflow artifacts are
  visible to whoever can see the repository.
- **Where to publish.** Whether the package goes to PyPI (or another index) and whether the
  static site is served anywhere (for example GitHub Pages). Either needs a new workflow with
  write permissions and the owner's credentials; the `release-bundle` workflow must stay
  read-only.
