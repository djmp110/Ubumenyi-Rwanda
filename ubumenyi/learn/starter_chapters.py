"""Starter chapters for the four pillars.

These are short introductions written to get the platform going. A teacher or
elder should read them, correct them and add the Kinyarwanda text before real
use. Everything here can be edited under Manage site.
"""

# (slug, title, title_rw, description, order)
PILLARS = [
    ("language", "Language", "Ururimi",
     "Speak, read and write Kinyarwanda, and learn its proverbs.", 1),
    ("history", "History", "Amateka",
     "From the old kingdom to today: how Rwanda came to be what it is.", 2),
    ("arts-and-music", "Arts and music", "Ubugeni n'umuziki",
     "Drums, inanga, dance, poetry, imigongo and weaving.", 3),
    ("heritage-and-environment", "Heritage and environment", "Umurage n'ibidukikije",
     "National parks, places to remember, food and ceremonies.", 4),
]

# Courses that existed already: which pillar each belongs to.
COURSE_PILLARS = {
    "rwandan-culture": "arts-and-music",
}

HISTORY_SOURCES = (
    "https://en.wikipedia.org/wiki/Timeline_of_Rwandan_history\n"
    "https://judiciariesworldwide.fjc.gov/country-profile/rwanda"
)

# (slug, title, description, subject, pillar, chapters)
# chapter: (slug, title, title_rw, intro, body, sources, questions)
# question: (prompt, right answer, wrong answers)
COURSES = [
    ("kinyarwanda-reading-and-proverbs", "Reading, writing and proverbs",
     "How Kinyarwanda is written, and the wisdom it carries.", "kinyarwanda", "language", [
         ("reading-and-writing", "Reading and writing", "Gusoma no kwandika",
          "Kinyarwanda is written with the same letters as English.",
          "Kinyarwanda is a Bantu language. It is one of Rwanda's official languages, with "
          "English, French and Swahili.\n\n"
          "There are five vowels: a, e, i, o, u. Each one is pronounced. Groups of letters such "
          "as ny, sh, cy, mw and rw are read together as one sound. Kinyarwanda also uses tones, "
          "which everyday writing does not show, so listen to speakers.\n\n"
          "Words change at the beginning. One person is umuntu, many people are abantu. One "
          "thing is ikintu, many things are ibintu. One child is umwana, many are abana.",
          "", [
              ("How many vowels does Kinyarwanda use?", "Five", ["Three", "Seven", "Ten"]),
              ("What is the plural of umuntu (a person)?", "abantu", ["ibintu", "abana"]),
              ("What is the plural of ikintu (a thing)?", "ibintu", ["abantu", "imintu"]),
              ("Does everyday writing show the tones?", "No", ["Yes, always"]),
          ]),
         ("proverbs", "Proverbs", "Imigani migurano",
          "A proverb says a lot in few words.",
          "Elders use proverbs, imigani migurano, to advise, to warn and to teach.\n\n"
          "Inkingi imwe ntigera inzu: one pillar does not make a house. We need each other.\n\n"
          "Inshuti nyayo iboneka mu byago: a true friend is found in hard times.\n\n"
          "Akarenze umunwa karushya ihamagara: what has passed your lips is hard to call back. "
          "Think before you speak.",
          "", [
              ("What does \"Inkingi imwe ntigera inzu\" teach?", "We need each other",
               ["Build your house early", "Never trust a stranger"]),
              ("When is a true friend found, says the proverb?", "In hard times",
               ["At a wedding", "At harvest time"]),
              ("What is hard to call back?", "Words you have said",
               ["A cow that ran away", "A friend who left"]),
          ]),
     ]),

    ("history-of-rwanda", "History of Rwanda", "Five chapters, from the kingdom to today.",
     "culture", "history", [
         ("the-kingdom", "The kingdom of Rwanda", "Ubwami bw'u Rwanda",
          "Before colonial rule, Rwanda was a kingdom led by a king, the mwami.",
          "By 1700 there were several kingdoms in the region. From the middle of the 1700s the "
          "Kingdom of Rwanda, ruled by the Nyiginya dynasty, became the strongest of them.\n\n"
          "The kingdom grew further under King Kigeli IV Rwabugiri in the late 1800s. The royal "
          "drum, Kalinga, was the sign of royal power.\n\n"
          "Cattle were central to life and to relationships between families.",
          HISTORY_SOURCES, [
              ("What was the king of Rwanda called?", "Mwami", ["Kabaka", "Sultan"]),
              ("Which dynasty ruled the Kingdom of Rwanda?", "Nyiginya", ["Solomonic", "Luba"]),
              ("Under which king did the kingdom grow in the late 1800s?", "Kigeli IV Rwabugiri",
               ["Mutara III Rudahigwa", "Yuhi V Musinga"]),
              ("What was Kalinga?", "The royal drum", ["A royal palace", "A river"]),
          ]),
         ("colonial-rule", "Colonial rule", "Ubukoloni mu Rwanda",
          "Germany, and then Belgium, ruled Rwanda for more than sixty years.",
          "In 1897 Rwanda became part of German East Africa.\n\n"
          "In 1916, during the First World War, Belgian forces took over. Belgium then governed "
          "Ruanda-Urundi with the approval of the League of Nations, and later of the United "
          "Nations.\n\n"
          "In the 1930s the colonial administration gave people identity cards that recorded "
          "them as Hutu, Tutsi or Twa. This hardened divisions between Rwandans, with terrible "
          "results later.",
          HISTORY_SOURCES, [
              ("Which country ruled Rwanda first?", "Germany", ["Britain", "France"]),
              ("Which country took over in 1916?", "Belgium", ["Portugal", "Italy"]),
              ("What did identity cards from the 1930s record?", "Ethnic group",
               ["Religion", "School level"]),
              ("What did those cards do?", "Hardened divisions between Rwandans",
               ["Ended all divisions"]),
          ]),
         ("independence", "Independence", "Ubwigenge",
          "Rwanda became independent on 1 July 1962.",
          "The years before independence were violent. From 1959 many Tutsi were killed or "
          "forced to flee the country.\n\n"
          "A vote in 1961 ended the monarchy. Rwanda became independent on 1 July 1962, which "
          "is celebrated every year as Independence Day.\n\n"
          "Independence did not bring equality or peace for all. Discrimination against Tutsi "
          "continued, and many refugees were not allowed to return.",
          HISTORY_SOURCES, [
              ("When did Rwanda become independent?", "1 July 1962",
               ["4 July 1994", "1 February 1960"]),
              ("What did the 1961 vote end?", "The monarchy", ["The use of Kinyarwanda"]),
              ("What happened to many Tutsi from 1959?", "They were killed or forced to flee",
               ["They formed the government"]),
          ]),
         ("genocide-against-the-tutsi", "The 1994 Genocide against the Tutsi",
          "Jenoside yakorewe Abatutsi",
          "A chapter to read with care and respect.",
          "From April to July 1994, in about one hundred days, around one million people were "
          "killed. They were overwhelmingly Tutsi. Hutu who refused to take part or who tried "
          "to protect others were also killed.\n\n"
          "The genocide was planned and organised. Years of hate propaganda had prepared it.\n\n"
          "The Rwandan Patriotic Front stopped the genocide in July 1994.\n\n"
          "Every year, from 7 April, Rwandans remember the victims. This time of remembrance is "
          "called Kwibuka, which means \"to remember\".",
          HISTORY_SOURCES + "\nhttps://whc.unesco.org/en/decisions/8432", [
              ("Against whom was the 1994 genocide committed?", "The Tutsi",
               ["The Belgians", "People of one town"]),
              ("When did the genocide take place?", "April to July 1994",
               ["January to March 1990", "July 1962"]),
              ("Who stopped the genocide?", "The Rwandan Patriotic Front",
               ["The colonial government"]),
              ("What is Kwibuka?", "The time of remembrance", ["A harvest festival", "A dance"]),
          ]),
         ("unity-and-reconciliation", "Unity and reconciliation", "Ubumwe n'ubwiyunge",
          "How Rwandans have worked to live together again.",
          "After the genocide, the courts could not handle so many cases. Rwanda used Gacaca, "
          "community courts inspired by a traditional way of settling disputes. They worked "
          "across the country from 2005, handled almost two million cases and closed in 2012. "
          "People have praised them and also criticised how fair some trials were.\n\n"
          "Unity is also built every day: by remembering together, by teaching the history "
          "honestly, and through community work such as Umuganda.",
          "https://www.hrw.org/report/2011/05/31/justice-compromised/"
          "legacy-rwandas-community-based-gacaca-courts\n"
          "https://undp.org/node/253066", [
              ("What were the Gacaca courts?", "Community courts",
               ["Military courts", "Courts abroad"]),
              ("When did the Gacaca courts close?", "2012", ["1996", "2005"]),
              ("What is Umuganda?", "Community work", ["A royal drum", "A basket"]),
          ]),
     ]),

    ("arts-of-rwanda", "Drums, inanga, weaving and poetry",
     "The sounds, objects and words of Rwandan art.", "culture", "arts-and-music", [
         ("drums", "Drums", "Ingoma", "The drum, ingoma, has a special place in Rwanda.",
          "Drums are played in groups, with drums of different sizes and voices. They open "
          "celebrations and accompany dancers.\n\n"
          "In the kingdom, drums were signs of power. The royal drum Kalinga stood for the king "
          "and the country.",
          "https://artsandculture.google.com/story/ugVxukGVir29dQ", [
              ("What is a drum called in Kinyarwanda?", "Ingoma", ["Inanga", "Agaseke"]),
              ("How are Rwandan drums often played?", "In groups",
               ["Only one at a time", "Only at night"]),
              ("What was Kalinga?", "The royal drum", ["A dance", "A poem"]),
          ]),
         ("inanga-and-song", "Inanga and song", "Inanga n'indirimbo",
          "A quiet instrument for stories.",
          "The inanga is a stringed instrument made from a hollowed piece of wood with strings "
          "stretched across it. The player often sings or speaks to it.\n\n"
          "Songs carry history, advice and praise. They are sung at weddings, at work, when "
          "welcoming a child and when remembering.",
          "", [
              ("What kind of instrument is the inanga?", "A stringed instrument",
               ["A wind instrument", "A drum"]),
              ("What is the inanga's body made from?", "Wood", ["Clay", "Metal"]),
              ("What can Rwandan songs carry?", "History, advice and praise",
               ["Only jokes"]),
          ]),
         ("agaseke", "Agaseke: the woven basket", "Agaseke",
          "A small basket with a pointed lid.",
          "The agaseke is woven by hand with great care, traditionally by women. It has a "
          "pointed lid and often a geometric pattern.\n\n"
          "It is used to carry gifts, especially at weddings. It has also become a symbol of "
          "women earning their own living through craft.",
          "https://artsandculture.google.com/story/HQWhYjNwebFZHQ", [
              ("What shape is the lid of an agaseke?", "Pointed", ["Flat", "Square"]),
              ("Who has traditionally woven agaseke?", "Women", ["Only chiefs"]),
              ("At which event is an agaseke often given?", "A wedding",
               ["A football match", "An election"]),
          ]),
         ("poetry", "Poetry: ibisigo and ibyivugo", "Ibisigo n'ibyivugo",
          "Poems that kept history before it was written down.",
          "Ibisigo are dynastic poems. Court poets composed them and learned them by heart to "
          "praise kings and keep the memory of their reigns.\n\n"
          "Ibyivugo are self-praise poems. A warrior recited one to tell of his courage.\n\n"
          "Today people still compose and recite poetry, especially to honour heroes.",
          "https://en.wikipedia.org/wiki/Ibitekerezo\n"
          "https://ajol.info/index.php/rjsshb/article/view/198337/187020", [
              ("What are ibisigo?", "Dynastic poems", ["Woven baskets", "Farm tools"]),
              ("What did a warrior do in an icyivugo?", "Praised his own courage",
               ["Asked for food", "Named the months"]),
              ("How were these poems kept?", "Learned by heart", ["Printed in books"]),
          ]),
     ]),

    ("heritage-and-environment", "Land and heritage",
     "What Rwanda protects, remembers, cooks and celebrates.", "culture",
     "heritage-and-environment", [
         ("national-parks", "National parks", "Pariki z'Igihugu",
          "Rwanda protects four national parks.",
          "Volcanoes National Park, in the north, is home to mountain gorillas. Each year the "
          "Kwita Izina ceremony gives names to baby gorillas.\n\n"
          "Akagera National Park, in the east, has savanna, lakes, lions and rhinos.\n\n"
          "Nyungwe National Park, in the south-west, is an old mountain rainforest with "
          "chimpanzees. It joined the UNESCO World Heritage List in 2023.\n\n"
          "Gishwati-Mukura National Park, in the west, protects two forests that are recovering.",
          "https://en.wikipedia.org/wiki/National_parks_of_Rwanda\n"
          "https://whc.unesco.org/en/news/2612", [
              ("Where do Rwanda's mountain gorillas live?", "Volcanoes National Park",
               ["Akagera National Park", "Lake Kivu"]),
              ("Which park has savanna, lions and rhinos?", "Akagera",
               ["Nyungwe", "Gishwati-Mukura"]),
              ("Which park joined the World Heritage List in 2023?", "Nyungwe",
               ["Akagera", "Volcanoes"]),
              ("What is Kwita Izina?", "A ceremony naming baby gorillas",
               ["A kind of drum", "A forest"]),
          ]),
         ("cultural-sites", "Places that keep memory", "Ahantu ndangamurage",
          "Museums and memorials you can visit.",
          "In Nyanza, the King's Palace Museum shows how the royal court lived, with a rebuilt "
          "royal house. Nyanza was the royal capital from 1898 to 1962.\n\n"
          "In Huye, the Ethnographic Museum, opened in 1989, keeps tools, baskets, drums and "
          "clothing from daily life.\n\n"
          "The genocide memorial sites of Nyamata, Murambi, Gisozi and Bisesero are places of "
          "remembrance. They joined the UNESCO World Heritage List in 2023. Visit them quietly "
          "and with respect.",
          "https://artsandculture.google.com/story/ZQWRgU4HgpsrNQ\n"
          "https://www.rwandaheritage.gov.rw/en/museum-and-heritages-sites-management-division-1\n"
          "https://whc.unesco.org/en/decisions/8432", [
              ("Where is the King's Palace Museum?", "Nyanza", ["Rubavu", "Musanze"]),
              ("Where is the Ethnographic Museum?", "Huye", ["Kayonza", "Gicumbi"]),
              ("Which of these is a genocide memorial site?", "Murambi",
               ["Akagera", "Nyungwe"]),
          ]),
         ("traditional-food", "Traditional food", "Amafunguro gakondo",
          "Food from the farm, shared together.",
          "Common foods are beans (ibishyimbo), sweet potatoes (ibijumba), cooking bananas "
          "(ibitoke), sorghum and cassava.\n\n"
          "Ubugari is a firm paste made from cassava or maize flour. Isombe is made from "
          "pounded cassava leaves.\n\n"
          "Milk is precious. Ikivuguto is thick fermented milk. Igikoma is a thin porridge of "
          "sorghum or maize.",
          "https://en.wikipedia.org/wiki/Rwandan_cuisine", [
              ("What is isombe made from?", "Cassava leaves", ["Bananas", "Milk"]),
              ("What is ikivuguto?", "Fermented milk", ["A bean dish", "A banana drink"]),
              ("What are ibijumba?", "Sweet potatoes", ["Beans", "Peanuts"]),
          ]),
         ("ceremonies", "Ceremonies of family life", "Imihango gakondo",
          "Marriage joins two families, not only two people.",
          "In gusaba, the groom's family formally asks the bride's family for her hand. In "
          "gukwa, they give the bride price, traditionally cows.\n\n"
          "After the wedding comes gutwikurura, when the bride's family visits the couple's "
          "home and the bride takes up her new life there.\n\n"
          "A new child is welcomed with kwita izina, the naming ceremony. Customs differ "
          "between families, so ask your elders how yours does it.",
          "https://www.newtimes.co.rw/article/30437/news/culture/"
          "a-look-back-at-traditional-rwandan-marriage-and-evolution-of-dowry-giving", [
              ("What happens in gusaba?", "The groom's family asks for the bride",
               ["The harvest is shared", "A child is named"]),
              ("What was traditionally given in gukwa?", "Cows", ["Drums", "Land"]),
              ("What is kwita izina for a baby?", "Naming the child",
               ["The first haircut", "The first day of school"]),
          ]),
     ]),
]
