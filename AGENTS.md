# Repository guidance

This package turns a local Turtle file into a self-contained HTML graph explorer.

## Layout

- `src/ttl_explorer/__main__.py` implements the CLI, RDF conversion, and HTML generation.
- `src/ttl_explorer/graph_io.py` loads Turtle files, preserving literal spellings and file-local blank nodes.
- `src/ttl_explorer/viewer.html` is the offline browser viewer. Keep it self-contained; generated files must work from `file://` without a server or network connection.
- `tests/test_cli.py` covers the command and its generated artifact.
- `pyproject.toml` declares the `ttl-explorer` console command and includes the HTML asset in wheels.
- `KNOWLEDGE.ttl` and `.knowledge/` describe the repository. The installed graph skill lives in `.agents/skills/emergent-ontology-codex/`.

## Workflow

- Use `python -m ttl_explorer graph.ttl` or `ttl-explorer graph.ttl` for a manual check. Python module names use underscores.
- Run `PYTHONPATH=src python -m unittest discover -s tests -v` after changing code or the viewer.
- For viewer interaction or layout changes, also run the optional browser suite described in `tests/README.md`.
- For a local graph viewer, run `PYTHONPATH=src python -m ttl_explorer KNOWLEDGE.ttl --module-dir .knowledge -o KNOWLEDGE.html`; the generated HTML is ignored by Git.
- Update the Turtle knowledge graph only when the user requests or approves it; follow the installed skill's update and validation guidance.
- When changing packaging, build a wheel and verify that it contains `ttl_explorer/viewer.html` and the console entry point.
- Keep output local and offline. Preserve the default `INPUT.html` name, explicit `--open` browser launch, and protection against overwriting input or existing output without `--force`.
- `--serve` opens an in-memory viewer on loopback and runs until Ctrl+C; it must not write HTML. Keep it opt-in so existing file-producing workflows continue to work.
- `--module-dir` includes the input file plus direct-child `.ttl` files from a directory resolved beside the input. Do not recurse or silently include non-Turtle files. Protect every input from output aliases, including hard links.
- Escape graph data when embedding it in HTML. Treat Turtle labels and identifiers as untrusted content.
- Support the Python versions declared in `pyproject.toml`; avoid syntax and standard library APIs unavailable on Python 3.8.
- Add `Co-authored-by: Codex <noreply@openai.com>` to commits involving Codex, matching the repository's commit history.

Keep the title and toolbar in a wrapping header-top row, with the type legend
in a separate full-width row below. Large legends must not push the toolbar down.

Hidden viewers have no usable viewport dimensions. Defer fitting until visible;
preserve zoom and the graph point at the viewport center across hide/show and
resizing. Cover these cases in the optional browser suite when changing layout.
