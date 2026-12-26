"""Rwanda's neighbours, and the sample pictures, videos, sounds and books.

The sample files are in culture/seed_media/. They are drawings and computer-made music
made for this project, not photographs or recordings, and are labelled that way.
"""

UNESCO = "https://ich.unesco.org/en/lists"
HERITAGE = "https://whc.unesco.org/en/list/"

NEIGHBOURS_COURSE = (
    "neighbours-of-rwanda", "Neighbours of Rwanda",
    "Burundi, Uganda, Tanzania, DR Congo and Kenya: what we share and what is different.",
)

# (country, title, intro, body, sources, questions)
NEIGHBOURS = [
    ("burundi", "Burundi: the royal drum", "South of Rwanda, with a language very like ours.",
     "Burundi is Rwanda's neighbour to the south. Its national language, Kirundi, is very close "
     "to Kinyarwanda, and speakers of one can understand much of the other.\n\n"
     "Burundi is known for the ritual dance of the royal drum. Drums stand in a half circle "
     "around a central drum. The drummers play, sing poetry and dance, sometimes leaping high. "
     "In the past this belonged to the royal court and to great ceremonies.\n\n"
     "UNESCO added the dance to its list of living heritage in 2014. The political capital is "
     "Gitega.", UNESCO, [
         ("Which language of Burundi is very close to Kinyarwanda?", "Kirundi", ["Lingala", "French"]),
         ("What are the drummers of Burundi known for?", "The ritual dance of the royal drum",
          ["Congolese rumba", "Painting on bark"]),
         ("How are the drums placed?", "In a half circle around a central drum",
          ["In one long straight line", "On top of each other"]),
     ]),
    ("uganda", "Uganda: kingdoms and bark cloth", "North of Rwanda, with many peoples and kingdoms.",
     "Uganda lies to the north of Rwanda. Many languages are spoken there, and some old kingdoms, "
     "such as Buganda, still have a king who leads cultural life.\n\n"
     "Among the Baganda, craftspeople make cloth without weaving. They beat the inner bark of the "
     "mutuba tree until it becomes soft and wide. Bark cloth is worn and used at ceremonies.\n\n"
     "The Kasubi Tombs in Kampala, where kings of Buganda are buried, are a World Heritage site. "
     "The main building is a very large house with a thatched roof.", f"{UNESCO}\n{HERITAGE}", [
         ("What do Baganda craftspeople make cloth from?", "The bark of the mutuba tree",
          ["Sheep wool", "Banana flowers"]),
         ("What are the Kasubi Tombs?", "The burial place of kings of Buganda",
          ["A large market", "A mountain"]),
         ("What is the capital of Uganda?", "Kampala", ["Gitega", "Dodoma"]),
     ]),
    ("tanzania", "Tanzania: Swahili and Kilimanjaro", "East of Rwanda, stretching to the ocean.",
     "Tanzania is Rwanda's neighbour to the east and reaches the Indian Ocean. It has many "
     "peoples and languages, and Swahili brings them together.\n\n"
     "Kilimanjaro, 5,895 metres high, is the highest mountain in Africa. The old Stone Town of "
     "Zanzibar shows centuries of trade with Arabia, India and Europe.\n\n"
     "Swahili is also one of Rwanda's official languages, so it helps people on both sides of "
     "the border.", HERITAGE, [
         ("Which language brings many Tanzanians together?", "Swahili", ["Lingala", "Kirundi"]),
         ("How high is Kilimanjaro?", "5,895 metres", ["2,000 metres", "8,848 metres"]),
         ("Where is the old Stone Town?", "Zanzibar", ["Kigali", "Gitega"]),
     ]),
    ("dr-congo", "DR Congo: rumba and Kuba cloth", "West of Rwanda, across Lake Kivu.",
     "The Democratic Republic of the Congo lies to the west of Rwanda. It is very large, with "
     "hundreds of peoples and languages. Lingala, Swahili, Kikongo and Tshiluba are widely "
     "spoken, and French is used in offices and schools.\n\n"
     "Congolese rumba is music and dance for celebrations and for mourning. DR Congo shares it "
     "with the Republic of the Congo, and UNESCO added it to its list of living heritage in "
     "2021.\n\n"
     "The Kuba people are known for cloth made from raffia palm, with rich geometric designs.",
     UNESCO, [
         ("Which music does DR Congo share with the Republic of the Congo?", "Rumba",
          ["Reggae", "Jazz"]),
         ("What are the Kuba people known for?", "Raffia cloth with geometric designs",
          ["Stone towers", "Sailing boats"]),
         ("What is the capital of DR Congo?", "Kinshasa", ["Nairobi", "Kampala"]),
     ]),
    ("kenya", "Kenya: beads and Isukuti", "A close neighbour in East Africa.",
     "Kenya does not share a border with Rwanda, but it is a close neighbour in East Africa. "
     "Swahili and English are widely spoken, along with many other languages.\n\n"
     "Maasai beadwork is made into collars, bracelets and earrings. The colours and patterns "
     "can carry meaning, for example about age or family events.\n\n"
     "In the west, the Isukha and Idakho communities dance the Isukuti to fast drumming. UNESCO "
     "listed it in 2014 as heritage that needs urgent care.", UNESCO, [
         ("Does Kenya share a border with Rwanda?", "No", ["Yes"]),
         ("Who dances the Isukuti?", "The Isukha and Idakho communities",
          ["The Baganda", "The people of Zanzibar"]),
         ("What can the colours of Maasai beadwork do?", "Carry meaning",
          ["Change with the weather", "Tell the time"]),
     ]),
]

