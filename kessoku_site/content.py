from __future__ import annotations

from .models import (
    Alignment,
    ArchetypeResult,
    DetailBlock,
    DevelopmentUpdate,
    DevlogEntry,
    Game,
    Metric,
    Mode,
    Skill,
    SkillCategory,
    StoryBeat,
    WeaponSpec,
    OperatorSpec,
)


SUPER_SOLDIERS = Game(
    slug="revenants",
    title="REVENANTS",
    category="5V5 TACTICAL SHOOTER / MOBILE-FIRST ARENA",
    tagline="Accessible controls. Competitive depth.",
    pitch=(
        "A mobile-first 5v5 top-down tactical shooter built around movement, three adaptive loadouts, "
        "and physics-driven battlegrounds."
    ),
    long_description=(
        "Revenants pairs accessible 4–6 button controls with deep tactical play across Mobile, PC, Console, and VR. "
        "Read sightlines, engage with a directional firing cone, switch among three prepared loadouts on respawn, "
        "and adapt as movable arena cover evolves during every 4-minute match."
    ),
    accent="#F45338",
    accent_rgb=(244, 83, 56),
    status="PLAYABLE ALPHA",
    features=(
        ("Directional Aiming Cone", "Cone-based automatic firing removes trigger clutter while preserving directional aiming and deliberate fire control."),
        ("Three Adaptive Loadouts", "Combine 15 historical operators, 45 weapons, and tactical gear into three loadouts you can switch on respawn."),
        ("Physics Battlegrounds", "Movable arena objects create fresh cover lines and tactical situations inside familiar maps."),
        ("Match Continuity", "Cross-server matchmaking with AI substitution fills vacant or disconnected slots until returning players resume control."),
        ("Zombie Descent PvE", "Ten-floor cooperative survival mode built on the same combat system against escalating AI waves."),
        ("Fair Play", "No rarity tiers. Every operator, weapon, and upgrade is earnable through gameplay."),
    ),
)

HEIST_CITY = Game(
    slug="heist-city",
    title="HEIST CITY",
    category="SYSTEMIC OPEN WORLD / CRIME + LAW",
    tagline="Every street takes a side.",
    pitch=(
        "A top-down city where traffic, police, criminals and vigilantes occupy the same world. "
        "Drive, chase, hack, investigate and decide what power means when the city pushes back."
    ),
    long_description=(
        "Heist City treats the city as a participant rather than scenery. Traffic density, police response, "
        "civilian behavior, wanted pressure, mission opportunities, evidence, vehicle condition and route choice "
        "all belong to one shared world. The flat rectangular street grid makes pursuit tactics legible: police can "
        "predict, intercept and contain; criminals can create misdirection and exploit mobility; vigilantes can act on "
        "information neither side fully controls. The goal is a systemic crime-and-law sandbox where actions create "
        "understandable consequences instead of isolated scripted reactions."
    ),
    accent="#FFB84D",
    accent_rgb=(255, 184, 77),
    status="CITY SYSTEMS ALPHA",
    features=(
        ("A city with memory", "Wanted pressure, traffic, witnesses, evidence and mission state react to the same server-authored history."),
        ("Systemic pursuit", "Police predict routes, cut across the grid, ram, contain and coordinate instead of following a single breadcrumb trail."),
        ("Physical traffic", "Server-owned vehicle proxies create shared occupancy and collision truth while clients render scalable visual models."),
        ("Three alignments", "Crime, law and vigilantism expose different information, incentives and consequences inside one simulation."),
        ("Progression with utility", "Hacking, combat, driving and intelligence skills change available decisions rather than merely increasing numbers."),
        ("A bounded city", "Autonomous servers simulate a measured population and clear area of responsibility instead of depending on global coordination."),
    ),
)

AURA_TCG = Game(
    slug="aura-tcg",
    title="AURA! TCG",
    category="STRATEGIC TRADING CARD GAME",
    tagline="Every draw shifts the momentum.",
    pitch=(
        "A fast-paced, comic-styled trading card game from Kessoku Games. "
        "Build 40-to-200 card decks across Alpha, Beta, Delta, Chi, Psi, and Omega sets, manage Energy pools, and outplay rivals."
    ),
    long_description=(
        "Aura! TCG brings Kessoku Games' systemic design philosophy to a tactical trading card battlefield. "
        "Combine five distinct Energy colors, Multicolor synergies, Artifacts, and Natural Landscapes across Alpha, Beta, Delta, Chi, Psi, and Omega expansions. "
        "Test opening hands, analyze mana curves, and export decks directly for Roblox."
    ),
    accent="#F43F5E",
    accent_rgb=(244, 63, 94),
    status="PLAYABLE ALPHA",
    features=(
        ("Six expansions", "Alpha, Beta, Delta, Chi, Psi, and Omega card sets plus Core Natural Landscapes with distinct color identities."),
        ("Deckbuilder & curve", "Construct 40–200 card decks with live Energy curve analysis and 4-copy limits."),
        ("Hand simulator", "Draw opening 7-card hands and test mulligans before taking your list into battle."),
        ("Roblox Luau export", "Export validated decks directly to Luau tables compatible with CardDatabase.luau."),
    ),
)


