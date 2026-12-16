$(async function(){
  const status=$('#mapStatus');
  try {
    const result=await api('/api/map/restaurants');
    const map=L.map('restaurantMap').setView([24.1477,120.6736],11);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'&copy; OpenStreetMap'}).addTo(map);
    if(result.items.length){
      const bounds=[];
      result.items.forEach(r=>{
        const point=[r.latitude,r.longitude];
        bounds.push(point);
        const name=$('<div>').text(r.name||'').html();
        const addr=$('<div>').text(r.address||r.area||'').html();
        const diet=$('<div>').text(r.diet||'').html();
        const targetUrl = `https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(`${r.latitude},${r.longitude}`)}`;
        L.marker(point).addTo(map).bindPopup(
          `<strong>${name}</strong><br>${addr}<br>${diet}<br><a href="${targetUrl}" target="_blank" rel="noopener noreferrer">在 Google 地圖查看</a>`
        );
      });
      map.fitBounds(bounds,{padding:[30,30],maxZoom:15});
      status.text(`目前顯示 ${result.count} 間已設定座標的合作店家。`);
    } else {
      status.text(result.message+' 目前沒有可顯示的店家位置。');
    }
  } catch(e){
    status.text('地圖載入失敗：'+e.message);
  }
  try {
    const data=await api('/api/leaderboard');
    $('#leaderboardRows').html(data.items.length?data.items.map(x=>`<tr><td>${x.rank}</td><td>${$('<div>').text(x.name).html()}</td><td class="text-end fw-bold text-success">${x.points}</td></tr>`).join(''):'<tr><td colspan="3" class="text-center muted">目前還沒有排行榜資料</td></tr>');
  }catch(e){
    $('#leaderboardRows').html('<tr><td colspan="3">排行榜暫時無法載入</td></tr>');
  }
});