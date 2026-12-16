$(function () {
  const today = new Date();
  const localDate = new Date(today.getTime() - today.getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 10);

  if (!$('#dietDate').val()) {
    $('#dietDate').val(localDate);
  }

  let restaurants = [];

  function esc(v) {
    return $('<div>').text(v == null ? '' : String(v)).html();
  }

  function getCsrfToken() {
    return (
      document.querySelector('meta[name="csrf-token"]')?.getAttribute('content') ||
      document.querySelector('input[name="_csrf_token"]')?.value ||
      window.CSRF_TOKEN ||
      ''
    );
  }

  function selectedRestaurant() {
    const val = String($('#restaurantSelect').val() || '');
    return restaurants.find((r) => String(r.id) === val);
  }

  function updatePreview() {
    const r = selectedRestaurant();
    const servings = Number($('#servings').val() || 1);
    if (!r) {
      $('#nutritionPreview').text('選擇餐點後，這裡會顯示每份營養資訊。');
      return;
    }
    const cal = Number(r.calories) || 0;
    const pro = Number(r.protein) || 0;
    $('#nutritionPreview').html(
      `<div class="d-flex justify-content-between"><span>${esc(r.name)}／每份</span><b>${cal} kcal</b></div>` +
      `<div class="d-flex justify-content-between mt-1"><span>蛋白質</span><b>${pro} g</b></div>` +
      `<hr>` +
      `<div class="d-flex justify-content-between"><span>${esc(servings)} 份合計</span><b>${Math.round(cal * servings)} kcal ・ ${(pro * servings).toFixed(1)} g 蛋白質</b></div>`
    );
  }

  async function loadRestaurants() {
    const d = await api('/api/restaurants');
    restaurants = d.items || [];
    $('#restaurantSelect').html(
      '<option value="">請選擇餐點...</option>' +
      restaurants
        .map(
          (r) =>
            `<option value="${esc(r.id)}">${esc(r.name)}（${Number(r.calories) || 0} kcal／份）</option>`
        )
        .join('')
    );
    updatePreview();
  }

  function renderSummaryAndEntries(d) {
    const calories = Number(d.calories) || 0;
    const protein = Number(d.protein) || 0;
    const entries = Array.isArray(d.entries) ? d.entries : [];
    const count = d.count != null ? Number(d.count) : entries.length;

    $('#totalCalories').text(`${Math.round(calories)} kcal`);
    $('#totalProtein').text(`${protein.toFixed(1)} g`);
    $('#entryCount').text(`${count} 筆`);

    if (!entries.length) {
      $('#dietEntries').html(
        '<div class="text-center muted py-5">這一天還沒有飲食紀錄，新增一筆餐點吧！</div>'
      );
      return;
    }

    $('#dietEntries').html(
      entries
        .map((x) => {
          const name = x.restaurant_name || x.meal_name || x.name || '餐點';
          const meal = x.meal || x.meal_type || '';
          const servings = Number(x.servings) || 1;
          const itemCal =
            x.calories != null
              ? Number(x.calories)
              : Math.round((Number(x.kcal) || 0) * servings);
          const itemPro =
            x.protein != null
              ? Number(x.protein)
              : Number(((Number(x.protein_g) || 0) * servings).toFixed(1));
          const id = x.id || x._id || '';

          return (
            `<article class="diet-entry">` +
            `<div class="diet-entry-main">` +
            `<div class="diet-entry-title">${esc(name)} <span class="pill">${esc(meal)}</span></div>` +
            `<div class="muted small">${esc(servings)} 份 ・ 蛋白質 ${itemPro.toFixed(1)} g</div>` +
            `</div>` +
            `<div class="diet-entry-calories">` +
            `<strong>${Math.round(itemCal)} kcal</strong>` +
            (id
              ? `<button class="btn btn-sm btn-outline-secondary diet-delete" data-id="${esc(id)}" type="button" aria-label="刪除紀錄">刪除</button>`
              : '') +
            `</div>` +
            `</article>`
          );
        })
        .join('')
    );
  }

  async function loadRecords() {
    const date = $('#dietDate').val() || localDate;
    const d = await api(`/api/diet?date=${encodeURIComponent(date)}`);
    renderSummaryAndEntries(d);
  }

  $('#restaurantSelect').on('change', updatePreview);
  $('#servings').on('input change', updatePreview);
  $('#dietDate').on('change', () => {
    loadRecords().catch((e) => showToast(e.message || '載入紀錄失敗'));
  });

  $('#dietForm').on('submit', async function (e) {
    e.preventDefault();
    const r = selectedRestaurant();
    if (!r) {
      showToast('請先選擇餐點');
      return;
    }

    const btn = $('#addDietBtn');
    btn.prop('disabled', true).text('儲存中...');
    try {
      const d = await api('/api/diet', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRF-Token': getCsrfToken()
        },
        body: JSON.stringify({
          restaurant_id: r.id,
          date: $('#dietDate').val() || localDate,
          meal: $('#mealType').val(),
          servings: Number($('#servings').val() || 1)
        })
      });
      showToast(d.message || '飲食紀錄已新增');
      if (d && Array.isArray(d.entries)) {
        renderSummaryAndEntries(d);
      } else {
        await loadRecords();
      }
    } catch (err) {
      showToast(err.message || '儲存失敗');
    } finally {
      btn.prop('disabled', false).text('＋ 儲存飲食紀錄');
    }
  });

  $('#dietEntries').on('click', '.diet-delete', async function () {
    const id = $(this).data('id');
    if (!id) return;
    try {
      const d = await api(`/api/diet/${encodeURIComponent(id)}`, {
        method: 'DELETE',
        headers: {
          'X-CSRF-Token': getCsrfToken()
        }
      });
      showToast(d.message || '已刪除飲食紀錄');
      await loadRecords();
    } catch (e) {
      showToast(e.message || '刪除失敗');
    }
  });

  loadRestaurants()
    .then(loadRecords)
    .catch((e) => showToast(e.message || '初始化失敗'));
});