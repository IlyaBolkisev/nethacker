import unittest
from unittest.mock import patch

import bot
import roles_dt448


class RoleTransferTests(unittest.TestCase):
    def test_selects_all_three_role_prefixes(self):
        for role in ("arc", "cav", "hea"):
            for identity in (role, f"{role}-gno-neu-fem"):
                with self.subTest(identity=identity):
                    self.assertEqual(bot.route(identity, None), (bot.CAVE_POLICY, False))

    def test_preserves_other_engines(self):
        for identity in ("val-dwa-law-fem", "wiz-elf-cha-fem", None):
            self.assertEqual(bot.route(identity, identity), ("adapter", True))
        for gender, module in (("fem", "adapter_pf_v37"), ("mal", "adapter_pf_vk_s25")):
            identity = f"sam-hum-law-{gender}"
            self.assertEqual(bot.route(identity, identity), (module, False))

    def test_one_reset_without_an_extra_probe(self):
        observation = {"message": b"You are a neutral female gnomish Healer."}
        policy = bot.Bot()
        with patch.object(bot.importlib, "import_module") as load, \
                patch.object(roles_dt448, "apply") as configure, \
                patch.object(bot.roles, "apply") as configure_parent:
            policy.reset(observation)
            load.assert_called_once_with(bot.CAVE_POLICY)
            configure.assert_called_once_with("hea-gno-neu-fem")
            configure_parent.assert_not_called()
            driver = load.return_value.AutoAscendDriver.return_value
            driver.reset.assert_called_once_with(observation)
            self.assertIsNone(policy._probe)
            self.assertIs(policy.act(observation), driver.act.return_value)


if __name__ == "__main__":
    unittest.main()
