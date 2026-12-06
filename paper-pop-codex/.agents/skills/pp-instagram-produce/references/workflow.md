# Instagram production
검증된 콘텐츠 JSON을 입력받는다. python production.py FILE OUT --platform instagram --font FONT --video. HTML/PNG/MP4 결과 및 manifest 확인. --audio는 직접 확인한 음원만. 무음 영상은 draft; 게시 금지. 한국어 글꼴, 실제 자막·음원 싱크, 모바일 가독성, 권리 검토. 원문 근거 및 사용자 승인 없이 완료 처리하지 않는다.

내레이션·실제 시간 기반 영상: python narrated.py PLATFORM_DOC OUT --font FONT --layout vertical. 별도의 릴스 원고를 사용하고 실제 20~45초 목표, 오버타임은 수정 요청. espeak-ng 한국어 음성은 기계음 검토용이며 최종 음성은 사람의 청취 검수 필요.