SUPER_MODES = (
    Mode(
        key="arena",
        title="5V5 TACTICAL ARENA",
        strapline="Ten combatants. One authoritative match.",
        player_fantasy=(
            "Enter a compact tactical arena where every movement exposes intent. Win by creating better angles, "
            "protecting team momentum and converting short windows of advantage before the opposing squad resets."
        ),
        description=(
            "The arena mode is designed for repeatable four-minute matches with clear phases, immediate team identity "
            "and decisive overtime. Bots fill empty positions and can assume abandoned roles, but they remain subject to "
            "the same combat and movement rules as human players. The result should feel fast without becoming arbitrary: "
            "players understand why a push succeeded, why a duel was lost and which decision can improve next round."
        ),
        objective=(
            "Control space, preserve combat resources and build a score advantage before the core timer expires. "
            "When regulation ends without resolution, overtime compresses the decision window and forces commitment."
        ),
        facts=("10 Combatants (5v5)", "4-Minute Matches", "AI Slot Continuity", "3 Adaptive Loadouts"),
        metrics=(
            Metric(label="Tempo", value=92),
            Metric(label="Teamplay", value=88),
            Metric(label="Precision", value=84),
            Metric(label="Pressure", value=79),
            Metric(label="Exploration", value=35),
        ),
        loop=(
            StoryBeat(code="01 / DEPLOY", title="Read the opening", description="Identify the first safe lane, the enemy formation and the most valuable early position before both teams fully commit."),
            StoryBeat(code="02 / CONTEST", title="Create local advantage", description="Use focus fire, timing and movement discipline to turn a balanced encounter into a temporary numerical or positional edge."),
            StoryBeat(code="03 / CONVERT", title="Spend momentum", description="Advance only as far as the team can support, convert eliminations into score, and deny the opponent a clean reset."),
            StoryBeat(code="04 / RESET", title="Rebuild the formation", description="Recover ammunition, cooldowns and spacing before the next contact instead of carrying a broken formation into another fight."),
            StoryBeat(code="05 / DECIDE", title="Commit under pressure", description="Use the final regulation or overtime window to make a coordinated decision rather than five disconnected individual plays."),
        ),
        systems=(
            DetailBlock(
                title="Server-sampled combat intent",
                summary="The client communicates intent; it does not report authoritative hits or outcomes.",
                description=(
                    "Combat input is sampled through server-authored actions and resolved inside the fixed simulation. "
                    "Combat stays consistent and fair across Mobile, PC, Console, and VR players."
                ),
                bullets=("No client-authored hit truth", "One validation path for players and bots", "Fixed-step cooldown and reload timing", "Bounded replication of presentation state"),
            ),
            DetailBlock(
                title="Readable tactical camera",
                summary="The camera reveals the decision space without becoming another source of mechanical noise.",
                description=(
                    "The isometric/orbital presentation prioritizes nearby threats, team spacing and movement intention. "
                    "The camera avoids unnecessary vertical pitch and preserves a stable frame of reference on mobile."
                ),
                bullets=("Stable orientation", "Clear edge pressure", "Mobile-safe framing", "Reduced shake and occlusion"),
            ),
            DetailBlock(
                title="Authoritative match lifecycle",
                summary="Every phase has an explicit owner, transition and recovery path.",
                description=(
                    "Loading, countdown, regulation, overtime, finished state, respawn and bot substitution are supervised "
                    "as one match transaction. No client can advance the match or manufacture score state."
                ),
                bullets=("Explicit state machine", "Server-owned timer", "Deterministic overtime", "Bot fill and takeover"),
            ),
        ),
    ),
    Mode(
        key="training",
        title="SOLO BOT COMBAT FACILITY",
        strapline="Private isolation range to drill weapons, aim acquisition, and dodge timings.",
        player_fantasy=(
            "Spawn solo into an isolated training facility running identical server combat netcode. Drill weapon recoil, "
            "practice aim-cone tracking, and refine tactical movement against adaptive bot AI before entering ranked matches."
        ),
        description=(
            "Offline training allows combatants to benchmark weapon TTK, calibrate dodge timings, and test new loadouts "
            "without matchmaking wait times. Currently single-player solo; squad practice will unlock as hub capacity expands."
        ),
        objective=(
            "Master weapon bloom control, test operator talents, and refine movement mechanics against bot AI."
        ),
        facts=("Solo Combat Range", "Identical Server Netcode", "Custom Bot Opponents", "Future Squad Scrims"),
        metrics=(
            Metric(label="Tempo", value=68),
            Metric(label="Teamplay", value=40),
            Metric(label="Precision", value=95),
            Metric(label="Pressure", value=55),
            Metric(label="Exploration", value=80),
        ),
        loop=(
            StoryBeat(code="01 / SPAWN", title="Configure combat test", description="Select any weapon, operator and talent configuration to benchmark live ballistic performance."),
            StoryBeat(code="02 / ENGAGE", title="Drill aim acquisition", description="Test target lock delay, moving spread penalty, and horizontal recoil climb against active targets."),
            StoryBeat(code="03 / EVADE", title="Master tactical dodge", description="Practice breaking incoming fire vectors and repositioning behind hard cover."),
            StoryBeat(code="04 / BENCHMARK", title="Measure damage curves", description="Observe exact damage falloff across distance studs to discover optimal engagement ranges."),
            StoryBeat(code="05 / REFINE", title="Lock your tactical loadout", description="Carry refined muscle memory and loadout synergies straight into the 5v5 PvP arena."),
        ),
        systems=(
            DetailBlock(
                title="Authoritative practice sandbox",
                summary="Runs the exact same simulation loops, hit validation, and cooldown timers as ranked PvP.",
                description="Zero client shortcut physics. Recoil patterns, bullet velocities, and spread recovery match live competition.",
                bullets=("Full 5v5 ruleset", "Practice against AI bots", "No matchmaking delay", "Test all 3 loadouts"),
            ),
        ),
    ),
    Mode(
        key="zombies",
        title="ZOMBIE DESCENT",
        strapline="10-floor escalating subterranean survival gauntlet.",
        player_fantasy=(
            "Descend floor by floor into collapsing infested ruins. Conserve ammunition, prioritize high-threat mutations, "
            "and survive escalating swarms across all 10 floors."
        ),
        description=(
            "Zombie Descent turns the combat engine into a high-pressure survival gauntlet. Encounter 7 mutating enemy archetypes: "
            "Weak shamblers, armored Heavies, agile Haste rushers, ranged Rifle infected, and toxic Gas/Smoke carriers, with punishing "
            "checkpoint Bosses at Floor 5 and Floor 10."
        ),
        objective=(
            "Clear each floor, manage reload downtime, protect escape routes, and survive through Floor 10."
        ),
        facts=("10 Escalating Floors", "7 Mutating Archetypes", "Checkpoint Bosses (F5 & F10)", "Future Squad Co-op"),
        metrics=(
            Metric(label="Tempo", value=76),
            Metric(label="Teamplay", value=94),
            Metric(label="Precision", value=69),
            Metric(label="Pressure", value=96),
            Metric(label="Exploration", value=63),
        ),
        loop=(
            StoryBeat(code="01 / SECURE", title="Establish a temporary line", description="Clear immediate threats, identify escape directions and create enough space for the squad to make deliberate decisions."),
            StoryBeat(code="02 / SCAVENGE", title="Recover capability", description="Acquire ammunition, health and positional knowledge without dispersing beyond the squad's ability to support itself."),
            StoryBeat(code="03 / ESCALATE", title="Absorb the pressure spike", description="Respond to denser or more dangerous enemy composition by changing formation, target priority and movement tempo."),
            StoryBeat(code="04 / RESCUE", title="Protect the run", description="Decide whether to recover a downed ally, contain the threat first or abandon an unsalvageable location before the entire squad collapses."),
            StoryBeat(code="05 / RELOCATE", title="Leave before the city closes", description="Recognize when a position has consumed too many resources and move while a viable route still exists."),
        ),
        systems=(
            DetailBlock(
                title="Shared enemy authority",
                summary="PvE enemies use the same authoritative damage and movement contracts as competitive bots.",
                description=(
                    "Enemy pressure is generated through bounded server-owned work. Target selection, navigation intent, damage, "
                    "status and score remain visible and consistent to the entire squad."
                ),
                bullets=("Bounded spawn budgets", "Shared damage contracts", "Server-owned targeting", "Consistent crowd state"),
            ),
            DetailBlock(
                title="Escalation instead of noise",
                summary="Difficulty grows through tactical composition and pressure timing, not only raw enemy count.",
                description=(
                    "The mode can combine movement denial, rescue pressure, durable enemies and route collapse to create distinct "
                    "encounters while keeping the simulation measurable."
                ),
                bullets=("Composition-driven waves", "Threat-role diversity", "Explicit pressure phases", "Performance-aware density"),
            ),
            DetailBlock(
                title="Run continuity",
                summary="Every encounter changes the resources and options available in the next one.",
                description=(
                    "A successful fight can still be strategically expensive. Health, ammunition, positioning and squad cohesion "
                    "carry forward so the team must judge the cost of every hold and rescue."
                ),
                bullets=("Persistent resource pressure", "Meaningful rescue decisions", "Adaptive support bots", "Shared run score"),
            ),
        ),
    ),
)


