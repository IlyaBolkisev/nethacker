"""Log public decisions around three isolated changes without altering the evaluated bots."""
import gzip
import hashlib
import json
import sys
from collections import deque
from pathlib import Path

from nle import nethack as nh
from nethackers.arena import trajectory
from nethackers.arena.sandbox import AgentClient
from nethackers.arena.seeds import trajectory_spec
from nethackers.contracts.models import Objective

IDENTITY = "val-dwa-law-fem"


def string(value):
    return bytes(value).split(b"\0", 1)[0].decode("latin1").rstrip()


def input_name(action):
    value = nh.ACTIONS[action]
    return {"enum": value.name, "key": int(value)}


def record(seed, arm):
    output = Path("/out") / arm
    output.mkdir()
    spec = trajectory_spec("public", "local", seed)
    objective = Objective(IDENTITY, 1000000, 10000, 120.0, "runtime")
    splits = {}
    peers = {}
    prefix = deque(maxlen=6)
    count = 0
    last_inventory = None

    class RecordingClient(AgentClient):
        def __init__(self, path, **kwargs):
            super().__init__(path, **kwargs)
            if arm == "base":
                for label in ("pick", "pet", "tin"):
                    peers[label] = AgentClient(Path("/bots") / label, **kwargs)

        def reset(self, obs):
            super().reset(obs)
            for peer in peers.values():
                peer.reset(obs)

        def act(self, obs):
            nonlocal count, last_inventory
            action = super().act(obs)
            count += 1
            bl = obs["blstats"].tolist()
            digest = hashlib.blake2b(digest_size=12)
            for key in sorted(obs):
                digest.update(obs[key].tobytes())
            inv = [f"{chr(int(let))} {string(item)}" for let, item in zip(obs["inv_letters"],obs["inv_strs"]) if let]
            row = dict(i=count, obs=digest.hexdigest(), t=bl[20], xy=bl[:2],
                       hp=bl[10:12], dl=bl[12], xl=bl[18], hunger=bl[21],
                       branch=bl[23:25], msg=string(obs["message"]), **input_name(action))
            if inv != last_inventory:
                row["inv"] = inv
                last_inventory = inv
            log.write(json.dumps(row, separators=(",",":"))+"\n")
            for label, peer in list(peers.items()):
                other = peer.act(obs)
                if action != other:
                    splits[label] = dict(seed=seed, control=row, candidate=input_name(other),
                                         inventory=inv, tty=[string(x) for x in obs["tty_chars"]],
                                         misc=obs["misc"].tolist(), before=list(prefix))
                    del peers[label]
                    peer.close()
            prefix.append(row)
            return action

    trajectory.AgentClient = RecordingClient
    try:
        with gzip.open(output/"actions.jsonl.gz","wt",compresslevel=2) as log:
            result = trajectory.run_trajectory(Path("/bots")/arm, spec, objective, IDENTITY)
        (output/"result.json").write_text(json.dumps(result.to_dict(), indent=2))
        if arm == "base":
            for label in peers:
                splits[label] = {"seed":seed, "identical_actions":count}
            (output/"splits.json").write_text(json.dumps(splits, indent=2))
        if result.status != "completed":
            raise RuntimeError(str(result))
        print(arm,seed,result.progress,result.cause_of_death,flush=True)
    finally:
        for peer in peers.values():
            peer.close()

if __name__ == "__main__":
    record(int(sys.argv[1]), sys.argv[2])
