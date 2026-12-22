import json,unittest,os,subprocess
from unittest.mock import patch,Mock
from pathlib import Path
from test_nexora import TestClient,AUTH,HEAD,app
from nexora import config,engine,native
import bootstrap

class NativeTests(unittest.TestCase):
    def test_native_engine(self):
        with patch.object(config,"PROVIDER","native"),patch.object(native,"run",return_value="Local response") as worker:
            self.assertEqual(engine.infer([{"role":"user","content":"test"}]),"Local response")
            worker.assert_called_once()
    def test_native_missing_model(self):
        with patch.object(config,"MODEL","qwen-1.5b"):
            with self.assertRaisesRegex(RuntimeError,"not installed"):native.run("chat",{"messages":[]})
    def test_native_protocol(self):
        with patch.object(config,"MODEL","qwen-1.5b"),patch.object(native,"status",return_value={"ready":True}),patch.object(native.subprocess,"run") as call:
            call.return_value=Mock(returncode=0,stdout=json.dumps({"text":"reply"}))
            self.assertEqual(native.run("chat",{"messages":[{"role":"user","content":"hi"}]}),"reply")
            args,kw=call.call_args
            self.assertIn("native_worker.py",args[0][1])
            self.assertEqual(kw["env"]["HF_HUB_OFFLINE"],"1")
            self.assertEqual(kw["env"]["TRANSFORMERS_OFFLINE"],"1")
            self.assertEqual(kw["timeout"],300)
            call.side_effect=subprocess.TimeoutExpired("worker",300)
            with self.assertRaisesRegex(RuntimeError,"timed out"):native.run("chat",{"messages":[]})
    def test_voice_auth_and_mock(self):
        with TestClient(app) as c,patch.object(config,"PROVIDER","native"),patch.object(native,"run",return_value="Hello Aiden") as run:
            self.assertEqual(c.post("/api/voice/transcribe",content=b"wav").status_code,401)
            self.assertEqual(c.post("/api/voice/transcribe",auth=AUTH,content=b"wav").status_code,403)
            self.assertEqual(c.post("/api/voice/transcribe",auth=AUTH,headers=HEAD,content=b"x"*(1024*1024+1)).status_code,413)
            self.assertEqual(c.post("/api/voice/transcribe",auth=AUTH,headers=HEAD,content=b"wav").json(),{"text":"Hello Aiden"})
            self.assertEqual(run.call_args.args[0],"transcribe")
    def test_portable_path_and_offline(self):
        s={"model":"qwen-1.5b","full":True,"backend":"transformers","offline":True}
        with patch.dict(os.environ,{"OPENROUTER_API_KEY":"test","AETHER_PROVIDER":"openrouter"}):
            env=bootstrap.child_env(s)
            self.assertEqual(env["AETHER_PROVIDER"],"native");self.assertEqual(env["AETHER_IMAGE_PROVIDER"],"local")
            self.assertNotIn("OPENROUTER_API_KEY",env)
            self.assertEqual(env["AETHER_WEB"],"0");self.assertEqual(env["HOST"],"127.0.0.1")
            self.assertEqual(Path(env["AETHER_DATA"]),bootstrap.DATA)
        with patch.object(bootstrap.platform,"node",return_value="first"):a=bootstrap.fingerprint()
        with patch.object(bootstrap.platform,"node",return_value="second"):b=bootstrap.fingerprint()
        self.assertNotEqual(a,b)
    def test_platform_torch(self):
        with patch.object(bootstrap.platform,"system",return_value="Windows"),patch.object(bootstrap.platform,"machine",return_value="AMD64"),patch.object(bootstrap,"has_nvidia",return_value=True):
            self.assertIn("https://download.pytorch.org/whl/cu128",bootstrap.torch_command("python"))
        with patch.object(bootstrap.platform,"system",return_value="Darwin"):
            self.assertNotIn("--index-url",bootstrap.torch_command("python"))
