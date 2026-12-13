# Turtle Explorer

[![PyPI - Version](https://img.shields.io/pypi/v/ttl-explorer.svg)](https://pypi.org/project/ttl-explorer)
[![PyPI - Python Version](https://img.shields.io/pypi/pyversions/ttl-explorer.svg)](https://pypi.org/project/ttl-explorer)

Turtle Explorer turns local Turtle RDF files into a self-contained HTML graph viewer. Open the generated file in a browser; it works offline, with no server required.

## Installation

```console
pip install ttl-explorer
```

## See the viewer

This overview shows a knowledge graph of the Turtle Explorer repository itself. Select a node or search for a resource to inspect its relationships and RDF properties.

![Overview of the Turtle Explorer knowledge graph](https://raw.githubusercontent.com/adamjpatterson/ttl-explorer/main/knowledge-graph-overview.png)

The viewer shows each node's RDF name and human-readable label by default. Under **Display settings**, use **Node text** to show only names or only labels. The setting also applies to SVG exports.

Use **Back** and **Forward**, or your browser's navigation buttons, to revisit graph views after selecting nodes or changing view settings.

On a desktop screen, drag the divider beside the details panel to resize it, or focus the divider and use the arrow keys.

## Usage

Use Turtle Explorer to create a viewer for one Turtle file or combine it with files in a module directory.

### Display a simple graph

Create a viewer for `graph.ttl`:

```console
ttl-explorer graph.ttl
```

This writes `graph.html` beside the input file. Open it in a browser to explore the graph. You can also run `python -m ttl_explorer graph.ttl` with a specific Python environment.

To open the graph in your default browser without writing an HTML file, use `--serve`:

```console
ttl-explorer graph.ttl --serve
```

Turtle Explorer serves the viewer from memory on localhost. Keep the command running if you want to refresh or reopen the page, then press Ctrl+C to stop it. An already loaded tab keeps working after the server stops, but refreshing it requires starting the command again. This mode also works with `--module-dir`.

### Display a modular graph

Combine `graph.ttl` with the `.ttl` files directly inside a `modules` directory:

```console
ttl-explorer graph.ttl --module-dir modules
```

The names are your choice: this repository uses `KNOWLEDGE.ttl` and `.knowledge`, but Turtle Explorer does not require them.

The input file is always included. Relative module paths are resolved beside it. The command reads `.ttl` files directly inside the directory, without searching subdirectories. Resources with the same RDF identifier are merged across files; blank nodes stay local to their files. An empty or missing module directory produces an error.

### Command options

The installed `ttl-explorer` command and `python -m ttl_explorer` accept the same arguments.

| Argument                   | Description                                                                                             |
| -------------------------- | ------------------------------------------------------------------------------------------------------- |
| `INPUT.ttl`                | Local Turtle file to explore.                                                                           |
| `--module-dir DIRECTORY`   | Include `.ttl` files directly inside this directory. Relative paths are resolved beside the input file. |
| `-o PATH`, `--output PATH` | Write the viewer to `PATH` instead of `INPUT.html` beside the input.                                    |
| `--open`                   | Open the generated HTML in the default browser.                                                         |
| `--serve`                  | Open an in-memory viewer on localhost until Ctrl+C, without writing HTML.                               |
| `--force`                  | Replace an existing output file.                                                                        |
| `-h`, `--help`             | Show command help.                                                                                      |

## License

`ttl-explorer` is distributed under the terms of the [MIT](https://spdx.org/licenses/MIT.html) license.
