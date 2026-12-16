$(function(){
  const today = new Date();
  const localDate = new Date(today.getTime() - today.getTimezoneOffset()*60000).toISOString().slice(0,10);
  if (!$('#dietDate').val()) $('#dietDate').val(localDate);
  let restaurants = [];
  function esc(v){return $('<div>').text(v==null?'':String(v)).html();}
  function selectedRestaurant(){return restaurants.find(r=>String(r.id)===$('#restaurantSelect').val());}
  function updatePreview(){
    const r=selectedRestaurant(), servings=Number($('#servings').val()||1);
    if(!r){$('#nutritionPreview').text('選擇餐點後，這裡會顯示每份營養資訊。');return;}
    $('#nutritionPreview').html(`<div class="d-flex justify-content-between"><span>${esc(r.name)}／每份</span><b>${Number(r.calories)||0} kcal</b></div><div class="d-flex justify-content-between mt-1"><span>蛋白質</span><b>${Number(r.protein)||0} g</b></div><hr><div class="d-flex justify-content-between"><span>${servings} 份合計</span><b>${Math.round((Number(r.calories)||0)*servings)} kcal ・ ${((Number(r.protein)||0)*servings).toFixed(1)} g 蛋白質</b></div>`);
  }
  function renderData(d){
    $('#totalCalories').text(`${Number(d.calories)||0} kcal`);
    $('#totalProtein').text(`${(Number(d.protein)||0).toFixed(1)} g`);
    $('#entryCount').text(`${Number(d.count)||0} 筆`);
    const entries=d.entries||[];
    if(!entries.length){$('#dietEntries').html('<div class="text-center muted py-5">這一天還沒有飲食紀錄，新增一筆餐點吧！</div>');return;}
    $('#dietEntries').html(entries.map(x=>`<article class="diet-entry"><div class="diet-entry-main"><div class="diet-entry-title">${esc(x.restaurant_name)} <span class="pill">${esc(x.meal)}</span></div><div class="muted small">${Number(x.servings)} 份 ・ 蛋白質 ${Number(x.protein).toFixed(1)} g</div></div><div class="diet-entry-calories"><strong>${Number(x.calories)} kcal</strong><button class="btn btn-sm btn-outline-secondary diet-delete" data-id="${esc(x.id)}" type="button" aria-label="刪除紀錄">刪除</button></div></article>`).join(''));
  }
  async function loadRestaurants(){
    const d=await api('/api/restaurants');restaurants=d.items||[];
    $('#restaurantSelect').html('<option value="">請選擇餐點...</option>'+restaurants.map(r=>`<option value="${esc(r.id)}">${esc(r.name)}（${Number(r.calories)||0} kcal／份）</option>`).join(''));
    updatePreview();
  }
  async function loadRecords(){
    const date=$('#dietDate').val()||localDate;
    const d=await api(`/api/diet?date=${encodeURIComponent(date)}`);
    renderData(d);
  }
  $('#restaurantSelect').on('change',updatePreview);
  $('#servings').on('input change',updatePreview);
  $('#dietDate').on('change',()=>loadRecords().catch(e=>showToast(e.message)));
  $('#dietForm').on('submit',async function(e){
    e.preventDefault();
    const r=selectedRestaurant();
    if(!r){showToast('請先選擇餐點');return;}
    const btn=$('#addDietBtn');
    btn.prop('disabled',true).text('儲存中...');
    try{
      const d=await api('/api/diet',{method:'POST',body:JSON.stringify({restaurant_id:r.id,date:$('#dietDate').val(),meal:$('#mealType').val(),servings:$('#servings').val()})});
      showToast(d.message);
      renderData(d);
    }catch(err){showToast(err.message);}finally{btn.prop('disabled',false).text('＋ 儲存飲食紀錄');}
  });
  $('#dietEntries').on('click','.diet-delete',async function(){
    const id=$(this).data('id');
    try{
      const d=await api(`/api/diet/${encodeURIComponent(id)}`,{method:'DELETE'});
      showToast(d.message);
      await loadRecords();
    }catch(e){showToast(e.message);}
  });
  loadRestaurants().then(loadRecords).catch(e=>showToast(e.message));
});
