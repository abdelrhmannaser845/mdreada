const state = {
  vaultName: 'mdreada',
  theme: 'vitela',
  mode: 'read',
  docs: [],
  tree: [],
  tabs: [],
  activePath: null,
  currentDoc: null,
  dirty: false,
  paletteOpen: false,
  paletteItems: [],
  paletteIndex: 0,
  renderTimer: null,
};

const els = {
  html: document.documentElement,
  topbarMark: document.getElementById('topbarMark'),
  sidebarLogo: document.getElementById('sidebarLogo'),
  homeLogo: document.getElementById('homeLogo'),
  vaultLabel: document.getElementById('vaultLabel'),
  tabsStrip: document.getElementById('tabsStrip'),
  fileTree: document.getElementById('fileTree'),
  sidebar: document.getElementById('sidebar'),
  sidebarWords: document.getElementById('sidebarWords'),
  readView: document.getElementById('readView'),
  splitView: document.getElementById('splitView'),
  homeView: document.getElementById('homeView'),
  outlineRail: document.getElementById('outlineRail'),
  statusBar: document.getElementById('statusBar'),
  statusLeft: document.getElementById('statusLeft'),
  statusRight: document.getElementById('statusRight'),
  docEyebrow: document.getElementById('docEyebrow'),
  proseBody: document.getElementById('proseBody'),
  tocList: document.getElementById('tocList'),
  progressLabel: document.getElementById('progressLabel'),
  progressFill: document.getElementById('progressFill'),
  backlinksTitle: document.getElementById('backlinksTitle'),
  backlinksList: document.getElementById('backlinksList'),
  rawEditor: document.getElementById('rawEditor'),
  lineGutter: document.getElementById('lineGutter'),
  previewBody: document.getElementById('previewBody'),
  previewScroll: document.getElementById('previewScroll'),
  saveIndicator: document.getElementById('saveIndicator'),
  homeGrid: document.getElementById('homeGrid'),
  vaultsStrip: document.getElementById('vaultsStrip'),
  paletteScrim: document.getElementById('paletteScrim'),
  paletteInput: document.getElementById('paletteInput'),
  paletteResults: document.getElementById('paletteResults'),
  btnToggleTheme: document.getElementById('btnToggleTheme'),
};

async function init() {
  const cfg = await fetch('/api/config').then((r) => r.json());
  state.vaultName = cfg.vaultName || 'mdreada';
  els.vaultLabel.textContent = `VAULT / ${state.vaultName.toUpperCase()}`;

  setTheme(cfg.initialTheme === 'tinta' ? 'tinta' : 'vitela');
  await refreshTree();

  if (cfg.initialMode === 'home' || !cfg.initialFile) {
    setMode('home');
  } else {
    await openFile(cfg.initialFile);
    setMode(cfg.initialMode || 'read');
  }

  bindEvents();
}

async function refreshTree() {
  const data = await fetch('/api/tree').then((r) => r.json());
  state.tree = data.tree || [];
  state.docs = data.docs || [];
  renderTree();
  renderHome();
}

function setTheme(theme) {
  state.theme = theme;
  els.html.setAttribute('data-theme', theme);
  const dark = theme === 'tinta';
  els.topbarMark.src = dark ? '/assets/brand/mdreada-mark-on-dark.png' : '/assets/brand/mdreada-mark.png';
  els.sidebarLogo.src = dark ? '/assets/brand/mdreada-logo-on-dark.png' : '/assets/brand/mdreada-logo.png';
  els.homeLogo.src = dark ? '/assets/brand/mdreada-logo-on-dark.png' : '/assets/brand/mdreada-logo.png';
  els.btnToggleTheme.textContent = dark ? 'T' : 'D';
}

