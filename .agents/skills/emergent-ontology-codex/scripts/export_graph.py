#!/usr/bin/env python3
"""Generate an offline HTML view with ttl-explorer."""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='Local Turtle graph or catalog')
    parser.add_argument('--module-dir', type=Path,
                        help='Include direct-child .ttl files alongside the input graph')
    parser.add_argument('--output-dir', type=Path, default=Path('visualizations'))
    parser.add_argument('--stem', help='Output filename stem')
    parser.add_argument('--force', action='store_true', help='Replace existing HTML output')
    args = parser.parse_args(argv)
    args.output_dir = args.output_dir.expanduser()
    stem = args.stem or re.sub(r'[^A-Za-z0-9._-]+', '-', args.input.stem).strip('.-') or 'knowledge-graph'
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*', stem):
        parser.error('stem must be a filename without directory separators')
    output = args.output_dir / (stem + '.html')
    if args.output_dir.exists() and not args.output_dir.is_dir():
        parser.error('output directory is not a directory: {}'.format(args.output_dir))
    options = [str(args.input), '-o', str(output)]
    if args.module_dir is not None:
        options.extend(['--module-dir', str(args.module_dir)])
    if args.force:
        options.append('--force')
    created = not args.output_dir.exists()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    result = subprocess.run([sys.executable, '-m', 'ttl_explorer', *options],
                            capture_output=True, text=True)
    if result.returncode and created:
        args.output_dir.rmdir()
    if result.stderr:
        print(result.stderr, file=sys.stderr, end='')
    if result.returncode == 0:
        print(json.dumps({'outputs': [str(output.resolve())]}))
    return result.returncode


if __name__ == '__main__':
    sys.exit(main())
