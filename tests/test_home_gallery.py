import io,unittest
from PIL import Image
from test_nexora import TestClient,app,AUTH,HEAD
from nexora import gallery,config
class HomeGallery(unittest.TestCase):
    def png(self):
        b=io.BytesIO();Image.new("RGB",(16,20),"green").save(b,format="PNG");return b.getvalue()
    def test_private_upload_gallery(self):
        with TestClient(app) as c:
            self.assertEqual(c.get("/gallery").status_code,401)
            self.assertEqual(c.get("/api/gallery").status_code,401)
            self.assertEqual(c.post("/api/gallery/upload",auth=AUTH,content=self.png()).status_code,403)
            r=c.post("/api/gallery/upload?name=tree.png",auth=AUTH,headers=HEAD,content=self.png())
            self.assertEqual(r.status_code,200,r.text)
            item=r.json()
            self.assertEqual(item["model"],"upload")
            self.assertEqual(c.get(item["url"]).status_code,401)
            self.assertEqual(c.get(item["url"],auth=AUTH).status_code,200)
            self.assertTrue(any(x["id"]==item["id"] for x in c.get("/api/gallery",auth=AUTH).json()["items"]))
            self.assertEqual(c.get("/api/gallery?offset=-1",auth=AUTH).status_code,400)
            self.assertIn("host",c.get("/api/status",auth=AUTH).json())
            (config.IMAGES/(item["id"]+".png")).unlink()
            (config.IMAGES/(item["id"]+".json")).unlink()
    def test_bad_upload(self):
        with TestClient(app) as c:
            self.assertEqual(c.post("/api/gallery/upload",auth=AUTH,headers=HEAD,content=b"<svg>bad</svg>").status_code,400)
    def test_navigation(self):
        html=(config.ROOT/"static/index.html").read_text()
        header=html.split("</header>",1)[0]
        for tab in ("weatherTab","studioTab","simTab"):
            self.assertNotIn('id="'+tab+'"',header)
            self.assertIn('id="'+tab+'"',html)
        self.assertIn('id="labNav"',html)
