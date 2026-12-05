# 펭귄 사주 — 설정·배포 안내서

무료 AI 사주 사이트입니다. 만세력 계산은 서버의 계산 엔진이 하고, AI(Claude)는 계산된 값만 받아 쉬운 말로 풀어 씁니다.
AI 키가 없어도 사이트는 돌아갑니다(체험 모드: 규칙 풀이 + 짧은 요약). 키를 넣는 순간 긴 AI 풀이가 켜집니다.

---

## 1. 폴더 구조

```
penguin-saju/
├─ server/            파이썬 서버
│  ├─ app.py          웹 서버(페이지·API·광고·SEO·통계)
│  ├─ engine.py       만세력 엔진 (절입 시각, 경도·서머타임 보정, 음력 변환, 대운)
│  ├─ analysis.py     명리 규칙 분석 (용신 참고, 세운·월운·일진 점수, 궁합)
│  ├─ ai.py           AI 풀이 (Claude 호출, 프롬프트, 체험 모드)
│  ├─ db.py           SQLite (AI 풀이 저장본, 방문 통계, 하루 사용 한도)
│  ├─ config.py       설정 읽기 (.env)
│  └─ data/manse.json 절기·음력 자료
├─ web/               화면 (HTML·CSS·JS, 펭귄 그림)
├─ tests/             만세력 검증 테스트 (1,600건 넘는 사례)
├─ .env.example       설정 예시 → .env 로 복사해서 사용
├─ requirements.txt   필요한 패키지 (anthropic, gunicorn)
└─ Dockerfile         서버에 올릴 때 쓰는 설정
```

**만세력 엔진과 AI는 분리되어 있습니다.** AI는 사주 글자를 계산하지 않습니다. 서버가 계산한 팔자·오행·십성·대운·세운을
프롬프트로 넘기고, "새로 계산하거나 지어내지 말 것, 확정적 예언·겁주는 말 금지, 건강·돈·법 문제는 전문가 상담 권유"를
시스템 지시로 고정해 두었습니다 (`server/ai.py`의 `SYSTEM`).

---

## 2. 내 컴퓨터에서 실행하기

파이썬 3.10 이상이 필요합니다.

```powershell
cd penguin-saju
python -m pip install -r requirements.txt
copy .env.example .env
python server/app.py
```

브라우저에서 http://localhost:8000 을 엽니다. `.env`에 아무것도 안 넣어도 체험 모드로 동작합니다.

검증 테스트:

```powershell
python -m unittest tests.test_engine
```

---

## 3. AI 연결하기 (Anthropic Claude API)

1. https://console.anthropic.com 에 가입합니다. (claude.ai 계정과는 별개인 개발자용 콘솔입니다)
2. **Settings → Billing**에서 결제 카드를 등록하고 크레딧을 충전합니다. 처음엔 소액(예: 10~20달러)으로 시작하세요.
3. **Settings → Limits**에서 **월 사용 한도(spend limit)**를 꼭 정해 두세요. 예상보다 방문자가 몰려도 이 금액 이상은 나가지 않습니다.
4. **API Keys → Create Key**로 키를 만들고, `.env`의 `ANTHROPIC_API_KEY=` 뒤에 붙여 넣습니다.
5. 서버를 다시 시작하면 "AI 풀이 받기" 버튼이 진짜 AI 풀이로 바뀝니다.

> 키는 **서버의 `.env`에만** 둡니다. 화면(HTML/JS)에는 절대 들어가지 않게 만들어 두었습니다. 키가 유출됐다면 콘솔에서 바로 삭제하고 새로 만드세요.

### 비용 감 잡기

| 모델 (`AI_MODEL`) | 가격 (100만 토큰당 입력 / 출력) | 풀이 1번 대략 |
|---|---|---|
| `claude-opus-5-5` (기본, 가장 좋은 글) | $4 / $20 | 약 $0.03~0.08 (40~110원) |
| `claude-sonnet-5-5` (가성비) | $2 / $10 | 약 $0.015~0.04 (20~55원) |

- 평생 사주처럼 긴 풀이가 비싸고, 오늘의 운세처럼 짧은 풀이는 쌉니다. 가격은 바뀔 수 있으니 https://platform.claude.com/docs/en/about-claude/pricing 에서 확인하세요.
- **같은 사람·같은 주제는 30일 동안 저장본을 다시 보여 주므로 비용이 0원**입니다 (오늘의 운세는 하루 단위).
- 안전장치: `AI_DAILY_LIMIT`(한 사람 하루 횟수, 기본 20), `AI_DAILY_BUDGET`(사이트 전체 하루 횟수, 기본 300).
  기본값이면 하루 최대 비용이 Opus 기준 약 $25 정도로 묶입니다. 광고 수익을 보면서 천천히 올리세요.
- AI가 실패한 요청은 횟수에서 다시 빼 줍니다.

---

## 4. 인터넷에 올리기 (배포)

