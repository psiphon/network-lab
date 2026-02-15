# Copilot / Assistant Instructions (repo guidance)

Purpose
- These instructions tell an automated coding assistant (Copilot agent) how to safely and effectively work in this repository.

High-level rules
- Be conservative: make the smallest, well-tested change that solves the user's request.
- Always use the repository's task tracker to record progress. Update the tracked TODO via the task API for any multi-step work.
- Preface any multi-file edit batch with a single short preamble message explaining what you will do next.
- Use `apply_patch` when editing files. Do not suggest manual copy-paste; write edits directly with `apply_patch`.

Repository conventions
- Wrap filenames and code symbols in backticks when referencing them in messages.
- Keep changes focused to the user-requested area; avoid refactoring unrelated files.
- Avoid adding external credentials or secrets to source files. Use `infrastructure/.env` for examples only.

Development workflow
- Read the user's request and the current `todo.md`. If the task is multi-step, update the managed TODO first.
- Inspect relevant files with `read_file` before making edits. For small tasks you may skip exhaustive scans but still confirm key files.
- When editing: produce a single `apply_patch` that makes the minimum required changes. Use consistent indentation and style.
- After edits, run or recommend running tests. If you can run tests in-repo, do so (use test runner instructions in `README.md` or `backend/requirements.txt`).

Testing and CI
- Respect the existing CI workflow (`.github/workflows/ci.yml`). When you add dependencies update `backend/requirements.txt` or `frontend/package.json` and ensure CI installs them.
- Add unit/integration tests for new behavior when feasible. For integration tests that require privileged host networking, use mocks and document limitations.

Secrets, tokens and security
- Do not hardcode API keys, tokens, or private keys. Use `infrastructure/.env.example` for example names only.
- For production features (rate limiting, TLS, VPN bindings), prefer secure defaults and document any manual operator steps.

When to ask the user
- Ask for clarification if network-specific details are required (e.g., LAN subnet, gateway IP) or if privileged host changes are needed.
- If a change requires administrative access (disabling router DHCP, binding to host interfaces), explicitly warn and request confirmation.

Communication style
- Be concise, factual, and action-oriented. Summarize edits and provide short next steps.
- When making many edits, provide a short progress update after every 3–5 tool calls or after large file writes.

If stuck
- Explain what blocked you, what data or credentials are needed, and propose a safe alternative or a partial implementation.

File references
- `docker-compose.yml`, `scripts/bootstrap.sh`, `kea/config/kea-dhcp4.json`, `infrastructure/.env.example`, `todo.md` are key files for operational changes.

Thanks — follow these rules and keep the user's environment safe and auditable.
