import copy,unittest,math
import multiworkload_intelligence as q
class WorkloadTests(unittest.TestCase):
    def test_equivalent(self):
        for t in q.TASKS:
            for n in q.SIZES:
                values=q.fixture(t,n,123)
                for m in q.METHODS:
                    self.assertTrue(q.acceptable(t,q.max_error(q.execute(t,m,values),q.oracle(t,values))))
    def test_neuro_all_drives(self):
        for n in range(0,101,4):
            values=[min(100,n+i) for i in range(4)]
            for m in q.METHODS:self.assertEqual(q.execute("sustained_event",m,values),q.oracle("sustained_event",values))
    def test_bad_inputs(self):
        for v in ([True]*4,[181]*4,[1]*5): 
            with self.assertRaises(ValueError):q.execute("probability","specialized_cpu",v)
        self.assertEqual(q.max_error([1],[1,2]),math.inf)
    def test_learner_quality_gate(self):
        l=q.Learner()
        for _ in range(q.ROUNDS):
            l.observe("probability:4","general_engine",2,0,"probability")
            l.observe("probability:4","specialized_cpu",1,0,"probability")
        self.assertEqual(l.choose("probability:4"),"specialized_cpu")
        l.observe("probability:4","specialized_cpu",.1,.1,"probability")
        self.assertEqual(l.choose("probability:4"),"general_engine")
        l.observe("probability:4","specialized_cpu",.1,math.inf,"probability")
        l.observe("probability:4","specialized_cpu",.1,0,"probability")
        self.assertEqual(l.choose("probability:4"),"general_engine")
        self.assertIsNone(l.states["probability:4"]["specialized_cpu"]["max_error"])
    def test_profile_freeze(self):
        p=q.calibrate();before=copy.deepcopy(p)
        self.assertEqual(len(p["payload"]["choices"]),8)
        r=q.evaluate(p);self.assertTrue(r["all_selected_correct"]);self.assertEqual(p,before)
        self.assertEqual(r["protocol"]["fixture_overlap"],0)
        x=q.execute_profile(p,"probability",[0,60,90,180]);self.assertTrue(x["quality_pass"])
        p["payload"]["choices"]["probability:4"]="invalid"
        with self.assertRaises(ValueError):q.inspect_profile(p)
if __name__=="__main__":unittest.main()
