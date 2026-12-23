import importlib.util
import tempfile
import unittest
from pathlib import Path

@unittest.skipUnless(all(importlib.util.find_spec(m) for m in ("numpy","pandas","sklearn")),"optional research dependencies")
class ResearchTests(unittest.TestCase):
    def test_threshold_ties(self):
        import numpy as np
        from research.benchmark import threshold_at_fpr
        scores=np.array([0.,1.,1.,1.,2.,3.]); y=np.array([0,0,0,0,1,1])
        cut=threshold_at_fpr(scores,y,.25)
        self.assertLessEqual(float((scores[y==0]>=cut).mean()),.25)
    def test_conflicts_and_duplicates(self):
        from research.benchmark import read_dataset
        import pandas as pd
        rows=[{"dur":i,"spkts":i+1,"dpkts":i%3,"sbytes":i+3,"dbytes":i+2,"label":i%2} for i in range(1,151)]
        rows += [rows[1], {**rows[2],"label":1-rows[2]["label"]}]
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"data.csv";pd.DataFrame(rows).to_csv(p,index=False)
            frame,splits,audit=read_dataset(p)
            self.assertEqual(audit["conflicting_rows_removed"],2);self.assertEqual(audit["duplicate_rows_removed"],1)
            self.assertEqual(sum(sum(mask) for mask in splits.values()),len(frame))
    def test_external_adapter(self):
        from research.transfer import external_frame
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"c.csv"
            p.write_text(" Flow Duration, Total Fwd Packets, Total Backward Packets, Label\n1000000,2,1,BENIGN\n2000000,1,0,Bot\n")
            f=external_frame(p);self.assertEqual(f.dur.tolist(),[1.,2.]);self.assertEqual(f.label.tolist(),[0,1])
