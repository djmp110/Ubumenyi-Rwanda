"""Starter lessons, proverbs and country notes.

Loaded by `python manage.py seed_content`. Edit anything afterwards under
"Manage site". Please ask a Kinyarwanda speaker to review additions.
"""

# (Kinyarwanda, English, note)
GREETINGS = [
    ("Muraho", "Hello (to several people, or politely)", "Also used when you have not met for a while."),
    ("Uraho", "Hello (to one friend)", ""),
    ("Mwaramutse", "Good morning", "Literally asks whether you woke up well."),
    ("Mwiriwe", "Good afternoon or good evening", "Used from midday onwards."),
    ("Amakuru?", "How are you?", "Literally \u201cthe news?\u201d"),
    ("Ni meza", "I am fine", "The answer to \u201cAmakuru?\u201d: the news is good."),
    ("Mwirirwe", "Have a good day", "Said when parting during the day."),
    ("Muramuke", "Good night", "Said when parting in the evening."),
    ("Murabeho", "Goodbye (for a long time)", ""),
]
POLITE = [
    ("Murakoze", "Thank you (politely, or to several people)", ""),
    ("Urakoze", "Thank you (to one friend)", ""),
    ("Murakoze cyane", "Thank you very much", ""),
    ("Yego", "Yes", ""),
    ("Oya", "No", ""),
    ("Mbabarira", "Sorry, or excuse me", "Literally \u201cforgive me\u201d."),
    ("Ihangane", "Take heart", "Said to someone who is going through something hard."),
    ("Nta kibazo", "No problem", ""),
    ("Murakaza neza", "Welcome", ""),
    ("Ni byiza", "That is good", ""),
]
INTRODUCTIONS = [
    ("Witwa nde?", "What is your name?", ""),
    ("Nitwa Keza", "My name is Keza", "Put your own name after Nitwa."),
    ("Uturuka he?", "Where do you come from?", ""),
    ("Nturuka mu Rwanda", "I come from Rwanda", ""),
    ("Utuye he?", "Where do you live?", ""),
    ("Ntuye i Kigali", "I live in Kigali", ""),
    ("Ndi umunyeshuri", "I am a student", ""),
    ("Ndiga Ikinyarwanda", "I am learning Kinyarwanda", ""),
]
NUMBERS = [
    ("rimwe", "one", ""), ("kabiri", "two", ""), ("gatatu", "three", ""),
    ("kane", "four", ""), ("gatanu", "five", ""), ("gatandatu", "six", ""),
    ("karindwi", "seven", ""), ("umunani", "eight", ""), ("icyenda", "nine", ""),
    ("icumi", "ten", ""),
]
DAYS = [
    ("Ku wa mbere", "Monday", "Literally \u201con the first\u201d."),
    ("Ku wa kabiri", "Tuesday", ""),
    ("Ku wa gatatu", "Wednesday", ""),
    ("Ku wa kane", "Thursday", ""),
    ("Ku wa gatanu", "Friday", ""),
    ("Ku wa gatandatu", "Saturday", ""),
    ("Ku cyumweru", "Sunday", ""),
    ("uyu munsi", "today", ""),
    ("ejo", "yesterday or tomorrow", "The verb in the sentence tells you which."),
    ("mu gitondo", "in the morning", ""),
    ("nijoro", "at night", ""),
]
FAMILY = [
    ("umuryango", "family", ""),
    ("mama", "mother", ""),
    ("papa", "father", ""),
    ("umwana", "child", "Plural: abana."),
    ("umuhungu", "boy or son", ""),
    ("umukobwa", "girl or daughter", ""),
    ("sogokuru", "grandfather", ""),
    ("nyogokuru", "grandmother", ""),
    ("musaza wanjye", "my brother (said by a woman)", ""),
    ("mushiki wanjye", "my sister (said by a man)", ""),
]
FOOD = [
    ("amazi", "water", ""), ("amata", "milk", ""), ("icyayi", "tea", ""),
    ("ikawa", "coffee", ""), ("umutobe", "juice", ""), ("umuceri", "rice", ""),
    ("ibirayi", "potatoes", ""), ("ibitoki", "cooking bananas", ""),
    ("ibishyimbo", "beans", ""), ("imboga", "vegetables", ""),
    ("inyama", "meat", ""), ("umugati", "bread", ""),
]
MARKET = [
    ("isoko", "market", ""),
    ("amafaranga", "money", ""),
    ("Ni angahe?", "How much is it?", ""),
    ("igiciro", "price", ""),
    ("Birahenze", "It is expensive", ""),
    ("Gabanya", "Lower the price", "Useful when bargaining."),
    ("Ndashaka amazi", "I want water", "Ndashaka means \u201cI want\u201d."),
    ("agaseke", "a lidded basket", ""),
]
UNDERSTANDING = [
    ("Ndabyumva", "I understand", ""),
    ("Simbyumva", "I do not understand", ""),
    ("Simbizi", "I do not know", ""),
    ("Vuga buhoro", "Speak slowly", ""),
    ("Subiramo", "Say it again", ""),
    ("Uvuga Icyongereza?", "Do you speak English?", ""),
    ("Uvuga Ikinyarwanda?", "Do you speak Kinyarwanda?", ""),
    ("gake", "a little", ""),
]
ANIMALS_AND_COLOURS = [
    ("inka", "cow", "Cows hold a special place in Rwandan culture."),
    ("ingagi", "gorilla", ""), ("inzovu", "elephant", ""), ("intare", "lion", ""),
    ("ihene", "goat", ""), ("inkoko", "chicken", ""), ("imbwa", "dog", ""),
    ("umweru", "white", ""), ("umukara", "black", ""), ("umutuku", "red", ""),
    ("umuhondo", "yellow", ""), ("ubururu", "blue", ""),
]