ALIGNMENTS = (
    Alignment(
        key="criminal",
        title="CRIMINAL",
        code="UNDERWORLD / 01",
        fantasy="Build a crew that turns mobility, information and nerve into control of the city's illicit economy.",
        description=(
            "The criminal path begins with small jobs and limited leverage. As influence grows, the player must coordinate vehicles, "
            "safe routes, crew roles and timing while the police learn the organization’s habits. Success increases opportunity, but it "
            "also creates a more coherent adversary response: surveillance, targeted containment and pressure on predictable assets."
        ),
        objective="Convert risk into influence without allowing the city to close around the organization.",
        progression=(
            "Progression moves from opportunistic street work to organized operations. The player earns access to more ambitious jobs, "
            "specialized crew capability and stronger logistical options, but becomes easier to identify if the same methods are repeated."
        ),
        methods=("Route manipulation", "Crew coordination", "Vehicle theft and recovery", "Hacking and surveillance disruption", "Misdirection and false trails"),
        consequences=("Escalating wanted pressure", "Evidence accumulation", "Asset exposure", "More coordinated police doctrine", "Rival opportunity and betrayal"),
        accent="#FF764D",
        metrics=(
            Metric(label="Risk", value=94), Metric(label="Control", value=58),
            Metric(label="Mobility", value=88), Metric(label="Intel", value=64),
            Metric(label="Force", value=82),
        ),
        loop=(
            StoryBeat(code="01 / FIND", title="Identify an opportunity", description="Read the city for vulnerable routes, valuable targets and moments when law enforcement capacity is committed elsewhere."),
            StoryBeat(code="02 / PREPARE", title="Shape the operation", description="Choose vehicles, crew functions, escape options and digital interference before the first irreversible action."),
            StoryBeat(code="03 / EXECUTE", title="Create speed and confusion", description="Complete the objective while minimizing unnecessary evidence and preserving at least one viable exit strategy."),
            StoryBeat(code="04 / ESCAPE", title="Break prediction", description="Change route, vehicle or behavior before police convert partial information into containment."),
            StoryBeat(code="05 / CONSOLIDATE", title="Turn profit into influence", description="Invest rewards into capability while managing the exposure created by a growing organization."),
        ),
        systems=(
            DetailBlock(title="Heat and evidence", summary="Visible danger and durable investigative pressure are related but distinct.", description="Immediate wanted pressure governs pursuit intensity. Evidence persists beyond the chase and can make later operations easier to anticipate.", bullets=("Short-term heat", "Long-term evidence", "Witness and camera sources", "Methods become recognizable")),
            DetailBlock(title="Crew as capability", summary="A crew expands what can be attempted, but also increases coordination cost.", description="Drivers, combat specialists, hackers and scouts create new operation shapes. Poor sequencing or unclear roles can make a larger crew less effective than a disciplined small team.", bullets=("Role specialization", "Shared operation state", "Failure propagation", "Recovery and substitution")),
        ),
    ),
    Alignment(
        key="police",
        title="POLICE",
        code="DISPATCH / 02",
        fantasy="Turn incomplete information into coordinated containment while keeping the city moving around the incident.",
        description=(
            "Police gameplay is not a faster version of ordinary traffic AI. Officers must interpret dispatch information, infer likely routes, "
            "choose proportional tactics and coordinate units with different positions. Pursuit can involve ramming and roadblocks, but the best "
            "outcome is a controlled arrest produced by prediction rather than indefinite tail-following."
        ),
        objective="Turn information and positioning into a controlled arrest rather than a chaotic chase.",
        progression=(
            "Progression expands situational awareness and command authority. The player moves from responding to local incidents toward coordinating "
            "multi-unit pursuit, evidence-led investigation and area containment without treating every event as maximum-force combat."
        ),
        methods=("Dispatch interpretation", "Route prediction", "Rolling roadblocks", "Pursuit intervention", "Evidence and witness analysis"),
        consequences=("Civilian risk", "Loss of containment", "Escalation accountability", "Resource displacement", "Public trust and operational legitimacy"),
        accent="#66A8FF",
        metrics=(
            Metric(label="Risk", value=69), Metric(label="Control", value=94),
            Metric(label="Mobility", value=81), Metric(label="Intel", value=90),
            Metric(label="Force", value=76),
        ),
        loop=(
            StoryBeat(code="01 / RECEIVE", title="Interpret the dispatch", description="Separate confirmed facts from uncertainty and understand which nearby units can influence the incident quickly."),
            StoryBeat(code="02 / PREDICT", title="Read the grid", description="Use road geometry, target behavior and traffic conditions to identify likely escape corridors and interception points."),
            StoryBeat(code="03 / POSITION", title="Create containment", description="Assign units to pressure, intercept and block instead of stacking every vehicle behind the suspect."),
            StoryBeat(code="04 / INTERVENE", title="End the movement", description="Choose a proportionate tactic—boxing, roadblock, controlled ram or direct confrontation—when the geometry supports it."),
            StoryBeat(code="05 / RESOLVE", title="Secure the outcome", description="Transition from pursuit to arrest, scene control and evidence preservation without losing world-state continuity."),
        ),
        systems=(
            DetailBlock(title="Predictive pursuit", summary="Police units reason about destination and interception, not only target position.", description="The rectangular city grid allows units to calculate viable cuts, opposing approaches and containment arcs with bounded search costs.", bullets=("Route hypothesis", "Independent unit objectives", "Interception timing", "Fallback pursuit rail")),
            DetailBlock(title="Proportional doctrine", summary="Tactics should reflect threat, evidence and environment.", description="Minor traffic violations should not immediately produce maximum-force response. Violence, organized activity and repeated escape behavior justify stronger containment and specialized units.", bullets=("Threat classification", "Escalation thresholds", "Civilian-risk awareness", "Tactical role assignment")),
        ),
    ),
    Alignment(
        key="vigilante",
        title="VIGILANTE",
        code="UNSANCTIONED / 03",
        fantasy="Operate between law and crime using information, timing and selective intervention rather than institutional power.",
        description=(
            "The vigilante path is defined by asymmetry. The player can investigate criminal activity, expose corruption, interfere with police or criminals, "
            "and redirect events without controlling either institution. Because the role lacks formal protection, success depends on remaining difficult to classify "
            "and on understanding consequences before acting."
        ),
        objective="Use asymmetric knowledge to disrupt both sides without becoming predictable or captured by either.",
        progression=(
            "Progression expands investigative reach, covert access and the ability to manipulate information. Greater capability also creates a clearer signature, "
            "forcing the player to vary methods and decide which interventions justify exposure."
        ),
        methods=("Surveillance and pattern analysis", "Selective hacking", "Anonymous intervention", "Evidence release", "Temporary alliances"),
        consequences=("Loss of anonymity", "Hostility from both factions", "Collateral disruption", "Moral compromise", "Information becoming weaponized"),
        accent="#9DE4B2",
        metrics=(
            Metric(label="Risk", value=86), Metric(label="Control", value=67),
            Metric(label="Mobility", value=91), Metric(label="Intel", value=96),
            Metric(label="Force", value=62),
        ),
        loop=(
            StoryBeat(code="01 / OBSERVE", title="Find the hidden pattern", description="Collect enough context to distinguish a meaningful system from ordinary city noise."),
            StoryBeat(code="02 / VERIFY", title="Test the theory", description="Use surveillance, contact networks or controlled interference to determine whether the suspected relationship is real."),
            StoryBeat(code="03 / CHOOSE", title="Define the intervention", description="Decide who should be protected, exposed, delayed or disrupted and accept that no intervention is neutral."),
            StoryBeat(code="04 / ACT", title="Change the event", description="Use timing and asymmetric access to produce an outcome neither formal faction expected."),
            StoryBeat(code="05 / DISAPPEAR", title="Protect future agency", description="Remove traces, vary methods and preserve enough uncertainty to operate again."),
        ),
        systems=(
            DetailBlock(title="Information asymmetry", summary="The vigilante wins by knowing more at the right moment, not by outgunning every faction.", description="Investigation connects incidents, routes, organizations and evidence so the player can identify leverage invisible to a direct pursuit or heist loop.", bullets=("Pattern recognition", "Cross-faction evidence", "Covert observation", "Selective disclosure")),
            DetailBlock(title="Reputation without a badge", summary="Actions create interpretations among groups that do not fully understand the player.", description="Criminals, police and civilians can react differently to the same intervention. Remaining useful without becoming owned by a faction is a central tension.", bullets=("Multiple reputation lenses", "Uncertain identity", "Conditional cooperation", "Escalating counter-intelligence")),
        ),
    ),
)


