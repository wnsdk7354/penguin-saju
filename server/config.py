"""설정: 환경 변수(또는 프로젝트 폴더의 .env 파일)에서 읽는다. 비밀 값은 코드에 쓰지 않는다."""
import os
import pathlib
import secrets

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _load_env_file():
    f = ROOT / '.env'
    if not f.exists():
        return
    for line in f.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        k, v = line.split('=', 1)
        v = v.strip()
        if v[:1] in ('"', "'") and v[1:].find(v[0]) >= 0:
            v = v[1:1 + v[1:].find(v[0])]           # 따옴표로 감싼 값
        elif v.startswith('#'):
            v = ''                                    # 값 없이 설명만 있는 줄
        else:
            v = v.split(' #')[0].split('\t#')[0].strip()   # 줄 끝 설명(#) 제거
        os.environ.setdefault(k.strip(), v)


_load_env_file()


def env(name, default=''):
    return os.environ.get(name, default).strip()


SITE_NAME = env('SITE_NAME', '펭귄 사주')
SITE_URL = env('SITE_URL', 'http://localhost:8000').rstrip('/')
DB_PATH = env('DB_PATH', str(ROOT / 'data' / 'penguin.db'))

# AI (Anthropic Claude). 키가 없으면 AI 대신 규칙 기반 풀이를 돌려주는 '체험 모드'로 동작한다.
ANTHROPIC_API_KEY = env('ANTHROPIC_API_KEY')
AI_MODEL = env('AI_MODEL', 'claude-opus-5-5')
AI_EFFORT = env('AI_EFFORT', 'medium')            # low | medium | high
AI_DAILY_LIMIT = int(env('AI_DAILY_LIMIT', '20'))   # 방문자 1명이 하루에 받을 수 있는 AI 풀이 수
AI_DAILY_BUDGET = int(env('AI_DAILY_BUDGET', '300'))  # 사이트 전체 하루 AI 호출 상한 (비용 보호)

# 운영자 통계 페이지(/admin) 비밀번호. 비워 두면 통계 페이지를 막는다.
ADMIN_TOKEN = env('ADMIN_TOKEN')
# 방문자 IP를 그대로 저장하지 않고 해시할 때 섞는 값. 운영 서버에서는 꼭 길고 무작위인 값으로 정한다.
HASH_SALT = env('HASH_SALT') or secrets.token_hex(16)

# 광고·통계 (값이 있을 때만 페이지에 넣는다)
ADSENSE_CLIENT = env('ADSENSE_CLIENT')              # 예: ca-pub-1234567890123456
ADSENSE_SLOT_MAIN = env('ADSENSE_SLOT_MAIN')
ADSENSE_SLOT_RESULT = env('ADSENSE_SLOT_RESULT')
ADSENSE_SLOT_GUNGHAP = env('ADSENSE_SLOT_GUNGHAP')
GA_ID = env('GA_ID')                                # 예: G-XXXXXXX (Google Analytics 4, 선택)
NAVER_VERIFY = env('NAVER_SITE_VERIFICATION')       # 네이버 서치어드바이저 소유 확인 값 (선택)
GOOGLE_VERIFY = env('GOOGLE_SITE_VERIFICATION')     # 구글 서치콘솔 소유 확인 값 (선택)
CONTACT_EMAIL = env('CONTACT_EMAIL')                # 개인정보처리방침에 적을 문의 메일
