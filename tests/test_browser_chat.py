"""Browser mode does not broaden the main page CSP or trigger server inference."""
import unittest
from unittest.mock import patch
from test_nexora import TestClient,app,AUTH,HEAD
from nexora import store,engine
class BrowserChatTests(unittest.TestCase):
    def test_worker_policy_and_controls(self):
        with TestClient(app) as c:
            self.assertEqual(c.get("/static/browser_engine_worker.js").status_code,401)
            root=c.get("/",auth=AUTH)
            self.assertIn("browserModelLoad",root.text)
            self.assertIn("script-src 'self';",root.headers["Content-Security-Policy"])
            self.assertNotIn("esm.run",root.headers["Content-Security-Policy"])
            worker=c.get("/static/browser_engine_worker.js",auth=AUTH)
            self.assertEqual(worker.status_code,200)
            policy=worker.headers["Content-Security-Policy"]
            self.assertIn("https://esm.run",policy)
            self.assertNotIn("connect-src 'self'",policy)
            self.assertIn("default-src 'none'",policy)
            self.assertEqual(c.get("/static/browser_chat.js",auth=AUTH).status_code,200)
    def test_opt_in_record_authentication_and_provenance(self):
        data={"question":"test browser question","answer":"test browser answer","model":"Qwen2.5-0.5B-Instruct-q4f32_1-MLC"}
        with TestClient(app) as c,patch.object(engine,"infer",side_effect=AssertionError("No server inference")):
            path="/api/browser-chat/record"
            self.assertEqual(c.post(path,json=data,headers=HEAD).status_code,401)
            self.assertEqual(c.post(path,json=data,auth=AUTH).status_code,403)
            self.assertEqual(c.post(path,json={**data,"model":"unknown"},auth=AUTH,headers=HEAD).status_code,422)
            self.assertEqual(c.post(path,json={**data,"answer":"   "},auth=AUTH,headers=HEAD).status_code,422)
            r=c.post(path,json=data,auth=AUTH,headers=HEAD)
            self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(c.post(path,json={**data,"model":"Qwen2.5-1.5B-Instruct-q4f16_1-MLC"},auth=AUTH,headers=HEAD).status_code,200)
            rec=next(x for x in store.history() if x["id"]==r.json()["chat_id"])
            self.assertEqual(rec["origin"],"browser")
            self.assertEqual(rec["sources"],"[]")
            self.assertEqual(rec["answer"],data["answer"])
            self.assertEqual(c.post(path,json={**data,"question":"x"*801},auth=AUTH,headers=HEAD).status_code,422)
