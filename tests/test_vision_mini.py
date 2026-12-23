import base64,io,json,os,unittest
from unittest.mock import patch
from PIL import Image
from test_nexora import TestClient
from nexora import config,vision_mini,independent_engine
from tools import aiden_engine_api
class VisionMiniTests(unittest.TestCase):
    def test_actual_cpu_model(self):
        self.assertTrue(vision_mini.available())
        self.assertEqual(vision_mini.parse("A tree at sunset"),("tree","dusk"))
        self.assertIsNone(vision_mini.parse("A realistic city"))
        a=vision_mini.generate("A tree at sunset",42)
        b=vision_mini.generate("A tree at sunset",42)
        c=vision_mini.generate("A tree at sunset",43)
        self.assertEqual(a["png"],b["png"]);self.assertNotEqual(a["png"],c["png"])
        with Image.open(io.BytesIO(a["png"])) as im:self.assertEqual(im.size,(768,512))
    def test_api_actual_generation_no_gpu(self):
        key="vision-test-private-key-123456789"
        headers={"Authorization":"Bearer "+key}
        payload={"model":"vision-mini","size":"768x512","prompt":"Mountains at night","seed":15}
        with patch.object(config,"IMAGE_ENABLED",False),patch.object(aiden_engine_api.native,"status",return_value={"ready":False}),TestClient(aiden_engine_api.create_app(key)) as c:
            self.assertEqual(c.post("/v1/images/generations",json=payload).status_code,401)
            self.assertIn("vision-mini",[m["id"] for m in c.get("/v1/models",headers=headers).json()["data"]])
            r=c.post("/v1/images/generations",headers=headers,json=payload)
            self.assertEqual(r.status_code,200,r.text[:200])
            item=r.json()["data"][0]
            self.assertEqual(item["seed"],15)
            with Image.open(io.BytesIO(base64.b64decode(item["b64_json"]))) as im:self.assertEqual(im.size,(768,512))
            self.assertEqual(c.post("/v1/images/generations",headers=headers,json={**payload,"steps":5}).status_code,422)
            self.assertEqual(c.post("/v1/images/generations",headers=headers,json={**payload,"prompt":"a city"}).status_code,422)
    def test_client_defaults(self):
        with patch.dict(os.environ,{"NEXORA_ENGINE_IMAGE_MODEL":"vision-mini"},clear=True):
            self.assertEqual(independent_engine.image_options(),{"size":"768x512"})
            with patch.dict(os.environ,{"NEXORA_ENGINE_IMAGE_STEPS":"4"}):
                with self.assertRaises(RuntimeError):independent_engine.image_options()
