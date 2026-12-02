"""Evaluate one fixed program for a role, a comma-separated identity list or '*'."""

import argparse
import json
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

from nethackers._image_pins import ARENA_IMAGE
from nethackers.contracts.models import Evidence, Objective
from nethackers.eval.runner import _solution_digest, eval_batch
from nethackers.harness.seeds import dev_spec, validation_spec


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("run", "assemble"))
    parser.add_argument("--solution", type=Path, required=True)
    parser.add_argument("--objective", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--parallel", type=int, default=2)
    parser.add_argument("--seed", type=int, help="Evaluate only this public trajectory for each selected identity")
    parser.add_argument("--fresh-start", type=int, help="Use additional local validation seeds starting at this ID")
    parser.add_argument("--fresh-count", type=int, default=15, help="Validation trajectories per selected identity")
    parser.add_argument("--shards", type=Path, help="Directory holding the completed per-trajectory JSON files")
    args = parser.parse_args()
    if args.fresh_start is None:
        spec = dev_spec(args.objective)
    else:
        if args.fresh_start < 15 or args.fresh_count <= 0:
            parser.error("Use positive validation count and ids outside the canonical public range 0–14")
        spec = validation_spec(args.objective, n=args.fresh_count, start=args.fresh_start)
    now = datetime.now(UTC).isoformat()
    if args.mode == "run":
        if args.seed is not None:
            batch = tuple(pair for pair in spec.batch if pair[0] == args.seed)
            if not batch:
                parser.error("Unknown public trajectory")
            spec = replace(spec, batch=batch)
        evidence = eval_batch(args.solution, spec, ARENA_IMAGE, now=now, max_parallel_evals=args.parallel)
    else:
        if not args.shards or args.seed is not None:
            parser.error("Assembly requires --shards containing every public trajectory")
        digest = _solution_digest(args.solution)
        objective = Objective(character=None, seed_set=spec.name, max_steps=spec.max_steps,
                              no_progress_timeout=spec.no_progress_timeout,
                              action_timeout_seconds=spec.action_timeout_seconds)
        results = {}
        for path in sorted(args.shards.glob("seed-*.json")):
            shard = Evidence.from_dict(json.loads(path.read_bytes()))
            if (shard.solution_digest, shard.evaluator_image, shard.tier, shard.objective) != (
                    digest, ARENA_IMAGE, "self-reported", objective):
                raise ValueError(f"{path} belongs to another evaluation")
            for result in shard.results:
                key = (result.trajectory_id, result.character)
                if key in results:
                    raise ValueError(f"Duplicated episode {key}")
                results[key] = result
        if set(results) != set(spec.batch):
            raise ValueError("Incomplete or unexpected public trajectories")
        evidence = Evidence.from_results(solution_digest=digest, objective=objective, evaluator_image=ARENA_IMAGE,
                                         results=[results[key] for key in spec.batch], created_at=now)
    expected = set(spec.batch)
    observed = {(row.trajectory_id, row.character) for row in evidence.results}
    if observed != expected or len(evidence.results) != len(expected):
        raise ValueError("Arena results do not match the requested identities and trajectories")
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(evidence.to_dict(), indent=2) + "\n", encoding="utf-8")
    print(evidence.objective.seed_set, evidence.episodes, evidence.mean_progress, evidence.ascensions)

if __name__ == "__main__":
    main()
