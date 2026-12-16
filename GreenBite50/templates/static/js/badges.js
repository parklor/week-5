$(async function () {
  try {
    const d = await api('/api/badges');
    $('#badgeList').html(d.items.map(b => {
      const iconHtml = b.id === 'b1'
        ? `<img src="https://gcdnb.pbrd.co/images/_juTMRqrQkkf.png" alt="${b.name}" class="badge-img">`
        : `<div class="badge-icon">${b.unlocked ? b.emoji : '🔒'}</div>`;

      return `<div class="col-6 col-lg-4">
        <article class="badge-card ${b.unlocked ? 'unlocked' : ''}">
          ${iconHtml}
          <h3>${b.name}</h3>
          <p class="muted small">${b.description}</p>
          <div class="progress">
            <div class="progress-bar" style="width:${Math.round(b.progress / b.need * 100)}%"></div>
          </div>
          <small class="muted">${b.progress} / ${b.need} 次</small>
          <div class="mt-2 small fw-bold">${b.unlocked ? '已解鎖' : '尚未解鎖'}</div>
        </article>
      </div>`;
    }).join(''));
  } catch (e) {
    showToast(e.message);
  }
});