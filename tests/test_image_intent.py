import os,unittest,time,base64,io
from unittest.mock import patch,AsyncMock
from PIL import Image
from test_nexora import app,TestClient,AUTH,HEAD
from nexora import image_intent,engine,config,cloud_image,store

class ImageIntentTests(unittest.TestCase):
    def setUp(self):
        store.init()
        store.set_setting("image_offline",False)
        self.env=patch.dict(os.environ,{"NEXORA_IMAGE_PROVIDER":"openrouter","NEXORA_IMAGE_MODEL":"example/image-model","OPENROUTER_API_KEY":"fake-key"})
        self.env.start();self.addCleanup(self.env.stop)
    def test_conversational_intent_and_typo(self):
        for prompt,expected in [
            ("can you generate an image of a tre","a tree"),
            ("Could you please create a picture of a sunset?","a sunset"),
            ("Please genrate an iamge of a tree","a tree"),
            ("Generate an illustration of a river","a river"),
            ("draw me a dragon","a dragon"),
            ("image of a red maple tree","a red maple tree"),
            ("would you make me an image of a purple cat in watercolor","a purple cat in watercolor")
        ]:
            with self.subTest(prompt=prompt):self.assertEqual(image_intent.extract(prompt),expected)
    def test_false_route(self):
        for q in ("How do I generate an image?","Can you explain image generation?","Can you generate images?","Draw a conclusion from this study","What is a tree?","I don't want you to generate an image","Create an image generation API","Find a picture of a tree"):
            with self.subTest(q=q):self.assertIsNone(image_intent.extract(q))
        self.assertEqual(image_intent.extract("Blue mountains at dawn",True),"Blue mountains at dawn")
    def test_chat_route_never_calls_model_or_image_provider(self):
        with TestClient(app) as c,patch.object(config,"IMAGE_ENABLED",False),patch.object(engine,"infer") as model,patch.object(cloud_image,"request",new=AsyncMock()) as req:
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"can you generate an image of a tre"}).json()
            self.assertEqual(r["mode"],"image_request")
            self.assertEqual(r["image_prompt"],"a tree")
            self.assertEqual(r["image_backend"]["provider"],"openrouter")
            self.assertNotIn("fake-key",str(r));model.assert_not_called();req.assert_not_called()
            self.assertEqual(c.post("/api/image/prepare",auth=AUTH,headers=HEAD,json={"question":"A waterfall"}).json()["image_prompt"],"A waterfall")
            self.assertEqual(c.post("/api/image/prepare",auth=AUTH,headers=HEAD,json={"question":"Generate an image?"}).json()["image_prompt"],"")
    def test_provider_not_configured_or_offline(self):
        with TestClient(app) as c,patch.object(config,"IMAGE_ENABLED",False),patch.object(engine,"infer") as model:
            with patch.dict(os.environ,{"NEXORA_IMAGE_MODEL":""}):
                r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"can you generate an image of a tree"}).json()
                self.assertFalse(r["image_backend"]["available"]);self.assertIn("AETHER_IMAGE_MODEL",r["answer"])
            store.set_setting("image_offline",True)
            try:
                r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"generate an image of a tree"}).json()
                self.assertFalse(r["image_backend"]["available"]);self.assertIn("Offline",r["answer"])
            finally:store.set_setting("image_offline",False)
            model.assert_not_called()
    def test_local_provider_selected(self):
        with patch.object(config,"IMAGE_ENABLED",True):self.assertEqual(image_intent.route("Generate an image of a tree")["image_backend"]["provider"],"local")
    def test_full_flow_mock_provider(self):
        b=io.BytesIO();Image.new("RGB",(16,16),"green").save(b,format="PNG")
        payload={"data":[{"b64_json":base64.b64encode(b.getvalue()).decode()}]}
        with TestClient(app) as c,patch.object(config,"IMAGE_ENABLED",False),patch.object(cloud_image,"request",new=AsyncMock(return_value=payload)) as req:
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"can you generate an image of a tre"}).json()
            j=c.post("/api/image",auth=AUTH,headers=HEAD,json={"question":r["image_prompt"],"confirm_cloud":False})
            self.assertEqual(j.status_code,400);req.assert_not_called()
            j=c.post("/api/image",auth=AUTH,headers=HEAD,json={"question":r["image_prompt"],"confirm_cloud":True});self.assertEqual(j.status_code,200)
            for _ in range(100):
                job=c.get("/api/studio/job/"+j.json()["id"],auth=AUTH).json()
                if job["status"]!="running":break
                time.sleep(.02)
            self.assertEqual(job["status"],"done",job)
            self.assertEqual(c.get(job["result"]["url"],auth=AUTH).status_code,200)
            req.assert_awaited_once_with("a tree")
