# Reuse the existing isolated test configuration. Do not import app before that module.
import unittest, time
from unittest.mock import patch
from test_nexora import TestClient, app, AUTH, HEAD
from nexora import config, image_studio as studio, store
from pydantic import ValidationError
class StudioTests(unittest.TestCase):
    def setUp(self):
        store.init()
        store.set_setting("image_offline",False)
        store.set_setting("chat_image_model","turbo")
    def test_parameters(self):
        self.assertEqual(studio.ImageRequest(prompt="tree").steps,4)
        s=studio.ImageRequest(prompt="tree",model="sdxl",width=768,height=1024,negative="blur")
        self.assertEqual(s.steps,25)
        for kw in ({"width":640},{"steps":9},{"negative":"blur"},{"source_id":"../secret"},{"model":"sdxl","lora":"../x.safetensors"},{"model":"sdxl","width":600},{"source_id":"a"*32,"steps":1,"strength":.1}):
            with self.assertRaises(ValidationError): studio.ImageRequest(prompt="tree",**kw)
    def test_offline_and_unauthenticated(self):
        with TestClient(app) as c:
            self.assertEqual(c.get("/api/studio/status").status_code,401)
            self.assertEqual(c.post("/api/studio/offline",auth=AUTH,json={"offline":True}).status_code,403)
            self.assertTrue(c.post("/api/studio/offline",auth=AUTH,headers=HEAD,json={"offline":True}).json()["offline"])
            r=c.post("/api/studio/download",auth=AUTH,headers=HEAD,json={"model":"turbo"})
            self.assertEqual(r.status_code,400)
            self.assertTrue(studio.options(studio.ImageRequest(prompt="tree"))["offline"])
    def test_download_and_chat_model(self):
        def mock_worker(args):
            self.assertEqual(args["repo"],"stabilityai/stable-diffusion-xl-base-1.0")
            from pathlib import Path
            p=Path(args["cache"]);p.mkdir(exist_ok=True);(p/"model_index.json").write_text("{}")
        with TestClient(app) as c,patch.object(config,"IMAGE_ENABLED",True),patch.object(studio,"run_worker",side_effect=mock_worker):
            r=c.post("/api/studio/chat-model",auth=AUTH,headers=HEAD,json={"model":"sdxl"})
            self.assertEqual(r.status_code,200)
            self.assertEqual(store.setting("chat_image_model","turbo"),"sdxl")
            r=c.post("/api/studio/download",auth=AUTH,headers=HEAD,json={"model":"sdxl"})
            self.assertEqual(r.status_code,200);j=self.wait(c,r.json()["id"])
            self.assertEqual(j["status"],"done");self.assertTrue(studio.cached("sdxl"))
    def wait(self,c,ident):
        for _ in range(100):
            r=c.get("/api/studio/job/"+ident,auth=AUTH).json()
            if r["status"]!="running": return r
            time.sleep(.02)
        self.fail("job did not finish")
    def test_generate_gallery_edit_mocked(self):
        def mock_worker(args):
            from pathlib import Path
            self.assertEqual(args["action"],"generate")
            self.assertEqual(args["repo"],"stabilityai/sdxl-turbo")
            Path(args["output"]).write_bytes(b"\x89PNG\r\n\x1a\nmock")
        with TestClient(app) as c,patch.object(config,"IMAGE_ENABLED",True),patch.object(studio,"run_worker",side_effect=mock_worker):
            r=c.post("/api/image",auth=AUTH,headers=HEAD,json={"question":"a tree"})
            self.assertEqual(r.status_code,200,r.text)
            j=self.wait(c,r.json()["id"]);self.assertEqual(j["status"],"done",j)
            img=j["result"]; self.assertEqual(img["prompt"],"a tree")
            self.assertEqual(c.get(img["url"],auth=AUTH).status_code,200)
            hist=c.get("/api/studio/history",auth=AUTH).json()
            self.assertIn(img["id"],[x["id"] for x in hist])
            edit=c.post("/api/studio/generate",auth=AUTH,headers=HEAD,json={"prompt":"a snowy tree","source_id":img["id"]})
            self.assertEqual(self.wait(c,edit.json()["id"])["status"],"done")
    def test_invalid_source(self):
        with self.assertRaises(ValueError): studio.options(studio.ImageRequest(prompt="tree",source_id="f"*32))