KINYARWANDA_COURSES = [
    ("kinyarwanda-beginners", "Kinyarwanda for beginners",
     "Greet people, be polite, introduce yourself and count.", [
         ("greetings", "Greetings", GREETINGS,
          "Rwandans take greetings seriously. Start every conversation with one.",
          "Kinyarwanda has one form for one friend and another for several people. "
          "Forms starting with M (Muraho, Mwaramutse) are for a group, or to be polite to an elder."),
         ("polite-words", "Polite words", POLITE, "The words you will use every day.", ""),
         ("introducing-yourself", "Introducing yourself", INTRODUCTIONS, "Say who you are.", ""),
         ("numbers", "Numbers 1 to 10", NUMBERS, "These are the forms used for counting.",
          "Before a noun, a number changes to agree with it: abantu babiri (two people), "
          "inka ebyiri (two cows)."),
         ("days-and-time", "Days and time", DAYS, "",
          "The days from Monday to Saturday are numbered: the first, the second, and so on."),
         ("family", "Family", FAMILY, "",
          "The word for a brother or sister depends on who is speaking."),
     ]),
    ("everyday-kinyarwanda", "Everyday Kinyarwanda",
     "Food, the market, asking people to repeat, animals and colours.", [
         ("food-and-drink", "Food and drink", FOOD, "", ""),
         ("at-the-market", "At the market", MARKET, "", ""),
         ("understanding", "Understanding each other", UNDERSTANDING,
          "What to say when the conversation moves too fast.", ""),
         ("animals-and-colours", "Animals and colours", ANIMALS_AND_COLOURS, "", ""),
     ]),
]

