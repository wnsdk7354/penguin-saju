"""만세력 계산 엔진 (사주팔자 산출).

이 모듈은 계산만 한다. 해석 문구나 AI 호출은 다른 모듈의 몫이다.
- 연주·월주: 절입(節入) 시각 기준. 입춘에 해가 바뀐다.
- 일주·시주: 출생지 평균태양시 (동경 135도 기준 경도 보정).
- 한국 표준시 변천(UTC+8:30 시기)과 서머타임을 반영한다.
- 음력: 한국천문연구원 기준 음력표 (1900~2049).
자료(data/manse.json)는 tools/gen_data.py로 만든 절입 시각표와 음력표다.
lunar_python과 1,600개 이상의 경우를 비교해 검증했다 (tests/test_engine.py).
"""
from __future__ import annotations

import bisect
import datetime as dt
import json
import pathlib
from functools import lru_cache

_D = json.loads((pathlib.Path(__file__).parent / 'data' / 'manse.json').read_text(encoding='utf-8'))
JIE: list[int] = _D['jie']          # 절입 시각 (UTC 기준 epoch 분)
JIE_FIRST: int = _D['jieFirst']     # JIE[0]의 절기 번호 (0=입춘 … 11=소한)
LUNAR: list[list[int]] = _D['lunar']

STEM = '갑을병정무기경신임계'
STEM_H = '甲乙丙丁戊己庚辛壬癸'
BR = '자축인묘진사오미신유술해'
BR_H = '子丑寅卯辰巳午未申酉戌亥'
EL = ['목', '화', '토', '금', '수']
EL_H = ['木', '火', '土', '金', '水']
BR_EL = [4, 2, 0, 0, 2, 1, 1, 2, 3, 3, 2, 4]
BR_MAIN = [9, 5, 0, 1, 4, 2, 3, 5, 6, 7, 4, 8]   # 지장간 정기
TEN = [['비견', '겁재'], ['식신', '상관'], ['편재', '정재'], ['편관', '정관'], ['편인', '정인']]
GROUP_NAMES = ['비겁', '식상', '재성', '관성', '인성']

MIN = 60
EPOCH = dt.datetime(1970, 1, 1)
DST = [(19480601, 19480913), (19490403, 19490911), (19500401, 19500910), (19510506, 19510909),
       (19550505, 19550909), (19560520, 19560930), (19570505, 19570922), (19580504, 19580921),
       (19590503, 19590920), (19600501, 19600918), (19870510, 19871011), (19880508, 19881009)]


class SajuError(ValueError):
    """입력이 계산할 수 없는 값일 때 (사용자에게 그대로 보여 줄 한국어 메시지)."""


def stem_el(s: int) -> int:
    return s // 2


def ten_of(me: int, s: int) -> str:
    return TEN[(stem_el(s) - stem_el(me) + 5) % 5][0 if me % 2 == s % 2 else 1]


def ten_group(name: str) -> int:
    return next(i for i, p in enumerate(TEN) if name in p)


def pillar(i: int) -> dict:
    i %= 60
    return {'i': i, 's': i % 10, 'b': i % 12, 'ko': STEM[i % 10] + BR[i % 12], 'h': STEM_H[i % 10] + BR_H[i % 12]}


def idx60(s: int, b: int) -> int:
    for k in range(60):
        if k % 10 == s and k % 12 == b:
            return k
    raise ValueError('bad pillar')


def year_pillar(year: int) -> dict:
    return pillar((year - 4) % 60)


def _day_number(y: int, m: int, d: int) -> int:
    return (dt.date(y, m, d) - dt.date(1970, 1, 1)).days


def day_pillar_of(y: int, m: int, d: int) -> dict:
    """그날의 일진 (한국 날짜 기준). 2000-01-01 = 무오(54)."""
    return pillar(_day_number(y, m, d) - 10957 + 54)


def _base_offset(y: int, m: int, d: int) -> int:
    k = y * 10000 + m * 100 + d
    if k < 19120101 or 19540321 <= k < 19610810:
        return 510
    return 540


