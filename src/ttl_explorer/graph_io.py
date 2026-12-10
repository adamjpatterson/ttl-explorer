"""Load local Turtle files without changing literal spellings or blank-node scope."""

from pathlib import Path

from rdflib import BNode, Graph, Literal, XSD
from rdflib.compare import to_canonical_graph
from rdflib.plugins.parsers.notation3 import (
    RDFSink, SinkParser, decimal_syntax, exponent_syntax, integer_syntax,
)


class LexicalSink(RDFSink):
    """Keep the written form of typed literals."""

    def newLiteral(self, value, datatype, language):
        return Literal(value, datatype=datatype, lang=language, normalize=False)


class LexicalParser(SinkParser):
    """Capture bare numeric tokens before RDFLib converts them to numbers."""

    def nodeOrLiteral(self, argstr, i, res):
        end = self.node(argstr, i, res)
        if end >= 0:
            return end
        start = self.skipSpace(argstr, i)
        if start >= 0:
            # RDFLib otherwise converts bare numbers to Python values and loses forms such as +1.
            for syntax, datatype in ((exponent_syntax, XSD.double),
                                     (decimal_syntax, XSD.decimal),
                                     (integer_syntax, XSD.integer)):
                match = syntax.match(argstr, start)
                if match:
                    res.append(Literal(match.group(), datatype=datatype, normalize=False))
                    return match.end()
        return super().nodeOrLiteral(argstr, i, res)


def canonical_graph(original):
    """Give blank nodes stable identifiers while retaining namespace bindings."""
    graph = Graph()
    for prefix, namespace in original.namespaces():
        graph.bind(prefix, namespace)
    for triple in to_canonical_graph(original):
        graph.add(triple)
    return graph


def load_graph(path):
    """Parse one local Turtle file using its path as the base IRI."""
    path = Path(path).expanduser()
    if not path.is_file():
        raise ValueError('Input is not a local file: {}'.format(path))
    graph = Graph()
    parser = LexicalParser(LexicalSink(graph), baseURI=path.resolve().as_uri(), turtle=True)
    with path.open('rb') as stream:
        parser.loadStream(stream)
    for prefix, namespace in parser._bindings.items():
        graph.bind(prefix, namespace)
    return canonical_graph(graph)


def load_graphs(paths):
    """Union local files, keeping blank nodes local to each document."""
    sources = sorted({Path(path).expanduser().resolve() for path in paths})
    if not sources:
        raise ValueError('At least one graph file is required')
    combined = Graph()
    for index, path in enumerate(sources):
        graph = load_graph(path)
        for prefix, namespace in graph.namespaces():
            combined.bind(prefix, namespace)
        for triple in graph:
            # Canonical blank-node IDs are only stable within one file; tag them before unioning.
            combined.add(tuple(BNode('file{}_{}'.format(index, term))
                               if isinstance(term, BNode) else term for term in triple))
    return canonical_graph(combined)
