"""Use the opening from a healing prayer to break contact during a dive."""
from .dive_logic import PITS, WET
from .glyph import G
from .known_items import _cheb
from .level import Level
from .strategy import Strategy

ENABLED = False


class PrayerExit:
    def __init__(self, logic):
        self.logic = logic
        self.agent = logic.agent
        self.floor_key = None
        self.floor_turn = -100
        self.trail = []
        self.pending = None
        self.route = ()

    def position(self):
        return int(self.agent.blstats.y), int(self.agent.blstats.x)

    def observe_floor(self):
        """Remember up to four actual moves away from a recently read Elbereth."""
        agent = self.agent
        level = agent.current_level()
        turn = agent.blstats.time
        if not self.logic.dive.diving or level.dungeon_number != Level.DUNGEONS_OF_DOOM:
            self.trail = []
            return
        pos = self.position()
        if self.logic.known._on_elbereth():
            self.floor_key, self.floor_turn, self.trail = level.key(), turn, [pos]
        elif self.trail:
            if level.key() != self.floor_key or turn - self.floor_turn > 12 or pos == self.trail[0]:
                self.trail = []
            elif pos != self.trail[-1]:
                if pos in self.trail:
                    self.trail = self.trail[:self.trail.index(pos) + 1]
                elif len(self.trail) < 5 and _cheb(self.trail[-1], pos) == 1:
                    self.trail.append(pos)
                else:
                    self.trail = []

    def before_prayer(self, history_len):
        self.pending, self.route = None, ()
        agent = self.agent
        bl = agent.blstats
        if self.logic.dive.diving and bl.hitpoints * 4 <= bl.max_hitpoints and \
                not agent.character.prop.polymorph and self.logic.dive._near_hostiles(radius=1):
            self.pending = (agent.current_level().key(), int(bl.time), history_len)
            if self.trail and self.trail[-1] == self.position():
                self.route = tuple(self.trail)

    def _plan(self):
        if self.pending is None:
            return None
        key, start, history = self.pending
        agent = self.agent
        level = agent.current_level()
        bl = agent.blstats
        if level.key() != key or bl.time > start + 10 or agent.character.prop.polymorph:
            self.pending = None
            return None
        if history is not None:
            msgs = ' '.join(agent._message_history[history:] + [agent.message])
            if 'You feel much better' not in msgs.partition('You finish your prayer')[2] or \
                    bl.hitpoints * 4 < 3 * bl.max_hitpoints:
                return None
            adjacent = self.logic.dive._near_hostiles(radius=1)
            if not adjacent:
                self.pending = None
                return None
            known = self.logic.known
            if known._in_scope():
                # The existing guard checks teleport restrictions, shop debt, stalkers and diggable floors.
                for plan in known._candidates(adjacent, 'post-prayer', 0):
                    if plan[0] == 'climb' and level.objects[self.position()] not in G.STAIR_UP:
                        continue
                    if plan[0] in ('read', 'zapself', 'zapdown', 'climb'):
                        return 'escape', plan + ((adjacent, 'post-prayer', 0),)
                    break
        pos = self.position()
        dive = self.logic.dive
        nearby = dive._near_hostiles(radius=3)
        if pos not in self.route or dive.shot_recently() or any(dive._ignores_elbereth(m[3]) for m in nearby):
            self.pending = None
            return None
        index = self.route.index(pos)
        if index == 0:
            if self.logic.known._on_elbereth() and nearby:
                return 'hold', None
        else:
            step = self.route[index - 1]
            terrain = level.objects[step]
            # A recently crossed pit remains passable only as long as levitation is still active.
            safe_terrain = terrain not in G.TRAPS or (terrain in PITS and dive.levitating())
            if safe_terrain and terrain not in WET and level.walkable[step] and \
                    not agent.monster_tracker.monster_mask[step] and \
                    all(_cheb(step, (m[1], m[2])) > 1 for m in nearby):
                return 'step', step
        self.pending = None
        return None

    @Strategy.wrap
    def strategy(self):
        plan = self._plan()
        if plan is None:
            yield False
            return
        yield True
        kind, arg = plan
        self.pending = (*self.pending[:2], None)
        self.agent.log(f'PRAYER EXIT {kind}: {arg if kind == "step" else ""}')
        if kind == 'escape':
            self.pending = None
            self.logic.known._act(arg)
        elif kind == 'hold':
            self.agent.search(1)
        else:
            # Give up if the move is refused, including a panic during the move.
            pending = self.pending
            self.pending = None
            self.agent.move(*arg)
            if self.position() == arg:
                self.pending = pending
