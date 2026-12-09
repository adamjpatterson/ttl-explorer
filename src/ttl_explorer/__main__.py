"""Generate a self-contained HTML explorer from a local Turtle file."""

import argparse
import hashlib
import json
import math
import sys
import webbrowser
from collections import Counter
from importlib import resources
from pathlib import Path

from rdflib import Graph, Literal, RDF, RDFS


PALETTE = ('#2563eb', '#b56916', '#7c3aed', '#b91c1c', '#0f766e', '#475569')


def graph_data(graph, title):
    terms = sorted({term for s, _, o in graph for term in (s, o)}, key=lambda t: t.n3())
    ids = {term: index for index, term in enumerate(terms)}
    nodes = []
    for term in terms:
        types = sorted(graph.objects(term, RDF.type), key=str)
        literal = isinstance(term, Literal)
        kind = 'Literal' if literal else graph.namespace_manager.normalizeUri(types[0]) if types else 'Resource'
        group = str(types[0]) if types and not literal else kind
        color = '#a3a3a3' if literal else PALETTE[int.from_bytes(hashlib.sha256(group.encode()).digest()[:4], 'big') % len(PALETTE)]
        labels = sorted(str(label) for label in graph.objects(term, RDFS.label))
        label = term.n3() if literal else labels[0] if labels else term.n3(graph.namespace_manager)
        name = 'Literal' if literal else term.n3(graph.namespace_manager)
        nodes.append(dict(id=ids[term], name=name, label=label, term=term.n3(),
                          kind=kind, group=group, color=color))
    groups = sorted({node['group'] for node in nodes})
    populations = Counter(node['group'] for node in nodes)
    radius = max(1000, len(groups) * 55, 64 * math.sqrt(max(populations.values(), default=1)))
    counts = Counter()
    for node in nodes:
        group = node['group']
        angle = groups.index(group) * 2 * math.pi / max(len(groups), 1)
        index = counts[group]
        counts[group] += 1
        spread = 32 * math.sqrt(index)
        phase = index * 2.399963229728653
        node['x'] = round(radius * math.cos(angle) + spread * math.cos(phase), 2)
        node['y'] = round(radius * math.sin(angle) + spread * math.sin(phase), 2)
    triples = sorted(graph, key=lambda triple: tuple(term.n3() for term in triple))
    edges = []
    for subject, predicate, obj in triples:
        name = str(predicate).rsplit('#', 1)[-1].rsplit('/', 1)[-1].rsplit(':', 1)[-1]
        edges.append([ids[subject], ids[obj], predicate.n3(graph.namespace_manager), name, str(predicate)])
    return {'title': title, 'nodes': nodes, 'edges': edges}


def render(graph, title):
    payload = json.dumps(graph_data(graph, title), ensure_ascii=True, separators=(',', ':'))
    payload = payload.replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    template = resources.read_text('ttl_explorer', 'viewer.html', encoding='utf-8')
    return template.replace('__GRAPH_DATA__', payload)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='Local Turtle (.ttl) file')
    parser.add_argument('-o', '--output', type=Path, help='HTML output path (default: INPUT.html)')
    parser.add_argument('--open', action='store_true', help='Open the generated file in the default browser')
    parser.add_argument('--force', action='store_true', help='Replace an existing HTML output')
    args = parser.parse_args(argv)
    source = args.input.expanduser()
    output = (args.output or source.with_suffix('.html')).expanduser()
    try:
        if not source.is_file():
            raise ValueError('Input is not a local file: {}'.format(source))
        if source.resolve() == output.resolve() or (output.exists() and output.samefile(source)):
            raise ValueError('Output would overwrite the input file')
        graph = Graph()
        graph.parse(source.resolve().as_uri(), format='turtle')
        if not graph:
            raise ValueError('Graph is empty')
        html = render(graph, source.stem)
        with output.open('w' if args.force else 'x', encoding='utf-8') as stream:
            stream.write(html)
    except (OSError, ValueError, SyntaxError) as exc:
        print('ttl-explorer: {}'.format(exc), file=sys.stderr)
        return 1
    print(output.resolve())
    if args.open:
        webbrowser.open(output.resolve().as_uri())
    return 0


if __name__ == '__main__':
    sys.exit(main())
