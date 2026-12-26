# Ubumenyi

A place to learn about the cultures of Rwanda and Africa, and to learn Kinyarwanda.

## What is inside

- **Four pillars:** Language, History, Arts and Music, Heritage and Environment.
- **Learn:** chapters in English and Kinyarwanda with room for books, audio and video, quizzes, flashcards, a word list, your own notes, a progress dashboard and certificates that anyone can check.
- **Community:** stories, comments, forum, live sessions, events, following, private messages, reports and blocking.
- **Offline:** save a chapter and read it again without internet.
- **Security:** see [SECURITY.md](SECURITY.md).

## Run it on your computer

You need Python 3.12 or newer. Open a terminal inside this folder.

```
python -m venv venv
venv\Scripts\activate            (Windows)
source venv/bin/activate         (Mac or Linux)

pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_content --author YOUR_USERNAME
python manage.py runserver
```

Then open http://127.0.0.1:8000/

- `createsuperuser` makes your admin account. Skip it if you already have one.
- `seed_content` adds the pillars, chapters, words, proverbs, countries and events. With `--author` it also adds three sample stories.

## Keep the data from your old project

Do not delete your old folder. It is your backup.

1. Put this new folder next to the old one.
2. Look in your **old** `culture/migrations`, `community/migrations` and `learn/migrations` folders. If one has a file that is not in the new folder, stop and send it to me first.
3. Copy `db.sqlite3` and the `media` folder from the old folder into this one.
4. Run `pip install -r requirements.txt`, then `python manage.py migrate`, then `python manage.py seed_content`.

Your users, passwords, profiles, stories and progress stay.

## Admin accounts need a second step

Every admin and teacher account needs an **authenticator app** on a phone (for example Google Authenticator, Microsoft Authenticator or Aegis). The first time you log in, the site shows a square code to scan.

- Save the **recovery codes** it gives you. Each one works once if you lose your phone.
- Lost both? On the server run `python manage.py reset_two_factor USERNAME`.
- You are logged out after 30 minutes without activity.

Members can turn the second step on too, from **Account**.

## Roles

Log in as the superuser, open **Manage site**, then **Users**. Tick the members, choose an action, press **Go**.

| Role | Can do | Cannot do |
|---|---|---|
| Teacher | Write chapters as drafts, add words and quiz questions, run their own live sessions | Publish, change a published chapter, manage users, moderate |
| Content admin | Review and publish chapters, handle reports, moderate comments and the forum | Manage users |
| Superuser | Everything | |

Keep the number of superusers small.

## Add and publish content

| To do this | Go to (in **Manage site**) |
|---|---|
| Write a chapter, add Kinyarwanda text, a book, audio or video | Lessons |
| Publish a chapter a teacher wrote | Lessons: change **status** to *Published* |
| Add quiz questions or words | Lessons, open one |
| Plan a live session | Live sessions |
| Handle a report | Reports: select it, then *Hide* or *Dismiss* |
| Stop a member from logging in (superuser only) | Users: open the member, untick *Active* |
| Cancel a certificate (superuser only) | Certificates |
| See who did what | Audit events |

Upload limits: photo 10 MB, video 100 MB, audio 20 MB, book (PDF) 25 MB.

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
| `DJANGO_ADMIN_URL` | a secret admin address, for example `site-office/` |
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
3. Serve `staticfiles/` at `/static/` and `media/` at `/media/`. For `/media/`, send the header `X-Content-Type-Options: nosniff`.
4. Limit the size of one upload to about 110 MB.
5. Use HTTPS. The site sends visitors to HTTPS by itself.
6. Run `python manage.py check --deploy`. Two warnings about HSTS are expected until you are sure every subdomain uses HTTPS.

## Run the tests

```
python manage.py test
```

## Check the words

I am not a Kinyarwanda speaker. Please ask a teacher or an elder to check the Kinyarwanda words and titles, and the history and culture chapters, before you share the site. The Kinyarwanda text of the new chapters is still empty, for you or a teacher to write.

## Where things are

| Folder or file | What it holds |
|---|---|
| `security/` | login protection, two-step login, uploads, audit record, privacy, backup |
| `learn/` | pillars, chapters, quizzes, notes, certificates, live sessions, offline |
| `community/` | likes, comments, forum, messages, reports, blocking |
| `culture/` | profiles, stories, countries, events, proverbs |
| `static/` | colours, layout, fonts and scripts |

Your report names a project `ubumenyi_culture` with one app called `core`. This project keeps your own structure, so update that part of the report.
