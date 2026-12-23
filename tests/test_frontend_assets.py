import re,unittest
from unittest.mock import patch
from test_nexora import app,TestClient,AUTH
import main
class FrontendAssets(unittest.TestCase):
    def test_all_referenced_assets_served(self):
        with TestClient(app) as c:
            for page in ('/','/gallery'):
                html=c.get(page,auth=AUTH)
                self.assertEqual(html.status_code,200)
                paths=re.findall(r'(?:src|href)="(/static/[A-Za-z0-9_.-]+(?:\?[^"]*)?)"',html.text)
                self.assertTrue(paths)
                for path in paths:
                    r=c.get(path,auth=AUTH)
                    self.assertEqual(r.status_code,200,path)
                    self.assertEqual(r.headers['cache-control'],'no-store',path)
                    self.assertTrue(r.content,path)
            r=c.get('/static/browser_images.js?v=4.22',auth=AUTH)
            self.assertEqual(r.status_code,200)
            self.assertIn('AidenBrowserImages',r.text)
            self.assertIn('Local image tool ready',r.text)
            self.assertEqual(c.get('/static/browser_images.js').status_code,401)
            work=c.get('/static/browser_workspace.js?v=4.22',auth=AUTH)
            self.assertEqual(work.status_code,200)
            self.assertIn('AidenBrowserWorkspace',work.text)
            self.assertIn('browserDeviceMemory',c.get('/',auth=AUTH).text)
            self.assertEqual(c.get('/static/unknown.js',auth=AUTH).status_code,404)
            import hashlib
            manifest=c.get('/static/vision-mini-v1.json',auth=AUTH)
            self.assertEqual(manifest.status_code,200)
            for r in manifest.json()['models']:
                path='/static/'+r['weight_file']
                self.assertEqual(c.get(path).status_code,401)
                response=c.get(path,auth=AUTH)
                self.assertEqual(response.status_code,200)
                self.assertEqual(len(response.content),r['bytes'])
                self.assertEqual(hashlib.sha256(response.content).hexdigest(),r['sha256'])
    def test_deployment_validation_blocks_omission(self):
        self.assertTrue(main.validate_frontend_assets())
        with patch.object(main,'STATIC_FILES',main.STATIC_FILES-{'browser_images.js'}):
            with self.assertRaisesRegex(RuntimeError,'browser_images.js'):main.validate_frontend_assets()
