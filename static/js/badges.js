$(function () {
  const BADGE_IMG_URL = 'https://gcdnb.pbrd.co/images/AwVBgATS5jZp.webp';
  const $grid = $('#badgesGrid').length ? $('#badgesGrid') : $('.page-wrap .row').first();

  const esc = (v) => $('<div>').text(v == null ? '' : String(v)).html();

  const renderError = (msg) => {
    $grid.html(
      `<div class="col-12 text-center text-danger py-4">徽章載入失敗：${esc(msg)}</div>`
    );
  };

  fetch('/api/badges', { credentials: 'same-origin' })
    .then(async (res) => {
      const text = await res.text();
      if (!res.ok) {
        throw new Error(`HTTP ${res.status}`);
      }
      try {
        return JSON.parse(text);
      } catch (e) {
        throw new Error('回傳資料不是 JSON（可能尚未登入或 Session 已過期）');
      }
    })
    .then((d) => {
      const items = Array.isArray(d) ? d : (d.items || d.badges || d.data || []);

      if (!items.length) {
        $grid.html('<div class="col-12 text-center muted py-4">目前沒有徽章資料</div>');
        return;
      }

      $grid.html(
        items
          .map((b) => {
            const unlocked = Boolean(b.unlocked);
            const current = Number(b.current ?? b.progress ?? 0);
            const target = Math.max(Number(b.target ?? b.goal ?? b.need ?? 1), 1);
            const pct = Math.min(Math.max(Math.round((current / target) * 100), 0), 100);
            const name = esc(b.name || b.title || '徽章');
            const desc = esc(b.description || b.desc || '');

            const visualHtml = unlocked
              ? `
                  <img
                    src="${BADGE_IMG_URL}"
                    alt="${name}"
                    class="badge-img"
                    onerror="this.style.display='none'; if(this.nextElementSibling) this.nextElementSibling.style.display='block';"
                  >
                  <div class="badge-icon" style="display:none;">🏅</div>
                `
              : `<div class="badge-icon">🔒</div>`;

            return `
              <div class="col-md-6 col-lg-4">
                <div class="badge-card ${unlocked ? 'unlocked' : ''}">
                  ${visualHtml}
                  <h3>${name}</h3>
                  <p class="muted small mb-3">${desc}</p>
                  <div class="progress mb-2">
                    <div class="progress-bar" style="width:${pct}%"></div>
                  </div>
                  <div class="small fw-bold">${current} / ${target} 次</div>
                  <div class="small ${unlocked ? 'text-success fw-bold mt-1' : 'muted mt-1'}">
                    ${unlocked ? '已解鎖' : '尚未解鎖'}
                  </div>
                </div>
              </div>
            `;
          })
          .join('')
      );
    })
    .catch((err) => {
      renderError(err && err.message ? err.message : String(err));
    });
});