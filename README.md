# The Docker Journey

A practical Docker learning project that follows traditional local web development through container packaging, networking, persistent storage, and operational recovery.

The repository includes an offline technical tutorial, a 60-slide editorial HTML presentation with presenter notes, and a working two-service PostgreSQL pilot.

## Start here

Clone or download the repository, then open these HTML files in a browser. The documents embed their styles, scripts, and visual assets; no documentation server is required.

| Resource | Entry point |
| --- | --- |
| Complete 28-chapter tutorial | [docker-tutorial.html](docker-tutorial.html) |
| 60-slide workshop presentation | [docker-workshop/index.html](docker-workshop/index.html) |
| Presenter scripts, demo steps, and recovery instructions | [docker-workshop/presenter-notes.html](docker-workshop/presenter-notes.html) |
| Command-by-command demonstration guide | [docker-workshop/demo-guide.html](docker-workshop/demo-guide.html) |
| Participant setup and migration instructions | [docker-workshop/runbook.html](docker-workshop/runbook.html) |
| Runnable pilot source | [workshop-store/README.md](workshop-store/README.md) |

GitHub displays HTML source rather than running these documents. Open the downloaded files locally to use their interactive controls.

In the presentation, use the arrow keys or Next/Previous buttons to navigate, **N** for presenter mode, **G** for the slide navigator, and **F** for full screen. Select a pilot screenshot to enlarge it.

## The pilot

Workshop Store consists of a browser client and web proxy, Catalog and Orders APIs, and a separate PostgreSQL instance for each API. Orders calls Catalog for product prices. Catalog calls Orders for purchase activity through a separate endpoint that avoids recursive requests.

The workshop progresses through five phases:

1. Run the web processes and both PostgreSQL instances natively.
2. Move Catalog into a container while retaining native dependencies.
3. Export the native data and move both databases into containers.
4. Run the complete application with Compose, explicit networks, and named volumes.
5. Exercise dependency failures, idempotent retries, replacement, and backup restoration.

Follow the [pilot README](workshop-store/README.md) for prerequisites, exact commands, platform differences, and cleanup. It documents Python 3.12, PostgreSQL 17, and Docker with Compose v2. Initial package installation and image pulls require internet access.

The pilot uses intentionally visible development credentials and has no authentication, payment processing, or inventory reservation. Those credentials and the local configuration are for this teaching project only. The presentation discusses the additional controls needed for production.

## Downloadable kits

- [Complete tutorial bundle](docker-tutorial-complete.zip)
- [Complete workshop bundle](docker-workshop-complete.zip)
- [Workshop Store source archive](docker-workshop/workshop-store.zip)
- [Original web application lab](docker-lab.zip)
- [Offline OCI image lab](docker-image-lab.zip)

Extract complete bundles with their folder structure intact so the companion pages remain linked.

## Source and generation

The Markdown chapters, Python HTML generators, CSS, JavaScript, and pilot source are included alongside the generated artifacts.

```sh
python3 build_tutorial.py
python3 docker-workshop/build_deck.py
```

Both document generators use Python's standard library. The workshop generator reuses the included pilot screenshots. Its editable slide content lives in `docker-workshop/content.py` and `docker-workshop/editorial.py`. Detailed presenter procedures live in `docker-workshop/presenter.py`; the preparation checklist and phase map live in `docker-workshop/presenter-guide.html`. Regenerating the deck updates its inline presenter panel, both companion pages, and the workshop download bundle.

## Validation scope

The repository contains tutorial validation scripts and their reports. Some browser checks reference the macOS Chrome installation and need adaptation on other platforms.

The containerized pilot was exercised on Docker Desktop, including both API call directions, concurrent idempotency checks, partial outages, API replacement, and a logical restore. The native PostgreSQL setup script was exercised with real PostgreSQL 17 tools in a disposable Linux environment; this does not establish compatibility with every host installation. Rehearse the native prerequisites and complete migration on the intended workshop machine.
