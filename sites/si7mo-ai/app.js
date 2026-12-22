/* SIMO AI — frontend (vanilla JS SPA) */
(() => {
  'use strict';

  const $ = (sel) => document.querySelector(sel);
  const $$ = (sel) => Array.from(document.querySelectorAll(sel));

  const state = {
    user: null,
    cid: null,
    conversations: [],
    convFilter: '',
    mode: 'chat',
    model: (() => { try { return localStorage.getItem('simo_model') || 'simo'; } catch (_) { return 'auto'; } })(),
    uploads: [],
    editImage: null,      // {dataUrl, name}
    abort: null,
    streaming: false,
    busy: false,
    settings: {},
    imgSize: { w: 1024, h: 1024 },
    editScale: 2,
    studioSize: { w: 1024, h: 1024 },
    studioEdit: null,     // {dataUrl?, name?, media?}
    studioScale: 2,
    galleryLoaded: false,
    galleryFilter: 'all',
    adShown: false,
    sites: [],
    sitesMeta: { can_publish: false, sites_limit: 0, base_domain: '', has_pil: false },
    sitesLoaded: false,
    siteEdit: null,
    siteFiles: {},
    siteActiveFile: '',
    siteJobId: null,
    siteDirty: false,
    adjust: { src: null, values: {}, flags: {}, before: '', result: '' },
    paletteIdx: 0,
    siteDb: { collections: [], total: 0, active: '', items: [] },
  };

  const MODES = {
    chat: { label: 'محادثة', icon: 'i-message', btn: 'محادثة', placeholder: 'اكتب رسالتك هنا...' },
    image: { label: 'توليد صورة', icon: 'i-image', btn: 'صورة', placeholder: 'صف الصورة التي تريد إنشاءها...' },
    image_edit: { label: 'تعديل وتحسين صورة', icon: 'i-wand', btn: 'تعديل صورة', placeholder: 'أضف تعليقاً اختيارياً على التحسين...' },
    music: { label: 'إنشاء موسيقى', icon: 'i-music', btn: 'موسيقى', placeholder: 'صف الموسيقى المطلوبة...' },
    video: { label: 'فيديو حي (Live Portrait)', icon: 'i-video', btn: 'فيديو حي', placeholder: 'ألصق رابط صورة http(s) أو أرفق صورة لتحويلها إلى فيديو حي...' },
  };
  const icon = (name, cls) => `<svg class="ic${cls ? ' ' + cls : ''}"><use href="#${name}"/></svg>`;
  const LOGO = '<svg class="logo-mark"><use href="#logo-mark"/></svg>';
  const absUrl = (u) => (!u ? '' : (/^https?:\/\//i.test(u) ? u : location.origin + u));
  const MODE_ORDER = ['chat', 'image', 'image_edit', 'music', 'video'];
  const IMG_SIZES = [
    { w: 512, h: 512, label: '512×512' },
    { w: 768, h: 768, label: '768×768' },
    { w: 1024, h: 1024, label: '1024×1024' },
    { w: 768, h: 1024, label: 'عمودي 3:4' },
    { w: 1024, h: 768, label: 'أفقي 4:3' },
  ];
  const SCALES = [1.5, 2, 3, 4];

  // ---------- helpers ----------
  const esc = (s) => String(s == null ? '' : s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

  function toast(msg, ms = 2200) {
    const t = $('#toast');
    t.textContent = msg;
    t.classList.remove('hidden');
    clearTimeout(toast._t);
    toast._t = setTimeout(() => t.classList.add('hidden'), ms);
  }

  async function api(url, opts = {}) {
    const o = Object.assign({ credentials: 'same-origin', headers: { 'Content-Type': 'application/json' } }, opts);
    if (o.body && typeof o.body !== 'string') o.body = JSON.stringify(o.body);
    const res = await fetch(url, o);
    let data = null;
    try { data = await res.json(); } catch (_) {}
    if (!res.ok || (data && data.ok === false)) {
      const err = new Error((data && data.error) || ('خطأ ' + res.status));
      err.status = res.status;
      throw err;
    }
    return data || {};
  }

  function getCookie(name) {
    const m = document.cookie.match(new RegExp('(?:^|; )' + name + '=([^;]*)'));
    return m ? decodeURIComponent(m[1]) : null;
  }

  // ---------- markdown renderer (per-message blocks, no global state) ----------
  function renderMarkdown(src, opts) {
    opts = opts || {};
    const blocks = [];
    let text = String(src == null ? '' : src).replace(/\r\n/g, '\n');
    const parts = [];
    const fence = /```([a-zA-Z0-9+#._-]*)[ \t]*\n?([\s\S]*?)```/g;
    let last = 0, m;
    while ((m = fence.exec(text))) {
      parts.push({ type: 'text', v: text.slice(last, m.index) });
      blocks.push({ lang: (m[1] || 'text').toLowerCase(), code: m[2].replace(/\n$/, '') });
      parts.push({ type: 'code', idx: blocks.length - 1 });
      last = fence.lastIndex;
    }
    parts.push({ type: 'text', v: text.slice(last) });

    const canPreview = !!(state.user && state.user.plan_info && state.user.plan_info.html_preview);
    const canSite = !!(state.user && state.user.sites_ready);

    function inline(s) {
      const keep = [];
      s = esc(s);
      s = s.replace(/!\[([^\]]*)\]\((\/api\/media\/[a-zA-Z0-9._-]+\.mp4)\)/g, (_, alt, url) => {
        keep.push(`<video class="gen-image gen-video" src="${url}" controls autoplay loop muted playsinline></video>`);
        return '\u0001' + (keep.length - 1) + '\u0001';
      });
      s = s.replace(/!\[([^\]]*)\]\((\/api\/media\/[a-zA-Z0-9._-]+\.(?:mp3|wav|ogg))\)/g, (_, alt, url) => {
        keep.push(`<audio class="gen-audio" src="${url}" controls preload="metadata"></audio>`);
        return '\u0001' + (keep.length - 1) + '\u0001';
      });
      s = s.replace(/!\[([^\]]*)\]\((\/api\/media\/[a-zA-Z0-9._-]+)\)/g, (_, alt, url) => {
        keep.push(`<img class="gen-image" src="${url}" alt="${alt}" loading="lazy">`);
        return '\u0001' + (keep.length - 1) + '\u0001';
      });
      s = s.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, (_, label, url) => {
        keep.push(`<a href="${url}" target="_blank" rel="noopener">${label}</a>`);
        return '\u0001' + (keep.length - 1) + '\u0001';
      });
      s = s.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
      s = s.replace(/__([^_]+)__/g, '<strong>$1</strong>');
      s = s.replace(/`([^`\n]+)`/g, '<code class="inline">$1</code>');
      s = s.replace(/(^|[^*])\*([^*\n]+)\*/g, '$1<em>$2</em>');
      s = s.replace(/\u0001(\d+)\u0001/g, (_, i) => keep[Number(i)]);
      return s;
    }

    function renderTextChunk(chunk) {
      const lines = chunk.split('\n');
      let html = '';
      let listType = null;
      const closeList = () => { if (listType) { html += `</${listType}>`; listType = null; } };
      for (let i = 0; i < lines.length; i++) {
        const line = lines[i];
        const t = line.trim();
        if (!t) { closeList(); continue; }
        let mm;
        if ((mm = t.match(/^(#{1,3})\s+(.*)$/))) {
          closeList();
          const lvl = mm[1].length;
          html += `<h${lvl}>${inline(mm[2])}</h${lvl}>`;
        } else if (/^(-{3,}|\*{3,}|_{3,})$/.test(t)) {
          closeList(); html += '<hr>';
        } else if ((mm = t.match(/^>\s?(.*)$/))) {
          closeList(); html += `<blockquote>${inline(mm[1])}</blockquote>`;
        } else if ((mm = t.match(/^[-*•]\s+(.*)$/))) {
          if (listType !== 'ul') { closeList(); html += '<ul>'; listType = 'ul'; }
          html += `<li>${inline(mm[1])}</li>`;
        } else if ((mm = t.match(/^\d+[.)]\s+(.*)$/))) {
          if (listType !== 'ol') { closeList(); html += '<ol>'; listType = 'ol'; }
          html += `<li>${inline(mm[1])}</li>`;
        } else {
          closeList();
          // paragraph: merge consecutive plain lines
          const buf = [line];
          while (i + 1 < lines.length) {
            const nx = lines[i + 1].trim();
            if (!nx || /^(#{1,3})\s+/.test(nx) || /^[-*•]\s+/.test(nx) || /^\d+[.)]\s+/.test(nx) || /^>/.test(nx) || /^(-{3,}|\*{3,}|_{3,})$/.test(nx)) break;
            buf.push(lines[i + 1]); i++;
          }
          html += `<p>${inline(buf.join('\n')).replace(/\n/g, '<br>')}</p>`;
        }
      }
      closeList();
      return html;
    }

    let html = '';
    for (const p of parts) {
      if (p.type === 'code') {
        const b = blocks[p.idx];
        const previewable = b.lang === 'html' && canPreview;
        html += `<div class="code-card${previewable ? ' previewable' : ''}" data-block="${p.idx}">
          <div class="code-head"><span class="code-lang">${esc(b.lang)}</span>
          <div class="code-actions">
            <button data-act="copy">نسخ</button>
            <button data-act="download">تنزيل</button>
            ${previewable ? '<button data-act="preview">معاينة</button>' : ''}
            ${b.lang === 'html' && canSite ? '<button data-act="tosites">حفظ كموقع</button>' : ''}
          </div></div>
          <pre><code>${esc(b.code)}</code></pre>
        </div>`;
      } else {
        html += renderTextChunk(p.v);
      }
    }
    if (opts.plain) return { html, blocks };
    return { html, blocks };
  }

  function downloadBlob(filename, content, ctype) {
    const blob = new Blob([content], { type: ctype || 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = filename;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 3000);
  }

  const EXT_BY_LANG = { html: 'html', css: 'css', js: 'js', javascript: 'js', json: 'json', python: 'py', py: 'py', php: 'php', sql: 'sql', xml: 'xml', svg: 'svg', markdown: 'md', md: 'md' };

  function wireCodeCards(container, blocks) {
    if (!container) return;
    container.querySelectorAll('.code-card').forEach((card) => {
      const idx = Number(card.getAttribute('data-block'));
      const block = blocks[idx];
      if (!block) return;
      card.querySelectorAll('.code-actions button').forEach((btn) => {
        btn.addEventListener('click', async () => {
          const act = btn.getAttribute('data-act');
          if (act === 'copy') {
            try { await navigator.clipboard.writeText(block.code); toast('تم نسخ الكود'); }
            catch (_) { toast('تعذّر النسخ'); }
          } else if (act === 'download') {
            const ext = EXT_BY_LANG[block.lang] || 'txt';
            downloadBlob('code.' + ext, block.code, 'text/plain;charset=utf-8');
          } else if (act === 'preview') {
            openPreview(block.code);
          } else if (act === 'tosites') {
            if (btn.disabled) return;
            btn.disabled = true;
            try {
              const title = (block.code.match(/<title[^>]*>([^<]{1,80})<\/title>/i) || [])[1] || 'موقعي';
              const j = await api('/api/sites', { method: 'POST', body: { title: title.trim() || 'موقعي' } });
              const id = j.site.id;
              await api(`/api/sites/${id}/files`, { method: 'POST', body: { path: 'index.html', content: block.code } });
              toast('تم حفظ الكود كموقع — حرّره وانشره من «مواقعي»');
              await openSites();
              openSiteEditor(id);
            } catch (e) { toast(e.message || 'تعذّر إنشاء الموقع', 3200); }
            finally { btn.disabled = false; }
          }
        });
      });
    });
  }

  // ---------- preview modal ----------
  function openPreview(code) {
    const frame = $('#preview-frame');
    frame.srcdoc = code;
    $('#preview-modal').classList.remove('hidden');
    setPreviewWidth('100%');
  }
  function setPreviewWidth(w) {
    $('#preview-frame').style.width = w;
    $$('.device-btn').forEach((b) => b.classList.toggle('active', b.getAttribute('data-width') === w));
  }

  // ---------- lightbox ----------
  function openLightbox(url, title) {
    $('#lightbox-img').src = url;
    $('#lightbox-title').textContent = title || 'صورة';
    $('#lightbox-download').href = url;
    $('#lightbox-upscale').onclick = () => {
      $('#lightbox').classList.add('hidden');
      openStudioEdit({ media: url });
    };
    $('#lightbox').classList.remove('hidden');
  }

  // ---------- UI: welcome / messages ----------
  function hideWelcome() { $('#welcome').classList.add('hidden'); }
  function showWelcome() { if (!$('#messages').children.length) $('#welcome').classList.remove('hidden'); }

  const area = () => $('#chat-area');
  let autoScrollEnabled = true;
  function isNearBottom() {
    const a = area();
    return (a.scrollHeight - a.scrollTop - a.clientHeight) < 140;
  }
  function scrollBottom(force) {
    const a = area();
    if (force || autoScrollEnabled || isNearBottom()) {
      a.scrollTop = a.scrollHeight;
    }
  }

  function addUserMsg(text) {
    hideWelcome();
    const el = document.createElement('div');
    el.className = 'msg user';
    const b = document.createElement('div');
    b.className = 'bubble';
    b.textContent = text;
    el.appendChild(b);
    $('#messages').appendChild(el);
    scrollBottom(true);
    return el;
  }

  function addAssistantShell() {
    hideWelcome();
    const el = document.createElement('div');
    el.className = 'msg assistant';
    el.innerHTML = `<div class="avatar">${LOGO}</div><div class="col"><div class="assistant-body"></div><div class="msg-meta"></div></div>`;
    $('#messages').appendChild(el);
    scrollBottom(true);
    return { root: el, body: el.querySelector('.assistant-body'), meta: el.querySelector('.msg-meta') };
  }

  function addMetaCopy(col, getText, isLast) {
    const actions = document.createElement('div');
    actions.className = 'msg-actions';
    const btn = document.createElement('button');
    btn.className = 'msg-action';
    btn.innerHTML = icon('i-copy') + ' نسخ';
    btn.addEventListener('click', async () => {
      try { await navigator.clipboard.writeText(getText()); toast('تم النسخ'); }
      catch (_) { toast('تعذّر النسخ'); }
    });
    actions.appendChild(btn);
    if (isLast) {
      document.querySelectorAll('#messages [data-regen]').forEach((b) => b.remove());
      const regen = document.createElement('button');
      regen.className = 'msg-action';
      regen.setAttribute('data-regen', '1');
      regen.innerHTML = icon('i-refresh') + ' إعادة التوليد';
      regen.addEventListener('click', regenerate);
      actions.appendChild(regen);
    }
    col.meta.appendChild(actions);
  }

  async function regenerate() {
    if (state.busy || state.streaming) return;
    const nodes = Array.from($('#messages').children);
    let lastUser = -1;
    nodes.forEach((n, i) => { if (n.classList.contains('user')) lastUser = i; });
    if (lastUser < 0) return;
    for (let i = nodes.length - 1; i > lastUser; i--) nodes[i].remove();
    await sendChat('', true);
  }

  function finalizeAssistant(col, text, model) {
    const out = renderMarkdown(text);
    col.body.innerHTML = out.html;
    wireCodeCards(col.body, out.blocks);
    col.root.classList.remove('error');
    if (model) {
      const tag = document.createElement('span');
      tag.className = 'model-tag';
      tag.textContent = model;
      col.meta.appendChild(tag);
    }
    scrollBottom(false);
  }

  function showAssistantError(col, message) {
    col.root.classList.add('error');
    col.body.innerHTML = '';
    const d = document.createElement('div');
    d.textContent = message;
    col.body.appendChild(d);
    scrollBottom(true);
  }

  function addErrorBubble(message) {
    const col = addAssistantShell();
    showAssistantError(col, message);
    return col;
  }

  function renderStoredMessage(m, isLast) {
    if (m.role === 'user') { addUserMsg(m.content); return; }
    const col = addAssistantShell();
    finalizeAssistant(col, m.content, m.model || '');
    addMetaCopy(col, () => m.content, isLast);
  }

  // ---------- streaming (incremental, flicker-free) ----------
  function createStream(col) {
    col.body.innerHTML = '<div class="typing"><i></i><i></i><i></i></div>';
    return { col, started: false, textEl: null, caretEl: null, pending: '', raf: 0, acc: '' };
  }

  function pushStream(s, chunk) {
    s.acc += chunk;
    s.pending += chunk;
    if (s.raf) return;
    s.raf = requestAnimationFrame(() => {
      s.raf = 0;
      if (!s.pending) return;
      if (!s.started) {
        s.started = true;
        s.col.body.innerHTML = '';
        s.textEl = document.createElement('div');
        s.textEl.className = 'stream-text';
        s.caretEl = document.createElement('span');
        s.caretEl.className = 'stream-caret';
        s.col.body.appendChild(s.textEl);
        s.col.body.appendChild(s.caretEl);
      }
      s.textEl.appendChild(document.createTextNode(s.pending));
      s.pending = '';
      scrollBottom(false);
    });
  }

  function disposeStream(s) {
    if (s && s.raf) { cancelAnimationFrame(s.raf); s.raf = 0; }
  }

  // ---------- conversations ----------
  async function loadConversations() {
    try {
      const j = await api('/api/conversations');
      state.conversations = j.items || [];
      renderConvList();
    } catch (_) {}
  }

  function renderConvList() {
    const list = $('#conv-list');
    list.innerHTML = '';
    const q = state.convFilter.trim().toLowerCase();
    const items = state.conversations.filter((c) => !q || (c.title || '').toLowerCase().includes(q));
    if (!items.length) {
      const d = document.createElement('div');
      d.className = 'conv-empty';
      d.textContent = q ? 'لا توجد نتائج' : 'لا توجد محادثات بعد';
      list.appendChild(d);
      return;
    }
    for (const c of items) {
      const el = document.createElement('div');
      el.className = 'conv-item' + (c.id === state.cid ? ' active' : '');
      el.innerHTML = `<span class="conv-title"></span><button class="conv-del" title="حذف">${icon('i-x')}</button>`;
      el.querySelector('.conv-title').textContent = c.title || 'محادثة جديدة';
      el.addEventListener('click', (e) => {
        if (e.target.closest('.conv-del')) return;
        openConversation(c.id);
      });
      el.querySelector('.conv-del').addEventListener('click', async (e) => {
        e.stopPropagation();
        await deleteConversation(c.id);
      });
      list.appendChild(el);
    }
  }

  async function ensureConversation() {
    if (state.cid) return state.cid;
    const j = await api('/api/conversations', { method: 'POST', body: {} });
    state.cid = j.conversation.id;
    state.conversations.unshift({ id: state.cid, title: 'محادثة جديدة' });
    renderConvList();
    return state.cid;
  }

  async function openConversation(id) {
    if (state.streaming && state.abort) state.abort.abort();
    closeSidebar();
    try {
      const j = await api('/api/conversations/' + id);
      state.cid = id;
      $('#messages').innerHTML = '';
      const msgs = j.messages || [];
      if (!msgs.length) { showWelcome(); } else { hideWelcome(); msgs.forEach((m, i) => renderStoredMessage(m, i === msgs.length - 1 && m.role === 'assistant')); }
      renderConvList();
      scrollBottom(true);
    } catch (e) {
      toast(e.message || 'تعذّر فتح المحادثة');
    }
  }

  async function deleteConversation(id) {
    try {
      await api('/api/conversations/' + id, { method: 'DELETE' });
      state.conversations = state.conversations.filter((c) => c.id !== id);
      if (state.cid === id) newChat();
      else renderConvList();
    } catch (e) { toast(e.message || 'تعذّر الحذف'); }
  }

  function newChat() {
    if (state.streaming && state.abort) state.abort.abort();
    state.cid = null;
    $('#messages').innerHTML = '';
    showWelcome();
    renderConvList();
    closeSidebar();
    setMode('chat');
    $('#input').focus();
  }

  // ---------- sidebar ----------
  function openSidebar() {
    $('#sidebar').classList.add('open');
    $('#sidebar-overlay').classList.add('open');
  }
  function closeSidebar() {
    $('#sidebar').classList.remove('open');
    $('#sidebar-overlay').classList.remove('open');
  }

  // ---------- modes / composer UI ----------
  function setMode(mode) {
    if (!MODES[mode]) mode = 'chat';
    state.mode = mode;
    const cfg = MODES[mode];
    $('#mode-btn-label').textContent = cfg.btn;
    $('#mode-btn').classList.toggle('active', mode !== 'chat');
    $('#input').placeholder = cfg.placeholder;
    $('#mode-label').textContent = cfg.label;
    $('#mode-icon').innerHTML = icon(cfg.icon);
    $('#mode-enhance-btn').classList.toggle('hidden', mode !== 'image');
    $$('#mode-menu .mode-opt').forEach((o) => o.classList.toggle('active', o.getAttribute('data-modeopt') === mode));
    if (mode === 'chat') {
      $('#mode-bar').classList.add('hidden');
    } else {
      $('#mode-bar').classList.remove('hidden');
    }
    renderModeExtra();
    renderAttachBar();
  }

  function renderModeExtra() {
    const box = $('#mode-extra');
    box.innerHTML = '';
    if (state.mode === 'image') {
      IMG_SIZES.forEach((s) => {
        const b = document.createElement('button');
        b.className = 'size-chip' + (state.imgSize.w === s.w && state.imgSize.h === s.h ? ' active' : '');
        b.textContent = s.label;
        b.addEventListener('click', () => { state.imgSize = { w: s.w, h: s.h }; renderModeExtra(); });
        box.appendChild(b);
      });
    } else if (state.mode === 'image_edit') {
      const hint = document.createElement('span');
      hint.className = 'admin-muted';
      hint.textContent = 'أرفق صورة عبر زر الإرفاق ←';
      box.appendChild(hint);
      SCALES.forEach((sc) => {
        const b = document.createElement('button');
        b.className = 'size-chip' + (state.editScale === sc ? ' active' : '');
        b.textContent = '×' + sc;
        b.addEventListener('click', () => { state.editScale = sc; renderModeExtra(); });
        box.appendChild(b);
      });
    } else if (state.mode === 'video') {
      const hint = document.createElement('span');
      hint.className = 'admin-muted';
      const can = !!(state.user && state.user.plan_info && state.user.plan_info.live_portrait);
      const q = videoQuota();
      if (!can) {
        hint.textContent = 'تحويل الصورة إلى فيديو حي غير متاح في خطتك';
      } else if (q.limit > 0) {
        hint.textContent = q.remaining > 0
          ? `ألصق رابط صورة عام http(s) ← فيديو حي متحرك · المتبقي اليوم: ${q.remaining} من ${q.limit}`
          : `انتهى حد اليوم (${q.limit} تحويلات) — يتجدد غداً · DIMO PRO بدون حدود`;
      } else {
        hint.textContent = 'ألصق رابط صورة عام http(s) ← فيديو حي متحرك (Live Portrait) · بلا حدود';
      }
      box.appendChild(hint);
    } else if (state.mode === 'music') {
      const hint = document.createElement('span');
      hint.className = 'admin-muted';
      hint.textContent = 'وصف المقطع الموسيقي المطلوب';
      box.appendChild(hint);
    } else if (state.mode === 'chat' && state.model === 'visco_tts') {
      const hint = document.createElement('span');
      hint.className = 'admin-muted';
      hint.textContent = 'اختر الصوت ثم اكتب النص:';
      box.appendChild(hint);
      ['sarah', 'adrian', 'yiyi', 'issam'].forEach((v) => {
        const b = document.createElement('button');
        b.className = 'size-chip' + (state.voice === v ? ' active' : '');
        b.textContent = v;
        b.addEventListener('click', () => {
          state.voice = v;
          try { localStorage.setItem('simo_voice', v); } catch (_) {}
          renderModeExtra();
        });
        box.appendChild(b);
      });
    } else if (state.mode === 'chat' && state.model === 'image_v8_pro') {
      const hint = document.createElement('span');
      hint.className = 'admin-muted';
      hint.textContent = 'نسبة الأبعاد:';
      box.appendChild(hint);
      ['1:1', '16:9', '9:16'].forEach((r) => {
        const b = document.createElement('button');
        b.className = 'size-chip' + (state.ratio === r ? ' active' : '');
        b.textContent = r;
        b.addEventListener('click', () => {
          state.ratio = r;
          try { localStorage.setItem('simo_ratio', r); } catch (_) {}
          renderModeExtra();
        });
        box.appendChild(b);
      });
    }
  }

  function renderAttachBar() {
    const bar = $('#attach-bar');
    bar.innerHTML = '';
    let any = false;
    if ((state.mode === 'image_edit' || state.mode === 'video' ) && state.editImage) {
      any = true;
      const chip = document.createElement('div');
      chip.className = 'attach-chip';
      const img = document.createElement('img');
      img.src = state.editImage.dataUrl;
      img.alt = state.editImage.name || 'صورة';
      const name = document.createElement('span');
      name.textContent = state.editImage.name || 'صورة مرفقة';
      const rm = document.createElement('button');
      rm.className = 'chip-remove';
      rm.innerHTML = icon('i-x');
      rm.addEventListener('click', () => { state.editImage = null; renderAttachBar(); });
      chip.append(img, name, rm);
      bar.appendChild(chip);
    }
    for (const u of state.uploads) {
      any = true;
      const chip = document.createElement('div');
      chip.className = 'attach-chip';
      const name = document.createElement('span');
      name.innerHTML = icon('i-file') + ' ' + esc(u.name);
      const rm = document.createElement('button');
      rm.className = 'chip-remove';
      rm.innerHTML = icon('i-x');
      rm.addEventListener('click', () => { state.uploads = state.uploads.filter((x) => x.id !== u.id); renderAttachBar(); });
      chip.append(name, rm);
      bar.appendChild(chip);
    }
    bar.classList.toggle('hidden', !any);
  }

  // ---------- chat models ----------
  function chatModels() {
    const list = state.user && Array.isArray(state.user.models) ? state.user.models : [];
    if (list.length) return list;
    return [
      { id: 'simo', name: 'SIMO AI', tag: 'الافتراضي', desc: 'الموديل الافتراضي للمنصة', free: true, kind: 'chat', image: '', logo: '/models/simo.svg' },
      { id: 'deepseek', name: 'DeepSeek V4 Flash', tag: 'محادثة', desc: 'موديل DeepSeek V4 Flash', free: true, kind: 'chat', image: '', logo: '/models/deepseek.svg' },
      { id: 'gpt-5.6-luna', name: 'GPT-5.6 Luna', tag: 'مجاني', desc: 'GPT-5.6 Luna · مجاني', free: true, kind: 'chat', image: '/models/luna.png', logo: '/models/luna.svg' },
      { id: 'gpt-5.6-sol', name: 'GPT-5.6 Sol', tag: 'مجاني', desc: 'GPT-5.6 Sol · مجاني', free: true, kind: 'chat', image: '/models/sol.png', logo: '/models/sol.svg' },
      { id: 'gpt-5.6-terra', name: 'GPT-5.6 Terra', tag: 'مجاني', desc: 'GPT-5.6 Terra · مجاني', free: true, kind: 'chat', image: '/models/terra.png', logo: '/models/terra.svg' },
      { id: 'visco_tts', name: 'ViSCO TTS', tag: 'صوت', desc: 'تحويل النص إلى صوت', free: true, kind: 'tts', image: '', logo: '/models/visco.svg' },
      { id: 'image_v8_pro', name: 'image.v8 pro', tag: 'صورة', desc: 'توليد صور AI سريع', free: true, kind: 'image', image: '', logo: '/models/imagev8.svg' },
    ];
  }
  function currentModel() {
    const list = chatModels();
    return list.find((m) => m.id === state.model) || list[0];
  }
  function modelThumbHtml(m, imgCls, logoCls) {
    const logo = m.logo || '/favicon.svg';
    const main = `<img class="${imgCls}" src="${esc(m.image || logo)}" alt="">`;
    const badge = m.image ? `<img class="${logoCls}" src="${esc(logo)}" alt="">` : '';
    return main + badge;
  }
  function updateModelUI() {
    const m = currentModel();
    const ic = $('#model-btn-logo');
    if (ic) { ic.src = m.logo || '/favicon.svg'; ic.alt = m.name; }
    const lbl = $('#model-btn-label');
    if (lbl) lbl.textContent = m.name;
    renderModelMenu();
    renderWelcomeModels();
  }
  function selectModel(id) {
    const list = chatModels();
    if (!list.some((m) => m.id === id)) id = list[0] ? list[0].id : 'simo';
    state.model = id;
    try { localStorage.setItem('simo_model', id); } catch (_) {}
    updateModelUI();
    renderModeExtra();
    renderAttachBar();
  }
  function renderModelMenu() {
    const box = $('#model-menu');
    if (!box) return;
    const cur = currentModel();
    box.innerHTML = '<div class="mm-head">اختر الموديل</div>';
    chatModels().forEach((m) => {
      const b = document.createElement('button');
      b.className = 'model-opt' + (m.id === cur.id ? ' active' : '');
      b.setAttribute('data-model', m.id);
      b.innerHTML = `<span class="mo-thumb">${modelThumbHtml(m, 'mo-img', 'mo-logo')}</span>` +
        `<span class="mo-txt"><b>${esc(m.name)} <i class="mo-badge${m.id === 'simo' ? ' default' : ''}">${esc(m.tag || (m.free ? 'مجاني' : ''))}</i></b><small>${esc(m.desc || '')}</small></span>` +
        icon('i-check', 'mo-check');
      b.addEventListener('click', (e) => {
        e.stopPropagation();
        selectModel(m.id);
        box.classList.add('hidden');
        toast('الموديل: ' + m.name);
      });
      box.appendChild(b);
    });
  }
  function renderWelcomeModels() {
    const box = $('#welcome-models');
    if (!box || !state.user) return;
    const list = chatModels();
    const cur = currentModel();
    box.classList.remove('hidden');
    box.innerHTML = '';
    const head = document.createElement('div');
    head.className = 'wm-head';
    head.innerHTML = 'موديلات المحادثة <i>مجانية للجميع</i>';
    box.appendChild(head);
    const grid = document.createElement('div');
    grid.className = 'wm-grid';
    list.forEach((m) => {
      const b = document.createElement('button');
      b.className = 'wm-card' + (m.id === cur.id ? ' active' : '');
      b.setAttribute('data-model', m.id);
      b.innerHTML = `<span class="wm-thumb">${modelThumbHtml(m, 'wm-img', 'wm-logo')}</span>` +
        `<span class="wm-info"><b>${esc(m.name)}</b><small>${esc(m.tag || '')}</small></span>`;
      b.addEventListener('click', () => { selectModel(m.id); toast('الموديل: ' + m.name); });
      grid.appendChild(b);
    });
    box.appendChild(grid);
  }

  function videoQuota() {
    const u = (state.user && state.user.usage) || {};
    const limit = Number(u.video_limit || 0);
    const used = Number(u.video_used || 0);
    return { limit, used, remaining: limit > 0 ? Math.max(0, limit - used) : Infinity };
  }

  function autoResize() {
    const ta = $('#input');
    ta.style.height = 'auto';
    ta.style.height = Math.min(ta.scrollHeight, 180) + 'px';
  }

  function setBusyUI() {
    const streaming = state.streaming;
    $('#send-btn').classList.toggle('hidden', streaming);
    $('#stop-btn').classList.toggle('hidden', !streaming);
    $('#send-btn').disabled = state.busy && !streaming;
  }

  // ---------- chat ----------
  async function sendChat(text, isRegen) {
    if (state.busy) return;
    state.busy = true;
    let col = null, stream = null;
    try {
      const cid = await ensureConversation();
      if (!isRegen) addUserMsg(text);
      col = addAssistantShell();
      stream = createStream(col);
      state.streaming = true;
      setBusyUI();
      const ctrl = new AbortController();
      state.abort = ctrl;
      const uploadIds = state.uploads.map((u) => u.id);
      if (!isRegen) { state.uploads = []; renderAttachBar(); }
      area().classList.add('streaming');

      const payload = isRegen
        ? { regenerate: true, model: state.model, voice: state.voice, ratio: state.ratio }
        : { content: text, upload_ids: uploadIds, model: state.model, voice: state.voice, ratio: state.ratio };
      
      const res = await fetch(`/api/conversations/${cid}/messages`, {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
        signal: ctrl.signal,
      });
      if (!res.ok) {
        let msg = 'تعذّر إرسال الرسالة';
        try { const j = await res.json(); msg = j.error || msg; } catch (_) {}
        throw new Error(msg);
      }
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buf = '';
      let errMsg = '';
      let model = '';
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        let idx;
        while ((idx = buf.indexOf('\n\n')) >= 0) {
          const frame = buf.slice(0, idx);
          buf = buf.slice(idx + 2);
          for (const line of frame.split('\n')) {
            if (!line.startsWith('data:')) continue;
            let ev;
            try { ev = JSON.parse(line.slice(5).trim()); } catch (_) { continue; }
            if (ev.type === 'delta' && ev.text) {
              pushStream(stream, ev.text);
            } else if (ev.type === 'error') {
              errMsg = ev.message || 'حدث خطأ';
            } else if (ev.type === 'done') {
              if (ev.model) model = ev.model;
              if (ev.usage) updateUsage(ev.usage);
            }
          }
        }
      }
      disposeStream(stream);
      const acc = stream.acc;
      if (acc.trim()) {
        finalizeAssistant(col, acc, model);
        addMetaCopy(col, () => acc, true);
        if (errMsg) {
          const note = document.createElement('div');
          note.className = 'admin-muted';
          note.textContent = errMsg;
          col.meta.appendChild(note);
        }
      } else if (errMsg) {
        showAssistantError(col, errMsg);
      } else {
        showAssistantError(col, 'تعذّر الحصول على رد من المزوّد حالياً. يرجى المحاولة لاحقاً.');
      }
    } catch (e) {
      if (stream) disposeStream(stream);
      if (e && e.name === 'AbortError') {
        if (col) {
          const acc = stream ? stream.acc : '';
          if (acc.trim()) {
            finalizeAssistant(col, acc + '\n\n_(تم إيقاف التوليد)_', '');
            addMetaCopy(col, () => acc);
          } else if (col.root.isConnected) {
            col.root.remove();
          }
        }
      } else {
        const msg = (e && e.message) || 'حدث خطأ غير متوقع';
        if (col && col.root.isConnected) showAssistantError(col, msg);
        else addErrorBubble(msg);
      }
    } finally {
      state.streaming = false;
      state.busy = false;
      state.abort = null;
      area().classList.remove('streaming');
      setBusyUI();
      refreshMe();
      loadConversations();
    }
  }

  // ---------- generations ----------
  async function pollGeneration(gid, onUpdate) {
    const started = Date.now();
    while (true) {
      const j = await api('/api/generations/' + gid);
      const g = j.generation;
      if (onUpdate) onUpdate(g);
      if (g.status === 'done' || g.status === 'failed') return g;
      const elapsed = Date.now() - started;
      if (elapsed > 9 * 60 * 1000) throw new Error('انتهت مدة الانتظار، حاول مرة أخرى.');
      await sleep(elapsed < 8000 ? 300 : 600);
    }
  }

  function makeProgressBlock() {
    const wrap = document.createElement('div');
    wrap.className = 'gen-progress';
    wrap.innerHTML = `<div class="gen-progress-text"><span class="spinner"></span><span class="gp-status">جارٍ تجهيز طلبك...</span></div>
      <div class="gen-progress-bar"><div></div></div>`;
    return {
      el: wrap,
      set(pct, label) {
        const bar = wrap.querySelector('.gen-progress-bar > div');
        const st = wrap.querySelector('.gp-status');
        bar.style.width = Math.max(0, Math.min(100, Number(pct) || 0)) + '%';
        if (label) st.textContent = label;
      },
      done() { wrap.remove(); },
    };
  }

  function buildGenCard(url, prompt, kindLabel) {
    const isVideo = /\.mp4(\?|$)/i.test(url) || kindLabel === 'فيديو حي';
    const card = document.createElement('div');
    card.className = 'gen-card';
    const wrap = document.createElement('div');
    wrap.className = 'gen-img-wrap';
    if (isVideo) {
      const vid = document.createElement('video');
      vid.className = 'gen-image gen-video';
      vid.src = url;
      vid.controls = true; vid.autoplay = true; vid.loop = true; vid.muted = true; vid.playsInline = true;
      vid.setAttribute('playsinline', '');
      wrap.appendChild(vid);
    } else {
      const img = document.createElement('img');
      img.className = 'gen-image';
      img.src = url;
      img.alt = prompt || 'صورة';
      img.loading = 'lazy';
      wrap.appendChild(img);
    }
    const cap = document.createElement('div');
    cap.className = 'gen-caption';
    const title = document.createElement('b');
    title.textContent = (kindLabel ? kindLabel + ' · ' : '') + (prompt || 'صورة');
    const actions = document.createElement('div');
    actions.className = 'gen-actions';
    const dl = document.createElement('a');
    dl.className = 'btn-small ghost';
    dl.href = url; dl.download = '';
    dl.innerHTML = icon('i-download') + ' تنزيل';
    dl.style.textDecoration = 'none';
    const up = document.createElement('button');
    up.className = 'btn-small';
    up.innerHTML = icon('i-wand') + ' تعديل سريع';
    up.addEventListener('click', () => openStudioEdit({ media: url }));
    const view = document.createElement('button');
    view.className = 'btn-small ghost';
    view.innerHTML = icon('i-eye') + ' عرض';
    view.addEventListener('click', () => openLightbox(url, prompt));
    if (isVideo) {
      const open = document.createElement('button');
      open.className = 'btn-small ghost';
      open.innerHTML = icon('i-external') + ' فتح';
      open.addEventListener('click', () => window.open(url, '_blank', 'noopener'));
      actions.append(dl, open);
    } else {
      actions.append(dl, up, view);
    }
    cap.append(title, actions);
    card.append(wrap, cap);
    return card;
  }

  async function runChatGeneration(kind, body, userLabel, kindLabel) {
    if (state.busy) return;
    state.busy = true;
    setBusyUI();
    let col = null;
    try {
      const cid = await ensureConversation();
      addUserMsg(userLabel);
      col = addAssistantShell();
      const prog = makeProgressBlock();
      col.body.appendChild(prog.el);
      const payload = Object.assign({}, body, { conversation_id: cid });
      const j = await api('/api/generate/' + kind, { method: 'POST', body: payload });
      const g = await pollGeneration(j.generation.id, (gen) => {
        const pct = gen.progress || 0;
        let label = 'جارٍ تجهيز طلبك...';
        if (gen.status === 'processing') {
          label = pct > 0 && pct < 100 ? `جارٍ التنفيذ... ${pct}%` : 'جارٍ تجهيز طلبك...';
        }
        prog.set(pct, label);
      });
      prog.done();
      if (g.status === 'done' && g.result_url) {
        col.body.innerHTML = '';
        col.body.appendChild(buildGenCard(g.result_url, g.prompt || userLabel, kindLabel));
        const tag = document.createElement('span');
        tag.className = 'model-tag';
        tag.textContent = (state.user && state.user.plan_info ? state.user.plan_info.model_label : '') || '';
        if (tag.textContent) col.meta.appendChild(tag);
        addMetaCopy(col, () => g.result_url);
      } else {
        showAssistantError(col, friendlyGenError(g.error));
      }
      refreshMe();
      loadConversations();
      if (state.galleryLoaded) loadGallery();
    } catch (e) {
      if (col) {
        const p = col.body.querySelector('.gen-progress');
        if (p) p.remove();
        showAssistantError(col, friendlyGenError(e.message));
      } else {
        addErrorBubble(friendlyGenError(e.message));
      }
      // restore input if nothing sent
      if (!col) { const inp = $('#input'); if (!inp.value) inp.value = userLabel; autoResize(); }
    } finally {
      state.busy = false;
      setBusyUI();
    }
  }

  function friendlyGenError(err) {
    if (!err) return 'تعذّر إكمال العملية. حاول مرة أخرى.';
    const s = String(err);
    if (/Timeout|Timeout waiting/i.test(s)) return 'استغرق التوليد وقتاً أطول من المتوقع. حاول مرة أخرى.';
    if (/Empty image|No taskId/i.test(s)) return 'لم يرجع المزوّد صورة صالحة. حاول مرة أخرى.';
    if (/HTTP 4\d\d/.test(s) && /upscal/i.test(s)) return 'تعذّر تحسين الصورة — تأكد أن أبعادها لا تتجاوز 1000 بكسل وأن حجمها أقل من 10 ميغابايت.';
    return 'تعذّر إكمال العملية: ' + s;
  }

  async function sendImage(prompt) {
    await runChatGeneration('image', { prompt, width: state.imgSize.w, height: state.imgSize.h },
      prompt, `صورة ${state.imgSize.w}×${state.imgSize.h}`);
  }

  async function sendImageEditFromComposer(note) {
    if (!state.editImage) { toast('أرفق صورة أولاً عبر زر 📎'); return; }
    const scale = state.editScale;
    const img = state.editImage;
    state.editImage = null;
    renderAttachBar();
    await runChatGeneration('image_edit',
      { prompt: note || '', scale, image_base64: img.dataUrl },
      `تعديل وتحسين الصورة (×${scale})` + (note ? ' — ' + note : ''), 'صورة محسّنة');
  }

  async function sendVideo(imageUrl, attached) {
    if (state.busy) return;
    const can = !!(state.user && state.user.plan_info && state.user.plan_info.live_portrait);
    if (!can) { toast('تحويل الصورة إلى فيديو حي غير متاح في خطتك', 3600); return; }
    const q = videoQuota();
    if (q.limit > 0 && q.remaining <= 0) {
      toast(`لقد استهلكت الحد اليومي (${q.limit} تحويلات). يتجدد غداً — وخطة DIMO PRO بدون حدود.`, 4200);
      return;
    }
    const body = { prompt: 'تحويل الصورة إلى فيديو حي' };
    let label;
    if (imageUrl) {
      body.image_url = imageUrl;
      label = 'تحويل الصورة إلى فيديو حي (Live Portrait)';
    } else if (attached && attached.dataUrl) {
      body.image_base64 = attached.dataUrl;
      state.editImage = null;
      renderAttachBar();
      label = 'تحويل الصورة المرفقة إلى فيديو حي (Live Portrait)';
    } else {
      toast('أرفق صورة أو ألصق رابط صورة'); return;
    }
    await runChatGeneration('video', body, label, 'فيديو حي');
  }

  async function sendUnsupported(kind, prompt) {
    if (!prompt.trim()) { toast(kind === 'music' ? 'اكتب وصف الموسيقى' : 'اكتب وصف الفيديو'); return false; }
    try {
      await api('/api/generate/' + kind, { method: 'POST', body: { prompt } });
      return true;
    } catch (e) {
      await ensureConversation();
      addUserMsg(prompt);
      addErrorBubble(e.message || 'الخدمة غير متاحة حالياً.');
      return true;
    }
  }

  // ---------- composer send ----------
  async function onSend() {
    const input = $('#input');
    const text = input.value.trim();
    if (state.busy) return;
    if (state.mode === 'chat') {
      if (!text) return;
      input.value = ''; autoResize();
      await sendChat(text);
    } else if (state.mode === 'image') {
      if (!text) { toast('اكتب وصف الصورة'); return; }
      input.value = ''; autoResize();
      await sendImage(text);
    } else if (state.mode === 'image_edit') {
      if (!state.editImage) { toast('أرفق صورة أولاً عبر زر 📎'); return; }
      const note = text;
      input.value = ''; autoResize();
      await sendImageEditFromComposer(note);
    } else if (state.mode === 'video') {
      const hasUrl = /^https?:\/\/\S+$/i.test(text);
      if (!hasUrl && !state.editImage) { toast('ألصق رابط صورة http(s) أو أرفق صورة أولاً'); return; }
      input.value = ''; autoResize();
      await sendVideo(hasUrl ? text : '', state.editImage);
    } else if (state.mode === 'music') {
      if (!text) { toast('اكتب وصفاً'); return; }
      input.value = ''; autoResize();
      const ok = await sendUnsupported(state.mode, text);
      if (!ok) { input.value = text; autoResize(); }
    }
  }

  // ---------- file attachment ----------
  function pickImageForEdit() {
    const inp = document.createElement('input');
    inp.type = 'file';
    inp.accept = 'image/png,image/jpeg,image/webp';
    inp.addEventListener('change', () => {
      const file = inp.files && inp.files[0];
      if (!file) return;
      if (!/^image\/(png|jpeg|webp)$/.test(file.type)) { toast('الصيغة المدعومة PNG أو JPEG أو WebP'); return; }
      if (file.size > 10 * 1024 * 1024) { toast('حجم الصورة يتجاوز 10 ميغابايت'); return; }
      const reader = new FileReader();
      reader.onload = () => {
        state.editImage = { dataUrl: reader.result, name: file.name };
        renderAttachBar();
        toast(state.mode === 'video' ? 'تم إرفاق الصورة — اضغط إرسال لتحويلها إلى فيديو حي' : (state.model === 'ziko' ? 'تم إرفاق الصورة — اضغط إرسال لتحويلها إلى كرتون' : 'تم إرفاق الصورة — اضغط إرسال للتحسين'));
      };
      reader.readAsDataURL(file);
    });
    inp.click();
  }

  function pickFileForChat() {
    const plan = state.user && state.user.plan_info;
    if (!plan || !plan.file_upload) { toast('رفع الملفات متاح في خطة DIMO PRO'); return; }
    const inp = document.createElement('input');
    inp.type = 'file';
    inp.accept = '.txt,.md,.json,.csv,.py,.js,.html,.css,.xml,.sql';
    inp.addEventListener('change', async () => {
      const file = inp.files && inp.files[0];
      if (!file) return;
      if (file.size > 300 * 1024) { toast('حجم الملف كبير جداً (الحد 300 كيلوبايت)'); return; }
      try {
        const content = await file.text();
        const j = await api('/api/upload', { method: 'POST', body: { name: file.name, content } });
        state.uploads.push({ id: j.upload.id, name: j.upload.name });
        renderAttachBar();
        toast('تم إرفاق الملف');
      } catch (e) { toast(e.message || 'تعذّر رفع الملف'); }
    });
    inp.click();
  }

  // ---------- image studio ----------
  function openStudio(tab) {
    $('#studio-modal').classList.remove('hidden');
    switchStudioTab(tab || 'generate');
  }
  function closeStudio() { $('#studio-modal').classList.add('hidden'); }

  function switchStudioTab(tab) {
    $$('.studio-tab').forEach((b) => b.classList.toggle('active', b.getAttribute('data-stab') === tab));
    ['generate', 'edit', 'gallery'].forEach((t) => {
      $('#studio-pane-' + t).classList.toggle('hidden', t !== tab);
    });
    if (tab === 'gallery') loadGallery();
  }

  function renderStudioSizes() {
    const box = $('#studio-sizes');
    box.innerHTML = '';
    IMG_SIZES.forEach((s) => {
      const b = document.createElement('button');
      b.className = 'size-chip' + (state.studioSize.w === s.w && state.studioSize.h === s.h ? ' active' : '');
      b.textContent = s.label;
      b.addEventListener('click', () => { state.studioSize = { w: s.w, h: s.h }; renderStudioSizes(); });
      box.appendChild(b);
    });
  }

  function renderStudioScales() {
    const box = $('#studio-edit-scales');
    box.innerHTML = '';
    SCALES.forEach((sc) => {
      const b = document.createElement('button');
      b.className = 'size-chip' + (state.studioScale === sc ? ' active' : '');
      b.textContent = '×' + sc;
      b.addEventListener('click', () => { state.studioScale = sc; renderStudioScales(); });
      box.appendChild(b);
    });
  }

  const ADJUST_DEFS = [
    { key: 'brightness', label: 'السطوع', min: 0.2, max: 2.5, step: 0.01, def: 1 },
    { key: 'exposure', label: 'التعريض (الإضاءة)', min: -1, max: 1, step: 0.01, def: 0 },
    { key: 'contrast', label: 'التباين', min: 0.2, max: 2.5, step: 0.01, def: 1 },
    { key: 'saturation', label: 'التشبّع', min: 0, max: 2.5, step: 0.01, def: 1 },
    { key: 'gamma', label: 'غاما', min: 0.5, max: 2, step: 0.01, def: 1 },
    { key: 'hue', label: 'تدوير اللون', min: -180, max: 180, step: 1, def: 0 },
    { key: 'warmth', label: 'الدفء', min: -1, max: 1, step: 0.01, def: 0 },
    { key: 'tint', label: 'الصبغة', min: -1, max: 1, step: 0.01, def: 0 },
    { key: 'blur', label: 'التمويه', min: 0, max: 20, step: 0.1, def: 0 },
    { key: 'sharpness', label: 'الحِدّة', min: 0, max: 3, step: 0.05, def: 1 },
    { key: 'vignette', label: 'تعتيم الحواف', min: 0, max: 1, step: 0.01, def: 0 },
  ];
  const ADJUST_FLAGS = [
    { key: 'auto_contrast', label: 'توازن تلقائي' },
    { key: 'unsharp', label: 'تحديد ذكي' },
    { key: 'grayscale', label: 'أبيض وأسود' },
    { key: 'sepia', label: 'سيبيا' },
  ];
  const ADJUST_PRESETS = [
    { id: 'orig', label: 'أصلي', v: {}, f: {} },
    { id: 'cinema', label: 'سينمائي', v: { contrast: 1.18, saturation: 0.92, warmth: -0.08, vignette: 0.25, brightness: 1.02 }, f: {} },
    { id: 'gold', label: 'ذهبي', v: { warmth: 0.38, saturation: 1.12, brightness: 1.03, vignette: 0.18, contrast: 1.05 }, f: {} },
    { id: 'studio', label: 'استوديو', v: { brightness: 1.05, contrast: 1.08, sharpness: 1.15 }, f: { auto_contrast: true, unsharp: true } },
    { id: 'hdr', label: 'HDR', v: { contrast: 1.22, brightness: 1.03, saturation: 1.15, sharpness: 1.25 }, f: { auto_contrast: true, unsharp: true } },
    { id: 'night', label: 'ليلي', v: { brightness: 0.92, exposure: 0.3, contrast: 1.1, vignette: 0.35, saturation: 1.05 }, f: {} },
    { id: 'bw', label: 'أبيض وأسود', v: { contrast: 1.18, brightness: 1.02 }, f: { grayscale: true } },
    { id: 'soft', label: 'ناعم', v: { blur: 0.8, brightness: 1.04, saturation: 1.06, warmth: 0.08 }, f: {} },
    { id: 'neon', label: 'نيون', v: { saturation: 1.55, contrast: 1.15, hue: 12, brightness: 1.03 }, f: {} },
  ];

  function adjustDefaults() {
    const values = {};
    ADJUST_DEFS.forEach((d) => { values[d.key] = d.def; });
    values.rotate = 0;
    return { values, flags: {} };
  }

  function adjustFilterCss(a) {
    const v = a.values, f = a.flags;
    const br = Math.max(0.05, (v.brightness || 1) * (1 + (v.exposure || 0) * 0.5) * (1 + (1 - (v.gamma || 1)) * 0.3));
    let css = `brightness(${br.toFixed(3)}) contrast(${v.contrast}) saturate(${v.saturation}) hue-rotate(${v.hue || 0}deg) blur(${v.blur || 0}px)`;
    if (v.warmth > 0) css += ` sepia(${(v.warmth * 0.4).toFixed(3)})`;
    else if (v.warmth < 0) css += ` hue-rotate(${(v.warmth * 20).toFixed(1)}deg)`;
    if (v.tint) css += ` hue-rotate(${(-v.tint * 22).toFixed(1)}deg)`;
    if (f.grayscale) css += ' grayscale(1)';
    if (f.sepia) css += ' sepia(1)';
    return css;
  }

  function applyAdjustPreview() {
    const p = $('#studio-edit-preview');
    if (!p) return;
    const a = state.adjust;
    p.style.filter = adjustFilterCss(a);
    p.style.transform = `rotate(${a.values.rotate || 0}deg) scaleX(${a.flags.flip_h ? -1 : 1}) scaleY(${a.flags.flip_v ? -1 : 1})`;
  }

  function renderAdjustUI() {
    const a = state.adjust;
    const box = $('#studio-edit-sliders');
    if (!box) return;
    box.innerHTML = '';
    ADJUST_DEFS.forEach((d) => {
      const row = document.createElement('div');
      row.className = 'slider-row';
      const top = document.createElement('div');
      top.className = 'slider-top';
      const lbl = document.createElement('span');
      lbl.textContent = d.label;
      const val = document.createElement('span');
      val.className = 'val';
      val.textContent = Number(a.values[d.key]).toFixed(2);
      top.append(lbl, val);
      const inp = document.createElement('input');
      inp.type = 'range'; inp.min = d.min; inp.max = d.max; inp.step = d.step;
      inp.value = a.values[d.key];
      inp.addEventListener('input', () => {
        a.values[d.key] = Number(inp.value);
        val.textContent = Number(inp.value).toFixed(2);
        a.preset = '';
        $$('#studio-edit-presets .preset-chip').forEach((c) => c.classList.remove('active'));
        applyAdjustPreview();
      });
      row.append(top, inp);
      box.appendChild(row);
    });
    let flagsBox = $('#studio-edit-flags');
    if (!flagsBox) {
      flagsBox = document.createElement('div');
      flagsBox.id = 'studio-edit-flags';
      flagsBox.className = 'preset-chips';
      flagsBox.style.marginBottom = '12px';
      box.after(flagsBox);
    }
    flagsBox.innerHTML = '';
    ADJUST_FLAGS.forEach((fl) => {
      const b = document.createElement('button');
      b.className = 'preset-chip' + (a.flags[fl.key] ? ' active' : '');
      b.type = 'button';
      b.textContent = fl.label;
      b.addEventListener('click', () => {
        a.flags[fl.key] = !a.flags[fl.key];
        b.classList.toggle('active', !!a.flags[fl.key]);
        a.preset = '';
        $$('#studio-edit-presets .preset-chip').forEach((c) => c.classList.remove('active'));
        applyAdjustPreview();
      });
      flagsBox.appendChild(b);
    });
    const pbox = $('#studio-edit-presets');
    pbox.innerHTML = '';
    ADJUST_PRESETS.forEach((p) => {
      const b = document.createElement('button');
      b.className = 'preset-chip' + (a.preset === p.id ? ' active' : '');
      b.type = 'button';
      b.textContent = p.label;
      b.addEventListener('click', () => applyAdjustPreset(p.id));
      pbox.appendChild(b);
    });
    applyAdjustPreview();
  }

  function applyAdjustPreset(id) {
    const p = ADJUST_PRESETS.find((x) => x.id === id) || ADJUST_PRESETS[0];
    const a = state.adjust;
    const d = adjustDefaults();
    Object.assign(d.values, p.v);
    Object.assign(d.flags, p.f);
    a.values = d.values;
    a.flags = d.flags;
    a.preset = p.id;
    a.presetLabel = p.id === 'orig' ? 'تعديل فوري' : 'تعديل فوري — ' + p.label;
    renderAdjustUI();
  }

  function resetAdjust() {
    const a = state.adjust;
    const d = adjustDefaults();
    a.values = d.values;
    a.flags = d.flags;
    a.preset = 'orig';
    a.presetLabel = 'تعديل فوري';
    renderAdjustUI();
  }

  function setStudioEditSource(src) {
    state.studioEdit = src || null;
    $('#studio-edit-result').innerHTML = '';
    const preview = $('#studio-edit-preview');
    const ph = $('#studio-edit-placeholder');
    const a = state.adjust;
    const d = adjustDefaults();
    a.src = src || null;
    a.values = d.values;
    a.flags = d.flags;
    a.preset = 'orig';
    a.presetLabel = 'تعديل فوري';
    a.before = '';
    if (src) {
      const url = src.dataUrl || src.media;
      preview.src = url;
      preview.classList.remove('hidden');
      ph.classList.add('hidden');
    } else {
      preview.removeAttribute('src');
      preview.classList.add('hidden');
      ph.classList.remove('hidden');
    }
    const quick = $('.edit-quick');
    if (quick) quick.classList.toggle('hidden', !src);
    renderAdjustUI();
  }

  function openStudioEdit(src) {
    openStudio('edit');
    $('#studio-edit-progress').classList.add('hidden');
    setStudioEditSource(src);
  }

  function showCompare(beforeUrl, afterUrl, ms, cleanUrl) {
    const box = $('#studio-edit-result');
    box.innerHTML = `<div class="cmp-card">
      <div class="cmp-head"><b>النتيجة الفورية</b><span class="speed-tag">${icon('i-zap')} ${ms ? ms + ' ms' : 'فوري'}</span></div>
      <div class="cmp" style="--pos:50%">
        <img class="cmp-after" src="${esc(afterUrl)}" alt="بعد" draggable="false">
        <img class="cmp-before" src="${esc(beforeUrl)}" alt="قبل" draggable="false">
        <span class="cmp-tag l">قبل</span><span class="cmp-tag r">بعد</span>
      </div>
      <input type="range" class="cmp-range" min="0" max="100" value="50" aria-label="مقارنة قبل وبعد">
      <div class="cmp-actions">
        <a class="btn-small" href="${esc(cleanUrl)}" download>${icon('i-download')} تنزيل</a>
        <button class="btn-small" data-cact="more">${icon('i-sliders')} تعديل المزيد</button>
        <button class="btn-small ghost" data-cact="view">${icon('i-eye')} عرض</button>
      </div>
    </div>`;
    const cmp = box.querySelector('.cmp');
    box.querySelector('.cmp-range').addEventListener('input', (e) => {
      cmp.style.setProperty('--pos', e.target.value + '%');
    });
    box.querySelector('[data-cact="more"]').addEventListener('click', () => {
      setStudioEditSource({ media: cleanUrl });
    });
    box.querySelector('[data-cact="view"]').addEventListener('click', () => openLightbox(cleanUrl, 'نتيجة التعديل'));
    box.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  }

  async function applyAdjust() {
    const a = state.adjust;
    if (!a.src) { toast('اختر صورة أولاً'); return; }
    const btn = $('#studio-edit-apply');
    if (btn.disabled) return;
    const ops = {};
    ADJUST_DEFS.forEach((d) => {
      const v = a.values[d.key];
      if (typeof v === 'number' && !isNaN(v) && Math.abs(v - d.def) > 1e-9) ops[d.key] = v;
    });
    if (a.values.rotate) ops.rotate = a.values.rotate;
    ADJUST_FLAGS.forEach((fl) => { if (a.flags[fl.key]) ops[fl.key] = true; });
    if (a.flags.flip_h) ops.flip_h = true;
    if (a.flags.flip_v) ops.flip_v = true;
    if (!Object.keys(ops).length) { toast('حرّك أي مؤشر أو اختر فلتراً أولاً'); return; }
    btn.disabled = true;
    const label = a.presetLabel || 'تعديل فوري';
    const beforeUrl = a.src.media || a.src.dataUrl;
    const old = btn.innerHTML;
    btn.innerHTML = '<span class="spinner"></span> جارٍ التطبيق...';
    try {
      const body = { ops, label };
      if (a.src.media) body.media = a.src.media;
      else body.image_base64 = a.src.dataUrl;
      const r = await api('/api/image/adjust', { method: 'POST', body });
      if (!r.url) throw new Error('لم تُرجع العملية نتيجة');
      const afterUrl = r.url;
      showCompare(beforeUrl, afterUrl + '?t=' + Date.now(), r.ms || 0, afterUrl);
      const d = adjustDefaults();
      a.src = { media: afterUrl };
      state.studioEdit = a.src;
      a.values = d.values;
      a.flags = d.flags;
      a.preset = 'orig';
      a.presetLabel = 'تعديل فوري';
      const pv = $('#studio-edit-preview');
      pv.src = afterUrl + '?t=' + Date.now();
      renderAdjustUI();
      state.galleryLoaded = false;
      refreshMe();
      toast(`تم التعديل خلال ${r.ms || 0} ms`);
    } catch (e) {
      toast(e.message || 'تعذّر تطبيق التعديل', 3600);
    } finally {
      btn.disabled = false;
      btn.innerHTML = old;
    }
  }

  function showStudioResult(boxSel, url, title) {
    const box = $(boxSel);
    box.innerHTML = '';
    const img = document.createElement('img');
    img.className = 'studio-result-img';
    img.src = url;
    img.alt = title || 'نتيجة';
    const actions = document.createElement('div');
    actions.className = 'studio-result-actions';
    const dl = document.createElement('a');
    dl.className = 'btn-small ghost'; dl.href = url; dl.download = '';
    dl.innerHTML = icon('i-download') + ' تنزيل';
    dl.style.textDecoration = 'none';
    const up = document.createElement('button');
    up.className = 'btn-small'; up.innerHTML = icon('i-wand') + ' تعديل سريع';
    up.addEventListener('click', () => { switchStudioTab('edit'); setStudioEditSource({ media: url }); });
    const open = document.createElement('button');
    open.className = 'btn-small ghost'; open.innerHTML = icon('i-eye') + ' عرض';
    open.addEventListener('click', () => openLightbox(url, title));
    actions.append(dl, up, open);
    box.append(img, actions);
    box.scrollIntoView({ block: 'nearest' });
  }

  async function studioGenerate() {
    const prompt = $('#studio-prompt').value.trim();
    if (!prompt) { toast('اكتب وصف الصورة'); return; }
    const btn = $('#studio-gen-btn');
    btn.disabled = true;
    const prog = $('#studio-gen-progress');
    const bar = $('#studio-gen-bar');
    const status = $('#studio-gen-status');
    $('#studio-gen-result').innerHTML = '';
    prog.classList.remove('hidden');
    bar.style.width = '4%';
    status.textContent = 'جارٍ تجهيز طلبك...';
    try {
      const j = await api('/api/generate/image', {
        method: 'POST',
        body: { prompt, width: state.studioSize.w, height: state.studioSize.h },
      });
      const g = await pollGeneration(j.generation.id, (gen) => {
        const pct = gen.progress || 0;
        bar.style.width = Math.max(4, pct) + '%';
        status.textContent = pct > 0 && pct < 100 ? `جارٍ التوليد... ${pct}%` : 'جارٍ تجهيز طلبك...';
      });
      prog.classList.add('hidden');
      if (g.status === 'done' && g.result_url) {
        showStudioResult('#studio-gen-result', g.result_url, prompt);
        state.galleryLoaded = false;
      } else {
        toast(friendlyGenError(g.error), 4000);
      }
      refreshMe();
    } catch (e) {
      prog.classList.add('hidden');
      toast(friendlyGenError(e.message), 4000);
    } finally {
      btn.disabled = false;
    }
  }

  async function studioEditRun() {
    if (!state.studioEdit) { toast('اختر صورة أولاً'); return; }
    const btn = $('#studio-edit-btn');
    btn.disabled = true;
    const prog = $('#studio-edit-progress');
    const bar = $('#studio-edit-bar');
    const status = $('#studio-edit-status');
    $('#studio-edit-result').innerHTML = '';
    prog.classList.remove('hidden');
    bar.style.width = '4%';
    status.textContent = 'جارٍ التحسين...';
    try {
      const body = { scale: state.studioScale, prompt: 'تحسين الصورة بالذكاء الاصطناعي' };
      if (state.studioEdit.media) body.media = state.studioEdit.media;
      else body.image_base64 = state.studioEdit.dataUrl;
      const j = await api('/api/generate/image_edit', { method: 'POST', body });
      const g = await pollGeneration(j.generation.id, (gen) => {
        const pct = gen.progress || 0;
        bar.style.width = Math.max(4, pct) + '%';
        status.textContent = pct > 0 && pct < 100 ? `جارٍ التحسين... ${pct}%` : 'جارٍ التحسين...';
      });
      prog.classList.add('hidden');
      if (g.status === 'done' && g.result_url) {
        showStudioResult('#studio-edit-result', g.result_url, 'صورة محسّنة');
        state.galleryLoaded = false;
      } else {
        toast(friendlyGenError(g.error), 4000);
      }
      refreshMe();
    } catch (e) {
      prog.classList.add('hidden');
      toast(friendlyGenError(e.message), 4000);
    } finally {
      btn.disabled = false;
    }
  }

  async function loadGallery() {
    const grid = $('#studio-gallery');
    const empty = $('#studio-gallery-empty');
    try {
      const j = await api('/api/generations');
      const all = (j.items || []).filter((g) => g.status === 'done' && g.result_url);
      const f = state.galleryFilter || 'all';
      const items = f === 'all' ? all : all.filter((g) => (g.kind || 'image') === f);
      $$('#gallery-filters .filter-chip').forEach((c) => c.classList.toggle('active', c.getAttribute('data-filter') === f));
      grid.innerHTML = '';
      empty.classList.toggle('hidden', items.length > 0);
      if (!items.length) empty.textContent = f === 'all' ? 'لا توجد صور في المعرض بعد.' : 'لا توجد نتائج في هذا التصنيف.';
      state.galleryLoaded = true;
      for (const g of items) {
        const isVideo = g.kind === 'video' || /\.mp4(\?|$)/i.test(g.result_url || '');
        const card = document.createElement('div');
        card.className = 'gallery-item';
        if (isVideo) {
          const vid = document.createElement('video');
          vid.src = g.result_url;
          vid.muted = true; vid.loop = true; vid.playsInline = true; vid.autoplay = true;
          vid.setAttribute('playsinline', '');
          vid.addEventListener('mouseenter', () => { const p = vid.play(); if (p && p.catch) p.catch(() => {}); });
          card.appendChild(vid);
        } else {
          const img = document.createElement('img');
          img.src = g.result_url;
          img.alt = g.prompt || 'صورة';
          img.loading = 'lazy';
          card.appendChild(img);
        }
        const meta = document.createElement('div');
        meta.className = 'gallery-meta';
        const pr = document.createElement('div');
        pr.className = 'g-prompt';
        const kindPrefix = g.kind === 'image_edit' ? 'AI · ' : g.kind === 'image_adjust' ? 'فوري · ' : g.kind === 'video' ? 'فيديو · ' : '';
        pr.textContent = kindPrefix + (g.prompt || '');
        pr.title = g.prompt || '';
        const acts = document.createElement('div');
        acts.className = 'gallery-actions';
        const dl = document.createElement('a');
        dl.href = g.result_url; dl.download = ''; dl.innerHTML = icon('i-download');
        if (!isVideo) {
          const up = document.createElement('button');
          up.innerHTML = icon('i-sliders') + ' تعديل';
          up.addEventListener('click', () => { switchStudioTab('edit'); setStudioEditSource({ media: g.result_url }); });
          acts.append(up, dl);
        } else {
          const op = document.createElement('a');
          op.href = g.result_url; op.target = '_blank'; op.rel = 'noopener'; op.innerHTML = icon('i-external');
          acts.append(op, dl);
        }
        meta.append(pr, acts);
        card.append(meta);
        grid.appendChild(card);
      }
    } catch (e) {
      grid.innerHTML = '';
      empty.classList.remove('hidden');
      empty.textContent = 'تعذّر تحميل المعرض.';
    }
  }

  // ---------- theme & accent ----------
  const ACCENTS = ['aurora', 'gold', 'ocean', 'emerald', 'rose'];
  function initTheme() {
    let t = 'dark', a = 'aurora';
    try { t = localStorage.getItem('simo_theme') || 'dark'; a = localStorage.getItem('simo_accent') || 'aurora'; } catch (_) {}
    document.documentElement.dataset.theme = t === 'light' ? 'light' : 'dark';
    document.documentElement.dataset.accent = ACCENTS.includes(a) ? a : 'aurora';
    syncThemePanel();
  }
  function setTheme(t) {
    document.documentElement.dataset.theme = t === 'light' ? 'light' : 'dark';
    try { localStorage.setItem('simo_theme', document.documentElement.dataset.theme); } catch (_) {}
    syncThemePanel();
  }
  function toggleTheme() { setTheme(document.documentElement.dataset.theme === 'light' ? 'dark' : 'light'); }
  function setAccent(a) {
    if (!ACCENTS.includes(a)) a = 'aurora';
    document.documentElement.dataset.accent = a;
    try { localStorage.setItem('simo_accent', a); } catch (_) {}
    syncThemePanel();
  }
  function cycleAccent() {
    const cur = document.documentElement.dataset.accent || 'aurora';
    setAccent(ACCENTS[(ACCENTS.indexOf(cur) + 1) % ACCENTS.length]);
    toast('لون الوهج: ' + document.documentElement.dataset.accent);
  }
  function syncThemePanel() {
    const t = document.documentElement.dataset.theme;
    const a = document.documentElement.dataset.accent;
    $$('.tp-theme').forEach((b) => b.classList.toggle('active', b.getAttribute('data-theme-set') === t));
    $$('.accent-dot').forEach((b) => b.classList.toggle('active', b.getAttribute('data-accent') === a));
  }
  function toggleThemePanel(force) {
    const p = $('#theme-panel');
    const show = typeof force === 'boolean' ? force : p.classList.contains('hidden');
    p.classList.toggle('hidden', !show);
    if (show) syncThemePanel();
  }

  // ---------- prompt enhancer ----------
  async function enhancePrompt(inputEl, btn, kind) {
    const text = (inputEl.value || '').trim();
    if (!text) { toast('اكتب وصفاً أولاً'); inputEl.focus(); return; }
    if (btn.disabled) return;
    btn.disabled = true;
    const old = btn.innerHTML;
    btn.innerHTML = '<span class="spinner"></span> جارٍ التحسين...';
    try {
      const j = await api('/api/enhance', { method: 'POST', body: { prompt: text, kind: kind || 'image' } });
      if (j.prompt) {
        inputEl.value = j.prompt;
        inputEl.dispatchEvent(new Event('input'));
        toast('تم تحسين الوصف');
      }
    } catch (e) {
      toast(e.message || 'تعذّر تحسين الوصف', 3600);
    } finally {
      btn.disabled = false;
      btn.innerHTML = old;
    }
  }

  // ---------- command palette ----------
  function paletteActions() {
    const acts = [
      { icon: 'i-plus', title: 'محادثة جديدة', sub: 'Ctrl+Shift+O', run: newChat },
      { icon: 'i-sparkles', title: 'استوديو — توليد صورة', sub: '', run: () => openStudio('generate') },
      { icon: 'i-sliders', title: 'استوديو — تعديل صورة فوري', sub: 'إضاءة وألوان وفلاتر', run: () => openStudio('edit') },
      { icon: 'i-gallery', title: 'المعرض', sub: '', run: () => openStudio('gallery') },
      { icon: 'i-globe', title: 'مواقعي — بناء ونشر المواقع', sub: 'DIMO PRO', run: () => openSites() },
      { icon: 'i-moon', title: 'تبديل المظهر (داكن / فاتح)', sub: '', run: toggleTheme },
      { icon: 'i-palette', title: 'تغيير لون الوهج', sub: '', run: cycleAccent },
    ];
    if (state.user && state.user.is_admin) acts.push({ icon: 'i-shield', title: 'لوحة الإدارة', sub: '', run: openAdmin });
    return acts;
  }
  function renderPalette() {
    const q = ($('#palette-input').value || '').trim().toLowerCase();
    const acts = paletteActions().filter((a) => !q || a.title.toLowerCase().includes(q) || (a.sub || '').toLowerCase().includes(q));
    state.paletteItems = acts;
    if (state.paletteIdx >= acts.length) state.paletteIdx = Math.max(0, acts.length - 1);
    const list = $('#palette-list');
    list.innerHTML = '';
    if (!acts.length) {
      const d = document.createElement('div');
      d.className = 'conv-empty';
      d.style.padding = '14px';
      d.textContent = 'لا توجد نتائج';
      list.appendChild(d);
      return;
    }
    acts.forEach((a, i) => {
      const b = document.createElement('button');
      b.className = 'palette-item' + (i === state.paletteIdx ? ' active' : '');
      b.innerHTML = `${icon(a.icon)}<span>${esc(a.title)}</span>${a.sub ? `<span class="pi-sub">${esc(a.sub)}</span>` : ''}`;
      b.addEventListener('click', () => { closePalette(); a.run(); });
      list.appendChild(b);
    });
  }
  function openPalette() {
    $('#palette-modal').classList.remove('hidden');
    const inp = $('#palette-input');
    inp.value = '';
    state.paletteIdx = 0;
    renderPalette();
    setTimeout(() => inp.focus(), 10);
  }
  function closePalette() { $('#palette-modal').classList.add('hidden'); }

  // ---------- sites (DIMO PRO) ----------
  function showSitesListView() {
    $('#sites-locked').classList.add('hidden');
    $('#sites-editor-view').classList.add('hidden');
    $('#sites-list-view').classList.remove('hidden');
    $('#site-back-btn').classList.add('hidden');
    $('#sites-modal-title').textContent = 'مواقعي';
  }

  async function openSites() {
    $('#sites-modal').classList.remove('hidden');
    showSitesListView();
    await loadSites();
  }
  function closeSites() { $('#sites-modal').classList.add('hidden'); setSiteDbView(false); }

  async function loadSites() {
    try {
      const j = await api('/api/sites');
      state.sites = j.items || [];
      state.sitesMeta = {
        can_publish: !!j.can_publish,
        sites_limit: j.sites_limit || 0,
        base_domain: j.base_domain || '',
        has_pil: !!j.has_pil,
      };
      state.sitesLoaded = true;
      if (!j.can_publish) {
        $('#sites-locked').classList.remove('hidden');
        $('#sites-list-view').classList.add('hidden');
        $('#sites-editor-view').classList.add('hidden');
        $('#site-back-btn').classList.add('hidden');
        $('#sites-modal-title').textContent = 'مواقعي';
        return;
      }
      showSitesListView();
      renderSitesList();
    } catch (e) {
      toast(e.message || 'تعذّر تحميل المواقع', 3200);
    }
  }

  function renderSitesList() {
    const grid = $('#sites-grid');
    const empty = $('#sites-empty');
    const meta = state.sitesMeta;
    const used = state.sites.length;
    $('#sites-count').textContent = meta.sites_limit ? `${used}/${meta.sites_limit} موقع` : `${used} موقع`;
    grid.innerHTML = '';
    empty.classList.toggle('hidden', state.sites.length > 0);
    for (const s of state.sites) {
      const card = document.createElement('div');
      card.className = 'site-card';
      const updated = (s.updated_at || '').replace('T', ' ').slice(0, 16);
      card.innerHTML = `<div class="sc-top">
          <div class="sc-title">${esc(s.title || 'موقع')}</div>
          ${s.published ? '<span class="badge ok">منشور</span>' : '<span class="badge warn">مسودة</span>'}
        </div>
        <div class="sc-slug">/s/${esc(s.slug)}/</div>
        <div class="sc-meta"><span>${icon('i-eye')} ${s.views || 0} مشاهدة</span><span>${icon('i-file')} ${s.files_count || 0} ملف</span><span>${icon('i-clock')} ${esc(updated)}</span></div>
        <div class="sc-actions"></div>`;
      const acts = card.querySelector('.sc-actions');
      const mk = (label, ic, cls, fn) => {
        const b = document.createElement('button');
        b.className = 'btn-small' + (cls ? ' ' + cls : '');
        b.innerHTML = icon(ic) + ' ' + label;
        b.addEventListener('click', fn);
        acts.appendChild(b);
        return b;
      };
      mk('تحرير', 'i-edit', '', () => openSiteEditor(s.id));
      mk('معاينة', 'i-eye', 'ghost', () => window.open(absUrl((s.urls && s.urls.path) || `/s/${s.slug}/`), '_blank', 'noopener'));
      if (s.published) mk('إلغاء النشر', 'i-lock', 'ghost', () => unpublishSite(s.id));
      else mk('نشر', 'i-globe', '', () => publishSite(s.id));
      mk('نسخ الرابط', 'i-link', 'ghost', async () => {
        const url = absUrl((s.urls && s.urls.path) || `/s/${s.slug}/`);
        try { await navigator.clipboard.writeText(url); toast('تم نسخ الرابط'); }
        catch (_) { toast(url); }
      });
      const zip = document.createElement('a');
      zip.className = 'btn-small ghost';
      zip.href = `/api/sites/${s.id}/zip`;
      zip.innerHTML = icon('i-download') + ' ZIP';
      acts.appendChild(zip);
      mk('حذف', 'i-trash', 'danger', async () => {
        if (!confirm(`حذف موقع «${s.title || s.slug}» نهائياً؟`)) return;
        try {
          await api('/api/sites/' + s.id, { method: 'DELETE' });
          toast('تم حذف الموقع');
          await loadSites();
        } catch (e) { toast(e.message || 'تعذّر الحذف', 3200); }
      });
      grid.appendChild(card);
    }
  }

  function _siteSlug() {
    const s = state.siteEdit;
    return s ? (s.slug || '') : '';
  }

  function updateSiteEditorUI() {
    const s = state.siteEdit;
    if (!s) return;
    $('#site-edit-title').value = s.title || '';
    $('#site-edit-slug').value = s.slug || '';
    const st = $('#site-edit-status');
    st.textContent = s.published ? 'منشور' : 'مسودة';
    st.className = 'badge ' + (s.published ? 'ok' : 'warn');
    $('#site-edit-views').textContent = `${s.views || 0} مشاهدة`;
    $('#site-zip').href = `/api/sites/${s.id}/zip`;
    $('#site-publish-btn').classList.toggle('hidden', !!s.published);
    $('#site-unpublish-btn').classList.toggle('hidden', !s.published);
    const open = $('#site-open-link');
    const copy = $('#site-copy-link');
    const urlsBox = $('#site-urls');
    if (s.published) {
      const pathUrl = (s.urls && s.urls.path) || `/s/${s.slug}/`;
      open.href = absUrl(pathUrl);
      open.classList.remove('hidden');
      copy.classList.remove('hidden');
      urlsBox.classList.remove('hidden');
      const base = state.sitesMeta.base_domain || '';
      const sub = s.urls && s.urls.subdomain;
      urlsBox.innerHTML = `<div class="su-row"><b>رابط المسار</b><code>${esc(absUrl(pathUrl))}</code></div>` +
        (sub
          ? `<div class="su-row"><b>الدومين الفرعي</b><code>${esc(sub)}</code></div>`
          : `<div class="su-row"><b>الدومين الفرعي</b><span class="admin-muted">${base ? esc(s.slug + '.' + base) + ' — فعّله بإعدادات النطاق من لوحة الإدارة' : 'اضبط «نطاق المواقع» من لوحة الإدارة لتفعيل الدومين الفرعي'}</span></div>`);
    } else {
      open.classList.add('hidden');
      copy.classList.add('hidden');
      urlsBox.classList.add('hidden');
    }
    $('#sites-modal-title').textContent = s.title || 'موقع';
  }

  function renderSiteFiles() {
    const list = $('#site-files-list');
    const s = state.siteEdit;
    if (!s) return;
    list.innerHTML = '';
    const paths = Object.keys(state.siteFiles);
    paths.sort((a, b) => (a === s.entry ? -1 : b === s.entry ? 1 : a.localeCompare(b)));
    for (const p of paths) {
      const el = document.createElement('div');
      el.className = 'site-file' + (p === state.siteActiveFile ? ' active' : '');
      el.innerHTML = `${icon('i-file')}<span class="sf-name">${esc(p)}</span>${p === s.entry ? '<span class="sf-entry">رئيسية</span>' : ''}<button class="sf-del" title="حذف الملف">${icon('i-x')}</button>`;
      el.addEventListener('click', (e) => {
        if (e.target.closest('.sf-del')) return;
        selectSiteFile(p);
      });
      el.querySelector('.sf-del').addEventListener('click', async (e) => {
        e.stopPropagation();
        if (!confirm(`حذف الملف ${p}؟`)) return;
        try {
          await api(`/api/sites/${s.id}/files?path=${encodeURIComponent(p)}`, { method: 'DELETE' });
          toast('تم حذف الملف');
          await loadSiteIntoEditor(s.id);
        } catch (err) { toast(err.message || 'لا يمكن حذف هذا الملف', 3200); }
      });
      list.appendChild(el);
    }
  }

  function selectSiteFile(path) {
    state.siteActiveFile = path;
    $('#site-file-path').textContent = path;
    $('#site-file-editor').value = state.siteFiles[path] != null ? state.siteFiles[path] : '';
    state.siteDirty = false;
    renderSiteFiles();
  }

  function reloadSitePreview() {
    const s = state.siteEdit;
    if (!s) return;
    $('#site-preview-frame').src = `/s/${encodeURIComponent(s.slug)}/?t=${Date.now()}`;
  }

  function setSiteDbView(show) {
    const dbv = $('#site-db-view');
    const ws = document.querySelector('#sites-editor-view .se-workspace');
    if (dbv) dbv.classList.toggle('hidden', !show);
    if (ws) ws.classList.toggle('hidden', !!show);
    const btn = $('#site-db-btn');
    if (btn) btn.classList.toggle('active', !!show);
  }

  async function loadSiteDb() {
    const s = state.siteEdit;
    if (!s) return;
    try {
      const j = await api(`/api/sites/${s.id}/data`);
      state.siteDb.collections = j.collections || [];
      state.siteDb.total = j.total || 0;
      if (!state.siteDb.collections.some((c) => c.name === state.siteDb.active)) {
        state.siteDb.active = state.siteDb.collections.length ? state.siteDb.collections[0].name : '';
      }
      $('#site-db-total').textContent = `(${state.siteDb.total} سجل)`;
      renderSiteDbCollections();
      if (state.siteDb.active) await loadSiteDbCollection(state.siteDb.active);
      else { state.siteDb.items = []; renderSiteDbRecords(); }
    } catch (e) {
      toast(e.message || 'تعذّر تحميل قاعدة البيانات', 3200);
    }
  }

  function renderSiteDbCollections() {
    const box = $('#site-db-collections');
    box.innerHTML = '';
    const cols = state.siteDb.collections;
    if (!cols.length) {
      const hint = document.createElement('div');
      hint.className = 'admin-muted db-empty-hint';
      hint.innerHTML = 'لا توجد مجموعات بعد — عند إرسال زائر لأي نموذج في الموقع عبر <code dir="ltr">api/messages</code> أو أي مجموعة مثل <code dir="ltr">api/bookings</code> ستظهر هنا تلقائياً.';
      box.appendChild(hint);
      return;
    }
    for (const c of cols) {
      const b = document.createElement('button');
      b.className = 'filter-chip db-coll-chip' + (c.name === state.siteDb.active ? ' active' : '');
      b.innerHTML = `<span dir="ltr">${esc(c.name)}</span> <span class="db-count">${c.count}</span>`;
      b.addEventListener('click', () => { state.siteDb.active = c.name; renderSiteDbCollections(); loadSiteDbCollection(c.name); });
      box.appendChild(b);
    }
  }

  async function loadSiteDbCollection(name) {
    const s = state.siteEdit;
    if (!s || !name) return;
    try {
      const j = await api(`/api/sites/${s.id}/data/${encodeURIComponent(name)}`);
      state.siteDb.items = j.items || [];
      renderSiteDbRecords();
    } catch (e) { toast(e.message || 'تعذّر تحميل السجلات', 3200); }
  }

  function renderSiteDbRecords() {
    const box = $('#site-db-records');
    box.innerHTML = '';
    const items = state.siteDb.items;
    const name = state.siteDb.active;
    if (!name) return;
    if (!items.length) {
      box.innerHTML = '<div class="empty-state">لا توجد سجلات في هذه المجموعة بعد — جرّب إرسال نموذج من الموقع المنشور أو المعاينة.</div>';
      return;
    }
    for (const rec of items) {
      const card = document.createElement('div');
      card.className = 'db-record';
      const head = document.createElement('div');
      head.className = 'db-record-head';
      const id = document.createElement('span');
      id.className = 'mono';
      id.dir = 'ltr';
      id.textContent = `#${rec.id} · ${(rec._created_at || '').replace('T', ' ').slice(0, 16)}`;
      const del = document.createElement('button');
      del.className = 'btn-small danger';
      del.innerHTML = icon('i-trash');
      del.title = 'حذف السجل';
      del.addEventListener('click', async () => {
        if (!confirm(`حذف السجل #${rec.id} من ${name}؟`)) return;
        try {
          await api(`/api/sites/${state.siteEdit.id}/data/${encodeURIComponent(name)}/${rec.id}`, { method: 'DELETE' });
          toast('تم حذف السجل');
          await loadSiteDb();
        } catch (e) { toast(e.message || 'تعذّر الحذف', 3200); }
      });
      head.append(id, del);
      const pre = document.createElement('pre');
      pre.dir = 'ltr';
      const clean = Object.assign({}, rec);
      delete clean.id; delete clean._created_at; delete clean._updated_at;
      pre.textContent = JSON.stringify(clean, null, 2);
      card.append(head, pre);
      box.appendChild(card);
    }
  }

  async function loadSiteIntoEditor(id) {
    try {
      const j = await api('/api/sites/' + id);
      const v = j.site;
      state.siteEdit = v;
      state.siteFiles = {};
      (v.files || []).forEach((f) => { state.siteFiles[f.path] = f.content; });
      const active = state.siteActiveFile && state.siteFiles[state.siteActiveFile] != null ? state.siteActiveFile : (state.siteFiles[v.entry] != null ? v.entry : Object.keys(state.siteFiles)[0] || '');
      $('#sites-locked').classList.add('hidden');
      $('#sites-list-view').classList.add('hidden');
      $('#sites-editor-view').classList.remove('hidden');
      $('#site-back-btn').classList.remove('hidden');
      state.siteDb = { collections: [], total: 0, active: '', items: [] };
      setSiteDbView(false);
      updateSiteEditorUI();
      selectSiteFile(active);
      state.siteActiveFile = active;
      reloadSitePreview();
    } catch (e) { toast(e.message || 'تعذّر فتح الموقع', 3200); }
  }

  async function openSiteEditor(id) {
    await loadSiteIntoEditor(id);
  }

  async function saveSiteFile() {
    const s = state.siteEdit;
    if (!s) return;
    const path = state.siteActiveFile;
    if (!path) return;
    const content = $('#site-file-editor').value;
    const btn = $('#site-save-file');
    btn.disabled = true;
    try {
      await api(`/api/sites/${s.id}/files`, { method: 'POST', body: { path, content } });
      state.siteFiles[path] = content;
      state.siteDirty = false;
      toast('تم حفظ الملف');
      reloadSitePreview();
      const meta = await api('/api/sites/' + s.id);
      state.siteEdit = meta.site;
      state.sites = state.sites.map((x) => (x.id === s.id ? { ...x, ...meta.site, files: undefined } : x));
      updateSiteEditorUI();
    } catch (e) { toast(e.message || 'تعذّر الحفظ', 3200); }
    finally { btn.disabled = false; }
  }

  function starterForFile(path) {
    const ext = (path.split('.').pop() || '').toLowerCase();
    if (ext === 'html' || ext === 'htm') {
      const css = state.siteFiles['styles.css'] != null ? '\n<link rel="stylesheet" href="styles.css">' : '';
      return `<!DOCTYPE html>\n<html lang="ar" dir="rtl">\n<head>\n<meta charset="UTF-8">\n<meta name="viewport" content="width=device-width, initial-scale=1.0">\n<title>صفحة جديدة</title>${css}\n</head>\n<body>\n<h1>مرحباً</h1>\n</body>\n</html>\n`;
    }
    if (ext === 'css') return 'body{font-family:Cairo,system-ui,sans-serif;margin:0;padding:24px;}\n';
    if (ext === 'js') return '// اكتب الكود هنا\n';
    if (ext === 'json') return '{}\n';
    return '';
  }

  async function addSiteFile() {
    const s = state.siteEdit;
    if (!s) return;
    const inp = $('#site-newfile-input');
    let path = (inp.value || '').trim().replace(/\\/g, '/').replace(/^\/+/, '');
    if (!path) { toast('اكتب اسم الملف'); return; }
    if (path.endsWith('/')) { toast('اكتب اسماً كاملاً للملف'); return; }
    if (!/\.[a-z0-9]+$/i.test(path)) path += '.html';
    if (state.siteFiles[path] != null) { toast('الملف موجود بالفعل'); selectSiteFile(path); inp.value = ''; return; }
    try {
      const content = starterForFile(path);
      await api(`/api/sites/${s.id}/files`, { method: 'POST', body: { path, content } });
      state.siteFiles[path] = content;
      inp.value = '';
      selectSiteFile(path);
      state.siteActiveFile = path;
      selectSiteFile(path);
      toast('تم إنشاء الملف');
      reloadSitePreview();
    } catch (e) { toast(e.message || 'تعذّر إنشاء الملف', 3200); }
  }

  async function saveSiteMeta() {
    const s = state.siteEdit;
    if (!s) return;
    const title = $('#site-edit-title').value.trim() || 'موقعي';
    let slug = $('#site-edit-slug').value.trim().toLowerCase().replace(/[^a-z0-9-]/g, '');
    if (!slug) { toast('اكتب رابطاً صالحاً (أحرف إنجليزية وأرقام و-)'); return; }
    try {
      const j = await api('/api/sites/' + s.id, { method: 'PATCH', body: { title, slug } });
      const slugChanged = j.site.slug !== s.slug;
      state.siteEdit = Object.assign({}, s, j.site, { files: s.files });
      state.siteFiles = state.siteFiles; // keep local
      state.sites = state.sites.map((x) => (x.id === s.id ? Object.assign({}, x, j.site, { files: undefined }) : x));
      updateSiteEditorUI();
      if (slugChanged) reloadSitePreview();
      toast('تم حفظ البيانات');
    } catch (e) { toast(e.message || 'تعذّر الحفظ', 3200); }
  }

  async function publishSite(id) {
    try {
      const j = await api(`/api/sites/${id}/publish`, { method: 'POST', body: {} });
      if (state.siteEdit && state.siteEdit.id === id) {
        state.siteEdit = Object.assign({}, state.siteEdit, j.site, { files: state.siteEdit.files });
        updateSiteEditorUI();
      }
      state.sites = state.sites.map((x) => (x.id === id ? Object.assign({}, x, j.site || {}, { published: true }) : x));
      if (!$('#sites-list-view').classList.contains('hidden')) renderSitesList();
      toast('تم نشر الموقع بنجاح');
      return j;
    } catch (e) { toast(e.message || 'تعذّر النشر', 3600); return null; }
  }

  async function unpublishSite(id) {
    try {
      const j = await api(`/api/sites/${id}/unpublish`, { method: 'POST', body: {} });
      if (state.siteEdit && state.siteEdit.id === id) {
        state.siteEdit = Object.assign({}, state.siteEdit, j.site, { files: state.siteEdit.files });
        updateSiteEditorUI();
      }
      state.sites = state.sites.map((x) => (x.id === id ? Object.assign({}, x, { published: false }) : x));
      if (!$('#sites-list-view').classList.contains('hidden')) renderSitesList();
      toast('تم إلغاء نشر الموقع');
    } catch (e) { toast(e.message || 'تعذّر إلغاء النشر', 3200); }
  }

  async function startSiteGen() {
    const prompt = $('#site-prompt').value.trim();
    if (prompt.length < 5) { toast('اكتب وصفاً أوضح للموقع'); return; }
    if (state.siteJobId) return;
    const btn = $('#site-gen-btn');
    const prog = $('#site-gen-progress');
    const status = $('#site-gen-status');
    const chars = $('#site-gen-chars');
    const bar = $('#site-gen-bar');
    const tail = $('#site-gen-tail');
    const title = $('#site-title').value.trim();
    btn.disabled = true;
    prog.classList.remove('hidden');
    status.textContent = 'جارٍ تجهيز طلبك...';
    chars.textContent = '';
    bar.style.width = '3%';
    tail.textContent = '';
    tail.classList.add('hidden');
    try {
      const j = await api('/api/sites/generate', { method: 'POST', body: { prompt, title: title || undefined } });
      state.siteJobId = j.job_id;
      const started = Date.now();
      let job = null;
      while (true) {
        if (Date.now() - started > 9 * 60 * 1000) throw new Error('انتهت مدة الانتظار');
        await sleep(450);
        const r = await api('/api/sites/jobs/' + j.job_id);
        job = r.job;
        if (job.stage) status.textContent = job.stage;
        const n = job.chars || 0;
        if (n) {
          chars.textContent = n.toLocaleString('en-US') + ' حرف';
          bar.style.width = Math.min(95, 5 + n / 70) + '%';
        }
        if (job.tail) {
          tail.textContent = job.tail.length > 1600 ? job.tail.slice(-1600) : job.tail;
          tail.classList.remove('hidden');
          tail.scrollTop = tail.scrollHeight;
        }
        if (job.status === 'done' || job.status === 'failed') break;
      }
      state.siteJobId = null;
      prog.classList.add('hidden');
      btn.disabled = false;
      if (job.status === 'done') {
        toast('تم بناء الموقع — يمكنك الآن تحريره ونشره');
        $('#site-prompt').value = '';
        await loadSites();
        if (job.site_id) await openSiteEditor(job.site_id);
      } else {
        toast(job.error || 'تعذّر بناء الموقع', 4500);
      }
    } catch (e) {
      state.siteJobId = null;
      prog.classList.add('hidden');
      btn.disabled = false;
      toast(e.message || 'تعذّر بناء الموقع', 4200);
    }
  }

  // ---------- usage / me ----------
  function updateUsage(usage) {
    if (!state.user || !usage) return;
    const u = state.user.usage;
    if (!u) return;
    if (typeof usage.chats === 'number') u.chats = usage.chats;
    if (typeof usage.generations === 'number') u.generations = usage.generations;
    renderQuota();
  }

  function renderQuota() {
    if (!state.user) return;
    const u = state.user.usage;
    const plan = state.user.plan_info;
    if (!u || !plan) return;
    $('#quota-chats').textContent = `${u.chats}/${u.chats_limit}`;
    $('#quota-gens').textContent = `${u.generations}/${u.generations_limit}`;
    $('#quota-chats-bar').style.width = Math.min(100, Math.round(u.chats / Math.max(1, u.chats_limit) * 100)) + '%';
    $('#quota-gens-bar').style.width = Math.min(100, Math.round(u.generations / Math.max(1, u.generations_limit) * 100)) + '%';
    $('#quota-plan').textContent = 'الخطة الحالية: ' + plan.title;
  }

  async function refreshMe() {
    try {
      const j = await api('/api/me');
      if (j.user) {
        state.user = j.user;
        renderQuota();
        updateModelUI();
        if (state.mode === 'video') renderModeExtra();
        renderProviderBanner(j);
      }
    } catch (_) {}
  }

  function renderProviderBanner(data) {
    const b = $('#provider-banner');
    const msgs = [];
    if (data && data.chat_ready === false) msgs.push('مزوّد المحادثة متوقف مؤقتاً — يمكن للمدير تفعيله من لوحة الإدارة.');
    if (data && data.image_ready === false) msgs.push('مزوّد الصور متوقف مؤقتاً — يمكن للمدير تفعيله من لوحة الإدارة.');
    if (msgs.length) { b.textContent = msgs.join(' '); b.classList.remove('hidden'); }
    else b.classList.add('hidden');
  }

  function updateUserUI() {
    const u = state.user;
    if (!u) return;
    const initial = (u.name || u.email || 'S').trim().charAt(0).toUpperCase() || 'S';
    $('#topbar-avatar').textContent = initial;
    $('#user-avatar').textContent = initial;
    $('#user-name').textContent = u.name || 'مستخدم';
    $('#user-email').textContent = u.email;
    $('#admin-btn').classList.toggle('hidden', !u.is_admin);
    renderQuota();
    updateModelUI();
  }

  // ---------- notifications ----------
  async function loadNotifications(openPanel) {
    try {
      const j = await api('/api/notifications');
      const items = j.items || [];
      const list = $('#notif-list');
      list.innerHTML = '';
      if (!items.length) {
        const d = document.createElement('div');
        d.className = 'conv-empty';
        d.textContent = 'لا توجد إشعارات';
        list.appendChild(d);
      }
      for (const n of items) {
        const el = document.createElement('div');
        el.className = 'notif-item' + (n.read ? '' : ' unread');
        el.textContent = n.text;
        const small = document.createElement('small');
        small.textContent = (n.created_at || '').replace('T', ' ');
        el.appendChild(small);
        list.appendChild(el);
      }
      if (openPanel) {
        $('#notif-panel').classList.toggle('hidden');
        api('/api/notifications/read', { method: 'POST', body: {} }).catch(() => {});
        $('#bell-count').classList.add('hidden');
      }
    } catch (_) {}
  }

  // ---------- ads popup ----------
  async function maybeShowAd(context) {
    if (state.adShown) return;
    try {
      const j = await api('/api/ads/eligible?context=' + encodeURIComponent(context || 'home'));
      const ad = (j.items || [])[0];
      if (!ad) return;
      state.adShown = true;
      showAdModal(ad);
    } catch (_) {}
  }

  function showAdModal(ad) {
    const modal = $('#ad-modal');
    $('#ad-title').textContent = ad.title || '';
    $('#ad-desc').textContent = ad.description || '';
    const imgWrap = $('#ad-image-wrap');
    if (ad.image_url) { $('#ad-image').src = ad.image_url; imgWrap.classList.remove('hidden'); }
    else imgWrap.classList.add('hidden');
    const link = $('#ad-link');
    if (ad.link_url) {
      link.href = ad.link_url;
      link.textContent = ad.button_text || 'زيارة';
      link.classList.remove('hidden');
      link.onclick = () => {
        api(`/api/ads/${ad.id}/event`, { method: 'POST', body: { type: 'click' } }).catch(() => {});
      };
    } else { link.classList.add('hidden'); link.onclick = null; }
    const closeBtn = $('#ad-close');
    const closeText = ad.close_text || 'إغلاق';
    closeBtn.textContent = closeText;
    closeBtn.onclick = () => {
      api(`/api/ads/${ad.id}/event`, { method: 'POST', body: { type: 'close' } }).catch(() => {});
      modal.classList.add('hidden');
    };
    modal.classList.remove('hidden');
    api(`/api/ads/${ad.id}/event`, { method: 'POST', body: { type: 'view' } }).catch(() => {});
  }

  // ---------- redeem ----------
  async function redeemCode() {
    const input = $('#redeem-input');
    const code = input.value.trim();
    if (!code) { toast('أدخل الكود'); return; }
    try {
      const j = await api('/api/redeem', { method: 'POST', body: { code } });
      state.user = j.user;
      input.value = '';
      updateUserUI();
      toast('تم تفعيل الاشتراك بنجاح');
    } catch (e) { toast(e.message || 'الكود غير صحيح'); }
  }

  // ---------- admin panel ----------
  let adminTab = 'stats';

  function openAdmin() {
    $('#admin-modal').classList.remove('hidden');
    switchAdminTab('stats');
  }
  function closeAdmin() { $('#admin-modal').classList.add('hidden'); }

  function switchAdminTab(tab) {
    adminTab = tab;
    $$('.admin-tab').forEach((b) => b.classList.toggle('active', b.getAttribute('data-atab') === tab));
    const box = $('#admin-content');
    box.innerHTML = '<div class="admin-muted">جارٍ التحميل...</div>';
    const loaders = {
      stats: adminStats, users: adminUsers, codes: adminCodes, providers: adminProviders,
      ads: adminAds, logs: adminLogs, errors: adminErrors, settings: adminSettings, usage: adminUsage,
    };
    (loaders[tab] || adminStats)(box);
  }

  async function adminStats(box) {
    try {
      const j = await api('/api/admin/stats');
      const s = j.stats;
      const cards = [
        ['المستخدمون', s.users], ['المحادثات', s.conversations], ['الرسائل', s.messages],
        ['أكواد الاشتراك', s.codes], ['المزوّدات', `${s.active_providers}/${s.providers}`],
        ['الصور المولّدة', s.generations], ['الإعلانات', s.ads], ['الأخطاء', s.errors],
        ['المواقع', s.sites != null ? s.sites : 0], ['مواقع منشورة', s.published_sites != null ? s.published_sites : 0],
      ];
      box.innerHTML = '<div class="admin-grid">' + cards.map(([l, v]) =>
        `<div class="stat-card"><div class="stat-num">${esc(v)}</div><div class="stat-label">${esc(l)}</div></div>`).join('') + '</div>' +
        `<div class="admin-muted" style="margin-top:12px">الصيانة: ${s.maintenance ? 'مفعّلة' : 'متوقفة'} · الوضع التجريبي: ${s.dry_run ? 'مفعّل' : 'متوقف'}</div>`;
    } catch (e) { box.innerHTML = `<div class="admin-muted">${esc(e.message)}</div>`; }
  }

  async function adminUsers(box) {
    box.innerHTML = `<div class="admin-form-grid"><input id="adm-user-q" placeholder="ابحث بالبريد أو الاسم..."><button class="btn-small" id="adm-user-search">بحث</button></div><div id="adm-users-list"></div>`;
    const listEl = () => $('#adm-users-list');
    async function load(q) {
      listEl().innerHTML = '<div class="admin-muted">جارٍ التحميل...</div>';
      try {
        const j = await api('/api/admin/users' + (q ? '?q=' + encodeURIComponent(q) : ''));
        const items = j.items || [];
        listEl().innerHTML = '';
        for (const u of items) {
          const card = document.createElement('div');
          card.className = 'admin-card';
          card.innerHTML = `<div class="admin-row between"><b>${esc(u.name || '—')}</b><span class="admin-muted">#${u.id} · ${esc(u.email)}</span></div>
            <div class="admin-row" style="margin-top:8px">
              <select class="admin-inline-input" data-f="plan" style="width:auto">
                <option value="free">FREE</option><option value="simo_pro">SIMO PRO</option><option value="dimo_pro">DIMO PRO</option>
              </select>
              <input class="admin-inline-input" data-f="balance" type="number" step="0.1" placeholder="الرصيد" style="width:90px">
              <label class="toggle-pill"><input type="checkbox" data-f="blocked"> حظر</label>
              <label class="toggle-pill"><input type="checkbox" data-f="is_admin"> مدير</label>
              <button class="btn-small" data-act="save">حفظ</button>
            </div>
            <div class="admin-row" style="margin-top:8px">
              <input class="admin-inline-input" data-f="notify" placeholder="إشعار لهذا المستخدم..." style="flex:1">
              <button class="btn-small" data-act="notify">إرسال إشعار</button>
            </div>`;
          card.querySelector('[data-f="plan"]').value = u.plan;
          card.querySelector('[data-f="balance"]').value = u.balance;
          card.querySelector('[data-f="blocked"]').checked = !!u.blocked;
          card.querySelector('[data-f="is_admin"]').checked = !!u.is_admin;
          card.querySelector('[data-act="save"]').addEventListener('click', async () => {
            try {
              await api('/api/admin/users/' + u.id, {
                method: 'PATCH',
                body: {
                  plan: card.querySelector('[data-f="plan"]').value,
                  balance: Number(card.querySelector('[data-f="balance"]').value || 0),
                  blocked: card.querySelector('[data-f="blocked"]').checked,
                  is_admin: card.querySelector('[data-f="is_admin"]').checked,
                },
              });
              toast('تم حفظ المستخدم');
            } catch (e) { toast(e.message); }
          });
          card.querySelector('[data-act="notify"]').addEventListener('click', async () => {
            const inp = card.querySelector('[data-f="notify"]');
            const text = inp.value.trim();
            if (!text) { toast('اكتب نص الإشعار'); return; }
            try {
              await api(`/api/admin/users/${u.id}/notify`, { method: 'POST', body: { text } });
              inp.value = '';
              toast('تم إرسال الإشعار');
            } catch (e) { toast(e.message); }
          });
          listEl().appendChild(card);
        }
        if (!items.length) listEl().innerHTML = '<div class="admin-muted">لا يوجد مستخدمون.</div>';
      } catch (e) { listEl().innerHTML = `<div class="admin-muted">${esc(e.message)}</div>`; }
    }
    $('#adm-user-search').addEventListener('click', () => load($('#adm-user-q').value.trim()));
    $('#adm-user-q').addEventListener('keydown', (e) => { if (e.key === 'Enter') load($('#adm-user-q').value.trim()); });
    load('');
  }

  async function adminCodes(box) {
    box.innerHTML = `<div class="admin-card">
      <div class="admin-form-grid">
        <select id="adm-code-plan"><option value="simo_pro">SIMO PRO — 1$</option><option value="dimo_pro">DIMO PRO — 3$</option></select>
        <input id="adm-code-days" type="number" value="30" min="1" placeholder="الصلاحية بالأيام">
        <input id="adm-code-uses" type="number" value="1" min="1" placeholder="عدد الاستخدامات">
        <input id="adm-code-count" type="number" value="1" min="1" max="50" placeholder="عدد الأكواد">
      </div>
      <button class="btn-primary" id="adm-code-create">إنشاء أكواد</button>
    </div><div class="admin-list" id="adm-codes-list"></div>`;
    async function load() {
      const list = $('#adm-codes-list');
      list.innerHTML = '<div class="admin-muted">جارٍ التحميل...</div>';
      try {
        const j = await api('/api/admin/codes');
        list.innerHTML = '';
        for (const c of (j.items || [])) {
          const el = document.createElement('div');
          el.className = 'admin-list-item admin-row between';
          el.innerHTML = `<div><span class="admin-code">${esc(c.code)}</span>
            <span class="admin-badge accent">${esc(c.plan)}</span>
            <span class="admin-badge">${c.uses}/${c.max_uses}</span>
            <span class="admin-muted"> ${esc((c.expires_at || '').slice(0, 10))}${c.used_by_email ? ' · ' + esc(c.used_by_email) : ''}</span></div>
            <div class="admin-row">
              <label class="toggle-pill"><input type="checkbox" ${c.active ? 'checked' : ''}> نشط</label>
              <button class="btn-small ghost" data-act="copy">نسخ</button>
              <button class="btn-small danger" data-act="del">حذف</button>
            </div>`;
          el.querySelector('[data-act="copy"]').addEventListener('click', async () => {
            try { await navigator.clipboard.writeText(c.code); toast('تم نسخ الكود'); } catch (_) { toast('تعذّر النسخ'); }
          });
          el.querySelector('input[type=checkbox]').addEventListener('change', async (e) => {
            try { await api('/api/admin/codes/' + c.id, { method: 'PATCH', body: { active: e.target.checked } }); }
            catch (err) { toast(err.message); }
          });
          el.querySelector('[data-act="del"]').addEventListener('click', async () => {
            if (!confirm('حذف هذا الكود؟')) return;
            try { await api('/api/admin/codes/' + c.id, { method: 'DELETE' }); load(); } catch (err) { toast(err.message); }
          });
          list.appendChild(el);
        }
        if (!(j.items || []).length) list.innerHTML = '<div class="admin-muted">لا توجد أكواد بعد.</div>';
      } catch (e) { list.innerHTML = `<div class="admin-muted">${esc(e.message)}</div>`; }
    }
    $('#adm-code-create').addEventListener('click', async () => {
      try {
        await api('/api/admin/codes', {
          method: 'POST',
          body: {
            plan: $('#adm-code-plan').value,
            days: Number($('#adm-code-days').value || 30),
            max_uses: Number($('#adm-code-uses').value || 1),
            count: Number($('#adm-code-count').value || 1),
          },
        });
        toast('تم إنشاء الأكواد');
        load();
      } catch (e) { toast(e.message); }
    });
    load();
  }

  async function adminProviders(box) {
    try {
      const j = await api('/api/admin/providers');
      const items = j.items || [];
      box.innerHTML = `<div class="admin-lock-note"><span>🔒</span><div><b>المزوّدان المدمجان فقط</b><br>
        المحادثة عبر <b>NoRestrict</b> وتوليد الصور وتحسينها عبر <b>Artov</b> — لا يمكن إضافة أي مزوّد آخر أو حذفهما، يمكن فقط تفعيلهما أو إيقافهما مؤقتاً واختبار الاتصال.</div></div><div id="adm-providers-list"></div>`;
      const list = $('#adm-providers-list');
      for (const p of items) {
        const kindLabel = p.kind === 'chat' ? 'محادثة' : 'صور';
        const card = document.createElement('div');
        card.className = 'admin-card';
        card.innerHTML = `<div class="admin-row between">
            <div><b>${esc(p.name)}</b> <span class="admin-badge accent">${kindLabel}</span> <span class="admin-badge">مدمج</span>
              ${p.enabled ? '<span class="admin-badge ok">مفعّل</span>' : '<span class="admin-badge bad">موقوف</span>'}</div>
            <div class="admin-row">
              <label class="toggle-pill"><input type="checkbox" ${p.enabled ? 'checked' : ''}> مفعّل</label>
              <button class="btn-small" data-act="test">اختبار الاتصال</button>
            </div>
          </div>
          <div class="admin-muted" style="margin-top:6px">${esc(p.api_url)} ${p.models ? '· ' + esc(p.models) : ''}</div>
          <div class="admin-muted" id="test-${p.id}" style="margin-top:4px">${p.last_test_at ? 'آخر اختبار: ' + esc(p.last_test_at.replace('T', ' ')) + (p.last_test_ok ? ' — ✅ ناجح' : ' — ❌ فشل' + (p.last_error ? ': ' + esc(p.last_error) : '')) : ''}</div>`;
        card.querySelector('input[type=checkbox]').addEventListener('change', async (e) => {
          try {
            await api('/api/admin/providers/' + p.id, { method: 'PATCH', body: { enabled: e.target.checked } });
            toast(e.target.checked ? 'تم تفعيل المزوّد' : 'تم إيقاف المزوّد');
            adminProviders(box);
            refreshMe();
          } catch (err) { toast(err.message); e.target.checked = !e.target.checked; }
        });
        card.querySelector('[data-act="test"]').addEventListener('click', async (e) => {
          const btn = e.target;
          btn.disabled = true;
          const out = card.querySelector('#test-' + p.id);
          out.textContent = 'جارٍ الاختبار...';
          try {
            const r = await api(`/api/admin/providers/${p.id}/test`, { method: 'POST', body: {} });
            out.textContent = r.test_ok ? '✅ الاتصال ناجح — ' + (r.detail || '') : '❌ فشل الاتصال — ' + (r.detail || '');
          } catch (err) { out.textContent = '❌ ' + err.message; }
          finally { btn.disabled = false; }
        });
        list.appendChild(card);
      }
    } catch (e) { box.innerHTML = `<div class="admin-muted">${esc(e.message)}</div>`; }
  }

  async function adminAds(box) {
    box.innerHTML = `<div class="admin-card">
      <div class="admin-form-grid">
        <input id="adm-ad-title" placeholder="العنوان *">
        <input id="adm-ad-desc" placeholder="الوصف">
        <input id="adm-ad-img" placeholder="رابط الصورة">
        <input id="adm-ad-link" placeholder="رابط الزر">
        <input id="adm-ad-btn" placeholder="نص الزر">
        <select id="adm-ad-aud"><option value="all">الجميع</option><option value="free">FREE</option><option value="simo_pro">SIMO PRO</option><option value="dimo_pro">DIMO PRO</option></select>
        <select id="adm-ad-trig"><option value="home">عند الدخول للرئيسية</option><option value="login">بعد تسجيل الدخول</option><option value="any">أي وقت</option></select>
        <input id="adm-ad-prio" type="number" placeholder="الأولوية" value="0">
        <input id="adm-ad-max" type="number" placeholder="أقصى ظهور" value="3">
        <input id="adm-ad-cool" type="number" placeholder="التبريد بالثواني" value="300">
      </div>
      <button class="btn-primary" id="adm-ad-create">إضافة إعلان</button>
    </div><div id="adm-ads-list"></div>`;
    async function load() {
      const list = $('#adm-ads-list');
      list.innerHTML = '<div class="admin-muted">جارٍ التحميل...</div>';
      try {
        const j = await api('/api/admin/ads');
        list.innerHTML = '';
        for (const a of (j.items || [])) {
          const el = document.createElement('div');
          el.className = 'admin-card';
          el.innerHTML = `<div class="admin-row between">
              <div><b>${esc(a.title)}</b> <span class="admin-badge">${esc(a.audience)}</span> <span class="admin-badge">${esc(a.trigger_type)}</span>
                <span class="admin-muted">👁 ${a.views} · 🖱 ${a.clicks}</span></div>
              <div class="admin-row">
                <label class="toggle-pill"><input type="checkbox" ${a.active ? 'checked' : ''}> نشط</label>
                <button class="btn-small danger" data-act="del">حذف</button>
              </div>
            </div>
            <div class="admin-muted" style="margin-top:4px">${esc(a.description || '')} ${a.link_url ? '→ ' + esc(a.link_url) : ''}</div>`;
          el.querySelector('input[type=checkbox]').addEventListener('change', async (e) => {
            try { await api('/api/admin/ads/' + a.id, { method: 'PATCH', body: { active: e.target.checked } }); }
            catch (err) { toast(err.message); }
          });
          el.querySelector('[data-act="del"]').addEventListener('click', async () => {
            if (!confirm('حذف هذا الإعلان؟')) return;
            try { await api('/api/admin/ads/' + a.id, { method: 'DELETE' }); load(); } catch (err) { toast(err.message); }
          });
          list.appendChild(el);
        }
        if (!(j.items || []).length) list.innerHTML = '<div class="admin-muted">لا توجد إعلانات.</div>';
      } catch (e) { list.innerHTML = `<div class="admin-muted">${esc(e.message)}</div>`; }
    }
    $('#adm-ad-create').addEventListener('click', async () => {
      const title = $('#adm-ad-title').value.trim();
      if (!title) { toast('العنوان مطلوب'); return; }
      try {
        await api('/api/admin/ads', {
          method: 'POST',
          body: {
            title,
            description: $('#adm-ad-desc').value.trim(),
            image_url: $('#adm-ad-img').value.trim(),
            link_url: $('#adm-ad-link').value.trim(),
            button_text: $('#adm-ad-btn').value.trim(),
            audience: $('#adm-ad-aud').value,
            trigger_type: $('#adm-ad-trig').value,
            priority: Number($('#adm-ad-prio').value || 0),
            max_impressions: Number($('#adm-ad-max').value || 3),
            cooldown_seconds: Number($('#adm-ad-cool').value || 300),
          },
        });
        toast('تمت إضافة الإعلان');
        load();
      } catch (e) { toast(e.message); }
    });
    load();
  }

  async function adminLogs(box) {
    try {
      const j = await api('/api/admin/logs');
      box.innerHTML = '<div class="admin-list">' + (j.items || []).map((l) =>
        `<div class="admin-list-item"><b>${esc(l.action)}</b> <span class="admin-muted">${esc((l.created_at || '').replace('T', ' '))} ${l.user_id ? '· user ' + l.user_id : ''}</span><div class="admin-muted">${esc(l.detail || '')}</div></div>`
      ).join('') + '</div>';
      if (!(j.items || []).length) box.innerHTML = '<div class="admin-muted">لا توجد سجلات.</div>';
    } catch (e) { box.innerHTML = `<div class="admin-muted">${esc(e.message)}</div>`; }
  }

  async function adminErrors(box) {
    try {
      const j = await api('/api/admin/errors');
      box.innerHTML = '<div class="admin-list">' + (j.items || []).map((l) =>
        `<div class="admin-list-item"><b>${esc(l.source || '')}</b> <span class="admin-muted">${esc((l.created_at || '').replace('T', ' '))}</span><div class="admin-muted" style="direction:ltr;text-align:left">${esc(l.message || '')}</div></div>`
      ).join('') + '</div>';
      if (!(j.items || []).length) box.innerHTML = '<div class="admin-muted">لا توجد أخطاء.</div>';
    } catch (e) { box.innerHTML = `<div class="admin-muted">${esc(e.message)}</div>`; }
  }

  async function adminSettings(box) {
    try {
      const j = await api('/api/admin/settings');
      const s = j.settings;
      box.innerHTML = `<div class="admin-card">
        <div class="admin-form-grid">
          <div><label class="field-label">اسم الموقع</label><input id="adm-set-name" value="${esc(s.site_name)}"></div>
          <div><label class="field-label">شخصية المحادثة (NoRestrict)</label>
            <select id="adm-set-persona">
              <option value="normal">عادية</option><option value="concise">مختصرة</option>
              <option value="detailed">مفصّلة</option><option value="creative">إبداعية</option>
            </select></div>
          <div><label class="field-label">نطاق الدومين الفرعي للمواقع (مثال: simoai.com)</label><input id="adm-set-sites-domain" dir="ltr" placeholder="simoai.com" value="${esc(s.sites_base_domain || '')}"></div>
          <div><label class="field-label">عنوان الموقع العام (لتحويل الصور المحفوظة إلى فيديو حي)</label><input id="adm-set-public-base" dir="ltr" placeholder="https://simoai.com" value="${esc(s.public_base_url || '')}"></div>
          <div><label class="field-label">رابط خدمة LivePortrait (API)</label><input id="adm-set-liveportrait" dir="ltr" placeholder="https://viscodev.x10.mx/LivePortrait/api.php" value="${esc(s.liveportrait_api || '')}"></div>
          <div><label class="field-label">رابط DeepSeek V4 Flash</label><input id="adm-set-deepseek" dir="ltr" placeholder="https://major.g6.cz/deepseek/api.php" value="${esc(s.deepseek_api_url || '')}"></div>
          <div><label class="field-label">رابط ViSCO TTS</label><input id="adm-set-visco-url" dir="ltr" placeholder="https://viscodev.x10.mx/ste-tts/api.php" value="${esc(s.visco_tts_api_url || '')}"></div>
          <div><label class="field-label">مفتاح ViSCO TTS</label><input id="adm-set-visco-key" type="password" dir="ltr" autocomplete="off" placeholder="${s.visco_tts_has_key ? 'المفتاح محفوظ ' + esc(s.visco_tts_key_hint || '') + ' — اتركه فارغاً للإبقاء عليه' : 'أدخل المفتاح'}"></div>
          <div><label class="field-label">رابط Ziko Image Cartoon</label><input id="adm-set-ziko" dir="ltr" placeholder="https://viscodev.x10.mx/T-Cartoon/" value="${esc(s.ziko_api_url || '')}"></div>
          <div class="admin-muted" style="margin-top:8px">إدارة الموديلات — تفعيل وإعادة تسمية</div>
          <div class="admin-card" style="padding:10px;margin:8px 0">
            <label class="toggle-pill"><input type="checkbox" id="adm-mod-simo" ${s.model_simo_enabled !== '0' ? 'checked' : ''}> SIMO AI</label>
            <input id="adm-name-simo" value="${esc(s.model_name_simo || 'SIMO AI')}" placeholder="اسم العرض">
          </div>
          <div class="admin-card" style="padding:10px;margin:8px 0">
            <label class="toggle-pill"><input type="checkbox" id="adm-mod-deepseek" ${s.model_deepseek_enabled !== '0' ? 'checked' : ''}> DeepSeek</label>
            <input id="adm-name-deepseek" value="${esc(s.model_name_deepseek || 'DeepSeek V4 Flash')}" placeholder="اسم العرض">
          </div>
          <div class="admin-card" style="padding:10px;margin:8px 0">
            <label class="toggle-pill"><input type="checkbox" id="adm-mod-luna" ${s['model_gpt-5.6-luna_enabled'] !== '0' ? 'checked' : ''}> GPT-5.6 Luna</label>
            <input id="adm-name-luna" value="${esc(s['model_name_gpt-5.6-luna'] || 'GPT-5.6 Luna')}" placeholder="اسم العرض">
          </div>
          <div class="admin-card" style="padding:10px;margin:8px 0">
            <label class="toggle-pill"><input type="checkbox" id="adm-mod-sol" ${s['model_gpt-5.6-sol_enabled'] !== '0' ? 'checked' : ''}> GPT-5.6 Sol</label>
            <input id="adm-name-sol" value="${esc(s['model_name_gpt-5.6-sol'] || 'GPT-5.6 Sol')}" placeholder="اسم العرض">
          </div>
          <div class="admin-card" style="padding:10px;margin:8px 0">
            <label class="toggle-pill"><input type="checkbox" id="adm-mod-terra" ${s['model_gpt-5.6-terra_enabled'] !== '0' ? 'checked' : ''}> GPT-5.6 Terra</label>
            <input id="adm-name-terra" value="${esc(s['model_name_gpt-5.6-terra'] || 'GPT-5.6 Terra')}" placeholder="اسم العرض">
          </div>
          <div class="admin-card" style="padding:10px;margin:8px 0">
            <label class="toggle-pill"><input type="checkbox" id="adm-mod-visco" ${s.model_visco_tts_enabled !== '0' ? 'checked' : ''}> ViSCO TTS</label>
            <input id="adm-name-visco" value="${esc(s.model_name_visco_tts || 'ViSCO TTS')}" placeholder="اسم العرض">
          </div>
          <div class="admin-card" style="padding:10px;margin:8px 0">
            <label class="toggle-pill"><input type="checkbox" id="adm-mod-imgv8" ${s.model_image_v8_pro_enabled !== '0' ? 'checked' : ''}> image.v8 pro</label>
            <input id="adm-name-imgv8" value="${esc(s.model_name_image_v8_pro || 'image.v8 pro')}" placeholder="اسم العرض">
            <input id="adm-set-imgv8" dir="ltr" placeholder="https://viscodev.x10.mx/ap-img/api.php" value="${esc(s.image_v8_api_url || '')}">
          </div>

        </div>
        <div class="admin-muted" style="margin-bottom:10px">الدومين الفرعي لكل موقع يصبح <span class="mono" dir="ltr">&lt;slug&gt;.${esc(s.sites_base_domain || 'نطاقك')}</span> — يتطلب توجيه DNS بنطاق شامل <span class="mono" dir="ltr">*.${esc(s.sites_base_domain || 'نطاقك')}</span> إلى هذا الخادم.</div>
        <div class="admin-row" style="gap:16px;margin-bottom:10px">
          <label class="toggle-pill"><input type="checkbox" id="adm-set-maint" ${s.maintenance === '1' ? 'checked' : ''}> وضع الصيانة</label>
          <label class="toggle-pill"><input type="checkbox" id="adm-set-dry" ${s.dry_run === '1' ? 'checked' : ''}> الوضع التجريبي (بدون خصم حصص)</label>
          <label class="toggle-pill"><input type="checkbox" id="adm-set-imgchat" ${s.image_in_chat === '1' ? 'checked' : ''}> توليد الصور داخل المحادثة</label>
        </div>
        <button class="btn-primary" id="adm-set-save">حفظ الإعدادات</button>
      </div>`;
      $('#adm-set-persona').value = s.chat_persona || 'normal';
      $('#adm-set-save').addEventListener('click', async () => {
        try {
          await api('/api/admin/settings', {
            method: 'PATCH',
            body: {
              site_name: $('#adm-set-name').value.trim() || 'SIMO AI',
              maintenance: $('#adm-set-maint').checked,
              dry_run: $('#adm-set-dry').checked,
              image_in_chat: $('#adm-set-imgchat').checked,
              chat_persona: $('#adm-set-persona').value,
              sites_base_domain: ($('#adm-set-sites-domain').value || '').trim(),
              public_base_url: ($('#adm-set-public-base').value || '').trim(),
              liveportrait_api: ($('#adm-set-liveportrait').value || '').trim(),
              deepseek_api_url: ($('#adm-set-deepseek').value || '').trim(),
              visco_tts_api_url: ($('#adm-set-visco-url').value || '').trim(),
              visco_tts_api_key: ($('#adm-set-visco-key').value || '').trim(),
              ziko_api_url: ($('#adm-set-ziko').value || '').trim(),
              model_simo_enabled: $('#adm-mod-simo') && $('#adm-mod-simo').checked,
              model_deepseek_enabled: $('#adm-mod-deepseek') && $('#adm-mod-deepseek').checked,
              model_visco_tts_enabled: $('#adm-mod-visco') && $('#adm-mod-visco').checked,
              model_image_v8_pro_enabled: $('#adm-mod-imgv8') && $('#adm-mod-imgv8').checked,
              'model_gpt-5.6-luna_enabled': $('#adm-mod-luna') && $('#adm-mod-luna').checked,
              'model_gpt-5.6-sol_enabled': $('#adm-mod-sol') && $('#adm-mod-sol').checked,
              'model_gpt-5.6-terra_enabled': $('#adm-mod-terra') && $('#adm-mod-terra').checked,
              model_name_simo: ($('#adm-name-simo') && $('#adm-name-simo').value || '').trim(),
              model_name_deepseek: ($('#adm-name-deepseek') && $('#adm-name-deepseek').value || '').trim(),
              model_name_visco_tts: ($('#adm-name-visco') && $('#adm-name-visco').value || '').trim(),
              'model_name_gpt-5.6-luna': ($('#adm-name-luna') && $('#adm-name-luna').value || '').trim(),
              'model_name_gpt-5.6-sol': ($('#adm-name-sol') && $('#adm-name-sol').value || '').trim(),
              'model_name_gpt-5.6-terra': ($('#adm-name-terra') && $('#adm-name-terra').value || '').trim(),
              model_name_image_v8_pro: ($('#adm-name-imgv8') && $('#adm-name-imgv8').value || '').trim(),
              image_v8_api_url: ($('#adm-set-imgv8') && $('#adm-set-imgv8').value || '').trim(),
            },
          });
          toast('تم حفظ الإعدادات');
          refreshMe();
        } catch (e) { toast(e.message); }
      });
    } catch (e) { box.innerHTML = `<div class="admin-muted">${esc(e.message)}</div>`; }
  }

  async function adminUsage(box) {
    try {
      const j = await api('/api/admin/usage');
      box.innerHTML = '<div class="table-wrap"><table class="admin-table"><thead><tr><th>المزوّد</th><th>النوع</th><th>الحالة</th><th>الطلبات</th><th>الفشل</th><th>آخر خطأ</th></tr></thead><tbody>' +
        (j.items || []).map((p) => `<tr><td>${esc(p.name)}</td><td>${esc(p.kind)}</td>
          <td>${p.enabled ? '<span class="admin-badge ok">مفعّل</span>' : '<span class="admin-badge bad">موقوف</span>'}</td>
          <td>${p.requests}</td><td>${p.failures}</td><td class="admin-muted">${esc(p.last_error || '')}</td></tr>`).join('') +
        '</tbody></table></div>';
    } catch (e) { box.innerHTML = `<div class="admin-muted">${esc(e.message)}</div>`; }
  }

  // ---------- auth ----------
  function showAuth() {
    $('#auth-screen').classList.remove('hidden');
    $('#app').classList.add('hidden');
    $('#maintenance-screen').classList.add('hidden');
  }
  function showMaintenance() {
    $('#maintenance-screen').classList.remove('hidden');
    $('#auth-screen').classList.add('hidden');
    $('#app').classList.add('hidden');
  }

  async function handleAuthSuccess(user) {
    state.user = user;
    $('#auth-screen').classList.add('hidden');
    setupApp();
  }

  async function doLogin(e) {
    e.preventDefault();
    $('#auth-error').textContent = '';
    try {
      const j = await api('/api/auth/login', {
        method: 'POST',
        body: { email: $('#login-email').value.trim(), password: $('#login-password').value },
      });
      await handleAuthSuccess(j.user);
    } catch (err) { $('#auth-error').textContent = err.message; }
  }

  async function doRegister(e) {
    e.preventDefault();
    $('#auth-error').textContent = '';
    try {
      const j = await api('/api/auth/register', {
        method: 'POST',
        body: {
          name: $('#register-name').value.trim(),
          email: $('#register-email').value.trim(),
          password: $('#register-password').value,
        },
      });
      await handleAuthSuccess(j.user);
    } catch (err) { $('#auth-error').textContent = err.message; }
  }

  async function doLogout() {
    try { await api('/api/auth/logout', { method: 'POST', body: {} }); } catch (_) {}
    state.user = null; state.cid = null;
    state.conversations = [];
    $('#messages').innerHTML = '';
    showAuth();
  }

  // ---------- setup ----------
  async function setupApp() {
    $('#maintenance-screen').classList.add('hidden');
    $('#auth-screen').classList.add('hidden');
    $('#app').classList.remove('hidden');
    try { if (localStorage.getItem('simo_sb') === 'collapsed') $('#app').classList.add('sidebar-collapsed'); } catch (_) {}
    updateUserUI();
    renderStudioSizes();
    renderStudioScales();
    setMode('chat');
    $('#messages').innerHTML = '';
    showWelcome();
    renderAttachBar();
    try {
      const pub = await api('/api/settings/public');
      state.settings = pub;
      $('#dry-run-banner').classList.toggle('hidden', !pub.dry_run);
      renderProviderBanner(pub);
    } catch (_) {}
    await loadConversations();
    // notifications + ads
    try {
      const me = await api('/api/me');
      const unread = me.unread_notifications || 0;
      if (unread > 0) {
        $('#bell-count').textContent = unread > 9 ? '9+' : String(unread);
        $('#bell-count').classList.remove('hidden');
      }
    } catch (_) {}
    maybeShowAd('home');
  }

  let wired = false;
  function wire() {
    if (wired) return;
    wired = true;

    // auth
    $$('.auth-tab').forEach((tab) => tab.addEventListener('click', () => {
      const t = tab.getAttribute('data-tab');
      $$('.auth-tab').forEach((x) => x.classList.toggle('active', x === tab));
      $('#login-form').classList.toggle('hidden', t !== 'login');
      $('#register-form').classList.toggle('hidden', t !== 'register');
      $('#auth-error').textContent = '';
    }));
    $('#login-form').addEventListener('submit', doLogin);
    $('#register-form').addEventListener('submit', doRegister);

    // sidebar
    const isDesktop = () => window.matchMedia('(min-width: 1024px)').matches;
    $('#menu-btn').addEventListener('click', () => {
      if (isDesktop()) {
        const app = $('#app');
        app.classList.toggle('sidebar-collapsed');
        try { localStorage.setItem('simo_sb', app.classList.contains('sidebar-collapsed') ? 'collapsed' : 'open'); } catch (_) {}
      } else openSidebar();
    });
    $('#sidebar-close').addEventListener('click', closeSidebar);
    $('#sidebar-overlay').addEventListener('click', closeSidebar);
    $('#new-chat-btn').addEventListener('click', newChat);
    $('#sidebar-brand').addEventListener('click', (e) => { e.preventDefault(); newChat(); });
    $('#sidebar-studio-btn').addEventListener('click', () => { closeSidebar(); openStudio('generate'); });
    $('#studio-open-btn').addEventListener('click', () => openStudio('generate'));
    $('#sidebar-sites-btn').addEventListener('click', () => { closeSidebar(); openSites(); });
    $('#sites-open-btn').addEventListener('click', () => openSites());
    $('#sites-close').addEventListener('click', closeSites);
    $('#conv-search').addEventListener('input', (e) => { state.convFilter = e.target.value; renderConvList(); });

    // theme & palette
    $('#theme-btn').addEventListener('click', (e) => { e.stopPropagation(); toggleThemePanel(); });
    $$('.tp-theme').forEach((b) => b.addEventListener('click', () => setTheme(b.getAttribute('data-theme-set'))));
    $$('.accent-dot').forEach((b) => b.addEventListener('click', () => setAccent(b.getAttribute('data-accent'))));
    $('#palette-btn').addEventListener('click', openPalette);
    $('#palette-input').addEventListener('input', () => { state.paletteIdx = 0; renderPalette(); });
    $('#palette-input').addEventListener('keydown', (e) => {
      const items = state.paletteItems || [];
      if (e.key === 'ArrowDown') { e.preventDefault(); state.paletteIdx = Math.min(items.length - 1, state.paletteIdx + 1); renderPalette(); const a = $('#palette-list .palette-item.active'); if (a) a.scrollIntoView({ block: 'nearest' }); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); state.paletteIdx = Math.max(0, state.paletteIdx - 1); renderPalette(); const a = $('#palette-list .palette-item.active'); if (a) a.scrollIntoView({ block: 'nearest' }); }
      else if (e.key === 'Enter') { e.preventDefault(); const it = items[state.paletteIdx]; if (it) { closePalette(); it.run(); } }
    });
    document.addEventListener('click', (e) => {
      if (!e.target.closest('#theme-panel') && !e.target.closest('#theme-btn')) toggleThemePanel(false);
    });

    // composer
    const input = $('#input');
    input.addEventListener('input', autoResize);
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
        e.preventDefault();
        onSend();
      }
    });
    $('#send-btn').addEventListener('click', onSend);
    $('#stop-btn').addEventListener('click', () => { if (state.abort) state.abort.abort(); });
    $('#mode-btn').addEventListener('click', (e) => {
      e.stopPropagation();
      $('#mode-menu').classList.toggle('hidden');
    });
    $$('#mode-menu .mode-opt').forEach((b) => b.addEventListener('click', (e) => {
      e.stopPropagation();
      setMode(b.getAttribute('data-modeopt'));
      $('#mode-menu').classList.add('hidden');
      input.focus();
    }));
    document.addEventListener('click', (e) => {
      if (!e.target.closest('#mode-menu') && !e.target.closest('#mode-btn')) $('#mode-menu').classList.add('hidden');
      if (!e.target.closest('#model-menu') && !e.target.closest('#model-btn')) $('#model-menu').classList.add('hidden');
    });
    $('#model-btn').addEventListener('click', (e) => {
      e.stopPropagation();
      $('#mode-menu').classList.add('hidden');
      renderModelMenu();
      $('#model-menu').classList.toggle('hidden');
    });
    $('#mode-close').addEventListener('click', () => { setMode('chat'); input.focus(); });
    $('#mode-enhance-btn').addEventListener('click', () => enhancePrompt(input, $('#mode-enhance-btn'), 'image'));
    $('#attach-btn').addEventListener('click', () => {
      if (state.mode === 'image_edit' || state.mode === 'video' ) pickImageForEdit();
      else pickFileForChat();
    });
    $('#mic-btn').addEventListener('click', startMic);
    $('#attach-bar').addEventListener('click', (e) => {
      if (e.target.closest('.chip-remove') && state.mode === 'image_edit') {
        // handled per-chip closures; fallback
      }
    });

    // welcome suggestions
    $$('.suggestion').forEach((btn) => btn.addEventListener('click', () => {
      const act = btn.getAttribute('data-act');
      if (act === 'studio-edit') { openStudioEdit(); return; }
      if (act === 'studio') { openStudio('generate'); return; }
      if (act === 'sites') { openSites(); return; }
      const m = btn.getAttribute('data-mode');
      if (m === 'image_edit') { openStudio('edit'); return; }
      const prompt = btn.getAttribute('data-prompt');
      if (m === 'chat' || !MODES[m]) {
        setMode('chat');
        if (prompt) { input.value = prompt; autoResize(); }
        input.focus();
        return;
      }
      setMode(m);
      if (prompt) { input.value = prompt; autoResize(); }
      input.focus();
    }));

    // chat area scroll tracking + image lightbox delegation
    const chat = area();
    chat.addEventListener('scroll', () => {
      autoScrollEnabled = isNearBottom();
      const sb = $('#scroll-bottom');
      if (sb) sb.classList.toggle('hidden', autoScrollEnabled);
    });
    $('#scroll-bottom').addEventListener('click', () => { autoScrollEnabled = true; chat.scrollTop = chat.scrollHeight; $('#scroll-bottom').classList.add('hidden'); });
    document.addEventListener('click', (e) => {
      const img = e.target.closest('img.gen-image, img.studio-result-img, .gallery-item img');
      if (img) openLightbox(img.currentSrc || img.src, img.alt || 'صورة');
    });

    // preview modal
    $('#preview-close').addEventListener('click', () => $('#preview-modal').classList.add('hidden'));
    $('#preview-reload').addEventListener('click', () => {
      const f = $('#preview-frame');
      const s = f.srcdoc; f.srcdoc = ''; f.srcdoc = s;
    });
    $$('.device-btn').forEach((b) => b.addEventListener('click', () => setPreviewWidth(b.getAttribute('data-width'))));

    // notifications
    $('#bell-btn').addEventListener('click', () => loadNotifications(true));
    $('#notif-close').addEventListener('click', () => $('#notif-panel').classList.add('hidden'));

    // redeem / logout / admin
    $('#redeem-btn').addEventListener('click', redeemCode);
    $('#redeem-input').addEventListener('keydown', (e) => { if (e.key === 'Enter') redeemCode(); });
    $('#logout-btn').addEventListener('click', doLogout);
    $('#admin-btn').addEventListener('click', () => { closeSidebar(); openAdmin(); });
    $('#admin-close').addEventListener('click', closeAdmin);
    $$('.admin-tab').forEach((b) => b.addEventListener('click', () => switchAdminTab(b.getAttribute('data-atab'))));

    // studio
    $('#studio-close').addEventListener('click', closeStudio);
    $$('.studio-tab').forEach((b) => b.addEventListener('click', () => switchStudioTab(b.getAttribute('data-stab'))));
    $('#studio-gen-btn').addEventListener('click', studioGenerate);
    $('#studio-edit-btn').addEventListener('click', studioEditRun);
    $('#studio-gen-btn').innerHTML = icon('i-sparkles') + ' توليد الصورة';
    $('#studio-edit-btn').innerHTML = icon('i-wand') + ' تحسين بالذكاء الاصطناعي (Artov)';
    $('#studio-edit-apply').addEventListener('click', applyAdjust);
    $('#studio-enhance-btn').addEventListener('click', () => enhancePrompt($('#studio-prompt'), $('#studio-enhance-btn'), 'image'));
    $('#site-enhance-btn').addEventListener('click', () => enhancePrompt($('#site-prompt'), $('#site-enhance-btn'), 'site'));
    $('#studio-prompt').addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); studioGenerate(); }
    });
    // instant adjust quick controls
    $('#adj-rotate').addEventListener('click', () => {
      const a = state.adjust;
      a.values.rotate = ((a.values.rotate || 0) + 90) % 360;
      applyAdjustPreview();
    });
    $('#adj-fliph').addEventListener('click', (e) => {
      state.adjust.flags.flip_h = !state.adjust.flags.flip_h;
      e.currentTarget.classList.toggle('active', !!state.adjust.flags.flip_h);
      applyAdjustPreview();
    });
    $('#adj-flipv').addEventListener('click', (e) => {
      state.adjust.flags.flip_v = !state.adjust.flags.flip_v;
      e.currentTarget.classList.toggle('active', !!state.adjust.flags.flip_v);
      applyAdjustPreview();
    });
    const resetAdjUi = () => {
      $('#adj-fliph').classList.remove('active');
      $('#adj-flipv').classList.remove('active');
      resetAdjust();
    };
    $('#adj-reset').addEventListener('click', resetAdjUi);
    $('#adj-reset2').addEventListener('click', resetAdjUi);
    // gallery filters
    $$('#gallery-filters .filter-chip').forEach((c) => c.addEventListener('click', () => {
      state.galleryFilter = c.getAttribute('data-filter') || 'all';
      loadGallery();
    }));

    // studio edit file
    const drop = $('#studio-edit-drop');
    const fileInp = $('#studio-edit-file');
    drop.addEventListener('click', () => fileInp.click());
    fileInp.addEventListener('change', () => {
      const f = fileInp.files && fileInp.files[0];
      if (f) loadStudioEditFile(f);
      fileInp.value = '';
    });
    ['dragenter', 'dragover'].forEach((ev) => drop.addEventListener(ev, (e) => {
      e.preventDefault(); e.stopPropagation(); drop.classList.add('dragover');
    }));
    ['dragleave', 'drop'].forEach((ev) => drop.addEventListener(ev, (e) => {
      e.preventDefault(); e.stopPropagation(); drop.classList.remove('dragover');
    }));
    drop.addEventListener('drop', (e) => {
      const f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
      if (f) loadStudioEditFile(f);
    });

    // lightbox
    $('#lightbox-close').addEventListener('click', () => $('#lightbox').classList.add('hidden'));

    // sites modal
    $('#sites-unlock-btn').addEventListener('click', () => {
      closeSites();
      const app = $('#app');
      if (isDesktop()) { app.classList.remove('sidebar-collapsed'); try { localStorage.setItem('simo_sb', 'open'); } catch (_) {} }
      else openSidebar();
      setTimeout(() => { const r = $('#redeem-input'); if (r) { r.scrollIntoView({ block: 'center' }); r.focus(); } }, 320);
      toast('أدخل كود DIMO PRO لتفعيل بناء المواقع ونشرها', 3200);
    });
    $('#site-gen-btn').addEventListener('click', startSiteGen);
    $('#site-back-btn').addEventListener('click', async () => {
      if (state.siteDirty && !confirm('لديك تغييرات غير محفوظة. هل تريد المغادرة؟')) return;
      state.siteDirty = false;
      state.siteEdit = null;
      showSitesListView();
      await loadSites();
    });
    $('#site-save-meta').addEventListener('click', saveSiteMeta);
    $('#site-edit-slug').addEventListener('input', (e) => {
      const pos = e.target.selectionStart;
      e.target.value = e.target.value.toLowerCase().replace(/[^a-z0-9-]/g, '');
      try { e.target.setSelectionRange(pos, pos); } catch (_) {}
    });
    $('#site-edit-title').addEventListener('keydown', (e) => { if (e.key === 'Enter') saveSiteMeta(); });
    $('#site-edit-slug').addEventListener('keydown', (e) => { if (e.key === 'Enter') saveSiteMeta(); });
    $('#site-save-file').addEventListener('click', saveSiteFile);
    $('#site-file-editor').addEventListener('input', () => { state.siteDirty = true; });
    $('#site-file-editor').addEventListener('keydown', (e) => {
      if (e.key === 's' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); saveSiteFile(); }
    });
    $('#site-newfile-add').addEventListener('click', addSiteFile);
    $('#site-newfile-input').addEventListener('keydown', (e) => { if (e.key === 'Enter') addSiteFile(); });
    $('#site-publish-btn').addEventListener('click', async () => {
      if (!state.siteEdit) return;
      const r = await publishSite(state.siteEdit.id);
      if (r && r.site) { state.siteEdit = Object.assign({}, state.siteEdit, r.site, { files: state.siteEdit.files }); updateSiteEditorUI(); }
    });
    $('#site-unpublish-btn').addEventListener('click', () => { if (state.siteEdit) unpublishSite(state.siteEdit.id); });
    $('#site-copy-link').addEventListener('click', async () => {
      const s = state.siteEdit;
      if (!s) return;
      const url = absUrl((s.urls && s.urls.path) || `/s/${s.slug}/`);
      try { await navigator.clipboard.writeText(url); toast('تم نسخ الرابط'); }
      catch (_) { toast(url, 4000); }
    });
    $('#site-delete-btn').addEventListener('click', async () => {
      const s = state.siteEdit;
      if (!s) return;
      if (!confirm(`حذف موقع «${s.title || s.slug}» نهائياً؟`)) return;
      try {
        await api('/api/sites/' + s.id, { method: 'DELETE' });
        state.siteEdit = null;
        state.siteDirty = false;
        toast('تم حذف الموقع');
        showSitesListView();
        await loadSites();
      } catch (e) { toast(e.message || 'تعذّر الحذف', 3200); }
    });
    $('#site-preview-reload').addEventListener('click', reloadSitePreview);
    $('#site-db-btn').addEventListener('click', async () => {
      const dbv = $('#site-db-view');
      const showing = !dbv.classList.contains('hidden');
      setSiteDbView(!showing);
      if (!showing) await loadSiteDb();
    });
    $('#site-db-refresh').addEventListener('click', loadSiteDb);
    $$('.site-device-btn').forEach((b) => b.addEventListener('click', () => {
      const w = b.getAttribute('data-width') || '100%';
      $$('.site-device-btn').forEach((x) => x.classList.toggle('active', x === b));
      const f = $('#site-preview-frame');
      f.style.width = w;
    }));

    // modal click-outside close (only direct backdrop clicks)
    [['#lightbox', () => $('#lightbox').classList.add('hidden')],
     ['#preview-modal', () => $('#preview-modal').classList.add('hidden')],
     ['#studio-modal', closeStudio],
     ['#admin-modal', closeAdmin],
     ['#sites-modal', closeSites],
     ['#palette-modal', closePalette]].forEach(([sel, fn]) => {
      const m = $(sel);
      m.addEventListener('mousedown', (e) => { if (e.target === m) fn(); });
    });

    // keyboard shortcuts
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        $('#lightbox').classList.add('hidden');
        $('#preview-modal').classList.add('hidden');
        $('#studio-modal').classList.add('hidden');
        $('#admin-modal').classList.add('hidden');
        $('#sites-modal').classList.add('hidden');
        $('#palette-modal').classList.add('hidden');
        $('#notif-panel').classList.add('hidden');
        $('#theme-panel').classList.add('hidden');
        $('#mode-menu').classList.add('hidden');
        $('#model-menu').classList.add('hidden');
        closeSidebar();
        return;
      }
      const mod = e.ctrlKey || e.metaKey;
      if (mod && (e.key === 'k' || e.key === 'K')) {
        if ($('#app').classList.contains('hidden')) return;
        e.preventDefault();
        if ($('#palette-modal').classList.contains('hidden')) openPalette(); else closePalette();
      } else if (mod && e.shiftKey && (e.key === 'o' || e.key === 'O')) {
        if ($('#app').classList.contains('hidden')) return;
        e.preventDefault();
        newChat();
      }
    });
  }

  function loadStudioEditFile(file) {
    if (!/^image\/(png|jpeg|webp)$/.test(file.type)) { toast('الصيغة المدعومة PNG أو JPEG أو WebP'); return; }
    if (file.size > 10 * 1024 * 1024) { toast('حجم الصورة يتجاوز 10 ميغابايت'); return; }
    const reader = new FileReader();
    reader.onload = () => setStudioEditSource({ dataUrl: reader.result, name: file.name });
    reader.readAsDataURL(file);
  }

  // ---------- mic ----------
  let recognition = null;
  function startMic() {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) { toast('الإدخال الصوتي غير مدعوم في هذا المتصفح'); return; }
    if (recognition) {
      try { recognition.stop(); } catch (_) {}
      recognition = null;
      $('#mic-btn').classList.remove('active');
      return;
    }
    recognition = new SR();
    recognition.lang = 'ar-SA';
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;
    $('#mic-btn').classList.add('active');
    recognition.onresult = (ev) => {
      const text = ev.results[0][0].transcript;
      const inp = $('#input');
      inp.value = (inp.value ? inp.value + ' ' : '') + text;
      autoResize(); inp.focus();
    };
    recognition.onerror = () => { toast('تعذّر التقاط الصوت'); };
    recognition.onend = () => { recognition = null; $('#mic-btn').classList.remove('active'); };
    try { recognition.start(); } catch (_) { recognition = null; $('#mic-btn').classList.remove('active'); }
  }

  // ---------- boot ----------
  async function boot() {
    initTheme();
    wire();
    try {
      const j = await api('/api/me');
      if (j.maintenance && !j.user) { showMaintenance(); return; }
      if (!j.user) { showAuth(); return; }
      state.user = j.user;
      setupApp();
    } catch (e) {
      showAuth();
      $('#auth-error').textContent = 'تعذّر الاتصال بالخادم.';
    }
  }

  boot();
})();