function setMode(mode) {
  state.mode = mode;
  els.html.setAttribute('data-mode', mode);

  document.querySelectorAll('.seg-btn').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.mode === mode);
  });

  els.readView.classList.toggle('hidden', mode !== 'read');
  els.splitView.classList.toggle('hidden', mode !== 'split' && mode !== 'raw');
  els.splitView.classList.toggle('raw-only', mode === 'raw');
  els.homeView.classList.toggle('hidden', mode !== 'home');

  els.outlineRail.classList.toggle('hidden', mode !== 'read');
  els.sidebar.classList.toggle('collapsed', mode === 'split' || mode === 'raw');
  els.statusBar.classList.toggle('hidden', mode !== 'split' && mode !== 'raw');

  if (mode === 'split' || mode === 'raw') {
    updateLineGutter();
    updateCursorStatus();
  }
}

async function openFile(path) {
  const res = await fetch(`/api/file?path=${encodeURIComponent(path)}`);
  if (!res.ok) return;
  const doc = await res.json();
  state.currentDoc = doc;
  state.activePath = doc.path;
  state.dirty = false;
  els.saveIndicator.textContent = 'Saved';

  if (!state.tabs.includes(doc.path)) {
    state.tabs.push(doc.path);
  }

  els.docEyebrow.textContent = `${doc.folder.toUpperCase()} ${doc.name.toUpperCase()}  ·  UPDATED ${doc.modified.toUpperCase()}`;
  els.proseBody.innerHTML = doc.html;
  enhanceCodeBlocks(els.proseBody);

  els.rawEditor.value = doc.raw;
  els.previewBody.innerHTML = doc.html;
  enhanceCodeBlocks(els.previewBody);
  updateLineGutter();

  els.sidebarWords.textContent = `${doc.words.toLocaleString()} words · ${doc.readMinutes} min read`;
  els.statusRight.textContent = `${doc.words.toLocaleString()} words · ${doc.name}`;

  renderTOC(doc.toc || []);
  renderBacklinks(doc.backlinks || []);
  renderTabs();
  renderTree();
  els.readView.scrollTop = 0;
  updateProgress();

  if (state.mode === 'home') {
    setMode('read');
  }
}

function renderTabs() {
  els.tabsStrip.innerHTML = '';
  state.tabs.forEach((p) => {
    const name = p.split('/').pop();
    const tab = document.createElement('div');
    tab.className = `tab-item ${p === state.activePath && state.mode !== 'home' ? 'active' : ''}`;
    tab.innerHTML = `<span>${escapeHtml(name)}</span>`;
    tab.addEventListener('click', () => openFile(p));

    const closeBtn = document.createElement('button');
    closeBtn.className = 'tab-close';
    closeBtn.textContent = 'x';
    closeBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      state.tabs = state.tabs.filter((t) => t !== p);
      if (state.activePath === p) {
        if (state.tabs.length > 0) {
          openFile(state.tabs[state.tabs.length - 1]);
        } else {
          state.activePath = null;
          setMode('home');
        }
      } else {
        renderTabs();
      }
    });
    tab.appendChild(closeBtn);
    els.tabsStrip.appendChild(tab);
  });
}

function renderTree() {
  els.fileTree.innerHTML = '';
  const walk = (nodes, depth) => {
    nodes.forEach((n) => {
      if (n.isDir) {
        const div = document.createElement('div');
        div.className = 'tree-folder';
        div.style.paddingLeft = `${4 + depth * 14}px`;
        div.innerHTML = `<span class="folder-badge"></span><span>${escapeHtml(n.name)}/</span>`;
        els.fileTree.appendChild(div);
        if (n.children) walk(n.children, depth + 1);
      } else {
        const btn = document.createElement('button');
        btn.className = `tree-file ${n.path === state.activePath ? 'active' : ''}`;
        btn.style.paddingLeft = `${10 + depth * 14}px`;
        btn.innerHTML = `<span class="file-dot"></span><span>${escapeHtml(n.name)}</span>`;
        btn.addEventListener('click', () => openFile(n.path));
        els.fileTree.appendChild(btn);
      }
    });
  };
  walk(state.tree, 0);
}

