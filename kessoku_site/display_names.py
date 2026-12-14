"""Readable names for catalog items exported from the games.

The exports keep the names the items have inside Roblox Studio (typos, asset-pack
notes, cut-off titles). The site shows a cleaned name and keeps the raw one as the
item's id, so image lookups and selections are unchanged.
"""
from __future__ import annotations

import re

# Names that need more than the generic clean-up below.
OVERRIDES = {
    "Axe1": "Axe",
    "Millitary Armored Truck": "Military Armored Truck",
    "Bank Truck Armored Transport Robbery Money Vehi": "Armored Bank Truck",
    "Truck Tanker Gas Oil Fuel Transport Vehicle Cargo": "Fuel Tanker Truck",
    "MACK LR Chassis Cab (Mack garbage truck)": "Mack LR Garbage Truck",
    "Mercedes Sprinter  Rettungsdients Austria": "Mercedes Sprinter Ambulance",
    "Renault Kangoo Sapeurs-Pompiers (SSSM-SDIS13)": "Renault Kangoo Fire Rescue",
    "2015 Daewoo BC 095E3A Prototype (Big LED back box)": "2015 Daewoo BC 095 Prototype",
    "90s Commercial Light Box Truck LCT3000": "90s Light Box Truck",
    "1996 Daewoo   New": "1996 Daewoo",
    "audi a4": "Audi A4",
    "Mitsubishi l200": "Mitsubishi L200",
}

# Asset-pack notes that are not part of the item's name.
_PACK_NOTES = re.compile(r"\s*\((?:Original Pack|New \d{4})\)", re.IGNORECASE)


def display_name(raw: str) -> str:
    name = OVERRIDES.get(raw)
    if name is None:
        name = _PACK_NOTES.sub("", raw)
    return re.sub(r"\s{2,}", " ", name).strip()