필요한 것: **도메인**(가비아·카페24·Cloudflare 등에서 구입, 1년 1~2만 원대)과 **서버**.
SQLite 파일(`/data/penguin.db`)이 지워지지 않도록 **영구 디스크(volume)**가 있는 곳을 고르세요.

### 방법 0. Render 블루프린트 (추천, 프로그램 설치 없이 웹에서만)
1. https://github.com 가입 → **New repository**(Private 가능) → **uploading an existing file** → 폴더 안 파일·폴더를 전부 끌어다 놓고 Commit.
2. https://render.com 가입(GitHub로 로그인) → **New → Blueprint** → 방금 만든 저장소 선택.
   `render.yaml`대로 싱가포르 서버 + 1GB 디스크(`/data`)가 잡힙니다. 비용은 월 약 $7.25입니다.
3. 입력 칸이 뜨면 `SITE_URL`은 일단 비우고, `ANTHROPIC_API_KEY`(없으면 비움)를 넣은 뒤 **Apply**를 누릅니다.
4. 배포가 끝나면 나오는 `https://penguin-saju-xxxx.onrender.com` 주소를 **Environment**의 `SITE_URL`에 넣고 저장합니다(자동 재배포).
5. 도메인은 **Settings → Custom Domains**에 추가하고, 도메인 회사의 DNS에 Render가 알려 주는 값을 넣은 뒤 `SITE_URL`을 그 주소로 바꿉니다.
6. `/admin` 비밀번호(`ADMIN_TOKEN`)는 Render가 자동으로 만들어 줍니다. Environment에서 확인하세요.

### 방법 A. 컨테이너 호스팅 (가장 쉬움)
Fly.io, Railway, Render처럼 Dockerfile을 그대로 올릴 수 있는 곳을 씁니다.
1. 이 폴더를 GitHub 저장소에 올립니다 (`.env`는 `.gitignore`에 들어 있어 올라가지 않습니다).
2. 호스팅에서 저장소를 연결하고 Dockerfile로 배포합니다.
3. **환경 변수(Secrets)** 메뉴에 `.env.example`의 항목들을 넣습니다. 최소한 `SITE_URL`, `ANTHROPIC_API_KEY`, `ADMIN_TOKEN`, `HASH_SALT`.
4. **볼륨**을 만들어 `/data`에 연결합니다.
5. 도메인을 연결하면 HTTPS 인증서는 호스팅이 자동으로 붙여 줍니다.

### 방법 B. 직접 리눅스 서버(VPS)
```bash
sudo apt install -y python3-venv caddy
git clone <저장소> /srv/penguin-saju && cd /srv/penguin-saju
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env && nano .env        # 값 채우기
.venv/bin/gunicorn --chdir server -k gthread -w 2 --threads 16 --timeout 300 -b 127.0.0.1:8000 app:app
```
Caddy 설정(`/etc/caddy/Caddyfile`) 한 줄이면 HTTPS까지 자동입니다:
```
example.com {
    reverse_proxy 127.0.0.1:8000 {
        flush_interval -1
    }
}
```
(`flush_interval -1`은 AI 풀이가 한 글자씩 흘러나오게 하는 설정입니다.) gunicorn은 systemd 서비스로 등록해 두면 재부팅 후에도 자동으로 켜집니다.

### 꼭 정해야 하는 값
- `SITE_URL` — 실제 주소 (예: `https://pengsaju.com`). 검색 등록, 공유 미리보기에 쓰입니다.
- `HASH_SALT` — 길고 무작위인 문자열. 비우면 서버를 껐다 켤 때마다 바뀌어 AI 저장본을 못 쓰게 됩니다.
  만드는 법: `python -c "import secrets; print(secrets.token_hex(32))"`
- `ADMIN_TOKEN` — `/admin` 통계 페이지 비밀번호.
- `CONTACT_EMAIL` — 개인정보처리방침에 표시되는 문의처 (애드센스 심사에도 도움이 됩니다).

---

## 5. 구글 애드센스 붙이기

광고 자리는 메인, 사주 결과(중간), 궁합 결과(중간) 세 곳에 준비되어 있습니다. 모두 "광고" 표시와 점선으로 본문과 구분되고,
결과를 덮지 않습니다. 광고 코드를 넣기 전에는 자리 자체가 숨겨져 있습니다.

1. 사이트를 도메인으로 먼저 공개합니다 (애드센스는 실제 운영 중인 사이트만 심사합니다).
2. https://adsense.google.com 가입 → **사이트 추가**에 도메인 입력.
3. 게시자 ID(`ca-pub-…`)를 `.env`의 `ADSENSE_CLIENT`에 넣고 서버를 다시 시작합니다.
   → 애드센스 확인용 스크립트와 `/ads.txt`가 자동으로 나옵니다.
