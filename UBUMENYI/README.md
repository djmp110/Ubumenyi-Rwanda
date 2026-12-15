# Ubumenyi Culture

A Django web application for preserving and sharing Rwandan cultural knowledge —
stories, proverbs, songs, crafts, history and language.

**Ubumenyi** means *knowledge* in Kinyarwanda.

---

## Table of contents

- [Features](#features)
- [Tech stack](#tech-stack)
- [Project structure](#project-structure)
- [Data model](#data-model)
- [Getting started](#getting-started)
- [Environment variables](#environment-variables)
- [URL map](#url-map)
- [Screenshots](#screenshots)
- [Testing the flow](#testing-the-flow)
- [Roadmap](#roadmap)
- [License](#license)

---

## Features

- **Cultural profiles** — each member has exactly one profile (OneToOne to `User`)
  with role, region, language, join date and bio.
- **Cultural stories** — members publish stories (ForeignKey to `User`) tagged by
  category: tradition, proverb, song, craft, history, language.
- **Auto-created profiles** — a `post_save` signal creates a `CulturalProfile`
  whenever a new `User` is created.
- **Full CRUD** — create, view, update and delete both profiles and stories.
- **Live search** — filter members and stories as you type (vanilla JS).
- **Dark mode** — persisted in `localStorage`, respects `prefers-color-scheme`.
- **Delete confirmation modal** — accessible, keyboard-friendly (Esc closes).
- **Character counter** — counts down on story content textarea.
- **Flash messages** — auto-dismiss after 4 seconds.
- **Responsive** — mobile-first layout, works down to 320px.
- **Reduced-motion support** — respects `prefers-reduced-motion`.

---

## Tech stack

| Layer | Choice |
|---|---|
| Backend | Django 4.x / 5.x |
| Database | SQLite (dev) — swap for PostgreSQL in production |
| Frontend | Django templates + vanilla CSS + vanilla JS (no build step) |
| Static files | Django `staticfiles` |
| Auth | Django built-in `User` model |

---

## Project structure
