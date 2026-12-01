"""Extract and validate one JSONL per public map against official eval.json."""
import argparse
import base64
from collections import defaultdict
import hashlib
import json
from pathlib import Path


def decode(raw):
    parts = defaultdict(bytearray)
    for line in raw:
        if not line.startswith(b'@@NHTRACE '):
            continue
        row = json.loads(line[len(b'@@NHTRACE '):])
        if row['type'] == 'part':
            key = row['pid'], row['key']
            data = parts[key]
            if len(data) != row['offset']:
                raise ValueError(f'Noncontiguous chunks: {key}')
            data.extend(base64.b64decode(row['data'], validate=True))
            if len(data) < row['size']:
                continue
            if len(data) != row['size'] or hashlib.sha256(data).hexdigest() != row['key']:
                raise ValueError(f'Damaged record: {key}')
            row = json.loads(parts.pop(key))
        yield row
    if parts:
        raise ValueError('Incomplete multipart record')


def extract(log, eval_path, ids_path, output):
    evidence = json.loads(eval_path.read_bytes())
    ids = json.loads(ids_path.read_bytes())
    results = {r['trajectory_id']: r for r in evidence['results']}
    if set(results) != set(range(15)) or set(ids.values()) != set(results):
        raise ValueError('Expected the 15 public trajectory IDs')
    output.mkdir(parents=True, exist_ok=True)
    enabled = {}
    seen = set()
    ends = set()
    counters = defaultdict(int)
    rule_counts = defaultdict(int)
    with log.open('rb') as raw:
        for record in decode(raw):
            pid = record.pop('pid')
            kind = record['type']
            if kind == 'start':
                tid = ids[record['fingerprint']]
                if tid in seen or pid in enabled:
                    raise ValueError('Ambiguous start record')
                enabled[pid] = tid
                seen.add(tid)
                (output / f'{tid:02d}.jsonl').write_text('', encoding='utf8')
            tid = enabled[pid]
            if kind == 'actions':
                counters[tid] += len(base64.b64decode(record['indices'], validate=True))
                if counters[tid] != record['end']:
                    raise ValueError(f'Noncontiguous actions on {tid}')
            elif kind == 'rule':
                rule_counts[tid] += 1
            elif kind == 'end':
                if record['steps'] != counters[tid] or counters[tid] != results[tid]['steps']:
                    raise ValueError(f'Official and recorded action counts disagree on {tid}')
                ends.add(tid)
                del enabled[pid]
            with (output / f'{tid:02d}.jsonl').open('a', encoding='utf8') as dest:
                dest.write(json.dumps(record, separators=(',', ':')) + '\n')
    if seen != set(results) or ends != set(results):
        raise ValueError(f'Missing start/end records for {sorted(set(results) - (seen & ends))}')
    meta = dict(solution_digest=evidence['solution_digest'], evaluator_image=evidence['evaluator_image'],
                objective=evidence['objective'], maps=[
                    dict(trajectory_id=i, steps=counters[i], rule_events=rule_counts[i]) for i in sorted(seen)])
    (output / 'index.json').write_text(json.dumps(meta, indent=2) + '\n', encoding='utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('log', 'eval_path', 'ids_path', 'output'):
        parser.add_argument(key, type=Path)
    extract(**vars(parser.parse_args()))
