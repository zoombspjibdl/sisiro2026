(function () {
  'use strict';

  const POLL_INTERVAL = 30000; // 30 detik

  const style = document.createElement('style');
  style.textContent = `
    #adminNotifBell {
      position: fixed;
      bottom: 28px;
      right: 28px;
      z-index: 9999;
      display: flex;
      flex-direction: column;
      align-items: flex-end;
      gap: 10px;
    }
    #adminNotifBtn {
      width: 52px; height: 52px;
      border-radius: 50%;
      background: linear-gradient(135deg, #1d4ed8, #2563eb);
      border: none;
      cursor: pointer;
      display: flex; align-items: center; justify-content: center;
      font-size: 22px;
      box-shadow: 0 4px 16px rgba(29,78,216,0.4);
      transition: transform 0.15s, box-shadow 0.15s;
      position: relative;
    }
    #adminNotifBtn:hover {
      transform: scale(1.08);
      box-shadow: 0 6px 24px rgba(29,78,216,0.5);
    }
    #adminNotifCount {
      position: absolute;
      top: 2px; right: 2px;
      background: #ef4444;
      color: #fff;
      font-size: 10px;
      font-weight: 700;
      min-width: 18px; height: 18px;
      border-radius: 9px;
      display: flex; align-items: center; justify-content: center;
      padding: 0 4px;
      border: 2px solid #fff;
      animation: notifPop 0.3s cubic-bezier(.34,1.56,.64,1);
    }
    @keyframes notifPop {
      from { transform: scale(0); }
      to   { transform: scale(1); }
    }
    #adminNotifPanel {
      display: none;
      width: 320px;
      background: #fff;
      border-radius: 16px;
      box-shadow: 0 8px 40px rgba(0,0,0,0.18);
      overflow: hidden;
      animation: panelIn 0.18s ease;
    }
    @keyframes panelIn {
      from { opacity: 0; transform: translateY(10px) scale(0.97); }
      to   { opacity: 1; transform: translateY(0) scale(1); }
    }
    #adminNotifPanel.open { display: block; }
    .an-header {
      padding: 14px 18px;
      background: linear-gradient(135deg, #1d4ed8, #2563eb);
      color: #fff;
      font-size: 13px;
      font-weight: 600;
      display: flex;
      align-items: center;
      justify-content: space-between;
    }
    .an-header span { opacity: 0.8; font-size: 12px; font-weight: 400; }
    .an-list { max-height: 360px; overflow-y: auto; }
    .an-item {
      display: flex;
      align-items: flex-start;
      gap: 12px;
      padding: 13px 16px;
      border-bottom: 1px solid #f1f5f9;
      cursor: pointer;
      text-decoration: none;
      transition: background 0.12s;
    }
    .an-item:last-child { border-bottom: none; }
    .an-item:hover { background: #f8fafc; }
    .an-icon {
      width: 36px; height: 36px;
      border-radius: 10px;
      display: flex; align-items: center; justify-content: center;
      font-size: 17px;
      flex-shrink: 0;
    }
    .an-body { flex: 1; min-width: 0; }
    .an-title { font-size: 13px; font-weight: 600; color: #1e293b; margin-bottom: 2px; }
    .an-pesan { font-size: 12px; color: #64748b; line-height: 1.5; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .an-empty { padding: 28px 16px; text-align: center; color: #94a3b8; font-size: 13px; }
    .an-empty-icon { font-size: 28px; margin-bottom: 6px; }
  `;
  document.head.appendChild(style);

  // Buat elemen
  const wrapper = document.createElement('div');
  wrapper.id = 'adminNotifBell';

  const panel = document.createElement('div');
  panel.id = 'adminNotifPanel';
  panel.innerHTML = `
    <div class="an-header">🔔 Notifikasi <span id="anCountLabel"></span></div>
    <div class="an-list" id="anList"><div class="an-empty"><div class="an-empty-icon">🔕</div>Memuat...</div></div>
  `;

  const btn = document.createElement('button');
  btn.id = 'adminNotifBtn';
  btn.title = 'Notifikasi';
  btn.innerHTML = '🔔';

  wrapper.appendChild(panel);
  wrapper.appendChild(btn);
  document.body.appendChild(wrapper);

  btn.addEventListener('click', function (e) {
    e.stopPropagation();
    panel.classList.toggle('open');
    if (panel.classList.contains('open')) fetchNotif();
  });

  document.addEventListener('click', function (e) {
    if (!wrapper.contains(e.target)) panel.classList.remove('open');
  });

  function fetchNotif() {
    fetch('/api/notif-admin/', { credentials: 'same-origin' })
      .then(r => r.json())
      .then(data => renderNotif(data))
      .catch(() => {});
  }

  function renderNotif(data) {
    const list = document.getElementById('anList');
    const countLabel = document.getElementById('anCountLabel');
    const count = data.count || 0;

    // Update badge
    let badge = document.getElementById('adminNotifCount');
    if (count > 0) {
      if (!badge) {
        badge = document.createElement('span');
        badge.id = 'adminNotifCount';
        btn.appendChild(badge);
      }
      badge.textContent = count;
    } else if (badge) {
      badge.remove();
    }

    countLabel.textContent = count > 0 ? `${count} baru` : '';

    if (!data.notifikasi || data.notifikasi.length === 0) {
      list.innerHTML = '<div class="an-empty"><div class="an-empty-icon">🔕</div>Tidak ada notifikasi baru</div>';
      return;
    }

    list.innerHTML = data.notifikasi.map(n => `
      <a class="an-item" href="${n.url}">
        <div class="an-icon" style="background:${n.warna}1a;">${n.icon}</div>
        <div class="an-body">
          <div class="an-title">${n.judul}</div>
          <div class="an-pesan">${n.pesan}</div>
        </div>
      </a>
    `).join('');
  }

  // Poll otomatis
  fetchNotif();
  setInterval(fetchNotif, POLL_INTERVAL);

})();