SKILL_CATEGORIES = (
    SkillCategory(
        key="hacking",
        title="HACKING",
        summary="Manipulate city infrastructure, surveillance and transactional systems to create time, money or uncertainty.",
        accent="#76F3FF",
        skills=(
            Skill(name="Plate Spoof", tier=1, description="Temporarily reduce the reliability of automated vehicle identification after a clean vehicle change."),
            Skill(name="Signal Priority", tier=1, description="Request a short traffic-light advantage on a selected route without freezing the whole intersection network."),
            Skill(name="ATM Lift", tier=2, description="Extract additional value from compromised terminals while increasing evidence and cooldown pressure."),
            Skill(name="Camera Loop", tier=2, description="Repeat a short surveillance window to obscure one movement corridor for a limited duration."),
            Skill(name="Grid Override", tier=3, description="Coordinate several nearby infrastructure effects as one bounded operation instead of independent hacks."),
            Skill(name="Dispatch Noise", tier=3, description="Inject a plausible competing signal that delays confident police classification without deleting real world state."),
        ),
    ),
    SkillCategory(
        key="combat",
        title="COMBAT",
        summary="Improve control, recovery and decision quality in violent encounters rather than turning the player into a damage sponge.",
        accent="#FF764D",
        skills=(
            Skill(name="Controlled Burst", tier=1, description="Improve weapon stability when firing in disciplined intervals instead of sustained panic fire."),
            Skill(name="Weapon Retention", tier=1, description="Reduce disruption when moving, taking light impact or recovering from close contact."),
            Skill(name="Armor Discipline", tier=2, description="Gain more value from protection by managing exposure and recovery windows correctly."),
            Skill(name="Breach Momentum", tier=2, description="Carry a short initiative advantage through a successful close-range entry or takedown."),
            Skill(name="Quick Recovery", tier=3, description="Return to deliberate control faster after a severe hit without bypassing authoritative status rules."),
            Skill(name="Last Position", tier=3, description="Gain a limited tactical option while critically pressured, designed to create escape or team rescue rather than invulnerability."),
        ),
    ),
    SkillCategory(
        key="driving",
        title="DRIVING",
        summary="Expand control over acceleration, weight transfer, impact and route commitment across ordinary traffic and pursuit conditions.",
        accent="#FFB84D",
        skills=(
            Skill(name="Launch Control", tier=1, description="Convert traction into a cleaner start without granting impossible acceleration."),
            Skill(name="Brake Turn", tier=1, description="Preserve more steering authority during controlled deceleration into sharp city corners."),
            Skill(name="Impact Control", tier=2, description="Reduce loss of control from glancing collisions when the vehicle meets valid stability conditions."),
            Skill(name="Pursuit Read", tier=2, description="Surface clearer information about likely interception pressure and dangerous route commitment."),
            Skill(name="Vehicle Recovery", tier=3, description="Recover from spins or curb impacts more effectively while preserving physical consequence."),
            Skill(name="Escape Line", tier=3, description="Identify a temporary high-value route through traffic based on current world state rather than a scripted shortcut."),
        ),
    ),
    SkillCategory(
        key="intelligence",
        title="INTELLIGENCE",
        summary="Turn observation into prediction by connecting people, places, vehicles, incidents and evidence.",
        accent="#9DE4B2",
        skills=(
            Skill(name="Street Memory", tier=1, description="Retain clearer knowledge of recently observed vehicles, routes and recurring activity."),
            Skill(name="Threat Read", tier=1, description="Recognize stronger indicators of immediate danger before an encounter becomes fully committed."),
            Skill(name="Evidence Sense", tier=2, description="Identify which traces are likely to matter to police, criminals or future investigations."),
            Skill(name="Network Map", tier=2, description="Connect repeated contacts and locations into a visible relationship model."),
            Skill(name="False Trail", tier=3, description="Create a believable alternate interpretation by combining several consistent signals rather than erasing evidence."),
            Skill(name="Mastermind", tier=3, description="Preview the likely second-order consequences of a complex operation before confirming the plan."),
        ),
    ),
)


