"""Use Elbereth to avoid a sleep bite while another monster can strike."""

from .nhmodel.mondata import MONS


# NetHack 3.6.6 monattk.h: claw, bite, kick, butt, touch, sting, hug, engulf, tentacle.
_CONTACT_ATTACKS = frozenset((1, 2, 3, 4, 5, 6, 7, 11, 16))
_WEAPON_ATTACK = 254


def _can_strike(name):
    species = MONS.get(name)
    if species is None:
        return False
    _, speed, _, _, _, attacks = species
    return speed > 0 and any(kind == _WEAPON_ATTACK or (kind in _CONTACT_ATTACKS and dice and sides)
                             for kind, _, dice, sides in attacks)


def sleep_guard_for_melee(agent, monsters, target):
    bl = agent.blstats
    ch = agent.character
    if bl.experience_level >= 7 or len(monsters) < 2 or not ch.is_lawful_dwarven_valkyrie:
        return None
    near = [(y, x, mon) for _, y, x, mon, _ in monsters
            if max(abs(y - bl.y), abs(x - bl.x)) <= 2]
    on_ward = agent.inventory.engraving_below_me.lower() == 'elbereth'
    # Create a ward in place of a swing at the sleeper. An attack on either
    # opponent would also wipe an existing ward, so hold it for that swing.
    sleeper = next(((y, x) for y, x, mon in near if mon.mname == 'homunculus'
                    and max(abs(y - bl.y), abs(x - bl.x)) == 1
                    and (on_ward or (y, x) == target)), None)
    if sleeper is None or ch.prop.blind or ch.prop.hallu or ch.prop.polymorph or agent.in_pit():
        return None
    if ch.intrinsic_sleep_resistance:
        return None
    suit = agent.inventory.items.suit
    if suit is not None and suit.is_unambiguous() and suit.object.name in (
            'orange dragon scales', 'orange dragon scale mail'):
        return None
    dive = agent.global_logic.dive
    if dive.shot_recently() or any(dive._ignores_elbereth(mon) or dive._melee_ignores_elbereth(mon)
                                  for _, _, mon in near):
        return None
    for y, x, mon in near:
        if (y, x) == sleeper or not _can_strike(mon.mname):
            continue
        # A monster two squares away needs a traversable step into melee range.
        # A currently occupied doorway may clear while the hero sleeps.
        if max(abs(y - bl.y), abs(x - bl.x)) == 2 and not any(
                max(abs(y - sy), abs(x - sx)) == 1 and agent.current_level().walkable[sy, sx]
                for sy, sx in agent.neighbors(bl.y, bl.x, shuffle=False)):
            continue
        if on_ward:
            return 'wait'
        if agent.can_engrave():
            return 'elbereth'
        return None
    return None
