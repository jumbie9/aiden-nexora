"""User-directed language priority tests; no live network or model required."""
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from test_nexora import app, TestClient, AUTH, HEAD
from nexora import assistant_tools, config, engine, languages, store

class RequestedLanguageTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for p in (
            patch.object(store,"DB",Path(tmp.name)/"study.sqlite3"),
            patch.object(config,"ONLINE",True),
            patch.object(config,"BACKGROUND_RESEARCH",True),
            patch.object(languages,"expand_programming"),
        ):
            p.start()
            self.addCleanup(p.stop)
        store.init()

    def test_exact_chat_request_offline(self):
        with patch.object(config,"ONLINE",False), patch.object(engine,"infer") as model, patch.object(languages.research,"get") as web, TestClient(app) as c:
            result=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"i want you to learn the patwa of British Guyana"})
            self.assertEqual(result.status_code,200,result.text)
            self.assertIn("Guyanese Creole",result.json()["answer"])
            self.assertIn("paused or disabled",result.json()["answer"])
            model.assert_not_called()
            web.assert_not_called()
            status=c.get("/api/languages",auth=AUTH).json()
            self.assertEqual(status["requested_count"],1)
            self.assertEqual(status["requested_targets"][0]["id"],"gyn")
            self.assertEqual(status["requested_targets"][0]["state"],"queued")
            self.assertEqual(status["requested_targets"][0]["attempts"],0)
            self.assertIn("Guyanese",c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"Show my requested languages"}).json()["answer"])
        store.init()
        self.assertEqual(languages.status()["requested_count"],1)
        self.assertFalse(languages.enabled() and not config.ONLINE)

    def test_aliases_and_duplicate_request(self):
        for name in ("Guyanese Creole","Guyanese patwa","Creolese","patwa of British Guiana","Guyanese patois","ISO 639-3 gyn"):
            self.assertEqual([r["id"] for r in languages.resolve_target(name)],["gyn"])
            self.assertIsNotNone(languages.learning_request("Please learn "+name))
        self.assertEqual(languages.status()["requested_count"],1)
        self.assertEqual(languages.resolve_target("Jamaican Patois")[0]["id"],"jam")

    def test_general_requests_and_ambiguity(self):
        self.assertIsNone(languages.learning_request("Learn about gravity"))
        self.assertIsNone(languages.learning_request("Can you learn on your own?"))
        self.assertIn("Which variety",languages.learning_request("Learn patwa"))
        self.assertIn("could not match",languages.learning_request("Learn the fake invented language"))
        self.assertEqual(languages.status()["requested_count"],0)

    def test_request_is_selected_with_other_languages(self):
        languages.learning_request("I want you to learn Guyanese patwa")
        languages.learning_request("Start learning Python")
        store.set_setting("language_next_kind","computer")
        rows=languages.choose_batch(time.time(),8)
        ids=[x["id"] for x in rows]
        self.assertIn("gyn",ids)
        self.assertIn("code:python",ids)
        self.assertEqual(len(set(ids)),8)
        self.assertEqual(sum(r["kind"]=="human" for r in rows),4)
        with patch.object(languages,"get_lesson",side_effect=lambda r:{"title":languages.title_for(r),"url":"https://en.wikipedia.org/wiki/"+r["id"].replace(":", "_"),"publisher":"Wikipedia","body":"Simulated language reference only."}):
            batch=languages.batch_cycle()
        self.assertEqual(batch["indexed"],8)
        self.assertEqual(languages.status()["requested_targets"][0]["state"],"indexed")

    def test_all_requested_still_leaves_general_slots(self):
        for name in ("Guyanese patwa","Jamaican patwa","French","German","English","Python","JavaScript","Rust"):
            languages.learning_request("Learn "+name)
        requested={r["id"] for r in languages.status()["requested_targets"]}
        batch=languages.choose_batch(time.time(),8)
        self.assertTrue(any(r["id"] not in requested for r in batch))
        self.assertEqual(len({r["id"] for r in batch}),8)

    def test_cooldown_and_retry_preserved(self):
        due=time.time()+7200
        with store.connect() as c:
            c.execute("UPDATE language_curriculum SET attempts=1,state='retry',next_due=? WHERE id='gyn'",(due,))
        answer=languages.learning_request("Learn Guyanese patwa")
        self.assertIn("preserved",answer)
        self.assertNotIn("gyn",[r["id"] for r in languages.choose_batch(time.time(),8)])
        self.assertEqual(languages.status()["requested_targets"][0]["next_due"],due)
        with store.connect() as c:
            c.execute("UPDATE language_curriculum SET next_due=0 WHERE id='gyn'")
        store.set_setting("language_cooldown_until",time.time()+900)
        self.assertIn("cooldown",languages.learning_request("Learn Guyanese patwa"))
        with patch.object(languages,"get_lesson") as fetch:
            self.assertEqual(languages.batch_cycle()["status"],"rate limited")
            fetch.assert_not_called()

    def test_guyanese_reference_title_and_retrieval_context(self):
        row=languages.resolve_target("Guyanese patwa")[0]
        self.assertEqual(languages.title_for(row),"Guyanese Creole")
        def payload(title):
            return json.dumps({"query":{"pages":{"1":{"title":title,"extract":"Simulated source text used only for unit testing. "*5}}}})
        with patch.object(languages.research,"get",return_value=payload("Creolese")):
            record=languages.get_lesson(row)
        self.assertTrue(record["url"].endswith("/Creolese"))
        with patch.object(languages.research,"get",return_value=payload("Jamaican Creole")):
            self.assertIsNone(languages.get_lesson(row))
        languages._commit_lesson(row,record,"","not tested","")
        for q in ("Translate hello into Guyanese patwa","How do you say hello in the patwa of British Guyana?"):
            self.assertTrue(any(r["language"]=="Guyanese Creole English" for r in languages.context(q)))
