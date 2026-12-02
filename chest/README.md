# Search a previously checked chest for emergency food

This candidate derives from [the sleep and floating-eye guards](https://github.com/IlyaBolkisev/nethacker/commit/c4ad369946b251de84b3ae13de92406e42103842). On the first five dungeon levels, a hungry lawful female dwarven Valkyrie with at most 100 nutrition in her pack may use a skeleton key on one locked chest underfoot. She must have previously checked that square for traps, and needs enough health, an available inventory slot, and no visible hostiles. She makes one attempt, inspects the contents and takes the most nutritious stack of recognized safe food.

# Protect the dwarven Valkyrie from sleep bites and floating eyes

This candidate targets the lawful female dwarven Valkyrie and derives from [the ration-reserve bot](https://github.com/IlyaBolkisev/nethacker/tree/baf1b1ca9ea4f5f0ef8187c19024d5d635c08738).

Before experience level 7, an adjacent homunculus can put the hero to sleep while another hostile monster attacks. The bot considers engraving Elbereth or waiting on an intact engraving when a second nearby monster has a damaging contact attack and a path into melee range. Known sleep resistance, recent missiles, a pit, impaired identification, and enemies that ignore the engraving suppress this action.

In polymorph, the bot avoids attacking a floating eye while sighted unless it can blind itself safely. Ranged actions, other targets and moving away remain available.

## Inherited pet-feeding strategy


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
