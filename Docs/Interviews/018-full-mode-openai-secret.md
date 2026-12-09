# 018. 전체 모드와 OpenAI 비밀 연결

- 날짜: 2026-11-29

## 질문

Cloud Run을 `full` 모드로 전환해 학생·교사 로그인과 채팅을 활성화할 것인가?

## 사용자 답변

- 전체 모드 전환 승인
- 기존 `.env.local`의 OpenAI API 키를 재사용하도록 요청

## 해석

- 로컬 `.env.local`은 Cloud Run에서 직접 읽을 수 없으므로 파일을 업로드하지 않는다.
- 키 값은 자동화 도구가 읽거나 출력하지 않고 사용자가 Google Secret Manager에 직접 입력한다.
- Cloud Run은 `OPENAI_API_KEY` Secret Manager 참조와 기존 `TEACHER_CODE` 참조를 사용한다.
- 비밀 참조가 정상임을 확인한 뒤에만 `DEPLOYMENT_MODE=full`로 전환한다.

## 남은 질문

- 없음. 비밀 입력은 사용자 인계 단계에서 진행한다.