STUDIO_PRINCIPLES = (
    ("SERVER OWNS TRUTH", "Clients render state and send intent. Damage, vehicles, score, sessions and world consequences remain authoritative."),
    ("SYSTEMS SHARE RULES", "Players, bots, traffic and world actors use the same simulation contracts instead of parallel convenience implementations."),
    ("WORK STAYS BOUNDED", "Every server has measurable populations, budgets and responsibilities that remain autonomous under concurrency."),
    ("CLARITY BEATS NOISE", "Presentation exists to reveal danger, opportunity and consequence rather than hide weak decisions behind spectacle."),
    ("FAILURE MUST RECOVER", "Lifecycle ownership, supervision and truthful retry are part of the architecture rather than emergency patches."),
    ("SCALE IS MULTIPLICATION", "Growth comes from many stable autonomous servers, not one unbounded process pretending to serve everyone."),
)


DEVELOPMENT_UPDATES = (
    DevelopmentUpdate(state="ACTIVE", project="SUPER SOLDIERS", title="Authority beta", description="Move combat, bots, match lifecycle and input onto fixed server-owned simulation rails."),
    DevelopmentUpdate(state="ACTIVE", project="HEIST CITY", title="Physical traffic", description="Create shared physical vehicle truth while preserving scalable client rendering and pooling."),
    DevelopmentUpdate(state="NEXT", project="HEIST CITY", title="Pursuit intelligence", description="Expand predictive interception, containment roles, reckless tactics and recovery behavior on the city grid."),
    DevelopmentUpdate(state="PLANNED", project="KESSOKU", title="Public media pass", description="Replace procedural art direction with approved screenshots, logos, key art and short gameplay loops."),
)


