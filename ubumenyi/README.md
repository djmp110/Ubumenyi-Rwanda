# Ubumenyi

A culture platform about Rwanda and its neighbours (Burundi, Uganda, Tanzania, DR Congo and Kenya), where you can also learn Kinyarwanda.

## What is inside

- **Members only:** a visitor sees a welcome page. Everything else needs an account.
- **Ikeshamvugo:** the respectful special words (the king, drums, milk and cows, household things, sounds, young ones, homes), shown as a table with the incorrect form and the correct form side by side, with flashcards and quizzes.
- **Word sounds:** a Kinyarwanda speaker records each word in the admin portal, and learners press the speaker button to hear it.
- **Culture first:** dance, drums, art, history, food, places and stories, with a page for each country.
- **Culture library:** pictures, short videos, sounds and books.
- **Learn:** chapters in four pillars (Language, History, Arts and Music, Heritage and Environment), a course about the neighbours, quizzes, flashcards, a word list, notes, progress and certificates that anyone can check.
- **Community:** stories, comments and likes (also on pictures, videos, sounds, books and chapters), forum, live sessions, events, following, private messages, reports and blocking.
- **Roles:** student, teacher, agent, shareholder and admin, each with its own menu and its own list of tasks.
- **Two portals:** one for members, one for teachers and administrators.
- **Examples:** each section starts with a marked example, and each add form has a **See an example** box.
- **Design:** dark green and gold, with a **Learn** menu that opens the four paths.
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
python manage.py seed_examples
python manage.py createsuperuser
python manage.py runserver
```

Then open http://127.0.0.1:8000/

- `seed_content` adds the chapters, words, proverbs, countries, events and the library with its pictures, videos, sounds and books.
- `seed_examples` adds example stories, forum questions, live sessions and comments. See **Examples on the site** below.
- `createsuperuser` makes the owner account. Skip it if you already have one.
- To let people make admin accounts, set the **admin code** first. See **Roles** below.

Your own photo on the home page: save it as `static/img/hero.jpg`. Until then the page shows a drawing.

## Examples on the site

`seed_examples` puts an example in every part of the site. Each title starts with **Example:**, so nobody takes it for real work. Render adds them by itself at the first deploy.

They belong to the account `ubumenyi_examples`, which has no password, so nobody can sign in to it. It is not counted in the site numbers.

- Remove one: open it and delete or hide it, as with any other content.
- Remove all: sign in as the owner, open **Advanced settings**, **Users**, choose `ubumenyi_examples` and delete it.

Removed examples do not come back. The two example live sessions are dated 7 and 14 days after the first run, and leave the list after that.

The add forms also have a **See an example** box, and teachers and admins can open **Content**, then **Examples**.

## Try every role

```
python manage.py seed_demo
```

This makes six example accounts, one or two for each role, with example stories, comments, messages, a forum topic, a live session, a certificate, and work waiting for review. **It prints the passwords once, so copy them.**

| Account | Who it is | Sign in at |
|---|---|---|
| `demo_learner` | a student | /login/ |
| `demo_friend` | a second student | /login/ |
| `demo_agent` | an agent | /login/ |
| `demo_shareholder` | a shareholder | /login/ |
| `demo_teacher` | a teacher | /manage/login/ |
| `demo_admin` | a content admin | /manage/login/ |

To remove them and everything they made: `python manage.py seed_demo --remove`. The command works only on your own computer, not on a live site.

## Roles

Everyone chooses a role when joining.

- **Student** starts at once.
- **Teacher, agent and shareholder** start after the owner approves them.
- **Admin** needs the **admin code**. Only the person who holds the code can make an admin account.

### Set the admin code

Choose a long secret sentence (at least 12 characters). Set it before you start the site, in the same terminal:

```
export ADMIN_CODE="type-your-own-secret-here"      (Mac or Linux)
set ADMIN_CODE=type-your-own-secret-here           (Windows)
```

On Render, open **Environment** and add `ADMIN_CODE`. Never write the code in the project, in GitHub or in a chat.

To make an admin: press **Join Free**, choose **Admin** and type the code. Confirm the email, then sign in at /manage/login/ and set up the authenticator app. Someone who already has an account can use **Change my role** and type the code there.

If `ADMIN_CODE` is empty or shorter than 12 characters, nobody can make an admin account with it. The owner can still give the role. After 5 wrong codes from one address in an hour, or 50 in one day from everyone, the site stops checking for a while. Changing the code does not remove admins who already exist.

### Each role has its own tasks

Each portal opens with **Your tasks**.

| Role | Tasks |
|---|---|
| Student | Continue the next chapter, learn Ikeshamvugo, open the library, join a live session |
| Teacher | Write a chapter, record words, upload to the library, plan a live session |
| Agent | Invite people, send a story, send a picture, post an event |
| Shareholder | See the site numbers, download the report, send a suggestion |
| Admin | Review waiting work, handle reports, see members, read suggestions |
| Owner | Approve roles, manage users, check activity, review work |

| Role | What this person does | Portal |
|---|---|---|
| Student | Reads, watches, takes quizzes, keeps notes, comments and likes | /my/ |
| Agent | Also invites people with a personal link, and sends stories, pictures and events. An admin checks them first | /my/ |
| Shareholder | Also sees site numbers (counts only), downloads a report and sends ideas | /my/ |
| Teacher | Adds chapters, words, library files, events, countries, proverbs, stories and live sessions | /manage/ |
| Admin (shown as Content admin) | Also checks and publishes work, handles reports and sees the list of members | /manage/ |
| Owner | Everything, and approves roles. This is your superuser account | /manage/ |

| What you can do | Student | Agent | Shareholder | Teacher | Content admin | Owner |
|---|:-:|:-:|:-:|:-:|:-:|:-:|
| Learn, comment, like, forum, messages | yes | yes | yes | yes | yes | yes |
| Add stories and events | | checked first | | yes | yes | yes |
| Add pictures to the library | | checked first | | own drafts | all | all |
| Add videos, sounds, books and chapters | | | | own drafts | all | all |
| Add countries and proverbs | | | | yes | yes | yes |
| Plan live sessions | | | | own | all | all |
| Publish or send back work, handle reports | | | | | yes | yes |
| See the list of members | | | | | yes | yes |
| Site numbers and report | | | yes | | yes | yes |
| Approve roles, block a user, certificates | | | | | | yes |

### Approve a role

1. The person chooses the role when joining, or later under **My role**.
2. Sign in at /manage/login/ as the owner. The overview shows the role requests.
3. Press **Manage** next to the name, type your password and press **Approve** or **Say no**.

The owner can also change a role at any time on the same page.

People who joined before roles existed are asked to choose one when they open **My portal**.

### How a chapter gets published

1. A teacher writes it: **Chapters**, then **New chapter**. It is a draft.
2. The teacher presses **Send for review**.
3. A content admin sees it on the overview and presses **Publish** or **Send back**.

Library uploads work the same way. Stories and events from a teacher are public at once. Those from an agent wait for a content admin.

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

Learners find it in its own section on the **Learn** page.

`seed_content` adds the first words. They come from Rwandan school books and websites, listed at the bottom of each chapter. **Ask a Kinyarwanda teacher to check them.** To change or add words, edit the chapter in the admin portal and fill in **Do not say**.

## Sample pictures, videos, sounds and books

They are in `culture/seed_media/` and were made for this project: the pictures are **drawings**, the videos are short **animations** and the sounds are **made by computer**. They are not real photos or recordings.

Replace them with real ones in the admin portal: **Library**, or the **Picture** box of a chapter or country. Use only your own files, or files you have permission to use. Ask people before you publish their face or voice.

## Update to this version

In the project folder, with `venv` switched on:

```
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_content
python manage.py seed_examples
```

Your users and content stay.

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

Until you set up an email service, emails are **printed in the terminal**. After someone signs up, copy the confirmation link from the terminal and open it. Nothing arrives in a real inbox.

## Back up

```
python manage.py backup --keep 14
```

This makes one zip file in `backups/` with the database and all uploads. Run it every day and copy the file to another computer. The file holds personal data and is not encrypted, so only you should be able to open it.

To restore: stop the site, then unzip `db.sqlite3` and the `media` folder into the project folder.

This command is for the SQLite file. For the online site on Neon, use Neon's own restore and export tools.

## Before you put it online

Set these on your web server:

| Name | Value |
|---|---|
| `DJANGO_DEBUG` | `0` |
| `DJANGO_SECRET_KEY` | a new long random text (your old key was shared, so do not use it) |
| `ADMIN_CODE` | your own secret code for new admins, at least 12 characters |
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

**If you already have a Render service**, do not make a new one. Open it and set **Build Command** to `bash build.sh`. Under **Environment**, add the values from the table below, and `DJANGO_SECRET_KEY` (a new long random text) if it is not there yet. Then push. You can also set **Start Command** to `gunicorn UBUMENYI.wsgi:application --threads 4 --timeout 120`.

The free plan works with a free database from [Neon](https://neon.com). Accounts, pictures, videos and word recordings are all kept in that database, so a new deploy does not erase them.

1. **Neon:** make a free account and a project (choose a region near your Render service, for example US East for Render's Ohio). Press **Connect** and copy the connection string. It starts with `postgresql://`. Keep it secret.
2. **GitHub:** push this project to your repository. `render.yaml` must be at the top of the repository, next to the `ubumenyi/` folder.
3. **Render:** choose **New**, then **Blueprint**, and pick your repository and branch.
4. Type the values it asks for:

