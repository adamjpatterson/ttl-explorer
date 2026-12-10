"""End-to-end checks for the installed module interface and HTML artifact."""

import json
import os
import re
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import urlopen
from unittest.mock import patch

from ttl_explorer.__main__ import main


SAMPLE = '''@prefix ex: <https://example.org/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
ex:alice rdfs:label "Alice" ; ex:knows ex:bob .
ex:bob rdfs:label "Bob" .
'''


class ExplorerTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.source = self.root / 'graph.ttl'
        self.source.write_text(SAMPLE, encoding='utf-8')

    def run_module(self, *args):
        env = os.environ.copy()
        env['PYTHONPATH'] = str(Path(__file__).resolve().parents[1] / 'src')
        return subprocess.run(
            [sys.executable, '-m', 'ttl_explorer', *map(str, args)],
            capture_output=True, text=True, env=env, check=False,
        )

    def test_module_generates_complete_offline_viewer(self):
        result = self.run_module(self.source)
        self.assertEqual(result.returncode, 0, result.stderr)
        output = self.source.with_suffix('.html')
        self.assertEqual(result.stdout.strip(), str(output))
        html = output.read_text(encoding='utf-8')
        self.assertNotIn('Offline explorer', html)
        self.assertNotIn('__GRAPH_DATA__', html)
        payload = json.loads(re.search(
            r'<script id="data" type="application/json">(.*?)</script>', html, re.S,
        ).group(1))
        self.assertEqual(payload['title'], 'graph')
        self.assertEqual(len(payload['edges']), 3)
        self.assertEqual({node['label'] for node in payload['nodes'] if node['kind'] != 'Literal'}, {'Alice', 'Bob'})
        self.assertEqual({node['name'] for node in payload['nodes'] if node['kind'] != 'Literal'}, {'ex:alice', 'ex:bob'})
        self.assertEqual(len(payload['nodes']), 4)

    def test_existing_output_requires_force(self):
        output = self.root / 'custom.html'
        output.write_text('keep', encoding='utf-8')
        result = self.run_module(self.source, '-o', output)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(output.read_text(encoding='utf-8'), 'keep')
        result = self.run_module(self.source, '-o', output, '--force')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Alice', output.read_text(encoding='utf-8'))

    def test_input_cannot_be_overwritten(self):
        original = self.source.read_bytes()
        result = self.run_module(self.source, '-o', self.source, '--force')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.source.read_bytes(), original)

    def test_hard_link_output_cannot_overwrite_input(self):
        output = self.root / 'linked.html'
        os.link(self.source, output)
        original = self.source.read_bytes()
        result = self.run_module(self.source, '-o', output, '--force')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('overwrite an input file', result.stderr)
        self.assertEqual(self.source.read_bytes(), original)

    def test_module_directory_unions_catalog_and_direct_children(self):
        self.source.write_text('<urn:catalog> <urn:subject> <urn:topic> .\n', encoding='utf-8')
        modules = self.root / '.knowledge'
        modules.mkdir()
        (modules / 'a.ttl').write_text(
            '<urn:topic> <urn:related> <urn:other> .\n', encoding='utf-8',
        )
        (modules / 'b.ttl').write_text(
            '@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .\n'
            '<urn:other> <urn:value> "01"^^xsd:integer .\n', encoding='utf-8',
        )
        (modules / 'ignore.txt').write_text('<urn:x> <urn:y> <urn:z> .', encoding='utf-8')
        nested = modules / 'nested'
        nested.mkdir()
        (nested / 'ignore.ttl').write_text('<urn:x> <urn:y> <urn:z> .', encoding='utf-8')
        result = self.run_module(self.source, '--module-dir', '.knowledge')
        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.source.with_suffix('.html').read_text(encoding='utf-8')
        data = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>',
                                    html, re.S).group(1))
        self.assertEqual(len(data['edges']), 3)
        self.assertEqual(data['title'], 'graph')
        self.assertIn('"01"^^<http://www.w3.org/2001/XMLSchema#integer>',
                      {node['term'] for node in data['nodes']})
        self.assertIn('<urn:catalog>', {node['term'] for node in data['nodes']})

    def test_module_directory_keeps_blank_nodes_separate_and_deduplicates_input(self):
        modules = self.root / 'modules'
        modules.mkdir()
        self.source = modules / 'graph.ttl'
        self.source.write_text('<urn:root> <urn:child> _:same .\n', encoding='utf-8')
        (modules / 'other.ttl').write_text(
            '<urn:root> <urn:child> _:same .\n', encoding='utf-8',
        )
        result = self.run_module(self.source, '--module-dir', '.')
        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.source.with_suffix('.html').read_text(encoding='utf-8')
        data = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>',
                                    html, re.S).group(1))
        self.assertEqual(len(data['edges']), 2)
        self.assertEqual(len([node for node in data['nodes'] if node['term'].startswith('_:')]), 2)
        result = self.run_module(self.source, '--module-dir', '.', '--force')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.source.with_suffix('.html').read_text(encoding='utf-8'), html)

    def test_module_union_preserves_numeric_spellings_and_deduplicates_shared_triples(self):
        self.source.write_text('<urn:a> <urn:p> <urn:b> .\n', encoding='utf-8')
        modules = self.root / 'modules'
        modules.mkdir()
        (modules / 'values.ttl').write_text(
            '<urn:a> <urn:p> <urn:b>, 01, +1 .\n', encoding='utf-8',
        )
        result = self.run_module(self.source, '--module-dir', modules)
        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.source.with_suffix('.html').read_text(encoding='utf-8')
        data = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>',
                                    html, re.S).group(1))
        self.assertEqual(len(data['edges']), 3)
        terms = {node['term'] for node in data['nodes']}
        self.assertIn('"01"^^<http://www.w3.org/2001/XMLSchema#integer>', terms)
        self.assertIn('"+1"^^<http://www.w3.org/2001/XMLSchema#integer>', terms)

    def test_module_directory_requires_direct_turtle_files(self):
        modules = self.root / 'modules'
        result = self.run_module(self.source, '--module-dir', modules)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.source.with_suffix('.html').exists())
        modules.mkdir()
        (modules / 'nested').mkdir()
        (modules / 'nested' / 'only.ttl').write_text('<urn:a> <urn:b> <urn:c> .', encoding='utf-8')
        result = self.run_module(self.source, '--module-dir', modules)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('no .ttl files', result.stderr)
        self.assertFalse(self.source.with_suffix('.html').exists())

    def test_module_output_alias_is_protected(self):
        modules = self.root / 'modules'
        modules.mkdir()
        module = modules / 'part.ttl'
        module.write_text('<urn:a> <urn:b> <urn:c> .', encoding='utf-8')
        output = self.root / 'linked.html'
        os.link(module, output)
        original = module.read_bytes()
        result = self.run_module(self.source, '--module-dir', modules,
                                 '-o', output, '--force')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(module.read_bytes(), original)

    def test_invalid_and_empty_graphs_do_not_create_output(self):
        for turtle in ('not valid turtle', ''):
            with self.subTest(turtle=turtle):
                self.source.write_text(turtle, encoding='utf-8')
                result = self.run_module(self.source)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(self.source.with_suffix('.html').exists())

    def test_disconnected_graph_is_exported_without_dropping_components(self):
        self.source.write_text(
            '@prefix ex: <https://example.org/> .\n'
            'ex:a ex:p ex:b .\nex:c ex:p ex:d .\n', encoding='utf-8',
        )
        result = self.run_module(self.source)
        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.source.with_suffix('.html').read_text(encoding='utf-8')
        payload = json.loads(re.search(
            r'<script id="data" type="application/json">(.*?)</script>', html, re.S,
        ).group(1))
        self.assertEqual(len(payload['nodes']), 4)
        self.assertEqual(len(payload['edges']), 2)

    def test_script_like_label_is_embedded_as_data(self):
        self.source.write_text(
            '@prefix ex: <https://example.org/> .\n'
            'ex:a ex:name "</script><script>alert(1)</script>" .\n', encoding='utf-8',
        )
        result = self.run_module(self.source)
        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.source.with_suffix('.html').read_text(encoding='utf-8')
        self.assertNotIn('</script><script>alert(1)', html)
        self.assertIn('\\u003c/script\\u003e', html)

    def test_open_launches_generated_file(self):
        with patch('ttl_explorer.__main__.webbrowser.open') as browser:
            self.assertEqual(main([str(self.source), '--open']), 0)
        browser.assert_called_once_with(self.source.with_suffix('.html').as_uri())

    @unittest.skipIf(os.name == 'nt', 'SIGINT process test requires POSIX')
    def test_serve_opens_in_memory_viewer_and_stops_on_interrupt(self):
        env = os.environ.copy()
        env['PYTHONPATH'] = str(Path(__file__).resolve().parents[1] / 'src')
        browser = self.root / 'capture-browser'
        browser.write_text('#!/bin/sh\nprintf "%s" "$1" > "$CAPTURE_BROWSER_URL"\n',
                           encoding='utf-8')
        browser.chmod(0o755)
        browser_url = self.root / 'browser-url'
        env['BROWSER'] = str(browser)
        env['CAPTURE_BROWSER_URL'] = str(browser_url)
        process = subprocess.Popen(
            [sys.executable, '-m', 'ttl_explorer', str(self.source), '--serve'],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env,
        )
        try:
            ready, _, _ = select.select([process.stdout], [], [], 10)
            self.assertTrue(ready, 'Server did not report its URL')
            line = process.stdout.readline().strip()
            self.assertTrue(line.startswith('Serving http://127.0.0.1:'), line)
            url = line.split(' ')[1]
            deadline = time.monotonic() + 5
            while not browser_url.exists() and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertTrue(browser_url.exists(), 'Default browser was not launched')
            self.assertEqual(browser_url.read_text(encoding='utf-8'), url)
            with urlopen(url, timeout=5) as response:
                html = response.read().decode('utf-8')
                self.assertEqual(response.headers['Content-Type'], 'text/html; charset=utf-8')
            self.assertIn('Alice', html)
            address = urlsplit(url)
            with self.assertRaises(HTTPError) as error:
                urlopen('http://{}/'.format(address.netloc), timeout=5)
            self.assertEqual(error.exception.code, 404)
            self.assertFalse(self.source.with_suffix('.html').exists())
            process.send_signal(signal.SIGINT)
            self.assertEqual(process.wait(timeout=5), 0)
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=5)
            process.stdout.close()
            process.stderr.close()

    def test_serve_rejects_file_output_options(self):
        for option in ('--open', '--force', '--output'):
            with self.subTest(option=option):
                args = [self.source, '--serve', option]
                if option == '--output':
                    args.append(self.root / 'other.html')
                result = self.run_module(*args)
                self.assertEqual(result.returncode, 2)
                self.assertIn('cannot be combined', result.stderr)
                self.assertFalse(self.source.with_suffix('.html').exists())

    def test_unexpected_error_is_not_hidden(self):
        with patch('ttl_explorer.__main__.render', side_effect=RuntimeError('internal bug')):
            with self.assertRaisesRegex(RuntimeError, 'internal bug'):
                main([str(self.source)])

    @unittest.skipUnless(shutil.which('google-chrome') or shutil.which('chromium'), 'Chrome is unavailable')
    def test_file_url_renders_and_selection_works_in_browser(self):
        self.assertEqual(self.run_module(self.source).returncode, 0)
        output = self.source.with_suffix('.html')
        html = output.read_text(encoding='utf-8')
        probe = '''<script>
const searchBox = document.getElementById('search');
const exportX = document.getElementById('export').getBoundingClientRect().x;
const toolGroups = [...document.querySelectorAll('header .tool-group')];
const controlsGrouped = toolGroups.length === 3 &&
  toolGroups[0].contains(document.getElementById('back')) &&
  toolGroups[1].contains(document.getElementById('zoomOut')) &&
  toolGroups[2].contains(document.getElementById('mode')) &&
  toolGroups[2].contains(document.getElementById('export')) &&
  document.getElementById('mode').getAttribute('aria-label') === 'Graph view';
const settings = document.getElementById('settings');
const settingsPlaced = !settings.open && settings.previousElementSibling.id === 'help' &&
  settings.contains(document.getElementById('nodeText')) &&
  !document.querySelector('header #nodeText');
const fontSize = selector => parseFloat(getComputedStyle(document.querySelector(selector)).fontSize);
settings.open = true;
searchBox.value = 'Alice';
searchBox.dispatchEvent(new Event('input'));
const matches = document.getElementById('searchMatches');
const matchesOpened = !matches.hidden && matches.open && matches.querySelector('summary').textContent === 'Search results (1)';
const result = document.querySelector('#results button');
if (result) result.click();
const matchesCollapsed = !matches.open && !matches.hidden;
const resizeHandle = document.getElementById('resizeHandle');
const sidebarBefore = document.getElementById('sidebar').getBoundingClientRect().width;
resizeHandle.dispatchEvent(new KeyboardEvent('keydown', {key:'ArrowLeft',bubbles:true}));
const sidebarResized = document.getElementById('sidebar').getBoundingClientRect().width > sidebarBefore + 10;
const layoutFits = document.documentElement.scrollHeight <= innerHeight + 1 &&
  document.getElementById('sidebar').scrollHeight >= document.getElementById('sidebar').clientHeight;
const largerText = fontSize('#summary') >= 14 && fontSize('#legend') >= 13 &&
  fontSize('aside #status') >= 14 && fontSize('aside details.help summary') >= 15 &&
  fontSize('aside .fact b') >= 13 && fontSize('aside .fact pre') >= 14;
const selectedNode = [...document.querySelectorAll('#viewport .node')].find(
  node => node.querySelector('title').textContent.includes('ex:alice'));
const both = selectedNode && [...selectedNode.querySelectorAll('tspan')].map(t => t.textContent).join('|') === 'ex:alice|Alice';
const nodeText = document.getElementById('nodeText');
nodeText.value = 'name'; nodeText.dispatchEvent(new Event('change'));
const nameOnly = [...document.querySelectorAll('#viewport .node tspan')].some(t => t.textContent === 'ex:alice') &&
  ![...document.querySelectorAll('#viewport .node tspan')].some(t => t.textContent === 'Alice');
nodeText.value = 'label'; nodeText.dispatchEvent(new Event('change'));
const labelOnly = [...document.querySelectorAll('#viewport .node tspan')].some(t => t.textContent === 'Alice') &&
  ![...document.querySelectorAll('#viewport .node tspan')].some(t => t.textContent === 'ex:alice');
const complete = completePositions();
const alice = nodes.find(node => node.name === 'ex:alice');
const aliceLabel = nodes.find(node => node.term === '"Alice"');
const literalDistance = Math.hypot(complete.get(alice.id).x - complete.get(aliceLabel.id).x,
  complete.get(alice.id).y - complete.get(aliceLabel.id).y);
const literalNearOwner = literalDistance >= 20 && literalDistance <= 40;
const zoomNode = document.querySelector('#viewport .node');
const zoomRadius = Number(zoomNode.querySelector('circle').getAttribute('r'));
const priorScale = transform.k;
transform.k = 4; updateTransform();
const zoomPosition = positions.get(Number(zoomNode.getAttribute('data-id')));
const zoomStable = Math.abs(Number(zoomNode.querySelector('circle').getAttribute('r')) * 4 -
  zoomRadius * Math.max(1, priorScale)) < 0.01 &&
  Math.abs(Math.abs(Number(zoomNode.querySelector('text').getAttribute('x')) - zoomPosition.x) - 13 / 4) < 0.01;
const zoomEdge = document.querySelector('#viewport .edge');
const arrowStable = Math.abs(Number(zoomEdge.getAttribute('stroke-width')) * 4 - 1.5) < 0.01;
const svgNode = zoomNode.cloneNode(true);
styleNode(svgNode, 1, 13, true);
const svgGeometryRestored = Math.abs(Number(svgNode.querySelector('circle').getAttribute('r')) -
  zoomRadius * Math.max(1, priorScale)) < 0.01 &&
  Math.abs(Math.abs(Number(svgNode.querySelector('text').getAttribute('x')) - zoomPosition.x) - 13) < 0.01;
transform.k = priorScale; updateTransform();
const passed = window.graphCounts.nodes === 4 && controlsGrouped && settingsPlaced && largerText &&
  matchesOpened && matchesCollapsed && sidebarResized && layoutFits && literalNearOwner && zoomStable && arrowStable && svgGeometryRestored &&
  settings.open && both && nameOnly && labelOnly &&
  document.getElementById('summary').textContent === '4 nodes · 3 relationships' &&
  document.querySelector('aside > #status') !== null &&
  document.getElementById('status').textContent.includes('edges visible') &&
  Math.abs(document.getElementById('export').getBoundingClientRect().x - exportX) < 1 &&
  document.querySelectorAll('#viewport .node').length > 0 &&
  document.querySelector('#details h2').textContent === 'ex:alice' &&
  document.querySelector('#details .selected-label').textContent === 'Alice' &&
  [...document.querySelectorAll('#details .fact')].some(row =>
    row.querySelector('b').textContent.includes('ex:knows') &&
    row.querySelector('.fact-target').textContent === ' · ex:bob' &&
    row.querySelector('button').textContent === 'Bob') &&
  [...document.querySelectorAll('#details .fact')].some(row =>
    row.querySelector('b').textContent.includes('rdfs:label') &&
    !row.querySelector('.fact-target') &&
    !row.querySelector('b').textContent.includes('"Alice"') &&
    row.querySelector('pre').textContent === '"Alice"') &&
  document.querySelector('#arrow').getAttribute('markerWidth') === '5' &&
  document.querySelector('#details .fact-direction').getBoundingClientRect().height > 14 &&
  document.getElementById('mode').value === 'neighbors';
const bob = [...document.querySelectorAll('#viewport .node')].find(
  node => node.querySelector('title').textContent.includes('ex:bob'));
if (bob) bob.dispatchEvent(new MouseEvent('click', {bubbles:true}));
const beforeBack = document.getElementById('details').querySelector('h2').textContent === 'ex:bob' &&
  document.querySelector('#details .selected-label').textContent === 'Bob' &&
  !document.getElementById('back').disabled;
let phase = 0;
window.addEventListener('popstate', () => {
  if (phase === 0) {
    phase = 1;
    const backWorked = document.getElementById('details').querySelector('h2').textContent === 'ex:alice' &&
      document.querySelector('#details .selected-label').textContent === 'Alice' &&
      !document.getElementById('forward').disabled;
    if (!backWorked) { document.body.setAttribute('data-browser-test', 'fail-back'); return; }
    document.getElementById('forward').click();
  } else {
    const forwardWorked = document.getElementById('details').querySelector('h2').textContent === 'ex:bob' &&
      document.querySelector('#details .selected-label').textContent === 'Bob';
    document.body.setAttribute('data-browser-test', passed && beforeBack && forwardWorked ? 'pass' : 'fail-forward');
  }
});
history.back();
</script>'''
        probe = probe.replace('<script>', '<script>try {').replace(
            '</script>', "} catch(error) { document.body.setAttribute('data-browser-test', 'error:' + error.message); }</script>")
        output.write_text(html.replace('</body>', probe + '</body>'), encoding='utf-8')
        chrome = shutil.which('google-chrome') or shutil.which('chromium')
        result = subprocess.run(
            [chrome, '--headless', '--no-sandbox', '--disable-gpu',
             '--disable-dev-shm-usage', '--disable-background-networking',
             '--window-size=1280,800',
             '--user-data-dir=' + str(self.root / 'chrome-profile'),
             '--virtual-time-budget=1000', '--dump-dom', output.as_uri()],
            capture_output=True, text=True, timeout=30, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        self.assertIn('pass', re.findall(r'data-browser-test="([^"]+)"', result.stdout),
                      result.stderr[-1000:] + result.stdout[-500:])


if __name__ == '__main__':
    unittest.main()
