# 교실 시연 MVP 검증 기록

- 검증일: 2026-11-25

## 자동 검사

- Python 백엔드 문법 검사 통과
- JavaScript 문법 검사 통과
- 백엔드 상태 API 통과
- 학생 로그인 및 네 역할 배정 통과
- 교사 1~6모둠 조회 통과
- 두 학생 WebSocket 메시지 동기화 통과
- 서버 시간 기반 활동 열림·종료 판정 통과
- 이미지 업로드 형식·경로 처리 통과
- `DEPLOYMENT_MODE=health-only`에서 `/api/health` HTTP 200 확인
- `DEPLOYMENT_MODE=health-only`에서 학생 로그인 API HTTP 503 차단 확인

## 브라우저 검사

- 학생 로그인 화면 표시 확인
- 모바일 폭의 중앙 채팅 우선 화면 확인
- 모바일 탭으로 수업 안내·채팅·작업 기록 전환 확인
- 메시지 전송과 AI 응답 표시 확인
- AI 작업 초안의 확인 대기 상태 확인
- 학생 확인 후 확정 상태 전환 확인
- 교사 화면의 1~6모둠 탭과 관찰 데이터 확인
- AI 과정 피드백 초안 생성 확인
- 교사 확인 후 학생 공개 저장 확인

## 현장 검증 필요

- 태블릿 4대와 교사 기기의 동일 와이파이 접속
- 학교 네트워크의 WebSocket 허용 여부
- 40분 이상 연결 유지와 재접속
- 학생 이름·모둠 오입력 대응
- 파일 업로드 속도와 용량
- 수업 종료 시 모든 기기의 동시 잠금

## 2026-11-26 Cloud Run 배포 검증

- GitHub `1209chatapp_back` 커밋 `15bff0a` 자동 빌드·배포 성공
- Cloud Run 최신 버전이 트래픽 100% 처리함
- 공개 HTTPS `/api/health` 응답 `{"status":"ok"}` 확인
- `health-only`에서 `/api/login` 차단 응답 확인
- 최소 인스턴스 0개, 최대 인스턴스 1개 확인
- 실제 학생 로그인·채팅은 `TEACHER_CODE`, 허용 프론트엔드 주소와 데이터 보관 구성을 완료한 뒤 별도 검증함

## 2026-11-27 비밀정보 노출 대응 검증

- Cloud Run 일반 환경변수에 잘못 입력된 `OPENAI_API_KEY`와 `TEACHER_CODE` 삭제 완료
- 중복 `ALLOWED_ORIGINS` 항목 삭제 완료
- `DEPLOYMENT_MODE=health-only` 복구 및 새 버전 배포 완료
- Cloud Run 정상 상태와 트래픽 전환 완료 확인
- 공개 HTTPS `/api/health` 응답 `{"status":"ok"}` 재확인
- 노출된 OpenAI 키 폐기·신규 키 발급과 Secret Manager 참조 연결은 다음 승인 단계에서 수행

## 2026-11-27 Netlify 프론트엔드 배포 및 안전 모드 연결

- Netlify 빌드 실패 원인이 누락된 공개 빌드 변수 `API_BASE_URL`, `WS_BASE_URL`임을 확인
- 두 변수에 Cloud Run 공개 HTTPS·WSS 주소를 설정하고 최신 `main` 커밋 재배포 성공
- 공개 `https://1209chatapp.netlify.app`에서 학생 로그인 화면 표시 확인
- `health-only` 로그인 차단 응답이 브라우저에서 `Failed to fetch`로 보이는 CORS 미들웨어 순서 문제를 확인
- CORS가 배포 차단 미들웨어의 503 응답까지 감싸도록 등록 순서를 조정함
- 허용된 Netlify Origin의 로그인 요청이 HTTP 503, 안내 JSON과 `Access-Control-Allow-Origin` 헤더를 반환하는 회귀 테스트 통과
- 메인 저장소 커밋 `b07b95c`, 백엔드 전용 저장소 커밋 `7a79fd5` 푸시 완료
- Cloud Build `36da4073-d555-4f43-9c61-bddc1172b70b` 빌드·이미지 푸시·Cloud Run 배포 성공
- 공개 Netlify 화면에서 검증용 입력 후 `배포 상태 확인 중입니다.` 안내가 표시되는 것을 확인
- 안전 모드에서 로그인 요청이 차단되어 검증용 학생 데이터는 생성되지 않음

## 2026-11-27 교사 코드 Secret Manager 참조 검증

