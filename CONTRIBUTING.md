# Contributing to Pechu AI

Thank you for helping improve Pechu AI. The project focuses on reliable, transparent conversational interviews for research.

Pechu AI is derived from [OASIS: Open Agentic Survey Interview System](https://github.com/oasis-surveys/oasis-platform). Preserve the upstream copyright, AGPL-3.0 license, notice, and attribution. A contribution to this repository is a contribution to the Pechu AI fork; it is not automatically a contribution to the upstream OASIS project.

## Before opening an issue

- Search existing issues first.
- Use the bug or feature template so the report is reproducible.
- Never include API keys, passwords, tokens, connection strings, private tenant details, or real participant data.
- Use synthetic examples and redact logs and screenshots.
- Treat security- or privacy-sensitive details cautiously; do not publish exploit details or identifiable research data in a public issue.

The [current hosted frontend](https://pechu.vercel.app) is not yet connected to a deployed backend. A failed API-backed action on that URL may reflect the documented deployment gap rather than a frontend regression. Check [the architecture status](docs/ARCHITECTURE.md) before reporting it.

## Proposing a change

1. Open or comment on an issue so the scope and research implications are visible.
2. Create a focused branch from `main`.
3. Keep code, tests, documentation, and migration notes together when they describe the same change.
4. Preserve compatibility identifiers unless the change includes a tested migration path. Examples include Redis keys, browser storage keys, audio object prefixes, database names, installer variables, and Docker volumes.
5. Add or update tests for behavior changes.
6. Open a pull request describing what changed, why, how it was verified, and what remains unverified.

## Verification

Run the relevant checks before opening a pull request:

```bash
# Backend
cd backend
pip install -r requirements.txt
pytest tests/ -v

# Frontend
cd frontend
npm install
npx vitest run
npm run build
```

If a change affects deployment, also document whether each result is local, preview, or production. A successful build is not evidence that Azure SQL, Redis, WebSockets, storage, or external providers work in a live environment.

## Code and documentation style

- **Python:** follow PEP 8, use type hints, and keep service boundaries explicit.
- **TypeScript:** follow the existing React component patterns and avoid `any` where practical.
- **Documentation:** distinguish implemented, provisioned, connected, verified, and approved states.
- **Commits:** use clear, focused messages; conventional prefixes are welcome but optional.
- **Research safeguards:** keep human decisions, consent, data retention, withdrawal, provider provenance, and uncertainty visible.

## Contribution terms

The repository is distributed under the [GNU Affero General Public License v3.0](LICENSE). By submitting a contribution, you represent that you have the right to submit it and agree that it may be distributed under AGPL-3.0-only as part of this project.

No copyright assignment is implied by submitting to this fork. Contributors retain copyright in their own contributions unless they separately agree otherwise in writing. This fork policy does not alter the ownership or licensing of pre-existing OASIS code, and it does not replace any terms that the upstream project may apply to contributions submitted directly upstream.

This section is a repository contribution policy, not legal advice. Contributors should check employer or institutional intellectual-property requirements before submitting.

## Project scope

High-priority contributions improve reliability, researcher experience, methodological transparency, accessibility, governance, security, and deployment reproducibility. Sales, customer-support, advertising, surveillance, deceptive interviewing, and covert participant-profiling features are outside the intended scope.

Until the institutional gates in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) are complete, deployment and test contributions must use synthetic data only.