PILLAR_PICTURES = {
    "language": "hills", "history": "royal-house",
    "arts-and-music": "intore", "heritage-and-environment": "gorilla",
}

# (course, chapter): files added to chapters that do not have them yet
CHAPTER_FILES = {
    ("kinyarwanda-reading-and-proverbs", "reading-and-writing"): {"picture": "hills"},
    ("kinyarwanda-reading-and-proverbs", "proverbs"): {"picture": "igisoro"},
    ("kinyarwanda-beginners", "family"): {"picture": "royal-house"},
    ("everyday-kinyarwanda", "food-and-drink"): {"picture": "umuganura"},
    ("everyday-kinyarwanda", "at-the-market"): {"picture": "agaseke"},
    ("everyday-kinyarwanda", "animals-and-colours"): {"picture": "inyambo"},
    ("history-of-rwanda", "the-kingdom"): {"picture": "royal-house"},
    ("history-of-rwanda", "colonial-rule"): {"picture": "hills"},
    ("history-of-rwanda", "independence"): {"picture": "hills"},
    ("history-of-rwanda", "genocide-against-the-tutsi"): {"picture": "kwibuka"},
    ("history-of-rwanda", "unity-and-reconciliation"): {"picture": "agaseke"},
    ("arts-of-rwanda", "drums"): {
        "picture": "drums", "video": "ingoma-drums", "audio": "ingoma-rhythm", "book": "drums-book"},
    ("arts-of-rwanda", "inanga-and-song"): {"picture": "inanga", "audio": "inanga-tune"},
    ("arts-of-rwanda", "agaseke"): {"picture": "agaseke"},
    ("arts-of-rwanda", "poetry"): {"picture": "inyambo"},
    ("heritage-and-environment", "national-parks"): {"picture": "gorilla", "video": "thousand-hills"},
    ("heritage-and-environment", "cultural-sites"): {"picture": "royal-house"},
    ("heritage-and-environment", "traditional-food"): {"picture": "umuganura"},
    ("heritage-and-environment", "ceremonies"): {"picture": "umuganura", "book": "umuganura-book"},
    ("rwandan-culture", "dance-and-music"): {"picture": "intore", "video": "intore-dance"},
    ("rwandan-culture", "art-and-craft"): {
        "picture": "imigongo", "video": "imigongo-pattern", "book": "imigongo-book"},
    ("rwandan-culture", "festivals-and-community"): {"picture": "umuganura"},
    ("cultures-of-africa", "living-heritage"): {"picture": "beadwork"},
    ("neighbours-of-rwanda", "burundi"): {
        "picture": "burundi", "video": "burundi-drums", "book": "neighbours-book"},
    ("neighbours-of-rwanda", "uganda"): {"picture": "uganda", "book": "neighbours-book"},
    ("neighbours-of-rwanda", "tanzania"): {"picture": "tanzania", "book": "neighbours-book"},
    ("neighbours-of-rwanda", "dr-congo"): {"picture": "kuba-cloth", "book": "neighbours-book"},
    ("neighbours-of-rwanda", "kenya"): {"picture": "beadwork", "book": "neighbours-book"},
}

FOLDERS = {"picture": ("pictures", "jpg"), "video": ("videos", "mp4"),
           "audio": ("sounds", "mp3"), "book": ("books", "pdf")}

COUNTRY_PICTURES = {
    "rwanda": "hills", "burundi": "burundi", "uganda": "uganda",
    "tanzania": "tanzania", "dr-congo": "kuba-cloth", "kenya": "beadwork",
}

DRAWING = "Drawing made for Ubumenyi (not a photograph)."
ANIMATION = "Animation drawn for Ubumenyi. Music made by computer, not a real recording."
SOUND = "Made by computer for Ubumenyi. Not a recording of real musicians."
BOOKLET = "Booklet written for Ubumenyi."

