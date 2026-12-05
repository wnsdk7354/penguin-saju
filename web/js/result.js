/* 결과 화면 조각들. 서버가 계산한 값(r: 만세력, x: 파생값)만 써서 규칙 풀이를 보여 준다. */
(function () {
  'use strict';
  const { esc, G, talk, peng, j } = PG;
  const tip = s => `<p class="muted">💡 ${s}</p>`;
  const ORDER = ['hour', 'day', 'month', 'year'];
  const LABEL = { hour: '시', day: '일', month: '월', year: '연' };
  const strengthName = s => s <= 0.45 ? '신약' : s >= 0.55 ? '신강' : '중화';
  const elName = i => TX.EL_NAME[i];
  const maxIdx = a => a.reduce((m, v, i) => v > a[m] ? i : m, 0);
  const pct = (a, i) => { const t = a.reduce((s, v) => s + v, 0) || 1; return Math.round(a[i] / t * 100); };
  const box = (key, icon, body, cls) => `<section class="box ${cls || ''}" id="sec-${key}"><h2><span class="ic" aria-hidden="true">${icon}</span>${TX.SEC[key] || key}</h2>${body}</section>`;
  const ul = arr => '<ul>' + arr.map(s => `<li>${esc(s)}</li>`).join('') + '</ul>';
  const ps = arr => arr.map(s => `<p>${esc(s)}</p>`).join('');
  const groupOf = t => ({ 비견: 0, 겁재: 0, 식신: 1, 상관: 1, 편재: 2, 정재: 2, 편관: 3, 정관: 3, 편인: 4, 정인: 4 })[t];

  function ch(p, part) {
    if (!p) return '<div class="ch none">?</div>';
    const i = part === 's' ? p.s : p.b;
    const el = part === 's' ? G.stemEl(i) : G.BR_EL[i];
    const h = part === 's' ? G.STEM_H[i] : G.BR_H[i], k = part === 's' ? G.STEM[i] : G.BR[i];
    return `<div class="ch e${el}" title="${k} · ${G.EL[el]}">${h}<small>${k}</small></div>`;
  }
  function pillars(r) {
    return '<div class="pillars">' + ORDER.map(k => {
      const p = r.P[k], t = r.tens[k] || ['', ''];
      return `<div class="col ${k === 'day' ? 'me' : ''}"><div class="lbl">${LABEL[k]}주${k === 'day' ? ' (나)' : ''}</div>
        <div class="ten">${p ? esc(t[0]) : ''}</div>${ch(p, 's')}${ch(p, 'b')}<div class="ten">${p ? esc(t[1]) : '시간 모름'}</div></div>`;
    }).join('') + '</div>';
  }
  function bars(count) {
    return '<div class="bars">' + count.map((n, i) => `<div class="bar"><span>${elName(i)}</span><div class="tr"><div class="fl" style="width:${Math.max(n ? 6 : 0, pct(count, i))}%;background:var(--el${i})"></div></div><span class="n">${n}개</span></div>`).join('') + '</div>';
  }
  function dateLine(d) {
    const r = d.r, v = d.input, s = r.solar, l = r.lunar;
    const t = r.hasTime ? `${String(v.hour).padStart(2, '0')}:${String(v.minute).padStart(2, '0')}` : '시간 모름';
    const fix = [];
    if (r.hasTime && r.corr) fix.push(`${v.city ? esc(v.city) + ' ' : ''}경도 보정 ${r.corr > 0 ? '+' : ''}${r.corr}분`);
    if (r.dst) fix.push('서머타임 보정');
    if (r.off && r.off !== 540) fix.push('당시 표준시 보정');
    return `양력 ${s.y}.${s.m}.${s.d} · 음력 ${l.y}.${l.m}.${l.d}${l.leap ? '(윤)' : ''} · ${t}${fix.length ? ' · ' + fix.join(', ') : ''}`;
  }

  // ---------- 섹션 ----------
  const S = {};
  S.glance = d => {
    const r = d.r, x = d.x, D = TX.DAY[r.ds], me = G.stemEl(r.ds), st = r.strength;
    const yongEl = x.yong.el, johu = x.yong.johu;
    const lack = r.count.map((n, i) => n === 0 ? elName(i) : null).filter(Boolean);
    return box('glance', '🐧', `
      <p class="muted mt0">${dateLine(d)}</p>
      ${pillars(r)}
      ${talk(TX.TERM.saju, 'peng-glass')}
      <p class="lead">${esc(j(d.input.name || '나', '은', '는'))} <b>${esc(D.name)}</b>, ${esc(D.img)} 같은 사람이에요.</p>
      <p><span class="pill">${G.ANIMAL[r.P.year.b]}띠</span><span class="pill y">${TX.SEASON[x.season].name}에 태어남</span><span class="pill b">${strengthName(st)}</span>${D.key.map(k => `<span class="pill r">${esc(k)}</span>`).join('')}</p>
      <h3>오행 — 다섯 가지 기운</h3>${bars(r.count)}
      <p>${r.count[me] >= 3 ? `나와 같은 ${elName(me)} 기운이 넉넉해요. ` : ''}${lack.length ? `${lack.join(', ')} 기운이 없어서 이 기운을 생활에서 채워 주면 균형이 좋아져요.` : '다섯 기운이 모두 있어 고르게 갖춘 편이에요.'}</p>
      ${tip(TX.TERM.ohaeng)}
      <h3>음양 — 양 ${r.yinYang[0]} : 음 ${r.yinYang[1]}</h3><p>${esc(TX.YY(r.yinYang[0], r.yinYang[1]))}</p>
      <h3>나를 돕는 기운 ${Math.round(st * 100)}% — ${strengthName(st)}</h3>
      <div class="meter" role="img" aria-label="나를 돕는 기운 ${Math.round(st * 100)}%"><i style="left:${Math.round(st * 100)}%">🐧</i></div><div class="scale"><span>신약</span><span>중화</span><span>신강</span></div>
      <p>${st <= 0.45 ? '나를 돕는 기운보다 내가 쓰는 기운이 많은 사주예요. 혼자 다 하려 하기보다 좋은 사람, 좋은 환경의 도움을 받을 때 힘이 커져요.' : st >= 0.55 ? '나를 돕는 기운이 넉넉한 사주예요. 힘이 남는 만큼 밖으로 쓰고 표현하고 성과를 만들 때 운이 살아나요.' : '나를 돕는 기운과 내가 쓰는 기운이 비슷해 균형이 좋은 편이에요. 상황에 맞춰 힘을 조절하는 능력이 있어요.'}</p>
      ${tip(TX.TERM.strength)}
      <h3>도움이 되는 기운 (참고)</h3>
      <p><span class="pill y">${elName(yongEl)}</span>${johu >= 0 ? `<span class="pill y">${elName(johu)} (계절 균형)</span>` : ''} — ${esc(TX.EL_LUCK[yongEl].color)} 색, ${esc(TX.EL_LUCK[yongEl].dir)}, ${esc(TX.EL_LUCK[yongEl].act)}</p>
      ${talk(TX.TERM.yong, 'peng', 'tip')}`);
  };
  S.nature = d => {
    const r = d.r, x = d.x, D = TX.DAY[r.ds];
    return box('nature', '🌱', `
      ${talk(TX.TERM.daymaster, 'peng-glass')}
      ${ps(D.nature)}
      <h3>${TX.SEASON[x.season].name}에 태어난 기질</h3><p>${esc(TX.SEASON[x.season].text)}</p>
      <h3>사회에서 보이는 모습 — 월주 ${esc(r.tens.month[0])}·${esc(r.tens.month[1])}</h3>
      <p>${esc(TX.TEN[r.tens.month[1]].life)}</p>`);
  };
  S.strong = d => {
    const r = d.r, D = TX.DAY[r.ds], g = r.groups, hi = maxIdx(g), zero = g.map((n, i) => n === 0 ? i : -1).filter(i => i >= 0);
    const much = r.count.map((n, i) => n >= 3 ? i : -1).filter(i => i >= 0);
    return box('strong', '⚖️', `
      <div class="two"><div class="good"><h3>강점</h3>${ul(D.good)}</div><div class="care"><h3>약점이 되기 쉬운 점</h3>${ul(D.care)}</div></div>
      <h3>가장 두드러진 힘 — ${TX.GROUP[hi].name} (${esc(TX.GROUP[hi].kw)})</h3><p>${esc(TX.GROUP[hi].many)}</p>
      ${zero.map(i => `<h3>비어 있는 자리 — ${TX.GROUP[i].name}</h3><p>${esc(TX.GROUP[i].none)}</p>`).join('')}
      ${much.map(i => `<p>${esc(TX.EL_MUCH[i])}</p>`).join('')}
      ${talk(TX.TERM.ten)}`);
  };
  S.money = d => {
    const r = d.r, D = TX.DAY[r.ds], g = r.groups;
    const jae = g[2], sik = g[1];
    let flow;
    if (jae === 0) flow = '사주에 재성(돈의 별)이 드러나 있지 않아요. 돈이 없다는 뜻이 아니라, 돈을 직접 좇기보다 실력과 신뢰를 쌓으면 돈이 따라오는 구조예요. 자동 저축처럼 돈 관리를 시스템에 맡기면 좋아요.';
    else if (jae >= 3 && r.strength <= 0.45) flow = '재성(돈의 별)이 많은데 나를 돕는 힘은 약한 편이에요. 돈이 보이는 기회가 많지만 다 잡으려 하면 지치기 쉬워요. 감당할 수 있는 크기의 기회만 골라 오래 가져가는 것이 재물을 지키는 길이에요.';
    else if (jae >= 2) flow = '재성(돈의 별)이 뚜렷해 돈과 결과를 보는 감각이 좋아요. 현실적인 계산이 빠르고 기회를 알아보는 눈이 있어요.';
    else flow = '재성(돈의 별)이 하나 있어 돈에 대한 감각은 있되 욕심에 휘둘리지 않는 편이에요. 꾸준히 모으는 방식이 잘 맞아요.';
    const way = sik >= 2 ? '식상(재능·표현)이 넉넉해서, 내 재능과 손재주·말솜씨로 결과물을 만들어 파는 방식이 가장 잘 맞아요. 재능이 곧 돈의 뿌리예요.'
      : g[3] >= 2 ? '관성(조직·책임)이 뚜렷해서, 조직 안에서 자리와 신뢰를 쌓아 안정적인 수입을 키우는 방식이 잘 맞아요.'
        : g[4] >= 2 ? '인성(배움·자격)이 뚜렷해서, 공부와 자격, 전문성을 쌓아 그 가치를 인정받는 방식이 잘 맞아요.'
          : g[0] >= 3 ? '비겁(자립·경쟁)이 강해서, 내 이름을 걸고 직접 뛰는 방식이 잘 맞아요. 다만 동업과 보증, 친구와의 돈 거래는 조심하세요.'
            : '여러 기운이 고르게 섞여 있어 한 가지 방식보다 본업과 저축을 함께 챙기는 균형형이 잘 맞아요.';
    return box('money', '💰', `
      ${talk('재성은 내가 다스리는 기운으로, 사주에서 돈과 현실 감각을 뜻해요. 식상은 재성을 만들어 내는 재능이에요.', 'peng-glass')}
      <p>${esc(D.money)}</p>
      <h3>재물의 별 — 재성 ${jae}개</h3><p>${esc(flow)}</p>
      <h3>돈 버는 방식</h3><p>${esc(way)}</p>
      <p class="muted">특정 투자나 금융 상품을 권하는 내용이 아니에요. 큰돈이 드는 결정은 전문가와 꼭 상의하세요.</p>`);
  };
  S.career = d => {
    const r = d.r, D = TX.DAY[r.ds], g = r.groups, hi = maxIdx(g);
    const type = [
      '자립형 — 내 판단으로 움직이는 프리랜서, 창업, 개인 브랜드, 영업처럼 스스로 뛰는 일',
      '표현·재능형 — 기획, 콘텐츠, 디자인, 교육, 서비스처럼 만들고 보여 주는 일',
      '사업·관리형 — 사업, 유통, 금융, 관리, 영업처럼 성과가 숫자로 보이는 일',
      '조직형 — 공무원, 공기업, 대기업, 관리직처럼 체계와 책임이 있는 일',
      '전문가형 — 연구, 의료, 법, 상담, 기술 자격처럼 공부가 무기가 되는 일'][hi];
    const biz = g[2] >= 2 && r.strength >= 0.45 ? '재성이 뚜렷하고 버티는 힘도 있어 사업운이 있는 편이에요. 다만 처음에는 작게 시작해 검증하며 키우는 것이 좋아요.'
      : g[2] >= 2 ? '돈을 보는 눈은 있지만 혼자 다 감당하기보다 믿을 만한 파트너와 역할을 나누는 사업이 안전해요.'
        : g[0] >= 3 ? '독립심이 강해 창업 욕구가 생기기 쉬워요. 동업은 계약서로 역할과 몫을 분명히 하세요.'
          : '사업을 크게 벌이기보다 조직이나 전문 분야에서 실력을 쌓고, 그 위에 작은 부업을 더하는 방식이 잘 맞아요.';
    return box('career', '💼', `
      ${talk('직업운은 사주에서 가장 많은 십성 묶음과 일간의 성질로 봐요. 어떤 일을 할 때 힘이 나는지 알려 줘요.', 'peng-glass')}
      <p>${esc(D.work)}</p>
      <h3>잘 맞는 일하는 방식</h3><p>${esc(type)}</p>
      <h3>사업운</h3><p>${esc(biz)}</p>
      <h3>관성(조직·책임) ${g[3]}개</h3><p>${esc(g[3] ? TX.GROUP[3].many : TX.GROUP[3].none)}</p>`);
  };
  S.love = d => {
    const r = d.r, D = TX.DAY[r.ds], spouse = r.tens.day[1], gen = d.input.gender, g = r.groups;
    let star = '';
    if (gen === 'M') star = `남성은 재성을 배우자의 별로 봐요. 사주에 재성이 ${g[2]}개 있어요. ` + (g[2] === 0 ? '배우자 별이 드러나 있지 않아 연애보다 일에 먼저 마음이 가기 쉬워요. 인연은 대운·세운에서 재성이 들어올 때 잘 찾아와요.' : g[2] >= 3 ? '이성에게 관심과 인기가 많은 편이에요. 여러 인연 사이에서 한 사람에게 마음을 모으는 것이 중요해요.' : '배우자 별이 적당히 있어 인연을 알아보는 눈이 있어요.');
    else if (gen === 'F') star = `여성은 관성을 배우자의 별로 봐요. 사주에 관성이 ${g[3]}개 있어요. ` + (g[3] === 0 ? '배우자 별이 드러나 있지 않아 스스로의 삶을 먼저 세우는 편이에요. 인연은 대운·세운에서 관성이 들어올 때 잘 찾아와요.' : g[3] >= 3 ? '이성의 관심을 많이 받는 편이에요. 나를 존중해 주는 한 사람을 고르는 눈이 중요해요.' : '배우자 별이 적당히 있어 안정적인 인연을 만나기 좋아요.');
    else star = '성별을 고르면 배우자의 별(남성은 재성, 여성은 관성)까지 풀어 드려요.';
    return box('love', '💗', `
      ${talk('일지(태어난 날의 아랫글자)는 배우자 자리예요. 이 자리에 어떤 기운이 앉아 있는지로 결혼 생활의 모습을 봐요.', 'peng-glass')}
      <p>${esc(D.love)}</p>
      <h3>배우자 자리 — ${G.BR[r.P.day.b]}(${G.BR_H[r.P.day.b]}) · ${esc(spouse)}</h3>
      <p>배우자 자리에 ${esc(spouse)}(${esc(TX.TEN[spouse].kw)})이 앉아 있어요. ${esc(TX.TEN[spouse].life)} 이런 성향이 결혼 생활과 배우자의 모습에 묻어나기 쉬워요.</p>
      <h3>배우자의 별</h3><p>${esc(star)}</p>`);
  };
  S.people = d => {
    const g = d.r.groups, hi = maxIdx(g), zero = g.findIndex(n => n === 0);
    return box('people', '🤝', `<p>${esc(TX.PEOPLE[hi].many)}</p>${zero >= 0 ? `<p>${esc(TX.PEOPLE[zero].none)}</p>` : ''}
      ${talk('인간관계는 십성 묶음으로 봐요. 비겁은 친구·동료, 식상은 후배·표현, 재성은 실속, 관성은 윗사람·규칙, 인성은 어른·도움이에요.')}`);
  };
  S.health = d => {
    const r = d.r, D = TX.DAY[r.ds], lack = r.count.map((n, i) => n === 0 ? i : -1).filter(i => i >= 0), much = r.count.map((n, i) => n >= 3 ? i : -1).filter(i => i >= 0);
    return box('health', '🍀', `
      ${talk('건강운은 오행이 너무 많거나 없는 곳을 보고 생활 습관을 챙기는 참고용이에요. 진단이 아니니 불편한 곳이 있으면 꼭 병원에 가 보세요!', 'peng', 'tip')}
      <p>${esc(D.health)}</p>
      ${lack.map(i => `<h3>${elName(i)}이 없어요</h3><p>전통적으로 ${esc(TX.EL_HEALTH[i])}와 연결해 보는 기운이에요. 이 부분을 평소에 조금 더 챙겨 주세요.</p>`).join('')}
      ${much.map(i => `<h3>${elName(i)}이 많아요</h3><p>${esc(TX.EL_HEALTH[i])} 쪽을 무리하게 쓰지 않도록 쉬는 습관을 들이면 좋아요.</p>`).join('')}`);
  };
  S.daeun = d => {
    const r = d.r, x = d.x;
    if (!r.daeun.length) return box('daeun', '🗺️', talk('대운은 성별에 따라 흐르는 방향이 달라서, 성별을 골라야 계산할 수 있어요. 위의 "정보 수정"에서 성별을 골라 줘!', 'peng', 'tip'));
    const now = x.daeunNow, cur = r.daeun[now], nxt = r.daeun[now + 1];
    return box('daeun', '🗺️', `
      ${talk(TX.TERM.daeun, 'peng-glass')}
      <p class="muted mt0">${r.startAge}세부터 10년마다 바뀌어요 (${r.forward ? '순행' : '역행'}).</p>
      <div class="flow">${r.daeun.map((u, i) => `<div class="du ${i === now ? 'now' : ''}">${u.age}세~<br><b>${G.STEM_H[u.p.s]}${G.BR_H[u.p.b]}</b>${esc(u.p.ko)}<br>${esc(u.ten[0])}</div>`).join('')}</div>
      ${cur ? `<h3>지금 대운 — ${esc(cur.p.ko)} (${cur.age}세~, ${cur.year}년~)</h3><p>${esc(TX.DU[cur.ten[0]])}</p><p class="muted">아래 글자 ${esc(cur.ten[1])}의 기운도 함께 흘러요: ${esc(TX.TEN[cur.ten[1]].kw)}.</p>` : '<p>아직 첫 대운이 시작되기 전이에요.</p>'}
      ${nxt ? `<h3>다음 대운 — ${esc(nxt.p.ko)} (${nxt.year}년~)</h3><p>${esc(TX.DU[nxt.ten[0]])}</p>` : ''}`);
  };
  S.year = d => {
    const x = d.x, r = d.r;
    return box('year', '🎍', `
      ${talk(TX.TERM.seun, 'peng-glass')}
      ${x.years.map(y => {
        const T = TX.YEAR[y.t1];
        return `<h3>${y.year}년 ${esc(y.p.ko)}(${G.STEM_H[y.p.s]}${G.BR_H[y.p.b]})년 — ${esc(T.sum)}</h3>
          <div class="two"><div class="good"><h3>좋은 점</h3><p>${esc(T.good)}</p></div><div class="care"><h3>조심할 점</h3><p>${esc(T.care)}</p></div></div>
          ${y.rel ? `<p>${esc(TX.REL[y.rel].t.replace('오늘의 지지', '올해의 띠 글자').replace('날이에요', '해예요'))}</p>` : ''}
          ${y.yong ? `<p>올해는 도움이 되는 기운(${elName(x.yong.el)})이 들어와 힘을 받기 좋아요.</p>` : ''}`;
      }).join('')}`);
  };
  S.months = d => {
    const x = d.x;
    return box('months', '📅', `
      <p class="muted mt0">사주의 달은 절기(입춘, 경칩…)로 바뀌어요. ${x.sajuYear}년 입춘부터의 흐름이에요.</p>
      <div class="months">${x.months.map(m => `<div class="mo ${m.now ? 'now' : ''}"><span class="d">${m.from}~${m.to}${m.now ? ' · 지금' : ''}</span><span class="p">${esc(m.p.ko)}</span><span>${esc(TX.MONTH[m.ten])}</span></div>`).join('')}</div>`);
  };
  S.caution = d => {
    const r = d.r, x = d.x, D = TX.DAY[r.ds], g = r.groups, L = TX.EL_LUCK[x.yong.el];
    const items = [D.care[0], D.care[1]];
    if (g[0] >= 3) items.push('비겁이 많아 돈 거래, 동업, 보증에서 손해 보기 쉬워요. 가까운 사이일수록 문서로 남기세요.');
    if (g[1] >= 3) items.push('식상이 많아 말이 앞서기 쉬워요. 윗사람과 계약 관련 대화는 한 번 더 다듬어서 하세요.');
    if (g[3] >= 3) items.push('관성이 많아 책임과 압박을 혼자 지기 쉬워요. 일을 나누고 쉬는 시간을 일정에 넣으세요.');
    if (g[4] >= 3) items.push('인성이 많아 생각이 길어지고 실행이 늦어질 수 있어요. 작은 일부터 바로 시작하는 습관을 들이세요.');
    r.count.forEach((n, i) => { if (n === 0) items.push(TX.EL_LACK[i].split('. ').slice(0, 2).join('. ') + '.'); });
    return box('caution', '🧭', `${ul(items)}
      <h3>펭이가 추천하는 생활 속 행운 습관</h3>
      <p><span class="pill y">색 ${esc(L.color)}</span><span class="pill">숫자 ${esc(L.num)}</span><span class="pill b">방향 ${esc(L.dir)}</span></p>
      <p>음식: ${esc(L.food)} · 활동: ${esc(L.act)}</p>
      ${talk('사주는 정해진 운명표가 아니라 나를 이해하는 지도야. 조심할 점은 겁먹으라는 게 아니라 미리 준비하라는 뜻이야!', 'peng-happy', 'sky')}`);
  };
  S.today = d => {
    const x = d.x, r = d.r, t = x.days[1], T = TX.DAILY[t.t1];
    const dt = new Date(t.date + 'T00:00:00'), wd = '일월화수목금토'[dt.getDay()];
    return box('today', '☀️', `
      <div class="score"><div class="ring" style="--v:${t.score}"><span>${t.score}</span></div>
        <div><b>${dt.getMonth() + 1}월 ${dt.getDate()}일 (${wd}) · ${esc(t.p.ko)}일</b><p class="mt0">${esc(T.sum)}</p></div></div>
      ${t.rel ? `<p>${esc(TX.REL[t.rel].t)}</p>` : ''}
      <h3>💰 재물</h3><p>${esc(T.money)}</p><h3>💗 관계</h3><p>${esc(T.love)}</p><h3>💼 일·공부</h3><p>${esc(T.work)}</p><h3>🍀 건강</h3><p>${esc(T.health)}</p>
      ${talk('<b>오늘의 한마디</b> ' + esc(T.tip), 'peng-happy', 'tip')}
      <h3>이번 주 흐름</h3>
      <div class="week">${x.days.slice(1).map((v, i) => { const dd = new Date(v.date + 'T00:00:00'); return `<div class="d ${i === 0 ? 'on' : ''}"><div class="bt"><i style="height:${Math.round((v.score - 30) / 70 * 100)}%"></i></div><b>${v.score}</b>${dd.getMonth() + 1}/${dd.getDate()} ${'일월화수목금토'[dd.getDay()]}<br>${esc(v.t1)}</div>`; }).join('')}</div>
      ${talk(TX.TERM.iljin)}
      <p class="muted">점수는 오늘의 일진과 내 사주의 관계를 정해진 규칙으로 계산한 참고값이에요. 좋은 날도 조심, 낮은 날도 기회!</p>`);
  };

  // 메뉴별로 보여 줄 섹션과 순서
  const PLAN = {
    today: ['today', 'ai', 'glance', 'year'],
    lifetime: ['glance', 'ai', 'nature', 'strong', 'money', 'career', 'love', 'people', 'health', 'daeun', 'year', 'caution'],
    money: ['glance', 'ai', 'money', 'career', 'daeun', 'year', 'caution'],
    love: ['glance', 'ai', 'love', 'people', 'nature', 'year'],
    marriage: ['glance', 'ai', 'love', 'people', 'daeun', 'year'],
    career: ['glance', 'ai', 'career', 'money', 'strong', 'daeun', 'year'],
    health: ['glance', 'ai', 'health', 'caution'],
    year: ['glance', 'ai', 'year', 'months', 'daeun', 'caution']
  };
  const TOPIC_NAME = { today: '오늘의 운세', lifetime: '평생 사주', money: '재물운', love: '연애운', marriage: '결혼운', career: '직업운', health: '건강운', year: '올해의 운세', gunghap: '궁합' };

  function aiBox(topic) {
    const demo = !PG.SITE.ai;
    return `<section class="box ai" id="aiBox"><h2><span class="ic" aria-hidden="true">✨</span>펭이 AI ${TOPIC_NAME[topic]} 풀이</h2>
      ${talk(demo ? '지금은 체험 모드라 펭이가 짧은 요약만 들려줄 수 있어. 운영자가 AI를 연결하면 길고 자세한 풀이가 나와!' : '위의 계산 결과만 보고, 펭이가 내 사주에 맞춘 이야기를 길게 써 줄게. 1~2분쯤 걸려!', 'peng-glass')}
      <div class="txt" id="aiText"></div>
      <button class="btn sky block" type="button" id="aiGo"><svg viewBox="0 0 120 120" aria-hidden="true"><use href="#peng-happy"/></svg>${demo ? '체험 풀이 보기' : 'AI 풀이 받기 (무료)'}</button>
      <p class="notice">AI 풀이는 계산된 사주 값만 근거로 쓰는 참고용 글이에요. 미래를 확정하지 않으며, 건강·법률·투자 결정은 전문가와 상의하세요.</p></section>`;
  }
  function bindAi(root, body) {
    const go = root.querySelector('#aiGo'), out = root.querySelector('#aiText');
    if (!go) return;
    go.addEventListener('click', () => {
      go.disabled = true; go.lastChild.textContent = '펭이가 쓰는 중…';
      PG.streamAi(body, out, ok => {
        go.disabled = false; go.lastChild.textContent = ok ? '다시 받기' : '다시 시도하기';
        if (ok) go.hidden = true;
      });
    });
  }

  function render(menu, d) {
    const plan = PLAN[menu] || PLAN.lifetime;
    let html = '', n = 0;
    plan.forEach(k => {
      html += k === 'ai' ? aiBox(menu) : S[k](d);
      n++;
      if (n === Math.min(4, plan.length - 1)) html += '<div class="ad" data-slot="result"></div>';
    });
    html += `<section class="box yellow"><h2><span class="ic" aria-hidden="true">🐧</span>다른 운세도 볼래?</h2><p>${
      Object.keys(PLAN).filter(k => k !== menu).map(k => `<a class="pill" href="/fortune/${k}">${TOPIC_NAME[k]}</a>`).join('')}<a class="pill r" href="/gunghap">궁합 보기</a></p></section>`;
    return html;
  }

  window.RESULT = { S, PLAN, render, bindAi, aiBox, pillars, bars, dateLine, TOPIC_NAME, strengthName, groupOf };
})();
