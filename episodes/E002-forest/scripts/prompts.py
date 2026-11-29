"""E002 关键帧提示词库（draft-v4）。

每个镜头包含：角色 refs、动作、镜头语言。风格锚点统一，避免逐镜漂移。
"""

STYLE = ("Warm rounded 3D cartoon in Pixar-style children's animation, soft fluffy fur, "
         "bright warm daylight filtering through a pine-and-fir forest canopy, tall conifer trunks, "
         "green understory with ferns and fallen leaves, gentle volumetric light, soft rounded shapes, "
         "no sharp edges, no text, no watermark, vertical 9:16 frame")

CAT = ("a chubby orange tabby CAT with cream-white muzzle, chest, belly and paw tips, pink nose, "
       "big round amber eyes, long white whiskers, thick fluffy orange fur with darker orange stripes, "
       "always on all four legs, never standing upright, no clothes, no human arms")

PARROT = ("a grey AFRICAN GREY PARROT with scalloped grey feathers, pale grey face, big amber eyes, "
          "dark grey hooked beak, short bright-RED tail feathers, small crown feather tuft, "
          "ONLY two bird feet and a beak, wings folded flat against body, NO hands, NO fingers, "
          "never holding anything with wings")

WOLF = ("a big cartoon GREY-BROWN WOLF with cream belly and muzzle, big yellow eyes, black nose, "
        "large bushy tail, standing on all four legs, sturdy shoulders, no clothing")

