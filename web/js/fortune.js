/* 운세 페이지: 입력 → 서버 계산 → 결과 그리기 */
(function () {
  'use strict';
  const { $, store, buildForm, api, describeInput, esc } = PG;
  const menu = document.body.dataset.menu || 'lifetime';
  const formBox = $('#formBox'), result = $('#result'), savedBar = $('#savedBar');
  const form = buildForm($('#fields'), { genderHint: '(선택 · 대운과 배우자 별 계산에 필요해요)' });

  function showForm(v, quiet) {
    form.set(v);
    formBox.hidden = false; savedBar.innerHTML = ''; result.innerHTML = '';
    if (!quiet) formBox.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  async function run(v) {
    result.innerHTML = `<div class="loading">${PG.peng('peng-glass', 'bob')}<p>펭이가 돋보기로 만세력을 살펴보는 중…</p></div>`;
    try {
      const d = await api('/api/saju', { input: v, menu });
      formBox.hidden = true;
      savedBar.innerHTML = `<div class="saved"><b>${describeInput(v)}</b><button class="btn ghost" type="button" id="edit">정보 수정</button><button class="link" type="button" id="forget">이 기기에서 지우기</button></div>`;
      $('#edit').onclick = () => showForm(v);
      $('#forget').onclick = () => { store.del('me'); PG.toast('이 기기에 저장된 정보를 지웠어요.'); showForm(null); };
      result.innerHTML = RESULT.render(menu, d);
      RESULT.bindAi(result, { topic: menu, input: v });
      PG.fillAds();
      window.scrollTo({ top: savedBar.getBoundingClientRect().top + window.scrollY - 70, behavior: 'smooth' });
    } catch (e) {
      result.innerHTML = '';
      formBox.hidden = false;
      form.set(v);
      form.error(e.message);
    }
  }

  $('#form').addEventListener('submit', ev => {
    ev.preventDefault();
    if (!form.check()) return;
    const v = form.get();
    if ($('#remember').checked) store.set('me', v); else store.del('me');
    run(v);
  });

  const saved = store.get('me');
  if (saved) run(saved); else showForm(null, true);
})();
