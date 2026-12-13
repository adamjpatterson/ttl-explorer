---
name: emergent-ontology-codex
description: Build source-grounded, connected knowledge graphs with emergent ontologies in single or modular form from books, directories, documentation, or other supplied resources in Turtle, and validate or export RDF graphs to an offline HTML viewer with SVG download. Use when asked to construct, update, or visualize a knowledge graph or emergent ontology.
license: MIT
compatibility: Python 3.10+ and RDFLib are required for validation and visualization.
metadata:
  author: Adam Patterson
  version: "0.11.1"
---

# Emergent Ontology

## Create the graph

Use [the construction prompt](references/construction-template.md), replacing
`[resource]` and `[destination]` with the user's choices. Default to
`KNOWLEDGE.ttl`; keep graph data outside agent instruction files.

When the user requests modular graphs, such as “Use modular graphs.”, apply
[the modular instructions](references/modular-graphs.md) in place of the
construction template's single-file output requirement. Keep its other guidance.

## Update the graph

Update an existing graph only when the user explicitly requests or approves it;
do not refresh it automatically after project changes. Suggest an update only at a
meaningful milestone or when stale graph information affects the task, and wait for
approval. Once authorized, follow [the update guidance](references/update-graph.md).

## Validate the graph

Run structural validation after construction or updates to check Turtle syntax and resource
connectivity, and address any reported errors before delivery.

Use an available Python 3.10+ environment, respecting the user’s chosen
environment. Check that the dependencies satisfy the installed skill’s `requirements.txt`;
install from that file if missing or incompatible. Replace
`<skill-dir>` with the installed skill directory and use the chosen graph path:

```bash
python "<skill-dir>/scripts/validate_graph.py" KNOWLEDGE.ttl
```

For modular output, validate the catalog and each module separately and check
the catalog’s local file links.

Use `--namespace` to check local definitions when needed; see
`validate_graph.py --help` for options.

## Visualize the graph

Visualization is a separate task after graph creation and validation. Use
[the visualization prompt](references/visualization-template.md) with the user's
graph path and output directory. Follow
[the tool documentation](references/visualization-tools.md) to generate the views.

If the input is a modular catalog, pass its module directory with `--module-dir`
to combine the catalog and direct-child Turtle files. Honor requests for a
catalog-only or individual-module view.

Link the graph or generated views and report validation results.
