(() => {
  'use strict';

  const CONFIG = {
    // 'curated' = los 100 versículos de data/verses.json (recomendado para el tratado)
    // 'full'    = toda la Biblia (data/biblia.json). Se descarga en segundo plano: el primer
    //             versículo sale al instante del set curado y, al terminar, el sorteo usa toda la Biblia.
    mode: 'curated',
    dataUrl: 'data/verses.json',
    fullUrl: 'data/biblia.json',
    // En modo 'full' se sortean solo versículos de lectura cómoda (se omiten listas de nombres/genealogías).
    fullMinChars: 45,
    fullMaxChars: 320,
    // Opcional: JSON externo con el mismo formato que verses.json. Se MEZCLA con el local.
    remoteUrl: null,
    remoteTimeoutMs: 3500,
    historyKey: 'versiculo:historial:v1',
    historyMax: 30
  };

  // Para probar sin redeploy: https://tu-sitio/?m=full
  const MODE = new URLSearchParams(location.search).get('m') === 'full' ? 'full' : CONFIG.mode;

  const $ = (id) => document.getElementById(id);
  const els = { card: $('card'), text: $('text'), ref: $('ref'), next: $('next'), copy: $('copy'), status: $('status') };

  let verses = [];
  let version = '';
  let current = null;

  const store = {
    get() {
      try {
        const v = JSON.parse(localStorage.getItem(CONFIG.historyKey));
        return Array.isArray(v) ? v : [];
      } catch { return []; }
    },
    set(list) {
      try { localStorage.setItem(CONFIG.historyKey, JSON.stringify(list)); } catch { /* modo privado */ }
    }
  };

  const isValid = (v) => v && typeof v.id === 'string' && typeof v.ref === 'string' &&
    typeof v.text === 'string' && v.id && v.ref && v.text;

  function parse(data) {
    const list = Array.isArray(data) ? data : (data && data.verses);
    return { list: Array.isArray(list) ? list.filter(isValid) : [], version: (data && data.version) || '' };
  }

  function rand(n) {
    if (n <= 1) return 0;
    if (window.crypto && crypto.getRandomValues) {
      const maxUnbiased = Math.floor(0x100000000 / n) * n;
      const a = new Uint32Array(1);
      do { crypto.getRandomValues(a); } while (a[0] >= maxUnbiased);
      return a[0] % n;
    }
    return Math.floor(Math.random() * n);
  }

  function pick() {
    if (!verses.length) return null;
    const hist = store.get();
    const win = Math.min(CONFIG.historyMax, Math.floor(verses.length / 2));
    const recent = new Set(win > 0 ? hist.slice(-win) : []);
    if (current) recent.add(current.id);
    let pool = verses.filter((v) => !recent.has(v.id));
    if (!pool.length) pool = verses;
    const v = pool[rand(pool.length)];
    hist.push(v.id);
    store.set(hist.slice(-CONFIG.historyMax));
    return v;
  }

  function show(v) {
    current = v;
    els.text.textContent = v.text;
    els.ref.textContent = v.ref;
    els.card.classList.remove('in');
    void els.card.offsetWidth;
    els.card.classList.add('in');
  }

  function showError() {
    current = null;
    els.text.textContent = 'No se pudo cargar el versículo. Revisa tu conexión y toca «Otro».';
    els.ref.textContent = '';
  }

  async function loadLocal() {
    const r = await fetch(CONFIG.dataUrl);
    if (!r.ok) throw new Error('HTTP ' + r.status);
    const { list, version: ver } = parse(await r.json());
    if (!list.length) throw new Error('dataset vacío');
    verses = list;
    version = ver;
  }

  async function loadRemote() {
    if (!CONFIG.remoteUrl) return;
    const ctrl = new AbortController();
    const t = setTimeout(() => ctrl.abort(), CONFIG.remoteTimeoutMs);
    try {
      const r = await fetch(CONFIG.remoteUrl, { signal: ctrl.signal, mode: 'cors' });
      if (!r.ok) return;
      const { list } = parse(await r.json());
      const known = new Set(verses.map((v) => v.id));
      for (const v of list) if (!known.has(v.id)) verses.push(v);
    } catch { /* se ignora: queda el dataset local */ }
    finally { clearTimeout(t); }
  }

  // Heurística simple para saltar genealogías y listas de nombres.
  function readable(t) {
    if (t.length < CONFIG.fullMinChars || t.length > CONFIG.fullMaxChars) return false;
    if (/engendr/i.test(t)) return false;
    const w = t.split(/\s+/);
    if (w.length > 10) {
      const caps = w.slice(1).filter((x) => /^[A-ZÁÉÍÓÚÑ]/.test(x)).length;
      if (caps / w.length > 0.45) return false;
    }
    return true;
  }

  async function loadFull() {
    try {
      const r = await fetch(CONFIG.fullUrl);
      if (!r.ok) return;
      const data = await r.json();
      const out = [];
      for (const b of data.books) {
        b.c.forEach((chap, ci) => chap.forEach((t, vi) => {
          if (t && readable(t)) out.push({ id: `${b.id}.${ci + 1}.${vi + 1}`, ref: `${b.n} ${ci + 1}:${vi + 1}`, text: t });
        }));
      }
      if (out.length) {
        verses = out;
        if (data.version) version = data.version;
      }
    } catch { /* sin Biblia completa: sigue el set curado */ }
  }

  async function init() {
    try {
      await loadLocal();
      show(pick());
      if (MODE === 'full') loadFull(); else loadRemote();
    } catch {
      showError();
    }
  }

  function flash(msg, btn, label) {
    els.status.textContent = msg;
    if (btn) {
      btn.textContent = label;
      setTimeout(() => { btn.textContent = btn.dataset.label; els.status.textContent = ''; }, 1600);
    }
  }

  async function copyText(str) {
    if (navigator.clipboard && window.isSecureContext) {
      try { await navigator.clipboard.writeText(str); return true; } catch { /* fallback */ }
    }
    const ta = document.createElement('textarea');
    ta.value = str;
    ta.setAttribute('readonly', '');
    ta.style.cssText = 'position:fixed;top:0;left:0;opacity:0';
    document.body.appendChild(ta);
    ta.select();
    let ok = false;
    try { ok = document.execCommand('copy'); } catch { /* sin soporte */ }
    ta.remove();
    return ok;
  }

  els.next.dataset.label = els.next.textContent;
  els.copy.dataset.label = els.copy.textContent;

  els.next.addEventListener('click', () => {
    if (!verses.length) return init();
    show(pick());
  });

  els.copy.addEventListener('click', async () => {
    if (!current) return;
    const tag = version ? ` (${version})` : '';
    const ok = await copyText(`«${current.text}» — ${current.ref}${tag}`);
    flash(ok ? 'Copiado' : 'No se pudo copiar', els.copy, ok ? 'Copiado' : 'Error');
  });

  init();

  if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => navigator.serviceWorker.register('sw.js').catch(() => {}));
  }
})();