4. 심사 신청. 보통 며칠~몇 주 걸립니다. 개인정보처리방침·이용약관·소개 페이지는 이미 있습니다.
5. 승인 후 **광고 → 광고 단위 기준 → 디스플레이 광고**로 단위를 3개 만들고(메인/결과/궁합),
   각 `data-ad-slot` 번호를 `ADSENSE_SLOT_MAIN`, `ADSENSE_SLOT_RESULT`, `ADSENSE_SLOT_GUNGHAP`에 넣습니다.
6. **수익 받기**: 애드센스 **결제** 메뉴에서 세금 정보, 은행 계좌(해외 송금 받을 수 있는 계좌)를 등록하고,
   수익이 $10를 넘으면 우편으로 오는 PIN을 입력합니다. $100이 넘으면 다음 달에 지급됩니다.

> 자동 광고(Auto ads)는 켜지 않는 것을 권합니다. 결과 글 사이에 광고가 마구 끼어들어 "광고가 결과를 덮지 않게" 한 설계가 깨질 수 있습니다.

---

## 6. 검색 등록 (SEO)

페이지마다 제목·설명·대표 이미지(공유 미리보기)·canonical·구조화 데이터가 들어가 있고, `/sitemap.xml`과 `/robots.txt`가 자동으로 나옵니다.

- **구글 서치 콘솔** (https://search.google.com/search-console): URL 접두어로 사이트 추가 → "HTML 태그" 확인 방식 →
  `content="…"` 안의 값만 `GOOGLE_SITE_VERIFICATION`에 넣고 재시작 → 확인 → **Sitemaps**에 `sitemap.xml` 제출.
- **네이버 서치어드바이저** (https://searchadvisor.naver.com): 사이트 등록 → HTML 태그 값을 `NAVER_SITE_VERIFICATION`에 → 확인 →
  **요청 → 사이트맵 제출**에 `https://도메인/sitemap.xml`.
- 다음(카카오)은 https://webmaster.daum.net 에서 등록할 수 있습니다.

---

## 7. 방문 통계

- **기본 통계**: `https://도메인/admin` 에서 `ADMIN_TOKEN`으로 들어가면 날짜별 방문·사주 계산·궁합·AI 호출 수, 많이 본 페이지,
  유입 사이트, 모바일/PC 비율을 볼 수 있습니다. IP는 저장하지 않습니다.
- **구글 애널리틱스(선택)**: https://analytics.google.com 에서 속성을 만들고 측정 ID(`G-…`)를 `GA_ID`에 넣으면 됩니다.

---

## 8. 개인정보와 안전

- 이름·생년월일·출생 시간은 **서버에 저장하지 않습니다.** 계산 후 바로 버리고, 방문자가 원하면 그 사람의 브라우저에만 저장됩니다
  (결과 화면의 "이 기기에서 지우기"로 삭제).
- AI 풀이 저장본은 출생 정보를 되돌릴 수 없는 해시를 열쇠로 30일만 보관하고, 방문 기록은 400일 뒤 자동 삭제됩니다.
- AI 풀이를 누르면 계산된 사주 값과 닉네임이 Anthropic으로 전송된다는 점이 개인정보처리방침에 적혀 있습니다.
- 서버는 HTTPS 뒤에서만 운영하세요 (방법 A·B 모두 자동).

---

## 9. 나중에 결제(유료 상품)를 붙인다면

지금은 전부 무료이고 광고로 운영하는 구조라 결제 계정은 필요 없습니다. 나중에 "심층 풀이 PDF" 같은 유료 상품을 만들려면:
- 사업자등록 + **통신판매업 신고**가 필요합니다.
- 국내 결제는 토스페이먼츠·포트원(아임포트) 같은 PG사에 가입해 연동합니다.
- 개인정보처리방침과 이용약관에 결제·환불 조항을 추가해야 합니다.

---

## 10. 고치거나 늘릴 때

- **풀이 문구**: `web/js/texts.js`(일간·오행·십성·대운·세운·일진), `web/js/texts2.js`(용어 설명·인간관계·궁합).
- **결과 화면 순서**: `web/js/result.js`의 `PLAN` (메뉴별로 어떤 섹션을 어떤 순서로 보여 줄지).
- **새 운세 메뉴 추가**: `server/app.py`의 `MENUS`, `server/ai.py`의 `TOPICS`, `web/js/result.js`의 `PLAN`에 같은 이름으로 한 줄씩 추가.
- **AI 말투·규칙**: `server/ai.py`의 `SYSTEM`. 바꾸면 저장본과 맞지 않을 수 있으니 바꾼 뒤엔 `data/penguin.db`의 `ai_cache`를 비워 주세요.
- **계산 규칙**: `server/engine.py`, `server/analysis.py`. 고친 뒤엔 꼭 `python -m unittest tests.test_engine`을 돌리세요.

사주 풀이는 전통 명리학을 바탕으로 한 참고·자기 이해용 콘텐츠이며, 미래를 확정적으로 예언하지 않도록 화면 문구와 AI 지시 모두에 반영해 두었습니다.
