/* 사주 동물 유형 테스트 + 친구 궁합 링크
   공유 링크에는 동물 유형 번호(0~9)만 담는다. 생년월일·이름은 주소에 넣지 않는다. */
(function () {
  'use strict';
  const { $, store, buildForm, api, esc, talk, toast, j } = PG;
  const { ANIMALS, PLANTS, REL, rel, score, matches } = TYPES;
  const form = buildForm($('#f'), { genderHint: '(선택)' });
  form.set(store.get('me'));
  const result = $('#result');

  // 친구가 보낸 링크: /type?with=3
  const w = new URLSearchParams(location.search).get('with');
  const friend = /^\d$/.test(w || '') ? +w : null;
  if (friend !== null) {
    const F = ANIMALS[friend];
    $('#invite').innerHTML = `<div class="box yellow invite">${talk(`친구는 <b>${F.e} ${esc(F.a)}</b> 유형이래! 너는 무슨 동물일까?<br>생일을 넣으면 <b>둘의 궁합</b>도 바로 알려 줄게.`, 'peng-happy')}</div>`;
  }

  const list = arr => '<ul>' + arr.map(s => `<li>${esc(s)}</li>`).join('') + '</ul>';
  const label = s => `${ANIMALS[s].e} ${ANIMALS[s].a}`;

  function compatBox(me, fr) {
    const R = REL[rel(me, fr)];
    return `<section class="box yellow gscore">
      <h2 style="justify-content:center"><span class="ic" aria-hidden="true">💞</span>친구와 나의 궁합</h2>
      <div class="vs">${label(fr)} <small>친구</small> <span>×</span> ${label(me)} <small>나</small></div>
      <div class="big">${score(fr, me)}<small style="font-size:20px">점</small></div>
      <p class="lead mt0">${esc(R.title)}</p>
      <p>${esc(R.t('내', '친구'))}</p>
    </section>`;
  }

  function render(d) {
    const s = d.r.ds, mb = d.r.P.month.b, A = ANIMALS[s], P = PLANTS[mb];
    const nm = form.get().name, who = nm ? esc(nm) : '너';
    const m = matches(s), best = m.slice(0, 3), tease = m.filter(b => /lead|push/.test(rel(s, b)));
    const matchRow = b => {
      const R = REL[rel(s, b)];
      return `<li><span class="mm-e" aria-hidden="true">${ANIMALS[b].e}</span><b>${esc(ANIMALS[b].a)}</b><span class="tag">${esc(R.badge)}</span><small>${esc(R.title)} · ${score(s, b)}점</small></li>`;
    };
    return `
      <section class="box tres">
        <div class="tres-e" aria-hidden="true">${P.e}${A.e}</div>
        <p class="muted mt0">${who}의 사주 유형은</p>
        <h2>${esc(P.p)} ${esc(A.a)}</h2>
        <p class="lead mt0">${esc(A.tag)}</p>
        <p>${A.keys.map(k => `<span class="pill">#${esc(k)}</span>`).join('')}</p>
      </section>
      ${friend !== null ? compatBox(s, friend) : ''}
      <section class="box"><h2><span class="ic" aria-hidden="true">${A.e}</span>나의 동물: ${esc(A.name)}</h2>
        <p>${esc(A.desc)}</p>
        <div class="two"><div class="good"><h3>이런 점이 멋져요</h3>${list(A.good)}</div>
        <div class="care"><h3>이럴 땐 살짝 조심</h3><p>${esc(A.oops)}</p></div></div>
        <h3>💗 연애할 때</h3><p>${esc(A.love)}</p>
        <h3>🧑‍🤝‍🧑 친구들 사이에서는</h3><p>${esc(A.friend)}이에요.</p>
        <h3>🍀 행운 아이템</h3><p>${esc(A.lucky)}</p>
      </section>
      <section class="box"><h2><span class="ic" aria-hidden="true">${P.e}</span>나의 꽃·나무: ${esc(P.p)}</h2>
        <p>${esc(P.line)}</p>
        <p class="muted">양력 ${esc(P.when)} 태생 (절기 기준)</p>
      </section>
      <section class="box sky"><h2><span class="ic" aria-hidden="true">🤝</span>나랑 찰떡인 친구는?</h2>
        <ol class="mm">${best.map(matchRow).join('')}</ol>
        ${tease.length ? `<p class="muted">티격태격하며 같이 크는 친구: ${tease.map(b => label(b)).join(', ')}</p>` : ''}
      </section>
      <section class="box yellow share">
        <h2><span class="ic" aria-hidden="true">💌</span>친구한테 보내서 궁합 보기</h2>
        <p>링크를 받은 친구가 생일을 넣으면, 친구 화면에 <b>${esc(A.a)} × 친구 동물</b> 궁합이 바로 나와요.</p>
        <button class="btn block" type="button" id="share">친구에게 링크 보내기</button>
        <p class="muted">링크에는 동물 유형만 담기고, 생일이나 이름은 담기지 않아요.</p>
      </section>
      ${talk(`더 자세한 이야기가 궁금하면 <a href="/fortune/lifetime">평생 사주</a>도 봐 줘! 동물 유형은 재미로 보는 거야 🐧`, 'peng-fan', 'sky')}`;
  }

  async function share(s) {
    const url = `${location.origin}/type?with=${s}`;
    const text = `나는 ${ANIMALS[s].e} ${ANIMALS[s].a} 유형이래! 너는 무슨 동물이야? 우리 궁합도 봐 보자`;
    try {
      if (navigator.share) { await navigator.share({ title: '나는 어떤 동물? | 펭귄 사주', text, url }); return; }
    } catch (e) { if (e && e.name === 'AbortError') return; }
    try { await navigator.clipboard.writeText(`${text}\n${url}`); toast('링크를 복사했어요! 친구에게 붙여 넣어 보내 주세요.'); }
    catch (e) { prompt('아래 링크를 복사해서 친구에게 보내 주세요.', url); }
  }

  $('#form').addEventListener('submit', async ev => {
    ev.preventDefault();
    if (!form.check()) return;
    const v = form.get();
    if ($('#remember').checked) store.set('me', v);
    result.innerHTML = `<div class="loading">${PG.peng('peng-glass', 'bob')}<p>펭이가 너의 동물을 찾는 중…</p></div>`;
    try {
      const d = await api('/api/saju', { input: v, menu: 'type' });
      result.innerHTML = render(d);
      $('#share').addEventListener('click', () => share(d.r.ds));
      PG.fillAds();
      result.scrollIntoView({ behavior: 'smooth', block: 'start' });
    } catch (e) {
      result.innerHTML = `<div class="box">${talk(esc(e.message), 'peng', 'tip')}</div>`;
    }
  });

  // 10가지 유형 모아 보기
  $('#gallery').innerHTML = ANIMALS.map((A, i) => `<details class="tcard">
      <summary><span class="tc-e" aria-hidden="true">${A.e}</span><b>${esc(A.a)}</b><small>${esc(PG.G.STEM[i])}${esc(PG.G.EL[Math.floor(i / 2)])}</small></summary>
      <p><b>${esc(A.name)}</b> · ${esc(A.tag)}</p><p>${esc(A.desc)}</p>
      <p class="muted">찰떡 친구: ${matches(i).slice(0, 2).map(label).join(', ')}</p></details>`).join('');
})();
