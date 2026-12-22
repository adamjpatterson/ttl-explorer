# Running tests

Run the standard suite from the repository root:

```sh
PYTHONPATH=src python -m unittest discover -s tests -v
```

The browser tests are skipped unless you explicitly enable them. Install their
optional dependencies into your development environment:

```sh
python -m pip install -e ".[browser-tests]"
python -m playwright install chromium
```

Then run the full suite, including browser checks:

```sh
TTL_EXPLORER_BROWSER_TESTS=1 PYTHONPATH=src python -m unittest discover -s tests -v
```

You can use an existing Chrome installation instead of downloading Chromium by
setting `TTL_EXPLORER_BROWSER_EXECUTABLE` to its executable path.

The browser checks open generated HTML through `file://` with networking disabled.
They cover type filters, keyboard activation, navigation and reload, recovery from
an empty view, SVG downloads, and toolbar placement with a large legend at several
window widths. Hidden-iframe checks cover deferred fitting and preservation of
pan and zoom across visibility changes and resizing. Each test uses a fresh
browser context. JavaScript errors and attempted HTTP requests fail the tests.

Playwright is a development extra; normal installations do not require it.
