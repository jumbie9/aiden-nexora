"""Provider-independent questions about Aiden's actual learning pipeline."""
import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from test_nexora import app,TestClient,AUTH,HEAD
from nexora import assistant_tools,config,discovery,engine,languages,metacognition,preferences,store,study

class LearningQuestionTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        for p in (patch.object(store,"DB",Path(tmp.name)/"learning.sqlite3"),patch.object(config,"ONLINE",False),patch.object(config,"BACKGROUND_RESEARCH",False)):
            p.start();self.addCleanup(p.stop)
        store.init();discovery.init()

    def test_exact_screenshot_and_natural_variations(self):
        questions=("how do you learn?","How do u learn?","How do you learn on your own?",
                   "How does your learning system work?","Please explain how you learn.",
                   "How do you acquire knowledge?","How do you train yourself?",
                   "How do you learn new languages?")
        with TestClient(app) as c,patch.object(engine,"infer",side_effect=AssertionError("Unexpected provider call")) as infer,patch.object(engine.research,"get",side_effect=AssertionError("Unexpected web call")) as web:
            for q in questions:
                with self.subTest(question=q):
                    resp=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":q})
                    self.assertEqual(resp.status_code,200,resp.text)
                    r=resp.json()
                    self.assertEqual(r["mode"],"learning")
                    self.assertEqual(r["freshness"],"local")
                    self.assertIn("Independent research",r["answer"])
                    self.assertIn("Parallel language study",r["answer"])
                    self.assertIn("cannot retrain a hosted OpenRouter model",r["answer"])
                    self.assertEqual(r["sources"],[])
            infer.assert_not_called();web.assert_not_called()

    def test_actual_recorded_counts_and_pause(self):
        with store.connect() as c:
            c.execute("UPDATE language_curriculum SET state='indexed',excerpt='Example fixture',url='https://en.wikipedia.org/wiki/English_language' WHERE id='eng'")
        discovery.add(["Optics"],"public discovery")
        with store.connect() as c:c.execute("UPDATE discovered_topics SET state='learned',documents=1 WHERE title='Optics'")
        study.request("Photosynthesis")
        languages.learning_request("Learn Guyanese patwa")
        store.add([{"title":"Optics","body":"Fixture evidence","url":"https://en.wikipedia.org/wiki/Optics","publisher":"Wikipedia"}],"Optics")
        with patch.object(engine,"infer") as model:
            answer=engine.chat("How do you learn?")["answer"]
            self.assertIn("independently researched subjects with evidence — 1",answer)
            self.assertIn("assigned public topics — 1",answer)
            self.assertIn("saved language priorities — 1",answer)
            self.assertIn("paused or disabled",answer)
            self.assertIn("1 source record",answer)
            self.assertIn("1/",answer)
            model.assert_not_called()
        size,parallel=languages.batch_limits()
        self.assertIn(f"up to {size} targets",answer)
        self.assertIn(f"up to {parallel} simultaneous fetches",answer)
        self.assertEqual(study.status()["total"],1)

    def test_current_status_separates_enabled_and_running(self):
        with patch.object(languages,"enabled",return_value=True),patch.object(discovery,"enabled",return_value=False),patch.object(engine,"infer") as model:
            r=engine.chat("Are you learning right now?")
            self.assertIn("Language study: enabled (between rounds)",r["answer"])
            self.assertIn("Independent public research: paused or disabled",r["answer"])
            self.assertIn("starts no new research",r["answer"])
            model.assert_not_called()
        self.assertEqual(r["mode"],"learning")

    def test_memory_status_does_not_echo_private_chat(self):
        store.remember("private example marker","private example answer",[])
        with patch.object(preferences,"get",return_value={"remember_context":False,"search_policy":"offline"}),patch.object(engine,"infer") as model:
            answer,sources,mode=assistant_tools.handle("Do you learn from our conversations?",allow_web=False)
            self.assertIn("currently disabled",answer)
            self.assertIn("not your private chats as automatic training data",answer)
            self.assertNotIn("private example marker",answer)
            self.assertEqual(sources,[]);self.assertEqual(mode,"learning")
            model.assert_not_called()

    def test_topic_questions_and_specific_study_not_hijacked(self):
        for q in ("How do people learn?","How do you learn Python?","How do you learn to drive?","What have you learned about Optics?"):
            self.assertIsNone(metacognition.question_section(q),q)
        with patch.object(engine,"infer",return_value="Ordinary model answer") as model:
            response=engine.chat("How do people learn?")
            self.assertEqual(response["answer"],"Ordinary model answer")
            model.assert_called_once()
        with patch.object(engine,"infer") as model:
            r=engine.chat("I want you to learn the patwa of British Guyana")
            self.assertIn("Guyanese Creole",r["answer"])
            model.assert_not_called()