function renderTOC(toc) {
  els.tocList.innerHTML = '';
  toc.forEach((item, idx) => {
    const a = document.createElement('a');
    a.className = `toc-item level-${item.level} ${idx === 0 ? 'active' : ''}`;
    a.textContent = item.text;
    a.addEventListener('click', () => {
      const target = document.getElementById(item.id);
      if (target) target.scrollIntoView({ behavior: 'smooth', block: 'start' });
      document.querySelectorAll('.toc-item').forEach((el) => el.classList.remove('active'));
      a.classList.add('active');
    });
    els.tocList.appendChild(a);
  });
}

function renderBacklinks(links) {
  els.backlinksTitle.textContent = `BACKLINKS (${links.length})`;
  els.backlinksList.innerHTML = '';
  if (links.length === 0) {
    const empty = document.createElement('div');
    empty.className = 'backlink-snippet';
    empty.textContent = 'No other documents reference this file yet.';
    els.backlinksList.appendChild(empty);
    return;
  }
  links.forEach((l) => {
    const card = document.createElement('button');
    card.className = 'backlink-card';
    card.innerHTML = `<div class="backlink-name">${escapeHtml(l.name)}</div><div class="backlink-snippet">${escapeHtml(l.snippet)}</div>`;
    card.addEventListener('click', () => openFile(l.path));
    els.backlinksList.appendChild(card);
  });
}

function renderHome() {
  els.homeGrid.innerHTML = '';
  state.docs.slice(0, 6).forEach((d) => {
    const card = document.createElement('button');
    card.className = 'home-card';
    card.innerHTML = `
      <div class="home-card-folder">${escapeHtml(d.folder)}</div>
      <div class="home-card-title">${escapeHtml(d.name)}</div>
      <div class="home-card-excerpt">${escapeHtml(d.excerpt)}</div>
      <div class="home-card-meta">${d.readMinutes} min read · ${d.modified}</div>
    `;
    card.addEventListener('click', () => openFile(d.path));
    els.homeGrid.appendChild(card);
  });

  els.vaultsStrip.innerHTML = `
    <div class="vault-chip">
      <div class="vault-chip-name">${escapeHtml(state.vaultName)}</div>
      <div class="vault-chip-meta">${state.docs.length} Markdown files indexed</div>
    </div>
  `;
}

function enhanceCodeBlocks(container) {
  container.querySelectorAll('pre').forEach((pre) => {
    const code = pre.querySelector('code');
    let lang = 'TEXT';
    if (code) {
      const cls = Array.from(code.classList).find((c) => c.startsWith('language-'));
      if (cls) lang = cls.replace('language-', '').toUpperCase();
    }
    const pill = document.createElement('span');
    pill.className = 'code-lang-pill';
    pill.textContent = lang;
    pre.appendChild(pill);

    const copyBtn = document.createElement('button');
    copyBtn.className = 'code-copy-btn';
    copyBtn.textContent = 'Copy';
    copyBtn.addEventListener('click', async () => {
      await navigator.clipboard.writeText(code ? code.textContent : pre.textContent);
      copyBtn.textContent = 'Copied';
      setTimeout(() => (copyBtn.textContent = 'Copy'), 1200);
    });
    pre.appendChild(copyBtn);
  });
}

function updateProgress() {
  const el = els.readView;
  const max = el.scrollHeight - el.clientHeight;
  const pct = max <= 0 ? 100 : Math.min(100, Math.round((el.scrollTop / max) * 100));
  els.progressLabel.textContent = `READING PROGRESS ${pct}%`;
  els.progressFill.style.width = `${pct}%`;
}

function updateLineGutter() {
  const lines = els.rawEditor.value.split('\n').length;
  let out = '';
  for (let i = 1; i <= lines; i++) {
    out += (i < 10 ? '0' : '') + i + '\n';
  }
  els.lineGutter.textContent = out;
}

