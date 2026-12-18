import io,json,os,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
from test_nexora import app,TestClient,AUTH,HEAD
from nexora import assistant_tools,calculator,personal_memory,live_tools,config,store,engine
from portable_ops import restore_backup
class AssistantToolsTests(unittest.TestCase):
    def chat(self,c,q):return c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":q}).json()
    def test_capabilities_actual_not_inferred(self):
        with TestClient(app) as c,patch.object(engine,"infer") as model,patch.object(config,"ONLINE",True),patch.object(config,"STORAGE_MODE","ephemeral"),patch.object(store,"setting",return_value=False):
            r=self.chat(c,"What are your limitations?")
            self.assertEqual(r["mode"],"capabilities");self.assertIn("I retain conversation history",r["answer"]);self.assertIn("temporary",r["answer"]);model.assert_not_called()
    def test_calculator(self):
        self.assertEqual(calculator.run("a=7\nb=3\nprint(a/b)"),"7/3 (approximately 2.33333333333333333)")
        self.assertEqual(calculator.run("0.1 + 0.2"),"3/10 (approximately 0.3)")
        for bad in ["import os","open('/etc/passwd')","while True: pass","print(__import__('os'))","2**99999999","[1]*99999999","1/0","print('x')"]:
            with self.subTest(bad=bad),self.assertRaises(calculator.CalculationError):calculator.run(bad)
        with TestClient(app) as c,patch.object(engine,"infer") as m:
            self.assertEqual(self.chat(c,"Calculate 15% of 200")["answer"],"Calculated result:\n30")
            self.assertEqual(self.chat(c,"Run Python: print(12*7)")["answer"],"Calculated result:\n84");m.assert_not_called()
    def test_memory_persists_and_can_be_deleted(self):
        with tempfile.TemporaryDirectory() as d,patch.object(store,"DB",Path(d)/"nexora.sqlite3"):
            store.init()
            with TestClient(app) as c:
                self.assertEqual(self.chat(c,"Remember my hobby is painting")["mode"],"memory")
            with TestClient(app) as c,patch.object(engine,"infer") as m:
                self.assertIn("painting",self.chat(c,"What is my hobby?")["answer"]);m.assert_not_called()
                self.assertIn("removed",self.chat(c,"Forget my hobby")["answer"])
                self.assertFalse(personal_memory.rows())
    def test_capability_truth_in_model_prompt(self):
        with TestClient(app) as c,patch.object(engine,"infer",return_value="Test response") as m:
            self.chat(c,"Tell me about gravity")
            self.assertIn("Actual deployment capabilities",m.call_args.args[0][0]["content"])
    def test_news_and_offline(self):
        rss=b"<rss><channel><item><title>Test headline</title><link>https://www.bbc.com/news/test</link><pubDate>Fri, 18 Dec 2026 10:00:00 GMT</pubDate></item><item><title>Wrong source</title><link>https://evil.example/news</link></item></channel></rss>"
        with TestClient(app) as c,patch.object(live_tools,"allowed",return_value=True),patch.object(live_tools.research,"get",return_value=rss) as request,patch.object(engine,"infer") as model:
            r=self.chat(c,"Latest headlines");self.assertEqual(r["mode"],"news");self.assertEqual(len(r["sources"]),1);self.assertIn("Test headline",r["answer"]);model.assert_not_called()
            request.reset_mock()
            self.assertIsNone(assistant_tools.handle("Latest headlines",allow_web=False));request.assert_not_called()
        with patch.object(live_tools,"allowed",return_value=False),patch.object(live_tools.research,"get") as get:
            self.assertIn("disabled",assistant_tools.handle("Latest headlines")[0]);get.assert_not_called()
    def test_quote_date_and_key_not_leaked(self):
        payload={"Global Quote":{"01. symbol":"AAPL","05. price":"123.45","07. latest trading day":"2026-12-17"}}
        with TestClient(app) as c,patch.object(live_tools,"allowed",return_value=True),patch.dict(os.environ,{"ALPHA_VANTAGE_API_KEY":"private-test-key"}),patch.object(live_tools.research,"get",return_value=json.dumps(payload).encode()):
            r=self.chat(c,"Stock price AAPL")
            self.assertIn("123.45",r["answer"]);self.assertIn("2026-12-17",r["answer"]);self.assertIn("not guaranteed real-time",r["answer"]);self.assertNotIn("private-test-key",str(r))
        with patch.object(live_tools,"allowed",return_value=True),patch.dict(os.environ,{"ALPHA_VANTAGE_API_KEY":""}),patch.object(live_tools.research,"get") as get:
            self.assertIn("require",assistant_tools.handle("Stock price AAPL")[0]);get.assert_not_called()
    def test_private_status(self):
        with TestClient(app) as c:
            self.assertEqual(c.get("/api/status").status_code,401)
            r=c.get("/api/status",auth=AUTH).json()
            self.assertIn("calculator",r["capabilities"])
    def test_brave_opt_in(self):
        with TestClient(app) as c,patch.object(engine.research,"research",return_value=([],[])),patch.object(live_tools,"web_search_configured",return_value=True),patch.object(live_tools,"allowed",return_value=True),patch.object(live_tools,"web_search",return_value=[{"url":"https://example.com/article","title":"Title","body":"Evidence","publisher":"Public web · example.com"}]) as search,patch.object(engine,"infer",return_value="A response"):
            r=self.chat(c,"Search online for a topic");self.assertEqual(len(r["sources"]),1);search.assert_called_once()
            search.reset_mock();self.chat(c,"Tell me about a topic");search.assert_not_called()
