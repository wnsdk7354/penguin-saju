"""펭귄 사주 웹 서버 (WSGI). 표준 라이브러리만으로 돌아가고, 운영에서는 gunicorn 으로 띄운다.

    로컬:  python server/app.py            → http://localhost:8000
    운영:  gunicorn --chdir server -k gthread --threads 8 -w 2 -b 0.0.0.0:8000 app:app
"""
from __future__ import annotations

import datetime as dt
import html
import json
import logging
import mimetypes
import pathlib
import re
import sys
import threading
import time

sys.path.insert(0, str(pathlib.Path(__file__).parent))

import ai          # noqa: E402
import analysis    # noqa: E402
import config      # noqa: E402
import db          # noqa: E402
import engine      # noqa: E402

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s %(message)s')
log = logging.getLogger('penguin')
WEB = config.ROOT / 'web'
MAX_BODY = 16 * 1024

# 운세 메뉴: 주소, 제목, 검색 설명
MENUS = {
    'today': ('오늘의 운세', '내 사주와 오늘의 일진으로 보는 무료 오늘의 운세. 재물·연애·일·건강을 펭귄이 쉽게 풀어 드려요.'),
    'lifetime': ('평생 사주', '생년월일시로 사주팔자, 오행, 십성, 대운을 계산하고 타고난 성격과 인생 흐름을 풀어 주는 무료 평생 사주.'),
    'money': ('재물운', '내 사주로 보는 재물운과 돈 버는 방식, 돈이 새는 패턴, 재물운이 좋아지는 시기를 무료로 확인하세요.'),
    'love': ('연애운', '사주로 보는 연애 스타일과 잘 맞는 사람, 인연이 들어오는 시기. 귀여운 펭귄이 알려 주는 무료 연애운.'),
    'marriage': ('결혼운', '배우자 자리와 배우자 별로 보는 결혼운, 결혼 생활의 모습과 좋은 시기를 무료로 풀어 드려요.'),
    'career': ('직업운', '사주로 보는 직업 적성과 사업운, 이직·창업 시기. 십성과 대운으로 풀어 주는 무료 직업운.'),
    'health': ('건강운', '오행 분포로 보는 체질 경향과 생활 습관 조언. 사주로 보는 무료 건강운.'),
    'year': ('올해의 운세', '올해와 내년의 세운, 대운, 달마다의 월운으로 보는 무료 신년 운세.'),
}
PAGES = {
    '/': ('index.html', None, '무료 AI 사주 · 오늘의 운세', '귀여운 펭귄이 사주팔자를 계산하고 AI로 쉽게 풀어 주는 무료 사주 사이트. 오늘의 운세, 평생 사주, 재물운, 연애운, 궁합까지.'),
    '/gunghap': ('gunghap.html', 'gunghap', '궁합 보기', '두 사람의 생년월일시로 연애 궁합, 결혼 궁합, 성격 궁합을 계산하고 펭귄이 AI로 풀어 주는 무료 궁합.'),
    '/type': ('type.html', 'type', '나는 어떤 동물? 사주 동물 유형 테스트', '생일만 넣으면 사주로 보는 나의 동물·꽃 유형과 나랑 찰떡인 친구 유형. 친구에게 링크를 보내 궁합도 확인해 보세요.'),
    '/about': ('about.html', None, '펭귄 사주 소개', '펭귄 사주가 사주를 계산하고 해석하는 방법을 소개합니다.'),
    '/privacy': ('privacy.html', None, '개인정보처리방침', '펭귄 사주의 개인정보처리방침입니다.'),
    '/terms': ('terms.html', None, '이용약관', '펭귄 사주의 이용약관입니다.'),
    '/admin': ('admin.html', None, '운영 통계', '운영자 통계'),
}
for k, (t, dsc) in MENUS.items():
    PAGES[f'/fortune/{k}'] = ('fortune.html', k, t, dsc)


# ---------- 공통 ----------
def _headers(ctype: str, extra=None, cache='no-store'):
    h = [('Content-Type', ctype), ('Cache-Control', cache),
         ('X-Content-Type-Options', 'nosniff'), ('Referrer-Policy', 'strict-origin-when-cross-origin'),
         ('X-Frame-Options', 'SAMEORIGIN'), ('Permissions-Policy', 'camera=(), microphone=(), geolocation=()')]
    return h + (extra or [])


def _json(start, obj, status='200 OK'):
    body = json.dumps(obj, ensure_ascii=False, default=str).encode()
    start(status, _headers('application/json; charset=utf-8'))
    return [body]


def _err(start, status, msg):
    return _json(start, {'error': msg}, status)


