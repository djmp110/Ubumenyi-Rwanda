# Ubumenyi

A culture platform about Rwanda and its neighbours (Burundi, Uganda, Tanzania, DR Congo and Kenya), where you can also learn Kinyarwanda.

## What is inside

- **Members only:** a visitor sees a welcome page. Everything else needs an account.
- **Ikeshamvugo:** the respectful special words (the king, drums, milk and cows, household things, sounds, young ones, homes), shown as "do not say / say", with flashcards and quizzes.
- **Word sounds:** a Kinyarwanda speaker records each word in the admin portal, and learners press the speaker button to hear it.
- **Culture first:** dance, drums, art, history, food, places and stories, with a page for each country.
- **Culture library:** pictures, short videos, sounds and books.
- **Learn:** chapters in four pillars (Language, History, Arts and Music, Heritage and Environment), a course about the neighbours, quizzes, flashcards, a word list, notes, progress and certificates that anyone can check.
- **Community:** stories, comments, forum, live sessions, events, following, private messages, reports and blocking.
- **Two portals:** one for users, one for teachers and administrators.
- **Offline:** save a chapter and read it again without internet.
- **Security:** see [SECURITY.md](SECURITY.md).

## Run it on your computer

You need Python 3.12 or newer. Open a terminal inside this folder.

```
python -m venv venv
venv\Scripts\activate            (Windows)
source venv/bin/activate         (Mac or Linux)

python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_content
python manage.py createsuperuser
python manage.py runserver
```

Then open http://127.0.0.1:8000/

- `seed_content` adds the chapters, words, proverbs, countries, events and the library with its pictures, videos, sounds and books.
- `createsuperuser` makes the owner account. Skip it if you already have one.

## See every feature with examples

```
python manage.py seed_demo
```

This makes four example accounts with example stories, comments, messages, a forum topic, a live session, a certificate, and work waiting for review. **It prints the passwords once, so copy them.**

| Account | Who it is | Sign in at |
|---|---|---|
| `demo_learner` | a user | /login/ |
| `demo_friend` | a second user | /login/ |
| `demo_teacher` | a teacher | /manage/login/ |
| `demo_admin` | a content admin | /manage/login/ |

To remove them and everything they made: `python manage.py seed_demo --remove`. The command works only on your own computer, not on a live site.

## The two portals

| | User portal | Admin portal |
|---|---|---|
| Who | Everyone who makes an account | Teachers, content admins and the owner |
| Sign in | http://127.0.0.1:8000/login/ | http://127.0.0.1:8000/manage/login/ |
| Lands on | /my/ | /manage/ |

A user who opens the admin portal is refused. A new account is always a user. Only the owner can make someone a teacher or content admin.

| What you can do | User | Teacher | Content admin | Owner |
|---|:-:|:-:|:-:|:-:|
| Read, watch, take quizzes, keep notes and favourites | yes | yes | yes | yes |
| Share stories, comment, use the forum, send messages | yes | yes | yes | yes |
| Write chapters, words and quiz questions | | own drafts | all | all |
| Add pictures, videos, sounds and books to the library | | own drafts | all | all |
| Run live sessions | | own | all | all |
| Publish or send back work | | | yes | yes |
| Manage all events, countries and proverbs, handle reports | | | yes | yes |
| Activity record | | | yes | yes |
| Users and roles, block a user, certificates | | | | yes |

The owner is your superuser account. Keep the number of owners small.

### Make a teacher or content admin

1. The person makes a normal account.
2. Sign in to the admin portal as the owner and open **Users and roles**.
3. Press **Manage** next to the name, choose the role, type your password and press **Change role**.

### How a chapter gets published

1. A teacher writes it: **Chapters**, then **New chapter**. It is a draft.
2. The teacher presses **Send for review**.
3. A content admin sees it on the overview and presses **Publish** or **Send back**.

Library uploads work the same way.

Upload limits: photo 10 MB, video 100 MB, audio 20 MB, book (PDF) 25 MB.

