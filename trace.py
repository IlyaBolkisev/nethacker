import datetime
import hashlib
import os
import time
import gzip
import json
import sys
from collections import deque
from dataclasses import asdict
from pathlib import Path

from nle import nethack as nh
from nethackers.arena.environment import make_environment
from nethackers.arena.sandbox import AgentClient
from nethackers.arena.seeds import trajectory_spec

def string(value):
    return bytes(value).split(b"\0", 1)[0].decode("latin1").rstrip()

def run(seed, full=False):
    spec = trajectory_spec("public", "local", seed)
    label = os.environ["ARM"]
    sync = Path("/sync")
    (sync/f"ready-{label}").touch()
    deadline = time.monotonic() + 180
    while not (sync/"go").is_file() and time.monotonic()<deadline:
        time.sleep(0.01)
    target = float((sync/"go").read_text())
    time.sleep(max(0, target-time.time()))
    started = time.time()
    env = make_environment(1000000,10000,"wiz-elf-cha-fem")
    client = AgentClient(Path("/sol"),spec.bot_seed,env.action_count,120)
    tail = deque(maxlen=1300)
    stream = gzip.open("/out/full.jsonl.gz","wt",compresslevel=2) if full else None
    try:
        reset = time.time()
        obs = env.reset(spec)
        client.reset(obs)
        for i in range(1,1000001):
            act = client.act(obs)
            key=nh.ACTIONS[act]
            row=dict(i=i,action=key.name,key=int(key),bl=obs["blstats"].tolist(),msg=string(obs["message"]),
                     tty=[string(x) for x in obs["tty_chars"]],
                     inv=[[chr(int(l)),string(v)] for l,v in zip(obs["inv_letters"],obs["inv_strs"]) if l])
            signature = hashlib.blake2b(digest_size=16)
            for name in sorted(obs):
                signature.update(obs[name].tobytes())
            row["obs_blake2b128"] = signature.hexdigest()
            tail.append(row)
            if stream is not None:
                stream.write(json.dumps(row,separators=(",",":"))+"\n")
            obs, _, terminated, truncated = env.step(act)
            if terminated or truncated:
                break
        result=dict(seed=seed,steps=i,arm=label,start_at=started,reset_at=reset,**asdict(env.metrics()))
        out=Path("/out")
        (out/"result.json").write_text(json.dumps(result, indent=2))
        with gzip.open(out/"trace.jsonl.gz","wt") as f:
            for row in tail:
                f.write(json.dumps(row)+"\n")
        print(result)
    finally:
        if stream is not None:
            stream.close()
        client.close()
        env.close()

if __name__ == "__main__":
    run(int(sys.argv[1]), len(sys.argv)>2)
