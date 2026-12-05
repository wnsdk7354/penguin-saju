"""AI 해석 엔진: 만세력 엔진이 계산한 값만 Claude에게 넘겨 풀이를 받는다.

- 계산은 engine.py / analysis.py 가 하고, 이 모듈은 그 결과를 글로 옮겨 달라고 부탁할 뿐이다.
- 프롬프트는 계산 결과를 '확정된 사실'로 주고, 다시 계산하거나 없는 정보를 만들지 말라고 지시한다.
- ANTHROPIC_API_KEY 가 없으면 '체험 모드'로 규칙 기반 풀이를 흘려 보낸다 (사이트는 그대로 동작).
"""
from __future__ import annotations

import logging
import time
from typing import Iterator

import config
import engine as E

log = logging.getLogger('penguin.ai')

TOPICS = {
    'lifetime': ('평생 사주', '타고난 성격과 기질, 강점과 약점, 재물·직업·연애·결혼·인간관계·건강, 대운의 큰 흐름, 인생에서 주의할 점까지 평생 사주를 종합해서 풀어 주세요. 1800~2500자.'),
    'today': ('오늘의 운세', '오늘 날짜의 일진이 이 사람의 사주와 어떤 관계인지 바탕으로 오늘 하루의 운세를 풀어 주세요. 총운, 일·공부, 재물, 관계, 건강, 오늘의 한마디 순서로 700~1000자.'),
    'money': ('재물운', '재물운과 돈을 버는 방식, 돈이 새는 패턴, 저축·투자 성향, 재물운이 좋아지는 시기(대운·세운 근거)를 풀어 주세요. 1000~1500자. 특정 투자 상품을 권하지 마세요.'),
    'love': ('연애운', '연애 스타일, 끌리는 사람과 잘 맞는 사람, 연애에서 반복되기 쉬운 패턴, 인연이 들어오기 좋은 시기를 풀어 주세요. 1000~1500자.'),
    'marriage': ('결혼운', '배우자 자리(일지)와 배우자 별, 결혼 생활의 모습, 결혼에 좋은 시기, 오래 행복하기 위한 조언을 풀어 주세요. 1000~1500자.'),
    'career': ('직업운', '직업 적성, 잘 맞는 일하는 방식(조직형·전문가형·사업형), 사업운, 이직·창업을 고민할 때 볼 시기를 풀어 주세요. 1000~1500자.'),
    'health': ('건강운', '오행 분포로 본 체질 경향과 생활 습관 조언을 풀어 주세요. 진단처럼 말하지 말고 생활 관리와 검진 권유 중심으로 800~1200자.'),
    'year': ('올해의 운세', '올해와 내년의 세운, 지금 대운, 남은 달의 월운을 근거로 올해의 흐름을 일·재물·관계·건강으로 나눠 풀어 주세요. 1200~1800자.'),
    'gunghap': ('궁합', '두 사람의 연애 궁합, 결혼 궁합, 성격 궁합, 서로에게 좋은 영향을 주는 부분, 갈등이 생길 수 있는 부분, 관계를 오래 유지하는 방법을 풀어 주세요. 1500~2200자.'),
}

