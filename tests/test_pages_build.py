import re,tempfile,unittest
from pathlib import Path
from tools.build_pages import build,ROOT
class PagesBuild(unittest.TestCase):
    def test_static_bundle(self):
        with tempfile.TemporaryDirectory() as t:
            out=build(Path(t)/'out')
            html=(out/'index.html').read_text()
            self.assertIn('data-aiden-standalone="true"',html)
            self.assertIn('http-equiv="Content-Security-Policy"',html)
            self.assertNotIn('__SITE_HASH__',html)
            self.assertTrue((out/'.nojekyll').is_file())
            for name in re.findall(r'(?:href|src)="\./([A-Za-z0-9_.-]+)(?:\?[^"]*)?"',html):
                self.assertTrue((out/name).is_file(),name)
            for name in ('browser_images.js','browser_workspace.js','browser_code.js','browser_chat.js','browser_engine_worker.js','vision-mini.js','vision-mini-v1.json',*(f'vision-mini-{x}-v1.i16' for x in ('tree','forest','mountains','sunset'))):
                self.assertEqual((out/name).read_bytes(),(ROOT/'static'/name).read_bytes())
            self.assertNotIn('openrouter.ai',(out/'page.js').read_text())
            self.assertNotIn('cloudflare.com',(out/'page.js').read_text())
            with self.assertRaises(ValueError):build(out)
