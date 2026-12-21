import io,os,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch,AsyncMock
import httpx
from test_nexora import app,TestClient,AUTH,HEAD
from nexora import config,engine,preferences,runtime_mode,image_intent,image_studio,workflow,store
PROMPT="Research oak trees, explain how they grow, generate a realistic picture of one, and create a PDF report."
class HybridTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.patches=[patch.object(config,"DATA",Path(self.tmp.name)),patch.object(store,"DB",Path(self.tmp.name)/"db.sqlite3")]
        for p in self.patches:p.start()
        store.init()
    def tearDown(self):
        for p in reversed(self.patches):p.stop()
        self.tmp.cleanup()
    def test_plan(self):
        p=workflow.plan(PROMPT)
        self.assertEqual(p["documents"],["pdf"]);self.assertTrue(p["online_requested"])
        self.assertIn("oak trees",p["image"]);self.assertIn("explain",p["text"])
        self.assertIsNone(workflow.plan("Can you generate an image of a tre"))
        self.assertEqual(image_intent.extract("Generate a realistic picture of a tree"),"realistic a tree")
        self.assertIsNone(workflow.plan("How do I make a PDF?"))
        self.assertIsNone(workflow.plan("Create a PDF generator"))
    def test_mode_local_cloud_switch(self):
        with patch.multiple(config,CLOUD=False,PROVIDER="native",MODEL="qwen-1.5b",IMAGE_ENABLED=True),patch.dict(os.environ,{"OPENROUTER_API_KEY":"mock-key","NEXORA_CLOUD_MODEL":"example/model","NEXORA_IMAGE_PROVIDER":"openrouter","NEXORA_IMAGE_MODEL":"example/image"}):
            preferences.save({"inference_mode":"local"})
            self.assertEqual(runtime_mode.resolve(),("native","qwen-1.5b"))
            self.assertEqual(image_intent.provider_status()["provider"],"local")
            with patch.object(engine.native,"run",return_value="Local response") as native,patch.object(engine,"cloud_request") as cloud:
                self.assertEqual(engine.infer([]),"Local response");native.assert_called_once();cloud.assert_not_called()
            with self.assertRaises(RuntimeError):image_studio.start("cloud",{"prompt":"tree"})
            preferences.save({"inference_mode":"cloud"})
            self.assertEqual(runtime_mode.resolve(),("openrouter","example/model"))
            self.assertEqual(image_intent.provider_status()["provider"],"openrouter")
            res=httpx.Response(200,json={"choices":[{"message":{"content":"Cloud response"}}]},request=httpx.Request("POST","https://openrouter.ai/api/v1/chat/completions"))
            with patch.object(engine,"cloud_request",new=AsyncMock(return_value=res)) as cloud:
                self.assertEqual(engine.infer([]),"Cloud response");self.assertEqual(cloud.call_args.args[2],"example/model")
    def test_unavailable_modes_and_no_fallback(self):
        with patch.multiple(config,CLOUD=True,PROVIDER="openrouter",MODEL="openrouter/free"),patch.dict(os.environ,{"OPENROUTER_API_KEY":""}):
            with self.assertRaises(ValueError):preferences.save({"inference_mode":"local"})
            with self.assertRaises(ValueError):preferences.save({"inference_mode":"cloud"})
            store.set_setting("assistant_preferences",{"inference_mode":"local"}) # restored database
            with self.assertRaises(engine.InferenceError):engine.infer([])
    def test_hybrid_launcher_permission(self):
        import bootstrap
        s={"model":"qwen-1.5b","full":True}
        with patch.dict(os.environ,{"OPENROUTER_API_KEY":"test-key","AETHER_IMAGE_MODEL":"example/image"}):
            self.assertNotIn("OPENROUTER_API_KEY",bootstrap.child_env(s))
            self.assertEqual(bootstrap.child_env({**s,"hybrid":True})["AETHER_IMAGE_PROVIDER"],"openrouter")
            self.assertNotIn("OPENROUTER_API_KEY",bootstrap.child_env({**s,"hybrid":True,"offline":True}))
    def test_external_ollama_not_local(self):
        with patch.multiple(config,CLOUD=False,PROVIDER="ollama",OLLAMA="https://remote.example"):
            self.assertFalse(runtime_mode.options()["local"])
    def test_real_document_and_export(self):
        with TestClient(app) as c,patch.object(engine,"infer",return_value="Oak trees grow from acorns."):
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"Explain oak trees and create a PDF report and create a Word document"}).json()
            self.assertEqual(r["mode"],"workflow");self.assertEqual(len(r["artifacts"]),2,r)
            p,d=r["artifacts"]
            self.assertEqual(c.get(p["url"]).status_code,401)
            self.assertTrue(c.get(p["url"],auth=AUTH).content.startswith(b"%PDF"))
            with zipfile.ZipFile(io.BytesIO(c.get(d["url"],auth=AUTH).content)) as z:self.assertIn("Oak trees",z.read("word/document.xml").decode())
            self.assertEqual(c.get("/api/history",auth=AUTH).json()[-1]["question"],"Explain oak trees and create a PDF report and create a Word document")
            self.assertIn(p["url"],c.get("/api/history",auth=AUTH).json()[-1]["artifacts"])
            export=c.get("/api/export",auth=AUTH);self.assertEqual(export.status_code,200)
            with zipfile.ZipFile(io.BytesIO(export.content)) as z:self.assertTrue(any(n.endswith(".pdf") and n.startswith("data/artifacts/") for n in z.namelist()))
    def test_mixed_and_missing_current(self):
        with patch.object(engine,"chat",return_value={"answer":"A report","sources":[],"freshness":"retrieved_now_not_verified"}) as chat:
            r=workflow.run(PROMPT)
            self.assertEqual(len(r["artifacts"]),1);self.assertIn("oak trees",r["image_prompt"]);chat.assert_called_once()
            self.assertTrue(chat.call_args.kwargs["use_web"])
        with patch.object(engine,"chat",return_value={"answer":"Unavailable","freshness":"unavailable","sources":[]}):
            r=workflow.run(PROMPT);self.assertFalse(r["artifacts"]);self.assertTrue(r["workflow_errors"])
