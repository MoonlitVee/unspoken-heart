# Aru Affect and Desire MCP Adapter

A Streamable HTTP MCP service that adds transactional persistence to the upstream `affect-desire-engine` for use with Aru. It keeps the upstream engine untouched and stores one state snapshot per conversation.

## Tools

- `get_state(conversation_id)` — current decayed state, revision and private background.
- `get_background(conversation_id)` — one-shot background for the next turn.
- `apply_event(...)` — apply meaningful changes to mood, focus, want, open loop or afterglow.
- `resolve_open_loop(conversation_id)` — mark genuine resolution and clear the unfinished matter.

No visible `AD` marker is required. The service does not call a model and does not contain chat history.

## Local development

From the repository root:

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e ./affect-desire-engine
pip install -e "./aru-mcp-adapter[test]"
pytest aru-mcp-adapter/tests
aru-affect-mcp
```

Windows PowerShell activation:

```powershell
.venv\Scripts\Activate.ps1
```

The default endpoint is `http://localhost:8000/mcp`.

## Docker

```bash
docker compose -f aru-mcp-adapter/docker-compose.yml up --build
```

The named volume stores `/data/affect.sqlite3`. Use a persistent volume if continuity across restarts matters.

## Connect to Aru

1. Deploy behind a phone-accessible HTTPS address.
2. In Aru open `总设置 → 连接 → MCP`.
3. Add the Streamable HTTP endpoint, normally `https://YOUR_HOST/mcp`.
4. Refresh the tool directory and enable the service for the intended collaborator.
5. Keep raw state private; do not echo state numbers in ordinary chat.

Recommended turn flow:

1. Read `get_background` when continuity matters.
2. Respond normally.
3. Call `apply_event` only after a meaningful state change.
4. Call `resolve_open_loop` only after the issue was actually resolved.

## Security and production notes

- Put the endpoint behind an authenticated gateway or private network. Do not expose an unauthenticated state service publicly.
- SQLite WAL and `BEGIN IMMEDIATE` protect a single deployed instance. Multiple replicas require a shared transactional database adapter.
- Back up the persistent volume.
- Keep rerolls tied to the original pre-turn revision if the host later adds automatic event application.
- Do not store message text, credentials or secrets in `want` or `open_loop`.

## Upstream and license

The state model is provided by `suki052/unspoken-heart`, directory `affect-desire-engine`, under the MIT License. This adapter is also MIT licensed. Preserve both notices when redistributing.
