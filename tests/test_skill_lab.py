import json,time,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from test_nexora import app,TestClient,AUTH,HEAD
from nexora import config,store,skill_lab,proficiency,languages,engine,native
from tools.import_flores_eval import make_items
class SkillLabTests(unittest.TestCase):
    def setUp(self):
        store.init()
        with store.connect() as c:c.execute("DELETE FROM language_assessments")
        store.set_setting("assessment_usage",{})
        store.set_setting("language_next_kind","human")
        store.set_setting("language_sequence",0)
        self.addCleanup(store.set_setting,"language_sequence",0)
    def test_curated_multiskill_not_mastery(self):
        bank=skill_lab.fixed();self.assertEqual(len(bank),147)
        self.assertEqual(len({r[1] for r in bank if r[1]!="guard"}),45)
        summary=skill_lab.summarize(bank,{})
        self.assertEqual(summary["spa"]["stage"],"untested")
        rows={r[0]:{"result":"passed"} for r in bank if r[1]=="spa"}
        summary=skill_lab.summarize(bank,rows)
        self.assertEqual(summary["spa"]["stage"],"all available samples passed")
        self.assertIn("grammar",summary["spa"]["skills"])
        self.assertNotIn("mastered",str(summary))
    def test_breadth_priority(self):
        bank=skill_lab.fixed()
        first=skill_lab.choose_item(bank,{},time.time())
        recent={first[0]:{"result":"passed","attempted":time.time()}}
        second=skill_lab.choose_item(bank,recent,time.time())
        self.assertNotEqual(first[1],second[1])
    def test_mapped_choices_correct_and_distinct(self):
        e={str(i):"English sentence number "+str(i) for i in range(8)}
        t={str(i):"Target sentence number "+str(i) for i in range(8)}
        items=make_items("spa_Latn",e,t)
        self.assertEqual(len(items),4)
        for variety,skill,q,a in items:
            lines=q.splitlines();self.assertEqual(len(lines),6)
            source=json.loads(lines[1][8:]);correct=json.loads(next(line[3:] for line in lines[2:] if line.startswith(a+": ")))
            self.assertEqual(source.split()[-1],correct.split()[-1])
            self.assertEqual(len(set(lines[2:])),4)
    def test_import_local_only_and_bounded(self):
        with tempfile.TemporaryDirectory() as d,patch.object(config,"DATA",Path(d)),patch.object(config,"CLOUD",False):
            p=Path(d)/"benchmarks/flores.json";p.parent.mkdir()
            p.write_text(json.dumps({"dataset":"openlanguagedata/flores_plus","revision":"a"*40,"items":[["spa_Latn","parallel_reading","Choose a: A or B","A"],["invalid","parallel_reading","malicious","Z"]]}))
            self.assertEqual(len(skill_lab.imported()),1)
            with patch.object(config,"CLOUD",True):self.assertEqual(skill_lab.imported(),())
            with patch.object(proficiency.runtime_mode,"resolve",return_value=("openrouter","free")):self.assertEqual(len(proficiency.case_rows()),147)
    def test_imported_sample_never_uses_cloud_engine(self):
        fixture=("sample","spa","parallel_reading","Choose A","A","flores+")
        with patch.object(proficiency,"allowed",return_value=True),patch.object(proficiency,"model_key",return_value="native/mock"),patch.object(proficiency,"case_rows",return_value=(fixture,)),patch.object(config,"CLOUD",False),patch.object(config,"PROVIDER","native"),patch.object(proficiency.runtime_mode,"resolve",return_value=("native","mock")),patch.object(native,"run",return_value="A") as n,patch.object(engine,"infer") as cloud:
            self.assertEqual(proficiency.cycle()["status"],"passed");n.assert_called_once();cloud.assert_not_called()
    def test_weak_target_focus_periodic(self):
        with store.connect() as c:
            c.execute("UPDATE language_curriculum SET state='queued',attempts=0,next_due=0")
            c.execute("INSERT INTO language_assessments VALUES (?,?,?,?,?)",("mock/model","test","spa","failed",time.time()))
        store.set_setting("language_sequence",3)
        with patch.object(proficiency,"model_key",return_value="mock/model"):
            self.assertEqual(languages.choose(time.time())["id"],"spa")
            store.set_setting("language_sequence",0)
            self.assertEqual(languages.choose(time.time())["id"],"eng")