# (question, right answer, wrong answers)
CULTURE_COURSES = [
    ("rwandan-culture", "Rwandan culture", "Dance, art and the days that bring people together.", [
        ("dance-and-music", "Dance and music",
         "Intore is a Rwandan dance performed by a troupe. The dancers stand in lines that "
         "stand for the ranks of warriors, supported by songs and poems. UNESCO added it to "
         "the Intangible Cultural Heritage of Humanity in 2024.\n\n"
         "The inanga is a traditional stringed instrument, often played to accompany a singer.", [
             ("What is Intore?", "A Rwandan dance performed by a troupe",
              ["A kind of basket", "A harvest meal", "A painted wall"]),
             ("When did UNESCO add Intore to its heritage list?", "2024", ["2014", "2008", "1999"]),
             ("What do the lines of Intore dancers stand for?", "Ranks of warriors",
              ["Rows of crops", "Families at a wedding", "The hills of the country"]),
             ("What is an inanga?", "A stringed instrument", ["A drum", "A dance", "A flute"]),
         ]),
        ("art-and-craft", "Art and craft",
         "Imigongo are bold geometric pictures with raised lines, traditionally made by women "
         "with cow dung, ash and natural colours. The art is linked to the old kingdom of Gisaka "
         "in the east, and the patterns on this website are inspired by it.\n\n"
         "An agaseke is a finely woven basket with a pointed lid.", [
             ("What is traditionally used to make imigongo?", "Cow dung",
              ["Banana leaves", "Woven grass", "Carved stone"]),
             ("Which old kingdom is imigongo linked to?", "Gisaka", ["Buganda", "Kongo", "Mali"]),
             ("Who has traditionally made imigongo?", "Women", ["Only kings", "Only children"]),
             ("What is an agaseke?", "A woven basket with a pointed lid", ["A drum", "A spear"]),
         ]),
        ("festivals-and-community", "Festivals and community",
         "Umuganura is the national harvest day, a time to give thanks and share. It is "
         "celebrated on the first Friday of August.\n\n"
         "Umuganda is community work: on the last Saturday of each month, people come together "
         "to clean, plant and build.", [
             ("When is Umuganura celebrated?", "The first Friday of August",
              ["The last Saturday of each month", "The first day of January"]),
             ("What is Umuganura about?", "Giving thanks for the harvest",
              ["Choosing a leader", "Building houses"]),
             ("When does Umuganda take place?", "The last Saturday of each month",
              ["Every Sunday", "The first Friday of August"]),
             ("What do people do during Umuganda?", "Work together for the community",
              ["Sell cattle", "Hold dance competitions"]),
         ]),
    ]),
    ("cultures-of-africa", "Cultures of Africa", "Living traditions from across the continent.", [
        ("living-heritage", "Living heritage",
         "Kente is a fabric woven in strips in Ghana. Congolese rumba is music and dance shared "
         "by the two Congos. Burundi is known for the ritual dance of the royal drum, Senegal "
         "for ceebu j\u00ebn, a dish of rice and fish, and the Baganda of Uganda for making cloth "
         "from tree bark.", [
             ("Which country is kente cloth from?", "Ghana", ["Kenya", "Egypt", "Mali"]),
             ("Congolese rumba is shared by which countries?", "The two Congos",
              ["Rwanda and Burundi", "Ghana and Togo"]),
             ("Which country is known for the ritual dance of the royal drum?", "Burundi",
              ["Senegal", "Morocco", "Ghana"]),
             ("What is ceebu j\u00ebn?", "A rice and fish dish",
              ["A dance", "A kind of cloth", "A musical instrument"]),
             ("Who is known for making cloth from tree bark?", "The Baganda of Uganda",
              ["The Amhara of Ethiopia", "The Zulu of South Africa"]),
         ]),
    ]),
]

# (text, translation, meaning, language)
PROVERBS = [
    ("Inkingi imwe ntigera inzu.", "One pillar does not make a house.",
     "We need each other. What one person cannot do alone, people can do together.", "Kinyarwanda"),
    ("Uwitonze akama ishashi.", "The patient one milks the young cow.",
     "Patience and care achieve what looks difficult.", "Kinyarwanda"),
    ("Akabando k\u2019ubusaza gacibwa kare kakabikwa kure.",
     "The walking stick for old age is cut early and put away.",
     "Prepare for the future while you still can.", "Kinyarwanda"),
    ("Inshuti nyayo iboneka mu byago.", "A true friend is found in hard times.", "", "Kinyarwanda"),
    ("Akarenze umunwa karushya ihamagara.", "What has passed your lips is hard to call back.",
     "Think before you speak.", "Kinyarwanda"),
    ("Ntawihuta nk\u2019uwayobye.", "Nobody hurries like someone who is lost.",
     "Speed is no help if you are going the wrong way.", "Kinyarwanda"),
    ("Imbuto y\u2019umugisha yera ku giti cy\u2019umuruho.",
     "The fruit of blessing grows on the tree of hard work.", "", "Kinyarwanda"),
    ("Utazi ubwenge ashima ubwe.", "Whoever does not know wisdom praises their own.",
     "Listen to others before you praise yourself.", "Kinyarwanda"),
    ("Haraka haraka haina baraka.", "Hurry, hurry has no blessing.", "", "Swahili"),
    ("Umoja ni nguvu, utengano ni udhaifu.", "Unity is strength, division is weakness.", "", "Swahili"),
    ("Umuntu ngumuntu ngabantu.", "A person is a person through other people.", "", "Zulu"),
    ("Se wo were fi na wosankofa a yenkyi.",
     "It is not wrong to go back for what you forgot.",
     "The idea behind the Sankofa symbol: learn from the past.", "Twi"),
]

