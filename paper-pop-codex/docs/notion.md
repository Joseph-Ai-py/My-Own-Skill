# Notion MCP workflow
공식 MCP https://mcp.notion.com/mcp 를 Codex에 OAuth로 연결. Codex 세션의 실제 tool schema 확인 후 사용(도구 이름 하드코딩 금지). ChatGPT에서 Notion을 연결했다는 사실이 Codex 인증을 보장하지 않는다.
1. 초기 설정: 활성 프로젝트 하위의 기존 논문/콘텐츠/성과 DB를 읽기 전용 탐색. 새 DB 필요 시 사용자 승인. DB URL과 데이터소스 ID 구분. 허용 ID 및 필드 매핑은 git 제외된 config/notion.local.json에 저장.
2. 읽기: 허용 루트/페이지/DB 범위만 fetch/query. 사용자 편집 지침·기존 DOI·콘텐츠 이력·성과를 최소 범위로 참조하고 실제 Notion URL 기록. 외부 논문이 최종 사실 출처.
3. 쓰기: python engine.py notion-plan config/notion.local.json research RECORD.json 로 허용 ID 및 고유 키 확인. 대상 DB 스키마와 필드 타입 실시간 확인. 동일 고유키 전부 조회. 0건 create, 1건 update, 2건 이상 중단. 사용자 필드는 덮어쓰지 않는다. 변경 직전 최신값 비교. 쓰기 권한 승인 후 MCP 도구로 적용하고 다시 읽어서 키/내용 일치 확인. 성공 후 체크포인트. 실패 또는 결과 불명확 시 조회부터 재시도, create 무작정 반복 금지.
4. 승인: Notion의 사용자 승인, 버전/파일 해시가 일치하는 경우만 기록. 실제 SNS 게시 기능 없음.
5. 권한: MCP 연결 권한을 최소화하고 Codex 쓰기 승인 사용. 설정 allowlist는 애플리케이션 규칙이지 서버 권한 경계가 아님. 민감한 일기/금융/군 관련 자료 불필요.

## 후속 동기화 프로토콜
notion_sync.py의 prepare/apply/context와 MockTransport 테스트를 참조. 실제 MCP 도구는 Codex가 현재 스키마로 호출하며 transport는 추상 계약이다. mapping에 agent_owned_properties 배열을 별도로 설정하고 사용자 편집 필드는 제외한다. prepare 후 plan digest를 승인받고 apply 직전에 다시 조회. 다중 클라이언트 간 원자적 CAS는 Notion MCP에서 보장되지 않으므로 단일 작업자 및 읽기 검증을 유지한다. 불명확한 쓰기 결과는 재조회 전 재시도 금지.
