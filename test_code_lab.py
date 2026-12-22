"""Programming Lab tests. No real model or Docker execution."""
import io,os,tempfile,unittest,zipfile,json
from pathlib import Path
from unittest.mock import patch
from test_nexora import app,TestClient,AUTH,HEAD
from nexora import code_lab,config,engine,store,research,assistant_tools

class CodeLabTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)
        for p in (patch.object(store,"DB",root/"lab.sqlite3"),patch.object(config,"ONLINE",False),patch.object(config,"BACKGROUND_RESEARCH",False)):
            p.start();self.addCleanup(p.stop)
        store.init()

    def test_hello_program_chat_without_provider(self):
        with TestClient(app) as c,patch.object(engine,"infer") as m,patch.object(research,"get") as web:
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"Write me a simple Python script that prints Hello World"})
            self.assertEqual(r.status_code,200,r.text)
            item=r.json()["artifacts"][0]
            self.assertEqual(r.json()["freshness"],"local")
            self.assertEqual(c.get(item["url"]).status_code,401)
            d=c.get(item["url"],auth=AUTH)
            self.assertEqual(d.text,'print("Hello World!")\n')
            self.assertIn("attachment",d.headers["Content-Disposition"])
            self.assertTrue(any(item["url"] in h["artifacts"] for h in c.get("/api/history",auth=AUTH).json()))
            m.assert_not_called();web.assert_not_called()
        store.init();self.assertEqual(code_lab.status()["files"][0]["syntax"],"passed")

    def test_persistent_upload_and_permissions(self):
        with TestClient(app) as c,patch.object(engine,"infer") as model:
            self.assertEqual(c.get("/api/code-lab").status_code,401)
            body={"name":"notes.txt","body":"My explicitly uploaded example note."}
            self.assertEqual(c.post("/api/code-lab/upload",auth=AUTH,json=body).status_code,403)
            r=c.post("/api/code-lab/upload",auth=AUTH,headers=HEAD,json=body)
            self.assertEqual(r.status_code,200,r.text)
            file=r.json();url="/api/code-lab/file/"+file["id"]
            self.assertEqual(c.get(url,auth=AUTH).json()["body"],body["body"])
            self.assertEqual(c.get(url).status_code,401)
            self.assertNotIn(body["body"],str(c.get("/api/code-lab",auth=AUTH).json()))
            model.assert_not_called()
            r=c.post("/api/code-lab/analyze",auth=AUTH,headers=HEAD,json={"id":file["id"],"question":"Summarize","share_confirmed":False})
            self.assertEqual(r.status_code,400);model.assert_not_called()
            model.return_value="fixture summary"
            r=c.post("/api/code-lab/analyze",auth=AUTH,headers=HEAD,json={"id":file["id"],"question":"Summarize","share_confirmed":True})
            self.assertEqual(r.json()["answer"],"fixture summary")
            self.assertIn(body["body"],model.call_args.args[0][1]["content"])
            self.assertEqual(c.post("/api/code-lab/remove",auth=AUTH,headers=HEAD,json={"id":file["id"]}).status_code,200)
            self.assertEqual(c.get(url,auth=AUTH).status_code,400)

    def test_file_boundaries(self):
        for name in ("../../etc/passwd.txt","password.txt","secret.txt",".env","account.json.exe","foo\n.txt","../nice.py"):
            with self.subTest(name=name),self.assertRaises(ValueError):code_lab.save(name,"text")
        with self.assertRaises(ValueError):code_lab.save("huge.txt","X"*(code_lab.MAX_BYTES+1))
        with self.assertRaises(ValueError):code_lab.source_snapshot("main.py")
        with self.assertRaises(ValueError):code_lab.source_snapshot("../../etc/passwd")
        with self.assertRaises(ValueError):code_lab.get("../file")
        r=code_lab.save("sample.html","<script>alert(1)</script>")
        with TestClient(app) as c:
            resp=c.get("/api/code-lab/download/"+r["id"],auth=AUTH)
            self.assertTrue(resp.headers["Content-Type"].startswith("text/plain"))
            self.assertIn("attachment",resp.headers["Content-Disposition"])

    def test_model_generation_is_saved_not_executed(self):
        with patch.object(engine,"infer",return_value="print(42)") as model,patch.object(code_lab,"sandbox_exec") as run:
            r=code_lab.generate("Write a Python script that prints the number 42")
            self.assertEqual(r["syntax"],"passed");self.assertIn("print(42)",r["body"])
            model.assert_called_once();run.assert_not_called()
        with patch.object(engine,"infer",return_value="not valid Python code"):
            r=code_lab.generate("Write a Python script to print something")
            self.assertEqual(r["syntax"],"failed")
        with self.assertRaises(ValueError):code_lab.run(r["id"],True)

    def test_application_proposal_exact_review_export_only(self):
        target="nexora/typing.py";snap=code_lab.source_snapshot(target)
        old=snap["body"].splitlines(True)[0]
        new="# Proposed fixture change\n"+old
        with patch.object(engine,"infer",return_value=json.dumps({"old":old,"new":new})) as m:
            with self.assertRaises(ValueError):code_lab.propose(target,"Add a comment",False)
            m.assert_not_called()
            row=code_lab.propose(target,"Add a comment",True)
            self.assertEqual(row["syntax"],"passed")
            self.assertIn("Proposed fixture",row["diff"])
            self.assertEqual(row["base_sha"],snap["sha"])
            with self.assertRaises(ValueError):code_lab.downloadable(row["id"])
            with self.assertRaises(ValueError):code_lab.approve(row["id"],"0"*64)
            approved=code_lab.approve(row["id"],row["sha"])
            self.assertEqual(approved["approved"],1)
            candidate=code_lab.downloadable(row["id"])
            self.assertIn("Proposed fixture",candidate["body"])
            self.assertEqual(code_lab.source_snapshot(target)["sha"],snap["sha"])
            with patch.object(code_lab,"source_snapshot",return_value={**snap,"sha":"f"*64}):
                with self.assertRaises(ValueError):code_lab.downloadable(row["id"])
        with self.assertRaises(ValueError):code_lab.run(row["id"],True)

    def test_invalid_proposals_refused(self):
        with patch.object(engine,"infer",return_value=json.dumps({"old":"not in file","new":"new text"})):
            with self.assertRaises(ValueError):code_lab.propose("nexora/typing.py","Change",True)
        self.assertEqual(len(code_lab.status()["files"]),0)

    def test_cloud_execution_refused_and_local_confirmation(self):
        r=code_lab.save("example.py","print(1)\n","program")
        with patch.object(config,"CLOUD",True),patch.dict(os.environ,{"NEXORA_CODE_DOCKER":"1"}),patch.object(code_lab.subprocess,"Popen") as popen:
            with self.assertRaises(ValueError):code_lab.run(r["id"],True,"docker")
            popen.assert_not_called()
        with patch.object(code_lab,"sandbox_exec",return_value=("passed","1\n")) as executor:
            with self.assertRaises(ValueError):code_lab.run(r["id"],False)
            executor.assert_not_called()
            result=code_lab.run(r["id"],True,"docker")
            self.assertEqual(result["output"],"1\n")
            executor.assert_called_once_with(r["body"])
        uploaded=code_lab.save("other.py","print(1)","upload")
        with self.assertRaises(ValueError):code_lab.run(uploaded["id"],True)

    def test_capability_answer_is_real_local_status(self):
        with TestClient(app) as c,patch.object(engine,"infer") as m:
            for q in ("What are the things you can't do?","What are your restrictions?","Can you write your own code?","Can you run arbitrary programs?"):
                r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":q})
                self.assertEqual(r.status_code,200,r.text)
                self.assertEqual(r.json()["mode"],"capabilities",q)
                self.assertIn("Programming Lab",r.json()["answer"])
                self.assertIn("I retain conversation history",r.json()["answer"])
            m.assert_not_called()

    def test_download_only_approved_and_backup(self):
        r=code_lab.save("notes.txt","Private sample in workspace.")
        with TestClient(app) as c:
            backup=c.get("/api/backup",auth=AUTH)
            self.assertTrue(backup.content.startswith(b"SQLite format 3"))
            self.assertIn("Private sample",c.get("/api/code-lab/download/"+r["id"],auth=AUTH).text)

    def test_sandbox_command_and_bounded_output(self):
        class FakeProcess:
            def __init__(self,*args,**kwargs):
                self.stdin=io.BytesIO()
                self.stdout=io.BytesIO(b"X"*(code_lab.MAX_OUTPUT+4096))
                self.returncode=0
            def poll(self):return self.returncode
        with patch.object(code_lab,"docker_enabled",return_value=True),patch.object(code_lab.subprocess,"Popen",side_effect=FakeProcess) as popen,patch.object(code_lab.subprocess,"run") as cleanup:
            result,output=code_lab.sandbox_exec("print(42)")
            self.assertEqual(result,"output limit")
            self.assertEqual(len(output),code_lab.MAX_OUTPUT)
            cmd=popen.call_args.args[0]
            for flag in ("--network=none","--read-only","--cap-drop=ALL","--security-opt=no-new-privileges","--user=65534:65534","--memory=128m","--pids-limit=32","--pull=never"):
                self.assertIn(flag,cmd)
            for denied in ("--privileged","-v","--mount","--network=host","--pid=host"):
                self.assertNotIn(denied,cmd)
            self.assertEqual(cmd[-4:],["python","-I","-B","-"])
            cleanup.assert_called_once()


    def test_safe_python_on_cloud(self):
        from nexora import safe_script
        with patch.object(config,"CLOUD",True),TestClient(app) as c,patch.object(code_lab.subprocess,"Popen") as proc:
            r=code_lab.save("count.py","total=0\nfor i in range(1,6):\n    total += i\nprint(f\"Total: {total}\")\n","program")
            response=c.post("/api/code-lab/run",auth=AUTH,headers=HEAD,json={"id":r["id"],"confirmed":True,"mode":"safe"})
            self.assertEqual(response.status_code,200,response.text)
            self.assertEqual(response.json()["output"],"Total: 15\n")
            self.assertEqual(response.json()["run_status"],"completed")
            proc.assert_not_called()
        for source in ("import os","print(open('secret.txt'))","print((1).__class__)","while True: pass","x=range(1000000)","print('x'*10000000)","for i in range(500):\n for j in range(500):\n  pass"):
            with self.subTest(source=source),self.assertRaises(safe_script.ScriptError):safe_script.run(source)


    def test_chat_explicit_safe_execution(self):
        with TestClient(app) as c,patch.object(engine,"infer") as model,patch.object(code_lab.subprocess,"Popen") as proc:
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"write me a simple python hello world script and run it here"})
            self.assertEqual(r.status_code,200,r.text)
            self.assertIn("Safe Python execution: completed",r.json()["answer"])
            self.assertIn("Hello World!",r.json()["answer"])
            self.assertEqual(r.json()["freshness"],"local")
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"Run Python: print('Hello World')"})
            self.assertIn("Safe Python output:",r.json()["answer"])
            self.assertIn("Hello World",r.json()["answer"])
            model.assert_not_called();proc.assert_not_called()
