import os,subprocess,sys,tempfile,unittest,io,zipfile,json
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from test_nexora import app,TestClient,AUTH,HEAD
from nexora import config,store,gallery,image_studio
from portable_ops import restore_backup
class DeploymentTests(unittest.TestCase):
    def test_cloud_defaults(self):
        with tempfile.TemporaryDirectory() as d:
            env={k:v for k,v in os.environ.items() if not k.startswith(("AETHER_","NEXORA_"))}
            env.update(AETHER_PROFILE="cloud",AETHER_DATA=d,AETHER_PASSWORD="cloud-test-password",AETHER_IMAGES="1")
            code="from nexora import config as c; assert c.PROVIDER=='openrouter' and c.MODEL=='openrouter/free' and not c.IMAGE_ENABLED and not c.BACKGROUND_RESEARCH and c.STORAGE_MODE=='ephemeral'"
            subprocess.run([sys.executable,"-c",code],env=env,check=True)
            del env["AETHER_PASSWORD"]
            proc=subprocess.run([sys.executable,"-c","from nexora import config"],env=env,capture_output=True)
            self.assertNotEqual(proc.returncode,0);self.assertIn(b"AETHER_PASSWORD",proc.stderr)
    def test_cloud_code_and_status(self):
        with TestClient(app) as c,patch.object(config,"CLOUD",True),patch.object(config,"PROFILE","cloud"),patch.object(config,"PROVIDER","openrouter"),patch.dict(os.environ,{"OPENROUTER_API_KEY":"private-test-secret"}):
            r=c.get("/api/status",auth=AUTH);self.assertEqual(r.status_code,200)
            self.assertEqual(r.json()["deployment"]["profile"],"cloud")
            self.assertNotIn("private-test-secret",r.text)
            for path,body in [("test",{}),("apply",{"sha256":"a"*64}),("rollback",{})]:
                self.assertEqual(c.post("/api/"+path,auth=AUTH,headers=HEAD,json=body).status_code,403)
    def test_export_round_trip_and_auth(self):
        with TestClient(app) as c,tempfile.TemporaryDirectory() as d:
            self.assertEqual(c.get("/api/export").status_code,401)
            b=io.BytesIO();Image.new("RGB",(2,2),"red").save(b,format="PNG")
            result=gallery.save(b.getvalue(),"migration-test")
            r=c.get("/api/export",auth=AUTH);self.assertEqual(r.status_code,200,r.text[:200] if r.status_code!=200 else "")
            z=Path(d)/"export.zip";z.write_bytes(r.content)
            with zipfile.ZipFile(z) as f:
                self.assertIsNone(f.testzip());self.assertIn("data/nexora.sqlite3",f.namelist());self.assertIn("data/images/"+result["id"]+".png",f.namelist())
                self.assertFalse(any("password.txt" in n or "private" in n for n in f.namelist()))
            dest=Path(d)/"restored";restore_backup(z,dest)
            self.assertTrue((dest/"images"/(result["id"]+".png")).exists())
    def test_export_busy(self):
        with TestClient(app) as c,patch.object(image_studio,"JOBS",{"test":{"status":"running"}}):
            self.assertEqual(c.get("/api/export",auth=AUTH).status_code,409)
