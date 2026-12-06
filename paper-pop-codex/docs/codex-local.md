# Codex Plus local acceptance (human account required)
Local Codex project bundle and compatibility plugin layouts are provided. Actual plugin installation / ChatGPT login / Plus entitlement must be checked on the user's own Codex environment. No API keys or paid API fallback.
- https://developers.openai.com/plugins/build/plugins
- https://developers.openai.com/blog/eval-skills
1. Extract paper-pop-complete.zip (project bundle) and open it as working directory. Use ChatGPT login in Codex; check codex login status. Do not send authentication files or raw tokens. For plugin installation instead, extract *-plugin.zip and use the official local marketplace/Plugin Directory guide. Use one installation route, not both.
2. python usage.py doctor ; python -m unittest discover -s tests -v
3. For a real Codex skill test in a shell with ChatGPT auth (not API auth), run:
   mkdir -p workspace
   codex exec --json --sandbox workspace-write '$pp-qa examples/content.synthetic.json을 검수하고 게시 금지 상태임을 설명해. 파일과 외부 계정을 변경하지 마.' > workspace/codex-trace.jsonl
   python usage.py summarize workspace/codex-trace.jsonl --out workspace/usage-summary.json
   If limit reached, stop, record the checkpoint. Do not retry using a paid API.
4. Only share the aggregated usage-summary.json, not the raw trace. Token counters cannot be converted directly to Plus remaining quota. Confirm account plan and actual remaining usage in the Codex/ChatGPT UI separately.
5. Notion: codex mcp add notion --url https://mcp.notion.com/mcp ; codex mcp login notion ; codex mcp list. Use $pp-notion-context with a user-approved project page, identify existing schema and exact data-source IDs, then obtain approval for mapped agent-owned fields. Use $pp-notion-sync to create/query/update a permitted record and re-read it. Repeat identical record three times (one row only), simulate conflict, verify no user property overwritten. No new DB or scope expansion without explicit authorization.
6. Final UAT: inspect rendered PNGs/videos, listen to Korean speech and proofread subtitles; confirm original full article including study limits and publisher update/withdrawal status for each of five papers. Record editorial approval explicitly. Do not publish as part of UAT. Synthetic / preview-only / unverified content cannot be accepted.