def _is_dst(y: int, m: int, d: int) -> bool:
    k = y * 10000 + m * 100 + d
    return any(a <= k < b for a, b in DST)


# ---------- 음력 ----------
@lru_cache(maxsize=None)
def _months_of(year: int):
    row = next((r for r in LUNAR if r[0] == year), None)
    if not row:
        return None
    _, start, leap_m, bits, n = row
    out, mm, day = [], 0, start
    for i in range(n):
        leap = leap_m > 0 and i == leap_m      # 윤달은 같은 이름의 달 바로 뒤
        if not leap:
            mm += 1
        length = 30 if (bits >> (n - 1 - i)) & 1 else 29
        out.append({'m': leap_m if leap else mm, 'leap': leap, 'len': length, 'start': day})
        day += length
    return out


def lunar_to_solar(y: int, m: int, d: int, leap: bool = False) -> tuple[int, int, int]:
    months = _months_of(y)
    if not months:
        raise SajuError('음력은 1900~2049년만 계산할 수 있어요.')
    mo = next((x for x in months if x['m'] == m and x['leap'] == bool(leap)), None)
    if not mo:
        raise SajuError(f'음력 {y}년에는 윤{m}월이 없어요.' if leap else '날짜를 다시 확인해 주세요.')
    if not 1 <= d <= mo['len']:
        raise SajuError(f"음력 {y}년 {'윤' if leap else ''}{m}월은 {mo['len']}일까지예요.")
    t = dt.date(1970, 1, 1) + dt.timedelta(days=mo['start'] + d - 1)
    return t.year, t.month, t.day


def solar_to_lunar(y: int, m: int, d: int):
    dn = _day_number(y, m, d)
    for row in LUNAR:
        for mo in _months_of(row[0]):
            if mo['start'] <= dn < mo['start'] + mo['len']:
                return {'y': row[0], 'm': mo['m'], 'd': dn - mo['start'] + 1, 'leap': mo['leap']}
    return None


def leap_month_of(y: int) -> int:
    row = next((r for r in LUNAR if r[0] == y), None)
    return row[2] if row else 0


# ---------- 절기 ----------
def _jie_at(tm: int) -> tuple[int, int]:
    if tm < JIE[0] or tm >= JIE[-1]:
        raise SajuError('1900~2050년 사이 날짜만 계산할 수 있어요.')
    k = bisect.bisect_right(JIE, tm) - 1
    return k, (JIE_FIRST + k) % 12       # idx 0=입춘 … 10=대설, 11=소한


def _kst(minutes: int) -> dt.datetime:
    """절입 시각(UTC 분)을 한국 시간(naive datetime)으로."""
    return EPOCH + dt.timedelta(minutes=minutes + 540)


def month_starts_of(year: int) -> list[dt.datetime] | None:
    """그 해 12달이 시작하는 절입 시각(한국 시간) 13개: 입춘 … 소한, 다음 해 입춘."""
    for k in range(len(JIE)):
        if (JIE_FIRST + k) % 12 == 0 and _kst(JIE[k]).year == year:
            return [_kst(x) for x in JIE[k:k + 13]]
    return None


def month_pillars_of(year: int) -> list[dict]:
    """한 해의 월주 12개: 0=인월(양력 2월 초) … 11=축월(다음 해 1월 초)."""
    ys = year_pillar(year)['s']
    return [pillar(idx60(((ys % 5) * 2 + 2 + k) % 10, (2 + k) % 12)) for k in range(12)]


def saju_year_of(now_kst: dt.datetime) -> int:
    """입춘 기준 사주 연도."""
    starts = month_starts_of(now_kst.year)
    return now_kst.year - 1 if starts and now_kst < starts[0] else now_kst.year


