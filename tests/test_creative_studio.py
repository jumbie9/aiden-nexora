import time, os, unittest
from unittest.mock import patch
from test_nexora import TestClient, app, AUTH, HEAD
from nexora import config, creative_studio as adult, image_studio as studio, store
class CreativeTests(unittest.TestCase):
    def setUp(self):
        store.init()
        adult.disable()
    def client(self):
        return TestClient(app,client=("127.0.0.1",50000))
    def test_local_launcher_and_adult_confirmation(self):
        with self.client() as c,patch.dict(os.environ,{"NEXORA_CREATIVE_STUDIO":"0","HOST":"127.0.0.1"}):
            self.assertEqual(c.get("/api/studio/creative/status",auth=AUTH).json()["available"],False)
            self.assertEqual(c.post("/api/studio/creative/enable",auth=AUTH,headers=HEAD,json={"confirmed":True}).status_code,403)
        with self.client() as c,patch.dict(os.environ,{"NEXORA_CREATIVE_STUDIO":"1","HOST":"127.0.0.1"}):
            self.assertEqual(c.get("/api/studio/creative/status").status_code,401)
            self.assertEqual(c.post("/api/studio/creative/enable",auth=AUTH,json={"confirmed":True}).status_code,403)
            self.assertEqual(c.post("/api/studio/creative/enable",auth=AUTH,headers=HEAD,json={"confirmed":False}).status_code,400)
            r=c.post("/api/studio/creative/enable",auth=AUTH,headers=HEAD,json={"confirmed":True})
            self.assertTrue(r.json()["active"])
            self.assertTrue(c.get("/api/studio/private/history",auth=AUTH).status_code==200)
    def test_cloud_and_remote_disallowed(self):
        with self.client() as c,patch.dict(os.environ,{"NEXORA_CREATIVE_STUDIO":"1","HOST":"0.0.0.0"}):
            self.assertEqual(c.post("/api/studio/creative/enable",auth=AUTH,headers=HEAD,json={"confirmed":True}).status_code,403)
        with TestClient(app,client=("192.0.2.1",50100)) as c,patch.dict(os.environ,{"NEXORA_CREATIVE_STUDIO":"1","HOST":"127.0.0.1"}):
            self.assertEqual(c.post("/api/studio/creative/enable",auth=AUTH,headers=HEAD,json={"confirmed":True}).status_code,403)
    def test_expiry_and_lock(self):
        with self.client() as c,patch.dict(os.environ,{"NEXORA_CREATIVE_STUDIO":"1","HOST":"127.0.0.1"}):
            c.post("/api/studio/creative/enable",auth=AUTH,headers=HEAD,json={"confirmed":True})
            with patch.object(adult,"_until",time.monotonic()-5):
                self.assertEqual(c.get("/api/studio/private/history",auth=AUTH).status_code,403)
            c.post("/api/studio/creative/disable",auth=AUTH,headers=HEAD,json={})
            self.assertEqual(c.get("/api/studio/private/history",auth=AUTH).status_code,403)
    def test_private_gallery_and_job_separation(self):
        def mock_worker(args):
            from pathlib import Path
            self.assertTrue(args["private"])
            self.assertEqual(args["prompt"],adult.PRESETS["figure"]["prompt"])
            Path(args["output"]).write_bytes(b"\x89PNG\r\n\x1a\nmock")
        with self.client() as c,patch.dict(os.environ,{"NEXORA_CREATIVE_STUDIO":"1","HOST":"127.0.0.1"}),patch.object(config,"IMAGE_ENABLED",True),patch.object(studio,"run_worker",side_effect=mock_worker):
            self.assertEqual(c.post("/api/studio/creative/generate",auth=AUTH,headers=HEAD,json={"preset":"figure"}).status_code,403)
            c.post("/api/studio/creative/enable",auth=AUTH,headers=HEAD,json={"confirmed":True})
            self.assertEqual(c.post("/api/studio/creative/generate",auth=AUTH,headers=HEAD,json={"preset":"unknown"}).status_code,400)
            r=c.post("/api/studio/creative/generate",auth=AUTH,headers=HEAD,json={"preset":"figure","model":"turbo"})
            self.assertEqual(r.status_code,200,r.text); jid=r.json()["id"]
            for i in range(100):
                j=c.get("/api/studio/job/"+jid,auth=AUTH).json()
                if j["status"]!="running": break
                time.sleep(.02)
            self.assertEqual(j["status"],"done",j)
            img=j["result"]; ident=img["id"]
            self.assertIn(ident,[x["id"] for x in c.get("/api/studio/private/history",auth=AUTH).json()])
            self.assertNotIn(ident,[x["id"] for x in c.get("/api/studio/history",auth=AUTH).json()])
            self.assertEqual(c.get("/api/images/"+ident+".png",auth=AUTH).status_code,404)
            self.assertEqual(c.get(img["url"]).status_code,401)
            self.assertEqual(c.get(img["url"],auth=AUTH).status_code,200)
            c.post("/api/studio/creative/disable",auth=AUTH,headers=HEAD,json={})
            self.assertEqual(c.get(img["url"],auth=AUTH).status_code,403)
            self.assertEqual(c.get("/api/studio/job/"+jid,auth=AUTH).status_code,403)
            c.post("/api/studio/creative/enable",auth=AUTH,headers=HEAD,json={"confirmed":True})
            self.assertEqual(c.post("/api/studio/private/delete/"+ident,auth=AUTH,headers=HEAD,json={}).status_code,200)
            self.assertEqual(c.get(img["url"],auth=AUTH).status_code,404)
