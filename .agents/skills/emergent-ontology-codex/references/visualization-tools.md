# Visualization tools

Generate an offline HTML viewer with the installed `ttl-explorer` package:

```bash
python "<skill-dir>/scripts/export_graph.py" KNOWLEDGE.ttl --output-dir visualizations
```

For modular graphs, include the catalog and all direct-child `.ttl` files:

```bash
python "<skill-dir>/scripts/export_graph.py" KNOWLEDGE.ttl --module-dir .knowledge --output-dir visualizations
```

The module directory may be configured; a relative path is resolved beside the
input file. Nested directories are not searched. No links or imports are followed.
Use `--stem` to choose the output filename and `--force` to replace an existing
HTML file. The default output is `visualizations/INPUT.html`.

The viewer works offline from `file://`. Search, inspect RDF facts, navigate views,
and use **Export view as SVG** for the current browser view. Generate a catalog-only
view by omitting `--module-dir`; pass one module as input for a module-only view.

Install the skill's `requirements.txt` before using the command. `ttl-explorer`
is a runtime dependency and supplies the HTML generation and viewer.
