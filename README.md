# ttl-explorer

[![PyPI - Version](https://img.shields.io/pypi/v/ttl-explorer.svg)](https://pypi.org/project/ttl-explorer)
[![PyPI - Python Version](https://img.shields.io/pypi/pyversions/ttl-explorer.svg)](https://pypi.org/project/ttl-explorer)

-----

## Table of Contents

- [Installation](#installation)
- [Explore a graph](#explore-a-graph)
- [License](#license)

## Installation

```console
pip install ttl-explorer
```

## Explore a graph

![Overview of the ttl-explorer knowledge graph](knowledge-graph-view.svg)

```console
python -m ttl_explorer graph.ttl
```

This writes `graph.html` beside the input. Open that file in a browser to explore the graph offline. Use `--open` to launch your default browser after generating it, `-o path/to/view.html` to choose the output, or `--force` to replace an existing output. The installed `ttl-explorer` command accepts the same options.

To combine a file with Turtle modules in a directory:

```console
ttl-explorer KNOWLEDGE.ttl --module-dir .knowledge
```

The file and every `.ttl` file directly inside `.knowledge` are combined into one viewer. A relative module directory is resolved beside the input file; nested directories are not searched. The input file is included even when it is itself inside the module directory. Shared RDF identifiers become one node, while blank nodes remain separate between files. The written forms of typed literals are preserved. An empty or missing module directory is an error.

The viewer shows each node's RDF name and human-readable label by default. Open **Display settings** in the right column and use **Node text** to show only names or only labels. The selected setting also applies to SVG exports.

Use **Back** and **Forward**, or your browser's navigation buttons, to revisit graph views after selecting nodes or changing view settings.

Search results collapse after selecting a node and can be reopened. On a desktop screen, drag the divider beside the details panel to resize it, or focus the divider and use the arrow keys.

Python module names use underscores, so the module invocation is `python -m ttl_explorer`.

## License

`ttl-explorer` is distributed under the terms of the [MIT](https://spdx.org/licenses/MIT.html) license.
