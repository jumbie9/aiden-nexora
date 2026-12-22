import tempfile, unittest, time, sqlite3
from pathlib import Path
from unittest.mock import patch
from test_nexora import app, TestClient, AUTH, HEAD
from nexora import cognition, metacognition as meta, store, engine

def observed(**changes):
    return dict({"at":"test observation","provider":"openrouter","model":"model-a","profile":"cloud",
        "storage":"ephemeral","knowledge":2,"indexed":0,"catalog":100,
        "assessed":0,"cases":10,"passed":0,"failed":0,"unavailable":0,
        "forecasts":0,"retrieval_successes":0,"assessment_budget_remaining":6,
        "eligible":{"language":True,"assessment":True,"discovery":True}},**changes)

class MetaTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        p=patch.object(store,"DB",Path(t.name)/"test.sqlite3");p.start();self.addCleanup(p.stop)
        store.init()
        store.set_setting("cognition_enabled",True)
        self.now=time.time()
    def tick(self,n=0,**changes):
        with patch.object(meta,"measure",return_value=observed(**changes)):
            return meta.tick(self.now+n)
    def test_progress_rotation_and_persistence(self):
        a=self.tick()["goal"]
        self.assertEqual(a["key"],"assessment")
        self.assertEqual(meta.worker_order()[0],"assessment")
        b=self.tick(1,assessed=1,failed=1)
        self.assertEqual(b["last_review"]["outcome"],"progress observed")
        self.assertIn("not proof",b["last_review"]["reason"])
        self.assertEqual(b["goal"]["key"],"discovery")
        c=self.tick(2,assessed=1,forecasts=1)
        self.assertEqual(c["goal"]["key"],"language")
        self.assertEqual(len(meta.status()["history"]),2)
        self.assertEqual(meta.read()["goal"],c["goal"])
    def test_no_progress_and_blocked(self):
        self.tick()
        a=self.tick(meta.REVIEW_SECONDS)
        self.assertEqual(a["last_review"]["outcome"],"no progress")
        b=self.tick(meta.REVIEW_SECONDS+1,eligible={"assessment":False,"language":False,"discovery":False})
        self.assertIsNone(b["goal"])
        self.assertEqual(b["last_review"]["outcome"],"blocked")
        self.assertEqual(len(meta.status()["history"]),2)
    def test_changed_model_not_success(self):
        self.tick()
        a=self.tick(1,model="model-b",assessed=9)
        self.assertEqual(a["last_review"]["outcome"],"reset")
    def test_pause_no_write(self):
        self.tick()
        old=meta.read()
        cognition.configure(False)
        with patch.object(meta,"measure") as monitor:
            self.assertEqual(meta.tick()["status"],"paused")
            monitor.assert_not_called()
        self.assertEqual(meta.read(),old)
        self.assertEqual(meta.worker_order(),["language","discovery","assessment"])
        self.assertFalse(meta.context())
    def test_measure_without_network_and_no_private_text(self):
        store.remember("private test prompt","private answer",[])
        with patch.object(engine,"infer",side_effect=AssertionError("unexpected inference")):
            m=meta.measure()
            self.assertGreater(m["catalog"],100)
            self.assertNotIn("private",str(m))
            self.assertFalse(any(m["eligible"].values()))
    def test_api_direct_route_and_backup(self):
        with TestClient(app) as c,patch.object(engine,"infer") as infer:
            self.assertEqual(c.get("/api/cognition").status_code,401)
            self.assertEqual(c.post("/api/cognition/refresh",auth=AUTH,headers=HEAD,json={}).status_code,200)
            s=c.get("/api/cognition",auth=AUTH).json()["self_model"]
            self.assertIn("observation",s)
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"Are you conscious?"})
            self.assertEqual(r.status_code,200)
            self.assertIn("not subjective experience",r.json()["answer"])
            infer.assert_not_called()
            path=store.DB.parent/"backup.db";store.backup(path)
            with sqlite3.connect(path) as db:
                self.assertEqual(db.execute("SELECT count(*) FROM metacognitive_state").fetchone()[0],1)

    def test_question_specific_local_routes(self):
        from nexora import assistant_tools
        self.tick()
        self.tick(1, assessed=1, passed=1)
        self.tick(2, assessed=1, passed=1, forecasts=1)
        with patch.object(engine, "infer", side_effect=AssertionError("Unexpected model call")) as infer, \
             patch.object(engine.research, "get", side_effect=AssertionError("Unexpected web call")) as web:
            queries = {
                "Show your self-model": "operational self-model",
                "What are your goals?": "expand language reference coverage",
                "Show your reflections.": "Measure competency",
                "Are you conscious?": "not subjective experience",
            }
            answers = []
            for query, expected in queries.items():
                answer, sources, mode = assistant_tools.handle(query, allow_web=False)
                self.assertIn(expected, answer)
                self.assertEqual(mode, "workspace")
                self.assertEqual(sources, [])
                answers.append(answer)
            self.assertEqual(len(set(answers)), 4)
            self.assertIn("Evaluate evidence retrieval", answers[2])
            infer.assert_not_called()
            web.assert_not_called()

    def test_independent_report_via_chat_without_provider(self):
        from nexora import discovery, config
        discovery.init()
        discovery.add(["Ocean currents", "Queued but not studied"], "bootstrap")
        with store.connect() as db:
            db.execute("UPDATE discovered_topics SET state='learned',documents=1,attempted=1 WHERE title='Ocean currents'")
            db.execute("UPDATE language_curriculum SET state='indexed',url=?,excerpt=?,updated=? WHERE id='eng'",
                       ("https://en.wikipedia.org/wiki/English_language", "English grammar reference.", store.now()))
        store.add([{"url": "https://en.wikipedia.org/wiki/Ocean_current", "title": "Ocean current",
                    "body": "A stored research reference.", "publisher": "Wikipedia"}], "Ocean currents")
        store.add([{"url": "https://en.wikipedia.org/wiki/Manual_research", "title": "Manual research",
                    "body": "A manually requested topic.", "publisher": "Wikipedia"}], "Manual research")
        store.remember("private chat marker", "private response", [])
        with patch.object(config, "BACKGROUND_RESEARCH", False), TestClient(app) as c, \
             patch.object(engine, "infer", side_effect=AssertionError("Unexpected model call")) as infer, \
             patch.object(engine.research, "get", side_effect=AssertionError("Unexpected web call")) as web:
            r = c.post("/api/chat", auth=AUTH, headers=HEAD, json={"question": "What have you learned independently?"})
            self.assertEqual(r.status_code, 200, r.text)
            data = r.json()
            self.assertEqual(data["mode"], "learning")
            self.assertIn("Ocean currents", data["answer"])
            self.assertIn("English", data["answer"])
            self.assertIn("not newly trained model", data["answer"])
            self.assertNotIn("Queued but not studied", data["answer"])
            self.assertNotIn("Manual research", data["answer"])
            self.assertNotIn("private chat marker", str(data))
            self.assertEqual({s["url"] for s in data["sources"]},
                             {"https://en.wikipedia.org/wiki/Ocean_current", "https://en.wikipedia.org/wiki/English_language"})
            infer.assert_not_called()
            web.assert_not_called()

    def test_empty_and_paused_status(self):
        from nexora import discovery
        discovery.init()
        self.assertIn("no", meta.describe("goal").lower())
        self.assertIn("not recorded any", meta.describe("reflections"))
        answer, sources = meta.learning_report()
        self.assertIn("not yet recorded", answer)
        self.assertFalse(sources)
        self.tick()
        self.tick(1, assessed=1)
        cognition.configure(False)
        old = meta.read()
        self.assertIn("paused", meta.describe("goal"))
        self.assertIn("paused", meta.describe("reflections"))
        self.assertEqual(meta.read(), old)

    def test_status_routing_does_not_capture_normal_chat(self):
        self.assertEqual(meta.question_section(" Please show your reflections! "), "reflections")
        self.assertEqual(meta.question_section("What have you learned on your own so far?"), "learning")
        for q in ("What have you learned about Python?", "What have you learned independently today?",
                  "How does human consciousness work?", "What are your goals for solving this equation?"):
            self.assertIsNone(meta.question_section(q))
