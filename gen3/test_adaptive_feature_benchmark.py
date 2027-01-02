import unittest
import adaptive_feature_benchmark as q
import realworld_benchmark as rw
class AdaptiveTests(unittest.TestCase):
    def test_partition(self):
        _,ys,_=rw.load_data();train,test=rw.split(ys);a,b=q.inner_split(train,ys)
        self.assertEqual(set(a)|set(b),set(train));self.assertFalse(set(a)&set(b));self.assertFalse((set(a)|set(b))&set(test))
        self.assertEqual((a,b),q.inner_split(train,ys))
    def test_rank(self):
        xs=[[k]+[0]*63 for k in range(10) for _ in range(2)];ys=[k for k in range(10) for _ in range(2)]
        rank=q.fisher_rank(xs,ys);self.assertEqual(rank[0],0);self.assertEqual(sorted(rank),list(range(64)))
    def test_extract(self):
        row=[i%17 for i in range(64)];rank=list(reversed(range(64)));f=rw.features(row,10)
        for mode in q.CANDIDATES:self.assertEqual(q.extract(mode,row,10,rank),q.mapped(mode,f,rank),mode)
    def test_margin_tie(self):
        pred,margin=q.predict_margin([0],[[0]]*10);self.assertEqual((pred,margin),(0,0))
    def test_route(self):
        self.assertEqual(q.route_from_cached([(1,.5),(3,.01)],[(2,1),(4,1)],.3),[(1,False),(4,True)])
    def test_model_validation(self):
        import hashlib
        from pathlib import Path
        root=Path(q.__file__).resolve().parent
        payload={"schema":"quenne-adaptive-model-v1","policy":{"base":"raw16","fallback":None,"threshold":0.0},"rank":list(range(64)),"models":{"raw16":[[0]*16 for _ in range(10)]},"source_sha256":{p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in ("adaptive_feature_benchmark.py","realworld_benchmark.py","virtual_engines.py","hypercore.py")}}
        model={"payload":payload,"digest":rw.digest(payload)}
        self.assertEqual(q.predict_user(model,[[0]*64]),[{"prediction":0,"route":"raw16"}])
        with self.assertRaises(ValueError):q.predict_user(model,[[True]*64])
        model["digest"]="bad"
        with self.assertRaises(ValueError):q.predict_user(model,[[0]*64])
    def test_select_respects_floor(self):
        ys=[0,1,2,3];preds={k:[(9,.1)]*4 for k in q.CANDIDATES};preds["raw"]=[(y,.5) for y in ys]
        preds["raw16"]=[(0,.9),(1,.9),(9,0),(9,0)]
        cost={k:100 for k in q.CANDIDATES};cost["raw"]=10;cost["raw16"]=1
        selected,cascade,trials,floor=q.choose_policy(preds,ys,cost)
        self.assertEqual(floor,4);self.assertTrue(selected["eligible"])
        self.assertEqual(selected["base"],"raw16");self.assertEqual(selected["fallback"],"raw")
        self.assertEqual(cascade["fallback_count"],2)
if __name__=="__main__":unittest.main()
