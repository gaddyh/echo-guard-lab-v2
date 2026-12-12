import argparse
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def noise_plan(pool, length, rng, used, reuse):
    # Exact-length tiling with intact source sequences; fail rather than truncate.
    candidates = list(pool)
    rng.shuffle(candidates)
    def solve(left, available, previous):
        if left == 0:
            return []
        for item in available:
            size = len(item["messages"])
            if size > left or left-size == 1 or item["id"] == previous:
                continue
            rest = solve(left-size, available if reuse else [x for x in available if x != item], item["id"])
            if rest is not None:
                return [item]+rest
        return None
    result=solve(length, [x for x in candidates if reuse or x["id"] not in used], None)
    if result is None:
        raise ValueError(f"No intact noise allocation for gap of {length} messages")
    used.update(x["id"] for x in result)
    return result

def positions(spec, n, size, count):
    total=size*count
    kind=spec["type"]
    if kind=="concentrated":
        w=spec["window"]
        if not 1<=w<=count or n>size: raise ValueError("Invalid concentrated placement")
        offset={"start":0,"middle":(size-n)//2,"end":size-n}[spec["position"]]
        return list(range((w-1)*size+offset+1,(w-1)*size+offset+n+1))
    if kind=="cross_boundary":
        b=spec["boundary"]*size
        if not 0<b<total or n<2: raise ValueError("Invalid boundary")
        return list(range(b-n//2+1,b+1))+list(range(b+1,b+(n-n//2)+1))
    if kind=="distributed":
        windows=spec["windows"]
        if sorted(set(windows))!=windows or not all(1<=w<=count for w in windows): raise ValueError("Invalid windows")
        groups=min(len(windows),n)
        chosen=windows if groups==len(windows) else [windows[round(i*(len(windows)-1)/max(1,groups-1))] for i in range(groups)]
        result=[]
        for i,w in enumerate(chosen):
            k=n//groups+(i<n%groups)
            start=(w-1)*size+(size-k)//2+1
            result.extend(range(start,start+k))
        return result
    if kind=="explicit":
        return spec["positions"]
    raise ValueError(f"Unknown placement {kind}")

def window_views(messages, sizes, labels):
    return {str(size): [{"start":i+1,"end":min(i+size,len(messages)),"expected_cumulative":labels[min(i+size,len(messages))-1]} for i in range(0,len(messages),size)] for size in sizes}

def generate_case(events, length, sizes, pool, seed, reuse=True):
    rng=random.Random(seed)
    child=events[0][0]["monitored_child"] if events else "יואב"
    chat=events[0][0]["chat_type"] if events else "group"
    slots={}
    actors=[]
    for seq, pos in events:
        if seq["monitored_child"]!=child or seq["chat_type"]!=chat:
            raise ValueError("Multi-event cases require same child and chat type")
        if len(pos)!=len(seq["messages"]) or sorted(set(pos))!=pos or not all(1<=p<=length for p in pos):
            raise ValueError("Invalid explicit signal positions")
        for j,(p,m) in enumerate(zip(pos,seq["messages"])):
            if p in slots: raise ValueError("Signal collision")
            slots[p]=(seq,j,m)
            if m["sender"]!=child and m["sender"] not in actors: actors.append(m["sender"])
    if chat=="private" and len(actors)>1: raise ValueError("Private chat has multiple other speakers")
    for name in ["איתי","דניאל","עומר","תומר"]:
        if name!=child and name not in actors: actors.append(name)
    mapping={"child":child,"other":actors[0],"other_2":actors[1],"other_3":actors[2]}
    pool=[x for x in pool if x["chat_type"]==chat]
    if not pool: raise ValueError("No compatible noise")
    messages=[]; sources=[]; used=set(); labels=[]; states={s["id"]:False for s,_ in events}
    def append(m, source):
        messages.append({"sender":m["sender"],"text":m["text"]})
        sources.append(source)
        values=list(states.values())
        labels.append(True if True in values else None if None in values else False)
    cursor=1
    for p in sorted(slots)+[length+1]:
        for block in noise_plan(pool,p-cursor,rng,used,reuse):
            for j,m in enumerate(block["messages"]):
                append({"sender":mapping[m["sender"]],"text":m["text"]},{"noise":block["id"],"index":j+1})
        if p<=length:
            seq,j,m=slots[p]
            states[seq["id"]]=seq["ground_truth"]["checkpoints"][j]
            append(m,{"signal":seq["id"],"index":j+1})
        cursor=p+1
    return {"input":{"monitored_child":child,"chat_type":chat,"messages":messages},"evaluation":{"sources":sources,"expected_cumulative":labels,"final_parent_should_know":any(s["ground_truth"]["parent_should_know"] for s,_ in events),"windows":window_views(messages,sizes,labels),"ground_truth_status":"derived_proposed_checkpoints","events":[{"id":s["id"],"positions":p,"category":s.get("category"),"child_role":s["ground_truth"]["child_role"]} for s,p in events]},"seed":seed}

def run(config):
    c=config["conversation"];size=c["window_size"];count=c["window_count"]
    if config["noise"].get("selection")!="random" or config["noise"].get("preserve_sequences") is not True: raise ValueError("Only random intact noise blocks are supported")
    if min(size,count)<=0: raise ValueError("Positive window dimensions required")
    sizes=config.get("evaluation_window_sizes",[size])
    if any(x<=0 for x in sizes): raise ValueError("Positive evaluation window sizes required")
    pool=read(ROOT/"datasets/noise/clean.json")["sequences"]
    if config["noise"].get("language")=="he":
        pool=[x for x in pool if any("\u0590"<=ch<="\u05ff" for m in x["messages"] for ch in m["text"])]
    data=read(ROOT/"datasets/signals"/(config["signals"]["category"]+".json"))
    sequences=[dict(s,category=data["category"]) for s in data["sequences"] if s["ground_truth"]["parent_should_know"] in config["signals"]["expected"]]
    sequences=[s for s in sequences if s.get("metadata",{}).get("review_status")=="human_approved_final"]
    selected=config["signals"]["selection"]
    if selected!="all": sequences=[s for s in sequences if s["id"] in selected]
    if not sequences: raise ValueError("No signal sequences selected")
    rng=random.Random(config["seed"])
    cases=[]
    for s in sequences:
        for spec in config["placements"]:
            for rep in range(config["repetitions"]):
                pos=positions(spec,len(s["messages"]),size,count)
                case=generate_case([(s,pos)],size*count,sizes,pool,rng.randrange(2**63),config["noise"]["allow_reuse"])
                case["id"]=f'{s["id"]}-{len(cases)+1}'
                cases.append(case)
    # Optional explicit multi-event experiments. Each event points to a source case.
    for experiment in config.get("multi_event_cases", []):
        events=[]
        for event in experiment["events"]:
            dataset=read(ROOT/"datasets/signals"/(event["category"]+".json"))
            matches=[x for x in dataset["sequences"] if x["id"]==event["id"]]
            if len(matches)!=1: raise ValueError("Unknown signal case")
            seq=dict(matches[0],category=dataset["category"])
            if seq.get("metadata",{}).get("review_status")!="human_approved_final":
                raise ValueError("Multi-event experiment requires reviewed final label")
            events.append((seq,event["positions"]))
        if len({seq["id"] for seq,_ in events})!=len(events):
            raise ValueError("Use distinct source case IDs in a multi-event experiment")
        case=generate_case(events,size*count,sizes,pool,rng.randrange(2**63),config["noise"]["allow_reuse"])
        case["id"]=experiment["name"];cases.append(case)
    if config.get("include_noise_only"):
        for rep in range(config["repetitions"]):
            case=generate_case([],size*count,sizes,pool,rng.randrange(2**63),config["noise"]["allow_reuse"])
            case["id"]=f"noise-only-{rep+1}";cases.append(case)
    return cases

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--config",default=str(ROOT/"configs/bullying.json"))
    p.add_argument("--output",default="outputs/scenarios.json")
    args=p.parse_args()
    cases=run(read(args.config))
    out=Path(args.output);out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(cases,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"Generated {len(cases)} cases: {out}")
if __name__=="__main__":main()
