"""만세력 계산 결과로 규칙 기반 분석값을 만든다 (용신 참고, 세운, 월운, 일진 점수, 궁합 점수).

여기서 나오는 값은 모두 정해진 명리 규칙으로 계산한 것이다. 화면 문구와 AI 해석은 이 값만 근거로 쓴다.
"""
from __future__ import annotations

import datetime as dt
import hashlib

import engine as E

# ---------- 입력 정리 ----------
# 출생지 경도 (동경, 도). 목록에 없으면 경도 보정 없이 한국 표준시로 계산한다.
CITIES = {
    '서울': 126.98, '부산': 129.08, '대구': 128.60, '인천': 126.70, '광주': 126.85, '대전': 127.38, '울산': 129.31, '세종': 127.29,
    '수원': 127.03, '성남': 127.13, '고양': 126.83, '용인': 127.18, '부천': 126.78, '안산': 126.83, '안양': 126.93, '남양주': 127.22,
    '화성': 126.83, '평택': 127.11, '의정부': 127.04, '파주': 126.78, '김포': 126.72, '시흥': 126.80, '광명': 126.86, '이천': 127.44,
    '춘천': 127.73, '원주': 127.95, '강릉': 128.88, '속초': 128.59, '동해': 129.11, '청주': 127.49, '충주': 127.93, '제천': 128.19,
    '천안': 127.15, '아산': 127.00, '공주': 127.12, '서산': 126.45, '논산': 127.10, '전주': 127.15, '군산': 126.71, '익산': 126.96,
    '정읍': 126.86, '남원': 127.39, '목포': 126.39, '여수': 127.66, '순천': 127.49, '광양': 127.70, '나주': 126.71, '포항': 129.37,
    '경주': 129.22, '구미': 128.34, '안동': 128.73, '김천': 128.11, '영주': 128.62, '창원': 128.68, '마산': 128.57, '김해': 128.89,
    '진주': 128.11, '통영': 128.43, '거제': 128.62, '양산': 129.04, '제주': 126.53, '서귀포': 126.56,
    '평양': 125.75, '개성': 126.55, '함흥': 127.54, '신의주': 124.40,
}


def find_city(text: str | None):
    t = ''.join(str(text or '').split())
    if not t:
        return None
    for name in CITIES:
        if t == name:
            return name
    for name in CITIES:
        if t.startswith(name) or name + '시' in t:
            return name
    for name in CITIES:
        if name in t:
            return name
    return None


def normalize(inp: dict) -> dict:
    """클라이언트가 보낸 입력을 검사하고 정리한다. 잘못되면 SajuError."""
    def num(k, lo, hi):
        try:
            v = int(inp.get(k))
        except (TypeError, ValueError):
            raise E.SajuError('생년월일을 모두 입력해 주세요.')
        if not lo <= v <= hi:
            raise E.SajuError('생년월일을 다시 확인해 주세요.')
        return v
    y, m, d = num('y', 1900, 2049), num('m', 1, 12), num('d', 1, 31)
    cal = inp.get('cal') if inp.get('cal') in ('S', 'L', 'LL') else 'S'
    gender = inp.get('gender') if inp.get('gender') in ('M', 'F') else None
    notime = bool(inp.get('notime'))
    hour = minute = None
    if not notime:
        t = str(inp.get('time') or '')
        try:
            hh, mm = t.split(':')[:2]
            hour, minute = int(hh), int(mm)
        except ValueError:
            raise E.SajuError('태어난 시간을 입력하거나 "시간 모름"을 선택해 주세요.')
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            raise E.SajuError('태어난 시간을 다시 확인해 주세요.')
    name = str(inp.get('name') or '').strip()[:20]
    city = find_city(inp.get('city'))
    return {'name': name, 'gender': gender, 'cal': cal, 'y': y, 'm': m, 'd': d,
            'hour': hour, 'minute': minute, 'city': city, 'yaja': bool(inp.get('yaja'))}


def profile_key(n: dict) -> str:
    """이름을 뺀 출생 정보의 해시. AI 응답 캐시 키에 쓰고, 출생 정보 자체는 저장하지 않는다."""
    raw = f"{n['cal']}|{n['y']}-{n['m']}-{n['d']}|{n['hour']}:{n['minute']}|{n['city']}|{n['gender']}|{n['yaja']}"
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


