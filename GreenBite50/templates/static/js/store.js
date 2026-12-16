$(function(){
  if ($('#storeLoginForm').length) {
    $('#storeLoginForm').on('submit', async function(e){
      e.preventDefault();
      try { const d=await api('/api/store/login',{method:'POST',body:JSON.stringify({email:$('#storeEmail').val(),password:$('#storePassword').val()})}); showToast(d.message); location.href='/store'; }
      catch(err){showToast(err.message);}
    });
    return;
  }
  if (!$('#pinForm').length) return;
  const modal = bootstrap.Modal.getOrCreateInstance(document.getElementById('restaurantModal'));
  let currentPin='';
  function safe(v){return $('<div>').text(v==null?'':String(v)).html();}
  async function refreshSummary(){try{const d=await api('/api/store/summary');$('#storeRestaurantCount').text(d.summary.restaurants);$('#storeTodayCount').text(d.summary.today_checkins);$('#storeTotalCount').text(d.summary.total_checkins);}catch(e){showToast(e.message);}}
  async function loadRestaurants(){
    try{const d=await api('/api/store/restaurants');
      if(!d.items.length){$('#storeRestaurantList').html('<p class="muted mb-0">目前尚未新增餐廳，請點選「新增餐廳」。</p>');return;}
      $('#storeRestaurantList').html(d.items.map(r=>`<div class="store-restaurant-row"><div><b>${safe(r.name)}</b><div class="small muted">${safe(r.area)}・${safe(r.diet)}・$${Number(r.price)||0}</div><div class="small">${(r.tags||[]).map(t=>`<span class="pill">${safe(t)}</span>`).join('')}</div></div><div class="text-nowrap"><button class="btn btn-sm btn-outline-green edit-r" data-id="${safe(r.id)}">編輯</button> <button class="btn btn-sm btn-outline-danger delete-r" data-id="${safe(r.id)}">刪除</button></div></div>`).join(''));
      $('#storeRestaurantList').data('items',d.items);
    }catch(e){showToast(e.message);}
  }

  async function loadPins(){try{const d=await api('/api/store/pins');if(!d.items.length){$('#storePinRows').html('<tr><td colspan="5" class="text-center muted">尚未產生 PIN</td></tr>');return;}$('#storePinRows').html(d.items.map(x=>`<tr><td>${safe(x.created_at||'').replace('T',' ')}</td><td>${safe(x.expires_at||'').replace('T',' ')}</td><td>${x.status==='active'?'<span class="badge text-bg-success">有效</span>':x.status==='expired'?'<span class="badge text-bg-secondary">已過期</span>':'<span class="badge text-bg-light">已停用</span>'}</td><td>${Number(x.uses)||0} / ${Number(x.max_uses)||0}</td><td>${x.status==='active'?`<button class="btn btn-sm btn-outline-danger revoke-pin" data-id="${safe(x.id)}">停用</button>`:'—'}</td></tr>`).join(''));}catch(e){showToast(e.message);}}
  $('#storePinRows').on('click','.revoke-pin',async function(){const id=$(this).data('id');if(!confirm('確定停用這組 PIN？停用後顧客將無法再使用。'))return;try{const d=await api('/api/store/pins/'+encodeURIComponent(id),{method:'DELETE'});showToast(d.message);loadPins();}catch(e){showToast(e.message);}});
  async function loadCheckins(){const date=$('#checkinDate').val();try{const d=await api('/api/store/checkins?date='+encodeURIComponent(date));if(!d.items.length){$('#storeCheckinRows').html('<tr><td colspan="4" class="text-center muted">當日尚無打卡紀錄</td></tr>');return;}$('#storeCheckinRows').html(d.items.map(x=>`<tr><td>${safe((x.created_at||'').replace('T',' '))}</td><td>${safe(x.store_name||'')}</td><td>${safe(x.email||'會員')}</td><td>+${Number(x.points)||0} 點</td></tr>`).join(''));}catch(e){showToast(e.message);}}
  function resetForm(){ $('#restaurantForm')[0].reset();$('#restaurantId').val('');$('#rDiet').val('健康餐盒');$('#rPrice').val(120);$('#rCalories').val(450);$('#rProtein').val(25);$('#restaurantModalTitle').text('新增餐廳'); }
  $('#addRestaurant').on('click',function(){resetForm();modal.show();});
  $('#storeRestaurantList').on('click','.edit-r',function(){const r=($('#storeRestaurantList').data('items')||[]).find(x=>x.id===$(this).data('id'));if(!r)return;resetForm();$('#restaurantId').val(r.id);$('#rName').val(r.name);$('#rArea').val(r.area);$('#rDiet').val(r.diet);$('#rTags').val((r.tags||[]).join(','));$('#rPrice').val(r.price);$('#rCalories').val(r.calories);$('#rProtein').val(r.protein);$('#rDescription').val(r.description);$('#rImage').val(r.image);$('#restaurantModalTitle').text('編輯餐廳');modal.show();});
  $('#storeRestaurantList').on('click','.delete-r',async function(){const id=$(this).data('id');if(!confirm('確定要刪除此餐廳資料嗎？'))return;try{const d=await api('/api/store/restaurants/'+encodeURIComponent(id),{method:'DELETE'});showToast(d.message);await loadRestaurants();await refreshSummary();}catch(e){showToast(e.message);}});
  $('#restaurantForm').on('submit',async function(e){e.preventDefault();const id=$('#restaurantId').val();const body={name:$('#rName').val(),area:$('#rArea').val(),diet:$('#rDiet').val(),tags:$('#rTags').val(),price:$('#rPrice').val(),calories:$('#rCalories').val(),protein:$('#rProtein').val(),description:$('#rDescription').val(),image:$('#rImage').val()};try{const d=await api(id?'/api/store/restaurants/'+encodeURIComponent(id):'/api/store/restaurants',{method:id?'PUT':'POST',body:JSON.stringify(body)});showToast(d.message);modal.hide();await loadRestaurants();await refreshSummary();}catch(e){showToast(e.message);}});
  $('#pinForm').on('submit',async function(e){e.preventDefault();try{const d=await api('/api/store/pins',{method:'POST',body:JSON.stringify({minutes:$('#pinMinutes').val(),max_uses:$('#pinMaxUses').val()})});currentPin=d.pin;$('#generatedPin').text(d.pin);$('#pinExpiry').text('有效期限：'+d.expires_at.replace('T',' ')+'｜使用上限：'+d.max_uses+' 次');if(d.qr_data){$('#pinQr').attr('src',d.qr_data).removeClass('d-none');}$('#pinLink').attr('href',d.checkin_url).text('開啟打卡頁面');$('#pinResult').removeClass('d-none');showToast(d.message);loadPins();}catch(e){showToast(e.message);}});
  $('#copyPin').on('click',async function(){if(!currentPin)return;try{await navigator.clipboard.writeText(currentPin);showToast('PIN 已複製');}catch(e){showToast('瀏覽器不允許自動複製，請手動選取 PIN');}});
  function resetCouponForm(){ $('#storeCouponForm')[0].reset(); $('#couponId').val(''); }
  async function loadCoupons(){try{const d=await api('/api/store/coupons');if(!d.items.length){$('#storeCouponList').html('<p class="muted small mb-0">尚未建立優惠券。</p>');return;}$('#storeCouponList').html(d.items.map(c=>`<div class="store-restaurant-row"><div><b>${safe(c.name)}</b><div class="small muted">${Number(c.cost)} 點｜庫存 ${Number(c.stock)}｜${safe(c.discount||'')}</div></div><div class="text-nowrap"><button class="btn btn-sm btn-outline-green edit-coupon" data-id="${safe(c.id)}">編輯</button> <button class="btn btn-sm btn-outline-danger delete-coupon" data-id="${safe(c.id)}">刪除</button></div></div>`).join(''));$('#storeCouponList').data('items',d.items);}catch(e){showToast(e.message);}}
  $('#storeCouponList').on('click','.edit-coupon',function(){const c=($('#storeCouponList').data('items')||[]).find(x=>x.id===$(this).data('id'));if(!c)return;$('#couponId').val(c.id);$('#couponName').val(c.name);$('#couponCost').val(c.cost);$('#couponStock').val(c.stock);$('#couponDiscount').val(c.discount);$('#couponDescription').val(c.description);});
  $('#storeCouponList').on('click','.delete-coupon',async function(){const id=$(this).data('id');if(!confirm('確定刪除此優惠券？'))return;try{const d=await api('/api/store/coupons/'+encodeURIComponent(id),{method:'DELETE'});showToast(d.message);loadCoupons();}catch(e){showToast(e.message);}});
  $('#resetCoupon').on('click',resetCouponForm);
  $('#storeCouponForm').on('submit',async function(e){e.preventDefault();const id=$('#couponId').val();const body={name:$('#couponName').val(),cost:$('#couponCost').val(),stock:$('#couponStock').val(),discount:$('#couponDiscount').val(),description:$('#couponDescription').val(),active:true};try{const d=await api(id?'/api/store/coupons/'+encodeURIComponent(id):'/api/store/coupons',{method:id?'PUT':'POST',body:JSON.stringify(body)});showToast(d.message);resetCouponForm();loadCoupons();}catch(e){showToast(e.message);}});
  $('#verifyRedemptionForm').on('submit',async function(e){e.preventDefault();try{const d=await api('/api/store/redeem/verify',{method:'POST',body:JSON.stringify({code:$('#redemptionCode').val()})});$('#verifyResult').text('✅ '+d.message+'：'+d.coupon_name);$('#redemptionCode').val('');}catch(e){$('#verifyResult').text('⚠️ '+e.message);}});
  $('#checkinDate').val(new Date().toLocaleDateString('en-CA'));$('#checkinDate').on('change',loadCheckins);
  refreshSummary();loadRestaurants();loadPins();loadCheckins();loadCoupons();
});