# ---------- 사주 계산 ----------
def calc(y: int, m: int, d: int, hour: int | None = None, minute: int | None = None,
         lng: float | None = None, gender: str | None = None, yaja: bool = False) -> dict:
    """양력 생년월일시로 사주팔자를 계산한다.

    hour=None 이면 시주를 빼고 여섯 글자만 계산한다.
    gender('M'|'F')가 없으면 대운 방향을 정할 수 없어 대운을 비운다.
    """
    try:
        dt.date(y, m, d)
    except ValueError:
        raise SajuError('없는 날짜예요. 생년월일을 확인해 주세요.')
    has_time = hour is not None
    if has_time and not (0 <= hour <= 23 and 0 <= (minute or 0) <= 59):
        raise SajuError('태어난 시간을 확인해 주세요.')
    dst = has_time and _is_dst(y, m, d)
    off = _base_offset(y, m, d) + (60 if dst else 0)
    local_wall = dt.datetime(y, m, d, hour if has_time else 12, (minute or 0) if has_time else 0)
    utc_min = int((local_wall - EPOCH).total_seconds() // MIN) - off

    # 연주·월주: 절입 시각 기준
    k, idx = _jie_at(utc_min)
    jy = _kst(JIE[k]).year
    sy = jy - 1 if idx == 11 else jy
    yp = year_pillar(sy)
    mb = (2 + idx) % 12
    ms = ((yp['s'] % 5) * 2 + 2 + idx) % 10

    # 일주·시주: 출생지 평균태양시
    corr = 0 if lng is None else round((lng - 135) * 4)
    local = EPOCH + dt.timedelta(minutes=utc_min + 540 + corr)
    day_num = (local.date() - dt.date(1970, 1, 1)).days
    late = has_time and local.hour >= 23
    if late and not yaja:
        day_num += 1                      # 통자시: 23시부터 다음 날
    di = (day_num - 10957 + 54) % 60
    ds = di % 10
    hour_p = None
    if has_time:
        hb = ((local.hour * 60 + local.minute + 60) // 120) % 12
        base = (ds + 1) % 10 if (late and yaja) else ds
        hour_p = pillar(idx60(((base % 5) * 2 + hb) % 10, hb))
    P = {'hour': hour_p, 'day': pillar(di), 'month': pillar(idx60(ms, mb)), 'year': yp}
    pil = [p for p in (P['hour'], P['day'], P['month'], P['year']) if p]

    count = [0] * 5
    yin_yang = [0, 0]   # [양, 음]
    for p in pil:
        count[stem_el(p['s'])] += 1
        count[BR_EL[p['b']]] += 1
        yin_yang[p['s'] % 2] += 1
        yin_yang[p['b'] % 2] += 1
    tens, groups = {}, [0] * 5
    for key in ('hour', 'day', 'month', 'year'):
        p = P[key]
        if not p:
            continue
        tens[key] = ['일간' if key == 'day' else ten_of(ds, p['s']), ten_of(ds, BR_MAIN[p['b']])]
        for n in tens[key]:
            if n != '일간':
                groups[ten_group(n)] += 1

    # 신강·신약 간이 판정: 비겁·인성 비중 (월지 가중 2)
    me = stem_el(ds)
    score = total = 0
    for p in pil:
        for e, w in ([] if p is P['day'] else [(stem_el(p['s']), 1)]) + [(BR_EL[p['b']], 2 if p is P['month'] else 1)]:
            total += w
            if e == me or e == (me + 4) % 5:
                score += w

    # 대운: 양남음녀 순행, 음남양녀 역행. 3일 = 1년
    daeun, forward, start_age = [], None, None
    if gender in ('M', 'F'):
        forward = (yp['s'] % 2 == 0) == (gender == 'M')
        target = JIE[k + 1] if forward else JIE[k]
        start_age = max(1, round(abs(target - utc_min) / 1440 / 3))
        for n in range(1, 11):
            p = pillar(P['month']['i'] + (n if forward else -n))
            age = start_age + (n - 1) * 10
            daeun.append({'age': age, 'year': y + age, 'p': p,
                          'ten': [ten_of(ds, p['s']), ten_of(ds, BR_MAIN[p['b']])]})
    return {'P': P, 'tens': tens, 'count': count, 'yinYang': yin_yang, 'groups': groups,
            'strength': score / total, 'daeun': daeun, 'forward': forward, 'startAge': start_age,
            'dst': dst, 'corr': corr, 'off': off, 'hasTime': has_time, 'ds': ds}
