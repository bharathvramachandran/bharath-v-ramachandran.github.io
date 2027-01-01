# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

A personal portfolio aimed at recruiters, hosted on GitHub Pages. The whole site is `index.html`: hand-written HTML, CSS and JavaScript with no framework, dependencies or build step. Fonts load from Google Fonts.

## Run and test

There is no build command, linter or test suite. Serve the directory over HTTP, because fonts and query-string addresses may not work when the file is opened directly:

```bash
python3 -m http.server 8741 --bind 127.0.0.1
```

Check changes at 1280x800, 1024x768 and 375x812. Home is intended to fit without scrolling at 1280x800, and the API view is intended not to scroll the document.

## Before every commit

Run the generator and commit its output together with the page:

```bash
python3 scripts/build_profile.py
```

It writes `profile.json`, `profile.md` and `llms.txt` from `index.html`, for AI agents and other clients that do not run JavaScript. Do not edit these three files by hand. The script requires only the Python standard library, and writes nothing if expected content is missing.

## Architecture

- **Three views over one document.** The page view shows one section at a time, the API view opens sections by sending simulated requests, and the Raw view prints the profile as JSON or Markdown. `setView` switches between them; `readLocation` and `goTo` map them to addresses (`#experience`, `?view=api`, `?view=raw&format=md`).
- **The HTML is the only source of content.** `buildProfile` reads the Raw view's data from the DOM through ids, classes and `data-skills`. Renaming one of these hooks changes or breaks the Raw view. `scripts/build_profile.py` repeats the same extraction, so a change to `buildProfile` or `buildMarkdown` must be made in both places.
- **Section ids are routes.** A section id is used by `PAGES`, the map links, the `REQUESTS` entry that defines its API form, and `routeStatus`. `PAGES` is derived from the markup; adding or renaming a section that is not a post requires updating the others.
- **Blog posts are self-contained blocks.** Each `article.post` in `index.html` carries its id, `data-published`, `data-topics`, title, summary and body. The list, date, reading time, back link, API route and Raw entry are generated from it, so adding a post needs no JavaScript. A post with its own API requests has an entry in `REQUESTS`. While there are no posts, the blog is removed from the menu, map, API and Raw views.
- **Icons** are CSS masks selected by `data-icon`, with one rule per icon name.
- **Motion** stops when the `.still` class is set, either by the Pause button or by the reduced-motion preference. New animation must respect it.

## Content rules

- Tiles with the `draft` class are placeholders awaiting content from the site owner. Do not invent achievements or figures.
- Projects has no content yet. It stays last and visually quiet until it does.

## Hosting

- `.nojekyll` makes GitHub Pages serve files unchanged. Without it, `profile.md` would be converted to HTML.
- `SITE` in `scripts/build_profile.py` holds the public address. Update it if the repository is renamed.
- The repository name does not match the owner account, so GitHub Pages serves the site under a subpath. Internal links must stay relative.
- Every file in the repository root is publicly reachable on the site, including this one.
