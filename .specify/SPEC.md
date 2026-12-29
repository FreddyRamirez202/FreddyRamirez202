# Specification (`SPEC.md`) — Profile README Redesign & Reliable Stats Pipeline

## 1. Problem Statement
- The current `README.md` embeds `![Freddy Ramirez](https://github-readme-stats.vercel.app/api?username=FreddyRamirez&theme=dracula&show_icons=true)`, which fails with `HTTP 503` and references the wrong username (`FreddyRamirez` instead of `FreddyRamirez202`), causing GitHub to render raw alt text `"Freddy Ramirez"` instead of an image.
- The GitHub Streak widget points to the legacy Heroku endpoint (`github-readme-streak-stats.herokuapp.com`) instead of the official `streak-stats.demolab.com` host.
- English and Spanish sections are stacked in a single `README.md` file rather than separated with clean multilingual navigation across the 5 required languages.
- The profile does not showcase tech-stack badges or featured public open-source repositories (`trash-removal`, `miunlock-auth-companion`, `CubeEvil4-Android`, `The-Simpsons-Hit-and-Run-Android`).

## 2. Requirements

### Functional Requirements
- **FR-1 (Self-Hosted SVG Stats)**: Provide a stdlib-only Python script (`scripts/generate_stats.py`) that queries the GitHub GraphQL API for `FreddyRamirez202` and generates two cohesive Dracula-themed SVG cards:
  - `assets/github-stats.svg`: Public repositories, total stars, all-time public commits (aggregating across `contributionYears`), PRs, issues, and followers.
  - `assets/top-langs.svg`: Top programming languages across public non-fork repositories with proportional stacked progress bar and color-coded legend.
- **FR-2 (Automated Daily Refresh)**: Provide `.github/workflows/update-stats.yml` triggered daily (`cron: "0 6 * * *"`) and manually (`workflow_dispatch`) using only `secrets.GITHUB_TOKEN` and `permissions: contents: write`. Commit and push only when SVG files actually change.
- **FR-3 (Working Streak Stats)**: Replace the legacy Heroku streak URL with `https://streak-stats.demolab.com?user=FreddyRamirez202&theme=dracula&hide_border=false`.
- **FR-4 (5-Language Profile READMEs)**:
  - `README.md` (English — GitHub profile entry point)
  - `docs/README.es.md` (Español)
  - `docs/README.zh.md` (简体中文)
  - `docs/README.hi.md` (हिन्दी)
  - `docs/README.ar.md` (العربية)
  - Every file MUST include a top language switcher linking accurately to all 5 files (using relative paths: `README.md` ↔ `docs/README.*.md`, and `../assets/*.svg` from `docs/`).
- **FR-5 (Content Scope)**:
  - Highlight Backend Developer identity (`Python`, `Django`, `Java`, `Spring Boot`, `Spring Framework`, SQL/NoSQL, Git/GitHub, Docker/DevOps learning path, B2 English).
  - Include a **Featured Open-Source Projects** table/section showcasing `trash-removal`, `miunlock-auth-companion`, `CubeEvil4-Android`, and `The-Simpsons-Hit-and-Run-Android`.
  - Include Shields.io tech-stack badges and contact links (LinkedIn & Email).

### Non-Functional Requirements
- **NFR-1 (Security)**: Properly XML/HTML-escape all dynamic strings in SVGs; validate username format; never log or persist `GITHUB_TOKEN`; pin workflow permissions minimally.
- **NFR-2 (Testability)**: Include `tests/test_generate_stats.py` runnable with `python3 -m unittest discover -s tests`.
- **NFR-3 (Immediate Visual Readiness)**: Pre-generate `assets/github-stats.svg` and `assets/top-langs.svg` with real data from `FreddyRamirez202` so the PR renders cleanly immediately.
