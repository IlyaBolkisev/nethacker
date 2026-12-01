"""Match the initial observations of the 15 published games to trajectory IDs."""
import json
import sys
from pathlib import Path

from nethackers.arena.environment import make_environment
from nethackers.arena.seeds import trajectory_spec
from nethackers.hub.objectives import CATALOG

from paired_trace import fingerprint

if __name__ == '__main__':
    spec = CATALOG[sys.argv[1]]
    lookup = {}
    for seed, character in spec.batch:
        env = make_environment(spec.max_steps, spec.no_progress_timeout, character)
        try:
            key = fingerprint(env.reset(trajectory_spec('public', 'local', seed)))
        finally:
            env.close()
        if key in lookup:
            raise ValueError('Two public maps have the same initial observation')
        lookup[key] = seed
    print(json.dumps(lookup, sort_keys=True))
