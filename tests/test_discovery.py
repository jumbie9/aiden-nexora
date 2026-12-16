import json,time,unittest
from unittest.mock import patch
from test_nexora import app,TestClient,AUTH,HEAD
from nexora import discovery,store,crawler
ROW={"url":"https://en.wikipedia.org/wiki/Geology","title":"Geology","body":"Geology studies Earth materials and processes.","publisher":"Wikipedia"}
class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        store.init();crawler.init();discovery.init()
        with store.connect() as c:c.execute("DELETE FROM discovered_topics")
        store.set_setting("discovery_enabled",True);store.set_setting("paused",False);store.set_setting("topics",[])
        store.set_setting("discovery_last_public_attempt",0)
    def test_automatic_no_user_subjects(self):
        with patch.object(discovery.config,"ONLINE",True),patch.object(discovery,"discover_public",return_value=["Geology","Music acoustics"]),patch.object(discovery,"from_library",return_value=[]),patch.object(discovery.research,"research",return_value=([ROW],[])) as search,patch.object(discovery,"article",return_value=ROW),patch.object(crawler,"enabled",return_value=False):
            r=discovery.cycle()
            self.assertEqual(r["status"],"learned")
            self.assertIn(r["topic"],["Geology","Music acoustics"]);self.assertEqual(r["origin"],"public discovery")
            self.assertEqual(search.call_args.args[0],r["topic"])
            self.assertEqual(discovery.status()["counts"]["learned"],1)
            self.assertTrue(any(x["url"]==ROW["url"] for x in store.search("geology")))
    def test_discovery_dedup_and_no_repeat(self):
        self.assertEqual(discovery.add(["Geology","geology","https://bad.example"],"public discovery"),1)
        chosen=discovery.choose();self.assertEqual(chosen["title"],"Geology")
        with store.connect() as c:c.execute("UPDATE discovered_topics SET state='learned' WHERE key='geology'")
        self.assertEqual(discovery.add(["Geology"],"public discovery"),0)
        self.assertIsNone(discovery.choose())
    def test_discovery_public_api(self):
        with patch.object(discovery.research,"get",return_value=json.dumps({"query":{"random":[{"title":"Optics"},{"title":"Ecology"}]}}).encode()) as req:
            self.assertEqual(discovery.discover_public(),["Optics","Ecology"])
            self.assertEqual(req.call_args.args[1]["rnnamespace"],"0")
    def test_article_extract(self):
        with patch.object(discovery.research,"get",return_value=json.dumps({"query":{"pages":{"1":{"title":"Optics","extract":"Optics is the study of light."}}}}).encode()):
            self.assertEqual(discovery.article("Optics")["body"],"Optics is the study of light.")
    def test_pause_prevents_network(self):
        store.set_setting("paused",True)
        with patch.object(discovery.config,"ONLINE",True),patch.object(discovery,"discover_public") as get:
            self.assertEqual(discovery.cycle()["status"],"paused");get.assert_not_called()
    def test_backup_persistent_rows_and_routes(self):
        discovery.add(["Optics"],"library discovery")
        self.assertEqual(discovery.count_state("queued"),1)
        with TestClient(app) as c:
            self.assertEqual(c.get("/api/discovery").status_code,401)
            self.assertEqual(c.get("/api/discovery",auth=AUTH).json()["counts"]["queued"],1)
            self.assertEqual(c.post("/api/discovery/run",auth=AUTH,json={}).status_code,403)
            self.assertEqual(c.post("/api/discovery/configure",auth=AUTH,headers=HEAD,json={"enabled":False}).status_code,200)
            self.assertEqual(c.post("/api/discovery/run",auth=AUTH,headers=HEAD,json={}).json()["status"],"paused")