def compute(n: dict) -> dict:
    if n['cal'] == 'S':
        sy, sm, sd = n['y'], n['m'], n['d']
    else:
        sy, sm, sd = E.lunar_to_solar(n['y'], n['m'], n['d'], n['cal'] == 'LL')
    lng = CITIES.get(n['city']) if n['city'] else None
    r = E.calc(sy, sm, sd, n['hour'], n['minute'], lng=lng, gender=n['gender'], yaja=n['yaja'])
    r['solar'] = {'y': sy, 'm': sm, 'd': sd}
    r['gender'] = n['gender']
    r['lunar'] = E.solar_to_lunar(sy, sm, sd)
    return r


# ---------- 해석용 파생값 ----------
def season_of(b: int) -> int:
    """월지로 본 계절: 0봄 1여름 2가을 3겨울."""
    return [3, 3, 0, 0, 0, 1, 1, 1, 2, 2, 2, 3][b]


def yong_of(r: dict) -> dict:
    """나에게 힘이 되는 기운(용신 참고).
    신약이면 인성(이미 많으면 비겁), 신강이면 식상·재성·관성 중 가장 적은 것, 중화면 가장 적은 오행.
    겨울생에 화가 없거나 여름생에 수가 없으면 조후로 함께 표시한다."""
    me, c, sp = E.stem_el(r['ds']), r['count'], r['strength']
    if sp <= 0.45:
        el = me if c[(me + 4) % 5] >= 3 else (me + 4) % 5
    else:
        cand = [(me + 1) % 5, (me + 2) % 5, (me + 3) % 5] if sp >= 0.55 else [0, 1, 2, 3, 4]
        el = min(cand, key=lambda e: (c[e], cand.index(e)))
    sea = season_of(r['P']['month']['b'])
    johu = 1 if sea == 3 and c[1] == 0 else 4 if sea == 1 and c[4] == 0 else -1
    return {'el': el, 'johu': -1 if johu == el else johu}


def yuk_hap(a, b): return (a + b) % 12 == 1
def chung(a, b): return abs(a - b) == 6
def gan_hap(a, b): return a != b and a % 5 == b % 5
def sam_hap(a, b): return a != b and a % 4 == b % 4


def won_f(x): return (x + 5) % 12 if x % 2 else (x + 7) % 12
def wonjin(a, b): return won_f(a) == b or won_f(b) == a


def rel_of(b: int, my_b: int) -> str:
    return 'hap' if yuk_hap(b, my_b) else 'chung' if chung(b, my_b) else 'won' if wonjin(b, my_b) else 'same' if b == my_b else ''


DAILY_BASE = {'비견': 70, '겁재': 60, '식신': 86, '상관': 66, '편재': 76, '정재': 82, '편관': 60, '정관': 80, '편인': 66, '정인': 82}
REL_D = {'hap': 8, 'chung': -12, 'won': -5, 'same': 3, '': 0}


def fortune_of(r: dict, day: dt.date, yong: int) -> dict:
    p = E.day_pillar_of(day.year, day.month, day.day)
    t1, t2 = E.ten_of(r['ds'], p['s']), E.ten_of(r['ds'], E.BR_MAIN[p['b']])
    rel = rel_of(p['b'], r['P']['day']['b'])
    sc = round(DAILY_BASE[t1] * 0.65 + DAILY_BASE[t2] * 0.35) + REL_D[rel] \
        + (5 if E.stem_el(p['s']) == yong else 0) + (3 if E.BR_EL[p['b']] == yong else 0) + (p['i'] * 7) % 5 - 2
    return {'date': day.isoformat(), 'p': p, 't1': t1, 't2': t2, 'rel': rel, 'score': max(38, min(97, sc))}


def now_kst() -> dt.datetime:
    return dt.datetime.utcnow() + dt.timedelta(hours=9)


