"""One filled example for each kind of content, to show how to add more.

Each field is (the form's field name or "", the words on the page, what to write).
"""

EXAMPLES = {
    "chapter": {
        "name": "Chapter", "add": "manage_chapter_new", "needs": "learn.add_lesson",
        "fields": [
            ("", "Course", "Everyday Kinyarwanda"),
            ("title", "Title", "Asking the price"),
            ("intro", "Short introduction", "Useful words for the market."),
            ("body", "Text in English",
             "At a Rwandan market you greet the seller first, then you ask the price."),
            ("body_rw", "Text in Kinyarwanda",
             "Ku isoko ubanza gusuhuza umucuruzi, ukabona kubaza igiciro."),
            ("", "Words (Kinyarwanda, English)",
             "Ni angahe? = How much is it? / Gabanya gato = Lower it a little"),
            ("", "Quiz question", "How do you ask the price?"),
            ("", "Right answer", "Ni angahe?"),
            ("", "Wrong answers", "Amakuru? / Murabeho"),
        ],
        "tip": "Save it, record the words under Word sounds, then send it for review.",
    },
    "word": {
        "name": "Word sound", "add": "manage_sounds", "needs": "learn.change_lesson",
        "fields": [
            ("", "Word", "Murakoze (thank you)"),
            ("", "1", "Open Word sounds and choose the word."),
            ("", "2", "Press Start recording and say the word once, slowly."),
            ("", "3", "Press Stop, listen, then press Save and go to the next word."),
        ],
        "tip": "Ask someone who speaks Kinyarwanda well to record. Use a quiet room.",
    },
    "ikeshamvugo": {
        "name": "Ikeshamvugo word", "add": "manage_chapters", "needs": "learn.change_lesson",
        "fields": [
            ("", "Chapter", "Open a chapter of the Ikeshamvugo course"),
            ("", "Kinyarwanda", "gutanga"),
            ("", "English", "to die, said of the king"),
            ("", "Do not say", "gupfa"),
            ("", "Note", "Say when and to whom the word is used."),
        ],
        "tip": "Check the word in a book or with a teacher before you add it.",
    },
    "picture": {
        "name": "Picture", "add": "manage_media_new", "needs": "culture.add_mediaitem",
        "fields": [
            ("", "Kind", "Picture"),
            ("title", "Title", "Agaseke baskets"),
            ("description", "Description",
             "Tall baskets with pointed lids, woven by hand. Families give them at weddings."),
            ("", "Country", "Rwanda"),
            ("credit", "Made by", "Your name. My own photo, free to use here."),
            ("", "File", "agaseke.jpg (JPG, PNG or WebP, up to 10 MB)"),
        ],
        "tip": "Ask the people in a photo before you share it.",
    },
    "video": {
        "name": "Video", "add": "manage_media_new", "needs": "culture.add_mediaitem",
        "fields": [
            ("", "Kind", "Video"),
            ("title", "Title", "Intore practice at school"),
            ("description", "Description", "Young dancers practise the steps with drums."),
            ("credit", "Made by", "Filmed by your name, with permission of the dancers."),
            ("", "File", "intore.mp4 (up to 100 MB)"),
            ("", "Cover picture", "One clear picture from the dance"),
        ],
        "tip": "Short videos of one or two minutes load faster on a phone.",
    },
    "sound": {
        "name": "Sound", "add": "manage_media_new", "needs": "culture.add_mediaitem",
        "fields": [
            ("", "Kind", "Sound"),
            ("title", "Title", "An inanga song"),
            ("description", "Description", "A song played on the inanga, and what it is about."),
            ("credit", "Made by", "Played by the musician's name, shared with permission."),
            ("", "File", "inanga.mp3 (up to 20 MB)"),
        ],
        "tip": "Do not upload songs from the radio or the internet without permission.",
    },
    "book": {
        "name": "Book", "add": "manage_media_new", "needs": "culture.add_mediaitem",
        "fields": [
            ("", "Kind", "Book"),
            ("title", "Title", "Stories told by our grandparents"),
            ("description", "Description", "Ten short stories collected by our class."),
            ("credit", "Made by", "Written by our class. Free to share."),
            ("", "File", "stories.pdf (up to 25 MB)"),
            ("", "Cover picture", "The first page as a picture"),
        ],
        "tip": "Only your own book, or one you are allowed to share.",
    },
    "event": {
        "name": "Event", "add": "manage_event_new", "needs": "culture.add_event",
        "fields": [
            ("title", "Event name", "Umuganura harvest celebration"),
            ("description", "Description",
             "We share food from the first harvest, with drums and dance. Everyone is welcome."),
            ("location", "Place", "Nyanza, Southern Province"),
            ("", "Date and time", "The first Friday of August, 09:00"),
        ],
        "tip": "Write the real place and time, so people can come.",
    },
    "country": {
        "name": "Country", "add": "manage_country_new", "needs": "culture.add_country",
        "fields": [
            ("name", "Name", "South Sudan"),
            ("", "Region", "East Africa"),
            ("summary", "One sentence", "A young country where the White Nile flows."),
            ("capital", "Capital", "Juba"),
            ("languages", "Languages", "English, Arabic and many local languages"),
            ("culture", "Culture", "Write about food, music, dance, dress and greetings."),
        ],
        "tip": "Add a picture you are allowed to use.",
    },
    "proverb": {
        "name": "Proverb", "add": "manage_proverb_new", "needs": "culture.add_proverb",
        "fields": [
            ("text", "Proverb", "Ifuni ibagara ubucuti ni akarenge."),
            ("translation", "In English", "The hoe that weeds friendship is the foot."),
            ("meaning", "What it teaches", "Friendship stays strong when you visit each other."),
            ("language", "Language", "Kinyarwanda"),
        ],
        "tip": "Ask an elder how the proverb is said and when.",
    },
    "story": {
        "name": "Story", "add": "my_story_create", "needs": None,
        "fields": [
            ("title", "Story title", "Gusaba: asking for the bride"),
            ("content", "Story content",
             "Before a wedding, the young man's family visits the young woman's family to ask "
             "for her. An elder speaks for each side, with proverbs and much laughter."),
            ("", "Cultural category", "Tradition"),
            ("", "Country", "Rwanda"),
            ("tags", "Tags", "wedding, family"),
        ],
        "tip": "Tell it as your own family does it, and say where it comes from.",
    },
    "session": {
        "name": "Live session", "add": "manage_session_new", "needs": "learn.add_livesession",
        "fields": [
            ("title", "Title", "Practise greetings together"),
            ("description", "Description",
             "We greet, introduce ourselves and help each other kindly. Bring one question."),
            ("", "Date and time", "Saturday at 10:00"),
            ("duration_minutes", "Length in minutes", "45"),
            ("join_url", "Join link", "https://meet.example.com/greetings"),
        ],
        "tip": "Use your own meeting link. Plan a few days ahead, so students can register.",
    },
    "discussion": {
        "name": "Discussion", "add": "forum_new", "needs": None,
        "fields": [
            ("title", "Your question or subject", "How do you greet an elder?"),
            ("", "Pillar", "Ururimi (language)"),
            ("body", "Explain",
             "I am visiting my grandmother's village. What should I say first?"),
        ],
        "tip": "Ask one clear question. Do not share phone numbers or private details.",
    },
    "profile": {
        "name": "Profile", "add": None, "needs": None,
        "fields": [
            ("bio", "Bio", "I am learning Kinyarwanda and I like traditional dance."),
            ("region", "District or region", "Huye"),
            ("language", "Languages you speak", "Kinyarwanda, English"),
            ("", "Your cultural role", "Learner"),
        ],
        "tip": "Other members can read your profile. Leave out your address and phone number.",
    },
    "suggestion": {
        "name": "Suggestion", "add": None, "needs": None,
        "fields": [
            ("text", "Your suggestion", "Add a short video to every chapter about dance."),
        ],
        "tip": "Say what to change and who it would help.",
    },
}
