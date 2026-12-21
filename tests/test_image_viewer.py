import io, unittest
from PIL import Image
from test_nexora import app, TestClient, AUTH, HEAD
from nexora import config

class ViewerTests(unittest.TestCase):
    def test_authenticated_original_png_download(self):
        b=io.BytesIO()
        Image.new('RGB',(100,60),'#357a82').save(b,'PNG')
        with TestClient(app) as c:
            x=c.post('/api/gallery/upload?name=viewer-test.png',auth=AUTH,headers=HEAD,content=b.getvalue()).json()
            path=x['url']
            try:
                plain=c.get(path,auth=AUTH)
                dl=c.get(path+'?download=1',auth=AUTH)
                self.assertEqual(plain.status_code,200)
                self.assertEqual(dl.status_code,200)
                self.assertEqual(plain.content,dl.content)
                self.assertEqual(dl.headers['content-type'],'image/png')
                self.assertIn('attachment',dl.headers['content-disposition'])
                self.assertIn('Aiden-'+x['id']+'.png',dl.headers['content-disposition'])
                self.assertNotIn('content-disposition',plain.headers)
                self.assertEqual(c.get(path+'?download=1').status_code,401)
            finally:
                for ext in ('.png','.json'):
                    (config.IMAGES/(x['id']+ext)).unlink(missing_ok=True)
    def test_viewer_routes_and_load_order(self):
        with TestClient(app) as c:
            for page,script in [('/','app.js'),('/gallery','gallery.js')]:
                html=c.get(page,auth=AUTH).text
                self.assertLess(html.index('/static/image_viewer.js'),html.index('/static/'+script))
            self.assertEqual(c.get('/static/image_viewer.js',auth=AUTH).status_code,200)
            self.assertEqual(c.get('/static/image_viewer.js').status_code,401)