function updateCursorStatus() {
  const val = els.rawEditor.value.slice(0, els.rawEditor.selectionStart);
  const parts = val.split('\n');
  const ln = parts.length;
  const col = parts[parts.length - 1].length + 1;
  els.statusLeft.textContent = `Ln ${ln}, Col ${col} · UTF-8 · Markdown (GFM) · Sync Scroll: On`;
}

async function saveCurrentFile() {
  if (!state.activePath) return;
  els.saveIndicator.textContent = 'Saving...';
  const res = await fetch('/api/file', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ path: state.activePath, content: els.rawEditor.value }),
  });
  if (res.ok) {
    const doc = await res.json();
    state.currentDoc = doc;
    state.dirty = false;
    els.saveIndicator.textContent = 'Saved';
    els.proseBody.innerHTML = doc.html;
    enhanceCodeBlocks(els.proseBody);
    renderTOC(doc.toc || []);
    els.sidebarWords.textContent = `${doc.words.toLocaleString()} words · ${doc.readMinutes} min read`;
  }
}

function openPalette() {
  state.paletteOpen = true;
  els.paletteScrim.classList.remove('hidden');
  els.paletteInput.value = '';
  els.paletteInput.focus();
  updatePalette('');
}

function closePalette() {
  state.paletteOpen = false;
  els.paletteScrim.classList.add('hidden');
}

async function updatePalette(query) {
  const res = await fetch(`/api/search?q=${encodeURIComponent(query)}`);
  const data = await res.json();
  const docs = data.results || [];

  const commands = [
    { kind: 'cmd', title: 'Toggle Split Editor & Preview', sub: 'View raw Markdown beside preview', kbd: 'Ctrl+\\', run: () => setMode(state.mode === 'split' ? 'read' : 'split') },
    { kind: 'cmd', title: 'Switch Vitela / Tinta Theme', sub: 'Toggle light paper and dark ground', kbd: 'Ctrl+Shift+D', run: () => setTheme(state.theme === 'vitela' ? 'tinta' : 'vitela') },
    { kind: 'cmd', title: 'Open Library Home', sub: 'Browse all vault documents', kbd: 'Home', run: () => setMode('home') },
    { kind: 'cmd', title: 'Export / Print Current Page', sub: 'Open system print or PDF export', kbd: 'Ctrl+P', run: () => window.print() },
  ].filter((c) => !query || c.title.toLowerCase().includes(query.toLowerCase()));

  state.paletteItems = [
    ...docs.map((d) => ({ kind: 'doc', title: d.name, sub: d.path, kbd: 'Enter', run: () => openFile(d.path) })),
    ...commands,
  ];
  state.paletteIndex = 0;
  renderPalette(docs.length);
}

function renderPalette(docCount) {
  els.paletteResults.innerHTML = '';
  if (state.paletteItems.length === 0) {
    els.paletteResults.innerHTML = '<div class="palette-group">NO MATCHES FOUND</div>';
    return;
  }
  state.paletteItems.forEach((item, idx) => {
    if (idx === 0 && docCount > 0) {
      const g = document.createElement('div');
      g.className = 'palette-group';
      g.textContent = 'DOCUMENTS';
      els.paletteResults.appendChild(g);
    }
    if (idx === docCount) {
      const g = document.createElement('div');
      g.className = 'palette-group';
      g.textContent = 'COMMANDS';
      els.paletteResults.appendChild(g);
    }
    const row = document.createElement('div');
    row.className = `palette-row ${idx === state.paletteIndex ? 'active' : ''}`;
    row.innerHTML = `
      <div>
        <div class="palette-row-title">${escapeHtml(item.title)}</div>
        <div class="palette-row-sub">${escapeHtml(item.sub)}</div>
      </div>
      <span class="palette-kbd">${escapeHtml(item.kbd)}</span>
    `;
    row.addEventListener('click', () => {
      closePalette();
      item.run();
    });
    els.paletteResults.appendChild(row);
  });
}

