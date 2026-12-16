$(function(){
  function esc(v){return $('<div>').text(v==null?'':String(v)).html();}
  async function load(){
    const q=$('#searchInput').val().trim(),area=$('#areaFilter').val(),tag=$('#tagFilter').val();
    $('#restaurantList').html('<div class="col-12 text-center muted">搜尋中...</div>');
    try{
      const d=await api(`/api/restaurants?q=${encodeURIComponent(q)}&area=${encodeURIComponent(area)}&tag=${encodeURIComponent(tag)}`);
      $('#resultCount').text(`共 ${d.count} 間餐廳`);
      if(!d.items.length){$('#restaurantList').html('<div class="col-12 text-center py-5 muted">找不到符合條件的餐廳，試試其他篩選條件。</div>');return;}
      $('#restaurantList').html(d.items.map(r=>`<div class="col-md-6 col-lg-4"><article class="restaurant-card"><img src="${esc(r.image)}" alt="${esc(r.name)}" onerror="this.src='https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=900'"><div class="restaurant-body"><h3>${esc(r.name)}</h3><div class="muted small mb-2">📍 ${esc(r.area)}・${esc(r.diet)}</div><p>${esc(r.description)}</p><div>${(r.tags||[]).map(t=>`<span class="pill">${esc(t)}</span>`).join('')}</div><div class="restaurant-meta"><span>$${Number(r.price)||0}</span><span>${Number(r.calories)||0} 大卡</span></div><div class="small muted mt-2">蛋白質 ${Number(r.protein)||0}g</div></div></article></div>`).join(''));
    }catch(e){showToast(e.message);}
  }
  $('#searchBtn').on('click',load);$('#searchInput').on('keydown',e=>{if(e.key==='Enter')load()});$('#areaFilter,#tagFilter').on('change',load);$('.tag-chip').on('click',function(){$('#tagFilter').val($(this).data('tag'));load()});load();
});
