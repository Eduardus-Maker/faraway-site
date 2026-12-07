/* ============================================================
   maintenance.js — Arizona Faraway — 26
   Полная версия: Тех.режим + Глобальные баннеры
   ============================================================ */
(function () {
  'use strict';

  var API_BASE = "https://azfw26-api.eduardusmaker.workers.dev";
  var STATUS_API = API_BASE + '/api/site';
  var BANNER_API = API_BASE + '/api/site/banner';
  
  var CACHE_TTL = 30 * 1000;
  var _cache = null;
  var _cacheAt = 0;

  // ==========================================
  // УТИЛИТЫ И ПРОВЕРКИ
  // ==========================================
  function isAdmin() {
    try {
      if (localStorage.getItem('azfw26_admin_token')) return true;
      var session = localStorage.getItem('azfw26_admin_session');
      if (session) {
        var s = JSON.parse(session);
        if (s && s.expires && s.expires > Date.now()) return true;
      }
    } catch (e) {}
    return false;
  }

  function isMaintenancePage() {
    return /maintenance\.html?$/.test(location.pathname);
  }
  
  function isAdminPage() {
    return /admin\.html?$/.test(location.pathname);
  }

  function escapeHtml(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (m) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m];
    });
  }

  // ==========================================
  // 1. ПЛАШКА ДЛЯ АДМИНА (Красная)
  // ==========================================
  function showAdminBar() {
    if (document.getElementById('azfw-admin-bar')) return;
    if (!document.body) return;

    var bar = document.createElement('div');
    bar.id = 'azfw-admin-bar';
    bar.style.cssText = 'position:fixed;top:0;left:0;right:0;z-index:999999;background:linear-gradient(90deg, #ef4444, #b91c1c);color:#fff;padding:12px 20px;display:flex;align-items:center;justify-content:center;font-family:sans-serif;font-size:14px;font-weight:600;box-shadow:0 4px 15px rgba(0,0,0,0.5);';
    bar.innerHTML = '🚨 <b>ВНИМАНИЕ: ВКЛЮЧЕН ТЕХ.РЕЖИМ!</b> Обычные пользователи видят заглушку. <a href="admin.html" style="background:#fff;color:#b91c1c;padding:4px 12px;border-radius:6px;text-decoration:none;margin-left:15px;font-weight:800;">В админку</a>';
    
    document.body.prepend(bar);
    document.body.style.marginTop = '50px'; // Сдвигаем контент вниз
  }

  function hideAdminBar() {
    var b = document.getElementById('azfw-admin-bar');
    if (b) b.remove();
    document.body.style.marginTop = '';
  }

  // ==========================================
  // 2. ГЛОБАЛЬНЫЙ БАННЕР (Всплывающий)
  // ==========================================
  function checkBanner() {
    if (isAdminPage() || isMaintenancePage()) return;

    fetch(BANNER_API + '?t=' + Date.now(), { cache: 'no-store' })
      .then(r => r.ok ? r.json() : null)
      .then(data => {
        if (!data || !data.active) return;
        
        var lastSeen = localStorage.getItem('azfw_last_banner_time');
        var cooldownMs = (data.cooldown || 30) * 60 * 1000;
        
        if (lastSeen && (Date.now() - parseInt(lastSeen) < cooldownMs)) return;

        showBanner(data);
      }).catch(() => {});
  }

  function showBanner(data) {
    if (document.getElementById('azfw-global-banner')) return;
    var delay = data.delay || 5;
    
    var overlay = document.createElement('div');
    overlay.id = 'azfw-global-banner';
    overlay.style.cssText = 'position:fixed;inset:0;z-index:999998;background:rgba(0,0,0,0.6);backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);display:flex;align-items:center;justify-content:center;padding:20px;opacity:0;transition:opacity 0.3s;';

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

  // ==========================================
  // 3. ПРОВЕРКА ТЕХ.РЕЖИМА
  // ==========================================
  function fetchState() {
    var now = Date.now();
    if (_cache && now - _cacheAt < CACHE_TTL) return Promise.resolve(_cache);

    return fetch(STATUS_API + '?t=' + now, { 
        cache: 'no-store',
        headers: { 'Cache-Control': 'no-cache' }
    })
    .then(function (r) { return r.ok ? r.json() : null; })
    .then(function (data) {
      if (data) { _cache = data; _cacheAt = now; return data; }
      return null;
    })
    .catch(function () { return null; });
  }

  function apply(state) {
    if (!state) return;

    var isMaint = false;
    if (state.maintenance === true) isMaint = true;
    else if (state.maintenance && typeof state.maintenance === 'object') {
      isMaint = !!state.maintenance.enabled;
    }

    var isAdminUser = isAdmin();
    var onMaint = isMaintenancePage();
    var onAdmin = isAdminPage();

    // Если мы на странице админки, мы вообще ничего не делаем и не редиректим
    if (onAdmin) {
      if (isMaint) showAdminBar();
      else hideAdminBar();
      return;
    }

    // Логика для обычных страниц
    if (isMaint) {
      if (isAdminUser) {
        // Админ видит сайт + плашку
        showAdminBar();
      } else {
        // Обычный юзер летит на заглушку (если он еще не там)
        if (!onMaint) {
          try { sessionStorage.setItem('azfw26_maint_from', location.pathname); } catch (e) {}
          location.replace('maintenance.html');
        }
      }
    } else {
      // Техрежим выключен
      hideAdminBar();
      if (onMaint && !isAdminUser) {
        // Если мы на заглушке, но техрежим выключили - кидаем на главную
        location.replace('index.html');
      }
    }
  }

  function check() {
    fetchState().then(apply).catch(function () { apply(null); });
  }

  // ==========================================
  // ЗАПУСК
  // ==========================================
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function() {
      check();
      checkBanner();
    });
  } else {
    check();
    checkBanner();
  }

  // Проверяем статус каждые 30 секунд
  setInterval(function () { _cacheAt = 0; check(); }, 30000);

})();