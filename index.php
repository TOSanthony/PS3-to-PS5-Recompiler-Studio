<?php
declare(strict_types=1);
require __DIR__ . '/lib.php';
require_access(false);
?><!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PS3 → PS5 Recompiler</title>
<style>
:root{--bg:#0f1420;--card:#182033;--line:#2a3654;--fg:#e8ecf4;--mut:#93a0bd;--acc:#3b6cff;--ok:#2fbf71;--err:#ff6b6b;--warn:#f2b84b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.45 system-ui,sans-serif}
header{padding:14px 18px;border-bottom:1px solid var(--line);display:flex;gap:10px;align-items:center;flex-wrap:wrap}
header h1{font-size:18px;margin:0;flex:1}main{max-width:980px;margin:0 auto;padding:16px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px;margin-bottom:14px}
h2{font-size:16px;margin:0 0 10px}button{background:var(--acc);color:#fff;border:0;border-radius:8px;padding:9px 14px;font:inherit;cursor:pointer}
button.sec{background:#26324f}button:disabled{opacity:.5;cursor:not-allowed}
input[type=text],input[type=number],input[type=password],select{width:100%;background:#0f1420;color:var(--fg);border:1px solid var(--line);border-radius:8px;padding:8px;font:inherit}
label{display:block;font-size:13px;color:var(--mut);margin:8px 0 3px}.row{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px}
.game{display:flex;flex-wrap:wrap;gap:10px 12px;align-items:center;padding:10px;border:1px solid var(--line);border-radius:10px;margin-bottom:8px}
.game img{width:64px;height:36px;object-fit:cover;border-radius:6px;background:#0f1420}.game .t{flex:1 1 180px;min-width:0}
.game .t b{display:block}.game small{color:var(--mut);word-break:break-all}
.badge{font-size:12px;padding:2px 8px;border-radius:99px;background:#26324f;color:var(--mut)}.badge.ok{background:#173d2b;color:var(--ok)}
.hint{font-size:12px;color:var(--mut);margin-top:2px}.chk{display:flex;gap:8px;align-items:center;margin:6px 0;font-size:14px;color:var(--fg)}
details{border:1px solid var(--line);border-radius:10px;padding:8px 10px;margin:8px 0}summary{cursor:pointer;font-weight:600}
pre{background:#0b0f19;border:1px solid var(--line);border-radius:8px;padding:10px;max-height:300px;overflow:auto;white-space:pre-wrap;font-size:12.5px}
.tabs{display:flex;gap:6px;margin:8px 0}.tabs button{background:#26324f}.tabs button.on{background:var(--acc)}
.msg{padding:8px 10px;border-radius:8px;margin:8px 0;background:#26324f}.msg.err{background:#4a2330;color:#ffd0d0}.msg.ok{background:#173d2b}
.hidden{display:none}.bar{height:8px;background:#0f1420;border:1px solid var(--line);border-radius:99px;margin-top:8px;overflow:hidden}.bar i{display:block;height:100%;width:0;background:var(--acc);transition:width .3s}a{color:#8fb0ff}
</style>
</head>
<body>
<header><h1>PS3 → PS5 Recompiler <small style="color:var(--mut);font-weight:400">· version Synology</small></h1>
<a href="logout.php">Déconnexion</a></header>
<main>
<div class="card" id="setCard"><details id="setDet"><summary style="font-size:16px">⚙ Paramètres : fichiers binaires et sécurité</summary>
<h2 style="margin-top:12px">Fichiers binaires requis <small style="color:var(--mut);font-weight:400">(dossier <code>bin/</code> à côté du PHP)</small></h2>
<div id="checks"></div>
<div id="comp">Vérification…</div>
<div style="margin-top:8px;display:flex;gap:8px;flex-wrap:wrap"><button id="latestBtn" class="sec">Vérifier les mises à jour</button><button id="allBtn">Tout télécharger</button></div>
<div id="latestInfo" class="hint"></div>
<h2 style="margin-top:16px">Mot de passe</h2>
<div id="pwBlock"><div class="row"><div><label>Mot de passe actuel</label><input type="password" id="pwCur" autocomplete="current-password"></div>
<div><label>Nouveau (10 caractères min.)</label><input type="password" id="pwNew" autocomplete="new-password"></div>
<div><label>Confirmation</label><input type="password" id="pwNew2" autocomplete="new-password"></div></div>
<div style="margin-top:8px"><button id="pwBtn" class="sec">Changer le mot de passe</button></div><div id="pwMsg" class="hint"></div></div>
</details></div>

<div class="card" id="fw"><h2>1 · Firmware PS3 4.93</h2><div id="fwState">Vérification…</div>
<div style="margin-top:8px"><button id="fwBtn" class="sec hidden">Télécharger le firmware</button></div></div>

<div class="card"><h2>2 · Jeux PS3 trouvés</h2>
<div style="display:flex;gap:8px;margin-bottom:10px"><button id="scanBtn" class="sec">Rechercher les dumps</button><span id="roots" class="hint" style="align-self:center"></span></div>
<div id="games"><span class="hint">Clique sur « Rechercher les dumps ».</span></div></div>

<div class="card hidden" id="cfg"><h2>3 · Préparer <span id="cfgName"></span></h2>
<div class="row">
 <div><label>Titre affiché (vide = titre d'origine)</label><input type="text" id="title"></div>
 <div><label>PPSA (vide = attribué automatiquement)</label><input type="text" id="ppsa" placeholder="PPSA97117"></div>
 <div><label>Affichage</label><select id="display"></select></div>
 <div><label>Mode SPU</label><select id="spu"></select></div>
</div>
<div id="flags" style="margin-top:6px"></div>
<div class="chk"><input type="checkbox" id="inplace" checked><label for="inplace" style="margin:0;color:var(--fg)">Écrire dans le dossier du dump (sinon, copie dans un nouveau dossier)</label></div>
<div id="outRow" class="hidden"><label>Dossier de sortie (nouveau, sous un dossier autorisé)</label><input type="text" id="output"></div>

<details><summary>Images et son (facultatif)</summary>
 <div class="row"><div><label>Icône (PNG/JPEG/WebP)</label><input type="text" id="a_icon0" placeholder="/volume1/…/icone.png"></div>
 <div><label>Fond PIC0</label><input type="text" id="a_pic0"></div><div><label>Écran PIC1</label><input type="text" id="a_pic1"></div>
 <div><label>Son SND0 (WAV/MP3/AT9…)</label><input type="text" id="a_snd0"></div></div>
 <div class="hint">Chemins sur le NAS, dans les dossiers autorisés.</div></details>

<h2 style="margin-top:14px">Réglages graphiques et système</h2>
<div class="tabs"><button id="tBase" class="on">PS5 base</button><button id="tPro">PS5 Pro</button></div>
<div class="chk" id="proSameRow"><input type="checkbox" id="proSame" checked><label for="proSame" style="margin:0;color:var(--fg)">Le profil Pro reprend les réglages de base</label></div>
<div id="settings"></div>

<div style="margin-top:12px"><button id="go">Préparer le jeu</button></div>
<div id="jobBox" class="hidden"><div class="msg" id="jobMsg"></div><pre id="jobLog"></pre></div>
</div>
</main>
<script>
const CSRF = <?= json_encode($_SESSION['csrf']) ?>;
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function api(a, body, qs='') {
  const opt = body === undefined ? {} : {method:'POST', headers:{'X-CSRF':CSRF,'Content-Type':'application/json'}, body:JSON.stringify(body)};
  const r = await fetch('api.php?a='+a+qs, opt);
  let j; try { j = await r.json(); } catch(e) { throw new Error('Réponse invalide du serveur (HTTP '+r.status+')'); }
  if (!r.ok || j.error) throw new Error(j.error || ('HTTP '+r.status));
  return j;
}
let SCHEMA = null, CURRENT = null, TAB = 'base';
const VALUES = {base:{}, pro:{}};

async function pollJob(id, onDone, box) {
  const m = box.msg, l = box.log;
  const tick = async () => {
    try {
      const j = await api('job', undefined, '&id='+id);
      m.textContent = j.status.message; m.className = 'msg' + (j.status.state==='error'?' err':j.status.state==='done'?' ok':'');
      l.textContent = j.log; l.scrollTop = l.scrollHeight;
      if (j.status.state === 'running') return setTimeout(tick, 1500);
      onDone(j.status);
    } catch(e) { m.textContent = e.message; m.className='msg err'; setTimeout(tick, 4000); }
  };
  tick();
}

async function loadFw() {
  try {
    const f = await api('fw_status');
    $('fwState').innerHTML = f.ready ? '<span class="badge ok">prêt</span> Firmware en cache.' : '<span class="badge">absent</span> Il sera téléchargé automatiquement à la première préparation (ou clique ci-dessous).';
    $('fwBtn').classList.toggle('hidden', f.ready); $('fwBtn').disabled = f.busy;
  } catch(e) { $('fwState').innerHTML = '<span class="msg err">'+esc(e.message)+'</span>'; }
}
$('fwBtn').onclick = async () => {
  $('fwBtn').disabled = true;
  try {
    const {job} = await api('fw_download', {});
    $('fwState').innerHTML = '<div class="msg" id="fwMsg">…</div><pre id="fwLog"></pre>';
    pollJob(job, () => loadFw(), {msg:$('fwMsg'), log:$('fwLog')});
  } catch(e) { $('fwState').innerHTML = '<span class="msg err">'+esc(e.message)+'</span>'; $('fwBtn').disabled = false; }
};

$('scanBtn').onclick = async () => {
  $('scanBtn').disabled = true; $('games').innerHTML = '<span class="hint">Recherche en cours…</span>';
  try {
    const {games} = await api('scan');
    if (!games.length) { $('games').innerHTML = '<span class="hint">Aucun dump PS3 (dossier avec PS3_DISC.SFB + PS3_GAME) trouvé.</span>'; return; }
    $('games').innerHTML = '';
    games.forEach(g => {
      const d = document.createElement('div'); d.className = 'game';
      const img = g.icon ? '<img loading="lazy" src="api.php?a=icon&path='+encodeURIComponent(g.path)+'" alt="">' : '<img alt="">';
      d.innerHTML = img + '<div class="t"><b>'+esc(g.title||g.name)+'</b><small>'+esc(g.title_id||'')+' · '+esc(g.path)+'</small>'
        + (g.error ? '<div class="hint" style="color:var(--err)">'+esc(g.error)+'</div>' : '')+'</div>'
        + '<span class="badge '+(g.prepared?'ok':'')+'">'+(g.prepared?'déjà préparé':'à préparer')+'</span>';
      if (!g.error) { const b = document.createElement('button'); b.textContent = g.prepared ? 'Mettre à jour' : 'Configurer'; b.onclick = () => openCfg(g); d.appendChild(b); }
      $('games').appendChild(d);
    });
  } catch(e) { $('games').innerHTML = '<span class="msg err">'+esc(e.message)+'</span>'; }
  finally { $('scanBtn').disabled = false; }
};

function renderSettings() {
  const root = $('settings'); root.innerHTML = '';
  const vals = VALUES[TAB];
  SCHEMA.groups.forEach((g, gi) => {
    const det = document.createElement('details'); if (gi === 0) det.open = true;
    det.innerHTML = '<summary>'+esc(g.name)+'</summary><div class="row"></div>';
    const row = det.querySelector('.row');
    g.settings.forEach(s => {
      const wrap = document.createElement('div'); let el;
      const cur = s.key in vals ? vals[s.key] : s.default;
      if (s.type === 'bool') {
        wrap.className = 'chk'; el = document.createElement('input'); el.type='checkbox'; el.checked = !!cur;
        el.onchange = () => vals[s.key] = el.checked;
        const lb = document.createElement('label'); lb.style.cssText='margin:0;color:var(--fg)'; lb.textContent = s.title;
        wrap.append(el, lb);
      } else {
        const lb = document.createElement('label'); lb.textContent = s.title; wrap.appendChild(lb);
        if (s.type === 'choice') { el = document.createElement('select'); s.options.forEach(o => { const op = document.createElement('option'); op.value = op.textContent = o; el.appendChild(op); }); el.value = cur; }
        else { el = document.createElement('input'); el.type = s.type === 'int' ? 'number' : 'text'; if (s.type==='int'){ el.min=s.limits[0]; el.max=s.limits[1]; } el.value = cur; }
        el.onchange = () => vals[s.key] = s.type === 'int' ? Number(el.value) : el.value;
        wrap.appendChild(el);
        if (s.hint) { const h = document.createElement('div'); h.className='hint'; h.textContent = s.hint; wrap.appendChild(h); }
      }
      row.appendChild(wrap);
    });
    root.appendChild(det);
  });
}
function setTab(t) { TAB = t; $('tBase').classList.toggle('on', t==='base'); $('tPro').classList.toggle('on', t==='pro'); renderSettings(); }
$('tBase').onclick = () => setTab('base');
$('tPro').onclick = () => { if ($('proSame').checked) { $('proSame').checked = false; VALUES.pro = {...VALUES.base}; } setTab('pro'); };
$('proSame').onchange = () => { if (!$('proSame').checked) VALUES.pro = {...VALUES.base}; else if (TAB==='pro') setTab('base'); };
$('inplace').onchange = () => $('outRow').classList.toggle('hidden', $('inplace').checked);

async function openCfg(g) {
  CURRENT = g;
  if (!SCHEMA) {
    try { SCHEMA = await api('settings'); } catch(e) { alert(e.message); return; }
    $('display').innerHTML = SCHEMA.display_modes.map(m => '<option>'+esc(m)+'</option>').join('');
    $('spu').innerHTML = SCHEMA.spu_modes.map(m => '<option'+(m===SCHEMA.default_spu_mode?' selected':'')+'>'+esc(m)+'</option>').join('');
    $('flags').innerHTML = Object.entries(SCHEMA.flags).map(([k,v]) => '<div class="chk"><input type="checkbox" data-flag="'+k+'" id="f_'+k+'"><label for="f_'+k+'" style="margin:0;color:var(--fg)">'+esc(v)+'</label></div>').join('');
    setTab('base');
  }
  $('cfgName').textContent = '· ' + (g.title || g.name);
  $('cfg').classList.remove('hidden'); $('jobBox').classList.add('hidden'); $('cfg').scrollIntoView({behavior:'smooth'});
  $('output').value = g.path + '-ps5';
}

$('go').onclick = async () => {
  if (!CURRENT) return;
  const flags = {}; document.querySelectorAll('[data-flag]').forEach(c => flags[c.dataset.flag] = c.checked);
  const art = {}; ['icon0','pic0','pic1','snd0'].forEach(k => { const v = $('a_'+k).value.trim(); if (v) art[k] = v; });
  const body = {disc: CURRENT.path, title: $('title').value.trim(), ppsa: $('ppsa').value.trim().toUpperCase(), display: $('display').value,
    spu_mode: $('spu').value, flags, art, inplace: $('inplace').checked, output: $('output').value.trim(), settings: VALUES.base};
  if (!$('proSame').checked) body.settings_pro = VALUES.pro;
  $('go').disabled = true; $('jobBox').classList.remove('hidden'); $('jobMsg').textContent = 'Envoi…'; $('jobMsg').className='msg'; $('jobLog').textContent='';
  try {
    const {job} = await api('start', body);
    pollJob(job, st => { $('go').disabled = false; if (st.state==='done') $('scanBtn').click(); }, {msg:$('jobMsg'), log:$('jobLog')});
  } catch(e) { $('jobMsg').textContent = e.message; $('jobMsg').className='msg err'; $('go').disabled = false; }
};


const fmt = n => n >= 1048576 ? (n/1048576).toFixed(1)+' Mo' : (n/1024).toFixed(0)+' Ko';
let COMP = null, DL = false;
const badge = (ok, txt) => '<span class="badge '+(ok?'ok':'')+'" style="'+(ok?'':'background:#4a2330;color:#ffb0b0')+'">'+txt+'</span>';
async function loadComponents(info) {
  try {
    const c = COMP = await api('components', undefined, info ? '&info=1' : '');
    let h = '';
    const k = c.checks;
    if (!k.bin_writable) h += '<div class="msg err">Le dossier du site n\'est pas inscriptible par l\'utilisateur PHP : impossible de créer <code>bin/</code>. Dans File Station, donne les droits de lecture/écriture au compte <b>http</b> sur le dossier du site.</div>';
    if (!k.data_writable) h += '<div class="msg err">Le dossier <code>data/</code> n\'est pas inscriptible par l\'utilisateur PHP.</div>';
    if (!k.curl) h += '<div class="msg">Extension PHP <b>curl</b> absente : téléchargement via le mode de secours (plus lent). Active-la dans Web Station.</div>';
    if (!k.zlib) h += '<div class="msg err">Extension PHP <b>zlib</b> absente : l\'extraction du runtime est impossible.</div>';
    if (!k.shell) h += '<div class="msg err">Les fonctions <b>proc_open</b>/<b>shell_exec</b> sont désactivées : le moteur ne pourra pas être lancé.</div>';
    $('checks').innerHTML = h;
    let t = '';
    c.components.forEach(r => {
      let st = r.installed ? badge(true, r.update ? 'mise à jour dispo ('+esc(r.latest)+')' : 'installé'+(r.tag?' · '+esc(r.tag):'')) : badge(false, 'manquant');
      const label = r.installed ? (r.update ? 'Mettre à jour' : 'Retélécharger') : 'Télécharger';
      t += '<div class="game" style="align-items:flex-start"><div class="t"><b>'+esc(r.label)+'</b><small>bin/'+esc(r.file)+(r.size?' · '+fmt(r.size):'')+'</small>'
        + '<div class="hint">'+esc(r.desc)+'</div><div class="bar hidden" id="bar_'+r.id+'"><i></i></div><div class="hint" id="msg_'+r.id+'"></div></div>'
        + st+'<button data-comp="'+r.id+'" class="'+(r.installed && !r.update?'sec':'')+'">'+label+'</button></div>';
    });
    if (c.engine_info && c.engine_info.engine) t += '<div class="hint">Moteur : '+esc(c.engine_info.engine)+'</div>';
    $('comp').innerHTML = t;
    document.querySelectorAll('[data-comp]').forEach(b => b.onclick = () => installComp(b.dataset.comp));
    document.querySelectorAll('[data-comp]').forEach(b => b.disabled = DL || c.busy);
    $('allBtn').disabled = DL || c.busy || c.components.every(r => r.installed);
    $('pwBlock').classList.toggle('hidden', c.password_in_config);
    if (!c.ready) $('setDet').open = true;
    $('scanBtn').disabled = !c.ready;
    if (c.ready && !window.FWLOADED) { window.FWLOADED = true; loadFw(); }
    return c;
  } catch(e) { $('comp').innerHTML = '<span class="msg err">'+esc(e.message)+'</span>'; }
}
async function installComp(id) {
  const bar = $('bar_'+id), msg = $('msg_'+id); if (!bar) return;
  DL = true; document.querySelectorAll('[data-comp],#allBtn').forEach(b => b.disabled = true);
  bar.classList.remove('hidden'); const fill = bar.firstElementChild; fill.style.width = '0%'; msg.textContent = 'Démarrage…';
  let fails = 0, ok = false;
  while (true) {
    try {
      const r = await api('comp_step', {id});
      fails = 0;
      if (r.state === 'downloading') { const p = Math.floor(r.done / r.total * 100); fill.style.width = p+'%'; msg.textContent = r.message+' : '+fmt(r.done)+' / '+fmt(r.total)+' ('+p+' %)'; }
      else if (r.state === 'busy') { await new Promise(s => setTimeout(s, 1500)); }
      else if (r.state === 'installed') { fill.style.width = '100%'; msg.textContent = r.message; ok = true; break; }
    } catch(e) { if (++fails >= 3) { msg.textContent = e.message; msg.style.color = 'var(--err)'; break; } await new Promise(s => setTimeout(s, 2000)); }
  }
  DL = false; await loadComponents(false); return ok;
}
$('allBtn').onclick = async () => {
  for (const r of (COMP ? COMP.components : [])) { if (!r.installed) { if (!await installComp(r.id)) break; } }
  loadFw();
};
$('latestBtn').onclick = async () => {
  $('latestInfo').textContent = 'Interrogation de GitHub…';
  try { const r = await api('latest'); $('latestInfo').textContent = 'Dernière release du moteur : '+r.tag+' · '+fmt(r.size)+' · SHA-256 '+r.sha256.slice(0,12)+'…'; await loadComponents(true);
// Rafraîchissement de la page pendant une tâche : on se rattache à la tâche en cours (elle tourne côté NAS).
(async () => {
  try {
    const c = await api('current');
    if (!c.job) return;
    if (c.kind === 'run') {
      $('cfg').classList.remove('hidden'); $('go').disabled = true; $('jobBox').classList.remove('hidden');
      pollJob(c.job, st => { $('go').disabled = false; if (st.state==='done') $('scanBtn').click(); }, {msg:$('jobMsg'), log:$('jobLog')});
    } else {
      $('fwState').innerHTML = '<div class="msg" id="fwMsg">…</div><pre id="fwLog"></pre>';
      pollJob(c.job, () => loadFw(), {msg:$('fwMsg'), log:$('fwLog')});
    }
  } catch(e) {}
})(); }
  catch(e) { $('latestInfo').textContent = e.message; }
};
$('pwBtn').onclick = async () => {
  $('pwMsg').textContent = '…';
  try {
    await api('password', {current:$('pwCur').value, new:$('pwNew').value, confirm:$('pwNew2').value});
    $('pwMsg').textContent = 'Mot de passe modifié.'; ['pwCur','pwNew','pwNew2'].forEach(i => $(i).value = '');
  } catch(e) { $('pwMsg').textContent = e.message; }
};
api('roots').then(r => $('roots').textContent = 'Dossiers : ' + r.roots.join(', ')).catch(()=>{});
loadComponents(true);
</script>
</body></html>
