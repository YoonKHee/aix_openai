/* =====================================================================
   나홀로 쿡 - 화면 동작 (static/js/main.js)
   각 기능은 그 요소(id)가 있는 페이지에서만 실행돼요 (없으면 건너뜀)
     1. 모바일 메뉴 열고 닫기
     2. 사진 업로드 미리보기 + 끌어다 놓기  (메인 · 추천 페이지)
     3. 재료 칩 편집 (추천 페이지 : × 로 빼기, + 로 추가 → 숨은 입력칸 have 갱신)
     4. 인분 조절 1인분 / 2인분 (레시피 상세)
     5. 별점 고르기 · 후기 대상 자동 선택 (후기 페이지)
===================================================================== */
const $ = id => document.getElementById(id);

/* 1. 모바일 메뉴 */
if ($('menuBtn')) $('menuBtn').onclick = () => $('gnb').classList.toggle('open');

/* 2. 사진 업로드 미리보기 + 끌어다 놓기 */
const drop = $('drop'), photo = $('photoInput');
if (drop && photo) {
  const show = file => {
    if (!file || !file.type.startsWith('image/')) return;
    const reader = new FileReader();             // 파일을 읽어서 <img> 에 바로 보여 줌
    reader.onload = e => { $('preview').src = e.target.result; drop.classList.add('has'); };
    reader.readAsDataURL(file);
    $('uploadBtn').disabled = false;
  };
  photo.onchange = () => show(photo.files[0]);
  ['dragenter', 'dragover'].forEach(t => drop.addEventListener(t, e => { e.preventDefault(); drop.classList.add('over'); }));
  ['dragleave', 'drop'].forEach(t => drop.addEventListener(t, e => { e.preventDefault(); drop.classList.remove('over'); }));
  drop.addEventListener('drop', e => {
    if (!e.dataTransfer.files.length) return;
    photo.files = e.dataTransfer.files;           // 끌어다 놓은 파일을 input 에 넣기
    show(photo.files[0]);
  });
  // 버튼을 누르면 '분석 중' 표시 (AI 분석은 몇 초 걸릴 수 있음)
  $('uploadBtn').closest('form').addEventListener('submit', () => {
    $('uploadBtn').disabled = true;
    $('uploadBtn').textContent = '분석 중...';
  });
}

/* 3. 재료 칩 편집 */
const haveChips = $('haveChips'), addChips = $('addChips'), haveInput = $('haveInput');
if (haveChips && haveInput) {
  const sync = () => {
    haveInput.value = [...haveChips.querySelectorAll('.tag')].map(c => c.dataset.name).join(',');
  };
  haveChips.addEventListener('click', e => {      // 누르면 빼서 추가 목록으로
    const c = e.target.closest('.tag'); if (!c) return;
    c.className = 'tag'; c.textContent = c.dataset.name; addChips.appendChild(c); sync();
  });
  addChips.addEventListener('click', e => {       // 누르면 내 재료로
    const c = e.target.closest('.tag'); if (!c) return;
    c.className = 'tag on'; c.innerHTML = c.dataset.name + '<i>×</i>'; haveChips.appendChild(c); sync();
  });
}

/* 4. 인분 조절 */
const serv = $('serv');
if (serv) serv.addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  const n = +b.dataset.n;
  serv.querySelectorAll('button').forEach(x => x.classList.toggle('on', x === b));
  document.querySelectorAll('.amt').forEach(el => {
    const v = parseFloat(el.dataset.base) * n;
    el.textContent = Number.isInteger(v) ? v : Math.round(v * 10) / 10;   // 소수 첫째 자리까지
  });
});

/* 5. 별점 고르기 · 후기 대상 자동 선택 */
const starPick = $('starPick');
if (starPick) starPick.addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  const v = +b.dataset.v;
  starPick.querySelectorAll('button').forEach(x => x.classList.toggle('on', +x.dataset.v <= v));
  $('ratingInput').value = v;
});
const targetSel = $('targetSel');
if (targetSel && targetSel.dataset.pick) targetSel.value = targetSel.dataset.pick;   // ?write=r3 → 레시피 3번 선택


  // 목록의 줄을 누르면 그 결과 다시 열기 (삭제 버튼은 제외)
  document.querySelectorAll('.my-row[data-href]').forEach(row => {
    row.addEventListener('click', e => {
      if (e.target.closest('form, button')) return;       // 삭제 누를 때는 이동하지 않음
      location.href = row.dataset.href;
    });
    row.addEventListener('keydown', e => { if (e.key === 'Enter') location.href = row.dataset.href; });  // 키보드
  });