- 기존 `TEACHER_CODE` 보안 비밀의 `latest` 버전을 Cloud Run 환경변수 참조로 설정함
- 일반 환경변수에는 `DEPLOYMENT_MODE=health-only`, `ALLOWED_ORIGINS`만 유지됨
- Cloud Run 실행 서비스 계정의 Secret Manager 접근 권한 누락으로 새 버전 생성은 실패함
- 실패한 버전으로 트래픽이 전환되지 않아 기존 공개 서비스는 정상 유지됨
- 공개 HTTPS `/api/health` 응답 `{"status":"ok"}` 재확인
- 공개 Netlify 학생 로그인 화면 정상 표시 재확인
- 다음 검증은 사용자 승인 후 해당 비밀 범위의 접근 권한을 부여하고 재배포하여 수행함

## 2026-11-27 교사 코드 Secret Manager 참조 완료 검증

- 사용자 승인 후 Cloud Run 실행 서비스 계정에 `TEACHER_CODE` 보안 비밀 범위의 `Secret Manager Secret Accessor` 역할만 부여함
- 새 Cloud Run 버전의 컨테이너 상태 확인과 트래픽 전환 완료
- 일반 환경변수 `DEPLOYMENT_MODE=health-only`, `ALLOWED_ORIGINS` 유지 확인
- 보안 비밀 환경변수 `TEACHER_CODE`가 Secret Manager `latest` 버전 참조로 연결됨을 확인
- 공개 HTTPS `/api/health` 응답 `{"status":"ok"}` 확인
- 허용된 Netlify Origin의 로그인 요청이 HTTP 503과 `Access-Control-Allow-Origin` 헤더를 반환함
- 안전 모드에서 요청이 차단되어 검증용 학생 데이터가 생성되지 않음
- OpenAI 키는 변경하지 않음

## 2026-11-30 공개 WebSocket 복구 검증

- Netlify 로그인 후 채팅 상태가 `모둠원과 연결하고 있어요.`에서 진행되지 않는 현상 재현
- Cloud Run 직접 WebSocket 업그레이드 요청이 HTTP 404를 반환함을 확인
- 배포 이미지의 `uvicorn==0.38.0` 최소 설치에 WebSocket 프로토콜 구현이 포함되지 않은 원인 확인
- 배포 의존성을 `uvicorn[standard]==0.38.0`으로 변경
- 백엔드 전용 저장소 커밋 `2e5057c`와 Cloud Build `af763bad` 성공 확인
- 공개 API 학생 로그인 성공 및 활동 열림 상태 확인
- 공개 `wss://science-chat-backend-174233430510.asia-northeast3.run.app/ws` 연결 성공
- 검증 메시지 전송 후 동일 메시지의 WebSocket 실시간 수신 성공
- AI 자동 개입과 안내형 역할 순환은 이번 복구 범위에서 구현하지 않음

## 2026-12-03 안내형 역할 순환과 즉시 AI 질문 검증

- `Tests/test_guided_role_ai.py`의 4개 자동 검사 통과
- 현재 차례가 아닌 학생의 메시지는 정상 저장되지만 역할 차례와 AI 호출을 변경하지 않음
- 파일 첨부 메시지는 이번 범위에서 역할 발언 완료로 처리하지 않음
- 현재 차례 학생의 텍스트 발언 후 미배정 역할을 건너뛰고 다음 참여 역할로 이동함
- 같은 학생 메시지 ID에는 AI 질문이 한 번만 저장됨
- AI 생성 실패 시 원래 학생 메시지는 유지되고 호출 상태만 실패로 분리됨
- FastAPI WebSocket 통합 검사에서 학생 메시지 → 역할 변경 → AI 질문 순서로 수신됨
- 실제 OpenAI 키 대신 가짜 응답 객체를 사용하여 비밀값과 비용 없이 자동 호출 흐름을 검증함
- Python 문법 검사, JavaScript 문법 검사와 프론트엔드 정적 빌드 통과
- `git diff --check` 통과
- 공개 배포와 실제 OpenAI 응답 시간·태블릿 동시 사용 검증은 후속 단계로 남음

## 2026-12-09 학생 4인 동시 접속 검증

- 공개 Netlify 프론트엔드 HTTP 200 확인
- 공개 프론트엔드가 Cloud Run의 HTTPS API와 WSS WebSocket 주소를 사용함을 확인
- 공개 Cloud Run `/api/health` 정상 응답 확인
- 배포된 `SCIENCE6` 활동은 확인 시점에 타이머가 종료되어 `isOpen=false`였음
- 격리된 임시 SQLite 데이터베이스에서 합성 사용자 4명의 동시 로그인 성공
- 네 사용자에게 이끄미·기록이·나누미·지키미 역할이 순서대로 배정됨
- 같은 모둠의 WebSocket 네 연결이 동시에 유지됨
- 한 사용자가 전송한 동일 메시지를 네 연결 모두가 수신함
- 관련 기존 회귀 검사 8개도 함께 통과함
- 실제 태블릿 4대와 학교 네트워크 검증은 교사가 활동 시간을 다시 시작한 후 진행해야 함