# (slug, name, region, capital, languages, summary, culture)
COUNTRIES = [
    ("rwanda", "Rwanda", "east", "Kigali", "Kinyarwanda, English, French, Swahili",
     "The land of a thousand hills, Intore dance and imigongo art.",
     "Intore dancers perform in lines supported by songs and poems. Imigongo painters build "
     "geometric patterns in black, white and red. Weavers make the agaseke basket.\n\n"
     "Umuganura gives thanks for the harvest each August, and Umuganda brings neighbours "
     "together for community work each month."),
    ("burundi", "Burundi", "east", "Gitega", "Kirundi, French, English",
     "Home of the ritual dance of the royal drum.",
     "Drummers carry large drums, play and dance in a performance that once belonged to the "
     "royal court. Kirundi, the national language, is very close to Kinyarwanda."),
    ("uganda", "Uganda", "east", "Kampala", "English, Swahili, Luganda and many others",
     "Many kingdoms and languages, and cloth made from bark.",
     "Among the Baganda, craftspeople beat the inner bark of the mutuba tree into a soft cloth "
     "that is worn at ceremonies."),
    ("kenya", "Kenya", "east", "Nairobi", "Swahili, English and many others",
     "Dozens of communities joined by Swahili.",
     "Maasai beadwork uses colour with meaning, and the Isukuti dance of the Isukha and Idakho "
     "communities marks weddings and other celebrations."),
    ("tanzania", "Tanzania", "east", "Dodoma", "Swahili, English and many others",
     "Where Swahili unites a very diverse people.",
     "The old Stone Town of Zanzibar shows centuries of exchange across the Indian Ocean. "
     "Tingatinga painting is known for bright animals."),
    ("ethiopia", "Ethiopia", "east", "Addis Ababa", "Amharic, Oromo, Tigrinya, Somali and others",
     "Its own script, its own calendar and the coffee ceremony.",
     "The Ge\u2019ez script is still used to write Amharic and Tigrinya. Meskel is celebrated "
     "with great bonfires, and coffee is roasted and shared in a long ceremony."),
    ("dr-congo", "DR Congo", "central", "Kinshasa", "French, Lingala, Swahili, Kikongo, Tshiluba",
     "The heart of Congolese rumba.",
     "Rumba, shared with the Republic of the Congo, is played and danced at celebrations and "
     "has influenced popular music across Africa."),
    ("ghana", "Ghana", "west", "Accra", "English, Twi, Ewe, Ga and others",
     "Kente weaving and Adinkra symbols.",
     "Weavers make kente in narrow strips that are sewn together. Adinkra symbols, such as "
     "Sankofa, carry ideas and proverbs."),
    ("nigeria", "Nigeria", "west", "Abuja", "English, Hausa, Yoruba, Igbo and hundreds more",
     "Hundreds of languages and great festivals.",
     "Durbar festivals bring decorated horse riders into northern cities. Yoruba Ifa is a "
     "body of verses and divination passed on by trained specialists."),
    ("senegal", "Senegal", "west", "Dakar", "French, Wolof and others",
     "Griots, hospitality (teranga) and ceebu j\u00ebn.",
     "Griots keep family histories in song. Ceebu j\u00ebn, rice cooked with fish and "
     "vegetables, is shared from a common bowl."),
    ("mali", "Mali", "west", "Bamako", "Bambara and other national languages, French",
     "The kora, the griots and mud architecture.",
     "Griots tell history while playing the kora or ngoni. In Djenn\u00e9, the town comes "
     "together to replaster its great mosque with earth."),
    ("egypt", "Egypt", "north", "Cairo", "Arabic",
     "Thousands of years of history along the Nile.",
     "Tahteeb, a game played with long sticks to music, goes back to ancient times and is "
     "still seen at festivals."),
    ("morocco", "Morocco", "north", "Rabat", "Arabic, Tamazight",
     "Arab and Amazigh traditions, markets and storytellers.",
     "In Jemaa el-Fna square in Marrakesh, storytellers, musicians and cooks gather each day."),
    ("south-africa", "South Africa", "south", "Pretoria, Cape Town, Bloemfontein",
     "12 official languages, including Zulu, Xhosa, Afrikaans and English",
     "Many peoples and the idea of ubuntu.",
     "Ubuntu expresses that we are human through one another. Zulu beadwork can carry messages "
     "in its colours and patterns."),
]

# (title, category, country slug, tags, content), used only with --author
SAMPLE_STORIES = [
    ("Imigongo: patterns from Gisaka", "craft", "rwanda", ["art", "patterns"],
     "Imigongo are raised geometric pictures in black, white and red. They are traditionally "
     "made by women, who shape the lines on a board with cow dung and then paint them.\n\n"
     "Have you seen imigongo in a home near you? Tell us in the comments."),
    ("Umuganura: sharing the first harvest", "tradition", "rwanda", ["harvest", "family"],
     "On the first Friday of August, Rwandans celebrate Umuganura. It is a day to give thanks, "
     "to share food and to look at what was achieved during the year.\n\n"
     "How does your family mark this day?"),
    ("One pillar does not make a house", "proverb", "rwanda", ["wisdom", "unity"],
     "Inkingi imwe ntigera inzu. The proverb reminds us that a house needs more than one "
     "support, and so does a person.\n\nWhich proverb did you learn from your elders?"),
]
