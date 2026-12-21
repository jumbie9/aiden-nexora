import unittest,json,time
from unittest.mock import patch
from test_nexora import app,TestClient,AUTH,HEAD
from nexora import languages,store,config,engine
ROW={"title":"English language","url":"https://en.wikipedia.org/wiki/English_language","publisher":"Wikipedia","body":"English is a West Germanic language. Grammar uses word order and auxiliaries."}
class LanguageTests(unittest.TestCase):
    def setUp(self):
        store.init()
        with store.connect() as c:
            c.execute("DELETE FROM language_curriculum")
        languages.init()
        store.set_setting("paused",False)
        store.set_setting("language_learning_enabled",True)
        store.set_setting("language_next_kind","human")
        store.set_setting("language_expand_at",time.time())
        self.addCleanup(store.set_setting,"language_learning_enabled",True)
    def test_catalog_and_idempotent_seed(self):
        s=languages.status()
        self.assertGreaterEqual(sum(s["counts"]["human"].values()),7000)
        self.assertGreaterEqual(sum(s["counts"]["computer"].values()),100)
        languages.init()
        self.assertEqual(s["counts"],languages.counts())
    def test_alternating_persistent_sources(self):
        with patch.object(config,"BACKGROUND_RESEARCH",True),patch.object(config,"ONLINE",True),patch.object(languages,"get_lesson",return_value=ROW),patch.object(languages,"benchmark",return_value=("not tested","")):
            a=languages.cycle()
            b=languages.cycle()
        self.assertEqual(a["kind"],"human")
        self.assertEqual(a["name"],"English")
        self.assertEqual(b["kind"],"computer")
        self.assertEqual(b["name"],"Python")
        languages.init()
        self.assertEqual(languages.counts()["human"]["indexed"],1)
        self.assertEqual(languages.counts()["computer"]["indexed"],1)
        self.assertTrue(languages.context("Write Python code"))
    def test_failed_source_not_counted_and_pause(self):
        with patch.object(config,"BACKGROUND_RESEARCH",True),patch.object(config,"ONLINE",True),patch.object(languages,"get_lesson",side_effect=TimeoutError) as fetch:
            self.assertEqual(languages.cycle()["status"],"retry scheduled")
            self.assertEqual(languages.counts()["human"]["indexed"],0)
            self.assertEqual(languages.counts()["human"]["retry"],1)
            store.set_setting("paused",True)
            self.assertEqual(languages.cycle()["status"],"paused")
            self.assertEqual(fetch.call_count,1)
        store.set_setting("paused",False)
    def test_grammar_excerpts_and_redirect_validation(self):
        sample=languages.choose(time.time())
        def data(title):
            return json.dumps({"query":{"pages":{"1":{"title":title,"extract":("English is a language. "*20)+"\n== Grammar ==\nEnglish grammatical structure includes nouns and verbs.\n== History ==\nOther text."}}}}).encode()
        with patch.object(languages.research,"get",return_value=data("English language")) as get:
            r=languages.get_lesson(sample)
            self.assertIn("Grammar:",r["body"])
            self.assertEqual(get.call_args.args[0],languages.API)
        with patch.object(languages.research,"get",return_value=data("Unrelated page")):
            self.assertIsNone(languages.get_lesson(sample))
    def test_language_question_and_context_no_web(self):
        with patch.object(engine,"infer",return_value="Gracias") as infer,patch.object(engine.research,"research") as web:
            result=engine.chat("What languages do you know?")
            self.assertIn("human-language targets",result["answer"])
            infer.assert_not_called()
            result=engine.chat("Translate thank you into Spanish",use_web=False)
            self.assertEqual(result["answer"],"Gracias")
            self.assertIn("Gracias",infer.call_args.args[0][1]["content"])
            web.assert_not_called()
    def test_sample_benchmark_optional(self):
        row={"id":"spa"}
        with patch.object(languages,"model_tests_enabled",return_value=False),patch.object(engine,"infer") as infer:
            self.assertEqual(languages.benchmark(row),("not tested",""));infer.assert_not_called()
        with patch.object(languages,"model_tests_enabled",return_value=True),patch.object(engine.runtime_mode,"resolve",return_value=("openrouter","mock-model")),patch.object(engine,"infer",return_value="Gracias"):
            self.assertEqual(languages.benchmark(row),("sample passed","openrouter/mock-model"))
    def test_programming_discovery_filters_titles(self):
        store.set_setting("language_expand_at",0)
        sample={"query":{"categorymembers":[{"title":"ExampleLang (programming language)"},{"title":"Unrelated topic"},{"title":"<bad> (programming language)"}]}}
        with patch.object(languages.research,"get",return_value=json.dumps(sample).encode()):languages.expand_programming()
        with store.connect() as c:
            self.assertIsNotNone(c.execute("SELECT id FROM language_curriculum WHERE id='code:examplelang'").fetchone())
            self.assertIsNone(c.execute("SELECT id FROM language_curriculum WHERE id='code:<bad>'").fetchone())
    def test_status_auth_pause_and_ui(self):
        with TestClient(app) as c:
            self.assertEqual(c.get("/api/languages").status_code,401)
            self.assertEqual(c.get("/api/languages",auth=AUTH).status_code,200)
            self.assertEqual(c.post("/api/languages/configure",auth=AUTH,json={"enabled":False}).status_code,403)
            self.assertEqual(c.post("/api/languages/configure",auth=AUTH,headers=HEAD,json={"enabled":False}).status_code,200)
            self.assertEqual(c.post("/api/languages/run",auth=AUTH,headers=HEAD,json={}).json()["status"],"paused")
            self.assertIn("languagePanel",c.get("/",auth=AUTH).text)
            self.assertEqual(c.get("/static/languages_ui.js",auth=AUTH).status_code,200)
