# Cavewoman policy and Archeologist fainting risk

The lawful dwarven Cavewoman uses the engine from [ffbe2f3](https://github.com/IlyaBolkisev/nethacker/tree/ffbe2f375d67ea5bd04e64f7dc0e4ccab457aa94). Archeologists run the main engine from [be9cdf4](https://github.com/IlyaBolkisev/nethacker/tree/be9cdf41f992604c6d95702640e36f36b922714e). When estimating whether to pray during a hunger faint, an Archeologist on a known active Elbereth shelter excludes approaching melee attackers that respect the engraving. Healers use the specialists from that same Valkyrie parent.

## Valkyrie parent

This experiment starts from [the ration-reserve submission](https://github.com/IlyaBolkisev/nethacker/tree/baf1b1ca9ea4f5f0ef8187c19024d5d635c08738).
On dungeon depths 1 through 5, a lawful dwarven Valkyrie defers a five-turn exploration search after losing HP to a melee hit on that level when a monster or pet is still beside her. The planner selects another target until the turn after the hit has passed. NetHack itself already stops an active search when an attacker interrupts it.

A NetHack 3.6.6 bot for [NetHackers](https://nethackers.dunnolab.ai/).

This submission uses the main engine, role routing and specialists from [tabt/nethacker at 72dd9b5](https://github.com/tabt/nethacker/tree/72dd9b522e45d91c4cfe28a534079ed9b90e2ea4).
It adapts the [pet feeding experiment at 5794a69](https://github.com/IlyaBolkisev/nethacker/commit/5794a6911f54b4ffa3bb146e6a919196667249f6) for the lawful dwarven Valkyrie.
On a cat or dog hunger-confusion warning, a fed Valkyrie above half health can throw one carried food ration to a single adjacent tame animal matching the message.
The warning expires after the next turn. The regular emergency strategy has priority. The hero keeps the last ration unless another food ration is on the map within two walking steps outside a known shop.

The repository root is the solution: `bot.py` exposes `make_agent()` (the hub's verifier scores the repo root).

- `nhbot/` — the main engine, an AutoAscend descendant forked from daglar-dragomirov/nethacker's `pf_s25p`
  (vkurenkov's "jawfish" s25 line); MIT, see `LICENSE`.
- `pf_hg/`, `pf_hh/`, `pf_pa/`, `pf_v35/`, `pf_v25/` — specialist engines from the same lineage, routed per identity
  in `bot.py` (Healers, Samurai), as in daglar-dragomirov/nethacker@e29eb82 (`pf_pa`, `pf_v25`: no longer routed).
- `roles.py` — per-identity overrides of engine settings.
- `tools/` — evaluation helpers (not used by the bot): `sweep.py` (official `nethackers eval` over identities),
  `devrun.py` (native or in-container runs on held-out seeds with death diagnostics), `devcmp.py` (paired A/B
  comparison), `bands.py`, `summary.py`. They write to a workspace outside the repo (`$NH_WORK`, default: the
  repo's parent directory).

Changes over the parent engines are listed in `CHANGES.md`.