def _read_json(environ):
    try:
        n = int(environ.get('CONTENT_LENGTH') or 0)
    except ValueError:
        n = 0
    if n <= 0 or n > MAX_BODY:
        raise ValueError('bad body')
    return json.loads(environ['wsgi.input'].read(n).decode('utf-8'))


def _client(environ):
    ip = (environ.get('HTTP_X_FORWARDED_FOR') or environ.get('REMOTE_ADDR') or '').split(',')[0].strip()
    ua = environ.get('HTTP_USER_AGENT', '')
    device = 'mobile' if re.search(r'Mobi|Android|iPhone', ua) else 'desktop'
    return db.visitor_hash(ip, ua), device


def _head_extra() -> str:
    out = []
    if config.ADSENSE_CLIENT:
        out.append(f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={html.escape(config.ADSENSE_CLIENT)}" crossorigin="anonymous"></script>')
        out.append(f'<meta name="google-adsense-account" content="{html.escape(config.ADSENSE_CLIENT)}">')
    if config.GA_ID:
        g = html.escape(config.GA_ID)
        out.append(f'<script async src="https://www.googletagmanager.com/gtag/js?id={g}"></script>'
                   f"<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag('js',new Date());gtag('config','{g}');</script>")
    if config.GOOGLE_VERIFY:
        out.append(f'<meta name="google-site-verification" content="{html.escape(config.GOOGLE_VERIFY)}">')
    if config.NAVER_VERIFY:
        out.append(f'<meta name="naver-site-verification" content="{html.escape(config.NAVER_VERIFY)}">')
    return '\n'.join(out)


_tpl_cache: dict[str, str] = {}
_ver: list[str] = []


def _asset_version() -> str:
    """js/css 주소 뒤에 붙는 버전. 파일이 바뀌면 값이 바뀌어 브라우저가 새 파일을 받는다."""
    if _ver and not config.SITE_URL.startswith('http://localhost'):
        return _ver[0]
    m = max(int(p.stat().st_mtime) for d in ('js', 'css') for p in (WEB / d).iterdir())
    _ver[:] = [format(m, 'x')]
    return _ver[0]


def _render_page(path, name, menu, title, desc):
    src = _tpl_cache.get(name) if not config.SITE_URL.startswith('http://localhost') else None
    if src is None:
        src = (WEB / name).read_text(encoding='utf-8')
        src = src.replace('{{HEAD}}', (WEB / 'partials' / 'head.html').read_text(encoding='utf-8'))
        src = src.replace('{{HEADER}}',(WEB / 'partials' / 'header.html').read_text(encoding='utf-8'))
        src = src.replace('{{FOOTER}}', (WEB / 'partials' / 'footer.html').read_text(encoding='utf-8'))
        _tpl_cache[name] = src
    full_title = f'{title} | {config.SITE_NAME}' if path != '/' else f'{config.SITE_NAME} - {title}'
    rep = {
        '{{TITLE}}': html.escape(full_title), '{{H_TITLE}}': html.escape(title), '{{DESC}}': html.escape(desc),
        '{{CANONICAL}}': config.SITE_URL + path, '{{SITE_URL}}': config.SITE_URL, '{{SITE_NAME}}': html.escape(config.SITE_NAME),
        '{{MENU}}': menu or '', '{{HEAD_EXTRA}}': _head_extra(), '{{CONTACT}}': html.escape(config.CONTACT_EMAIL or '사이트 하단 문의처'),
        '{{YEAR}}': str(dt.date.today().year), '{{V}}': _asset_version(),
    }
    for k, v in rep.items():
        src = src.replace(k, v)
    return src.encode()


def _site_config_js():
    pub = {'name': config.SITE_NAME, 'url': config.SITE_URL, 'ai': ai.enabled(),
           'adsense': config.ADSENSE_CLIENT or '',
           'slots': {'main': config.ADSENSE_SLOT_MAIN, 'result': config.ADSENSE_SLOT_RESULT, 'gunghap': config.ADSENSE_SLOT_GUNGHAP},
           'aiLimit': config.AI_DAILY_LIMIT}
    return ('window.SITE=' + json.dumps(pub, ensure_ascii=False) + ';').encode()


def _sitemap():
    today = dt.date.today().isoformat()
    urls = ['/', '/type', '/gunghap'] + [f'/fortune/{k}' for k in MENUS] + ['/about', '/privacy', '/terms']
    body = ''.join(f'<url><loc>{config.SITE_URL}{u}</loc><lastmod>{today}</lastmod>'
                   f"<changefreq>{'daily' if u in ('/', '/fortune/today') else 'weekly'}</changefreq></url>" for u in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>'.encode()


# ---------- API ----------
def _public_result(n, r, x):
    """화면에 보낼 계산 결과 (입력 이름 포함, 서버 저장 없음)."""
    return {'input': {k: n[k] for k in ('name', 'gender', 'cal', 'y', 'm', 'd', 'hour', 'minute', 'city', 'yaja')},
            'r': r, 'x': x}


def api_saju(environ, start):
    body = _read_json(environ)
    n = analysis.normalize(body.get('input') or {})
    r = analysis.compute(n)
    x = analysis.extras(r)
    v, dev = _client(environ)
    db.log_event('saju', body.get('menu', '')[:20], v, '', dev)
    return _json(start, _public_result(n, r, x))


def api_gunghap(environ, start):
    body = _read_json(environ)
    na, nb = analysis.normalize(body.get('a') or {}), analysis.normalize(body.get('b') or {})
    ra, rb = analysis.compute(na), analysis.compute(nb)
    xa, xb = analysis.extras(ra), analysis.extras(rb)
    gh = analysis.gunghap(ra, rb)
    v, dev = _client(environ)
    db.log_event('gunghap', '', v, '', dev)
    return _json(start, {'a': _public_result(na, ra, xa), 'b': _public_result(nb, rb, xb), 'gh': gh})


def api_ai(environ, start):
    body = _read_json(environ)
    topic = body.get('topic')
    if topic not in ai.TOPICS:
        return _err(start, '400 Bad Request', '알 수 없는 주제예요.')
    n = analysis.normalize(body.get('input') or {})
    r = analysis.compute(n)
    x = analysis.extras(r)
    partner = gh = None
    key_parts = [analysis.profile_key(n), topic, ai.config.AI_MODEL]
    if topic == 'gunghap':
        nb = analysis.normalize(body.get('partner') or {})
        rb = analysis.compute(nb)
        partner, gh = (nb, rb, analysis.extras(rb)), analysis.gunghap(r, rb)
        key_parts.append(analysis.profile_key(nb))
    if topic in ('today',):
        key_parts.append(x['today'])
    elif topic in ('year', 'lifetime', 'money', 'love', 'marriage', 'career', 'health', 'gunghap'):
        key_parts.append(x['today'][:7])          # 한 달 단위로 새로 쓴다 (세운·월운 반영)
    # 이름은 풀이에 쓰이므로 캐시 키에도 넣는다 (해시로만 저장)
    key = db.salted('|'.join(key_parts + [n['name'], partner[0]['name'] if partner else '']))
    v, dev = _client(environ)
    head = _headers('text/plain; charset=utf-8', [('X-Accel-Buffering', 'no')])

    cached = db.cache_get(key)
    if cached:
        db.log_event('ai_cached', topic, v, '', dev)
        start('200 OK', head + [('X-AI-Source', 'cache')])
        return [cached.encode()]

    if not ai.enabled():
        db.log_event('ai_demo', topic, v, '', dev)
        start('200 OK', head + [('X-AI-Source', 'demo')])
        return (t.encode() for t in ai.demo_reading(topic, n, r, x, gh))

    ok, why = db.ai_allow(v)
    if not ok:
        msg = ('오늘은 펭이가 너무 많은 사주를 봐서 쉬는 중이에요. 내일 다시 찾아와 주세요!' if why == 'site'
               else f'AI 풀이는 하루에 {config.AI_DAILY_LIMIT}번까지 받을 수 있어요. 내일 다시 만나요!')
        return _err(start, '429 Too Many Requests', msg)
    prompt = ai.build_prompt(topic, n, r, x, partner, gh)
    db.log_event('ai', topic, v, '', dev)
    start('200 OK', head + [('X-AI-Source', 'claude')])

    def gen():
        buf, failed, partial = [], False, False
        try:
            for t in ai.stream_reading(prompt):
                if t is ai.INCOMPLETE:
                    partial = True
                    continue
                buf.append(t)
                yield t.encode()
        except Exception:                      # 오류 안내문은 이미 흘려 보냈다
            failed = True
            log.exception('AI 풀이 실패')
        if failed or not buf:
            db.ai_refund(v)
        elif not partial:
            db.cache_put(key, topic, config.AI_MODEL, ''.join(buf))
    return gen()


def api_pv(environ, start):
    try:
        body = _read_json(environ)
    except ValueError:
        body = {}
    v, dev = _client(environ)
    ref = str(body.get('ref') or '')
    m = re.match(r'https?://([^/]+)', ref)
    host = m.group(1) if m else ''
    if host and config.SITE_URL.split('//')[-1].startswith(host):
        host = ''                                 # 사이트 안에서 이동한 것은 유입 경로에서 뺀다
    db.log_event('pv', str(body.get('path') or '')[:100], v, host, dev)
    start('204 No Content', _headers('text/plain'))
    return [b'']


def api_stats(environ, start):
    auth = environ.get('HTTP_AUTHORIZATION', '')
    if not config.ADMIN_TOKEN or auth != f'Bearer {config.ADMIN_TOKEN}':
        return _err(start, '401 Unauthorized', '비밀번호가 틀렸어요.')
    days = 30
    try:
        days = max(1, min(365, int(environ.get('QUERY_STRING', '').split('days=')[-1].split('&')[0])))
    except ValueError:
        pass
    return _json(start, db.stats(days))


API = {'/api/saju': api_saju, '/api/gunghap': api_gunghap, '/api/ai': api_ai, '/api/pv': api_pv}


# ---------- WSGI 진입점 ----------
def app(environ, start):
    path = environ.get('PATH_INFO', '/') or '/'
    method = environ.get('REQUEST_METHOD', 'GET')
    try:
        if path in API:
            if method != 'POST':
                return _err(start, '405 Method Not Allowed', 'POST만 받아요.')
            try:
                return API[path](environ, start)
            except engine.SajuError as e:
                return _err(start, '400 Bad Request', str(e))
            except (ValueError, KeyError, json.JSONDecodeError):
                return _err(start, '400 Bad Request', '입력을 다시 확인해 주세요.')
        if path == '/api/admin/stats':
            return api_stats(environ, start)
        if path == '/healthz':
            start('200 OK', _headers('text/plain'))
            return [b'ok']
        if path == '/site-config.js':
            start('200 OK', _headers('application/javascript; charset=utf-8', cache='no-cache'))
            return [_site_config_js()]
        if path == '/robots.txt':
            start('200 OK', _headers('text/plain; charset=utf-8', cache='public, max-age=3600'))
            return [f'User-agent: *\nAllow: /\nDisallow: /api/\nDisallow: /admin\nSitemap: {config.SITE_URL}/sitemap.xml\n'.encode()]
        if path == '/sitemap.xml':
            start('200 OK', _headers('application/xml; charset=utf-8', cache='public, max-age=3600'))
            return [_sitemap()]
        if path == '/ads.txt':
            if not config.ADSENSE_CLIENT:
                start('404 Not Found', _headers('text/plain'))
                return [b'']
            pub = config.ADSENSE_CLIENT.replace('ca-', '')
            start('200 OK', _headers('text/plain', cache='public, max-age=86400'))
            return [f'google.com, {pub}, DIRECT, f08c47fec0942fa0\n'.encode()]
        p = path.rstrip('/') or '/'
        if p in PAGES:
            name, menu, title, desc = PAGES[p]
            start('200 OK', _headers('text/html; charset=utf-8', cache='no-cache'))
            return [_render_page(p, name, menu, title, desc)]
        # 정적 파일 (web/css, web/js, web/img)
        f = (WEB / path.lstrip('/')).resolve()
        if f.is_file() and WEB in f.parents and f.suffix in ('.css', '.js', '.svg', '.png', '.jpg', '.webp', '.ico', '.webmanifest'):
            ctype = mimetypes.guess_type(f.name)[0] or 'application/octet-stream'
            if f.suffix == '.webmanifest':
                ctype = 'application/manifest+json'
            if ctype.startswith('text/') or ctype.endswith('javascript'):
                ctype += '; charset=utf-8'
            long = 'v=' in environ.get('QUERY_STRING', '')
            start('200 OK', _headers(ctype, cache='public, max-age=31536000, immutable' if long else 'public, max-age=3600'))
            return [f.read_bytes()]
        start('404 Not Found', _headers('text/html; charset=utf-8'))
        return [_render_page(path, '404.html', None, '페이지를 찾을 수 없어요', '요청한 페이지가 없어요.')]
    except Exception:
        log.exception('서버 오류 %s', path)
        return _err(start, '500 Internal Server Error', '잠시 문제가 생겼어요. 다시 시도해 주세요.')


def _housekeeping():
    while True:
        try:
            db.cleanup()
        except Exception:
            log.exception('cleanup')
        time.sleep(6 * 3600)


threading.Thread(target=_housekeeping, daemon=True).start()

if __name__ == '__main__':
    from socketserver import ThreadingMixIn
    from wsgiref.simple_server import WSGIServer, make_server, WSGIRequestHandler

    class ThreadingWSGIServer(ThreadingMixIn, WSGIServer):
        daemon_threads = True

    class QuietHandler(WSGIRequestHandler):
        def log_message(self, fmt, *args):
            pass

    port = int(config.env('PORT', '8000'))
    log.info('펭귄 사주: http://localhost:%d  (AI %s)', port, '켜짐' if ai.enabled() else '체험 모드')
    make_server('0.0.0.0', port, app, server_class=ThreadingWSGIServer, handler_class=QuietHandler).serve_forever()
