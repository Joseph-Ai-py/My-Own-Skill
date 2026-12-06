# PAPER POP — Codex Plus Edition
한국어 브랜딩·소비·트렌드 논문을 재미있게 설명하는 YouTube/Instagram 편집 워크플로.
현재: v0.4.0-alpha (v1.2 설계의 후속 구현). 실제 SNS 발행, 실제 논문 통합 UAT, Codex/Notion 실계정 인증 미완료.

## 시작
1. 저장소를 clone하고 paper-pop-codex 폴더를 Codex의 작업 디렉터리로 연다. ChatGPT 계정으로 로그인한다(API 키 불필요).
2. Python 3.10 이상에서 python -m unittest discover -s tests -v
3. Notion MCP: codex mcp add notion --url https://mcp.notion.com/mcp ; codex mcp login notion ; codex mcp list
4. config/notion.example.json을 config/notion.local.json으로 복사하고, Codex에서 $pp-notion-context로 활성 프로젝트/DB를 읽기 전용으로 탐색한다. 허용 ID와 필드 매핑을 사용자 확인 후 기록한다. 기존 DB 우선. 실제 Notion 도구 접근이 없으면 중단한다.
5. $pp-research 최근 30일 브랜딩 논문 후보를 찾아. $pp-review 선정 논문 원문을 검증해. $pp-instagram-create 또는 $pp-youtube-create로 제작한다.
6. python engine.py discover --query "brand experience consumer behavior" --days 30 --out workspace/candidates.json
7. python engine.py validate workspace/content.json ; python engine.py render workspace/content.json workspace/carousel.html
8. $pp-qa 로 원문 대비 의미와 저작권을 별도 확인 후 $pp-notion-sync 로 기록한다. 게시 자체는 사람이 진행한다.

LITE: 논문 1편/주, 후보 최대 10개, 카드뉴스 1개+릴스/쇼츠 공통 원고 1개, AI 재검수 1회. Plus 한도를 실시간 측정/강제하지 않으며 유료 API/크레딧 구매 금지. 사용량 부족 시 checkpoint 저장 후 중단. 동일 논문 brief 재사용.
## 상태
12개 SKILL.md, 한국어 규칙 기반 구조 검사, Crossref 후보 검색, SQLite 캐시, 로컬 체크포인트, 상대 성과 계산, HTML 카드뉴스 초안, Notion MCP 읽기/쓰기 절차. HTML 외 PNG 및 무음/제공 음원 MP4 생성 도구 추가. 실제 한국어 TTS 모델 및 콘텐츠 검수는 별도. 실제 학술 근거 검증은 Codex/편집자 담당. Notion은 이 프로젝트에서 별도 사용자 OAuth가 필요하며 API 토큰을 코드에 저장하지 않는다.
## 참고
- https://developers.openai.com/codex/skills
- https://developers.openai.com/codex/mcp
- https://developers.notion.com/guides/mcp/get-started-with-mcp
- https://github.com/Jakeschincariol/youtube-agent-skill
- https://github.com/Jakeschincariol/instagram-agent-skill
두 원본의 기능 분리와 평가 방식에서 아이디어를 참고했으며 코드를 복사하지 않았다.

## 후속 실행 도구
- python -m pip install -r requirements-render.txt (무료 로컬 라이브러리), ffmpeg/ffprobe, 한국어 글꼴 경로 필요.
- python production.py examples/content.synthetic.json workspace/ig --platform instagram --font /path/to/NotoSansCJK-Regular.ttc --video --seconds 2
- python production.py examples/content.synthetic.json workspace/yt --platform youtube --font /path/to/NotoSansCJK-Regular.ttc --video --seconds 2
- python build_packages.py --out workspace/dist
- notion_sync.py: MCP 도구 결과에 맞춘 transport 계약/계획/충돌 검사, 실제 MCP 호출은 Codex가 수행. examples/real-paper-candidates.json은 후보 목록이며 UAT 통과 아님.
- 상세 상태: docs/implementation-status.md

## 실제 연구 기반 초안 검증
- examples/paper-drafts/ 5개: 실제 2026 논문을 참고한 한국어 초안. 본문 일부 확인 3편, 검색 초록/발췌만 확인 2편. 모두 DRAFT. 철회/정정·저작권·독립 검수 미확인. 논문 전수 UAT가 완료된 것이 아니다.
- espeak-ng 로컬 설치 후 python narrated.py examples/paper-drafts/01-instagram-generations.json workspace/voice --font FONT --layout vertical. 음성의 실제 길이 기반으로 화면/자막을 맞춘다. 기계음 품질 및 발음은 사람 확인 필요. 수익화 전 음원/폰트/모델 라이선스 확인.
- python uat_drafts.py --font FONT --out workspace/paper-draft-uat : 5편의 카드뉴스/썸네일/세로 음성 영상 초안 파일 및 보고서 생성.

## Local Codex plugin and platform drafts
- python build_plugins.py --out workspace/plugins (compatibility manifests, local plugin archives; actual installation not tested)
- python usage.py doctor ; python usage.py summarize workspace/codex-trace.jsonl --out workspace/usage-summary.json
- python platform_uat.py --font FONT (10 separate short drafts, 1 horizontal long-form draft; measured timing report). All are draft media, no automatic publishing. See docs/codex-local.md for actual-account acceptance steps.
