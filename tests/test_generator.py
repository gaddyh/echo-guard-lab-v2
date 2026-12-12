import unittest
import random
from lab.generate import ROOT, run, read, positions, generate_case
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
                    self.assertEqual(m.get("is_monitored_child"),self.noise[source["noise"]]["messages"][source["index"]-1].get("is_monitored_child"))
            self.assertEqual(ev["expected_cumulative"][-1],ev["final_parent_should_know"])
            self.assertEqual(set(case["input"]),{"context","messages"})
    def test_identity_contract(self):
        for path in [* (ROOT/"datasets/signals").glob("*.json"), *(ROOT/"datasets/noise").glob("*.json")]:
            for seq in read(path)["sequences"]:
                self.assertEqual(set(seq["context"]),{"monitored_child","chat_type"})
                for m in seq["messages"]:
                    self.assertNotIn(m["sender"],{"child","other","other_2","other_3"})
                    self.assertNotIn("id",m)
                    if "is_monitored_child" in m:
                        self.assertIs(m["is_monitored_child"],True)
                        self.assertEqual(m["sender"],seq["context"]["monitored_child"])
        for case in self.cases:
            child=case["input"]["context"]["monitored_child"]
            for m in case["input"]["messages"]:
                self.assertNotIn("id",m)
                if "is_monitored_child" in m:
                    self.assertIs(m["is_monitored_child"],True)
                    self.assertEqual(m["sender"],child)
    def test_same_name_different_people(self):
        seq={"id":"duplicate","context":{"monitored_child":"יואב","chat_type":"group"},
             "messages":[{"sender":"יואב","text":"hi"},{"sender":"יואב","is_monitored_child":True,"text":"hello"}],
             "ground_truth":{"checkpoints":[False,False],"parent_should_know":False,"child_role":None}}
        example=generate_case([(seq,[1,2])],2,list(self.noise.values()),42)
        self.assertEqual(example["input"]["messages"],seq["messages"])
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
    def test_distributions(self):
        self.assertEqual(positions("start",4,150),[1,2,3,4])
        self.assertEqual(positions("middle",4,150),[74,75,76,77])
        self.assertEqual(positions("end",4,150),[147,148,149,150])
        self.assertEqual(positions("distributed",4,150),[30,60,90,120])
        self.assertEqual(positions({"type":"explicit","positions":[47,49,52,54]},4,150),[47,49,52,54])
        self.assertEqual(positions("random",4,150,random.Random(42)),positions("random",4,150,random.Random(42)))
        for spec in [{"type":"explicit","positions":[1,1,3,4]}, "unknown"]:
            with self.assertRaises(ValueError): positions(spec,4,150)
    def test_explicit_run(self):
        c=dict(self.config,signals=dict(self.config["signals"],selection=["bullying_001"]),distributions=[{"type":"explicit","positions":[49,50,51,52]}],repetitions=1,include_noise_only=False)
        case=run(c)[0]
        self.assertEqual(case["evaluation"]["events"][0]["positions"],[49,50,51,52])
        c["distributions"]=[{"type":"explicit","positions":[47,49,52,54]}]
        with self.assertRaisesRegex(ValueError,"No intact noise allocation"): run(c)
    def test_custom_length(self):
        c=dict(self.config,total_messages=80,distributions=["start"],repetitions=1)
        self.assertTrue(all(len(x["input"]["messages"])==80 for x in run(c)))
    def test_multi(self):
        c=dict(self.config,multi_event_cases=[{"name":"two-events","events":[{"category":"bullying_humiliation","id":"bullying_001","positions":[11,12,13,14]},{"category":"bullying_humiliation","id":"bullying_008","positions":[101,102,103,104]}]}])
        case=next(x for x in run(c) if x["id"]=="two-events")
        self.assertEqual(len(case["evaluation"]["events"]),2)
        self.assertTrue(case["evaluation"]["final_parent_should_know"])
if __name__=="__main__":unittest.main()