WEAPONS = (
    WeaponSpec(
        key="ak-47",
        name="AK-47 ASSAULT RIFLE",
        role="Main Firearm / Tactical Assault",
        caliber="7.62x39mm Authored",
        rpm=600,
        mag_size=30,
        reload_sec=2.0,
        base_damage=300.0,
        head_mult=1.75,
        optimal_range=40,
        max_range=100,
        recoil_vert=0.9,
        recoil_horiz=0.7,
        description="Hard-hitting tactical assault rifle. Heavy stopping power with controllable recoil cadence. The frontline workhorse.",
    ),
    WeaponSpec(
        key="m416",
        name="M416 CARBINE",
        role="Main Firearm / Precision Automatic",
        caliber="5.56x45mm Authored",
        rpm=660,
        mag_size=30,
        reload_sec=1.9,
        base_damage=270.0,
        head_mult=1.80,
        optimal_range=45,
        max_range=100,
        recoil_vert=0.6,
        recoil_horiz=0.4,
        description="Exceptional stability and tight moving spread. Allows precise suppression and swift target switching while strafing.",
    ),
    WeaponSpec(
        key="spas-12",
        name="SPAS-12 COMBAT SHOTGUN",
        role="Main Firearm / CQB Breaching",
        caliber="12-Gauge Buckshot",
        rpm=600,
        mag_size=12,
        reload_sec=2.4,
        base_damage=3000.0,
        head_mult=1.30,
        optimal_range=15,
        max_range=40,
        recoil_vert=1.8,
        recoil_horiz=0.9,
        description="Devastating point-blank stopping power. Multi-pellet spread punishes tight corners and breaches defensive lines.",
    ),
    WeaponSpec(
        key="m200",
        name="M200 INTERVENTION",
        role="Main Firearm / Anti-Materiel Sniper",
        caliber=".408 CheyTac",
        rpm=60,
        mag_size=12,
        reload_sec=2.8,
        base_damage=3000.0,
        head_mult=2.50,
        optimal_range=75,
        max_range=100,
        recoil_vert=2.5,
        recoil_horiz=0.3,
        description="High-caliber precision rifle delivering extreme lane denial. One-shot elimination potential against exposed combatants.",
    ),
    WeaponSpec(
        key="m134",
        name="M134 ROTARY MINIGUN",
        role="Main Firearm / Heavy Suppression",
        caliber="7.62mm Sustained",
        rpm=900,
        mag_size=100,
        reload_sec=3.5,
        base_damage=400.0,
        head_mult=1.50,
        optimal_range=35,
        max_range=95,
        recoil_vert=1.2,
        recoil_horiz=1.1,
        description="Massive 100-round continuous suppression. Melts heavy targets and halts incoming zombie swarms in their tracks.",
    ),
    WeaponSpec(
        key="katana",
        name="SHADOW KATANA",
        role="Secondary / High-Mobility Melee",
        caliber="Carbon Steel Edge",
        rpm=120,
        mag_size=1,
        reload_sec=0.1,
        base_damage=1500.0,
        head_mult=1.60,
        optimal_range=5,
        max_range=7,
        recoil_vert=0.1,
        recoil_horiz=0.1,
        description="Silent close-quarters lethal blade. Grants agile flanking speed and instant ambush elimination behind enemy lines.",
    ),
)


DEVLOG_ENTRIES = (
    DevlogEntry(
        version="v0.8.4",
        date="AUG 2026",
        category="COMBAT",
        title="Cross-Server Matchmaking & AI Continuity",
        summary="Connected the Main Menu player hub to reserved 5v5 Battlefield Arena matches with seamless AI fill.",
        highlights=(
            "Solo players and squads enqueue together from the Main Menu hub.",
            "AI combatants fill vacant or disconnected slots without interrupting match flow.",
            "Disconnected players can rejoin active matches and resume control.",
        ),
    ),
    DevlogEntry(
        version="v0.8.2",
        date="JUL 2026",
        category="COMBAT",
        title="Capsule Hitbox Validation & Mobile Thumb-Zone Restructure",
        summary="Refined character collision geometry into multi-segmented capsules for precise limbs, torso, and head detection.",
        highlights=(
            "Independent limb damage multipliers (Head 1.75x, Torso 1.0x, Limbs 0.75x).",
            "Added touch control deadzone calibration for mobile tablet players.",
            "Streamlined visual reload and ability cooldown indicators in the HUD.",
        ),
    ),
    DevlogEntry(
        version="v0.7.9",
        date="JUN 2026",
        category="TRAFFIC AI",
        title="Top-Down Interception Vectoring & Grid Pathfinding",
        summary="Replaced linear pursuit breadcrumbs in Heist City with multi-agent predictive corridor zoning.",
        highlights=(
            "Police patrol units now calculate intercept vectors based on target speed and turning angles.",
            "Added dynamic roadblock barricades at high-probability street intersections.",
            "Autonomous traffic flow reroutes around active collision and pursuit sectors.",
        ),
    ),
    DevlogEntry(
        version="v0.7.5",
        date="MAY 2026",
        category="BALANCE",
        title="Recoil Reset Decay & Armor Degradation Rules",
        summary="Standardized weapon recoil reset times and introduced tiered body armor durability depletion.",
        highlights=(
            "First-shot accuracy reset window reduced by 15% across all tactical carbines.",
            "Armor durability now absorbs 40% kinetic impact before shattering.",
            "Zombie swarm composition now scales dynamically with remaining barricade integrity.",
        ),
    ),
    DevlogEntry(
        version="v0.7.1",
        date="APR 2026",
        category="MOBILE UI",
        title="Dynamic Touch Layout Scaling & High-Contrast Silhouettes",
        summary="Optimized visual readability for low-end mobile devices with adaptive rendering budgets.",
        highlights=(
            "High-contrast outline shaders for enemy combatants at distances >30m.",
            "Adjustable on-screen action button opacity and scale presets.",
            "Maintained 60 FPS performance on target mobile devices.",
        ),
    ),
)