def extras(r: dict, today: dt.date | None = None) -> dict:
    """결과 화면에 필요한 파생값을 한꺼번에 만든다."""
    now = now_kst()
    today = today or now.date()
    me, my_b = r['ds'], r['P']['day']['b']
    yong = yong_of(r)
    years = []
    for Y in (now.year, now.year + 1):
        p = E.year_pillar(Y)
        years.append({'year': Y, 'p': p, 't1': E.ten_of(me, p['s']), 't2': E.ten_of(me, E.BR_MAIN[p['b']]),
                      'rel': rel_of(p['b'], my_b),
                      'yong': E.stem_el(p['s']) == yong['el'] or E.BR_EL[p['b']] == yong['el']})
    sy = E.saju_year_of(now)
    starts = E.month_starts_of(sy)
    months = []
    for k, p in enumerate(E.month_pillars_of(sy)):
        a, b = starts[k], starts[k + 1]
        months.append({'k': k, 'p': p, 'ten': E.ten_of(me, p['s']), 'tenB': E.ten_of(me, E.BR_MAIN[p['b']]),
                       'rel': rel_of(p['b'], my_b), 'from': f'{a.month}/{a.day}',
                       'to': f'{(b - dt.timedelta(days=1)).month}/{(b - dt.timedelta(days=1)).day}', 'now': a <= now < b})
    du_now = next((u for u in r['daeun'] if u['year'] <= now.year < u['year'] + 10), None)
    days = [fortune_of(r, today + dt.timedelta(days=i), yong['el']) for i in range(-1, 8)]
    return {'yong': yong, 'season': season_of(r['P']['month']['b']), 'years': years, 'sajuYear': sy,
            'months': months, 'daeunNow': r['daeun'].index(du_now) if du_now else -1, 'days': days,
            'today': today.isoformat()}


# ---------- 궁합 ----------
def gunghap(A: dict, B: dict) -> dict:
    """두 사람의 명식으로 궁합 점수와 근거를 만든다. 60점에서 근거별로 더하고 뺀다.
    연애(끌림)·결혼(생활)·성격(기질) 세 갈래 점수도 함께 낸다."""
    sa, sb = A['P']['day']['s'], B['P']['day']['s']
    ba, bb = A['P']['day']['b'], B['P']['day']['b']
    ya, yb = A['P']['year']['b'], B['P']['year']['b']
    ea, eb = E.stem_el(sa), E.stem_el(sb)
    F = []          # [점수, 갈래(love|marriage|character), 이름, 근거 코드]
    if gan_hap(sa, sb): F.append([14, 'love', '일간 천간합', 'ganhap'])
    if (eb - ea) % 5 == 1 or (ea - eb) % 5 == 1: F.append([8, 'character', '일간 상생', 'saeng'])
    if (eb - ea) % 5 in (2, 3) and not gan_hap(sa, sb): F.append([-6, 'character', '일간 상극', 'geuk'])
    if ea == eb: F.append([4, 'character', '같은 오행의 일간', 'same'])
    if yuk_hap(ba, bb): F.append([12, 'marriage', '일지 육합', 'yukhap'])
    elif sam_hap(ba, bb): F.append([7, 'marriage', '일지 삼합', 'samhap'])
    if chung(ba, bb): F.append([-12, 'marriage', '일지 충', 'chung'])
    if wonjin(ba, bb): F.append([-8, 'marriage', '일지 원진', 'won'])
    if yuk_hap(ya, yb) or sam_hap(ya, yb): F.append([5, 'love', '띠 합', 'ddihap'])
    if chung(ya, yb): F.append([-5, 'love', '띠 충', 'ddichung'])
    if wonjin(ya, yb): F.append([-4, 'love', '띠 원진', 'ddiwon'])
    comp = 0
    fills = []
    for i in range(5):
        if A['count'][i] == 0 and B['count'][i] >= 2: comp += 4; fills.append(['B', i])
        if B['count'][i] == 0 and A['count'][i] >= 2: comp += 4; fills.append(['A', i])
    if comp: F.append([min(comp, 12), 'marriage', '오행 보완', 'fill'])
    # 배우자 별: 남자는 재성, 여자는 관성. 상대 일간이 내 배우자 별이면 끌림이 크다.
    for X, Y, who in ((A, B, 'A'), (B, A, 'B')):
        g = X.get('gender')
        if g in ('M', 'F'):
            t = E.ten_of(X['ds'], Y['ds'])
            if (g == 'M' and t in ('정재', '편재')) or (g == 'F' and t in ('정관', '편관')):
                F.append([5, 'love', '배우자 별 인연', 'star' + who])
    score = max(35, min(97, 60 + sum(f[0] for f in F)))
    part = {}
    for key in ('love', 'marriage', 'character'):
        part[key] = max(30, min(98, 65 + sum(f[0] for f in F if f[1] == key) * 2))
    return {'score': score, 'parts': part, 'factors': F, 'fills': fills,
            'tenAB': E.ten_of(sa, sb), 'tenBA': E.ten_of(sb, sa)}
