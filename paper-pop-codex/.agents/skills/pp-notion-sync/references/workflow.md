# Notion sync
AGENTS.md, docs/notion.md, notion_sync.py 계약 참조. 허용된 config/notion.local.json 매핑에 agent_owned_properties 설정. 실제 MCP 스키마/고유키 조회, 0/1/복수 결과 분리, plan 및 digest 기록, 승인 후 최신 상태 재조회, 승인된 필드만 쓰기, 읽기 검증. 동시 쓰기/불명확 결과는 중단, pending_sync. 실제 Codex MCP OAuth 및 쓰기 검증을 하지 않았으면 완료 처리 금지.
