"""Opt-in checks of generated offline HTML in a real browser."""
import os
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

from rdflib import Graph
from ttl_explorer.__main__ import render
from tests.test_filters import FIXTURE


@unittest.skipUnless(os.environ.get('TTL_EXPLORER_BROWSER_TESTS') == '1',
                     'Set TTL_EXPLORER_BROWSER_TESTS=1 to run optional browser tests')
class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as error:
            raise RuntimeError('Install .[browser-tests] and run python -m playwright install chromium') from error
        cls.driver = sync_playwright().start()
        cls.addClassCleanup(cls.driver.stop)
        options = {'headless': True}
        executable = os.environ.get('TTL_EXPLORER_BROWSER_EXECUTABLE')
        if executable:
            options['executable_path'] = executable
        cls.browser = cls.driver.chromium.launch(**options)
        cls.addClassCleanup(cls.browser.close)
        cls.temporary = tempfile.TemporaryDirectory(prefix='ttl-browser-')
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.directory = Path(cls.temporary.name)
        large = FIXTURE + '\n' + '\n'.join(
            '<urn:header:node%d> a <urn:header:Category%d> .' % (index, index)
            for index in range(80))
        for name, text in (('short', FIXTURE), ('large', large)):
            path = cls.directory / (name + '.html')
            path.write_text(render(Graph().parse(data=text, format='turtle'),
                                   'Semantic knowledge graph'), encoding='utf-8')

    def setUp(self):
        self.context = self.browser.new_context(viewport={'width': 1260, 'height': 900},
                                                offline=True, accept_downloads=True)
        self.addCleanup(self.context.close)
        self.page = self.context.new_page()
        self.page.set_default_timeout(5000)
        self.errors = []
        self.remote_requests = []
        self.page.on('pageerror', lambda error: self.errors.append(str(error)))
        self.page.on('request', lambda request: self.remote_requests.append(request.url)
                     if request.url.startswith(('http:', 'https:')) else None)
        self.open_view()

    def tearDown(self):
        self.assertEqual(self.errors, [], 'Viewer JavaScript errors')
        self.assertEqual(self.remote_requests, [], 'Offline viewer attempted network access')

    def open_view(self, name='short'):
        self.page.goto((self.directory / (name + '.html')).as_uri())
        self.page.wait_for_selector('#viewport .node')

    def toggle(self, identifier):
        self.page.locator('#legend button[data-type="%s"]' % identifier).click()

    def node_id(self, term):
        return self.page.evaluate('''term => JSON.parse(document.getElementById('data').textContent)
            .nodes.find(node => node.term === term).id''', term)

    def visible(self, term):
        return self.page.locator('#viewport .node[data-id="%s"]' % self.node_id(term))

    def test_filter_and_view_state_survive_navigation_and_reload(self):
        from playwright.sync_api import expect
        a = self.page.locator('#legend button[data-type="urn:test:A"]')
        b = self.page.locator('#legend button[data-type="urn:test:B"]')
        # Native keyboard activation also exercises the legend's button semantics.
        a.focus()
        a.press('Enter')
        expect(a).to_have_attribute('aria-pressed', 'false')
        expect(self.visible('<urn:test:a>')).to_have_count(1)  # Its B type remains enabled.
        self.page.locator('#mode').select_option('resources')
        b.click()
        expect(self.visible('<urn:test:a>')).to_have_count(0)
        self.page.locator('#back').click()
        expect(b).to_have_attribute('aria-pressed', 'true')
        expect(self.visible('<urn:test:a>')).to_have_count(1)
        self.page.locator('#back').click()
        expect(self.page.locator('#mode')).to_have_value('overview')
        self.page.go_forward()
        expect(self.page.locator('#mode')).to_have_value('resources')
        self.page.go_forward()
        expect(b).to_have_attribute('aria-pressed', 'false')
        self.page.reload()
        expect(self.page.locator('#mode')).to_have_value('resources')
        expect(a).to_have_attribute('aria-pressed', 'false')
        expect(b).to_have_attribute('aria-pressed', 'false')
        expect(self.visible('<urn:test:a>')).to_have_count(0)

    def test_all_types_hidden_and_show_all_restore_complete_graph(self):
        from playwright.sync_api import expect
        self.page.locator('#mode').select_option('all')
        counts = self.page.evaluate("JSON.parse(document.getElementById('data').textContent)")
        for button in self.page.locator('#legend button[data-type]').all():
            button.click()
        expect(self.page.locator('#viewport .node')).to_have_count(0)
        expect(self.page.locator('#viewport .edge')).to_have_count(0)
        expect(self.page.locator('#empty-view')).to_be_visible()
        expect(self.page.locator('#export')).to_be_disabled()
        self.page.locator('#show-all-types').click()
        expect(self.page.locator('#viewport .node')).to_have_count(len(counts['nodes']))
        expect(self.page.locator('#viewport .edge')).to_have_count(len(counts['edges']))
        expect(self.page.locator('#empty-view')).to_be_hidden()
        expect(self.page.locator('#export')).to_be_enabled()

    def test_svg_download_matches_filtered_nodes_and_edges(self):
        self.page.locator('#mode').select_option('all')
        self.toggle('http://www.w3.org/1999/02/22-rdf-syntax-ns#Property')
        self.assertEqual(self.visible('<urn:test:p>').count(), 0)
        identifiers = self.page.locator('#viewport .node').evaluate_all(
            "nodes => nodes.map(node => node.getAttribute('data-id')).sort()")
        expected_edges = self.page.locator('#viewport .edge').evaluate_all('''edges => edges.map(edge => ({
            tag: edge.localName,
            geometry: ['x1','y1','x2','y2','d'].map(key => edge.getAttribute(key)),
            title: edge.querySelector('title').textContent
        }))''')
        with self.page.expect_download() as download:
            self.page.locator('#export').click()
        path = self.directory / 'filtered.svg'
        download.value.save_as(str(path))
        document = ElementTree.parse(path).getroot()
        self.assertEqual(document.tag, '{http://www.w3.org/2000/svg}svg')
        exported_nodes, exported_edges = [], []
        for element in document.iter():
            classes = element.get('class', '').split()
            if 'node' in classes:
                exported_nodes.append(element.get('data-id'))
            if 'edge' in classes:
                exported_edges.append({
                    'tag': element.tag.rsplit('}', 1)[-1],
                    'geometry': [element.get(key) for key in ('x1','y1','x2','y2','d')],
                    'title': element.find('{http://www.w3.org/2000/svg}title').text,
                })
        self.assertEqual(sorted(exported_nodes), identifiers)
        self.assertEqual(exported_edges, expected_edges)
        self.assertNotIn(str(self.node_id('<urn:test:p>')), exported_nodes)
        self.assertTrue(any(edge['title'] == 'ex:p' for edge in exported_edges),
                        'Hiding property nodes must not remove predicates between visible resources')

    def test_large_legend_keeps_toolbar_position_at_wide_and_narrow_widths(self):
        positions = {}
        for name in ('short', 'large'):
            for width in (1260, 900, 500, 360):
                with self.subTest(graph=name, width=width):
                    self.page.set_viewport_size({'width': width, 'height': 900})
                    self.open_view(name)
                    bounds = self.page.evaluate('''() => {
                        const tools = document.querySelector('.tools').getBoundingClientRect();
                        const title = document.querySelector('.graph-title').getBoundingClientRect();
                        const legend = document.getElementById('legend').getBoundingClientRect();
                        return {top:tools.top, bottom:tools.bottom, titleTop:title.top,
                                legendTop:legend.top, legendWidth:legend.width, legendHeight:legend.height,
                                overflow:document.documentElement.scrollWidth > innerWidth};
                    }''')
                    self.assertLessEqual(bounds['bottom'], bounds['legendTop'])
                    self.assertGreaterEqual(bounds['legendWidth'], width - 50)
                    self.assertLessEqual(bounds['legendHeight'], 120)
                    self.assertFalse(bounds['overflow'])
                    if width == 1260:
                        self.assertEqual(bounds['top'], bounds['titleTop'])
                    if name == 'short':
                        positions[width] = bounds['top']
                    else:
                        self.assertEqual(bounds['top'], positions[width])

    def test_hidden_viewer_defers_fit_and_preserves_pan_zoom(self):
        wrapper = self.directory / 'hidden.html'
        wrapper.write_text('<iframe src="short.html" style="display:none;width:1000px;height:800px"></iframe>',
                           encoding='utf-8')
        self.page.goto(wrapper.as_uri())
        frame = self.page.frames[1]
        frame.wait_for_selector('#viewport .node', state='attached')
        self.assertTrue(frame.evaluate('pendingFit'))
        self.assertEqual(frame.evaluate('transform'), {'x': 0, 'y': 0, 'k': 1})
        self.page.locator('iframe').evaluate("node => node.style.display='block'")
        frame.wait_for_function('!pendingFit && lastViewportSize.width > 0')
        frame.locator('#zoomIn').click()
        canvas = frame.locator('#graph').bounding_box()
        x, y = canvas['x'] + canvas['width']/2, canvas['y'] + canvas['height']/2
        self.page.mouse.move(x, y)
        self.page.mouse.down()
        self.page.mouse.move(x+60, y+40)
        self.page.mouse.up()
        before = frame.evaluate('({...transform})')
        for _ in range(3):
            self.page.locator('iframe').evaluate("node => node.style.display='none'")
            frame.wait_for_function("document.getElementById('graph').getBoundingClientRect().width===0")
            self.page.locator('iframe').evaluate("node => node.style.display='block'")
            frame.wait_for_function("document.getElementById('graph').getBoundingClientRect().width>0")
            self.assertEqual(frame.evaluate('transform'), before)
        old_size = frame.evaluate('({...lastViewportSize})')
        self.page.locator('iframe').evaluate("node => {node.style.display='none';node.style.width='1200px'}")
        self.page.locator('iframe').evaluate("node => node.style.display='block'")
        frame.wait_for_function('lastViewportSize.width > '+str(old_size['width']))
        after = frame.evaluate('({...transform})')
        new_size = frame.evaluate('({...lastViewportSize})')
        self.assertEqual(after['k'], before['k'])
        for axis, size in [('x', 'width'), ('y', 'height')]:
            self.assertAlmostEqual((old_size[size]/2-before[axis])/before['k'],
                                   (new_size[size]/2-after[axis])/after['k'])
