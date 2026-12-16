$(async function () {
  let weeklyChart, impactChart;

  const leafBadgePlugin = {
    id: 'leafBadgePlugin',
    afterDatasetsDraw(chart) {
      if (chart.config.type !== 'doughnut') return;
      const { ctx } = chart;
      const meta = chart.getDatasetMeta(0);
      if (!meta || !meta.data || !meta.data.length) return;

      const values = chart.data.datasets[0].data || [];
      const total = values.reduce((a, b) => a + Number(b || 0), 0);
      if (total <= 0) return;

      const drawRoundRect = (x, y, w, h, r) => {
        const radius = Math.min(r, w / 2, h / 2);
        ctx.beginPath();
        ctx.moveTo(x + radius, y);
        ctx.arcTo(x + w, y, x + w, y + h, radius);
        ctx.arcTo(x + w, y + h, x, y + h, radius);
        ctx.arcTo(x, y + h, x, y, radius);
        ctx.arcTo(x, y, x + w, y, radius);
        ctx.closePath();
      };

      const drawSprout = (x, y, color, scale = 1) => {
        ctx.save();
        ctx.translate(x, y);
        ctx.scale(scale, scale);
        ctx.strokeStyle = color;
        ctx.fillStyle = color;
        ctx.lineWidth = 2.2;
        ctx.lineCap = 'round';
        ctx.beginPath();
        ctx.moveTo(0, 8);
        ctx.lineTo(0, -2);
        ctx.stroke();
        ctx.beginPath();
        ctx.ellipse(-6, -4, 6, 3.2, -0.45, 0, Math.PI * 2);
        ctx.fill();
        ctx.beginPath();
        ctx.ellipse(6, -4, 6, 3.2, 0.45, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      };

      const drawPill = (x, y, text, align = 'center') => {
        ctx.save();
        ctx.font = '700 11px "Noto Sans TC", sans-serif';
        const padX = 9;
        const w = ctx.measureText(text).width + padX * 2;
        const h = 22;
        let boxX = x - w / 2;
        if (align === 'left') boxX = x;
        if (align === 'right') boxX = x - w;
        const boxY = y - h / 2;

        ctx.shadowColor = 'rgba(32, 59, 37, 0.12)';
        ctx.shadowBlur = 6;
        ctx.shadowOffsetY = 2;
        ctx.fillStyle = '#ffffff';
        ctx.strokeStyle = '#dce8d8';
        ctx.lineWidth = 1;
        drawRoundRect(boxX, boxY, w, h, 7);
        ctx.fill();

        ctx.shadowColor = 'transparent';
        ctx.stroke();

        ctx.fillStyle = '#3b5940';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(text, boxX + w / 2, y + 0.5);
        ctx.restore();
      };

      meta.data.forEach((arc, idx) => {
        const val = Number(values[idx] || 0);
        if (val <= 0) return;

        const angle = (arc.startAngle + arc.endAngle) / 2;
        const midR = (arc.innerRadius + arc.outerRadius) / 2;
        const sx = arc.x + Math.cos(angle) * midR;
        const sy = arc.y + Math.sin(angle) * midR;
        const isPlastic = idx === 0;

        drawSprout(sx, sy, isPlastic ? 'rgba(255,255,255,0.78)' : '#8cb88e', 1.15);

        if (idx === 0 || idx === 1) {
          const lx = arc.x + Math.cos(angle) * (arc.outerRadius + 24);
          const ly = arc.y + Math.sin(angle) * (arc.outerRadius + 18);
          const align =
            Math.cos(angle) > 0.25 ? 'left' : Math.cos(angle) < -0.25 ? 'right' : 'center';
          drawPill(lx, ly, isPlastic ? '已減少塑膠' : '持續努力', align);
        }
      });
    }
  };

  function buildImpactData(plastic) {
    const p = Math.max(Number(plastic || 0), 0);
    const rem = Math.max(30 - p, 2);
    return {
      labels: ['已減少塑膠', '持續努力', '持續努力'],
      values: [p, rem * 0.55, rem * 0.45]
    };
  }

  async function refresh() {
    const d = await api('/api/dashboard');
    const s = d.stats;
    $('#points').text(`${s.points} 點`);
    $('#checkins').text(`${s.checkins} 次`);
    $('#co2').text(`${s.co2} kg`);
    $('#plastic').text(`${s.plastic} 個`);
    $('#badges').text(`${s.badges} 枚`);
    $('#todayCalories').text(`${s.today_calories || 0} kcal`);
    $('#todayProtein').text(`${Number(s.today_protein || 0).toFixed(1)} g`);
    $('#todayMeals').text(`${s.today_meals || 0} 筆`);

    const imp = buildImpactData(s.plastic);

    if (!weeklyChart) {
      weeklyChart = new Chart(document.getElementById('weeklyChart'), {
        type: 'bar',
        data: {
          labels: ['一', '二', '三', '四', '五', '六', '日'],
          datasets: [{
            label: '打卡次數',
            data: d.weekly,
            backgroundColor: '#5da662',
            borderRadius: 8
          }]
        },
        options: {
          responsive: true,
          plugins: { legend: { display: false } },
          scales: { y: { beginAtZero: true, ticks: { precision: 0 } } }
        }
      });

      impactChart = new Chart(document.getElementById('impactChart'), {
        type: 'doughnut',
        data: {
          labels: imp.labels,
          datasets: [{
            data: imp.values,
            backgroundColor: ['#3d8c46', '#e4efe0', '#eaf3e6'],
            borderColor: '#ffffff',
            borderWidth: 3
          }]
        },
        options: {
          responsive: true,
          cutout: '50%',
          layout: { padding: { top: 24, bottom: 24, left: 36, right: 36 } },
          plugins: {
            legend: { display: false },
            tooltip: {
              callbacks: {
                label(ctx) {
                  const lbl = ctx.label || '';
                  const v = ctx.parsed;
                  return `${lbl}：${v}`;
                }
              }
            }
          }
        },
        plugins: [leafBadgePlugin]
      });
    } else {
      weeklyChart.data.datasets[0].data = d.weekly;
      weeklyChart.update();
      impactChart.data.labels = imp.labels;
      impactChart.data.datasets[0].data = imp.values;
      impactChart.update();
    }
  }

  async function loadRedemptions() {
    try {
      const r = await api('/api/my-redemptions');
      $('#myRedemptionRows').html(
        r.items
          .map(
            (x) =>
              `<tr><td>${$('<div>').text(x.coupon_name || '').html()}</td><td><code>${$('<div>').text(x.code || '').html()}</code></td><td>${x.status === 'redeemed' ? '已核銷' : '待使用'}</td><td>${$('<div>').text((x.created_at || '').replace('T', ' ')).html()}</td></tr>`
          )
          .join('') || '<tr><td colspan="4" class="muted text-center">尚無兌換紀錄</td></tr>'
      );
    } catch (e) {
      showToast(e.message);
    }
  }

  try {
    await refresh();
    await loadRedemptions();
    setInterval(() => {
      refresh().catch((e) => showToast(e.message));
      loadRedemptions();
    }, 30000);
  } catch (e) {
    showToast(e.message);
  }
});