| Name | What to type |
|---|---|
| `DATABASE_URL` | the connection string from Neon |
| `DJANGO_SUPERUSER_USERNAME` | the owner's user name |
| `DJANGO_SUPERUSER_EMAIL` | the owner's email |
| `DJANGO_SUPERUSER_PASSWORD` | a strong password, at least 10 characters |
| `ADMIN_CODE` | a secret sentence of at least 12 characters, for new admins |

5. When the deploy is finished, open your address followed by `/manage/login/` and sign in as the owner. Set up the authenticator app, then record the words.

The owner account is made only once. After your first sign-in, delete `DJANGO_SUPERUSER_PASSWORD` in Render's **Environment** page. Change your password inside the site.

### Email on Render

The free plan closes the usual email ports. Without email, new people cannot confirm their account by themselves. You have two choices:

- **Approve each person** (nothing to set up): admin portal, **Users and roles**, press **Manage** next to the name, then **Allow signing in again**. Do it within 48 hours.
- **Send email with Brevo** (free account): confirm your sender address in Brevo, create an API key, then in Render open **Environment** and add `BREVO_API_KEY` (the key) and `DJANGO_EMAIL_FROM` (the confirmed address).

### Good to know

- A free service sleeps after 15 minutes without visitors. The next visit takes about one minute.
- The free Neon database holds 1 GB. Pictures and word recordings are small; upload few long videos.
- Render's own free database is deleted after its trial time, so do not use it for real users.
- What is on your own computer is not copied. Accounts, uploads and recordings made there stay there.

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
