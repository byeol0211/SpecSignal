# SpecSignal

작성 기준: 2026-11-24.

버전: `v1.0-rc.1` · 공개 환경 검증 대기

대학생이 자격증·공모전을 탐색하고 학교 시험 일정과 함께 준비 일정을 관리하는 반응형 웹입니다. PLSAi 화면과 FastAPI 백엔드를 연결했습니다.

## 현재 기능

- 이메일 회원가입·로그인, 기존 프로필 복원, 최초 학교·학과 입력과 프로필 수정.
- 자격증 공식 API 목록·상세·시험일정 조회, 분야별 필터·검색, 1열/2열 보기.
- Supabase `contests` 기반 공모전 목록·분야 필터·검색·포스터·상세 조회.
- 자격증·공모전 관심 저장과 마이페이지 관심 목록.
- 공식 시험일·공모전 접수 마감일을 일정 추가의 기본 날짜로 제공하고 직접 수정 허용.
- 학교 중간고사·기말고사 조회, 출처 확인 후 계정별 등록·수정·삭제.
- 홈 추천 카드 6개(2열 × 3행), 기간 일정의 연결된 형광펜 표시, 마이페이지 전체 일정 목록.
- Gemini 대화형 자격증·공모전 추천: 전공·직무·공부시간 반영, 실제 일정 조회, 준비기간 추정과 일정 겹침 표시, 상세·관심 저장·일정 추가 연결.

학교 시험 일정, 관심 목록, 개인 일정, 기본 프로필, 공부시간과 준비기간 기준은 Supabase에 계정별로 저장합니다. 로그인과 탭의 세션 복원 시 계정 데이터를 다시 불러옵니다. 공모전 제출·실제 알림 발송은 미연결입니다. 추천 대화는 현재 탭에서만 유지하고 로그아웃하면 지웁니다.

2026-11-24 맞춤 추천과 학교 학사일정 자동 검색·추출을 Gemini로 전환했습니다. 실제 Supabase 공모전 추천 생성과 동양미래대 공식 원문의 중간·기말고사 4개 추출·근거 검증을 확인했습니다. DB에 있는 일정은 그대로 재사용하며, 이미 확인한 학교 공식 주소도 먼저 사용합니다. 새 학교 주소 발견에 사용하는 Google Search는 현재 프로젝트에서 할당량 초과(429)가 확인되어 AI Studio의 검색 한도 확인이 필요합니다.

## 로컬 실행

Python 가상환경을 만들고 `.env.example`을 `.env`로 복사해 값을 설정합니다. 실제 `.env`는 Git에 올리지 않습니다.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m src.web.server
```

`start-web.cmd`로도 실행할 수 있습니다. 화면: `http://127.0.0.1:8000`, API 명세: `/api/openapi.json`.

주요 설정은 `DATA_GO_KR_API_KEY`, `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_DB_URL`, `GEMINI_API_KEY`입니다. 모델은 `GEMINI_MODEL`로 설정하고 기본값은 `gemini-3.5-flash-lite`입니다. Gemini 생성·Google Search의 프로젝트별 한도가 적용됩니다. 현재 추천·학교 일정 기능에는 Claude 키가 필요하지 않습니다.

## 저장소와 배포

`SpecSignal`은 최신 기능 코드·테스트·DB 마이그레이션·문서·배포 설정을 관리하는 대표 개발 저장소입니다. `PLSAi`에도 같은 기능의 실행 파일을 반영하되 루트 `index.html`, `CSS/`, `js/`를 유지하고 `pages/`와 Markdown은 변경하지 않습니다. Python 백엔드는 두 저장소 모두 `src/`에 둡니다. 두 저장소는 자동 동기화되지 않습니다.

두 저장소에 Render 배포 설정(`render.yaml`, `.python-version`)을 포함했습니다. 실제 서비스 생성과 공개 URL 발급은 아직 완료하지 않았습니다. GitHub Pages만으로는 Python API가 실행되지 않습니다. 자세한 절차는 [배포 안내](docs/deployment.md)를 참고하세요.

## 검증

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
# 실제 DB 검증: 테스트 데이터는 트랜잭션 종료 시 롤백
.\.venv\Scripts\python.exe -m tests.verify_academic_database
.\.venv\Scripts\python.exe -m tests.verify_recommendation_database
.\.venv\Scripts\python.exe -m tests.verify_account_library_database
```

브라우저 검증에는 개발 환경의 Playwright와 Edge를 사용했습니다. 런타임 의존성에는 포함하지 않습니다. 개별 기능 검증과 실제 클라우드 배포 검증은 구분합니다.

## 문서

현행 문서는 이 README와 아래 두 문서로 관리합니다.

- [개발 문서](docs/development.md): 코드 구조, API·DB 연결, 화면 규칙, 검증·제한사항
- [배포 문서](docs/deployment.md): 저장소 구조, Render 설정, 배포 후 확인

과거 구현과 DB 설계 상세는 [이전 기록](docs/history/README.md)에 보존합니다.
