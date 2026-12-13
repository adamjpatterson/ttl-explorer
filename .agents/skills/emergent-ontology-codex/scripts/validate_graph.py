#!/usr/bin/env python3
"""Validate a local, single-graph Turtle knowledge graph without fetching sources."""
import argparse
import json
import sys

from rdflib import Literal, OWL, URIRef

from graph_io import load_graph, ordered_terms, resource_components


def validate(graph, namespaces=()):
    components = resource_components(graph)
    errors, warnings = [], []
    if not len(graph):
        errors.append('Graph is empty')
    elif len(components) != 1:
        errors.append(f'Expected one resource component; found {len(components)}')
    subjects = set(graph.subjects())
    iris = {term for triple in graph for term in triple if isinstance(term, URIRef)}
    iris.update(term.datatype for term in graph.objects() if isinstance(term, Literal) and term.datatype)
    undefined = sorted(str(term) for term in iris
                       if any(str(term).startswith(ns) for ns in namespaces) and term not in subjects)
    if undefined:
        errors.append(f'{len(undefined)} local terms have no subject definition')
    imports = sorted(str(term) for term in graph.objects(None, OWL.imports))
    if imports:
        warnings.append('External owl:imports references exist; imports were not fetched')
    terms = ordered_terms(graph)
    return {
        'valid': not errors,
        'triples': len(graph),
        'nodes': len(terms),
        'literal_nodes': sum(isinstance(term, Literal) for term in terms),
        'resource_components': len(components),
        'component_sizes': [len(group) for group in components],
        'undefined_local_terms': undefined,
        'imports': imports,
        'errors': errors,
        'warnings': warnings,
        'limits': 'Structural validation only; no factual, coverage, execution, or OWL-consistency certification.',
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', help='Local Turtle file, regardless of extension')
    parser.add_argument('--namespace', action='append', default=[], help='Local namespace to check; repeatable')
    args = parser.parse_args(argv)
    try:
        report = validate(load_graph(args.input), args.namespace)
    except Exception as exc:
        report = {'valid': False, 'errors': [str(exc)]}
    print(json.dumps(report, indent=2))
    return 0 if report['valid'] else 1


if __name__ == '__main__':
    sys.exit(main())
