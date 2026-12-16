$(async function(){
  function safe(v){return $('<div>').text(v==null?'':String(v)).html();}
  function pickEmoji(c){
    if(c.emoji) return c.emoji;
    const name=String(c.name||'');
    if(name.includes('環保杯')||name.includes('杯')) return '♻️';
    if(name.includes('沙拉')||name.includes('輕食')) return '🥑';
    if(name.includes('蔬食')||name.includes('加料')) return '🥗';
    if(name.includes('飲品')) return '🥤';
    if(name.includes('甜點')) return '🧁';
    return '🎁';
  }
  try{
    const d=await api('/api/coupons');
    $('#couponList').html(d.items.map(c=>`<div class="col-md-6 col-lg-4"><article class="coupon-card"><div class="coupon-emoji">${safe(pickEmoji(c))}</div><h3>${safe(c.name)}</h3><p class="muted">${safe(c.description)}</p><div class="fw-bold">${safe(c.discount)}</div>${c.store_name?`<div class="small muted">合作店家：${safe(c.store_name)}</div>`:''}<div class="coupon-cost">需 ${Number(c.cost)||0} 點</div><button class="btn btn-green w-100 redeem-btn" data-id="${safe(c.id)}">立即兌換</button></article></div>`).join(''));
    $('.redeem-btn').on('click',async function(){
      try{
        const r=await api(`/api/redeem/${encodeURIComponent($(this).data('id'))}`,{method:'POST',body:'{}'});
        showToast(r.message+'，請保留兌換碼供店家核銷。');
      }catch(e){showToast(e.message)}
    });
  }catch(e){showToast(e.message)}
});