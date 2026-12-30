"""Ikeshamvugo: the first set of words, collected from Rwandan sources.

A Kinyarwanda teacher should read through them before learners rely on them. Books do
not always agree; where they differ the note says so. You can change any word in the
admin portal, and loading the content again never overwrites your changes.
"""

COURSE = (
    "ikeshamvugo", "Ikeshamvugo",
    "The special, respectful words for the king, drums, milk, cows and more.",
)

# Sources
REB_HOMES = "https://elearning.reb.rw/course/view.php?id=769"
REB_ANIMALS = "https://elearning.reb.rw/course/section.php?id=3561"
REB_WILD = "https://elearning.reb.rw/course/section.php?id=961"
REB_P5 = "https://www.scribd.com/document/796287368/P5-Kinyarwanda-TG-Adapted"
REB_S5 = "https://www.scribd.com/document/784048517/Kinyarwanda-S5-SB"
WIKIRWANDA = "http://wikirwanda.blogspot.com/2008/03/ntibavuga-bavuga-ikeshamvugo.html"
IGICUMBI = "https://igicumbi.com/ikeshamvugo-ku-mwami/"
BANGAMBIKI = "https://bangambiki.wordpress.com/2011/03/19/ikeshamvugo-numwami/"
NYC = ("https://www.nyc.gov.rw/fileadmin/templates/template_new/documents/"
       "Imivugire_yemewe_y_Ikinyarwanda.pdf")
MURENGERA = "http://murengerantwari.unblog.fr/2009/05/08/ntibavuga-bavuga-ikeshamvugo/"

