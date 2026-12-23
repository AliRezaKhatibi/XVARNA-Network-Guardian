import json
import tempfile
import unittest
from pathlib import Path
from research.local_dataset import assemble

class DatasetTests(unittest.TestCase):
    def make(self,p):
        caps=[]
        for i,part in enumerate(("train","validation","test")):
            site=f"site{i}"
            w={"schema":1,"site":site,"minute":10,"flows":1,"orig_bytes":100,"resp_bytes":100}
            (p/f"w{i}").write_text(json.dumps(w)+"\n"+json.dumps({**w,"minute":11})+"\n")
            (p/f"l{i}").write_text(json.dumps({"site":site,"minute":10,"label":"benign"})+"\n")
            caps.append({"capture_id":f"cap{i}","site":site,"partition":part,"windows":f"w{i}","labels":f"l{i}","label_provenance":"fictional analyst fixture","sensor_version":"fixture","start_minute":10,"end_minute":12})
        return {"captures":caps}
    def test_assembly(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);m=self.make(p)
            (p/"manifest").write_text(json.dumps(m))
            r=assemble(p/"manifest",p/"out")
            self.assertEqual(r["partitions"]["train"]["rows"],1);self.assertEqual(r["captures"][0]["unlabeled_excluded"],1)
    def test_site_leakage(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);m=self.make(p);m["captures"][1]["site"]="site0"
            (p/"manifest").write_text(json.dumps(m))
            with self.assertRaises(ValueError):assemble(p/"manifest",p/"out")
