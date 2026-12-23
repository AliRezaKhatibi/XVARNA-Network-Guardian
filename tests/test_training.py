"""Research-specific tests (optional research dependencies)."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

HAS_ML=all(importlib.util.find_spec(m) for m in ("numpy","pandas","sklearn","joblib"))
ROOT=Path(__file__).resolve().parents[1]

class NotebookTests(unittest.TestCase):
    def test_notebooks_parse_and_compile(self):
        notebooks=list((ROOT/"notebooks").glob("*.ipynb"))
        self.assertEqual(len(notebooks),4)
        for nb in notebooks:
            n=json.loads(nb.read_text())
            self.assertEqual(n["nbformat"],4)
            self.assertEqual(len({c["id"] for c in n["cells"]}),len(n["cells"]))
            for c in n["cells"]:
                if c["cell_type"]=="code":
                    self.assertIsNone(c["execution_count"])
                    self.assertEqual(c["outputs"],[])
                    compile("".join(c["source"]),nb.name,"exec")

@unittest.skipUnless(HAS_ML,"install training/requirements.txt")
class TrainingTests(unittest.TestCase):
    def test_gradients_both_gates(self):
        import numpy as np
        from training.fusionnet import FusionNet
        rng=np.random.default_rng(7)
        x=rng.normal(size=(12,5)).astype("float32")
        y=np.arange(12)%2
        for gated in [True,False]:
            m=FusionNet(2,3,width=6,seed=7,gated=gated)
            _,g=m.loss_grad(x,y)
            for k,arr in m.p.items():
                idx=tuple(0 for _ in arr.shape)
                saved=float(arr[idx]);eps=.001
                arr[idx]=saved+eps; hi=m.loss_grad(x,y)[0]
                arr[idx]=saved-eps; lo=m.loss_grad(x,y)[0]
                arr[idx]=saved
                self.assertAlmostEqual((hi-lo)/(2*eps),float(g[k][idx]),delta=.001,msg=k)
    def test_weights_roundtrip_and_shape(self):
        import numpy as np
        from training.fusionnet import FusionNet
        x=np.ones((5,5),np.float32)
        m=FusionNet(2,3,width=6)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"test.npz";m.save(p)
            other=FusionNet.load(p,n_volume=2,n_behavior=3,width=6)
            np.testing.assert_array_equal(m.predict_proba(x),other.predict_proba(x))
            with self.assertRaises(ValueError):FusionNet.load(p,n_volume=2,n_behavior=3,width=7)
            m.p["Wg"][0,0]=float("nan");m.save(p)
            with self.assertRaises(ValueError):FusionNet.load(p,n_volume=2,n_behavior=3,width=6)
    def test_data_group_split_and_training_fitted_preprocessor(self):
        import numpy as np
        import pandas as pd
        from training.data import FEATURES,prepare,transform_rows
        rng=np.random.default_rng(12)
        raw=rng.uniform(0,20,size=(500,len(FEATURES)))
        df=pd.DataFrame(raw,columns=FEATURES);df["label"]=np.arange(500)%2
        df=pd.concat([df,df.iloc[:3],df.iloc[:1].assign(label=1)],ignore_index=True)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"synthetic.csv";df.to_csv(p,index=False)
            partitions,prep,audit=prepare(p,verify=False)
            self.assertFalse(audit["coarse_group_overlap"])
            self.assertEqual(audit["conflicting_rows_removed"],3)
            self.assertEqual(audit["duplicate_rows_removed"],2)
            self.assertEqual(sum(len(y) for x,y in partitions.values()),499)
            np.testing.assert_allclose(partitions["train"][0].mean(axis=0),0,atol=1e-5)
            self.assertEqual(transform_rows(raw[:3],prep).shape,(3,len(FEATURES)))
            with self.assertRaises(ValueError):prepare(p)
    def test_pinned_offline_rejects_mismatch(self):
        from training.fetch_data import ensure,UNSW
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);(p/UNSW).write_text("wrong")
            with self.assertRaises(ValueError):ensure(p,"unsw",offline=True)
    def test_gate_training_decreases_loss(self):
        import numpy as np
        from training.fusionnet import FusionNet
        rng=np.random.default_rng(17)
        x=rng.normal(size=(200,5)).astype("float32");y=(x[:,0]+x[:,4]>0).astype(int)
        m=FusionNet(2,3,width=8)
        before=m.loss_grad(x[:160],y[:160])[0]
        m.fit(x[:160],y[:160],x[160:],y[160:],epochs=30,batch_size=32)
        self.assertLess(m.loss_grad(x[:160],y[:160])[0],before)
