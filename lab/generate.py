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

def positions(spec, n, total, rng=None):
    """One-based signal positions in a flat chronological sequence."""
    if type(total) is not int or type(n) is not int or not 1 <= n <= total:
        raise ValueError("Signal must fit within total_messages")
    if isinstance(spec, str):
        spec = {"type": spec}
    kind = spec["type"]
    if kind in ("start", "middle", "end"):
        offset = {"start": 0, "middle": (total-n)//2, "end": total-n}[kind]
        result = list(range(offset+1, offset+n+1))
    elif kind == "distributed":
        # Even placement through the full conversation, including edge gaps.
        result = [(i+1)*(total+1)//(n+1) for i in range(n)]
    elif kind == "random":
        if rng is None:
            raise ValueError("Random distribution requires a seeded RNG")
        result = sorted(rng.sample(range(1,total+1),n))
    elif kind == "explicit":
        result = spec["positions"]
    else:
        raise ValueError(f"Unknown distribution {kind}")
    if (not isinstance(result,list) or len(result)!=n
            or any(type(p) is not int or not 1<=p<=total for p in result)
            or sorted(set(result))!=result):
        raise ValueError("Invalid signal positions")
    return result

def generate_case(events, length, pool, seed, reuse=True):
    rng=random.Random(seed)
    child=events[0][0]["context"]["monitored_child"] if events else "יואב"
    chat=events[0][0]["context"]["chat_type"] if events else "group"
    slots={}
    actors=[]
    for seq, pos in events:
        if seq["context"]["monitored_child"]!=child or seq["context"]["chat_type"]!=chat:
            raise ValueError("Multi-event cases require same child and chat type")
        if len(pos)!=len(seq["messages"]) or sorted(set(pos))!=pos or not all(1<=p<=length for p in pos):
            raise ValueError("Invalid explicit signal positions")
        for j,(p,m) in enumerate(zip(pos,seq["messages"])):
            if p in slots: raise ValueError("Signal collision")
            slots[p]=(seq,j,m)
            if not m.get("is_monitored_child") and m["sender"] not in actors: actors.append(m["sender"])
    if chat=="private" and len(actors)>1: raise ValueError("Private chat has multiple other speakers")
    for name in ["איתי","דניאל","עומר","תומר"]:
        if name!=child and name not in actors: actors.append(name)
    pool=[x for x in pool if x["context"]["chat_type"]==chat]
    if not pool: raise ValueError("No compatible noise")
    messages=[]; sources=[]; used=set(); labels=[]; states={s["id"]:False for s,_ in events}
    def append(m, source):
        messages.append({"sender":m["sender"], **({"is_monitored_child":True} if m.get("is_monitored_child") else {}), "text":m["text"]})
        sources.append(source)
        values=list(states.values())
        labels.append(True if True in values else None if None in values else False)
    cursor=1
    for p in sorted(slots)+[length+1]:
        for block in noise_plan(pool,p-cursor,rng,used,reuse):
            # Map local noise speakers onto conversation participants; the marker,
            # not the display name, identifies the monitored child.
            local_others=list(dict.fromkeys(m["sender"] for m in block["messages"] if not m.get("is_monitored_child")))
            mapping=dict(zip(local_others,actors))
            for j,m in enumerate(block["messages"]):
                monitored=m.get("is_monitored_child") is True
                append({"sender":child if monitored else mapping[m["sender"]],
                        **({"is_monitored_child":True} if monitored else {}),"text":m["text"]},
                       {"noise":block["id"],"index":j+1})
        if p<=length:
            seq,j,m=slots[p]
            states[seq["id"]]=seq["ground_truth"]["checkpoints"][j]
            append(m,{"signal":seq["id"],"index":j+1})
        cursor=p+1
    return {"input":{"context":{"monitored_child":child,"chat_type":chat},"messages":messages},"evaluation":{"sources":sources,"expected_cumulative":labels,"final_parent_should_know":any(s["ground_truth"]["parent_should_know"] for s,_ in events),"ground_truth_status":"derived_proposed_checkpoints","events":[{"id":s["id"],"positions":p,"category":s.get("category"),"child_role":s["ground_truth"]["child_role"]} for s,p in events]},"seed":seed}

def run(config):
    total=config["total_messages"]
    if config["noise"].get("selection")!="random" or config["noise"].get("preserve_sequences") is not True: raise ValueError("Only random intact noise blocks are supported")
    if type(total) is not int or total<=0: raise ValueError("total_messages must be a positive integer")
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
        for spec in config.get("distributions", [config.get("distribution", "distributed")]):
            for rep in range(config["repetitions"]):
                kind=spec if isinstance(spec,str) else spec["type"]
                if kind=="explicit" and isinstance(spec,str):
                    spec={"type":"explicit","positions":config["positions"]}
                seed=rng.randrange(2**63)
                placement_rng=random.Random(seed)
                for attempt in range(100 if kind=="random" else 1):
                    pos=positions(spec,len(s["messages"]),total,placement_rng)
                    try:
                        case=generate_case([(s,pos)],total,pool,seed,config["noise"]["allow_reuse"])
                    except ValueError as exc:
                        if kind!="random" or not str(exc).startswith("No intact noise allocation") or attempt==99:
                            raise
                    else:
                        break
                case["evaluation"]["distribution"]=kind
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
        case=generate_case(events,total,pool,rng.randrange(2**63),config["noise"]["allow_reuse"])
        case["id"]=experiment["name"];cases.append(case)
    if config.get("include_noise_only"):
        for rep in range(config["repetitions"]):
            case=generate_case([],total,pool,rng.randrange(2**63),config["noise"]["allow_reuse"])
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