# (slug, title, title in Kinyarwanda, introduction, sources, words)
# A word is (what to say, what it means, what not to say, note).
TOPICS = [
    ("umwami", "The king", "Umwami",
     "The king was not spoken of like other people. Even dying, sitting and eating had "
     "their own words for him.",
     [IGICUMBI, BANGAMBIKI, NYC],
     [
         ("gutanga", "to die, said of the king", "gupfa", ""),
         ("umugogo", "the king's body after death", "umurambo w'umwami", ""),
         ("kwima ingoma", "to become king", "kujya ku ngoma", ""),
         ("ingoro", "the palace", "inzu y'umwami", ""),
         ("inteko", "the king's seat", "intebe y'umwami", ""),
         ("igisasiro", "the king's bed", "uburiri bw'umwami", ""),
         ("guteka", "to sit, said of the king", "kwicara",
          "In everyday speech guteka means to cook."),
         ("kurora", "to eat, said of the king", "kurya", "Some books give gufungura."),
         ("kwibikira", "to go to sleep, said of the king", "kuryama", ""),
         ("kwibambura", "to get up, said of the king", "kubyuka", ""),
         ("kuberama", "to be ill, said of the king", "kurwara", ""),
         ("kurambagira", "to walk or travel, said of the king", "kugenda", ""),
         ("kumuramya", "to honour the king", "kumuha ikuzo", ""),
         ("umwamikazi", "the queen, the king's wife", "umugore w'umwami", ""),
         ("umugabekazi", "the queen mother", "nyina w'umwami", ""),
         ("ibikomangoma", "princes and princesses", "abana b'umwami",
          "One of them is igikomangoma."),
     ]),
    ("ingoma", "The royal drum", "Ingoma",
     "Drums, above all the royal drum Kalinga, stood for the king's power, so they are "
     "spoken of with respect.",
     [WIKIRWANDA, REB_P5],
     [
         ("gusuka", "to start sounding, said of a drum", "gutangira kuvuga", ""),
         ("gutunga", "to stop sounding, said of a drum", "kurangiza kuvuga", ""),
         ("gukoshwa", "to be bought, said of a drum", "kugurwa", ""),
         ("kujishwa", "to be hung up, said of a drum", "kumanikwa", ""),
     ]),
    ("amata-n-inka", "Milk and cows", "Amata n'inka",
     "Cows and milk are at the heart of Rwandan life, and have many words of their own.",
     [WIKIRWANDA, REB_S5],
     [
         ("kuyabuganiza", "to pour milk into the churn", "kuyasuka mu gisabo", ""),
         ("gusobanura", "to take the butter out", "kuyavanamo amavuta", ""),
         ("guhumuza", "to finish washing the milk pot", "kurangiza koza icyansi", ""),
         ("kuyabyarira", "to pour milk away on purpose", "kumena amata ubishaka",
          "Some books give kuyabikira."),
         ("kuyabogora", "to spill milk by accident", "kumena amata utabishaka", ""),
         ("igisabo", "the gourd for churning milk", "igicuma bacundamo amata", ""),
         ("icyansi", "a wooden milk pot", "igicuma bashyiramo amata", ""),
         ("uruhimbi", "the place where milk pots are kept", "aho batereka amata", ""),
         ("umuhondo", "the first milk after a calf is born", "amata y'inka ikibyara", ""),
         ("ikivuguto", "milk that has turned thick and sour", "amata amaze kuvura", ""),
         ("guhumuza", "to finish milking", "kurangiza gukama", ""),
         ("gukumira", "to drive cattle back", "gusubiza inka inyuma", ""),
     ]),
    ("ibikoresho", "Household things", "Ibikoresho",
     "The isekuru (a wooden mortar) and the ingobyi (a carrier used for the sick and for "
     "brides) are also spoken of with care.",
     [REB_P5],
     [
         ("kujisha", "to hang up the mortar", "kumanika", "Said of the isekuru."),
         ("kururutswa", "to be put down", "guturwa", "Said of the isekuru."),
         ("gukura", "to get old", "gusaza", "Said of the isekuru and the ingobyi."),
         ("kuramvurwa", "to be carved", "kubazwa", "Said of the isekuru."),
         ("kuyihanagura", "to clean the carrier", "kuyimesa", "Said of the ingobyi."),
         ("kuyikosha", "to buy the carrier", "kuyigura", "Said of the ingobyi."),
         ("umuhini", "the pestle", "igiti basekurisha", ""),
     ]),
    ("amajwi", "Sounds of animals and things", "Amajwi",
     "Each animal, and many things, have their own verb for the sound they make.",
     [MURENGERA, WIKIRWANDA, REB_WILD],
     [
         ("Inka irabira", "The cow moos", "", ""),
         ("Intama iratama", "The sheep bleats", "", ""),
         ("Ihene irahebeba", "The goat bleats", "", ""),
         ("Imbwa iramoka", "The dog barks", "", ""),
         ("Intare iratontoma", "The lion roars", "", ""),
         ("Impyisi irahuma", "The hyena calls", "", ""),
         ("Isake irabika", "The cockerel crows", "", ""),
         ("Inkokokazi irateteza", "The hen cackles", "", ""),
         ("Inuma iraguguza", "The dove coos", "", ""),
         ("Inyoni zirajwigira", "The birds chirp", "", ""),
         ("Umusambi urahiga", "The crowned crane calls", "", ""),
         ("Igikeri kiragonga", "The frog croaks", "", ""),
         ("Umugezi urasuma", "The river roars", "", ""),
         ("Indege irahinda", "The aeroplane rumbles", "", ""),
         ("Isuka irarangira", "The hoe rings", "", ""),
     ]),
    ("ibyana-n-amatsinda", "Young ones and groups", "Ibyana n'amatsinda",
     "Young animals and groups of animals each have a name.",
     [REB_S5, REB_ANIMALS],
     [
         ("abana", "children, the young of people", "", ""),
         ("inyana", "calves", "", "Also imitavu."),
         ("ibibwana", "puppies", "", ""),
         ("imishwi", "chicks", "", ""),
         ("ibyana by'intare", "lion cubs", "", ""),
         ("ishyo ry'inka", "a herd of cows", "", ""),
         ("umukumbi w'intama", "a flock of sheep", "", ""),
         ("irumbo ry'inzuki", "a swarm of bees", "", ""),
     ]),
    ("intaho", "Homes of people and animals", "Intaho",
     "Where someone goes home to has its own word too.",
     [REB_HOMES, REB_ANIMALS],
     [
         ("Umuntu ataha mu nzu", "A person goes home to a house", "", ""),
         ("Umwami ataha mu ngoro", "The king goes home to a palace", "", ""),
         ("Inyoni zitaha mu cyari", "Birds go home to a nest", "", ""),
         ("Inka zirara mu kiraro", "Cows sleep in a cattle shed", "", ""),
         ("Inyana zirara mu ruhongore", "Calves sleep in a calf pen", "", ""),
         ("Imbeba itaha mu muheno", "A rat goes home to a burrow", "", ""),
         ("Impyisi itaha mu isenga", "A hyena goes home to a den", "", ""),
         ("Inzoka itaha mu mwobo", "A snake goes home to a hole", "", ""),
         ("Inkoko zitaha mu kibuti", "Hens go home to a hen house", "", ""),
         ("Inzuki ziba mu mutiba", "Bees live in a hive", "", ""),
     ]),
]
