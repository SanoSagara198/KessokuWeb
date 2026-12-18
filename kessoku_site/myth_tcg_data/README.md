# Myths website card data

`redesigned.json` contains the bilingual redesigned card designs. `art_assignments.json` maps redesigned IDs to website artwork files by matching the explicit `ArtId` in the Roblox `CivRedesigned_*.luau` definitions against `ArteId` in the archived legacy card sources. These are the assignments present in local Roblox source when this mapping was made; they can differ from a published game. Three assigned cards (GRE-200, GRE-202 and GRE-223) had no corresponding packaged website image.

`history_card_links.json` maps old history figure IDs to redesigned card IDs by matching the old Spanish name, civilization and category, choosing the Basic version where possible. Figures without an exact match keep their captions without a card. These mappings are snapshots and should be reviewed when the source catalog or artwork assignments change.

`matchups.json` is a snapshot of explicitly defined weaknesses, resistances and immunities in the local Roblox redesigned modules. Missing entries are unknown, rather than empty matchups. Retreat costs come from the bilingual redesign database.
