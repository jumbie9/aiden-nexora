import sqlite3,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from test_nexora import app,TestClient,AUTH
from nexora import store,config
class RebrandTests(unittest.TestCase):
    def test_database_migration_preserves_original(self):
        with tempfile.TemporaryDirectory() as d:
            old=Path(d)/"synapse.sqlite3"; new=Path(d)/"nexora.sqlite3"
            c=sqlite3.connect(old);c.execute("CREATE TABLE sentinel(value TEXT)");c.execute("INSERT INTO sentinel VALUES ('old data')");c.commit();c.close()
            with patch.object(store,"DB",new):
                self.assertTrue(store.migrate_legacy_database())
                c=sqlite3.connect(new);self.assertEqual(c.execute("SELECT value FROM sentinel").fetchone()[0],"old data");c.close()
                self.assertTrue(old.exists());self.assertFalse(store.migrate_legacy_database())
    def test_brand_visible_in_interface(self):
        with TestClient(app) as c:
            r=c.get("/",auth=AUTH);self.assertEqual(r.status_code,200)
            self.assertIn("Aiden Aether",r.text)
            self.assertNotIn("Synapse",r.text)
