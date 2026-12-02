import gzip
import hashlib
import json
import os
import sys
from collections import deque
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path

from nle import nethack as nh
from nethackers.arena.environment import make_environment
from nethackers.arena.sandbox import AgentClient
from nethackers.arena.seeds import trajectory_spec

IDENTITY = "val-dwa-law-fem"


def string(value):
    return bytes(value).split(b"\0", 1)[0].decode("latin1").rstrip()


def key(action):
    entry = nh.ACTIONS[action]
    return [entry.name, int(entry)]


@lru_cache(maxsize=None)
def monster(g):
    if nh.glyph_is_pet(g):
        return None
    if nh.glyph_is_monster(g):
        return nh.permonst(nh.glyph_to_mon(g)).mname
    return None


def visible(obs, radius):
    glyphs = obs["glyphs"]
    x, y = map(int, obs["blstats"][:2])
    detected = []
    top, left = max(0, y-radius), max(0, x-radius)
    for yy,l in enumerate(glyphs[top:y+radius+1, left:x+radius+1], top):
        for xx,g in enumerate(l,left):
            if (xx,yy) != (x,y):
                kind = monster(int(g))
                if kind:
                    detected.append([xx,yy,kind])
    return detected


def adjacent_pet_glyphs(obs):
    x,y=map(int,obs["blstats"][:2])
    glyphs=obs["glyphs"]
    found=[]
    for yy in range(max(y-1,0),min(y+2,len(glyphs))):
        for xx in range(max(x-1,0),min(x+2,len(glyphs[yy]))):
            g=int(glyphs[yy,xx])
            if nh.glyph_is_pet(g):
                found.append([xx,yy,nh.permonst(g-nh.GLYPH_PET_OFF).mname])
    return found


def frame(obs):
    digest = hashlib.blake2b(digest_size=12)
    for name in sorted(obs):
        digest.update(obs[name].tobytes())
    return {"blake2b_96":digest.hexdigest(), "tty":[string(x) for x in obs["tty_chars"]],
            "inventory":[chr(int(k))+" "+string(v) for k,v in zip(obs["inv_letters"],obs["inv_strs"]) if k],
            "visible_within_6":visible(obs,6), "adjacent_pet_glyphs":adjacent_pet_glyphs(obs)}


def run(seed, driver, targets):
    spec = trajectory_spec("public", "local", seed)
    env = make_environment(1_000_000, 10_000, IDENTITY)
    agents = {name: AgentClient(Path("/bots")/name, spec.bot_seed, env.action_count, 120)
              for name in [driver,*targets]}
    path = Path("/out")
    details = {"seed":seed, "driver":driver, "first_difference":{}, "after":{},
               "pythonhashseed":os.environ.get("PYTHONHASHSEED")}
    history = deque(maxlen=13)
    try:
        obs = env.reset(spec)
        # Driver first on every input, as in the normal solo runner.
        for agent in agents.values():
            agent.reset(obs)
        with gzip.open(path/"trace.jsonl.gz","wt",compresslevel=2) as trace:
            for i in range(1,1_000_001):
                act = agents[driver].act(obs)
                bl = obs["blstats"].tolist()
                row = dict(i=i,t=bl[20], xy=bl[:2], hp=bl[10:12], dl=bl[12], xl=bl[18], ac=bl[16], hunger=bl[21],
                           level=bl[23:25], misc=obs["misc"].tolist(), msg=string(obs["message"]),
                           action=key(act), near=visible(obs,3))
                if i == 12211 or (row["t"] == 10500 and row["xy"] == [65,15] and not any(row["misc"])):
                    details.setdefault("checkpoints", {})[str(i)] = {"frame":frame(obs), "driver":row}
                trace.write(json.dumps(row,separators=(",",":"))+"\n")
                for name in targets:
                    if name in details["first_difference"]:
                        if len(details["after"][name])<12:
                            details["after"][name].append(row)
                        continue
                    alt = agents[name].act(obs)
                    if str(i) in details.get("checkpoints", {}):
                        details["checkpoints"][str(i)]["base_action"] = key(alt)
                    if act != alt:
                        details["first_difference"][name] = {
                            "matching_inputs":i-1, "same_observation":frame(obs), "driver":row,
                            "alternative":key(alt),"previous":list(history)}
                        details["after"][name] = []
                        agents.pop(name).close()
                history.append(row)
                obs,_,terminated,truncated=env.step(act)
                if terminated or truncated:
                    break
        for name in targets:
            if name not in details["first_difference"]:
                details["first_difference"][name] = {"identical_inputs":i}
        details["end"] = dict(steps=i,**asdict(env.metrics()))
        details["tail"] = list(history)
        (path/"pair.json").write_text(json.dumps(details,indent=2)+"\n")
        print(seed,driver,[(k,v.get("identical_inputs") or v["matching_inputs"]) for k,v in details["first_difference"].items()],details["end"])
    finally:
        for bot in agents.values():
            bot.close()
        env.close()


if __name__=="__main__":
    run(int(sys.argv[1]),sys.argv[2],sys.argv[3:])