# (kind, file, cover, title, country, pillar, description)
LIBRARY = [
    ("picture", "hills", "", "The land of a thousand hills", "rwanda", "heritage-and-environment",
     "Hills, terraced fields, banana plants and homes near a lake."),
    ("picture", "intore", "", "Intore dancers", "rwanda", "arts-and-music",
     "Intore dancers with long flowing manes, spears, shields and ankle bells."),
    ("picture", "drums", "", "Ingoma drums", "rwanda", "arts-and-music",
     "A set of drums of different sizes, played together with sticks."),
    ("picture", "imigongo", "", "An imigongo panel", "rwanda", "arts-and-music",
     "Raised diamonds and zigzags in black, white and red."),
    ("picture", "gorilla", "", "Mountain gorilla", "rwanda", "heritage-and-environment",
     "Mountain gorillas live in the bamboo forests of the Virunga volcanoes."),
    ("picture", "royal-house", "", "A royal house at Nyanza", "rwanda", "history",
     "A round thatched house with a woven fence, as rebuilt at the King's Palace Museum."),
    ("picture", "umuganura", "", "Umuganura harvest", "rwanda", "heritage-and-environment",
     "Sorghum and milk, two signs of the harvest celebration."),
    ("picture", "kwibuka", "", "Kwibuka: a flame of remembrance", "rwanda", "history",
     "Rwanda remembers the genocide against the Tutsi every year, beginning on 7 April."),
    ("picture", "burundi", "", "Royal drummers of Burundi", "burundi", "arts-and-music",
     "Drummers in a half circle around a central drum, with one dancer leaping."),
    ("picture", "uganda", "", "A great thatched house in Uganda", "uganda", "history",
     "A large thatched house in the style of the Kasubi Tombs, with bark cloth beside it."),
    ("picture", "tanzania", "", "Kilimanjaro and a baobab", "tanzania", "heritage-and-environment",
     "Africa's highest mountain seen from the savanna."),
    ("picture", "kuba-cloth", "", "A pattern from Kuba cloth", "dr-congo", "arts-and-music",
     "Geometric squares in the style of raffia cloth made by the Kuba."),
    ("picture", "rumba", "", "A night of Congolese rumba", "dr-congo", "arts-and-music",
     "A guitar, lights and couples dancing."),
    ("picture", "beadwork", "", "A beaded collar", "kenya", "arts-and-music",
     "Rings of coloured beads in the style of East African beadwork."),
    ("picture", "igisoro", "", "Igisoro, a game of counting", "rwanda", "heritage-and-environment",
     "A board game with four rows of holes, played with seeds or small stones."),
    ("picture", "inanga", "", "The inanga", "rwanda", "arts-and-music",
     "A stringed instrument played to accompany sung stories and poems."),
    ("picture", "inyambo", "", "Inyambo royal cattle", "rwanda", "history",
     "Cattle with very long horns that once belonged to the royal court."),
    ("picture", "agaseke", "", "Agaseke peace baskets", "rwanda", "arts-and-music",
     "Woven baskets with tall pointed lids, given at weddings and as a sign of peace."),
    ("video", "intore-dance", "intore", "Intore dance (animation)", "rwanda", "arts-and-music",
     "Watch how the dancers lift their feet and swing their manes to the drum."),
    ("video", "thousand-hills", "hills", "Over the thousand hills (animation)", "rwanda",
     "heritage-and-environment", "Clouds and birds pass over hills, homes and a lake."),
    ("video", "burundi-drums", "burundi", "The royal drum of Burundi (animation)", "burundi",
     "arts-and-music", "Drummers play in a half circle while one leaps in the middle."),
    ("video", "imigongo-pattern", "imigongo", "How an imigongo pattern grows (animation)",
     "rwanda", "arts-and-music", "The pattern is drawn line by line. Try to draw it yourself."),
    ("video", "ingoma-drums", "drums", "Playing the ingoma (animation)", "rwanda", "arts-and-music",
     "Five drums take turns to make one rhythm."),
    ("audio", "ingoma-rhythm", "drums", "A drum rhythm (made by computer)", "rwanda",
     "arts-and-music", "Clap along with the strong beats."),
    ("audio", "inanga-tune", "inanga", "A tune in inanga style (made by computer)", "rwanda",
     "arts-and-music", "A short tune with plucked strings."),
    ("book", "imigongo-book", "imigongo", "Imigongo: the raised patterns of Rwanda", "rwanda",
     "arts-and-music", "What imigongo is, where it comes from and a pattern to try on paper."),
    ("book", "drums-book", "drums", "Drums of Rwanda and around it", "rwanda", "arts-and-music",
     "Ingoma, the royal drum of Burundi and the drums of the Isukuti dance."),
    ("book", "neighbours-book", "beadwork", "Our neighbours", "", "",
     "A short visit to Burundi, Uganda, Tanzania, DR Congo and Kenya."),
    ("book", "umuganura-book", "umuganura", "Umuganura: thanks for the harvest", "rwanda",
     "heritage-and-environment", "The harvest celebration long ago and today, with words to learn."),
]

CREDITS = {"picture": DRAWING, "video": ANIMATION, "audio": SOUND, "book": BOOKLET}

EVENT_PICTURES = {
    "Umuganda": "hills", "Umuganura": "umuganura",
    "International Mother Language Day": "igisoro", "Kwibuka": "kwibuka",
}
