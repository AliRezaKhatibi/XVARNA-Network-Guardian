import unittest
from guardian.core import normalize, windows, train, score, evaluate, read_rows
from guardian.demo import demo
from io import StringIO

def sample(minute, n=10, label="benign", site="lab"):
    return {"schema":1,"site":site,"minute":minute,"flows":n,"orig_bytes":n*100,"resp_bytes":n*200,"label":label}

class CoreTests(unittest.TestCase):
    def setUp(self):
        self.model=train([sample(i) for i in range(10)])
    def test_normalize_minimizes(self):
        out=normalize({"ts":20,"orig_bytes":10,"resp_bytes":20,"id.orig_h":"private","payload":"secret"},"zeek","lab")
        self.assertNotIn("id.orig_h",out); self.assertNotIn("payload",out)
    def test_warden(self):
        row=normalize({"ts":40,"finding":{"event_type":"endpoint:listen","severity":"high","summary":"private"}},"warden","lab")
        self.assertEqual(row["kind"],"finding"); self.assertNotIn("summary",row)
        with self.assertRaises(ValueError): list(windows([row]))
    def test_invalid_data(self):
        for v in [None,-1,True,"12"]:
            with self.assertRaises(ValueError): normalize({"ts":1,"orig_bytes":v,"resp_bytes":1},"zeek","lab")
        with self.assertRaises(ValueError): list(read_rows(StringIO("[]")))
    def test_aggregate(self):
        a=normalize({"ts":1,"orig_bytes":10,"resp_bytes":20},"zeek","lab")
        b=normalize({"ts":40,"orig_bytes":5,"resp_bytes":6},"zeek","lab")
        self.assertEqual(list(windows([a,b]))[0]["orig_bytes"],15)
    def test_scoring(self):
        self.assertFalse(score(self.model,sample(12))["alert"])
        self.assertTrue(score(self.model,sample(13,1000,"anomaly"))["alert"])
    def test_no_training_leakage(self):
        with self.assertRaises(ValueError): train([sample(0,label="anomaly")])
        with self.assertRaises(ValueError): score(self.model,sample(8))
        with self.assertRaises(ValueError): score(self.model,sample(20,site="other"))
    def test_evaluate(self):
        result=evaluate(self.model,[sample(12),sample(13,1000,"anomaly")])
        self.assertEqual((result["tp"],result["tn"],result["fp"],result["fn"]),(1,1,0,0))
    def test_model_reject(self):
        model={**self.model,"spread":[0,1,1]}
        with self.assertRaises(ValueError): score(model,sample(20))
    def test_demo(self):
        self.assertEqual(demo()["test"]["n"],80)

if __name__=="__main__":
    unittest.main()
