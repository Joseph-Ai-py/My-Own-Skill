# YouTube production
python production.py FILE OUT --platform youtube --font FONT --video. 출력은 세로형 초안/썸네일/예상 SRT, 장편 EDL·음성 싱크는 실제 제작 후 검증. 실제 영상 길이와 챕터 일치 확인. offline Piper는 설치된 라이선스 확인 한국어 모델 사용 시에만 production.speech. 무음 영상은 게시용이 아니다.

python narrated.py PLATFORM_DOC OUT --font FONT --layout horizontal 또는 vertical. 별도 쇼츠/장편 원고와 화면용 display_text, 실제 음성 시간에 맞춘 자막과 장면표 생성. 장편은 5~8분 목표, 쇼츠는 30~60초 목표; 실제 길이 기준 검수. 챕터는 실제 플랫폼 규격에 맞게 최소 길이/간격 확인 후 확정.
