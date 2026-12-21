import io,os,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
from test_nexora import app,TestClient,AUTH,HEAD
from nexora import autonomy,assistant_tools,config,discovery,engine,evolution,store,tuning

class SelfEvolutionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        root=Path(self.tmp.name)
        self.patches=[patch.object(store,"DB",root/"test.sqlite3"),patch.object(tuning,"ACTIVE",root/"ranking.py"),patch.object(evolution,"BACK",root/"ranking.previous.py"),patch.object(evolution,"PROPOSAL",root/"proposal.json")]
        for p in self.patches:p.start()
        store.init();discovery.init()
    def tearDown(self):
        for p in reversed(self.patches):p.stop()
        self.tmp.cleanup()
    def cloud(self):
        return patch.multiple(config,CLOUD=True,PROFILE="cloud",PROVIDER="openrouter")
    def test_real_cloud_rewrite_and_rollback(self):
        with self.cloud(),patch.dict(os.environ,{"NEXORA_CLOUD_EVOLUTION":"1","NEXORA_MODEL_EVOLUTION":"0"}),patch.object(evolution,"sandbox") as docker:
            autonomy.configure(True)
            r=autonomy.cycle()
            self.assertEqual(r["status"],"deployed",r)
            self.assertNotEqual(tuning.source(),tuning.DEFAULT)
            self.assertEqual(evolution.BACK.read_text(),tuning.DEFAULT)
            self.assertEqual(r["hash"],evolution.digest(tuning.source()))
            self.assertEqual(autonomy.cycle()["status"],"no improvement")
            self.assertEqual(autonomy.cloud_rollback()["status"],"rolled back")
            self.assertEqual(tuning.source(),tuning.DEFAULT)
            self.assertFalse(autonomy.enabled())
            docker.assert_not_called()
    def test_interpreter_rejects_code_and_invalid_math(self):
        for expr in ("__import__('os')","matches.__class__","matches**100","matches/0","matches/(length-50)","matches*10000*10000*10000*10000"):
            with self.subTest(expr=expr):
                self.assertEqual(autonomy.interpreter_test("def rank_score(matches, length):\n    return "+expr)["status"],"failed")
        self.assertEqual(autonomy.interpreter_test(tuning.DEFAULT)["status"],"passed")
    def test_cloud_requires_explicit_enable(self):
        with self.cloud(),patch.dict(os.environ,{"NEXORA_CLOUD_EVOLUTION":"0"}):
            self.assertFalse(autonomy.available())
            with self.assertRaises(ValueError):autonomy.configure(True)
            self.assertEqual(autonomy.cycle()["status"],"disabled")
    def test_model_proposals_bounded_and_optional(self):
        with patch.dict(os.environ,{"NEXORA_MODEL_EVOLUTION":"1"}),patch.object(engine,"infer",return_value="def rank_score(matches, length):\n    return matches * 10"):
            self.assertIsNotNone(autonomy.model_candidate(tuning.DEFAULT,{"training_pairs":5}))
        with patch.dict(os.environ,{"NEXORA_MODEL_EVOLUTION":"1"}),patch.object(engine,"infer",return_value="import os\nos.system('echo bad')"):
            self.assertIsNone(autonomy.model_candidate(tuning.DEFAULT,{}))
    def test_library_supervision_and_progress(self):
        for i in range(12):
            name=["Optics","Astronomy","Geology","Music","Botany","Fluid","Electronics","Linguistics","Architecture","Poetry","History","Geometry"][i]
            store.add([{"url":"https://en.wikipedia.org/wiki/"+name,"publisher":"Wikipedia","title":name,"body":name+" evidence"}],name)
        a,b=autonomy.library_pairs()
        self.assertGreater(len(a)+len(b),0)
        self.assertEqual((a,b),autonomy.library_pairs())
        self.assertIn("Library training/validation pairs",assistant_tools.handle("What have you learned?")[0])
    def test_export_keeps_active_code_and_rollback_auth(self):
        with self.cloud(),patch.dict(os.environ,{"NEXORA_CLOUD_EVOLUTION":"1","NEXORA_MODEL_EVOLUTION":"0"}),TestClient(app) as c:
            autonomy.configure(True)
            self.assertEqual(autonomy.cycle()["status"],"deployed")
            r=c.get("/api/export",auth=AUTH)
            self.assertEqual(r.status_code,200)
            with zipfile.ZipFile(io.BytesIO(r.content)) as z:
                self.assertEqual(z.read("data/ranking.py").decode(),tuning.source())
                self.assertEqual(z.read("data/ranking.previous.py").decode(),tuning.DEFAULT)
            self.assertEqual(c.post("/api/autonomy/rollback").status_code,401)
            self.assertEqual(c.post("/api/autonomy/rollback",auth=AUTH).status_code,403)
            self.assertEqual(c.post("/api/autonomy/rollback",auth=AUTH,headers=HEAD).json()["status"],"rolled back")
    def test_cloud_failed_candidate_does_not_apply(self):
        with self.cloud(),patch.dict(os.environ,{"NEXORA_CLOUD_EVOLUTION":"1"}),patch.object(autonomy,"interpreter_test",return_value={"status":"failed","detail":"test failure"}):
            autonomy.configure(True)
            self.assertEqual(autonomy.cycle()["status"],"sandbox failed")
            self.assertEqual(tuning.source(),tuning.DEFAULT)
