/* ============================================================
   guard.js (maintenance.js) — Arizona Faraway — 26
   Техрежим + Баннеры
   ============================================================ */
(function () {
  'use strict';

  var API_BASE = "https://azfw26-api.eduardusmaker.workers.dev";
  var isMaintPage = location.pathname.includes('maintenance.html');

  // ==========================================
  // 1. СИСТЕМА ТЕХ.РЕЖИМА
  // ==========================================
  
  // Если мы УЖЕ на заглушке — стоп, никаких редиректов! (Защита от петли)
  if (isMaintPage) return;

  var isAdmin = localStorage.getItem('azfw26_admin_token') !== null;

  if (isAdmin) {
    // Админ: показываем плашку сверху и НЕ редиректим
    showAdminBar();
  } else {
    // Обычный юзер: проверяем, включен ли тех.режим
    fetch(API_BASE + '/api/site?t=' + Date.now(), { cache: 'no-cache' })
      .then(r => r.json())
      .then(data => {
        if (data && data.maintenance) {
          window.location.replace('maintenance.html');
        }
      }).catch(() => {});
  }

  function showAdminBar() {
    if (document.getElementById('azfw-admin-bar')) return;
    var bar = document.createElement('div');
    bar.id = 'azfw-admin-bar';
    bar.style.cssText = 'position:fixed;top:0;left:0;right:0;z-index:999999;background:linear-gradient(90deg, #ef4444, #b91c1c);color:#fff;padding:10px 20px;display:flex;align-items:center;justify-content:center;font-family:sans-serif;font-size:13px;font-weight:bold;box-shadow:0 4px 15px rgba(0,0,0,0.5);';
    bar.innerHTML = '🚨 ВКЛЮЧЕН ТЕХ.РЕЖИМ! Обычные пользователи видят заглушку. <a href="admin.html" style="background:#fff;color:#b91c1c;padding:4px 10px;border-radius:5px;text-decoration:none;margin-left:15px;">В админку</a>';
    document.body.prepend(bar);
    document.body.style.marginTop = '40px';
  }

  // ==========================================
  // 2. ГЛОБАЛЬНЫЙ БАННЕР
  // ==========================================
  setTimeout(() => {
    fetch(API_BASE + '/api/site/banner?t=' + Date.now(), { cache: 'no-cache' })
      .then(r => r.json())
      .then(data => {
        if (!data || !data.active) return;
        
        // Проверка кулдауна
        var lastSeen = localStorage.getItem('azfw_last_banner_time');
        var cooldownMs = (data.cooldown || 30) * 60 * 1000;
        if (lastSeen && (Date.now() - parseInt(lastSeen) < cooldownMs)) return;

        showBanner(data);
      }).catch(() => {});
  }, 1000); // Небольшая задержка, чтобы не мешать загрузке сайта

  function showBanner(data) {
    if (document.getElementById('azfw-global-banner')) return;
    var delay = data.delay || 5;
    
    var overlay = document.createElement('div');
    overlay.id = 'azfw-global-banner';
    overlay.style.cssText = 'position:fixed;inset:0;z-index:999998;background:rgba(0,0,0,0.7);backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);display:flex;align-items:center;justify-content:center;padding:20px;opacity:0;transition:opacity 0.3s;';

    overlay.innerHTML = `
      <div style="background:#121622;border:1px solid #293146;border-radius:20px;max-width:500px;width:100%;padding:30px;text-align:center;position:relative;box-shadow:0 20px 50px rgba(0,0,0,0.8);transform:scale(0.9);transition:transform 0.3s;font-family:'Inter',sans-serif;">
        <button id="azfw-banner-close" style="position:absolute;top:15px;right:15px;background:none;border:none;color:#929bb2;font-size:24px;cursor:not-allowed;opacity:0.3;" disabled>×</button>
        ${data.image ? `<img src="${data.image}" style="width:100%;height:180px;object-fit:cover;border-radius:12px;margin-bottom:20px;">` : ''}
        <h2 style="color:#eef2ff;margin:0 0 10px;font-size:22px;">${data.title || 'Объявление'}</h2>
        <p style="color:#929bb2;margin:0;font-size:15px;line-height:1.5;">${data.text || ''}</p>
        <div id="azfw-banner-timer" style="margin-top:20px;font-size:13px;color:#8b7cff;font-weight:bold;">Закрыть можно через ${delay} сек.</div>
      </div>
    `;

    document.body.appendChild(overlay);
    setTimeout(() => { overlay.style.opacity = '1'; overlay.querySelector('div').style.transform = 'scale(1)'; }, 10);

    var closeBtn = document.getElementById('azfw-banner-close');
    var timerText = document.getElementById('azfw-banner-timer');
    var timeLeft = delay;

    var interval = setInterval(() => {
      timeLeft--;
      if (timeLeft <= 0) {
        clearInterval(interval);
        closeBtn.disabled = false;
        closeBtn.style.cursor = 'pointer';
        closeBtn.style.opacity = '1';
        timerText.style.display = 'none';
      } else {
        timerText.textContent = `Закрыть можно через ${timeLeft} сек.`;
      }
    }, 1000);

    closeBtn.addEventListener('click', () => {
      if (closeBtn.disabled) return;
      overlay.style.opacity = '0';
      overlay.querySelector('div').style.transform = 'scale(0.9)';
      localStorage.setItem('azfw_last_banner_time', Date.now().toString());
      setTimeout(() => overlay.remove(), 300);
    });
  }
})();