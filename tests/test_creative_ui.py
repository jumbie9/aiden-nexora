from unittest import TestCase
import re
from test_nexora import app
from nexora.config import ROOT
class CreativeUITests(TestCase):
    def test_creative_ui_ids_and_routes(self):
        html=(ROOT/"static/index.html").read_text()
        js=(ROOT/"static/creative_studio.js").read_text()
        self.assertNotIn("Adult Creative Mode",html)
        self.assertIn("Creative Studio",html)
        self.assertIn("18 or older",html)
        for ident in re.findall(r"\$\('([^']+)'\)",js):
            self.assertIn('id="'+ident+'"',html)
        routes={r.path for r in app.routes}
        for path in re.findall(r"api\('(studio/creative/[^']+)'",js):
            self.assertIn("/api/"+path,routes)
