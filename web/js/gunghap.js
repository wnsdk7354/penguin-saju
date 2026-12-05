/* 궁합 페이지 */
(function () {
  'use strict';
  const { $, store, buildForm, api, esc, talk, G, j } = PG;
  const fa = buildForm($('#fa'), { genderHint: '(선택 · 배우자 별 궁합에 써요)' });
  const fb = buildForm($('#fb'), { genderHint: '(선택 · 배우자 별 궁합에 써요)' });
  fa.set(store.get('me'));
  const result = $('#result');

  const bar = (label, v) => `<div><b>${v}</b>${label}</div>`;

  function person(d, who) {
    const r = d.r, D = TX.DAY[r.ds];
    return `<div class="who"><h2>${who} ${esc(d.input.name || '')}</h2>${RESULT.pillars(r)}
      <p><span class="pill">${esc(D.name)}</span><span class="pill y">${G.ANIMAL[r.P.year.b]}띠</span><span class="pill b">${RESULT.strengthName(r.strength)}</span></p>
      <p class="muted">${esc(D.img)} · ${D.key.map(esc).join(', ')}</p></div>`;
  }

  function render(d, va, vb) {
    const gh = d.gh, A = d.a, B = d.b, ra = va.name || '나', rb = vb.name || '상대', na = esc(ra), nb = esc(rb), J = (w, a, b) => esc(j(w, a, b));
    const DA = TX.DAY[A.r.ds], DB = TX.DAY[B.r.ds];
    const good = gh.factors.filter(f => TX.GH[f[3]].good), bad = gh.factors.filter(f => !TX.GH[f[3]].good);
    const fct = f => `<div class="fct"><span class="tag ${TX.GH[f[3]].good ? '' : 'bad'}">${esc(f[2])}</span><span>${esc(TX.GH[f[3]].t)}</span></div>`;
    const fills = gh.fills.map(([to, el]) => `${to === 'A' ? nb : na}에게 없는 ${TX.EL_NAME[el]} 기운을 ${J(to === 'A' ? ra : rb, '이', '가')} 넉넉히 갖고 있어요.`);
    const keep = [];
    gh.factors.forEach(f => { if (TX.GH_KEEP[f[3]]) keep.push(TX.GH_KEEP[f[3]]); });
    keep.push(TX.GH_KEEP.base);
    const tenLine = `${na}에게 ${J(rb, '은', '는')} <b>${esc(gh.tenAB)}</b>(${esc(TX.TEN[gh.tenAB].kw)})의 사람이고, ${nb}에게 ${J(ra, '은', '는')} <b>${esc(gh.tenBA)}</b>(${esc(TX.TEN[gh.tenBA].kw)})의 사람이에요.`;
    return `
      <section class="box gscore">
        <h2 style="justify-content:center"><span class="ic" aria-hidden="true">💞</span>두 사람의 궁합</h2>
        <div class="big">${gh.score}<small style="font-size:20px">점</small></div>
        <p class="lead mt0">${TX.GH_GRADE(gh.score)}</p>
        <div class="parts">${bar('연애 궁합', gh.parts.love)}${bar('결혼 궁합', gh.parts.marriage)}${bar('성격 궁합', gh.parts.character)}</div>
        ${talk(TX.TERM.gunghap, 'peng-glass')}
      </section>
      <div class="ghs">${person(A, '🐧')}${person(B, '💙')}</div>
      <section class="box"><h2><span class="ic" aria-hidden="true">💗</span>연애 궁합</h2>
        <p>${tenLine}</p>
        <div class="two"><div class="good" style="background:var(--sky)"><h3>${na}의 연애 스타일 · ${esc(DA.img)}</h3><p>${esc(DA.love.split('. ').slice(0, 2).join('. ').replace(/\.?$/, '.'))}</p></div>
        <div class="good" style="background:var(--yellow)"><h3>${nb}의 연애 스타일 · ${esc(DB.img)}</h3><p>${esc(DB.love.split('. ').slice(0, 2).join('. ').replace(/\.?$/, '.'))}</p></div></div>
        ${gh.factors.filter(f => f[1] === 'love').map(fct).join('') || '<p class="muted">연애 궁합에서 특별히 강한 합이나 충은 없어요. 서로 알아 가는 시간이 관계의 색을 정해요.</p>'}
      </section>
      <section class="box"><h2><span class="ic" aria-hidden="true">💍</span>결혼 궁합</h2>
        ${talk('결혼 궁합은 두 사람의 일지(배우자 자리)가 어떻게 만나는지, 서로 없는 기운을 채워 주는지를 중심으로 봐요.')}
        ${gh.factors.filter(f => f[1] === 'marriage').map(fct).join('') || '<p>두 사람의 배우자 자리는 서로 크게 당기지도 부딪히지도 않아요. 생활의 규칙을 함께 만들어 가는 만큼 편안해지는 사이예요.</p>'}
        ${fills.length ? `<p>${fills.join(' ')}</p>` : ''}
      </section>
      <section class="box"><h2><span class="ic" aria-hidden="true">🧩</span>성격 궁합</h2>
        ${gh.factors.filter(f => f[1] === 'character').map(fct).join('') || '<p>두 사람의 일간은 서로 직접 돕거나 누르지 않는 사이예요. 각자의 영역을 존중할 때 편안한 관계예요.</p>'}
        <div class="two"><div class="good"><h3>${na}의 강점</h3>${'<ul>' + DA.good.slice(0, 2).map(s => `<li>${esc(s)}</li>`).join('') + '</ul>'}</div>
        <div class="good"><h3>${nb}의 강점</h3>${'<ul>' + DB.good.slice(0, 2).map(s => `<li>${esc(s)}</li>`).join('') + '</ul>'}</div></div>
      </section>
      <div class="ad" data-slot="gunghap"></div>
      <section class="box"><h2><span class="ic" aria-hidden="true">🌈</span>서로에게 주는 좋은 영향</h2>
        ${good.length ? good.map(fct).join('') : '<p>눈에 띄는 합은 적지만, 그만큼 서로에게 기대지 않고 각자 단단한 관계가 될 수 있어요.</p>'}
      </section>
      <section class="box"><h2><span class="ic" aria-hidden="true">⚡</span>갈등이 생길 수 있는 부분</h2>
        ${bad.length ? bad.map(fct).join('') : '<p>사주에서 크게 부딪히는 자리는 보이지 않아요. 그래도 조심할 점은 있어요.</p>'}
        <div class="two"><div class="care"><h3>${J(ra, '이', '가')} 조심할 점</h3><p>${esc(DA.care[0])}</p></div><div class="care"><h3>${J(rb, '이', '가')} 조심할 점</h3><p>${esc(DB.care[0])}</p></div></div>
      </section>
      <section class="box yellow"><h2><span class="ic" aria-hidden="true">🔑</span>오래 함께하는 방법</h2>
        <ul>${keep.map(s => `<li>${esc(s)}</li>`).join('')}</ul>
        ${talk('궁합 점수는 두 사람의 사주 글자를 정해진 규칙으로 비교한 참고값이야. 관계를 정하는 건 점수가 아니라 두 사람의 마음이야!', 'peng-happy', 'sky')}
      </section>
      ${RESULT.aiBox('gunghap')}`;
  }

  $('#form').addEventListener('submit', async ev => {
    ev.preventDefault();
    const okA = fa.check(), okB = fb.check();
    if (!okA || !okB) return;
    const va = fa.get(), vb = fb.get();
    if ($('#remember').checked) store.set('me', va);
    result.innerHTML = `<div class="loading">${PG.peng('peng-glass', 'bob')}<p>펭이가 두 사람의 사주를 나란히 놓고 보는 중…</p></div>`;
    try {
      const d = await api('/api/gunghap', { a: va, b: vb });
      result.innerHTML = render(d, va, vb);
      RESULT.bindAi(result, { topic: 'gunghap', input: va, partner: vb });
      PG.fillAds();
      result.scrollIntoView({ behavior: 'smooth', block: 'start' });
    } catch (e) {
      result.innerHTML = `<div class="box">${talk(esc(e.message), 'peng', 'tip')}</div>`;
    }
  });
})();
