import time,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from test_nexora import app,TestClient,AUTH,HEAD
from nexora import cognition,store,engine,discovery
class CognitiveTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.db=patch.object(store,"DB",Path(self.temp.name)/"nexora.sqlite3");self.db.start();self.addCleanup(self.db.stop)
        store.init();discovery.init();store.set_setting("cognition_enabled",True)
    def test_forecast_updates_and_uses_pre_outcome_probability(self):
        a=cognition.begin("Public topic","public discovery")
        self.assertEqual(cognition.status()["recent_predictions"][0]["probability"],.5)
        cognition.finish(a,2)
        self.assertAlmostEqual(cognition.probability("public discovery"),2/3)
        b=cognition.begin("Other topic","public discovery");cognition.finish(b,0)
        s=cognition.status();self.assertEqual(s["trials"],2);self.assertEqual(s["successes"],1);self.assertAlmostEqual(s["brier_score"],(.25+(2/3)**2)/2,places=4)
        cognition.finish(b,0);self.assertEqual(cognition.status()["trials"],2)
    def test_interrupted_not_counted(self):
        a=cognition.begin("Topic","public discovery");cognition.recover()
        self.assertEqual(cognition.status()["recent_predictions"][0]["status"],"interrupted");self.assertEqual(cognition.status()["trials"],0)
        cognition.finish(a,1);self.assertEqual(cognition.status()["trials"],0)
    def test_attention_decay(self):
        a={"id":1,"epoch":100,"salience":5};b={"id":2,"epoch":900,"salience":2}
        self.assertEqual(cognition.focus([a,b],now=1000),b)
        self.assertIsNone(cognition.focus([a,b],now=3000))
    def test_workspace_pause_no_new_event(self):
        cognition.configure(False)
        self.assertIsNone(cognition.begin("Topic","public discovery"))
        self.assertEqual(cognition.tick()["status"],"disabled")
        cognition.observe_chat({"mode":"conversation","sources":[]})
        self.assertFalse(cognition.status()["recent_events"])
    def test_workspace_cross_module_context_no_user_prompt(self):
        cognition.tick()
        cognition.observe_chat({"mode":"calculator","answer":"private content","sources":[]})
        s=cognition.context()
        self.assertEqual(s["focus"]["module"],"tools");self.assertNotIn("private content",str(s))
        with patch.object(engine,"infer",return_value="Okay") as m:
            engine.chat("Tell me about gravity")
            self.assertIn("operational_workspace",m.call_args.args[0][1]["content"])
    def test_api_and_direct_response(self):
        with TestClient(app) as c,patch.object(engine,"infer") as m:
            self.assertEqual(c.get("/api/cognition").status_code,401)
            self.assertEqual(c.post("/api/cognition/configure",auth=AUTH,json={"enabled":False}).status_code,403)
            self.assertEqual(c.post("/api/cognition/refresh",auth=AUTH,headers=HEAD,json={}).status_code,200)
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"Show your workspace"}).json()
            self.assertEqual(r["mode"],"workspace");self.assertIn("not subjective experience",r["answer"]);m.assert_not_called()
    def test_discovery_prediction_real_outcome_mocked_sources(self):
        from nexora import crawler
        crawler.init()
        row={"url":"https://en.wikipedia.org/wiki/Optics","title":"Optics","body":"Light","publisher":"Wikipedia"}
        with patch.object(discovery.config,"ONLINE",True),patch.object(discovery.config,"BACKGROUND_RESEARCH",True),patch.object(discovery,"discover_public",return_value=["Optics"]),patch.object(discovery,"from_library",return_value=[]),patch.object(discovery.research,"research",return_value=([row],[])),patch.object(discovery,"article",return_value=row),patch.object(crawler,"enabled",return_value=False):
            r=discovery.cycle();self.assertEqual(r["status"],"learned");self.assertEqual(cognition.status()["successes"],1)
    def test_state_persists_in_database_backup(self):
        import sqlite3
        a=cognition.begin("Topic","public discovery");cognition.finish(a,1);cognition.tick()
        path=Path(self.temp.name)/"backup.sqlite3";store.backup(path)
        with sqlite3.connect(path) as db:
            self.assertEqual(db.execute("SELECT successes FROM cognitive_origin_stats").fetchone()[0],1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM cognitive_snapshot").fetchone()[0],1)