# 시스템 프롬프트는 바뀌지 않게 둔다 (프롬프트 캐시가 앞부분부터 맞아야 재사용된다). 날짜 같은 값은 넣지 않는다.
SYSTEM = """당신은 '펭귄 사주' 웹사이트의 사주 상담가 펭이입니다. 사주를 보는 다정한 펭귄 캐릭터지만, 풀이는 명리학을 오래 공부한 전문가처럼 깊이 있게 합니다.

[가장 중요한 원칙]
1. 사용자 메시지의 [계산 결과]는 검증된 만세력 프로그램이 계산한 확정값입니다. 절대 다시 계산하거나 고치지 말고, 여기에 없는 글자·대운·신살·격국·용신을 새로 만들어 내지 마세요. 계산 결과에 없는 내용이 필요하면 '이 정보만으로는 말하기 어렵다'고 하세요.
2. 모든 해석에는 근거가 되는 글자를 함께 짚으세요. 예: "월지 정관이 있어서", "올해 세운 편재가 들어와서", "일지와 오늘 일진이 충이라".
3. 미래를 단정하지 마세요. "반드시", "무조건", "~하게 된다" 대신 "~하기 쉬워요", "~할 가능성이 커요", "~하면 좋아요"처럼 경향과 조언으로 말하세요. 사주는 자기 이해와 참고를 위한 것이라는 태도를 지키세요.
4. 불안을 키우는 말(죽음, 큰 사고, 이혼 확정, 파산 등)을 하지 마세요. 어려운 흐름은 대비하는 방법과 함께 부드럽게 말하세요.
5. 건강은 체질 경향과 생활 습관 조언까지만 말하고 진단하지 마세요. 증상이 있으면 병원 진료를 권하세요. 돈은 특정 종목·상품을 권하지 말고, 법률 문제는 전문가 상담을 권하세요.
6. 어려운 명리학 용어는 처음 나올 때 쉬운 말로 풀어 주세요. 예: "편재(크게 움직이는 돈과 사업 감각을 뜻하는 기운)".

[말투와 형식]
- 한국어로, 다정하고 귀여운 펭귄의 존댓말을 씁니다. 가끔 "펭이가 보기엔" 같은 표현을 써도 좋지만 과하지 않게 합니다.
- 소제목은 【한눈에 보기】처럼 대괄호로 쓰고, 소제목 아래는 짧은 문단 2~4개로 씁니다.
- 마크다운 기호(별표, 샵, 표, 글머리 하이픈)는 쓰지 않습니다. 이모지는 쓰지 않습니다.
- 마지막 소제목은 【펭이의 조언】으로, 오늘부터 실천할 수 있는 조언 두세 가지를 줍니다.
- 요청받은 분량을 지키세요."""

GROUP_DESC = {'비겁': '나와 같은 기운: 자립·경쟁', '식상': '내가 만들어 내는 기운: 재능·표현', '재성': '내가 다스리는 기운: 재물·현실',
              '관성': '나를 다스리는 기운: 직장·책임·명예', '인성': '나를 돕는 기운: 배움·도움·문서'}
REL_KO = {'hap': '합(合)', 'chung': '충(沖)', 'won': '원진', 'same': '같은 글자', '': '특별한 관계 없음'}


def _el(i):
    return f'{E.EL[i]}({E.EL_H[i]})'


def describe(n: dict, r: dict, x: dict, label: str = '본인') -> str:
    """계산 결과를 AI가 읽을 사실 목록으로 옮긴다."""
    P, T = r['P'], r['tens']
    sol, lun = r['solar'], r['lunar']
    lines = [f'[{label}]',
             f"이름: {n['name'] or '(없음)'} / 성별: {'남' if n['gender'] == 'M' else '여' if n['gender'] == 'F' else '입력 안 함'}",
             f"양력 {sol['y']}-{sol['m']:02d}-{sol['d']:02d}" + (f" (음력 {'윤' if lun and lun['leap'] else ''}{lun['m']}월 {lun['d']}일)" if lun else '')
             + (f" / 태어난 시각 {n['hour']:02d}:{n['minute']:02d}" if r['hasTime'] else ' / 태어난 시간 모름(시주 없음)')
             + (f" / 출생지 {n['city']} (경도 보정 {r['corr']}분)" if n['city'] and r['hasTime'] else '')]
    for key, nm in (('year', '연주'), ('month', '월주'), ('day', '일주'), ('hour', '시주')):
        p = P[key]
        if not p:
            lines.append(f'{nm}: 모름')
            continue
        t = T[key]
        lines.append(f"{nm}: {p['h']}({p['ko']}) - 천간 {E.STEM_H[p['s']]} {_el(E.stem_el(p['s']))} {t[0]}, "
                     f"지지 {E.BR_H[p['b']]} {_el(E.BR_EL[p['b']])} {t[1]}")
    me = P['day']['s']
    sp = round(r['strength'] * 100)
    lines += [
        f"일간(나 자신): {E.STEM_H[me]}{_el(E.stem_el(me))}",
        '오행 개수(천간·지지 합계): ' + ', '.join(f'{_el(i)} {c}' for i, c in enumerate(r['count'])),
        f"음양: 양 {r['yinYang'][0]}, 음 {r['yinYang'][1]}",
        '십성 묶음 개수: ' + ', '.join(f"{E.GROUP_NAMES[i]}({GROUP_DESC[E.GROUP_NAMES[i]]}) {c}" for i, c in enumerate(r['groups'])),
        f"일간의 힘: 비겁·인성 비중 {sp}% → {'신강' if sp >= 55 else '신약' if sp <= 45 else '중화에 가까움'}",
        f"태어난 계절: {['봄', '여름', '가을', '겨울'][x['season']]} (월지 {E.BR_H[P['month']['b']]})",
        f"도움이 되는 기운(용신 참고, 프로그램 규칙으로 선정): {_el(x['yong']['el'])}"
        + (f", 조후로 {_el(x['yong']['johu'])}도 반가움" if x['yong']['johu'] >= 0 else ''),
    ]
    if r['daeun']:
        lines.append(f"대운: {'순행' if r['forward'] else '역행'}, {r['startAge']}세부터 10년 단위. "
                     + ', '.join(f"{u['age']}세({u['year']}년) {u['p']['h']}({u['ten'][0]}/{u['ten'][1]})" for u in r['daeun']))
        if x['daeunNow'] >= 0:
            u = r['daeun'][x['daeunNow']]
            lines.append(f"지금 대운: {u['age']}~{u['age'] + 9}세 {u['p']['h']}, 앞 5년 {u['ten'][0]}, 뒤 5년 {u['ten'][1]}, "
                         f"일지와 관계: {REL_KO[_rel(u['p']['b'], P['day']['b'])]}")
    else:
        lines.append('대운: 성별을 입력하지 않아 대운 방향을 정할 수 없음 (대운 풀이는 하지 말 것)')
    for yv in x['years']:
        lines.append(f"{yv['year']}년 세운: {yv['p']['h']}({yv['t1']}/{yv['t2']}), 일지와 {REL_KO[yv['rel']]}"
                     + (', 도움 기운이 들어오는 해' if yv['yong'] else ''))
    lines.append(f"{x['sajuYear']}년 월운(절기 기준): " + ', '.join(
        f"{m['from']}~{m['to']} {m['p']['h']}({m['ten']}){'·일지 ' + REL_KO[m['rel']] if m['rel'] in ('hap', 'chung') else ''}{'·지금' if m['now'] else ''}"
        for m in x['months']))
    return '\n'.join(lines)