ARCHETYPES = {
    "hacking": ArchetypeResult(
        name="CYBER INFILTRATOR",
        title="Network & Grid Specialist",
        description="Dominates urban infrastructure, disables traffic signals, and loops security feeds to control engagement tempo without firing a shot.",
        accent="#76F3FF",
        badge="NET_ROOT_ACCESS",
    ),
    "combat": ArchetypeResult(
        name="HEAVY ENFORCER",
        title="Kinetic Direct Action",
        description="Relies on disciplined burst fire, tactical armor cycling, and breach momentum to overpower opposition under extreme combat load.",
        accent="#FF764D",
        badge="BALLISTIC_DOMINANCE",
    ),
    "driving": ArchetypeResult(
        name="GHOST WHEELMAN",
        title="High-Mobility Interceptor",
        description="Master of traction limits, pursuit evasion, and vehicle impact physics. Converts every urban block into an interception corridor or escape line.",
        accent="#FFB84D",
        badge="GRID_EVASION_SPECIALIST",
    ),
    "intelligence": ArchetypeResult(
        name="MASTERMIND TACTICIAN",
        title="Predictive Information Broker",
        description="Operates on asymmetric information, recognizing threat patterns, predicting police response doctrine, and fabricating false signal trails.",
        accent="#9DE4B2",
        badge="ASYNCHRONOUS_INTEL",
    ),
    "balanced": ArchetypeResult(
        name="STREET PHANTOM",
        title="Adaptive Urban Operator",
        description="A versatile operative balancing infrastructure manipulation, tactical mobility, and sharp engagement discipline across all scenarios.",
        accent="#F4F2EB",
        badge="ADAPTIVE_SYNDICATE",
    ),
}


def calculate_build_archetype(points: dict[str, int]) -> ArchetypeResult:
    if not points:
        return ARCHETYPES["balanced"]
    sorted_items = sorted(points.items(), key=lambda item: item[1], reverse=True)
    top_cat, top_val = sorted_items[0]
    second_val = sorted_items[1][1] if len(sorted_items) > 1 else 0
    if top_val == 0 or (top_val - second_val <= 1 and top_val <= 3):
        return ARCHETYPES["balanced"]
    return ARCHETYPES.get(top_cat, ARCHETYPES["balanced"])


I18N = {
    "EN": {
        "nav_home": "Home",
        "nav_super_soldiers": "Revenants",
        "nav_heist_city": "Heist City",
        "nav_studio": "Studio",
        "hero_title": "WORLDS WITH CONSEQUENCE.",
        "hero_eyebrow": "KESSOKU GAMES / ARGENTINA",
        "hero_lede": "We build Roblox experiences where combat, vehicles, bots and the city obey the same rules. Two worlds. One engineering standard.",
        "badge_live": "DEVELOPMENT SIGNAL ACTIVE",
        "studio_manifesto": "SECURE ENOUGH TO TRUST.<br>FAST ENOUGH TO FEEL.<br><em>SYSTEMIC ENOUGH TO SURPRISE.</em>",
        "explore_ss": "EXPLORE SUPER SOLDIERS",
        "enter_hc": "ENTER HEIST CITY",
        "active_worlds": "ACTIVE WORLDS",
        "operations": "OPERATIONS",
        "alignments": "ALIGNMENTS",
        "shared_rule": "SHARED RULE",
        "hud_theme": "HUD THEME",
        "sound_effects": "TACTICAL AUDIO",
        "scanlines": "CRT SCANLINES",
        "lang_switch": "LANGUAGE",
        "command_palette": "COMMAND PALETTE (CTRL+K)",
        "playtest_cta": "ENLIST IN PLAYTEST",
        "devlog_title": "TECHNICAL DEVLOG & DISPATCHES",
    },
    "ES": {
        "nav_home": "Inicio",
        "nav_super_soldiers": "Revenants",
        "nav_heist_city": "Heist City",
        "nav_studio": "Estudio",
        "hero_title": "MUNDOS CON CONSECUENCIA.",
        "hero_eyebrow": "KESSOKU GAMES / ARGENTINA",
        "hero_lede": "Creamos experiencias en Roblox donde el combate, los vehículos, los bots y la ciudad obedecen las mismas reglas. Dos mundos. Un solo estándar de ingeniería.",
        "badge_live": "SEÑAL DE DESARROLLO ACTIVA",
        "studio_manifesto": "SEGURO PARA CONFIAR.<br>RÁPIDO PARA SENTIR.<br><em>SISTÉMICO PARA SORPRENDER.</em>",
        "explore_ss": "EXPLORAR SUPER SOLDIERS",
        "enter_hc": "INGRESAR A HEIST CITY",
        "active_worlds": "MUNDOS ACTIVOS",
        "operations": "OPERACIONES",
        "alignments": "ALINEACIONES",
        "shared_rule": "REGLA COMPARTIDA",
        "hud_theme": "TEMA HUD",
        "sound_effects": "AUDIO TÁCTICO",
        "scanlines": "LÍNEAS CRT",
        "lang_switch": "IDIOMA",
        "command_palette": "PALETA DE COMANDOS (CTRL+K)",
        "playtest_cta": "ALISTARSE EN PLAYTEST",
        "devlog_title": "DEVLOG TÉCNICO Y DESPACHOS",
    },
}


