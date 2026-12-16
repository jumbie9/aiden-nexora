import os, tempfile, unittest, base64, json
from unittest.mock import patch
T=tempfile.TemporaryDirectory()
os.environ["NEXORA_DATA"]=T.name
os.environ["NEXORA_WEB"]="0"
os.environ["NEXORA_PASSWORD"]="test-password-only"
from fastapi.testclient import TestClient
from main import app
from nexora import store, research, engine, tuning, evolution, scenario
AUTH=("admin","test-password-only")
HEAD={"X-Nexora-Request":"1"}
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): store.init()
    def test_auth(self):
        with TestClient(app) as c:
            self.assertEqual(c.get("/").status_code,401)
            self.assertEqual(c.get("/",auth=AUTH).status_code,200)
            self.assertEqual(c.post("/api/pause",auth=AUTH,json={"paused":True}).status_code,403)
            self.assertEqual(c.get("/healthz").status_code,200)
    def test_chat_mock_provider(self):
        with TestClient(app) as c, patch.object(engine,"infer",return_value="Test answer"):
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"What is astronomy?"})
            self.assertEqual(r.status_code,200,r.text); self.assertEqual(r.json()["answer"],"Test answer")
            self.assertTrue(any(x["question"]=="What is astronomy?" for x in c.get("/api/history",auth=AUTH).json()))
    def test_knowledge(self):
        row={"url":"https://arxiv.org/abs/1234.5678","title":"Astronomy test","body":"astronomy telescopes","publisher":"arXiv (preprint)"}
        store.add([row],"astronomy")
        self.assertEqual(store.search("astronomy")[0]["url"],row["url"])
        self.assertEqual(len(research.evidence([row,row])),1)
        self.assertEqual(research.evidence([{**row,"url":"https://evil.invalid"}]),[])
    def test_research_mock_sources(self):
        row={"url":"https://en.wikipedia.org/wiki/Test","title":"Test","body":"test research","publisher":"Wikipedia"}
        store.set_setting("paused",False)
        with patch.object(research,"ONLINE",True),patch.object(research,"wiki",return_value=[row]),patch.object(research,"arxiv",side_effect=TimeoutError):
            items, errors=research.research("test research")
            self.assertEqual(len(items),1); self.assertEqual(len(errors),1)
    def test_pause_and_scenario(self):
        with TestClient(app) as c:
            self.assertTrue(c.post("/api/pause",auth=AUTH,headers=HEAD,json={"paused":True}).json()["paused"])
            r=c.post("/api/scenario",auth=AUTH,headers=HEAD,json={"options":[{"name":"A","probability":.5,"success":20,"failure":-10},{"name":"B","probability":1,"success":2,"failure":0}]})
            self.assertEqual(r.json()[0]["expected"],5)
    def test_candidate_restrictions(self):
        for s in ["import os\ndef rank_score(matches,length): return 0","def rank_score(matches,length): return open('secret')","def rank_score(matches,length): return -matches"]:
            with self.assertRaises(ValueError): tuning.validate(s)
        self.assertEqual(tuning.validate(tuning.DEFAULT)(2,0),20)
    def test_approval_and_rollback_mock_sandbox(self):
        old=tuning.source()
        p=evolution.submit("def rank_score(matches, length):\n    return matches * 20\n")
        with self.assertRaises(ValueError): evolution.apply(p["sha256"])
        with patch.object(evolution.subprocess,"run") as mock:
            mock.return_value.returncode=0; mock.return_value.stdout="Sandbox ranking checks passed";mock.return_value.stderr=""
            self.assertEqual(evolution.test()["status"],"passed")
            args=mock.call_args.args[0]
            self.assertIn("--network=none",args); self.assertIn("--read-only",args)
        evolution.apply(p["sha256"]); self.assertEqual(tuning.score(2,0),40)
        evolution.rollback(); self.assertEqual(tuning.source(),old)
    def test_backup(self):
        with TestClient(app) as c:
            r=c.get("/api/backup",auth=AUTH); self.assertEqual(r.status_code,200);self.assertTrue(r.content.startswith(b"SQLite format 3"))
    def test_image_disabled(self):
        with TestClient(app) as c:
            self.assertEqual(c.post("/api/image",auth=AUTH,headers=HEAD,json={"question":"tree"}).status_code,503)
    def test_static(self):
        with TestClient(app) as c:
            self.assertEqual(c.get("/static/app.js",auth=AUTH).status_code,200)
            self.assertEqual(c.get("/static/unknown",auth=AUTH).status_code,404)
if __name__=="__main__": unittest.main()
