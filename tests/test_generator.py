import unittest
from lab.generate import ROOT, run, read, positions
class GeneratorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config=read(ROOT/"configs/bullying.json")
        cls.cases=run(cls.config)
        cls.source={s["id"]:s for s in read(ROOT/"datasets/signals/bullying_humiliation.json")["sequences"]}
        cls.noise={s["id"]:s for s in read(ROOT/"datasets/noise/clean.json")["sequences"]}
    def test_count_and_reproducibility(self):
        self.assertEqual(len(self.cases),183)
        self.assertEqual(self.cases,run(self.config))
    def test_inputs_and_provenance(self):
        for case in self.cases:
            msgs=case["input"]["messages"]; ev=case["evaluation"]
            self.assertEqual(len(msgs),150)
            self.assertEqual(len(ev["sources"]),150)
            for source,m in zip(ev["sources"],msgs):
                if "signal" in source:
                    self.assertEqual(m,self.source[source["signal"]]["messages"][source["index"]-1])
                else:
                    self.assertEqual(m["text"],self.noise[source["noise"]]["messages"][source["index"]-1]["text"])
            self.assertEqual(ev["expected_cumulative"][-1],ev["final_parent_should_know"])
            self.assertEqual(set(case["input"]),{"monitored_child","chat_type","messages"})
    def test_intact_noise(self):
        for case in self.cases:
            sources=case["evaluation"]["sources"]
            i=0
            while i<len(sources):
                s=sources[i]
                if "signal" in s:
                    i+=1;continue
                n=len(self.noise[s["noise"]]["messages"])
                self.assertEqual(sources[i:i+n],[{"noise":s["noise"],"index":j+1} for j in range(n)])
                i+=n
    def test_flat_output(self):
        for case in self.cases:
            self.assertNotIn("windows",case["evaluation"])
            self.assertNotIn("windows",case["input"])
            self.assertEqual(len(case["evaluation"]["expected_cumulative"]),len(case["input"]["messages"]))
    def test_cross_boundary(self):
        self.assertEqual(positions({"type":"cross_boundary","boundary":1},4,50,3),[49,50,51,52])
    def test_multi(self):
        c=dict(self.config,multi_event_cases=[{"name":"two-events","events":[{"category":"bullying_humiliation","id":"bullying_001","positions":[11,12,13,14]},{"category":"bullying_humiliation","id":"bullying_008","positions":[101,102,103,104]}]}])
        case=next(x for x in run(c) if x["id"]=="two-events")
        self.assertEqual(len(case["evaluation"]["events"]),2)
        self.assertTrue(case["evaluation"]["final_parent_should_know"])
if __name__=="__main__":unittest.main()
