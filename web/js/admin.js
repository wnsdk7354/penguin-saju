/* 운영 통계 화면. 비밀번호는 이 탭(sessionStorage)에만 잠깐 보관한다. */
(function () {
  'use strict';
  const { $, esc } = PG;
  const tok = $('#tok');
  tok.value = sessionStorage.getItem('pg_admin') || '';

  const table = (head, rows) => `<table><tr>${head.map(h => `<th>${h}</th>`).join('')}</tr>${rows.map(r => `<tr>${r.map(c => `<td>${esc(c)}</td>`).join('')}</tr>`).join('') || `<tr><td colspan="${head.length}">아직 기록이 없어요</td></tr>`}</table>`;

  async function load() {
    $('#err').textContent = '';
    const res = await fetch('/api/admin/stats?days=' + $('#days').value, { headers: { Authorization: 'Bearer ' + tok.value } });
    const d = await res.json().catch(() => ({}));
    if (!res.ok) { $('#err').textContent = d.error || '불러오지 못했어요.'; return; }
    sessionStorage.setItem('pg_admin', tok.value);
    const sum = k => d.daily.reduce((s, r) => s + (r[k] || 0), 0);
    const max = Math.max(1, ...d.daily.map(r => r.pv || 0));
    $('#out').innerHTML = `
      <section class="box"><h2>합계</h2>
        <p><span class="pill">페이지뷰 ${sum('pv')}</span><span class="pill y">방문자(일별 합) ${sum('visitors')}</span><span class="pill b">사주 계산 ${sum('saju')}</span><span class="pill r">궁합 ${sum('gunghap')}</span><span class="pill">AI 호출 ${sum('ai')}</span><span class="pill y">AI 저장본 재사용 ${sum('aiCached')}</span></p>
        <p class="muted">AI 호출 수 × 한 번 비용 ≈ AI 비용이에요. 저장본 재사용은 비용이 들지 않아요.</p></section>
      <section class="box"><h2>날짜별</h2>
        <div style="display:flex;align-items:flex-end;gap:3px;height:120px;margin-bottom:8px" role="img" aria-label="날짜별 페이지뷰 막대">${d.daily.map(r => `<div title="${r.day} · ${r.pv}" style="flex:1;background:var(--blue2);border-radius:4px 4px 0 0;height:${Math.round((r.pv || 0) / max * 100)}%"></div>`).join('')}</div>
        ${table(['날짜', '페이지뷰', '방문자', '사주', '궁합', 'AI', 'AI 재사용'], d.daily.slice().reverse().map(r => [r.day, r.pv, r.visitors, r.saju, r.gunghap, r.ai, r.aiCached]))}</section>
      <div class="two">
        <section class="box"><h2>많이 본 페이지</h2>${table(['주소', '수'], d.pages)}</section>
        <section class="box"><h2>들어온 곳</h2>${table(['사이트', '수'], d.refs)}</section>
        <section class="box"><h2>AI 주제</h2>${table(['주제', '수'], d.topics)}</section>
        <section class="box"><h2>기기</h2>${table(['기기', '방문자'], d.devices)}</section>
      </div>`;
  }
  $('#login').addEventListener('submit', e => { e.preventDefault(); load(); });
  if (tok.value) load();
})();