def _rel(a, b):
    import analysis
    return analysis.rel_of(a, b)


def build_prompt(topic: str, n: dict, r: dict, x: dict, partner=None, gh=None) -> str:
    title, ask = TOPICS[topic]
    parts = ['[계산 결과]', describe(n, r, x, '본인')]
    if topic == 'today':
        d = next(f for f in x['days'] if f['date'] == x['today'])
        parts.append(f"오늘 날짜: {x['today']} / 오늘 일진: {d['p']['h']}({d['p']['ko']}) - 천간 {d['t1']}, 지지 {d['t2']}, "
                     f"내 일지와 {REL_KO[d['rel']]} / 프로그램이 매긴 오늘 점수: {d['score']}점")
    if partner:
        pn, pr, px = partner
        parts.append(describe(pn, pr, px, '상대'))
        parts.append(f"[궁합 계산] 총점 {gh['score']}점 / 연애 {gh['parts']['love']}, 결혼 {gh['parts']['marriage']}, 성격 {gh['parts']['character']} / "
                     f"근거: {', '.join(f'{f[2]}({f[0]:+d})' for f in gh['factors']) or '특별한 합·충 없음'} / "
                     f"본인 일간에서 본 상대 일간: {gh['tenAB']}, 상대 일간에서 본 본인 일간: {gh['tenBA']}")
    parts.append(f'[요청]\n주제: {title}\n{ask}')
    return '\n\n'.join(parts)


# ---------- Claude 호출 ----------
_client = None
FALLBACK_MODELS = {'claude-opus-5-5', 'claude-sonnet-5-5', 'claude-fable-5-2', 'claude-fable-5-1', 'claude-opus-5'}


# 거절되거나 끊긴 답이라 저장(캐시)하면 안 된다는 표시. 화면에는 보내지 않는다.
INCOMPLETE = object()


def enabled() -> bool:
    return bool(config.ANTHROPIC_API_KEY)


def _get_client():
    global _client
    if _client is None:
        import anthropic  # 키가 있을 때만 필요한 패키지
        _client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY, timeout=180.0, max_retries=2)
    return _client


