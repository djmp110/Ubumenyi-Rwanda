"""The words of the examples that fill an empty site (see the seed_examples command).

Every title starts with "Example: " and every text says it is an example, so that nobody
takes them for something a real member wrote.
"""

# The account that owns the examples. It has no password, so nobody can sign in to it.
# Deleting it in the Django admin removes every example at once.
ACCOUNT = "ubumenyi_examples"

ACCOUNT_BIO = "This account holds the examples on the site. Nobody can sign in to it."

NOTE = "\n\n(This is an example. Write your own to replace it.)"

# pillar, question, explanation, first reply
DISCUSSIONS = [
    ("language", "How do you greet someone in the morning?",
     "I am learning greetings. What do you say in the morning, and what do you say later?",
     "In the morning say Mwaramutse. Later in the day say Mwiriwe."),
    ("history", "Which place would you visit to learn about the past?",
     "Our class is planning a visit. Which museum or historical place would you choose?",
     "The King's Palace Museum in Nyanza is a good start. You can see a royal house there."),
    ("arts-and-music", "Which Rwandan dance would you like to learn?",
     "I want to learn the steps of the Intore. What should I practise first?",
     "Start by listening to the drum and marking the beat with your feet."),
    ("heritage-and-environment", "What do you do for Umuganda where you live?",
     "On the last Saturday of the month people work together. What does your village do?",
     "We clean the paths and plant young trees near the school."),
]

# title, pillar, days from now, minutes, description
SESSIONS = [
    ("Practise greetings together", "language", 7, 45,
     "We greet, introduce ourselves and help each other kindly. Bring one question."),
    ("Drums and dance for beginners", "arts-and-music", 14, 60,
     "We listen to the drum, mark the beat and try three first steps."),
]
SESSION_PLACE = "Example only: no real meeting"

# A story with a short video. It is added first, so the ones with pictures are listed first.
VIDEO_STORY = ("Our drum group practises on Saturday", "song", "rwanda", ["drums"],
               "We start slowly and listen to the biggest drum. Watch the short animation.")

# A file that comes with the project for each story: the video story, then the starter ones.
STORY_FILES = [("video", "video", "ingoma-drums"), ("image", "picture", "imigongo"),
               ("image", "picture", "umuganura"), ("image", "picture", "royal-house")]

STORY_COMMENT = "Example comment: My family does this too. We eat together and thank the elders."
MEDIA_COMMENT = "Example comment: Thank you for sharing this. I learned something new."
CHAPTER_COMMENT = "Example comment: I practised these words with a friend. Murakoze!"
SUGGESTION = "Example suggestion: Add more children's books in Kinyarwanda."
