import unittest,os
from unittest.mock import patch
from test_nexora import app,TestClient,AUTH,HEAD
from nexora import autonomy,store,tuning,evolution,engine,config
class AutoTests(unittest.TestCase):
    def setUp(self):
        store.init()
        self.original=tuning.source()
        self.old_proposal=evolution.PROPOSAL.read_text() if evolution.PROPOSAL.exists() else None
        store.set_setting("autonomy_enabled",False)
        store.set_setting("autonomy_deployment",{})
        store.set_setting("autonomy_history",[])
        evolution.atomic(tuning.ACTIVE,tuning.DEFAULT)
        evolution.PROPOSAL.unlink(missing_ok=True)
        with store.connect() as c: c.execute("DELETE FROM source_feedback")
    def tearDown(self):
        evolution.atomic(tuning.ACTIVE,self.original)
        if self.old_proposal is None: evolution.PROPOSAL.unlink(missing_ok=True)
        else: evolution.atomic(evolution.PROPOSAL,self.old_proposal)
        store.set_setting("autonomy_enabled",False)
        store.set_setting("autonomy_deployment",{})
    def local(self): return patch.dict(os.environ,{"NEXORA_AUTONOMY":"1","HOST":"127.0.0.1"})
    def test_selection_and_holdout(self):
        best,before,after=autonomy.select(tuning.DEFAULT,[],[])
        self.assertIsNotNone(best)
        self.assertGreater(after["synthetic_holdout"],before["synthetic_holdout"])
        self.assertIsNone(autonomy.select(best,[],[])[0])
    def test_automatic_code_rewrite(self):
        with self.local(),patch.object(evolution,"sandbox",return_value={"status":"passed","detail":"mocked"}):
            autonomy.configure(True); r=autonomy.cycle()
            self.assertEqual(r["status"],"deployed",r)
            self.assertNotEqual(tuning.source(),tuning.DEFAULT)
            self.assertEqual(evolution.BACK.read_text(),tuning.DEFAULT)
            self.assertEqual(r["hash"],evolution.digest(tuning.source()))
            self.assertEqual(autonomy.cycle()["status"],"no improvement")
    def test_failed_sandbox_and_pause(self):
        with self.local(),patch.object(evolution,"sandbox",return_value={"status":"failed","detail":"mocked failure"}):
            autonomy.configure(True);self.assertEqual(autonomy.cycle()["status"],"sandbox failed")
            self.assertEqual(tuning.source(),tuning.DEFAULT)
            autonomy.configure(False);self.assertEqual(autonomy.cycle()["status"],"disabled")
    def test_automatic_rollback(self):
        with self.local(),patch.object(evolution,"sandbox",return_value={"status":"passed"}),patch.object(autonomy,"verify_active",side_effect=ValueError("simulated regression")):
            autonomy.configure(True); self.assertEqual(autonomy.cycle()["status"],"rolled back")
            self.assertEqual(tuning.source(),tuning.DEFAULT);self.assertFalse(autonomy.enabled())
    def test_manual_proposal_not_overwritten(self):
        with self.local():
            autonomy.configure(True);original=evolution.submit("def rank_score(matches, length):\n    return matches * 3\n")
            self.assertEqual(autonomy.cycle()["status"],"skipped")
            self.assertEqual(evolution.get(),original)
    def test_feedback_auth_and_snapshot(self):
        id=store.remember("example","answer",[{"id":1,"rank_features":{"matches":3,"length":200}},{"id":2,"rank_features":{"matches":2,"length":400}}])
        with TestClient(app) as c:
            self.assertEqual(c.post("/api/feedback",json={"chat_id":id,"source_id":1,"useful":True}).status_code,401)
            for source,useful in ((1,True),(2,False)):
                self.assertEqual(c.post("/api/feedback",auth=AUTH,headers=HEAD,json={"chat_id":id,"source_id":source,"useful":useful}).status_code,200)
            self.assertEqual(c.post("/api/feedback",auth=AUTH,headers=HEAD,json={"chat_id":id,"source_id":3,"useful":True}).status_code,400)
        t,h=autonomy.feedback_pairs(store.feedback_rows());self.assertEqual(len(t)+len(h),1)
    def test_unavailable_on_cloud(self):
        with patch.dict(os.environ,{"HOST":"0.0.0.0","NEXORA_AUTONOMY":"1"}),TestClient(app) as c:
            self.assertFalse(c.get("/api/autonomy/status",auth=AUTH).json()["available"])
            self.assertEqual(c.post("/api/autonomy/configure",auth=AUTH,headers=HEAD,json={"enabled":True}).status_code,400)
    def test_sandbox_harness_compiles(self):
        import subprocess
        def run(cmd,**kwargs):
            from pathlib import Path
            volume=cmd[cmd.index("-v")+1].rsplit(":/work:ro",1)[0]
            compile(Path(volume,"check.py").read_text(),"check.py","exec")
            return subprocess.CompletedProcess(cmd,0,"mocked","")
        with patch.object(evolution.subprocess,"run",side_effect=run):
            self.assertEqual(evolution.sandbox(tuning.DEFAULT)["status"],"passed")
    def test_persistent_research_order(self):
        from nexora import research
        store.set_setting("topic_attempts",{})
        topics=["alpha","beta"]
        first=research.next_topic(topics,100)
        research.mark_attempt(first,topics,100)
        self.assertNotEqual(research.next_topic(topics,101),first)
    def test_feedback_monitor_rollback(self):
        with self.local(),patch.object(evolution,"sandbox",return_value={"status":"passed"}):
            autonomy.configure(True)
            self.assertEqual(autonomy.cycle()["status"],"deployed")
            # New held-out feedback prefers the longer, equally matching snippet.
            h=[((2,1500),(2,100))]*5
            with evolution.LOCK:
                r=autonomy.monitor([],h)
            self.assertEqual(r["status"],"rolled back")
            self.assertEqual(tuning.source(),tuning.DEFAULT)
            self.assertFalse(autonomy.enabled())
