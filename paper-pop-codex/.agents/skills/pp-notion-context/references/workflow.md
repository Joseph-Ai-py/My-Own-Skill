# pp-notion-context workflow
기능: notion-setup|notion-context

Codex MCP 연결 확인 후 config/notion.local.json의 승인 범위 확인. 설정 없으면 읽기 전용 탐색과 연결 계획만 제시. 기존 활성 Project/Resource/Content DB의 데이터소스 스키마 및 필드 유형 확인. 검색 결과의 조상/ID가 허용 범위인지 검증 후 필요한 페이지만 fetch. 민감 정보 제외. DOI/주제/버전 단위 캐시. 승인 정보는 실시간 확인.

## 종료 조건
실제 파일 또는 Notion 링크, 근거 및 검수 상태, 미완료 항목 보고. 검증 실패 시 완료로 표시하지 않는다.
