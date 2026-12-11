# Releasing a version

AutoCertify uses [semantic versioning](https://semver.org/): `0.1.0`, `0.1.1`, `0.2.0`, ...
The version lives in one place: `src/autocertify/__init__.py`.

## Each release
1. Move the entries under "Unreleased" in `CHANGELOG.md` into a new version heading with today's
   date.
2. Change `__version__` in `src/autocertify/__init__.py`.
3. Commit, open a pull request, and merge when CI is green.
4. Tag and publish a GitHub release:
   ```
   git switch main && git pull
   git tag v0.1.0
   git push origin v0.1.0
   ```
   Then on GitHub: Releases, Draft a new release, choose the tag, paste the changelog entry.
5. Attach the published UiPath package (`AutoCertifyEngine.<version>.nupkg`) to the release.

## Publishing to PyPI
Always try **TestPyPI** first (https://test.pypi.org), a practice copy of PyPI.

**Easiest first time (manual):**
```
python -m build
twine upload --repository testpypi dist/*
```
Use an API token (never your password). Test the install in a fresh virtual environment:
```
pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ autocertify
autocertify --version
```
Then `twine upload dist/*` for the real PyPI.

**Better (no tokens): trusted publishing.** On pypi.org, Your projects, Publishing, add a trusted
publisher: your GitHub user, the repository `autocertify`, workflow name `release.yml`,
environment `pypi`. Then add this workflow. It is a *draft that I could not run*: try it on
TestPyPI first (add a `testpypi` environment and `repository-url: https://test.pypi.org/legacy/`).

```yaml
# .github/workflows/release.yml
name: Release
on:
  release:
    types: [published]
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: python -m pip install build
      - run: python -m build
      - uses: actions/upload-artifact@v4
        with:
          name: dist
          path: dist/
  publish:
    needs: build
    runs-on: ubuntu-latest
    environment: pypi
    permissions:
      id-token: write
    steps:
      - uses: actions/download-artifact@v4
        with:
          name: dist
          path: dist/
      - uses: pypa/gh-action-pypi-publish@release/v1
```

A version number can only be uploaded to PyPI once. If something is wrong, release a new patch
version rather than trying to overwrite.
