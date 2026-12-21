"""Generate a self-contained HTML explorer from a local Turtle file."""

import argparse
import hashlib
import json
import math
import secrets
import sys
import webbrowser
from collections import Counter
from http.server import BaseHTTPRequestHandler, HTTPServer
from importlib import resources
from pathlib import Path

from rdflib import Literal, RDF, RDFS

from .graph_io import load_graphs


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
        categories = [dict(id=str(value), label=graph.namespace_manager.normalizeUri(value),
                           color=PALETTE[int.from_bytes(hashlib.sha256(str(value).encode()).digest()[:4], 'big') % len(PALETTE)])
                      for value in types] if types and not literal else [dict(
                          id='@literal' if literal else '@resource', label=kind, color=color)]
        labels = sorted(str(label) for label in graph.objects(term, RDFS.label))
        label = term.n3() if literal else labels[0] if labels else term.n3(graph.namespace_manager)
        name = 'Literal' if literal else term.n3(graph.namespace_manager)
        nodes.append(dict(id=ids[term], name=name, label=label, term=term.n3(),
                          kind=kind, group=group, color=color, types=categories))
    groups = sorted({node['group'] for node in nodes})
    populations = Counter(node['group'] for node in nodes)
    # These deterministic type clusters seed the overview; they do not encode RDF distance.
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


def serve_html(html):
    """Keep one rendered graph in memory and serve it only on loopback."""
    content = html.encode('utf-8')
    path = '/' + secrets.token_urlsafe(24)

    class ViewerHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != path:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(content)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.end_headers()
            self.wfile.write(content)

        def log_message(self, format, *args):
            pass

    with HTTPServer(('127.0.0.1', 0), ViewerHandler) as server:
        url = 'http://127.0.0.1:{}{}'.format(server.server_port, path)
        print('Serving {} (Ctrl+C to stop)'.format(url), flush=True)
        webbrowser.open(url)
        try:
            # Stay available for reloads; the loaded page itself runs independently.
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='Local Turtle (.ttl) file')
    parser.add_argument('--module-dir', type=Path,
                        help='Also include .ttl files directly inside this directory (relative to INPUT)')
    parser.add_argument('-o', '--output', type=Path, help='HTML output path (default: INPUT.html)')
    parser.add_argument('--open', action='store_true', help='Open the generated file in the default browser')
    parser.add_argument('--force', action='store_true', help='Replace an existing HTML output')
    parser.add_argument('--serve', action='store_true',
                        help='Open an in-memory viewer on localhost until Ctrl+C; do not write HTML')
    args = parser.parse_args(argv)
    if args.serve and (args.output is not None or args.force or args.open):
        parser.error('--serve cannot be combined with --output, --force, or --open')
    source = args.input.expanduser()
    output = None if args.serve else (args.output or source.with_suffix('.html')).expanduser()
    try:
        if not source.is_file():
            raise ValueError('Input is not a local file: {}'.format(source))
        sources = [source]
        if args.module_dir is not None:
            module_dir = args.module_dir.expanduser()
            if not module_dir.is_absolute():
                module_dir = source.resolve().parent / module_dir
            if not module_dir.is_dir():
                raise ValueError('Module directory does not exist: {}'.format(module_dir))
            modules = sorted((path for path in module_dir.iterdir()
                              if path.is_file() and path.suffix.lower() == '.ttl'),
                             key=lambda path: path.name)
            if not modules:
                raise ValueError('Module directory contains no .ttl files: {}'.format(module_dir))
            sources.extend(modules)
        if output is not None:
            for input_path in sources:
                if input_path.resolve() == output.resolve() or (
                        output.exists() and output.samefile(input_path)):
                    raise ValueError('Output would overwrite an input file: {}'.format(input_path))
        graph = load_graphs(sources)
        if not graph:
            raise ValueError('Graph is empty')
        html = render(graph, source.stem)
        if output is None:
            return serve_html(html)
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
