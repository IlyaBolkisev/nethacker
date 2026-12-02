import json
import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from threading import Barrier

from nethackers._image_pins import ARENA_IMAGE
from nethackers.eval.runner import _solution_digest, eval_batch
from nethackers.harness.seeds import dev_spec, validation_spec


def play(seed, identity, spec, source, digest, barrier):
    root = Path(os.environ["RUNNER_TEMP"]) / source
    entry = (seed, identity)
    if entry not in spec.batch or _solution_digest(root) != digest:
        raise ValueError(f"Unexpected seed or source: {seed}, {source}")
    barrier.wait(timeout=45)
    start = datetime.now(UTC).isoformat()
    evidence = eval_batch(root, replace(spec, batch=(entry,)), ARENA_IMAGE,
                          now=start, max_parallel_evals=1)
    result, = evidence.results
    if (evidence.solution_digest != digest or evidence.evaluator_image != ARENA_IMAGE
            or (result.trajectory_id, result.character) != entry):
        raise ValueError(f"Unexpected output: {seed}, {source}")
    print(f"{seed} {source}: {result.status}, {result.progress}, {result.max_depth}", flush=True)
    return evidence.to_dict()


def main():
    manifest = json.loads(Path("manifest.json").read_bytes())
    if manifest["image"] != ARENA_IMAGE:
        raise ValueError("Arena image changed")
    group = int(os.environ["GROUP"])
    pairs = []
    for identity, tier, seed in manifest["groups"][group]:
        if tier == "public":
            spec = dev_spec(identity)
        else:
            start, n = manifest["validation"][identity]
            spec = validation_spec(identity, start=start, n=n)
        sources = list(manifest["sources"].items())
        pair = {}
        for start_at in range(0, len(sources), 2):
            wave = sources[start_at:start_at + 2]
            barrier = Barrier(len(wave))
            with ThreadPoolExecutor(len(wave)) as pool:
                futures = {name: pool.submit(play, seed, identity, spec, name, data["digest"], barrier)
                           for name, data in wave}
                pair.update({name: future.result() for name, future in futures.items()})
        pairs.append({"identity": identity, "tier": tier, "seed": seed, "pair": pair})
    Path(f"pair-{group}.json").write_text(json.dumps(pairs, indent=2) + "\n")


if __name__ == "__main__":
    main()
