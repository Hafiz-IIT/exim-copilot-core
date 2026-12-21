# Agensi Skill Package

Standalone agent-skill package with no third-party runtime dependencies.

Contents:
- SKILL.md — agent workflow and safety boundaries
- exim_copilot_core.py — deterministic local workflow core
- role_policy.py — in-process role policy example
- tests/ — synthetic deterministic unit tests

Test with Python 3.10+:
python -m unittest discover -s tests -v

Use synthetic or redacted inputs only. Never include private customer documents, credentials, or confidential business data.
