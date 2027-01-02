import unittest,copy
import realworld_benchmark as q

class RealWorldTests(unittest.TestCase):
    def test_split(self):
        _,labels,_=q.load_data();a,b=q.split(labels)
        self.assertFalse(set(a)&set(b));self.assertEqual(len(a)+len(b),1797)
        self.assertEqual(set(labels[i] for i in b),set(range(10)))
        self.assertEqual((a,b),q.split(labels))
    def test_zero(self):
        f=q.features([0]*64,0)
        self.assertEqual([len(f[k]) for k in q.MODES],[64,16,8,4,4,32])
        self.assertTrue(all(v==0 for group in f.values() for v in group))
    def test_mode_agreement(self):
        row=[i%17 for i in range(64)]
        f=q.features(row,100)
        self.assertEqual(f,{k:q.mode_features(k,row,100) for k in q.MODES})
        self.assertEqual(f,q.features(row,100))
    def test_metrics(self):
        m=q.metrics(list(range(10)),list(range(10)))
        self.assertEqual(m["accuracy"],1)
        self.assertEqual(m["balanced_accuracy"],1)
    def test_receipt_guard(self):
        a={"schema":"quenne-quadra-realworld-v1","version":q.VERSION,"dataset":{"sha256":"x"},
           "protocol":{},"source_sha256":{},"environment":{},"results":[]}
        for mode in q.MODES:
            a["results"].append({"mode":mode,"dimensions":1,"prediction_sha256":"same","confusion_matrix":[],
                "correct":1,"total":1,"accuracy":1,"balanced_accuracy":1,"timing":{"median_ms":1,"p95_ms":1,"samples_ms":[1]*q.REPEATS}})
        self.assertEqual(len(q.compare(a,copy.deepcopy(a))["timings"]),6)
        b=copy.deepcopy(a);b["dataset"]["sha256"]="different"
        with self.assertRaises(ValueError):q.compare(a,b)
        b=copy.deepcopy(a);b["results"][0]["timing"]["median_ms"]=9
        with self.assertRaises(ValueError):q.compare(a,b)
        b=copy.deepcopy(a);b["results"][0]["prediction_sha256"]="different"
        with self.assertRaises(ValueError):q.compare(a,b)
if __name__=="__main__":unittest.main()
