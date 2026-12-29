# Technical Plan — Profile README Redesign & Stats Pipeline

## Architecture
```
FreddyRamirez202/
├── .github/
│   └── workflows/
│       └── update-stats.yml      # Daily cron + workflow_dispatch using GITHUB_TOKEN
├── .specify/
│   ├── constitution.md
│   ├── SPEC.md
│   ├── plan.md
│   └── tasks.md
├── assets/
│   ├── github-stats.svg          # Auto-generated Dracula stats card
│   └── top-langs.svg             # Auto-generated Dracula top languages card
├── docs/
│   ├── README.es.md              # Spanish
│   ├── README.zh.md              # Simplified Chinese
│   ├── README.hi.md              # Hindi
│   └── README.ar.md              # Arabic
├── scripts/
│   └── generate_stats.py         # Stdlib-only GraphQL fetcher & SVG renderer
├── tests/
│   └── test_generate_stats.py    # Unit tests for stats aggregation & SVG output
└── README.md                     # English (main GitHub profile)
```

## Implementation Details
1. **`scripts/generate_stats.py`**:
   - Supports live GraphQL fetching via `GITHUB_TOKEN` (used in GitHub Actions) and optional `--from-json <file>` / `--output-dir <dir>` CLI flags for deterministic testing and offline rendering.
   - Queries `user(login: $login)` for profile metadata, public non-fork repositories (stars, languages), followers, and `contributionsCollection { contributionYears }`, then aggregates public commits, PRs, and issues across all contribution years.
   - Renders clean, accessible, responsive Dracula-themed SVGs (`#282a36` background, `#44475a` border, `#bd93f9` title, `#f8f8f2` text, `#ff79c6` / `#8be9fd` / `#50fa7b` / `#f1fa8c` accents) with valid XML escaping and `<title>`/`<desc>` accessibility tags.
2. **`.github/workflows/update-stats.yml`**:
   - Runs on `schedule` (`0 6 * * *`) and `workflow_dispatch`.
   - Uses `permissions: contents: write`.
   - Uses `actions/checkout@v4`, runs `python3 scripts/generate_stats.py`, and commits/pushes only when `assets/github-stats.svg` or `assets/top-langs.svg` changed.
3. **5-Language READMEs**:
   - Clean header with language switcher, role subtitle, concise About Me, Tech Stack badges, Featured Open-Source Projects table, GitHub Stats (`assets/github-stats.svg`, `assets/top-langs.svg`, and `streak-stats.demolab.com`), and Connect links.
   - Relative paths verified: `assets/...` in root `README.md`, `../assets/...` in `docs/README.*.md`.
4. **Verification & Review**:
   - Run `python3 -m unittest discover -s tests -v`.
   - Validate generated SVGs with `xml.etree.ElementTree`.
   - Delegate security audit (`security-auditor`) and code review (`code-reviewer`).
   - Push `feat/improve-profile-readme` and open a Pull Request against `main`.
