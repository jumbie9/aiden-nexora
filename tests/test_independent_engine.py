import base64,io,os,unittest,tempfile
from pathlib import Path
from unittest.mock import patch,AsyncMock
from PIL import Image
from test_nexora import app,TestClient,AUTH,HEAD
from nexora import config,store,engine,independent_engine as own,runtime_mode,preferences,cloud_image
from tools import aiden_engine_api
KEY="test-independent-secret-123456789"
class IndependentTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.patches=[patch.object(store,"DB",Path(self.tmp.name)/"db.sqlite3"),patch.object(config,"IMAGES",Path(self.tmp.name)),patch.object(config,"AI_POLICY","compatible"),patch.dict(os.environ,{"NEXORA_ENGINE_URL":"http://127.0.0.1:8080/v1","NEXORA_ENGINE_KEY":"","NEXORA_ENGINE_MODEL":"aiden-local"})]
        for p in self.patches:p.start()
        store.init()
    def tearDown(self):
        for p in reversed(self.patches):p.stop()
        self.tmp.cleanup()
    def test_endpoint_validation(self):
        self.assertTrue(own.configured())
        for url in ("http://example.com/v1","https://user:pass@example.com/v1","https://example.com/other","https://example.com/v1?key=secret","https://example.com/v1"):
            with patch.dict(os.environ,{"NEXORA_ENGINE_URL":url}):self.assertFalse(own.configured(),url)
        with patch.dict(os.environ,{"NEXORA_ENGINE_URL":"https://example.com/v1","NEXORA_ENGINE_KEY":KEY}):self.assertTrue(own.configured())
    def test_browser_policy_blocks_paid_inference_and_images(self):
        with patch.multiple(config,AI_POLICY="independent",PROVIDER="browser",MODEL="",CLOUD=True),patch.dict(os.environ,{"OPENROUTER_API_KEY":"old-secret","NEXORA_IMAGE_PROVIDER":"cloudflare","CLOUDFLARE_ACCOUNT_ID":"a"*32,"CLOUDFLARE_API_TOKEN":"old-token"}):
            self.assertFalse(runtime_mode.options()["cloud"])
            self.assertFalse(cloud_image.available())
            self.assertFalse(cloud_image.configured())
            with patch.object(engine,"cloud_request") as cloud:
                with self.assertRaises(engine.InferenceError):engine.infer([{"role":"user","content":"Hi"}])
                cloud.assert_not_called()
            with TestClient(app) as c:
                r=c.get("/api/independent/status",auth=AUTH)
                self.assertEqual(r.json()["policy"],"independent")
                self.assertNotIn("old-secret",r.text)
                self.assertEqual(c.post("/api/independent/test",auth=AUTH).status_code,403)
    def test_independent_chat_and_probe(self):
        preferences.save({"inference_mode":"independent"})
        with patch.object(own,"request",AsyncMock(return_value={"choices":[{"message":{"content":"Independent answer"}}]})) as req,patch.object(engine,"cloud_request") as fallback:
            self.assertEqual(engine.infer([{"role":"user","content":"hello"}]),"Independent answer")
            self.assertEqual(req.call_args.args[0],"chat/completions");fallback.assert_not_called()
        with patch.object(own,"request",AsyncMock(return_value={"data":[{"id":"aiden-local"}]})):
            self.assertTrue(own.probe()["selected_available"])
    def test_self_hosted_image_route(self):
        with patch.dict(os.environ,{"NEXORA_IMAGE_PROVIDER":"independent"}),patch.object(config,"AI_POLICY","independent"):
            self.assertTrue(cloud_image.available())
            b=io.BytesIO();Image.new("RGB",(8,8)).save(b,format="PNG")
            with patch.object(own,"images",AsyncMock(return_value={"data":[{"b64_json":base64.b64encode(b.getvalue()).decode()}]})):
                result=cloud_image.generate("a tree")
                self.assertEqual(result["provider"],"independent")
                self.assertTrue((config.IMAGES/(result["id"]+".png")).is_file())
    def test_local_api_auth_and_nonstream_chat(self):
        with patch.object(aiden_engine_api.native,"status",return_value={"ready":True}),patch.object(aiden_engine_api.native,"run",return_value="Native test") as run:
            with TestClient(aiden_engine_api.create_app(KEY)) as c:
                headers={"Authorization":"Bearer "+KEY}
                self.assertEqual(c.get("/v1/models").status_code,401)
                self.assertIn("aiden-local",[m["id"] for m in c.get("/v1/models",headers=headers).json()["data"]])
                payload={"model":"aiden-local","messages":[{"role":"user","content":"Hello"}],"max_tokens":15}
                self.assertEqual(c.post("/v1/chat/completions",json=payload,headers=headers).json()["choices"][0]["message"]["content"],"Native test")
                self.assertEqual(run.call_args.args[1]["max_tokens"],15)
                self.assertEqual(c.post("/v1/chat/completions",json={**payload,"stream":True},headers=headers).status_code,422)
                self.assertEqual(c.post("/v1/chat/completions",json={**payload,"model":"unknown"},headers=headers).status_code,404)
    def test_local_api_image_result(self):
        with patch.object(config,"IMAGE_ENABLED",True),patch.object(aiden_engine_api.image_studio,"cached",return_value=True),patch.object(aiden_engine_api.image_studio,"generate",return_value={"id":"a"*32}):
            p=config.IMAGES/("a"*32+".png");Image.new("RGB",(8,8)).save(p)
            with TestClient(aiden_engine_api.create_app(KEY)) as c:
                r=c.post("/v1/images/generations",headers={"Authorization":"Bearer "+KEY},json={"prompt":"tree"})
                self.assertEqual(r.status_code,200,r.text)
                self.assertEqual(base64.b64decode(r.json()["data"][0]["b64_json"]),p.read_bytes())

    def test_advanced_image_options(self):
        with patch.dict(os.environ,{"NEXORA_ENGINE_IMAGE_MODEL":"sdxl","NEXORA_ENGINE_IMAGE_SIZE":"768x1024","NEXORA_ENGINE_IMAGE_STEPS":"30","NEXORA_ENGINE_IMAGE_GUIDANCE":"6.5","NEXORA_ENGINE_IMAGE_SEED":"123"}),patch.object(own,"request",AsyncMock(return_value={})) as request:
            import asyncio
            asyncio.run(own.images("a tree"))
            payload=request.call_args.args[1]
            self.assertEqual((payload["size"],payload["steps"],payload["guidance"],payload["seed"]),("768x1024",30,6.5,123))
            with patch.dict(os.environ,{"NEXORA_ENGINE_IMAGE_MODEL":"turbo"}):
                with self.assertRaises(RuntimeError):own.image_options()
        with patch.object(config,"IMAGE_ENABLED",True),patch.object(aiden_engine_api.image_studio,"cached",return_value=True),patch.object(aiden_engine_api.image_studio,"generate",return_value={"id":"a"*32}) as generate:
            Image.new("RGB",(768,1024)).save(config.IMAGES/("a"*32+".png"))
            with TestClient(aiden_engine_api.create_app(KEY)) as c:
                headers={"Authorization":"Bearer "+KEY}
                args={"prompt":"tree","model":"sdxl","size":"768x1024","steps":30,"guidance":6.5,"seed":123,"negative":"blur"}
                r=c.post("/v1/images/generations",headers=headers,json=args)
                self.assertEqual(r.status_code,200,r.text)
                actual=generate.call_args.args[0]
                self.assertEqual((actual["width"],actual["height"],actual["steps"],actual["seed"],actual["negative"]), (768,1024,30,123,"blur"))
                self.assertTrue(actual["offline"])
                self.assertEqual(r.json()["data"][0]["seed"],123)
                for bad in ({"size":"768x999"},{"model":"turbo"},{"steps":41},{"size":"2048x2048"}):
                    self.assertEqual(c.post("/v1/images/generations",headers=headers,json={**args,**bad}).status_code,422)
                self.assertEqual(generate.call_count,1)
