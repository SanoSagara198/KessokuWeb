"""Build kessoku_site/data/heist_extra_fleet.json: captured vehicles outside the HC_ fleet.

Reads stats from the game's VehicleFleetManifest (sibling HeistCity-CityPlanner checkout).
Colour variants become one entry with several pictures.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT.parent / "HeistCity-CityPlanner/ReplicatedStorage/Modules/Traffic/Shared/VehicleFleetManifest.luau"

CLASSES = {
    "pickup": "Pickup", "van": "Van / delivery", "utility": "Utility", "hyper": "Exotic",
    "supercar": "Exotic", "ems": "Emergency", "fire": "Emergency", "sedan": "Sedan / family",
    "offroad": "SUV / off-road", "suv": "SUV / off-road", "sports": "Sports", "f1": "Formula 1",
    "police": "Police", "swat": "Police",
}
NAMES = {
    "Model": "Ford E-150 Cargo Van", "fxxk5": "Ferrari FXX K", "[UV]Lenco Bearcat": "Lenco Bearcat",
    "Mercedes": "Mercedes F1", "Mclaren MCL36": "McLaren MCL36", "Mclaren MP4/19B": "McLaren MP4/19B",
    "RacingAuthorityCar": "Racing Authority Car", "Brz Chassis with seat and tune": "BRZ Tuner",
    "CarRed": "City Car (red)", "CarWhite": "City Car (white)",
}
VARIANT = re.compile(r"^(.*) \((beige|blue|orange|black|green camo|pink|white camo|white|bronze|aqua|red|green|yellow)\)$")


def main() -> None:
    lines = MANIFEST.read_text(encoding="utf-8").splitlines()
    stats: dict[str, dict[str, str]] = {}
    for line in lines:
        row = {k: a or b for k, a, b in re.findall(r'(\w+)=(?:"([^"]*)"|([\w.]+))', line)}
        if "MaxSpeed" in row:
            stats[row["name"]] = row
    index = json.loads((ROOT / "static/catalog/heist_city/index.json").read_text(encoding="utf-8"))["vehicles"]
    live = json.loads((ROOT / "kessoku_site/data/live_catalogs.json").read_text(encoding="utf-8"))
    shown = {v["id"] for v in live["heist_city"]["vehicles"]}

    cars: dict[str, dict] = {}
    for key in index:
        if key in shown:
            continue
        label = NAMES.get(key, " ".join(key.split()))
        match = VARIANT.match(label)
        name, colour = (match[1], match[2]) if match else (label, None)
        if name not in cars:
            row = stats.get(key)
            car = {"id": key, "name": name, "cls": "Aircraft", "variants": []}
            if row:
                car.update(
                    cls=CLASSES[row["Class"]], rarity=row["Rarity"], seats=int(row["TotalSeats"]),
                    speed=int(row["MaxSpeed"]), accel=int(row["Acceleration"]), brake=int(row["Braking"]),
                    grip=int(row["Grip"]), emergency=row["HasEmergencyLights"] == "true",
                )
            cars[name] = car
        cars[name]["variants"].append({"key": key, "colour": colour})

    out = ROOT / "kessoku_site/data/heist_extra_fleet.json"
    out.write_text(json.dumps(list(cars.values()), indent=1) + "\n", encoding="utf-8")
    print(f"{len(cars)} entries, {sum(len(c['variants']) for c in cars.values())} pictures")


if __name__ == "__main__":
    main()