function bindEvents() {
  document.querySelectorAll('.seg-btn').forEach((btn) => {
    btn.addEventListener('click', () => setMode(btn.dataset.mode));
  });

  document.getElementById('btnOpenPalette').addEventListener('click', openPalette);
  document.getElementById('btnClosePalette').addEventListener('click', closePalette);
  document.getElementById('btnHomeLogo').addEventListener('click', () => setMode('home'));
  document.getElementById('btnHomeTab').addEventListener('click', () => setMode('home'));
  els.btnToggleTheme.addEventListener('click', () => setTheme(state.theme === 'vitela' ? 'tinta' : 'vitela'));

  document.querySelectorAll('.rail-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      if (btn.dataset.rail === 'read') setMode('read');
      if (btn.dataset.rail === 'search') openPalette();
      if (btn.dataset.rail === 'outline') setMode('read');
      if (btn.dataset.rail === 'home') setMode('home');
    });
  });

  els.readView.addEventListener('scroll', updateProgress);

  els.rawEditor.addEventListener('input', () => {
    state.dirty = true;
    els.saveIndicator.textContent = 'Unsaved';
    updateLineGutter();
    updateCursorStatus();
    clearTimeout(state.renderTimer);
    state.renderTimer = setTimeout(async () => {
      const res = await fetch('/api/render', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content: els.rawEditor.value }),
      });
      if (res.ok) {
        const data = await res.json();
        els.previewBody.innerHTML = data.html;
        enhanceCodeBlocks(els.previewBody);
        els.statusRight.textContent = `${data.words.toLocaleString()} words`;
      }
    }, 150);
  });

  els.rawEditor.addEventListener('scroll', () => {
    els.lineGutter.scrollTop = els.rawEditor.scrollTop;
    const maxRaw = els.rawEditor.scrollHeight - els.rawEditor.clientHeight;
    const ratio = maxRaw > 0 ? els.rawEditor.scrollTop / maxRaw : 0;
    const maxPrev = els.previewScroll.scrollHeight - els.previewScroll.clientHeight;
    if (maxPrev > 0) els.previewScroll.scrollTop = ratio * maxPrev;
  });

  els.rawEditor.addEventListener('keyup', updateCursorStatus);
  els.rawEditor.addEventListener('click', updateCursorStatus);

  els.paletteScrim.addEventListener('click', (e) => {
    if (e.target === els.paletteScrim) closePalette();
  });

  els.paletteInput.addEventListener('input', (e) => updatePalette(e.target.value));

  window.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault();
      state.paletteOpen ? closePalette() : openPalette();
      return;
    }
    if ((e.ctrlKey || e.metaKey) && e.key === '\\') {
      e.preventDefault();
      setMode(state.mode === 'split' ? 'read' : 'split');
      return;
    }
    if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.key.toLowerCase() === 'd') {
      e.preventDefault();
      setTheme(state.theme === 'vitela' ? 'tinta' : 'vitela');
      return;
    }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') {
      if (state.mode === 'split' || state.mode === 'raw') {
        e.preventDefault();
        saveCurrentFile();
      }
      return;
    }
    if (state.paletteOpen) {
      if (e.key === 'Escape') {
        e.preventDefault();
        closePalette();
      } else if (e.key === 'ArrowDown') {
        e.preventDefault();
        state.paletteIndex = Math.min(state.paletteItems.length - 1, state.paletteIndex + 1);
        document.querySelectorAll('.palette-row').forEach((r, i) => r.classList.toggle('active', i === state.paletteIndex));
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        state.paletteIndex = Math.max(0, state.paletteIndex - 1);
        document.querySelectorAll('.palette-row').forEach((r, i) => r.classList.toggle('active', i === state.paletteIndex));
      } else if (e.key === 'Enter' && state.paletteItems[state.paletteIndex]) {
        e.preventDefault();
        const item = state.paletteItems[state.paletteIndex];
        closePalette();
        item.run();
      }
    }
  });
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

init();
