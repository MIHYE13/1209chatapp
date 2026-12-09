# 028. 전체 모드와 OpenAI 비밀 연결

- 상태: 사용자 승인, 안전 입력 준비
- 날짜: 2026-11-29

## 결정

- 기존 `.env.local`에 있는 사용 가능한 `OPENAI_API_KEY`를 재사용한다.
- 로컬 파일이나 키 값을 저장소, 프론트엔드 또는 Cloud Run 일반 환경변수에 복사하지 않는다.
- 사용자가 Google Secret Manager에 키를 직접 입력하고 Cloud Run은 `OPENAI_API_KEY` 환경변수로 해당 비밀의 `latest` 버전만 참조한다.
- 참조와 실행 계정 권한을 확인한 뒤 `DEPLOYMENT_MODE=full`로 전환한다.

## 안전 절차

- 비밀 입력 화면에서는 접근성 트리, DOM, 스크린샷과 로그를 읽지 않는다.
- 값 입력 직전 사용자에게 브라우저 제어를 넘긴다.
- 사용자는 입력·저장을 마친 뒤 비밀값이 없는 상위 Secret Manager 목록 화면으로 이동한다.
- 자동화 재개 후 비밀 이름, 참조와 배포 상태만 확인한다.

## 검증 범위

- 공개 `/api/health` HTTP 200
- 학생 로그인 성공과 모둠 화면 진입
- 교사 코드 인증 성공
- OpenAI 도움 요청이 비밀 누락 503이 아닌 응답을 반환
- 허용된 Netlify Origin의 CORS와 WebSocket 연결
