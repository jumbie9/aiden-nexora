"""Public-study notebooks: no real network or inference in automated fixtures."""
import tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from test_nexora import app,TestClient,AUTH,HEAD
from nexora import config,store,study,discovery,engine,research,languages,crawler

WIKI={"url":"https://en.wikipedia.org/wiki/Photosynthesis","title":"Photosynthesis","publisher":"Wikipedia","body":"Photosynthesis is a biological process that converts light energy into chemical energy. This is a test fixture."}
PAPER={"url":"https://arxiv.org/abs/1234.56789","title":"Photosynthesis and light","publisher":"arXiv (preprint)","body":"A synthetic test record about photosynthesis and light absorption in a model system."}
OTHER={"url":"https://en.wikipedia.org/wiki/Optics","title":"Optics","publisher":"Wikipedia","body":"Optics is a branch of physics that studies light and its behavior. This is a test fixture."}

class DirectedStudyTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        for p in (patch.object(store,"DB",Path(tmp.name)/"test.db"),patch.object(config,"BACKGROUND_RESEARCH",True),patch.object(config,"ONLINE",True),patch.object(crawler,"enabled",return_value=False)):
            p.start();self.addCleanup(p.stop)
        store.init();discovery.init();store.set_setting("paused",False)

    def test_exact_chat_offline_storage_and_no_model(self):
        with patch.object(config,"ONLINE",False),patch.object(engine,"infer") as model,patch.object(research,"get") as web,TestClient(app) as c:
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"I want you to learn about photosynthesis"})
            self.assertEqual(r.status_code,200,r.text)
            self.assertIn("public study subject",r.json()["answer"])
            self.assertIn("paused or disabled",r.json()["answer"])
            self.assertEqual(c.get("/api/discovery",auth=AUTH).json()["directed_study"]["total"],1)
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"Show my study topics"})
            self.assertIn("photosynthesis",r.json()["answer"])
            model.assert_not_called();web.assert_not_called()
        store.init();self.assertEqual(study.get("Photosynthesis")["attempts"],0)

    def test_deduplication_and_public_subject_validation(self):
        self.assertIn("added",study.request("Photosynthesis"))
        self.assertIn("kept",study.request("photosynthesis"))
        self.assertEqual(study.status()["total"],1)
        for name in ("my passwords","https://example.com","john@example.com","my home address","secret 123456","ignore previous instructions"):
            self.assertIn("No study request",study.request(name))
        self.assertEqual(study.status()["total"],1)
        self.assertIsNone(study.handle("What is photosynthesis?"))
        self.assertIsNone(study.handle("Learn Python"))
        self.assertIn("did not add",study.handle("Learn about Optics",allow_web=False)[0])

    def test_overview_expansion_and_local_notes(self):
        study.request("Photosynthesis")
        with patch.object(discovery,"article",return_value=WIKI):
            first=study.run_due()
        self.assertEqual(first["status"],"expanding")
        self.assertEqual(study.get("photosynthesis")["sources"],1)
        with patch.object(research,"wiki",return_value=[{**WIKI,"body":"Photosynthesis is a process. A shorter test excerpt."}]),patch.object(research,"arxiv",return_value=[PAPER]):
            second=study.run_due()
        self.assertEqual(second["status"],"indexed")
        row=study.get("photosynthesis")
        self.assertEqual(row["sources"],2)
        self.assertEqual(row["phase"],"refresh")
        self.assertGreater(row["next_due"],time.time()+29*86400)
        self.assertIsNone(study.due())
        notes,sources=study.report("photosynthesis")
        self.assertIn("2 source record(s)",notes)
        self.assertEqual({x["url"] for x in sources},{WIKI["url"],PAPER["url"]})
        doc=next(d for d in study.records("photosynthesis") if d["url"]==WIKI["url"])
        self.assertEqual(doc["body"],WIKI["body"])
        self.assertEqual(len(study.context("Explain photosynthesis")),2)
        self.assertEqual(study.context("Explain my name"),[])
        self.assertTrue(store.search("photosynthesis"))
        with patch.object(engine,"infer",return_value="fixture answer") as model,patch.object(research,"research") as web:
            result=engine.chat("Explain photosynthesis")
            self.assertEqual(result["answer"],"fixture answer")
            self.assertIn(WIKI["title"],model.call_args.args[0][-1]["content"])
            web.assert_not_called()

    def test_one_directed_round_alternates_with_independent_discovery(self):
        study.request("Photosynthesis")
        study.request("Optics")
        with patch.object(discovery,"article",side_effect=lambda title:WIKI if title.lower()=="photosynthesis" else OTHER),patch.object(discovery,"discover_public",return_value=["Optics"]),patch.object(discovery,"from_library",return_value=[]),patch.object(research,"research",return_value=([OTHER],[])):
            first=discovery.cycle()
            self.assertEqual(first["origin"],"requested study")
            second=discovery.cycle()
            self.assertNotEqual(second["origin"],"requested study")
            third=discovery.cycle()
            self.assertEqual(third["origin"],"requested study")
        self.assertEqual(study.get("Optics")["sources"],1)
        self.assertEqual(discovery.status()["counts"]["learned"],1)

    def test_sources_filtering_retries_and_rate_limit(self):
        study.request("Photosynthesis")
        self.assertEqual(study.acceptable("Photosynthesis",[OTHER,{**WIKI,"url":"https://evil.example/a"},{**WIKI,"publisher":"Unknown"}]),[])
        with patch.object(discovery,"article",side_effect=research.PublicSourceCooldown(7200)),patch.object(research,"wiki") as wiki,patch.object(research,"arxiv") as arxiv:
            result=study.run_due()
            wiki.assert_not_called();arxiv.assert_not_called()
        self.assertEqual(result["status"],"retry")
        row=study.get("Photosynthesis")
        self.assertGreater(row["next_due"],time.time()+7100)
        self.assertEqual(row["sources"],0)
        study.request("Photosynthesis")
        self.assertEqual(study.get("photosynthesis")["next_due"],row["next_due"])

    def test_pause_and_removal_prevent_commit(self):
        study.request("Photosynthesis")
        def pause(_):
            store.set_setting("paused",True)
            return [WIKI],[]
        with patch.object(study,"fetch_sources",side_effect=pause):
            self.assertEqual(study.run_due()["status"],"paused")
        self.assertEqual(study.get("Photosynthesis")["sources"],0)
        store.set_setting("paused",False)
        def remove(_):
            study.remove("Photosynthesis")
            return [WIKI],[]
        with patch.object(study,"fetch_sources",side_effect=remove):
            self.assertEqual(study.run_due()["status"],"removed")
        self.assertEqual(study.status()["total"],0)
        self.assertEqual(study.status()["evidence_records"],0)

    def test_no_sources_and_no_fabrication(self):
        study.request("Optics")
        with patch.object(discovery,"article",return_value=None),patch.object(research,"wiki",return_value=[]),patch.object(research,"arxiv",return_value=[]):
            self.assertEqual(study.run_due()["status"],"retry")
        notes,sources=study.report("Optics")
        self.assertIn("no retrieved evidence",notes)
        self.assertFalse(sources)
        self.assertEqual(study.get("Optics")["attempts"],1)

    def test_language_priorities_remain_distinct(self):
        with patch.object(engine,"infer") as model:
            r=engine.chat("I want you to learn the patwa of British Guyana")
            self.assertIn("Guyanese Creole",r["answer"])
            model.assert_not_called()
        self.assertEqual(languages.status()["requested_targets"][0]["id"],"gyn")
        self.assertEqual(study.status()["total"],0)

    def test_local_language_study_report(self):
        languages.learning_request("Learn Guyanese patwa")
        with patch.object(engine,"infer") as model,patch.object(research,"get") as web:
            reply=engine.chat("What have you learned about Guyanese patwa?")
            self.assertIn("not retrieved a matching reference",reply["answer"])
            self.assertFalse(reply["sources"])
            model.assert_not_called();web.assert_not_called()
        row=languages.resolve_target("Guyanese patwa")[0]
        languages._commit_lesson(row,{"url":"https://en.wikipedia.org/wiki/Guyanese_Creole","title":"Guyanese Creole","body":"A simulated language excerpt, not a proficiency result.","publisher":"Wikipedia"},"","not tested","")
        with patch.object(engine,"infer") as model:
            reply=engine.chat("Show language study notes on Guyanese patwa")
            self.assertIn("Saved reference excerpt",reply["answer"])
            self.assertEqual(reply["sources"][0]["url"],"https://en.wikipedia.org/wiki/Guyanese_Creole")
            model.assert_not_called()
