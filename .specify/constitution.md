# Constitution — FreddyRamirez202 GitHub Profile Repository

## Purpose
Maintain a clean, accurate, visually polished, and 100% reliable GitHub profile for **Freddy Alexis Ramirez Contreras (`FreddyRamirez202`)** highlighting Backend Engineering (Python/Django, Java/Spring) alongside featured open-source projects (Android, Kotlin, C++, Python).

## Core Principles
1. **Zero Broken Images or Dead Services**: Never depend on unreliable third-party stats proxies (such as `github-readme-stats.vercel.app`) that return `HTTP 503`. GitHub statistics cards MUST be generated locally and refreshed via GitHub Actions as versioned SVG assets.
2. **Minimal Dependencies & Supply-Chain Safety**: Automation scripts MUST use Python 3 standard library only (`urllib`, `json`, `html`, `os`, `pathlib`, `datetime`) and GitHub Actions MUST use only official first-party actions (`actions/checkout`) with least-privilege permissions (`contents: write`). Never embed secrets, PATs, or tokens in code or logs.
3. **Multilingual Accessibility (5 Languages)**: Documentation MUST be maintained in the 5 most spoken languages with a consistent top navigation bar:
   - English (`README.md`)
   - Spanish (`docs/README.es.md`)
   - Simplified Chinese (`docs/README.zh.md`)
   - Hindi (`docs/README.hi.md`)
   - Arabic (`docs/README.ar.md`)
4. **Verifiable Quality**: Generator code MUST be covered by automated unit tests (`unittest`) validating SVG structure, XSS/XML escaping, edge cases (zero stats, empty repos), and deterministic output.
5. **Safe Collaboration**: All changes are developed on feature branches and submitted via Pull Request for review before merging into `main`.
