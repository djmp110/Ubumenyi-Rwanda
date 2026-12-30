# Security of Ubumenyi

This page lists how the site protects learners and administrators. You can use it in your project report.

**Test result:** `python manage.py test` runs 412 automated tests, and all pass (30 December 2026, Django 6.1.4, on SQLite and on PostgreSQL 16; the SQLite backup test is skipped on PostgreSQL).

## Section 4.4 of the report

| Requirement | How it is done | Tests that prove it |
|---|---|---|
| Django authentication and safe password handling | Passwords are stored with Argon2. At least 10 characters, and common passwords are refused | `security` SignUpTests |
| Private dashboards and records only for the right person | Every page reads only the logged-in person's records. Users and admins have separate portals | `learn` NoteTests, `community` MessageTests, `security` PrivacyTests, `portal` TwoPortalTests |
| Only authorised admins publish or change content | Roles: teachers write drafts, content admins publish, only the owner changes roles. Drafts are hidden everywhere | `security` RoleTests, ModerationRightsTests, `learn` DraftTests, `portal` TeacherChapterTests, EditorTests, OwnerTests, LibraryTests |
| Check forms and use CSRF protection | Django forms check every input; every change needs a CSRF token | `security` CsrfTests, UploadTests, `learn` LiveSessionTests |
| Test registration, login, chapters, quizzes, notes, progress | Automated tests | `security` SignUpTests and LoginProtectionTests, `learn` PillarTests, QuizPageTests, NoteTests, DashboardAndCertificateTests |
| Test mobile layouts and offline use | Checked in a real browser at 360 pixels wide, and with the server switched off | `learn` OfflineTests, plus the manual check |
| Back up the database, protect admin accounts and uploads | `backup` command, two-step login for staff, upload checks | `security` BackupTests, TwoFactorTests, UploadTests |

## Who can see the site

Every page and uploaded file needs an account. Django's `LoginRequiredMiddleware` blocks all pages unless a view is marked as open. The open ones are the welcome page, sign-up, login, password reset, the privacy notice, certificate checking and the small files a browser needs. A test fails if another page becomes open by mistake (`security` OnlyForMembersTests).

## Roles

- Choosing Teacher, Agent or Shareholder gives no power. These start only after the owner approves with the owner's password (`portal` SignUpRoleTests, ApprovalTests).
- Admin needs the admin code. It is read from the server setting `ADMIN_CODE`, is never saved in the project or the logs, and must have 12 characters or more. Wrong tries are limited to 5 an hour for one address and 50 a day for everyone, and each is recorded. A new admin still confirms the email and must use two-step login (`portal` tests_admin_code).
- The examples on the site belong to an account with no password, so nobody can sign in to it.
- Students read, comment and like. Only teachers, admins and agents can add content, and what an agent sends stays hidden until an admin publishes it (`culture` StudentTests, AgentTests, TeacherTests).
- Only content admins and the owner can see the list of members (`culture` MemberListTests).
- Agents see how many people joined with their link, not who. Shareholders see counts, not names or email addresses (`portal` InviteTests, ShareholderTests).

## For every user

- **Login:** after 5 wrong passwords for one name from one address, that login waits 15 minutes. There are also limits for one address (20) and one name (50).
- **Sign-up:** the email must be confirmed. The page does not tell anyone whether an email is already registered.
- **Two-step login:** optional, with an authenticator app and one-time recovery codes. A code cannot be used twice.
- **Sensitive actions** (change password, delete account, download data, turn off the second step) ask for the password again, with a limit on wrong tries.
- **Email notice** when the password or the second step changes.
- **Privacy:** a privacy notice that names Rwanda's Law N° 058/2021, download of your own data, and account deletion. This is not a legal check.
- **Safety:** block a member, report content and private messages, limits on how fast anyone can post.

## For administrators

- Two-step login is **required** for every staff account.
- Automatic logout after 30 minutes without activity.
- A separate sign-in page at `/manage/login/`. It refuses normal users, and every admin page checks the role again.
- A teacher sees and changes only their own drafts, library uploads and live sessions.
- Changing a role, blocking a user or resetting a second step needs the owner and the owner's password again.
- The admin login has the same limit on wrong passwords.
- The address of the advanced settings can be changed with `DJANGO_ADMIN_URL`.
- Teachers cannot publish, moderate or manage users.
- An audit record of logins and important actions. It cannot be edited in the admin.

## Pages and files

- Content Security Policy: only the site's own scripts and styles can run.
- HTTPS, secure cookies and HSTS when `DJANGO_DEBUG=0`.
- The site cannot be shown inside another site's frame.
- Signed-in pages are not kept in the browser's cache. A saved offline chapter holds no personal information.
- The microphone is switched off on every page except the one where staff record words.
- On Render, uploaded files are kept in the database and are sent only to logged-in people.
- On Render, the visitor's address is read from the `CF-Connecting-IP` header that Cloudflare sets, so each visitor has their own login limit. This trusts Cloudflare being in front of the site.
- With a Brevo key, emails go over HTTPS. The key, the database address and the owner password are typed into Render, never saved in the project.
- Uploads are checked by their content, not only their name, and limited in size. Hidden details such as location are removed from JPEG, PNG and WEBP photos. File names are random.

## What is not covered

No website is completely secure. These are the known limits:

1. Any logged-in member can open an uploaded file, also from a draft, if they have its exact address. The address is random and hard to guess. If your own web server sends `/media/`, no login is checked for those files.
2. Someone attacking one username from many addresses can lock that name for 15 minutes.
3. Quizzes show the right answers afterwards, so a certificate shows that chapters were completed. It is not an exam. The learner types the name on it; a superuser can cancel it.
4. The audit record is not cleaned automatically, and keeps usernames after an account is deleted.
5. Backups are not encrypted, and must be copied off the server by you.
6. There is no virus scanner for uploads. Only staff can upload books and audio.
7. The blockchain certificates in your report are only planned, not built.
8. No outside expert has tested the site. Ask for that before it holds many people's data.
9. The example accounts from `seed_demo` are for your own computer. The command refuses to run when debugging is off.
10. Anyone who knows the admin code can become an admin without the owner's approval. Give it to very few people, and change it if it may be known. Someone guessing wrongly 50 times stops admin sign-up with the code for one day.
