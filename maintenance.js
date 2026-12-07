/* ============================================================
   guard.js (maintenance.js) — Arizona Faraway — 26
   Система тех.режима и глобальных баннеров.
   ============================================================ */
(function () {
  'use strict';

  var API_BASE = "https://azfw26-api.eduardusmaker.workers.dev";
  var isAdminPage = /admin\.html?$/.test(location.pathname);
  var isMaintPage = /maintenance\.html?$/.test(location.pathname);

  // ==========================================
  // 1. ПРОВЕРКА ТЕХ.РЕЖИМА
  // ==========================================
  function checkMaintenance() {
    if (isAdminPage || isMaintPage) return;

    fetch(API_BASE + '/api/site?t=' + Date.now(), { cache: 'no-cache' })
      .then(r => r.ok ? r.json() : null)
      .then(data => {
        if (!data || !data.maintenance) return;

        // Проверяем, админ ли это
        var isAdmin = localStorage.getItem('azfw26_admin_token') !== null;

        if (isAdmin) {
          // Админ: показываем красную плашку
          showAdminBar();
        } else {
          // Обычный юзер: жесткий редирект
          window.location.href = 'maintenance.html';
        }
      })
      .catch(() => { /* Если API упал, не трогаем сайт */ });
  }

  function showAdminBar() {
    if (document.getElementById('azfw-admin-bar')) return;
    
    var bar = document.createElement('div');
    bar.id = 'azfw-admin-bar';
    bar.style.cssText = 'position:fixed;top:0;left:0;right:0;z-index:999999;background:linear-gradient(90deg, #ef4444, #b91c1c);color:#fff;padding:12px 20px;display:flex;align-items:center;justify-content:center;font-family:sans-serif;font-size:14px;font-weight:bold;box-shadow:0 4px 15px rgba(0,0,0,0.5);';
    bar.innerHTML = '🚨 <span style="margin:0 10px">ВНИМАНИЕ: ВКЛЮЧЕН ТЕХ.РЕЖИМ! Обычные пользователи видят заглушку.</span> <a href="admin.html" style="background:#fff;color:#b91c1c;padding:4px 10px;border-radius:5px;text-decoration:none;">В админку</a>';
    
    document.body.prepend(bar);
    document.body.style.marginTop = '50px'; // Сдвигаем контент
  }

  // ==========================================
  // 2. ГЛОБАЛЬНЫЙ БАННЕР
  // ==========================================
  function checkBanner() {
    if (isAdminPage || isMaintPage) return;

    // Проверяем кулдаун (когда пользователь последний раз видел баннер)
    var lastSeen = localStorage.getItem('azfw_last_banner_time');
    var now = Date.now();

    fetch(API_BASE + '/api/site/banner?t=' + Date.now(), { cache: 'no-cache' })
      .then(r => r.ok ? r.json() : null)
      .then(data => {
        if (!data || !data.active) return;
        
        var cooldownMs = (data.cooldown || 30) * 60 * 1000;
        if (lastSeen && (now - parseInt(lastSeen) < cooldownMs)) {
          return; // Еще рано показывать
        }

        showBanner(data);
      }).catch(() => {});
  }

  function showBanner(data) {
    if (document.getElementById('azfw-global-banner')) return;

    var delay = data.delay || 5; // Секунд до закрытия
    var overlay = document.createElement('div');
    overlay.id = 'azfw-global-banner';
    overlay.style.cssText = 'position:fixed;inset:0;z-index:999998;background:rgba(0,0,0,0.6);backdrop-filter:blur(5px);-webkit-backdrop-filter:blur(5px);display:flex;align-items:center;justify-content:center;padding:20px;opacity:0;transition:opacity 0.3s;';

    var content = `
      <div style="background:#121622;border:1px solid #293146;border-radius:20px;max-width:500px;width:100%;padding:30px;text-align:center;position:relative;box-shadow:0 20px 50px rgba(0,0,0,0.8);transform:scale(0.9);transition:transform 0.3s;font-family:'Inter',sans-serif;">
        <button id="azfw-banner-close" style="position:absolute;top:15px;right:15px;background:none;border:none;color:#929bb2;font-size:24px;cursor:not-allowed;opacity:0.5;" disabled>×</button>
        ${data.image ? `<img src="${data.image}" style="width:100%;height:150px;object-fit:cover;border-radius:12px;margin-bottom:20px;">` : ''}
        <h2 style="color:#eef2ff;margin:0 0 10px;font-size:22px;">${data.title || 'Объявление'}</h2>
        <p style="color:#929bb2;margin:0;font-size:15px;line-height:1.5;">${data.text || ''}</p>
        <div id="azfw-banner-timer" style="margin-top:20px;font-size:12px;color:#8b7cff;font-weight:bold;">Закрыть можно через ${delay} сек.</div>
      </div>
    `;

    overlay.innerHTML = content;
    document.body.appendChild(overlay);

    // Плавное появление
    setTimeout(() => {
      overlay.style.opacity = '1';
      overlay.querySelector('div').style.transform = 'scale(1)';
    }, 10);

    // Таймер на закрытие
    var closeBtn = document.getElementById('azfw-banner-close');
    var timerText = document.getElementById('azfw-banner-timer');
    var timeLeft = delay;

    var timerInterval = setInterval(() => {
      timeLeft--;
      if (timeLeft <= 0) {
        clearInterval(timerInterval);
        closeBtn.disabled = false;
        closeBtn.style.cursor = 'pointer';
        closeBtn.style.opacity = '1';
        timerText.style.display = 'none';
      } else {
        timerText.textContent = `Закрыть можно через ${timeLeft} сек.`;
      }
    }, 1000);

    // Закрытие
    closeBtn.addEventListener('click', () => {
      if (closeBtn.disabled) return;
      
      overlay.style.opacity = '0';
      overlay.querySelector('div').style.transform = 'scale(0.9)';
      
      // Записываем время просмотра в localStorage
      localStorage.setItem('azfw_last_banner_time', Date.now().toString());

      setTimeout(() => overlay.remove(), 300);
    });
  }

  // Запуск после загрузки страницы
  window.addEventListener('DOMContentLoaded', () => {
    checkMaintenance();
    checkBanner();
  });

})();