# (镜号, [refs], 提示词主体)
PROMPTS = {
    "S001": ([ "cat", "parrot" ],
             "Animation keyframe, shot S001. Vertical 9:16. The " + CAT + " and the " + PARROT + " "
             "just crashed down from the sky into a thick pile of dry leaves in a forest clearing, "
             "leaves exploding outward around them, both of them dazed with half-buried heads poking out of the leaf pile, "
             "a broken kite line ribbon snagged on a branch above. "
             "Wide shot, high angle looking down at the leaf pile, tall tree trunks ring the clearing."),
    "S002": ([ "cat", "parrot" ],
             "Animation keyframe, shot S002. Vertical 9:16. The " + CAT + " stands in a dense forest, "
             "spinning slowly in place trying to work out which way is which, looking left and right at identical tall trees; "
             "the " + PARROT + " stands beside him with head tilted, small crown feather tuft quizzically ruffled. "
             "Medium two-character shot, both centered, endless identical trunks behind them, disorienting mood."),
    "S003": ([ "parrot" ],
             "Animation keyframe, shot S003. Vertical 9:16. The " + PARROT + " tries to take off for a look around, "
             "but the forest is too cramped: it rises a short distance and bumps into a low horizontal branch, "
             "flaps twice and tumbles back down onto the forest floor, landing on its back in the leaves, dazed, "
             "crown feather tuft a scruffy mess. Medium shot, thick branch crossing the upper frame, no cat in frame."),
    "S004": ([ "wolf" ],
             "Animation keyframe, shot S004. Vertical 9:16. Low angle, close-up reveal: in the dark undergrowth of a pine forest, "
             "a pair of glowing yellow eyes open in the shadows, then the " + WOLF + " slowly steps out of the grass, "
             "licking its lips and growling low, teeth showing, looking straight down the lens. Foreground grass blades, "
             "deep forest shadow behind, menacing but cartoon-styled, no characters else in frame."),
    "S005": ([ "cat", "parrot", "wolf" ],
             "Animation keyframe, shot S005. Vertical 9:16. Seen from behind in the foreground: the " + CAT + " and the " + PARROT + " "
             "face the " + WOLF + " standing far away down the forest path, all three frozen for one beat, "
             "the cat's fur bristled and tail puffed, the parrot's crown feather tuft flared out in alarm. "
             "Over-the-shoulder two-shot, wolf small in the deep background, axis left to right."),
    "S006": ([ "cat", "parrot", "wolf" ],
             "Animation keyframe, shot S006. Vertical 9:16. Wide chase shot through a forest with a fallen log lying across the path: "
             "the " + CAT + " sprints low and ducks under the narrow gap beneath the log, the " + PARROT + " "
             "flies low over the log, and behind them the much bigger " + WOLF + " slams into the gap and squeezes through, "
             "shoving the log aside and rattling it. Motion blur on the running legs, axis left to right, tree at right."),
    "S007": ([ "cat", "parrot", "wolf" ],
             "Animation keyframe, shot S007. Vertical 9:16. The " + WOLF + " is one body-length behind, "
             "pawing at the air right under the " + PARROT + "'s short red tail feathers; the " + CAT + " "
             "takes a sharp turn hugging an old pine trunk on the right, and his bushy tail sweeps across the bark, "
             "shaking a hanging icicle loose from a branch overhead. The icicle is just starting to fall. "
             "Medium chase shot, tree trunk at right, falling icicle visible above the wolf."),
    "S008": ([ "cat", "wolf" ],
             "Animation keyframe, shot S008. Vertical 9:16. A chunk of ice has just smashed onto the " + WOLF + "'s head, "
             "ice shards scattering, the wolf's eyes comically wide with cartoon stars, spinning in a dazed circle, "
             "broken ice on the ground; at the left edge of frame the " + CAT + " has stopped running and looks back over his shoulder, "
             "startled and confused, as if he cannot believe what he just saw. Medium shot on the wolf, forest floor with leaves."),
    "S009": ([ "cat", "parrot" ],
             "Animation keyframe, shot S009. Vertical 9:16. The " + CAT + " and the " + PARROT + " burst out of the trees onto a bank "
             "and see a sparkling stream ahead of them in the distance; the parrot hovers up for a quick look at the water "
             "and calls down, wings spread, while the cat looks up at him and understands, ears perked. "
             "Medium two-shot, the stream glinting in the background between the trunks."),
    "S010": ([ "cat", "wolf" ],
             "Animation keyframe, shot S010. Vertical 9:16. Full-speed chase along a riverbank carpeted in thick dry leaves: "
             "the " + CAT + " sprints flat and low at full speed toward the water at the right of frame, "
             "leaves flying up under his paws, and the " + WOLF + " is just three steps behind him, grinning greedily, "
             "about to grab him. Wide shot, the stream edge on the right, autumn leaves flying."),
    "S011": ([ "cat" ],
             "Animation keyframe, shot S011. Vertical 9:16. Low camera angle tight on the " + CAT + "'s four paws: "
             "he slams all four claws into the leaf-covered ground and drops his haunches into a hard emergency stop, "
             "two long furrow marks scraped in the leaves behind him, his body crouched low, whiskers blown forward, "
             "front paws stopping just short of the water's edge. Extreme low angle close-up on paws and leaf litter."),
    "S012": ([ "parrot", "wolf" ],
             "Animation keyframe, shot S012. Vertical 9:16. The " + WOLF + " has skidded off the bank on slippery leaves and is "
             "half-sunk in the river, a huge splash frozen around him, only his dripping head above the water with a "
             "still-fierce furious expression, being carried downstream; the " + PARROT + " hovers frozen in the upper left, "
             "beak open, stunned. Wide shot, bank at left, river at right, water spray everywhere."),
    "S013": ([ "wolf" ],
             "Animation keyframe, shot S013. Vertical 9:16. The " + WOLF + " climbs out of the river onto the bank, soaked, "
             "shaking his whole body and spraying a ring of water droplets, a piece of waterweed and a leaf stuck on his head, "
             "fur plastered flat, then throws his head back and howls angrily into the trees. Medium shot, bank and water at left, "
             "angry posture, cartoon misery."),
    "S014": ([ "cat", "parrot" ],
             "Animation keyframe, shot S014. Vertical 9:16. The " + PARROT + " drops back down next to the " + CAT + " and gives him "
             "a sly sideways glance, nudging him with his beak; both of them look up at a big old tree on the right where "
             "a big yellow-brown beehive hangs from a high branch. Medium two-shot, the hive visible up in the branches on the right, "
             "both characters plotting, warm light."),
    "S015": ([ "cat", "parrot", "wolf" ],
             "Animation keyframe, shot S015. Vertical 9:16. Wide chase shot: the " + CAT + " and the " + PARROT + " sprint toward a huge "
             "old tree on the right where a dark burrow lies at the roots, then swing into a sharp turn toward it; "
             "the " + WOLF + " charges straight on behind them, head lowered, not slowing down, focused only on the chase. "
             "Axis left to right, the hive visible high in the tree above, tension in the composition."),
    "S016": ([ "parrot", "wolf" ],
             "Animation keyframe, shot S016. Vertical 9:16. The " + PARROT + " skims low along the ground and darts into the burrow "
             "at the foot of the tree, then turns back and teases the charging " + WOLF + " by cocking one wing at it, "
             "crown feather tuft quivering with swagger; the wolf is skidding to a stop right under the hanging hive, "
             "looking up at it, too late. Medium shot, hive right above the wolf, burrow at left."),
    "S017": ([ "wolf" ],
             "Animation keyframe, shot S017. Vertical 9:16. Low angle: the " + WOLF + " has crashed head-first into the hanging beehive, "
             "the whole hive has dropped over his head like a hat, angry bees exploding out of it in a black cloud, "
             "the wolf frozen in shock with eyes bulging. Low angle looking up, hive and bees around the wolf's head, forest canopy above."),
    "S018": ([ "wolf" ],
             "Animation keyframe, shot S018. Vertical 9:16. Wide shot: the " + WOLF + " runs away in panic from right to left, "
             "claws over his face, the hive still stuck on his head, a thick black swarm of angry bees chasing him, "
             "bumping into the bushes as he flees; the frame is empty forest behind him. Motion blur, chaotic fleeing, "
             "the swarm trailing behind, absurd and chaotic."),
    "S019": ([ "cat", "parrot" ],
             "Animation keyframe, shot S019. Vertical 9:16. Inside a hollow tree burrow, the " + CAT + " and the " + PARROT + " "
             "peek out of the opening, panting with relief, and the cat reaches up with one front paw to gently pluck a "
             "strand of waterweed off the parrot's feathers; the parrot leans into the paw, eyes half closed. "
             "Warm intimate two-shot inside the burrow, daylight at the opening, cosy and soft."),
    "S020": ([ "cat", "parrot" ],
             "Animation keyframe, shot S020. Vertical 9:16. Seen from behind on a forest ridge at dusk: the " + CAT + " and the " + PARROT + " "
             "stand side by side looking down at distant warm lights and thin smoke rising from beyond the dark treeline, "
             "the parrot on the ground beside the cat, both small against the vast forest, blue evening sky above. "
             "Wide back shot, warm glow on the horizon, sense of a new journey."),
}

REFS = {
    "cat": "reference-images/cat-pangju-v4-ref.jpg",
    "parrot": "reference-images/parrot-cuicui-v4-ref.jpg",
    "wolf": "reference-images/wolf-ref.png",
}
