import os,json,time,tempfile,threading,unittest
from pathlib import Path
from unittest.mock import patch
from test_nexora import app,TestClient,AUTH,HEAD
from nexora import config,store,proficiency,training,engine,native
import portable_ops,bootstrap
class ProgressTests(unittest.TestCase):
    def setUp(self):
        store.init()
        with store.connect() as c:c.execute("DELETE FROM language_assessments")
        for k,v in {"paused":False,"language_learning_enabled":True,"assessment_enabled":True,"assessment_usage":{},"training_paused":False,"training_attempt":{},"language_adapter_active":{}}.items():store.set_setting(k,v)
        self.addCleanup(store.set_setting,"training_paused",False)
    def test_assessment_separate_from_retrieval_and_budget(self):
        with patch.object(proficiency,"allowed",return_value=True),patch.object(proficiency,"model_key",return_value="mock/model"),patch.object(proficiency,"budget",return_value=1),patch.object(engine,"infer",return_value="nonsense") as infer:
            r=proficiency.cycle()
            self.assertEqual(r["status"],"failed")
            self.assertEqual(proficiency.status()["completed"],1)
            self.assertEqual(proficiency.cycle()["status"],"daily budget reached")
            infer.assert_called_once()
    def test_unavailable_not_failed(self):
        with patch.object(proficiency,"allowed",return_value=True),patch.object(proficiency,"model_key",return_value="mock/model"),patch.object(engine,"infer",side_effect=RuntimeError):
            self.assertEqual(proficiency.cycle()["status"],"unavailable")
            self.assertEqual(proficiency.status()["completed"],0)
    def test_free_only_default(self):
        with patch.object(config,"BACKGROUND_RESEARCH",True),patch.object(config,"ONLINE",True),patch.dict(os.environ,{"NEXORA_AUTO_ASSESS":"auto","OPENROUTER_API_KEY":"mock"}),patch.object(proficiency.runtime_mode,"resolve",return_value=("openrouter","paid/model")):
            self.assertFalse(proficiency.allowed())
        with patch.object(config,"BACKGROUND_RESEARCH",True),patch.object(config,"ONLINE",True),patch.dict(os.environ,{"NEXORA_AUTO_ASSESS":"auto","OPENROUTER_API_KEY":"mock"}),patch.object(proficiency.runtime_mode,"resolve",return_value=("openrouter","openrouter/free")):
            self.assertTrue(proficiency.allowed())
    def test_gate(self):
        b=[True]+[False]*43
        self.assertTrue(training.score_gate(b,[True,True]+[False]*42,44))
        self.assertFalse(training.score_gate(b,[False,True,True]+[False]*41,44))
        self.assertFalse(training.score_gate(b,b,44))
        self.assertFalse(training.score_gate(b,[1]*44,44))
    def test_cloud_train_block(self):
        with patch.object(config,"CLOUD",True),patch.dict(os.environ,{"NEXORA_LOCAL_TRAINING":"1"}):
            self.assertFalse(training.permitted())
            self.assertEqual(training.cycle()["status"],"disabled")
            with TestClient(app) as c:self.assertEqual(c.post("/api/languages/training/rollback",auth=AUTH,headers=HEAD,json={}).status_code,403)
    def test_local_promotion_rollback_and_native_payload(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)/"qwen-1.5b";base.mkdir();(base/".integrity.json").write_text("{}")
            dest=Path(d)/"adapters"
            def simulate(path,stop):
                (path/"adapter_model.safetensors").write_bytes(b"mock-weights")
                (path/"adapter_config.json").write_text("{}")
                return {"before":[True]+[False]*43,"after":[True,True]+[False]*42}
            with patch.object(config,"CLOUD",False),patch.object(config,"PROVIDER","native"),patch.object(config,"MODEL","qwen-1.5b"),patch.object(training,"root",return_value=dest),patch.object(native,"model_path",return_value=base),patch.object(native,"status",return_value={"ready":True}),patch.object(portable_ops,"model_files",return_value=(True,"mock")),patch.object(training,"process",side_effect=simulate),patch.object(training.shutil,"disk_usage",return_value=(0,0,10*1024**3)) as disk,patch.dict(os.environ,{"NEXORA_LOCAL_TRAINING":"1","HOST":"127.0.0.1","NEXORA_NATIVE_BACKEND":"transformers"}):
                disk.return_value=type("D",(),{"free":10*1024**3})()
                r=training.cycle()
                self.assertEqual(r["status"],"promoted",r)
                ident=training.active_id();self.assertTrue(ident)
                self.assertTrue((dest/ident/"adapter_model.safetensors").exists())
                with patch.object(native.subprocess,"run") as run:
                    run.return_value=type("Result",(),{"returncode":0,"stdout":'{"text":"ok"}'})()
                    self.assertEqual(native.run("chat",{"messages":[]}),"ok")
                    self.assertEqual(json.loads(run.call_args.kwargs["input"])["adapter"],str(dest/ident))
                (dest/ident/"adapter_model.safetensors").write_bytes(b"tampered")
                self.assertEqual(training.active_id(),"")
                training.rollback();self.assertFalse(training.enabled())
    def test_exclusion_and_opt_in(self):
        from nexora import languages
        practice=json.loads((languages.DATA/"practice.json").read_text())
        self.assertEqual(len(proficiency.cases()),147)
        self.assertFalse({languages.normalized(x[1]) for x in practice}&{languages.normalized(x[2]) for x in proficiency.cases()})
        settings={"model":"qwen-1.5b","full":False}
        self.assertEqual(bootstrap.child_env(settings)["AETHER_LOCAL_TRAINING"],"0")
        self.assertEqual(bootstrap.child_env({**settings,"allow_training":True})["AETHER_LOCAL_TRAINING"],"1")
