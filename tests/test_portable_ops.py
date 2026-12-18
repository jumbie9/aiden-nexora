import hashlib,json,sqlite3,tempfile,unittest,zipfile
from pathlib import Path
from portable_ops import session_lock,model_files,write_model_manifest,create_backup,restore_backup

class PortableOpsTests(unittest.TestCase):
    def test_lock(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"lock"
            with session_lock(p):
                with self.assertRaisesRegex(RuntimeError,"already running"):
                    with session_lock(p):pass
            with session_lock(p):pass
    def test_model_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/".ready").write_text("repo")
            for name in ["config.json","tokenizer.json","tokenizer_config.json"]:(p/name).write_text("{}")
            (p/"model.safetensors").write_bytes(b"fake-data-for-test")
            self.assertTrue(model_files(p)[0])
            write_model_manifest(p)
            self.assertTrue(model_files(p,True)[0])
            (p/"model.safetensors").write_bytes(b"fake-data-for-tEst")
            self.assertFalse(model_files(p,True)[0])
            (p/"model.safetensors").unlink()
            self.assertFalse(model_files(p)[0])
    def test_missing_shard(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/".ready").write_text("repo")
            for name in ["config.json","tokenizer.json","tokenizer_config.json"]:(p/name).write_text("{}")
            (p/"model.safetensors.index.json").write_text(json.dumps({"weight_map":{"x":"model-1.safetensors","y":"model-2.safetensors"}}))
            (p/"model-1.safetensors").write_bytes(b"fake-data-for-test")
            self.assertFalse(model_files(p)[0])
    def test_backup_restore(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);data=root/"data";data.mkdir()
            (data/"images").mkdir();(data/"images"/"x.png").write_bytes(b"image")
            (data/"native_models").mkdir();(data/"native_models"/"weights").write_bytes(b"model")
            (data/"hf_cache").mkdir();(data/"hf_cache"/"cachefile").write_text("cache")
            (data/"password.txt").write_text("test-password")
            with sqlite3.connect(data/"nexora.sqlite3") as c:c.execute("create table chat(id int)");c.execute("insert into chat values(42)")
            z=root/"backup.zip";self.assertEqual(create_backup(data,z),3)
            restored=root/"restored";self.assertEqual(restore_backup(z,restored),3)
            self.assertEqual((restored/"images"/"x.png").read_bytes(),b"image")
            with sqlite3.connect(restored/"nexora.sqlite3") as c:self.assertEqual(c.execute("select id from chat").fetchone()[0],42)
            self.assertFalse((restored/"native_models").exists())
            with self.assertRaises(ValueError):restore_backup(z,restored)
            self.assertEqual(create_backup(data,root/"full.zip",True),4)
    def test_reject_corrupt_and_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d)
            for name,checksum in [("data/../escape","a"*64),("data/file","a"*64)]:
                z=r/"bad.zip"
                with zipfile.ZipFile(z,"w") as f:
                    f.writestr(name,b"x");f.writestr("manifest.json",json.dumps({"format":"aiden-backup-1","files":{name:{"size":1,"sha256":checksum}}}))
                with self.assertRaises(ValueError):restore_backup(z,r/"restored")
                self.assertFalse((r/"restored").exists())
                self.assertFalse((r/"escape").exists())
