"""Read-only public observation and selected action log for headless comparisons."""
import base64
from collections import deque
import hashlib
import json
import os

PREFIX = b'@@NHTRACE '
MAX_LINE = 4000  # one atomic write to the shared Linux stderr pipe
_block = bytearray()
_pending = []
_recent = deque(maxlen=12)
_follow = set()
_step = 0


def fingerprint(obs):
    h = hashlib.sha256()
    for key in ('glyphs', 'blstats'):
        h.update(obs[key].tobytes())
    for row in obs['inv_strs']:
        if row[0]:
            h.update(row.tobytes().split(b'\x00', 1)[0] + b'\x00')
    return h.hexdigest()


def _emit(kind, **fields):
    payload = json.dumps(dict(pid=os.getpid(), type=kind, **fields),
                         separators=(',', ':'), default=str).encode()
    if len(payload) + len(PREFIX) + 1 <= MAX_LINE:
        os.write(2, PREFIX + payload + b'\n')
        return
    # Keep sets of inventory strings, records and arbitrary rule details intact.
    key = hashlib.sha256(payload).hexdigest()
    for offset in range(0, len(payload), 2000):
        _emit('part', key=key, offset=offset, size=len(payload),
              data=base64.b64encode(payload[offset:offset+2000]).decode())


def reset(obs):
    global _step
    _step = 0
    _pending.clear()
    _recent.clear()
    _follow.clear()
    _block.clear()
    from nle.nethack import ACTIONS
    _emit('start', fingerprint=fingerprint(obs),
          action_table=[[int(key), getattr(key, 'name', str(key))] for key in ACTIONS])


def rule(name, **fields):
    _pending.append(dict(rule=name, **fields))


def _text(array):
    return array.tobytes().split(b'\x00', 1)[0].decode('latin1').strip()


def _state(obs):
    b = obs['blstats']
    return dict(turn=int(b[20]), depth=int(b[12]), x=int(b[0]), y=int(b[1]),
                hp=int(b[10]), hpmax=int(b[11]), xl=int(b[18]), ac=int(b[16]),
                hunger=int(b[21]), encumbrance=int(b[22]), gold=int(b[13]),
                branch=int(b[23]), dlevel=int(b[24]), conditions=int(b[25]),
                message=_text(obs['message']))


def _flush():
    if _block:
        _emit('actions', end=_step, indices=base64.b64encode(_block).decode())
        _block.clear()


def action(obs, actual_index):
    global _step
    _step += 1
    _block.append(int(actual_index))
    if len(_block) == 512:
        _flush()
    b = obs['blstats']
    turn = int(b[20])
    # Rolling tail covers the last distinct turns, including non-turn commands.
    if not _recent or turn != _recent[-1]['turn']:
        _recent.append(dict(step=_step, index=int(actual_index), **_state(obs)))
    while _pending:
        event = _pending.pop(0)
        _emit('rule', step=_step, index=int(actual_index), event=event,
              state=_state(obs), inventory=[_text(row) for row in obs['inv_strs'] if row[0]])
        _follow.update(_step + offset for offset in (1, 2, 5, 20, 100))
    if _step in _follow:
        _follow.remove(_step)
        _emit('following', step=_step, index=int(actual_index), state=_state(obs))


def close():
    _flush()
    _emit('end', steps=_step, recent=list(_recent))