OPERATORS = (
    OperatorSpec(
        id="Operator_1",
        name="SOLDIER",
        division="MORTALS",
        role="Tactical Assault Vanguard",
        base_hp=4200,
        hp_per_level=1000,
        dodge_ability="Combat Roll",
        description="The disciplined core operative. Balanced ballistic control, standardized weapon proficiencies, and swift formation recovery under fire.",
        tactical_traits=("Balanced Recoil Index", "Standard Tactical Cadence", "Rapid Formation Reset"),
    ),
    OperatorSpec(
        id="Operator_8",
        name="GANGSTER",
        division="MORTALS",
        role="CQB Breacher & Street Enforcer",
        base_hp=4500,
        hp_per_level=1000,
        dodge_ability="Combat Roll",
        description="Aggressive room clear operative. Built for point-blank hipfire suppression and relentless forward corner breaches.",
        tactical_traits=("Tight Hipfire Choke", "Corner Flank Acceleration", "Street Ambush Intuition"),
    ),
    OperatorSpec(
        id="Operator_9",
        name="COWBOY",
        division="MORTALS",
        role="Precision Gunslinger Duelist",
        base_hp=4300,
        hp_per_level=1000,
        dodge_ability="Combat Roll",
        description="Rapid-draw marksman. Boasts the fastest target-lock acquisition in the mortal division, turning split-second sightlines into kills.",
        tactical_traits=("Snap Aim Acquisition", "Quickdraw Swap Speed", "High-Alpha First Shot"),
    ),
    OperatorSpec(
        id="Operator_6",
        name="SHINOBI",
        division="MORTALS",
        role="Shadow Infiltrator & Scout",
        base_hp=4100,
        hp_per_level=1000,
        dodge_ability="Combat Roll",
        description="High-mobility silent flanker. Specializes in blade strikes and agile evasive movement that resets target tracking.",
        tactical_traits=("Silent Flank Footsteps", "Katana Swing Cadence", "Accelerated Dodge Reset"),
    ),
    OperatorSpec(
        id="Operator_7",
        name="SAMURAI",
        division="MORTALS",
        role="Armored Blade Guard",
        base_hp=5400,
        hp_per_level=1000,
        dodge_ability="Combat Roll",
        description="Heavily disciplined martial sentinel. Combines armored damage absorption with sweeping blade deflection in tight alleys.",
        tactical_traits=("High Melee Armor", "Deflective Stance Poise", "Sweeping Cleave Arc"),
    ),
    OperatorSpec(
        id="Operator_10",
        name="PIRATE",
        division="MORTALS",
        role="Boarding Brawler",
        base_hp=5700,
        hp_per_level=1000,
        dodge_ability="Combat Roll",
        description="Aggressive boarding enforcer. Excels with combat shotguns and brutal close-quarters disruption during objective pushes.",
        tactical_traits=("Shotgun Spread Mastery", "Heavy Knockback Poise", "Explosive Resilience"),
    ),
    OperatorSpec(
        id="Operator_17",
        name="VIKING",
        division="MORTALS",
        role="Berserker Shock Vanguard",
        base_hp=6600,
        hp_per_level=1000,
        dodge_ability="Combat Roll",
        description="Massive biological constitution. Pushes directly through suppressing fire to shatter defensive formations with brute momentum.",
        tactical_traits=("Colossal Mortal Health", "Unstoppable Forward Push", "Heavy Crowd Cleave"),
    ),
    OperatorSpec(
        id="Operator_14",
        name="ROMAN",
        division="MORTALS",
        role="Legionary Shock Sentinel",
        base_hp=4800,
        hp_per_level=1000,
        dodge_ability="Combat Roll",
        description="Defensive lane anchor. Designed to hold fortified positions and anchor squad advancing corridors with iron discipline.",
        tactical_traits=("Frontal Cover Poise", "Lane Suppression Lock", "Shield Wall Synergy"),
    ),
    OperatorSpec(
        id="Operator_11",
        name="KNIGHT",
        division="MORTALS",
        role="Iron Citadel Tank",
        base_hp=6900,
        hp_per_level=1000,
        dodge_ability="Combat Roll",
        description="Highest-armored mortal in the armory. Built to soak overwhelming ballistic punishment while drawing fire from vulnerable allies.",
        tactical_traits=("Maximum Armor Rating", "Kinetic Absorption", "Choke Point Dominance"),
    ),
    OperatorSpec(
        id="Operator_18",
        name="CYBORG",
        division="MONSTERS",
        role="Cybernetic Heavy Platform",
        base_hp=5100,
        hp_per_level=1000,
        dodge_ability="Combat Roll",
        description="Engineered biomechanical weapon. Internal gyroscopes and hydraulic dampeners eliminate sustained weapon climb.",
        tactical_traits=("Hydraulic Recoil Dampening", "Thermal Vision Sensors", "Fixed Sustained Fire"),
    ),
    OperatorSpec(
        id="Operator_2",
        name="WEREWOLF",
        division="MONSTERS",
        role="Predatory Rush Enforcer",
        base_hp=6300,
        hp_per_level=1000,
        dodge_ability="Combat Roll",
        description="Frenzied apex hunter. Closes distances at terrifying velocity, regenerating vitality while mauling disoriented squads.",
        tactical_traits=("Predatory Sprint Speed", "Frenzy Biological Regen", "Savage Melee Lethality"),
    ),
    OperatorSpec(
        id="Operator_3",
        name="VAMPIRE",
        division="MONSTERS",
        role="Bloodline Night Hunter",
        base_hp=6000,
        hp_per_level=1000,
        dodge_ability="Combat Roll",
        description="Aristocratic biological predator. Siphons vitality from damaged combatants while moving with reduced radar signature.",
        tactical_traits=("Vitality Siphon Siphon", "Reduced Sightline Bloom", "Evasive Mist Dash"),
    ),
    OperatorSpec(
        id="Operator_4",
        name="GHOST",
        division="MONSTERS",
        role="Ethereal Infiltration Scout",
        base_hp=4000,
        hp_per_level=1000,
        dodge_ability="Combat Roll",
        description="Elusive phantom scout. Extremely low visual signature and instant target-lock severance upon executing evasion rolls.",
        tactical_traits=("Instant Lock Severance", "Lowest Visual Signature", "Rapid Dodge Recharge"),
    ),
    OperatorSpec(
        id="op_25a1bdf41d664ac7896449a1e50d1cbf",
        name="ONI",
        division="MONSTERS",
        role="Demon Warlord Enforcer",
        base_hp=7200,
        hp_per_level=1000,
        dodge_ability="Combat Roll",
        description="Mythic apex monster. Possesses devastating physical power capable of routing entire defensive squads in close quarters.",
        tactical_traits=("Terror Area Aura", "Devastating Ground Bash", "High Stagger Threshold"),
    ),
    OperatorSpec(
        id="op_036570df2d5b4f8f9fb00de1e4408aa6",
        name="REAPER",
        division="MONSTERS",
        role="Apex Harvester",
        base_hp=7500,
        hp_per_level=1000,
        dodge_ability="Combat Roll",
        description="The ultimate biological juggernaut. Boasting the highest health pool in the theater, the Reaper harvests broken teams with impunity.",
        tactical_traits=("Highest Biological Health", "Execution Momentum Surge", "Lethal Overrun"),
    ),
)
