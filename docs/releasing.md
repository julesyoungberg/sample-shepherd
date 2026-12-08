# Releasing to PyPI

How to build the `sample-shepherd` package and publish it to [PyPI](https://pypi.org), the
Python package index, so people can install it with `uv tool install sample-shepherd` or
`pipx install sample-shepherd`. Publishing needs Jules's OK every time.

## Before a release

- `pyproject.toml` has a `license` and the repository has a `LICENSE` file.
- `version` in `pyproject.toml` is new: PyPI never takes the same version twice.
- `.venv/bin/pytest` passes.

## Build and check

```bash
uv build --out-dir dist                       # dist/: a wheel and a source archive (sdist)
uvx twine check --strict dist/*               # the metadata PyPI will show
uvx --from dist/sample_shepherd-*.whl sample-shepherd export profiles   # installs and runs
```

The wheel carries the device profiles, Fourier patches, example config and eval labels
(`[tool.hatch.build.targets.wheel.force-include]`). The sdist takes only the paths in
`[tool.hatch.build.targets.sdist] include`; each starts with `/` so it matches at the
repository root only, not `app/src` or `node_modules`.

## Publish

Try [TestPyPI](https://test.pypi.org) first. Each needs an account and an API token.

```bash
uv publish --publish-url https://test.pypi.org/legacy/ --token "$TEST_PYPI_TOKEN" dist/*
uvx --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ sample-shepherd --help
uv publish --token "$PYPI_TOKEN" dist/*
```

Then point the README's Install section and `skills/sample-shepherd/SKILL.md` at
`uv tool install sample-shepherd`.
