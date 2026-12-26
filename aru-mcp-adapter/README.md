# Aru Affect and Desire MCP Adapter

A Streamable HTTP MCP service that adds transactional persistence to the upstream `affect-desire-engine` for use with Aru. It keeps the upstream engine untouched and stores one state snapshot per conversation.

## Tools

- `get_state(conversation_id)` — current decayed state, revision and private background.
- `get_background(conversation_id)` — one-shot background for the next turn.
- `apply_event(...)` — apply meaningful changes to mood, focus, want, open loop or afterglow.
- `resolve_open_loop(conversation_id)` — mark genuine resolution and clear the unfinished matter.
- `plan_outreach(conversation_id, timezone_name)` — propose at most one future attachment-driven outreach.
- `evaluate_outreach(conversation_id, expected_revision, scheduled_at)` — suppress stale or receded outreach at wake time.

No visible `AD` marker is required. The service does not call a model and does not contain chat history.

## Event-driven outreach

After a meaningful state update, call `plan_outreach`. If `eligible` is true, the Aru host creates exactly one one-shot proactive wake at the returned `at`, carrying `expectedRevision` and `scheduled_at`. At wake time it calls `evaluate_outreach`; only an eligible result may produce a message. A newer interaction or state event cancels or replaces the previous proactive task.

The planner uses deterministic jitter, honours 23:00–08:00 quiet hours in the selected timezone, and refuses calm or negative states. It never runs periodic polling and never spends model tokens while waiting.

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

The default endpoint is `http://localhost:8000/mcp`. Deploy with a persistent volume for `/data/affect.sqlite3`. Set a random alphanumeric `MCP_TOKEN` of at least 32 characters and connect Aru to `https://YOUR_HOST/mcp` with Bearer authentication.

## Security and license

Do not expose an unauthenticated state service. SQLite WAL and `BEGIN IMMEDIATE` protect a single instance; multiple replicas need a shared transactional database. Do not store chat text or secrets in `want` or `open_loop`.

The state model is provided by `suki052/unspoken-heart`, directory `affect-desire-engine`, under the MIT License. This adapter is also MIT licensed. Preserve both notices when redistributing.
