import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from nhbot.nhmodel.prayer import PrayerModel, TROUBLE_STARVING


class ArcheologistPrayerTests(unittest.TestCase):
    def setUp(self):
        self.agent = Mock()
        self.agent.character = SimpleNamespace(role=0, ARCHEOLOGIST=0)
        self.agent.blstats = SimpleNamespace(hitpoints=3, armor_class=9, depth=2,
                                             experience_level=2, x=10, y=12)
        self.agent.inventory.engraving_below_me = "Elbereth"
        self.agent.current_level.return_value.key.return_value = (0, 2)
        self.dive = self.agent.global_logic.dive
        self.dive._hold_squares = {((0, 2), 12, 10)}
        self.dive.in_gehennom.return_value = False
        self.dive._ignores_elbereth.return_value = False
        self.agent._message_history = []
        self.agent.get_visible_monsters.return_value = [(None, 12, 12, SimpleNamespace(mname="rothe"), None)]
        self.model = PrayerModel.__new__(PrayerModel)
        self.model.agent = self.agent
        self.model.hp_history = []
        self.model.troubles = lambda: (TROUBLE_STARVING, [TROUBLE_STARVING], [])
        self.model.p_answered = lambda timeout: 0.99

    def pray(self):
        return self.model.faint_decision(safe_p=0.9, margin=0.1)[0]

    def test_waits_during_faint_in_known_shelter(self):
        self.assertFalse(self.pray())
        self.assertGreater(self.model.death_probability(turns=8, helpless=False), 0.5)

    def test_ignoring_the_ward_still_counts_as_a_threat(self):
        self.dive._ignores_elbereth.return_value = True
        self.assertTrue(self.pray())

    def test_untracked_smudged_or_ineffective_wards(self):
        self.dive._hold_squares.clear()
        self.assertTrue(self.pray())
        self.dive._hold_squares.add(((0, 2), 12, 10))
        self.agent.inventory.engraving_below_me = "Elber th"
        self.assertTrue(self.pray())
        self.agent.inventory.engraving_below_me = "Elbereth"
        self.dive.in_gehennom.return_value = True
        self.assertTrue(self.pray())

    def test_other_roles_keep_original_prayer(self):
        self.agent.character.role = 1
        self.assertTrue(self.pray())


if __name__ == "__main__":
    unittest.main()
