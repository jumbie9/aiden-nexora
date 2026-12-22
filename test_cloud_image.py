import base64,io,time,unittest,os
from unittest.mock import patch,AsyncMock
from PIL import Image
from test_nexora import TestClient, app, AUTH, HEAD
from nexora import cloud_image,config,store
from nexora import image_studio
class CloudImages(unittest.TestCase):
    def setUp(self):
        store.init()
        store.set_setting("image_offline",False)
        env=patch.dict(os.environ,{"NEXORA_IMAGE_PROVIDER":"openrouter","NEXORA_IMAGE_MODEL":"example/image-model","OPENROUTER_API_KEY":"test-key"})
        env.start();self.addCleanup(env.stop)
    def payload(self):
        b=io.BytesIO();Image.new("RGB",(32,32),"green").save(b,format="PNG")
        return {"data":[{"b64_json":base64.b64encode(b.getvalue()).decode()}]}
    def test_cloud_chat_and_gallery(self):
        with TestClient(app) as c,patch.object(config,"IMAGE_ENABLED",False),patch.object(cloud_image,"request",new=AsyncMock(return_value=self.payload())) as req:
            r=c.post("/api/image",auth=AUTH,headers=HEAD,json={"question":"a green tree","confirm_cloud":True})
            self.assertEqual(r.status_code,200,r.text)
            for _ in range(100):
                j=c.get("/api/studio/job/"+r.json()["id"],auth=AUTH).json()
                if j["status"]!="running":break
                time.sleep(.02)
            self.assertEqual(j["status"],"done",j)
            self.assertEqual(j["result"]["provider"],"openrouter")
            self.assertEqual(c.get(j["result"]["url"],auth=AUTH).status_code,200)
            req.assert_awaited_once_with("a green tree")
    def test_consent(self):
        with TestClient(app) as c,patch.object(config,"IMAGE_ENABLED",False),patch.object(cloud_image,"request",new=AsyncMock()) as req:
            for route in ("/api/image","/api/studio/cloud"):
                r=c.post(route,auth=AUTH,headers=HEAD,json={"question":"tree"})
                self.assertEqual(r.status_code,400)
            req.assert_not_called()
    def test_offline(self):
        store.set_setting("image_offline",True)
        try:
            with TestClient(app) as c,patch.object(cloud_image,"request",new=AsyncMock()) as req:
                r=c.post("/api/studio/cloud",auth=AUTH,headers=HEAD,json={"question":"tree","confirm_cloud":True})
                self.assertEqual(r.status_code,503)
                req.assert_not_called()
        finally:store.set_setting("image_offline",False)
    def test_missing_key(self):
        with patch.dict(os.environ,{"OPENROUTER_API_KEY":""}):
            self.assertFalse(cloud_image.available())
    def test_invalid_provider_data(self):
        with patch.object(cloud_image,"request",new=AsyncMock(return_value={"data":[{"b64_json":"bm90IGFuIGltYWdl"}]})):
            with self.assertRaisesRegex(RuntimeError,"supported image"):cloud_image.generate("tree")
