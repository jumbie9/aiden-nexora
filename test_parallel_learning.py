"""Deterministic tests of concurrent study, independent lanes and safeguards."""
import json, os, tempfile, threading, time, unittest
from pathlib import Path
from unittest.mock import patch
import httpx
from test_nexora import app, TestClient, AUTH, HEAD
import main
from nexora import config, discovery, engine, languages, metacognition, proficiency, store

class ParallelLearningTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        patches=[
            patch.object(store,"DB",Path(temp.name)/"study.sqlite3"),
            patch.object(config,"BACKGROUND_RESEARCH",True),
            patch.object(config,"ONLINE",True),
            patch.dict(os.environ,{"NEXORA_LANGUAGE_BATCH":"8","NEXORA_LANGUAGE_PARALLEL":"2","NEXORA_LANGUAGE_BENCHMARK":"0"}),
            patch.object(languages,"expand_programming"),
        ]
        for p in patches:p.start();self.addCleanup(p.stop)
        store.init()
        discovery.init()

    def record(self,row):
        title=languages.title_for(row)
        from urllib.parse import quote
        return {"title":title,"url":"https://en.wikipedia.org/wiki/"+quote(title.replace(" ","_")),
                "publisher":"Wikipedia","body":"A bounded source excerpt for "+title}

    def test_eight_mixed_targets_and_actual_overlap(self):
        first_pair=threading.Barrier(2);lock=threading.Lock();calls=[]
        def fetch(row):
            with lock:
                calls.append(row["id"]);n=len(calls)
            if n<=2:first_pair.wait(timeout=3)
            return self.record(row)
        with patch.object(languages,"get_lesson",side_effect=fetch),patch.object(engine,"infer") as infer:
            result=languages.batch_cycle()
            infer.assert_not_called()
        self.assertEqual(result["selected"],8)
        self.assertEqual(result["indexed"],8)
        self.assertEqual(len(set(calls)),8)
        self.assertEqual(languages.counts()["human"]["indexed"],4)
        self.assertEqual(languages.counts()["computer"]["indexed"],4)
        self.assertEqual(languages.status()["last_batch"]["attempted"],8)
        self.assertEqual(languages.active_batch(),{"targets":[],"fetching":[]})
        with patch.object(languages,"get_lesson",side_effect=self.record):
            second=languages.batch_cycle()
        self.assertEqual(second["indexed"],8)
        self.assertFalse({r["name"] for r in result["results"]}&{r["name"] for r in second["results"]})

    def test_active_status_pause_and_no_duplicate_batch(self):
        entered=threading.Barrier(3);release=threading.Event();out=[]
        def fetch(row):
            entered.wait(timeout=3)
            if not release.wait(3):raise RuntimeError("test timeout")
            return self.record(row)
        with patch.object(languages,"get_lesson",side_effect=fetch) as request:
            t=threading.Thread(target=lambda:out.append(languages.batch_cycle()),daemon=True)
            t.start()
            try:
                entered.wait(timeout=3)
                s=languages.status()
                self.assertEqual(len(s["active_batch"]["fetching"]),2)
                self.assertEqual(len(s["active_batch"]["targets"]),8)
                self.assertEqual(languages.batch_cycle()["status"],"busy")
                store.set_setting("language_learning_enabled",False)
            finally:
                release.set();t.join(5)
            self.assertFalse(t.is_alive())
            self.assertEqual(request.call_count,2)
        self.assertEqual(out[0]["status"],"paused")
        self.assertEqual(out[0]["attempted"],0)
        self.assertEqual(languages.counts()["human"]["indexed"],0)
        self.assertEqual(languages.counts()["computer"]["indexed"],0)

    def test_retry_does_not_starve_new_languages(self):
        with store.connect() as c:
            c.execute("UPDATE language_curriculum SET attempts=1,state='retry',next_due=0 WHERE id='eng'")
        selected=languages.choose_batch(time.time(),8)
        self.assertNotIn("eng",{r["id"] for r in selected})
        self.assertEqual({r["kind"] for r in selected},{"human","computer"})

    def test_rate_limit_stops_unstarted_fetches_and_cooldown(self):
        request=httpx.Request("GET","https://en.wikipedia.org/w/api.php")
        err=httpx.HTTPStatusError("Slow down",request=request,response=httpx.Response(429,request=request,headers={"Retry-After":"1200"}))
        with patch.dict(os.environ,{"NEXORA_LANGUAGE_PARALLEL":"1"}),patch.object(languages,"get_lesson",side_effect=err) as fetch:
            first=languages.batch_cycle()
            self.assertEqual(first["status"],"rate limited")
            self.assertEqual(first["attempted"],1)
            self.assertGreaterEqual(languages.status()["cooldown_seconds"],1199)
            self.assertEqual(languages.batch_cycle()["status"],"rate limited")
            self.assertEqual(fetch.call_count,1)

    def test_api_maxlag_as_backoff(self):
        row=languages.choose(time.time())
        with patch.object(languages.research,"get",return_value=json.dumps({"error":{"code":"maxlag"}}).encode()):
            with self.assertRaises(languages.StudyRateLimited):languages.get_lesson(row)

    def test_learning_lanes_start_concurrently(self):
        simultaneous=threading.Barrier(3);stop=threading.Event()
        entered=[];lock=threading.Lock()
        def action(name,*args):
            with lock:entered.append(name)
            simultaneous.wait(timeout=3)
            stop.set()
        with patch.object(languages,"enabled",return_value=True),patch.object(discovery,"enabled",return_value=True),patch.object(proficiency,"allowed",return_value=True),patch.object(languages,"batch_cycle",side_effect=lambda s:action("language",s)),patch.object(discovery,"cycle",side_effect=lambda:action("discovery")),patch.object(proficiency,"cycle",side_effect=lambda:action("assessment")),patch.object(metacognition,"worker_order",return_value=["assessment","language","discovery"]):
            workers=main.start_learning_workers(stop)
            for t in workers:t.join(5)
            stop.set()
        self.assertEqual(set(entered),{"language","discovery","assessment"})
        self.assertTrue(all(not t.is_alive() for t in workers))
        self.assertFalse(simultaneous.broken)

    def test_bounded_settings_and_no_extra_benchmarks(self):
        with patch.dict(os.environ,{"NEXORA_LANGUAGE_BATCH":"999","NEXORA_LANGUAGE_PARALLEL":"999"}):
            self.assertEqual(languages.batch_limits(),(24,4))
        with patch.dict(os.environ,{"NEXORA_LANGUAGE_BATCH":"bad","NEXORA_LANGUAGE_PARALLEL":"-5"}):
            self.assertEqual(languages.batch_limits(),(8,1))
        with patch.dict(os.environ,{"NEXORA_LANGUAGE_BENCHMARK":"1"}),patch.object(languages,"get_lesson",side_effect=self.record),patch.object(languages,"benchmark",return_value=("sample passed","mock")) as benchmark:
            result=languages.batch_cycle()
        self.assertEqual(result["indexed"],8)
        benchmark.assert_called_once()

    def test_manual_api_route_uses_batch(self):
        with patch.object(config,"ONLINE",False),TestClient(app) as c:
            with patch.object(languages,"batch_cycle",return_value={"status":"completed","attempted":8}) as run:
                self.assertEqual(c.post("/api/languages/run",auth=AUTH,headers=HEAD,json={}).json()["attempted"],8)
                run.assert_called_once()
            s=c.get("/api/languages",auth=AUTH).json()
            self.assertEqual(s["batch_size"],8)
            self.assertEqual(s["parallel_fetches"],2)

    def test_shared_wiki_cooldown_across_research_lanes(self):
        from nexora import research
        request=httpx.Request("GET","https://en.wikipedia.org/w/api.php")
        error=httpx.HTTPStatusError("Slow down",request=request,response=httpx.Response(429,request=request,headers={"Retry-After":"120"}))
        with patch.object(research,"WIKI_COOLDOWN_UNTIL",0),patch.object(research,"_get",side_effect=error) as fetch:
            with self.assertRaises(research.PublicSourceCooldown):research.get(languages.API,{"format":"json"})
            with self.assertRaises(research.PublicSourceCooldown):research.get(discovery.API,{"format":"json"})
            fetch.assert_called_once()
