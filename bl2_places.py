"""Borderlands 2 "named locations" achievements: World Traveler and the regional explorers.

The save keeps, in `explored_areas`, the maps whose every named location has been
discovered; nothing finer. So a map either counts or does not, and for one that does not,
the named locations a guide lists for it say where to look.

Maps per achievement: the save library's `bl2_explorer_achievements` (map code -> name).
Named locations per map: segmentnext.com "Borderlands 2 Named Locations Guide"
(https://segmentnext.com/borderlands-2/named-locations); The Highlands - Outwash from
gamerguides.com's World Traveler page. Guides disagree on a few spellings; the game's own
spelling wins when you see it on screen.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List

from borderlands.bl2_explorer_achievements import _BL2_EXPLORER_ACHIEVEMENTS

# Steam API name of each explorer achievement, to show its localized name and state.
STEAM_API = {
    'World Traveler': 'Achievement_28',
    'Arctic Explorer': 'Achievement_24',
    'Urban Explorer': 'Achievement_25',
    'Highlands Explorer': 'Achievement_26',
    'Blight Explorer': 'Achievement_27',
    'Gadabout': 'Achievement_52',
    'Been There': 'Achievement_59',
}

# map code -> named locations to discover there (base game only; DLC maps have no list yet)
NAMED_LOCATIONS: Dict[str, List[str]] = {
    'Ice_P': ['Fishguts Outpost', 'Windbreak Camp', 'Marrowfield', 'The Drydocks', 'Thirty Below',
              'Snowbound Crossroads'],
    'Frost_P': ['The Frostsprings', 'Split Skull Bay', 'Shock Fossil Cavern', 'Happy Pig Motel',
                'Bloodshot Slums'],
    'tundraexpress_p': ['Varkid Ranch', 'Skittering Mound', 'Varkid Ranch Observatory', 'Buzzard Academy',
                        "Tiny Tina's Workshop", 'Ripoff Station', 'Meltwater Crossing',
                        'Mount Molehill Mine', "Old Man Johnson's Farm"],
    'icecanyon_p': ['Frozen Ant Lake', 'Blacktoe Cavern', 'Ashmouth Camp', 'Blisterpus Camp',
                    'Incinerator Camp', 'Firehawk Lair'],
    'Sanctuary_P': ['Crimson Raiders HQ', "Scooter's", 'Marcus Munitions', "Dr. Zed's 24/7 Clinic",
                    "Moxxxi's Bar"],
    'HyperionCity_P': ['The Pits', 'Residential Quarter', 'Orbital Delivery Zone', 'Waterfront District',
                       'Opportunity Square', 'Living Legend Plaza', 'Hyperion Office Complex'],
    'Grass_Lynchwood_P': ['The Grinders', 'Death Row Refinery', 'The Old Mine', 'Main Street',
                          "Gunslinger's Corner"],
    'Grass_P': ['Mercury Induction Station', 'Isotope Reclamation Center', 'Lake Shining Horizons',
                'Frothing Creek Mill', 'Aggregate Acquisition', 'Whispering Riverbed', 'Blake Bridge',
                "Hunter's Bane", 'Overlook', "Old Cranky's Pond"],
    'Grass_Cliffs_P': ['Central Core Supply Dock', 'Control Core Loading Dock', 'Competitor Deferrence Field',
                       "No Man's Land", 'Bloody Knuckle Point', 'Slab Town', 'Broke Face Bridge',
                       'Buzzard Factory'],
    'PandoraPark_P': ['Casa De Mordecai', 'Preserve Dockyard', 'Observation Wing', 'Specimen Maintenance',
                      "Bloodwing's Enclosure"],
    'Ash_P': ['Human Dwelling Place', 'Bruiseboulder Quarry', 'Eridium Extraction Plant', 'Infused Grotto',
              'The Slag Scar', "Grandma's House", 'Slagma Vapor Extraction', 'Slagma Refinery',
              'Mount Hellsfront', "Lover's Leap"],
    'Fyrestone_P': ['Eridium Pump Station 1', 'Eridium Pump Station 2', 'Eridium Pump Station 3',
                    'Hyperion Truth Network', 'Loader Maintenance Depot', 'Transmix Regulator Station'],
    'Stockade_P': ["T.K. Baha's House", 'Hyperion Info Stockyard', 'Fyrestone'],
    'CraterLake_P': ['Main Street Reservoir', "Avie's Camp", "Cramfist's Foundry", 'The Buzzard Nest',
                     'Scalding Remnants', 'Sawtooth Stilts', 'Smoking Guano Grotto'],
    'Glacial_P': ["Claptrap's Place", 'Frostbite Crevasse'],
    'SouthernShelf_P': ["Liar's Berg", 'Gateway Harbor', 'Wreck of the Ice Sickle', 'The Soaring Dragon',
                        'Bandit Freighter'],
    'Cove_P': ['Ice Flows', 'Ebonfloe', 'Blackburn Cove'],
    'Interlude_P': ['Boot Hill', "Ellie's Garage", 'Old Dahlwell Oasis', 'Bug Gulch', "Moonshiner's Shack",
                    "Goose's Roost", 'Hodunk Speedway'],
    'dam_p': ["Rat's Nest", "Satan's Sinkhole"],
    'damtop_p': ['Shrine of the Gunbringer'],
    'TundraTrain_P': ['Snowblind Defile', 'Terminus Plateau'],
    'Fridge_P': ['The Rat Maze', 'Crystal Claw Pit', 'Frigid Cleft', 'The Rakk Cave', 'Icemaw Grotto',
                 'Stalker Hollow'],
    'BanditSlaughter_P': ["Fink's Slaughter Factory"],
    'Luckys_P': ['Ale Wee Cavern'],
    'caverns_p': ['Oozing Discharge', 'Dahl Deep Core 06', 'Rumbling Shore', 'Nether Hive', 'Varkid Ramparts',
                  'Abandoned Mining Site', 'Infested Warehouse', 'Guardian Ruins'],
    'FinalBossAscent_P': ['Guardian Slag Heap', 'Emergency Supply Cache', 'Drift Mouth Access'],
    'Outwash_P': ['Hyperion Extraction Plant', 'Orbital Receiving and Processing'],
}


def progress(explored: Iterable[str]) -> List[Dict[str, Any]]:
    """One entry per explorer achievement: its maps, split into explored and still to finish."""
    seen = set(explored)
    out = []
    for info in _BL2_EXPLORER_ACHIEVEMENTS:
        maps = [{'code': code, 'name': name, 'done': code in seen, 'places': NAMED_LOCATIONS.get(code, [])}
                for code, name in info.code_to_name_map.items()]
        maps.sort(key=lambda m: m['name'].lower())
        out.append({'name': info.name, 'api': STEAM_API.get(info.name), 'maps': maps,
                    'done': sum(m['done'] for m in maps), 'total': len(maps)})
    return out
