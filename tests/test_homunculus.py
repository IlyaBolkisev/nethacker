import unittest
from types import SimpleNamespace

from nhbot.homunculus import sleep_guard_action


def monster(x, name):
    return (0, 7, x, SimpleNamespace(mname=name), 0)


class HomunculusGuardTest(unittest.TestCase):
    def setUp(self):
        # Public Valkyrie episode 6 at T5816, immediately before the sleep bite.
        self.monsters = [monster(33, 'homunculus'), monster(36, 'giant bat')]
        self.agent = SimpleNamespace(
            blstats=SimpleNamespace(x=34, y=7, experience_level=5),
            character=SimpleNamespace(role='val', VALKYRIE='val', prop=SimpleNamespace(
                blind=False, hallu=False, polymorph=False)),
            inventory=SimpleNamespace(engraving_below_me=''),
            global_logic=SimpleNamespace(dive=SimpleNamespace(
                _ignores_elbereth=lambda mon: mon.mname == 'red dragon',
                _melee_ignores_elbereth=lambda mon: mon.mname == 'Angel',
                shot_recently=lambda: False)),
            in_pit=lambda: False, can_engrave=lambda: True)

    def action(self):
        return sleep_guard_action(self.agent, self.monsters)

    def test_write_then_hold_an_intact_ward(self):
        self.assertEqual(self.action(), 'elbereth')
        self.agent.inventory.engraving_below_me = 'Elbereth'
        self.assertEqual(self.action(), 'wait')

    def test_needs_both_threats_at_their_respective_distances(self):
        for monsters in ([monster(33, 'homunculus')], [monster(33, 'homunculus'), monster(37, 'giant bat')],
                         [monster(32, 'homunculus'), monster(36, 'giant bat')],
                         [monster(33, 'jackal'), monster(36, 'giant bat')]):
            with self.subTest(monsters=monsters):
                self.assertIsNone(sleep_guard_action(self.agent, monsters))

    def test_no_protection_against_a_breather_minion_or_recent_missile(self):
        for name in ('red dragon', 'Angel'):
            self.monsters[1] = monster(36, name)
            self.assertIsNone(self.action())
        self.monsters[1] = monster(36, 'giant bat')
        self.agent.global_logic.dive.shot_recently = lambda: True
        self.assertIsNone(self.action())

    def test_unreliable_identification_or_engraving(self):
        for prop in ('blind', 'hallu', 'polymorph'):
            with self.subTest(prop=prop):
                setattr(self.agent.character.prop, prop, True)
                self.assertIsNone(self.action())
                setattr(self.agent.character.prop, prop, False)
        self.agent.can_engrave = lambda: False
        self.assertIsNone(self.action())

    def test_pit_and_faster_valkyrie_keep_their_normal_actions(self):
        self.agent.in_pit = lambda: True
        self.assertIsNone(self.action())
        self.agent.in_pit = lambda: False
        self.agent.blstats.experience_level = 7
        self.assertIsNone(self.action())


if __name__ == '__main__':
    unittest.main()
