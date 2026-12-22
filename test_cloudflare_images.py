import os,io,base64,json,unittest,asyncio,time
from unittest.mock import patch
from PIL import Image
import httpx
from test_nexora import app,TestClient,AUTH,HEAD
from nexora import config,cloud_image,store,image_intent
class CloudflareImages(unittest.TestCase):
    def setUp(self):
        store.init();store.set_setting("image_offline",False)
        self.env=patch.dict(os.environ,{"NEXORA_IMAGE_PROVIDER":"cloudflare","NEXORA_IMAGE_MODEL":cloud_image.CF_MODEL,"CLOUDFLARE_ACCOUNT_ID":"a"*32,"CLOUDFLARE_API_TOKEN":"mock-only"})
        self.env.start();self.addCleanup(self.env.stop)
        b=io.BytesIO();Image.new("RGB",(24,24),"green").save(b,format="PNG")
        self.encoded=base64.b64encode(b.getvalue()).decode()
    def test_request_and_inline_job(self):
        calls=[]
        def handler(req):
            calls.append(req);self.assertEqual(req.headers["Authorization"],"Bearer mock-only");self.assertEqual(json.loads(req.content),{"prompt":"a tree","steps":4})
            self.assertTrue(str(req.url).startswith("https://api.cloudflare.com/client/v4/accounts/"+("a"*32)+"/ai/run/"))
            return httpx.Response(200,json={"success":True,"result":{"image":self.encoded}})
        real=httpx.AsyncClient
        with TestClient(app) as c,patch.object(config,"IMAGE_ENABLED",False),patch.object(cloud_image.httpx,"AsyncClient",side_effect=lambda **kw:real(transport=httpx.MockTransport(handler),**kw)):
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"can you generate an image of a tree"}).json()
            self.assertEqual(r["image_backend"]["provider"],"cloudflare");self.assertNotIn("mock-only",str(r))
            self.assertEqual(c.post("/api/image",auth=AUTH,headers=HEAD,json={"question":"a tree"}).status_code,400)
            self.assertFalse(calls)
            job=c.post("/api/image",auth=AUTH,headers=HEAD,json={"question":"a tree","confirm_cloud":True}).json()
            for i in range(100):
                j=c.get("/api/studio/job/"+job["id"],auth=AUTH).json()
                if j["status"]!="running":break
                time.sleep(.02)
            self.assertEqual(j["status"],"done",j)
            self.assertEqual(j["result"]["provider"],"cloudflare")
            self.assertEqual(c.get(j["result"]["url"],auth=AUTH).status_code,200)
            self.assertEqual(len(calls),1)
    def test_limits_no_fallback(self):
        real=httpx.AsyncClient
        with patch.object(cloud_image.httpx,"AsyncClient",side_effect=lambda **kw:real(transport=httpx.MockTransport(lambda req:httpx.Response(429)),**kw)):
            with self.assertRaisesRegex(RuntimeError,"allowance or rate limit"):asyncio.run(cloud_image.request("tree"))
    def test_invalid_credentials_or_model(self):
        for change in ({"CLOUDFLARE_ACCOUNT_ID":"../bad"},{"CLOUDFLARE_API_TOKEN":""},{"NEXORA_IMAGE_MODEL":"other/model"}):
            with patch.dict(os.environ,change):self.assertFalse(cloud_image.available())