Courses and pillars are changed in **Advanced settings** (the link is in the owner's menu).

## Record how each word is said

Kinyarwanda uses tones that spelling does not show, and computer voices often get them wrong. So the site has **no computer voice**: a person who speaks Kinyarwanda well records the words. Until a word is recorded, it has no speaker button.

1. Sign in at /manage/login/ as the owner or a content admin.
2. Open **Word sounds** and press **Start recording**.
3. Press **Start recording**, say the word once, press **Stop**, listen, then **Save and go to the next word**.

The same spelling can have two meanings. Each meaning has its own recording, and the page warns you, so say it the way it sounds for the meaning shown.

The microphone works on your own computer (http://127.0.0.1:8000) and on a site with https. You can also choose a sound file (MP3, OGG, WAV or M4A) recorded on a phone. A teacher can record only the words of their own chapters before they are published.

## Ikeshamvugo

`seed_content` adds the first words. They come from Rwandan school books and websites, listed at the bottom of each chapter. **Ask a Kinyarwanda teacher to check them.** To change or add words, edit the chapter in the admin portal and fill in **Do not say**.

## Sample pictures, videos, sounds and books

They are in `culture/seed_media/` and were made for this project: the pictures are **drawings**, the videos are short **animations** and the sounds are **made by computer**. They are not real photos or recordings.

Replace them with real ones in the admin portal: **Library**, or the **Picture** box of a chapter or country. Use only your own files, or files you have permission to use. Ask people before you publish their face or voice.

## Keep the data from your old project

Do not delete your old folder. It is your backup.

1. Put this new folder next to the old one.
2. Look in your **old** `culture/migrations`, `community/migrations` and `learn/migrations` folders. If one has a file that is not in the new folder, stop and send it to me first.
3. Copy `db.sqlite3` and the `media` folder (if you have one) from the old folder into this one.
4. In this folder run `python -m pip install -r requirements.txt`, then `python manage.py migrate`, then `python manage.py seed_content`.

Your users, passwords, profiles, stories and progress stay. `seed_content` adds what is missing and does not replace your own text or pictures.

## Admin accounts need a second step

Every teacher, content admin and owner needs an **authenticator app** on a phone (for example Google Authenticator, Microsoft Authenticator or Aegis). The first time you sign in, the site shows a square code to scan.

- Save the **recovery codes** it gives you. Each one works once if you lose your phone.
- Lost both? On the server run `python manage.py reset_two_factor USERNAME`.
- You are logged out after 30 minutes without activity.

Users can turn the second step on too, from **Account**.

## Emails

Until you set up an email service, emails are **printed in the terminal**. After someone signs up, copy the confirmation link from the terminal and open it.

## Back up

```
python manage.py backup --keep 14
```

This makes one zip file in `backups/` with the database and all uploads. Run it every day and copy the file to another computer. The file holds personal data and is not encrypted, so only you should be able to open it.

To restore: stop the site, then unzip `db.sqlite3` and the `media` folder into the project folder.

## Before you put it online

Set these on your web server:

| Name | Value |
|---|---|
| `DJANGO_DEBUG` | `0` |
| `DJANGO_SECRET_KEY` | a new long random text (your old key was shared, so do not use it) |
| `DJANGO_ALLOWED_HOSTS` | your web address, for example `ubumenyi.rw,www.ubumenyi.rw` |
| `DJANGO_EMAIL_HOST`, `DJANGO_EMAIL_PORT`, `DJANGO_EMAIL_USER`, `DJANGO_EMAIL_PASSWORD`, `DJANGO_EMAIL_FROM` | from your email service |
| `DJANGO_ADMIN_URL` | a secret address for Advanced settings, for example `site-office/` |
| `DJANGO_TRUSTED_PROXIES` | the number of proxies in front of Django, usually `1`. Wrong values break the login limit |
| `DJANGO_BACKUP_DIR` | a folder outside the project |
| `DJANGO_SECURITY_LOG` | `INFO` to print every security event |

To make a secret key:

```
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

Then:

1. Set `DJANGO_DEBUG=0` before every command on the server, then run `python manage.py collectstatic`.
2. Use a real web server (for example Nginx with Gunicorn on Linux). Do not use `runserver`.
3. Serve `staticfiles/` at `/static/` and `media/` at `/media/`. For `/media/`, send the header `X-Content-Type-Options: nosniff`. Files your web server sends itself can be opened without logging in by someone who has the exact address.
4. Limit the size of one upload to about 110 MB.
5. Use HTTPS. The site sends visitors to HTTPS by itself.
6. Run `python manage.py check --deploy`. Two warnings about HSTS are expected until you are sure every subdomain uses HTTPS.
7. Do not put the demo accounts on a live site. If you copy your database there, run `python manage.py seed_demo --remove` on your computer first.

## On Render

- Build command: `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate && python manage.py seed_content`
- Start command: `gunicorn UBUMENYI.wsgi:application`
- Set `DJANGO_DEBUG=0` and `DJANGO_SECRET_KEY`.
- Django sends the uploaded files there, to logged-in people only.

**Important:** without a persistent disk or an outside database, Render loses everything saved on the site at each new deploy: accounts, progress, uploads and recordings. The project keeps its database in `db.sqlite3` and uploads in `media/`, so this needs to be set up before real users join.

## Run the tests

```
python manage.py test
```

## Check the words and facts

I am not a Kinyarwanda speaker. Please ask a teacher or an elder to check the Kinyarwanda words and titles, and the history and culture chapters, before you share the site. Ask someone who knows the neighbouring countries to check that course too. The Kinyarwanda text of the new chapters is still empty, for you or a teacher to write.

## Where things are

| Folder or file | What it holds |
|---|---|
| `portal/` | the user portal and the admin portal |
| `learn/` | pillars, chapters, quizzes, notes, certificates, live sessions, offline |
| `culture/` | library, countries, events, stories, proverbs, profiles |
| `culture/seed_media/` | the sample pictures, videos, sounds and books |
| `community/` | likes, comments, forum, messages, reports, blocking |
| `security/` | login protection, two-step login, uploads, audit record, privacy, backup |
| `static/` | colours, layout, fonts and scripts |

Your report names a project `ubumenyi_culture` with one app called `core`. This project keeps your own structure, so update that part of the report.