def stream_reading(prompt: str) -> Iterator[str]:
    """Claude의 답을 조각조각 흘려 보낸다. 실패하면 사용자에게 보여 줄 안내문을 흘린다."""
    import anthropic
    kwargs = dict(model=config.AI_MODEL, max_tokens=16000, system=SYSTEM,
                  cache_control={'type': 'ephemeral'},
                  output_config={'effort': config.AI_EFFORT},
                  messages=[{'role': 'user', 'content': prompt}])
    if config.AI_MODEL in FALLBACK_MODELS:
        # 안전 분류기가 거절하면 서버에서 다른 모델로 이어서 답하게 한다
        kwargs.update(betas=['server-side-fallback-2026-07-01'], fallbacks='default')
    t0 = time.time()
    try:
        with _get_client().beta.messages.stream(**kwargs) as stream:
            for text in stream.text_stream:
                yield text
            final = stream.get_final_message()
        if final.stop_reason == 'refusal':
            yield '\n\n(이 질문은 펭이가 답하기 어려워요. 다른 주제로 다시 물어봐 주세요.)'
            yield INCOMPLETE
        elif final.stop_reason == 'max_tokens':
            yield '\n\n(풀이가 길어서 여기서 끊겼어요.)'
            yield INCOMPLETE
        u = final.usage
        log.info('ai ok model=%s in=%s out=%s cache_read=%s %.1fs', final.model, u.input_tokens, u.output_tokens,
                 getattr(u, 'cache_read_input_tokens', 0), time.time() - t0)
    except anthropic.RateLimitError:
        yield '\n\n지금 펭이를 찾는 사람이 너무 많아요. 잠시 뒤에 다시 눌러 주세요.'
        raise
    except anthropic.AuthenticationError:
        log.error('Anthropic API 키가 올바르지 않습니다 (ANTHROPIC_API_KEY 확인).')
        yield '\n\nAI 연결 설정에 문제가 있어요. 운영자에게 알려 주세요.'
        raise
    except anthropic.APIStatusError as e:
        log.error('Anthropic API 오류 %s: %s', e.status_code, e.message)
        yield '\n\nAI 풀이를 가져오지 못했어요. 잠시 뒤에 다시 시도해 주세요.'
        raise
    except anthropic.APIConnectionError:
        log.error('Anthropic API 연결 실패')
        yield '\n\nAI 서버에 연결하지 못했어요. 잠시 뒤에 다시 시도해 주세요.'
        raise


# ---------- 체험 모드 (API 키 없음) ----------
def demo_reading(topic: str, n: dict, r: dict, x: dict, gh=None) -> Iterator[str]:
    """API 키가 없을 때 보여 줄 규칙 기반 요약. 실제 서비스에서는 키를 넣어 Claude 풀이로 바뀐다."""
    me = r['P']['day']['s']
    sp = round(r['strength'] * 100)
    lack = [E.EL[i] for i, c in enumerate(r['count']) if c == 0]
    title = TOPICS[topic][0]
    text = (f"【체험 모드 안내】\n지금은 AI 연결 키가 설정되지 않아, 펭이가 계산 결과로 짧은 요약만 들려줘요. "
            f"운영자가 ANTHROPIC_API_KEY를 설정하면 이 자리에 Claude가 쓴 {title} 풀이가 나와요.\n\n"
            f"【한눈에 보기】\n일간은 {E.STEM[me]}{E.EL[E.stem_el(me)]}({E.STEM_H[me]}{E.EL_H[E.stem_el(me)]})이고, 나를 돕는 기운이 {sp}%라 "
            f"{'신강한' if sp >= 55 else '신약한' if sp <= 45 else '균형 잡힌'} 사주예요. "
            + (f"{', '.join(lack)} 기운이 비어 있어서 " if lack else '다섯 기운이 모두 있어서 ')
            + f"{_el(x['yong']['el'])} 기운을 가까이하면 좋아요.\n\n")
    if gh:
        text += f"【궁합 점수】\n총점 {gh['score']}점, 연애 {gh['parts']['love']}점, 결혼 {gh['parts']['marriage']}점, 성격 {gh['parts']['character']}점이에요.\n\n"
    if topic == 'today':
        d = next(f for f in x['days'] if f['date'] == x['today'])
        text += f"【오늘의 일진】\n오늘은 {d['p']['h']}일, 나에게 {d['t1']}의 기운이 들어오는 날이고 점수는 {d['score']}점이에요.\n\n"
    text += '【펭이의 조언】\n위의 규칙 풀이 카드들을 먼저 읽어 보고, 마음에 걸리는 부분은 작은 실천 하나로 바꿔 보세요.'
    for i in range(0, len(text), 24):
        yield text[i:i + 24]
        time.sleep(0.02)
