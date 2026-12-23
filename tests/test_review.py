import json
import tempfile
import unittest
from pathlib import Path
from guardian.collector import connect,poll
from guardian.review import export_windows,case_hints,open_readonly,score_recent
from guardian.core import train

class ReviewTests(unittest.TestCase):
    def test_single_source_and_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); db=root/"test.db"
            (root/"zeek").write_text('{"ts":1234,"orig_bytes":9,"resp_bytes":3}\n')
            (root/"warden").write_text('{"ts":1235,"finding":{"event_type":"endpoint:listen","severity":"high"}}\n')
            c=connect(db)
            poll(c,{"sources":[{"id":"z","site":"s","path":str(root/"zeek"),"kind":"zeek"},
                               {"id":"w","site":"s","path":str(root/"warden"),"kind":"warden"}]})
            c.close()
            c=open_readonly(db)
            rows=list(export_windows(c,"z",1200,1260))
            self.assertEqual(len(rows),1);self.assertEqual(rows[0]["flows"],1);self.assertNotIn("label",rows[0])
            fit=train([{"schema":1,"site":"s","minute":m,"flows":1,"orig_bytes":9,"resp_bytes":3,"label":"benign"} for m in range(10)])
            scored=score_recent(c,"z",fit,1500,60,120)
            self.assertEqual(len(scored),1);self.assertFalse(scored[0]["alert"])
            self.assertEqual(score_recent(c,"z",fit,1260,60,120),[])
            cases=list(case_hints(c,1200,1260))
            self.assertEqual(cases[0]["findings"],1)
            self.assertEqual(cases[0]["nearby_flow_observations"],[{"source_id":"z","records":1}])
            with self.assertRaises(ValueError):list(export_windows(c,"w",1200,1260))
            c.close()
