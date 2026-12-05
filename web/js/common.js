/* 펭귄 사주 공통 스크립트: 입력 폼, 저장, API, AI 스트리밍, 광고 자리, 방문 기록 */
(function () {
  'use strict';
  const SITE = window.SITE || { ai: false, adsense: '', slots: {} };
  const $ = (s, el) => (el || document).querySelector(s);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  // ---------- 간지 기본표 ----------
  const STEM = '갑을병정무기경신임계'.split(''), STEM_H = '甲乙丙丁戊己庚辛壬癸'.split('');
  const BR = '자축인묘진사오미신유술해'.split(''), BR_H = '子丑寅卯辰巳午未申酉戌亥'.split('');
  const BR_EL = [4, 2, 0, 0, 2, 1, 1, 2, 3, 3, 2, 4];
  const EL = ['목', '화', '토', '금', '수'], EL_H = ['木', '火', '土', '金', '水'];
  const ANIMAL = ['쥐', '소', '호랑이', '토끼', '용', '뱀', '말', '양', '원숭이', '닭', '개', '돼지'];
  const G = { STEM, STEM_H, BR, BR_H, BR_EL, EL, EL_H, ANIMAL, stemEl: s => Math.floor(s / 2) };

  // 받침에 맞는 조사: j('펭이', '은', '는') → '펭이는'
  const j = (w, a, b) => {
    const c = String(w).charCodeAt(String(w).length - 1);
    const has = c >= 0xac00 && c <= 0xd7a3 ? (c - 0xac00) % 28 > 0 : false;
    return w + (has ? a : b);
  };
  const peng = (kind, cls) => `<svg class="pg ${cls || ''}" viewBox="0 0 120 120" aria-hidden="true"><use href="#${kind || 'peng'}"/></svg>`;
  const talk = (html, kind, cls) => `<div class="talk ${cls || ''}">${peng(kind || 'peng', 'sm')}<div class="say">${html}</div></div>`;

  function toast(msg) {
    const t = document.createElement('div');
    t.className = 'toast'; t.setAttribute('role', 'status'); t.textContent = msg;
    document.body.appendChild(t);
    setTimeout(() => t.remove(), 2600);
  }

  // ---------- 서버 API ----------
  async function api(path, body) {
    let res;
    try {
      res = await fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    } catch (e) {
      throw new Error('인터넷 연결을 확인하고 다시 시도해 주세요.');
    }
    let data = null;
    try { data = await res.json(); } catch (e) { /* 빈 응답 */ }
    if (!res.ok) throw new Error((data && data.error) || '잠시 문제가 생겼어요. 다시 시도해 주세요.');
    return data;
  }

  // ---------- 이 기기에만 저장하는 프로필 ----------
  const store = {
    get(k) { try { return JSON.parse(localStorage.getItem('pg_' + k) || 'null'); } catch (e) { return null; } },
    set(k, v) { try { localStorage.setItem('pg_' + k, JSON.stringify(v)); } catch (e) { /* 저장 불가 브라우저 */ } },
    del(k) { try { localStorage.removeItem('pg_' + k); } catch (e) { /* 무시 */ } }
  };

  // ---------- 입력 폼 ----------
  let formSeq = 0;
  function buildForm(box, opt) {
    opt = opt || {};
    const id = 'f' + (++formSeq);
    const years = []; for (let y = new Date().getFullYear(); y >= 1920; y--) years.push(y);
    const ops = (arr, ph, fmt) => `<option value="">${ph}</option>` + arr.map(v => `<option value="${v}">${fmt ? fmt(v) : v}</option>`).join('');
    const range = (a, b) => Array.from({ length: b - a + 1 }, (_, i) => a + i);
    box.innerHTML = `
      <div class="form">
        <div class="field"><label for="${id}n">이름 또는 닉네임 <span class="opt">(풀이에 불러 줄 이름)</span></label>
          <input class="in" id="${id}n" maxlength="20" autocomplete="nickname" placeholder="예: 펭이"></div>
        <div class="field"><span class="lbl">성별 <span class="opt">${opt.genderHint || '(선택 · 대운 계산에 필요해요)'}</span></span>
          <div class="seg" role="radiogroup" aria-label="성별">
            <label><input type="radio" name="${id}g" value="F"><span>여성</span></label>
            <label><input type="radio" name="${id}g" value="M"><span>남성</span></label>
            <label><input type="radio" name="${id}g" value="" checked><span>선택 안 함</span></label></div></div>
        <div class="field"><span class="lbl">생년월일</span>
          <div class="seg" role="radiogroup" aria-label="달력" style="margin-bottom:6px">
            <label><input type="radio" name="${id}c" value="S" checked><span>양력</span></label>
            <label><input type="radio" name="${id}c" value="L"><span>음력</span></label>
            <label><input type="radio" name="${id}c" value="LL"><span>음력 윤달</span></label></div>
          <div class="row3">
            <select class="in" id="${id}y" aria-label="태어난 해">${ops(years, '년', v => v + '년')}</select>
            <select class="in" id="${id}m" aria-label="태어난 달">${ops(range(1, 12), '월', v => v + '월')}</select>
            <select class="in" id="${id}d" aria-label="태어난 날">${ops(range(1, 31), '일', v => v + '일')}</select></div></div>
        <div class="field"><label for="${id}t">태어난 시간</label>
          <input class="in" id="${id}t" type="time" step="60">
          <label class="check"><input type="checkbox" id="${id}x"> 시간 모름</label></div>
        <div class="field"><label for="${id}p">출생 지역 <span class="opt">(선택 · 시·군 이름, 경도로 시간을 보정해요)</span></label>
          <input class="in" id="${id}p" list="${id}pl" maxlength="20" placeholder="예: 서울, 부산, 제주">
          <datalist id="${id}pl">${['서울', '부산', '대구', '인천', '광주', '대전', '울산', '세종', '수원', '성남', '고양', '용인', '청주', '천안', '전주', '포항', '창원', '김해', '제주', '춘천', '강릉', '원주', '목포', '여수', '순천', '안동', '경주', '진주'].map(c => `<option value="${c}">`).join('')}</datalist></div>
        <p class="err" id="${id}e" role="alert"></p>
      </div>`;
    const t = $('#' + id + 't'), x = $('#' + id + 'x');
    x.addEventListener('change', () => { t.disabled = x.checked; if (x.checked) t.value = ''; });
    const radio = n => { const r = box.querySelector(`input[name="${id}${n}"]:checked`); return r ? r.value : ''; };
    const setRadio = (n, v) => { const r = box.querySelector(`input[name="${id}${n}"][value="${v || ''}"]`); if (r) r.checked = true; };
    return {
      get() {
        return { name: $('#' + id + 'n').value.trim(), gender: radio('g'), cal: radio('c'), y: $('#' + id + 'y').value,
          m: $('#' + id + 'm').value, d: $('#' + id + 'd').value, time: t.value, notime: x.checked, city: $('#' + id + 'p').value.trim() };
      },
      set(v) {
        if (!v) return;
        $('#' + id + 'n').value = v.name || ''; setRadio('g', v.gender); setRadio('c', v.cal || 'S');
        $('#' + id + 'y').value = v.y || ''; $('#' + id + 'm').value = v.m || ''; $('#' + id + 'd').value = v.d || '';
        t.value = v.time || ''; x.checked = !!v.notime; t.disabled = x.checked; $('#' + id + 'p').value = v.city || '';
      },
      check() {
        const v = this.get(), e = $('#' + id + 'e');
        let msg = '';
        if (!v.y || !v.m || !v.d) msg = '생년월일을 모두 골라 주세요.';
        else if (!v.notime && !v.time) msg = '태어난 시간을 입력하거나 "시간 모름"을 체크해 주세요.';
        else if (opt.needGender && !v.gender) msg = opt.needGender;
        e.textContent = msg;
        if (msg) e.scrollIntoView({ behavior: 'smooth', block: 'center' });
        return !msg;
      },
      error(msg) { $('#' + id + 'e').textContent = msg; }
    };
  }
  const describeInput = v => `${v.name ? esc(v.name) + ' · ' : ''}${v.cal === 'S' ? '양력' : v.cal === 'LL' ? '음력(윤)' : '음력'} ${v.y}.${v.m}.${v.d} · ${v.notime ? '시간 모름' : v.time}${v.city ? ' · ' + esc(v.city) : ''}`;

  // ---------- AI 풀이 (스트리밍) ----------
  function fmtAi(text) {
    return esc(String(text).trim().replace(/\n+【/g, '【')).replace(/【([^】]{1,30})】\n?/g, '<span class="hd">$1</span>');
  }
  async function streamAi(body, outEl, onDone) {
    outEl.innerHTML = '<span class="dots" aria-label="펭이가 풀이를 쓰는 중"><i></i><i></i><i></i></span>';
    let res;
    try {
      res = await fetch('/api/ai', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    } catch (e) {
      outEl.textContent = '인터넷 연결이 끊겼어요. 연결을 확인하고 다시 눌러 주세요.';
      return onDone && onDone(false);
    }
    if (!res.ok) {
      let msg = '펭이가 지금 답하기 어려워요. 잠시 뒤에 다시 눌러 주세요.';
      try { msg = (await res.json()).error || msg; } catch (e) { /* 무시 */ }
      outEl.textContent = msg;
      return onDone && onDone(false);
    }
    const src = res.headers.get('X-AI-Source');
    const reader = res.body.getReader(), dec = new TextDecoder();
    let text = '';
    for (;;) {
      let r;
      try { r = await reader.read(); } catch (e) { text += '\n\n(연결이 끊겨 풀이가 중간에 멈췄어요. 다시 눌러 주세요.)'; break; }
      if (r.done) break;
      text += dec.decode(r.value, { stream: true });
      outEl.innerHTML = fmtAi(text) + '<span class="dots"><i></i><i></i><i></i></span>';
    }
    text += dec.decode();
    outEl.innerHTML = fmtAi(text);
    if (onDone) onDone(true, src);
  }

  // ---------- 광고 자리 ----------
  // 광고 코드가 설정된 경우에만 보이고, 본문과 점선·"광고" 표시로 구분한다. 결과 내용 위를 덮지 않는다.
  function fillAds() {
    document.querySelectorAll('.ad[data-slot]').forEach(el => {
      const slot = SITE.slots && SITE.slots[el.dataset.slot];
      if (!SITE.adsense || !slot || el.dataset.done) { if (!el.dataset.done) el.hidden = true; return; }
      el.hidden = false; el.dataset.done = '1';
      el.insertAdjacentHTML('beforeend', `<ins class="adsbygoogle" style="display:block" data-ad-client="${esc(SITE.adsense)}" data-ad-slot="${esc(slot)}" data-ad-format="auto" data-full-width-responsive="true"></ins>`);
      try { (window.adsbygoogle = window.adsbygoogle || []).push({}); } catch (e) { /* 광고 차단 등 */ }
    });
  }

  // ---------- 방문 기록 (개인정보 없이 경로만) ----------
  function pageview() {
    const body = JSON.stringify({ path: location.pathname, ref: document.referrer || '' });
    try {
      if (navigator.sendBeacon) navigator.sendBeacon('/api/pv', new Blob([body], { type: 'application/json' }));
      else fetch('/api/pv', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body, keepalive: true });
    } catch (e) { /* 무시 */ }
  }

  window.PG = { SITE, $, esc, G, j, peng, talk, toast, api, store, buildForm, describeInput, streamAi, fmtAi, fillAds };
  document.addEventListener('DOMContentLoaded', () => {
    fillAds();
    if (!/^\/admin/.test(location.pathname)) pageview();
    const here = location.pathname;
    document.querySelectorAll('.top nav a').forEach(a => { if (a.getAttribute('href') === here) a.setAttribute('aria-current', 'page'); });
  });
})();
