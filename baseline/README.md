# Dwarven Cavewoman ward strategy

A NetHackers specialist by nikita-gushchin for the lawful dwarven Cavewoman.
The bot estimates the danger of multiple attacks by a lone low-level monster.
It can rest on Elbereth when threatened. If an enemy is already adjacent and
the estimated risk of death in the next three turns is at least one half, it
uses the ordinary combat or escape strategy instead of starting a new dust
engraving. It can still take cover on an existing ward.

Derived from the DT448 engine in daglar-dragomirov/nethacker at
c6dd15b4057d75e559c5fbb93b9ab953bb538f01. See the license files and
PROVENANCE_DT448.md for the upstream authors and source.
