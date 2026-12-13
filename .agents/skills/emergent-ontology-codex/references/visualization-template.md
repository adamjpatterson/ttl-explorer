# Visualization prompt

> Visualize [graph path] as an offline HTML viewer.
> Save the view to [output directory].

Replace square-bracket placeholders with the existing Turtle graph path and output directory. The default output directory is `visualizations/`.

If the input is a modular catalog, pass its module directory with `--module-dir`.
This combines the catalog itself with every direct-child `.ttl` file. Use only the
catalog or a selected module when explicitly requested.
