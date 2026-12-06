/* Expense Dashboard — vault and lock screen for the self-hosted (GitHub Pages) build.
   Everything the dashboard stores is encrypted in this browser with AES-256-GCM.
   The key is derived from the passphrase with PBKDF2-SHA256 (600,000 iterations, random salt)
   and only ever lives in memory as a non-extractable CryptoKey. Nothing is sent to any server. */
(() => {
  'use strict';
  if (window.top !== window.self) { document.documentElement.style.display = 'none'; try { window.top.location = window.self.location; } catch (e) {} return; }

  const VAULT = 'expense-dash-vault', LOCKMIN = 'expense-dash-lockmin', FAILS = 'expense-dash-fails';
  const ITER = 600000, MIN_LEN = 10;
  const te = new TextEncoder(), td = new TextDecoder();
  const $ = s => document.querySelector(s);
  const b64 = buf => { const u = new Uint8Array(buf); let s = ''; for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000)); return btoa(s); };
  const ub64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
  const ls = { get: k => { try { return localStorage.getItem(k); } catch (e) { return null; } }, set: (k, v) => { localStorage.setItem(k, v); }, del: k => { try { localStorage.removeItem(k); } catch (e) {} } };

  async function derive(pass, salt, iter) {
    const base = await crypto.subtle.importKey('raw', te.encode(pass.normalize('NFKC')), 'PBKDF2', false, ['deriveKey']);
    return crypto.subtle.deriveKey({ name: 'PBKDF2', salt, iterations: iter, hash: 'SHA-256' }, base, { name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt']);
  }
  async function seal(key, salt, iter, obj) {
    const iv = crypto.getRandomValues(new Uint8Array(12));
    const ct = await crypto.subtle.encrypt({ name: 'AES-GCM', iv, additionalData: te.encode('expense-dash:v1') }, key, te.encode(JSON.stringify(obj)));
    return { app: 'expense-dashboard', v: 1, kdf: 'PBKDF2-SHA256', iter, salt: b64(salt), iv: b64(iv), ct: b64(ct), saved: new Date().toISOString() };
  }
  async function unseal(key, blob) {
    const pt = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: ub64(blob.iv), additionalData: te.encode('expense-dash:v1') }, key, ub64(blob.ct));
    return JSON.parse(td.decode(pt));
  }
  const validBlob = b => b && b.app === 'expense-dashboard' && b.v === 1 && typeof b.salt === 'string' && typeof b.iv === 'string' && typeof b.ct === 'string' && Number.isInteger(b.iter) && b.iter >= 100000 && b.iter <= 10000000;
  const readVault = () => { try { const b = JSON.parse(ls.get(VAULT) || 'null'); return validBlob(b) ? b : null; } catch (e) { return null; } };

  let key = null, salt = null, iter = ITER, writing = Promise.resolve();

  /* API used by the dashboard */
  window.__secure = {
    save(obj) {
      if (!key) return Promise.reject(new Error('locked'));
      writing = writing.then(async () => { const blob = await seal(key, salt, iter, obj); ls.set(VAULT, JSON.stringify(blob)); }).catch(e => { throw e; });
      return writing;
    },
    lock: () => lockNow(),
    backup: () => { const raw = ls.get(VAULT); if (!raw) return null; return raw; },
    openSettings: () => openSettings()
  };

  /* ---------- lock screen ---------- */
  const strength = p => { let s = 0; if (p.length >= MIN_LEN) s++; if (p.length >= 16) s++; if (/[a-z]/.test(p) && /[A-Z]/.test(p)) s++; if (/\d/.test(p)) s++; if (/[^A-Za-z0-9]/.test(p)) s++; return Math.min(4, s); };
  const SL = ['Too short', 'Weak', 'Fair', 'Good', 'Strong'];
  function failState() { try { return JSON.parse(ls.get(FAILS) || '{"n":0,"t":0}'); } catch (e) { return { n: 0, t: 0 }; } }
  function waitMs() { const f = failState(); if (f.n < 5) return 0; return Math.max(0, f.t + Math.min(15 * 60000, 30000 * 2 ** (f.n - 5)) - Date.now()); }

  function show(mode) {
    const L = $('#lock'); L.hidden = false; document.body.classList.add('locked');
    $('#lkSetup').hidden = mode !== 'setup'; $('#lkUnlock').hidden = mode !== 'unlock';
    $('#lkMsg').textContent = ''; $('#lkMsg').className = 'lkmsg';
    const f = mode === 'setup' ? $('#lkNew') : $('#lkPass'); f.value = ''; setTimeout(() => f.focus(), 20);
  }
  function msg(t, err) { const m = $('#lkMsg'); m.textContent = t; m.className = 'lkmsg' + (err ? ' err' : ''); }
  function busy(b, label) { document.querySelectorAll('#lock button').forEach(x => x.disabled = b); if (label) msg(label); }

  async function start(data) {
    ls.del(FAILS);
    $('#lock').hidden = true; document.body.classList.remove('locked');
    window.__unlocked = data || null;
    armAutoLock();
    if (typeof window.__boot === 'function') window.__boot();
  }

  async function doUnlock(e) {
    e.preventDefault();
    const w = waitMs(); if (w) { msg(`Too many wrong attempts. Try again in ${Math.ceil(w / 1000)} seconds.`, 1); return; }
    const pass = $('#lkPass').value; if (!pass) return;
    const blob = readVault(); if (!blob) { show('setup'); return; }
    busy(true, 'Unlocking…');
    try {
      const s = ub64(blob.salt); const k = await derive(pass, s, blob.iter); const data = await unseal(k, blob);
      key = k; salt = s; iter = blob.iter; $('#lkPass').value = '';
      busy(false); await start(data);
      if (blob.iter < ITER) { iter = ITER; salt = crypto.getRandomValues(new Uint8Array(16)); key = await derive(pass, salt, iter); window.__secure.save(data); }
    } catch (err) {
      const f = failState(); f.n++; f.t = Date.now(); ls.set(FAILS, JSON.stringify(f));
      busy(false); msg(f.n >= 5 ? `Wrong passphrase. Locked for ${Math.ceil(waitMs() / 1000)} seconds.` : 'Wrong passphrase. Check caps lock and try again.', 1);
      $('#lkPass').select();
    }
  }

  async function doSetup(e) {
    e.preventDefault();
    const p = $('#lkNew').value, c = $('#lkConf').value;
    if (p.length < MIN_LEN) { msg(`Use at least ${MIN_LEN} characters. A short sentence works well.`, 1); return; }
    if (p !== c) { msg("The two passphrases don't match.", 1); $('#lkConf').focus(); return; }
    busy(true, 'Setting up encryption…');
    salt = crypto.getRandomValues(new Uint8Array(16)); iter = ITER; key = await derive(p, salt, iter);
    $('#lkNew').value = ''; $('#lkConf').value = '';
    await window.__secure.save({});
    busy(false); await start(null);
  }

  async function restoreFile(file) {
    let blob; try { blob = JSON.parse(await file.text()); } catch (e) { blob = null; }
    if (!validBlob(blob)) { msg("That file isn't an Expense Dashboard backup.", 1); return; }
    ls.set(VAULT, JSON.stringify(blob)); key = null;
    show('unlock'); msg('Backup loaded. Enter the passphrase it was made with.');
  }

  function erase() {
    ls.del(VAULT); ls.del(FAILS); key = null; window.location.reload();
  }

  async function lockNow() {
    try { if (typeof window.__appFlush === 'function') await window.__appFlush(); await writing; } catch (e) {}
    key = null; window.location.reload();
  }

  /* ---------- auto-lock ---------- */
  let last = Date.now(), hiddenAt = 0, timer = null;
  const lockMin = () => { const v = +ls.get(LOCKMIN); return v > 0 ? v : 10; };
  function armAutoLock() {
    const touch = () => { last = Date.now(); };
    ['pointerdown', 'keydown', 'wheel', 'touchstart'].forEach(ev => addEventListener(ev, touch, { passive: true }));
    document.addEventListener('visibilitychange', () => { if (document.hidden) hiddenAt = Date.now(); else if (hiddenAt && Date.now() - hiddenAt > lockMin() * 60000) lockNow(); });
    clearInterval(timer); timer = setInterval(() => { if (Date.now() - last > lockMin() * 60000) lockNow(); }, 15000);
  }

  /* ---------- security settings (inside the app) ---------- */
  function openSettings() {
    const d = $('#secDlg'); $('#secMin').value = String(lockMin()); $('#secMsg').textContent = ''; $('#secCur').value = ''; $('#secNew').value = ''; $('#secConf').value = ''; $('#secErase').value = '';
    const b = readVault(); $('#secInfo').textContent = b ? `Encrypted with AES-256-GCM. Key derived with PBKDF2-SHA256, ${b.iter.toLocaleString('en-US')} iterations. Last saved ${new Date(b.saved).toLocaleString()}.` : '';
    try { d.showModal(); } catch (e) { d.setAttribute('open', ''); }
  }
  const smsg = (t, err) => { const m = $('#secMsg'); m.textContent = t; m.className = 'lkmsg' + (err ? ' err' : ''); };

  async function changePass(e) {
    e.preventDefault();
    const cur = $('#secCur').value, p = $('#secNew').value, c = $('#secConf').value;
    if (p.length < MIN_LEN) { smsg(`New passphrase needs at least ${MIN_LEN} characters.`, 1); return; }
    if (p !== c) { smsg("The new passphrases don't match.", 1); return; }
    smsg('Checking…');
    const blob = readVault();
    try { const k = await derive(cur, ub64(blob.salt), blob.iter); const data = await unseal(k, blob);
      salt = crypto.getRandomValues(new Uint8Array(16)); iter = ITER; key = await derive(p, salt, iter);
      await window.__secure.save(data); $('#secCur').value = $('#secNew').value = $('#secConf').value = '';
      smsg('Passphrase changed. Make a new backup — older backups still use the old passphrase.');
    } catch (err) { smsg('Current passphrase is wrong.', 1); }
  }

  function download(name, text) {
    const url = URL.createObjectURL(new Blob([text], { type: 'application/json' }));
    const a = document.createElement('a'); a.href = url; a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 2000);
  }

  /* ---------- wire up ---------- */
  document.addEventListener('DOMContentLoaded', () => {
    $('#lkUnlock').addEventListener('submit', doUnlock);
    $('#lkSetup').addEventListener('submit', doSetup);
    $('#lkNew').addEventListener('input', () => { const p = $('#lkNew').value, s = p.length < MIN_LEN ? 0 : strength(p); $('#lkStr').textContent = p ? 'Strength: ' + SL[s] : ''; $('#lkBar').style.width = (p ? (s + 1) * 20 : 0) + '%'; $('#lkBar').style.background = s < 2 ? 'var(--redF)' : s < 3 ? 'var(--ambF)' : 'var(--grnF)'; });
    document.querySelectorAll('[data-show-pass]').forEach(b => b.addEventListener('click', () => { const i = document.getElementById(b.dataset.showPass); const on = i.type === 'password'; i.type = on ? 'text' : 'password'; b.textContent = on ? 'Hide' : 'Show'; b.setAttribute('aria-pressed', String(on)); }));
    $('#lkRestoreBtn').addEventListener('click', () => $('#lkRestore').click());
    $('#lkRestoreBtn2').addEventListener('click', () => $('#lkRestore').click());
    $('#lkRestore').addEventListener('change', e => { const f = e.target.files[0]; e.target.value = ''; if (f) restoreFile(f); });
    $('#lkForgot').addEventListener('click', () => { $('#lkEraseBox').hidden = !$('#lkEraseBox').hidden; if (!$('#lkEraseBox').hidden) $('#lkEraseTxt').focus(); });
    $('#lkEraseGo').addEventListener('click', () => { if ($('#lkEraseTxt').value.trim().toUpperCase() === 'ERASE') erase(); else msg('Type ERASE to confirm.', 1); });

    $('#secForm').addEventListener('submit', changePass);
    $('#secMin').addEventListener('change', e => { ls.set(LOCKMIN, e.target.value); smsg(`Locks after ${e.target.value} minutes without activity.`); });
    $('#secBackup').addEventListener('click', async () => { try { if (window.__appFlush) await window.__appFlush(); await writing; } catch (e) {} const raw = window.__secure.backup(); if (!raw) { smsg('Nothing to back up yet.', 1); return; } download(`expense-backup-${new Date().toISOString().slice(0, 10)}.json`, raw); smsg('Encrypted backup downloaded. It opens only with your current passphrase.'); });
    $('#secRestoreBtn').addEventListener('click', () => $('#secRestore').click());
    $('#secRestore').addEventListener('change', async e => { const f = e.target.files[0]; e.target.value = ''; if (!f) return; let b; try { b = JSON.parse(await f.text()); } catch (x) { b = null; } if (!validBlob(b)) { smsg("That file isn't an Expense Dashboard backup.", 1); return; } ls.set(VAULT, JSON.stringify(b)); key = null; window.location.reload(); });
    $('#secEraseGo').addEventListener('click', () => { if ($('#secErase').value.trim().toUpperCase() === 'ERASE') erase(); else smsg('Type ERASE to confirm.', 1); });
    document.querySelectorAll('[data-lock]').forEach(b => b.addEventListener('click', lockNow));
    document.querySelectorAll('[data-security]').forEach(b => b.addEventListener('click', openSettings));

    if (!window.crypto || !crypto.subtle) { show('unlock'); msg('This browser cannot encrypt data (it needs a secure https page). Open the dashboard from its https:// address.', 1); document.querySelectorAll('#lock button,#lock input').forEach(x => x.disabled = true); return; }
    show(readVault() ? 'unlock' : 'setup');
  });
})();
