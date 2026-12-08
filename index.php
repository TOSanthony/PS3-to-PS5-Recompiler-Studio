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
:root{--bg:#0b101b;--bg2:#0f1626;--card:#141c2f;--card2:#1a2440;--line:#26324f;--fg:#e9eef9;--mut:#8f9cba;--acc:#4a7bff;--acc2:#7a5cff;--ok:#2fbf71;--err:#ff6b6b;--warn:#f2b84b;--r:12px}
*{box-sizing:border-box}
html,body{height:100%}
body{margin:0;background:radial-gradient(1200px 600px at 80% -10%,#1a2550 0,transparent 60%),var(--bg);color:var(--fg);font:14.5px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif}
a{color:#9db8ff}code{background:#0b101b;border:1px solid var(--line);border-radius:5px;padding:0 5px;font-size:12px}
.hidden{display:none!important}

/* barre du haut */
.top{position:sticky;top:0;z-index:20;display:flex;align-items:center;gap:14px;padding:10px 20px;background:#0b101bd9;backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}
.logo{width:34px;height:34px;border-radius:10px;background:linear-gradient(135deg,var(--acc),var(--acc2));display:grid;place-items:center;font-weight:800;font-size:13px;box-shadow:0 4px 14px #4a7bff55}
.top h1{font-size:16px;margin:0;font-weight:700;letter-spacing:.2px}.top h1 small{display:block;font-size:11px;color:var(--mut);font-weight:400}
.chips{display:flex;gap:6px;flex-wrap:wrap;margin-left:auto}
.chip{display:inline-flex;align-items:center;gap:6px;font-size:12px;padding:4px 10px;border-radius:99px;background:var(--card);border:1px solid var(--line);color:var(--mut)}
.chip i{width:7px;height:7px;border-radius:50%;background:var(--err)}.chip.ok i{background:var(--ok)}.chip.ok{color:var(--fg)}.chip.warn i{background:var(--warn)}
.top .btn{margin-left:4px}

/* boutons / champs */
button,.btn{background:linear-gradient(180deg,#5586ff,var(--acc));color:#fff;border:0;border-radius:9px;padding:8px 14px;font:inherit;font-weight:600;cursor:pointer;transition:filter .15s,transform .05s;text-decoration:none;display:inline-flex;align-items:center;gap:6px;white-space:nowrap}
button:hover,.btn:hover{filter:brightness(1.12)}button:active{transform:translateY(1px)}
button.sec,.btn.sec{background:var(--card2);border:1px solid var(--line);color:var(--fg);font-weight:500}
button.ghost{background:transparent;border:1px solid transparent;color:var(--mut);font-weight:500}button.ghost:hover{color:var(--fg);background:var(--card2)}
button.sm{padding:5px 10px;font-size:13px}button:disabled{opacity:.45;cursor:not-allowed;filter:none}
input[type=text],input[type=number],input[type=password],select{width:100%;background:#0b101b;color:var(--fg);border:1px solid var(--line);border-radius:9px;padding:8px 10px;font:inherit;outline:none;transition:border-color .15s}
input:focus,select:focus{border-color:var(--acc)}
input[type=checkbox]{width:16px;height:16px;accent-color:var(--acc);flex:none}
label{display:block;font-size:12px;color:var(--mut);margin:0 0 4px;font-weight:600;letter-spacing:.2px}
.chk{display:flex;gap:9px;align-items:center;margin:7px 0;font-size:14px}.chk label{margin:0;color:var(--fg);font-weight:400;font-size:14px;letter-spacing:0}
.hint{font-size:12px;color:var(--mut);margin-top:3px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px 14px}
.badge{font-size:11.5px;padding:2px 9px;border-radius:99px;background:var(--card2);color:var(--mut);border:1px solid var(--line);white-space:nowrap}
.badge.ok{background:#12352a;color:#5fe0a0;border-color:#1c5a43}.badge.bad{background:#40202b;color:#ffb0b0;border-color:#6a2e3d}.badge.warn{background:#3d3115;color:var(--warn);border-color:#6a5420}
.msg{padding:9px 12px;border-radius:9px;margin:8px 0;background:var(--card2);border:1px solid var(--line)}.msg.err{background:#40202b;border-color:#6a2e3d;color:#ffd0d0}.msg.ok{background:#12352a;border-color:#1c5a43;color:#c8f5de}
pre{background:#080c14;border:1px solid var(--line);border-radius:9px;padding:10px;max-height:240px;overflow:auto;white-space:pre-wrap;font-size:12px;margin:6px 0 0}
.bar{height:6px;background:#0b101b;border:1px solid var(--line);border-radius:99px;margin-top:8px;overflow:hidden}.bar i{display:block;height:100%;width:0;background:linear-gradient(90deg,var(--acc),var(--acc2));transition:width .3s}

/* mise en page */
.app{display:grid;grid-template-columns:minmax(300px,380px) minmax(0,1fr);gap:18px;max-width:1500px;margin:0 auto;padding:18px 20px 30px;align-items:start}
.side{position:sticky;top:68px;max-height:calc(100vh - 86px);display:flex;flex-direction:column;background:var(--card);border:1px solid var(--line);border-radius:var(--r);overflow:hidden}
.side-h{padding:14px;border-bottom:1px solid var(--line)}.side-h h2{margin:0 0 10px;font-size:13px;text-transform:uppercase;letter-spacing:1px;color:var(--mut)}
.side-h .bt{display:flex;gap:8px}.side-h .bt button{flex:1;justify-content:center;padding:8px 8px;font-size:13px}
.roots{margin-top:10px;font-size:12px;color:var(--mut);display:flex;flex-wrap:wrap;gap:5px}.roots span{background:var(--bg2);border:1px solid var(--line);border-radius:7px;padding:2px 7px;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.roots a{color:var(--err);margin-left:5px;text-decoration:none}
#games{padding:10px;overflow:auto;flex:1;min-height:80px}
.game{display:flex;gap:11px;align-items:center;padding:9px;border:1px solid transparent;border-radius:11px;margin-bottom:6px;background:var(--bg2);cursor:pointer;transition:border-color .15s,background .15s}
.game:hover{border-color:var(--line);background:var(--card2)}.game.sel{border-color:var(--acc);background:#18244a}
.game img{width:84px;height:47px;object-fit:cover;border-radius:7px;background:#05080e;flex:none}
.game .t{flex:1;min-width:0}.game .t b{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.game .t small{color:var(--mut);display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:11.5px}
.game .act{display:flex;flex-direction:column;gap:5px;align-items:flex-end}
#mkBox{padding:0 10px 10px}
.empty{display:grid;place-items:center;text-align:center;min-height:50vh;color:var(--mut);border:1px dashed var(--line);border-radius:var(--r);padding:30px}
.empty b{display:block;font-size:18px;color:var(--fg);margin-bottom:6px}

/* espace de travail */
.work{background:var(--card);border:1px solid var(--line);border-radius:var(--r);overflow:hidden}
.work-h{display:flex;align-items:center;gap:14px;padding:16px 18px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,#18244a55,transparent)}
.work-h img{width:112px;height:63px;object-fit:cover;border-radius:9px;background:#05080e;flex:none}
.work-h h2{margin:0;font-size:19px}.work-h .sub{color:var(--mut);font-size:12.5px;margin-top:2px;word-break:break-all}
.tabs{display:flex;gap:2px;padding:0 12px;border-bottom:1px solid var(--line);overflow-x:auto}
.tabs button{background:transparent;border:0;border-bottom:2px solid transparent;border-radius:0;color:var(--mut);padding:11px 14px;font-weight:600;filter:none}
.tabs button:hover{color:var(--fg)}.tabs button.on{color:#fff;border-bottom-color:var(--acc)}
.pane{padding:18px;display:none}.pane.on{display:block}
.sect{background:var(--bg2);border:1px solid var(--line);border-radius:11px;padding:14px;margin-bottom:14px}
.sect>h3{margin:0 0 4px;font-size:14px}.sect>.hint{margin:0 0 10px}
.cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:14px}.cols .sect{margin:0}
.subtabs{display:inline-flex;background:var(--bg2);border:1px solid var(--line);border-radius:10px;padding:3px;gap:3px}
.subtabs button{background:transparent;border:0;color:var(--mut);padding:6px 14px;font-weight:600;filter:none}.subtabs button.on{background:var(--acc);color:#fff}
#settings details{border:1px solid var(--line);border-radius:11px;padding:0;margin:10px 0;background:var(--bg2)}
#settings summary{cursor:pointer;font-weight:600;padding:11px 14px}#settings details[open] summary{border-bottom:1px solid var(--line)}
#settings details>.row{padding:12px 14px;display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:10px 14px}
.dock{position:sticky;bottom:0;background:#0f1626f2;backdrop-filter:blur(8px);border-top:1px solid var(--line);padding:12px 18px}
.dock .line{display:flex;align-items:center;gap:12px;flex-wrap:wrap}.dock .sum{flex:1;color:var(--mut);font-size:12.5px;min-width:200px}
.dock #go{padding:11px 26px;font-size:15px}
#jobBox pre{max-height:160px}

/* fenêtres */
.modal{position:fixed;inset:0;z-index:100;background:#03060cc0;backdrop-filter:blur(3px);display:flex;align-items:center;justify-content:center;padding:18px}
.win{width:min(920px,100%);max-height:calc(100vh - 36px);display:flex;flex-direction:column;background:var(--card);border:1px solid var(--line);border-radius:14px;box-shadow:0 30px 80px #000c;overflow:hidden}
.win.sm{width:min(560px,100%)}
.win-h{display:flex;align-items:center;gap:10px;padding:14px 18px;border-bottom:1px solid var(--line)}.win-h h2{margin:0;font-size:17px;flex:1}
.win-b{display:grid;grid-template-columns:170px 1fr;min-height:0;flex:1}
.win-nav{border-right:1px solid var(--line);padding:10px;display:flex;flex-direction:column;gap:3px;background:var(--bg2)}
.win-nav button{background:transparent;border:0;justify-content:flex-start;color:var(--mut);font-weight:600;padding:9px 11px;filter:none;text-align:left}.win-nav button:hover{background:var(--card2);color:var(--fg)}.win-nav button.on{background:var(--card2);color:#fff;box-shadow:inset 3px 0 0 var(--acc)}
.win-c{padding:18px;overflow:auto}.win-c section{display:none}.win-c section.on{display:block}.win-c h3{margin:0 0 4px}
.comp{display:flex;gap:12px;align-items:center;padding:11px 12px;border:1px solid var(--line);border-radius:11px;margin-bottom:8px;background:var(--bg2)}
.comp .t{flex:1;min-width:0}.comp .t small{color:var(--mut);display:block}
.picker-list .game{cursor:pointer;padding:8px 10px}
body{overflow-x:hidden}.app>*,.work,.side{min-width:0}
@media(max-width:640px){.top{flex-wrap:wrap}.top .chips{order:3;width:100%;overflow-x:auto;flex-wrap:nowrap}.top .btn,.top button{padding:7px 10px;font-size:13px}.side-h .bt{flex-direction:column}.side-h .bt button{width:100%;flex:none}.comp{flex-wrap:wrap}.comp .t{flex:1 1 100%}.comp button{flex:1}.win-c{padding:12px}.work-h{flex-wrap:wrap}.dock{flex-wrap:wrap}.dock button{width:100%}.row{flex-wrap:wrap}}
@media(max-width:560px){.win-b{grid-template-columns:1fr;grid-template-rows:auto 1fr}.win-nav{flex-direction:row;overflow-x:auto;border-right:0;border-bottom:1px solid var(--line)}.win-nav button{white-space:nowrap}.modal{padding:8px}.win{max-height:calc(100vh - 16px)}}
@media(min-width:1700px){.app{max-width:1600px;margin-inline:auto}}
@media(max-width:980px){.app{grid-template-columns:minmax(0,1fr);padding:12px}.top{padding:8px 12px;gap:8px}.top h1 small{display:none}.top h1{font-size:14px}.pane{padding:12px}.work-h{padding:12px}.work-h img{width:84px;height:47px}.cols{grid-template-columns:minmax(0,1fr)}.dock{padding:10px 12px}.side{position:static;max-height:none}#games{max-height:340px}.win-b{grid-template-columns:1fr}.win-nav{flex-direction:row;overflow-x:auto;border-right:0;border-bottom:1px solid var(--line)}.chips{display:none}}
</style>
</head>
<body>
<div class="top">
  <div class="logo">P3</div>
  <h1>PS3 → PS5 Recompiler<small>version Synology</small></h1>
  <div class="chips" id="chips"></div>
  <button class="sec" id="setBtn" type="button">⚙ Paramètres</button>
  <a class="btn sec" href="logout.php">Déconnexion</a>
</div>

<div class="app">
<!-- Bibliothèque -->
<aside class="side">
  <div class="side-h"><h2>Bibliothèque</h2>
    <div class="bt"><button id="scanBtn" type="button">🔎 Rechercher les dumps</button><button id="pickBtn" class="sec" type="button">📁 Ajouter un dossier</button></div>
    <div class="roots" id="rootsList"></div>
  </div>
  <div id="games"><span class="hint">Clique sur « Rechercher les dumps ».</span></div>
  <div id="mkBox" class="hidden"><div class="msg" id="mkMsg"></div><pre id="mkLog"></pre></div>
</aside>

<!-- Espace de travail -->
<section>
  <div class="empty" id="empty"><div><b>Choisis un jeu dans la bibliothèque</b>Ajoute le dossier de tes dumps PS3, lance la recherche, puis clique sur un jeu pour le préparer.</div></div>

  <div class="work hidden" id="cfg">
    <div class="work-h"><img id="cfgIcon" alt=""><div style="min-width:0"><h2 id="cfgName"></h2><div class="sub" id="cfgSub"></div><div class="hint" id="compatLine"></div></div></div>
    <div class="tabs" id="wtabs">
      <button data-tab="general" class="on">Général</button><button data-tab="media">Images &amp; son</button><button data-tab="gfx">Graphismes</button><button data-tab="content">Contenu &amp; vérification</button><button data-tab="out">Sortie &amp; PKG</button>
    </div>

    <div class="pane on" id="pane_general">
      <div class="grid">
        <div><label>Titre affiché</label><input type="text" id="title" placeholder="vide = titre d'origine"></div>
        <div><label>PPSA</label><input type="text" id="ppsa" placeholder="PPSA97117 (vide = automatique)"></div>
        <div><label>Affichage</label><select id="display"></select></div>
        <div><label>Mode SPU</label><select id="spu"></select></div>
      </div>
      <div class="sect" style="margin-top:16px"><h3>Options du jeu</h3><div id="flags" class="grid" style="grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:0 18px"></div></div>
    </div>

    <div class="pane" id="pane_media">
      <div class="grid">
        <div><label>Icône (PNG / JPEG / WebP)</label><input type="text" id="a_icon0" placeholder="/volume1/…/icone.png"></div>
        <div><label>Fond PIC0</label><input type="text" id="a_pic0"></div>
        <div><label>Écran PIC1</label><input type="text" id="a_pic1"></div>
        <div><label>Son SND0 (WAV / MP3 / AT9…)</label><input type="text" id="a_snd0"></div>
      </div>
      <div class="sect" style="margin-top:16px"><h3>Son d'ambiance (SND0)</h3>
        <div class="hint" style="margin-bottom:8px">Sans fichier saisi, « Écouter » joue le SND0 d'origine du dump. Le son est converti en ATRAC9 (120 s max.) à la préparation.</div>
        <button type="button" class="sec" id="sndPlay">▶ Écouter</button> <button type="button" class="sec" id="sndExport">⬇ Exporter en AT9</button> <span class="hint" id="sndState"></span>
        <audio id="sndAudio" controls class="hidden" style="width:100%;margin-top:10px"></audio></div>
      <div class="hint">Les chemins sont ceux du NAS, dans les dossiers autorisés.</div>
    </div>

    <div class="pane" id="pane_gfx">
      <div style="display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin-bottom:6px">
        <div class="subtabs"><button id="tBase" class="on">PS5 base</button><button id="tPro">PS5 Pro</button></div>
        <div class="chk" id="proSameRow" style="margin:0"><input type="checkbox" id="proSame" checked><label for="proSame">Le profil Pro reprend la base</label></div>
        <button type="button" class="sec sm" id="recoBtn" style="margin-left:auto">✨ Réglages recommandés (base RPCS3)</button>
      </div>
      <div class="hint" id="recoState"></div>
      <div id="settings"></div>
    </div>

    <div class="pane" id="pane_content">
      <div class="cols">
        <div class="sect" id="pkgBox"><h3>Mises à jour, DLC et licences (PKG)</h3>
          <div class="hint">Cherche les PKG (update/DLC) et licences .rap/.edat de ce jeu ; ils sont importés dans <code>recompiler-data/</code>.</div>
          <label style="margin-top:8px">Dossier contenant les PKG</label><input type="text" id="pkgDir">
          <div style="margin-top:8px"><button type="button" class="sec" id="pkgFind">Chercher</button> <span class="hint" id="pkgState"></span></div>
          <div id="pkgList"></div>
          <div id="pkgBtnRow" class="hidden" style="margin-top:8px"><button type="button" id="pkgGo">Importer la sélection</button></div>
          <div id="pkgJob" class="hidden"><div class="msg" id="pkgMsg"></div><pre id="pkgLog"></pre></div></div>
        <div class="sect" id="patchBox"><h3>Patchs RPCS3</h3>
          <div class="hint">Catalogue officiel, filtré par jeu et par version. La sélection est incluse à la préparation.</div>
          <div style="margin-top:8px"><button type="button" class="sec" id="patchCat">Télécharger / actualiser le catalogue</button> <span class="hint" id="patchState"></span></div>
          <div id="patchList"></div>
          <div id="patchSaveRow" class="hidden" style="margin-top:8px"><button type="button" id="patchSave">Enregistrer la sélection</button></div></div>
        <div class="sect" id="verBox"><h3>Vérification du disque</h3>
          <div class="hint">Facultatif : IRD, clé de disque (16 octets / 32 hex) et ISO.</div>
          <div class="grid" style="margin-top:8px;grid-template-columns:1fr"><div><label>Fichier IRD</label><input type="text" id="v_ird" placeholder="/volume1/…/jeu.ird"></div>
          <div><label>Clé de disque (.key / .dkey)</label><input type="text" id="v_key"></div><div><label>Image ISO</label><input type="text" id="v_iso"></div></div>
          <div style="margin-top:8px"><button type="button" class="sec" id="verGo">Vérifier</button></div><div id="verOut"></div></div>
      </div>
    </div>

    <div class="pane" id="pane_out">
      <div class="cols">
        <div class="sect"><h3>Destination du jeu</h3>
          <div class="chk"><input type="checkbox" id="inplace"><label for="inplace">Écrire dans le dossier du dump</label></div>
          <div id="outRow"><label>Jeu créé dans (nouveau dossier)</label>
            <div style="display:flex;gap:8px"><input type="text" id="output"><button type="button" class="sec" id="outPick">📁 Choisir…</button></div>
            <div class="hint">Le jeu est créé dans un sous-dossier « nom-ps5 » du dossier choisi.</div></div></div>
        <div class="sect"><h3>PKG pour la PS5</h3>
          <div class="chk"><input type="checkbox" id="mkpkg" checked><label for="mkpkg">Créer aussi le .pkg (à côté du dossier du jeu, dans son dossier parent)</label></div>
          <div id="pkgOpts"><label>Compression du PKG</label><select id="kraken"><option value="fast">Rapide (défaut)</option><option value="balanced">Équilibrée (~6× plus long)</option><option value="smallest">Maximale (~9× plus long)</option><option value="stored">Aucune (PKG très volumineux)</option></select></div>
          <div class="hint" id="forgeHint"></div></div>
      </div>
    </div>

    <div class="dock">
      <div id="jobBox" class="hidden"><div class="msg" id="jobMsg"></div><pre id="jobLog"></pre></div>
      <div class="line"><div class="sum" id="dockSum"></div><button id="go" type="button">🚀 Préparer le jeu</button></div>
    </div>
  </div>
</section>
</div>

<!-- Sélecteur de dossier -->
<div id="picker" class="modal hidden"><div class="win sm">
  <div class="win-h"><h2 id="pickTitle">Choisir un dossier</h2><button class="ghost sm" id="pickClose" type="button">✕</button></div>
  <div style="padding:14px 18px;overflow:auto" class="picker-list">
    <div class="hint" id="pickPath" style="word-break:break-all;margin:0 0 8px"></div>
    <div id="pickList" style="max-height:48vh;overflow:auto"></div>
    <div class="hint" id="pickMsg"></div>
  </div>
  <div class="dock" style="position:static"><div class="line" style="justify-content:flex-end"><button id="pickAdd" type="button">Ajouter ce dossier</button></div></div>
</div></div>

<!-- Fenêtre Paramètres -->
<div id="settingsDlg" class="modal hidden"><div class="win">
  <div class="win-h"><h2>⚙ Paramètres</h2><button class="ghost sm" id="setClose" type="button">✕</button></div>
  <div class="win-b">
    <nav class="win-nav" id="setNav"><button data-s="bin" class="on">Fichiers binaires</button><button data-s="fw">Firmware PS3</button><button data-s="dirs">Dossiers</button><button data-s="sec">Sécurité</button></nav>
    <div class="win-c">
      <section id="s_bin" class="on"><h3>Fichiers binaires</h3><div class="hint" style="margin-bottom:12px">Installés dans le dossier <code>bin/</code> à côté du PHP.</div>
        <div id="checks"></div><div id="comp">Vérification…</div>
        <div style="margin-top:12px;display:flex;gap:8px;flex-wrap:wrap"><button id="allBtn" type="button">⬇ Tout télécharger</button><button id="latestBtn" class="sec" type="button">Vérifier les mises à jour</button></div>
        <div id="latestInfo" class="hint"></div></section>
      <section id="s_fw"><div id="fw"><h3>Firmware PS3 4.93</h3><div id="fwState" style="margin-top:8px">Vérification…</div>
        <div style="margin-top:10px"><button id="fwBtn" class="sec hidden" type="button">Télécharger le firmware</button></div></div></section>
      <section id="s_dirs"><h3>Dossiers analysés</h3><div class="hint" style="margin-bottom:10px">Les dossiers où le site cherche tes dumps et écrit les jeux préparés.</div>
        <div id="rootsList2" class="roots"></div><div style="margin-top:12px"><button id="pickBtn2" class="sec" type="button">📁 Ajouter un dossier</button></div></section>
      <section id="s_sec"><h3>Mot de passe</h3>
        <div id="pwBlock"><div class="grid" style="grid-template-columns:1fr;max-width:380px;margin-top:10px"><div><label>Mot de passe actuel</label><input type="password" id="pwCur" autocomplete="current-password"></div>
          <div><label>Nouveau (9 caractères min.)</label><input type="password" id="pwNew" autocomplete="new-password"></div>
          <div><label>Confirmation</label><input type="password" id="pwNew2" autocomplete="new-password"></div></div>
          <div style="margin-top:12px"><button id="pwBtn" class="sec" type="button">Changer le mot de passe</button></div><div id="pwMsg" class="hint"></div></div></section>
    </div>
  </div>
</div></div>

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
function showTab(t) { document.querySelectorAll('#wtabs button').forEach(b => b.classList.toggle('on', b.dataset.tab === t)); document.querySelectorAll('.pane').forEach(p => p.classList.toggle('on', p.id === 'pane_' + t)); if (t === 'content' && CURRENT && !PATCHES.length) loadPatches(); }
document.querySelectorAll('#wtabs button').forEach(b => b.onclick = () => showTab(b.dataset.tab));
function openSettings(sec) { $('settingsDlg').classList.remove('hidden'); if (sec) showSet(sec); }
function showSet(sec) { document.querySelectorAll('#setNav button').forEach(b => b.classList.toggle('on', b.dataset.s === sec)); document.querySelectorAll('.win-c section').forEach(x => x.classList.toggle('on', x.id === 's_' + sec)); }
$('setBtn').onclick = () => openSettings();
$('setClose').onclick = () => $('settingsDlg').classList.add('hidden');
document.querySelectorAll('#setNav button').forEach(b => b.onclick = () => showSet(b.dataset.s));
document.addEventListener('keydown', e => { if (e.key === 'Escape') { if (!$('picker').classList.contains('hidden')) $('picker').classList.add('hidden'); else $('settingsDlg').classList.add('hidden'); } });
['settingsDlg', 'picker'].forEach(id => $(id).addEventListener('mousedown', e => { if (e.target === $(id)) $(id).classList.add('hidden'); }));
function renderChips() {
  const c = COMP; if (!c) return;
  const by = id => c.components.find(x => x.id === id);
  const chip = (ok, txt, warn) => '<span class="chip ' + (ok ? 'ok' : warn ? 'warn' : '') + '"><i></i>' + txt + '</span>';
  $('chips').innerHTML = chip(by('engine') && by('engine').installed && !by('engine').update, 'Moteur') + chip(c.ready, 'Runtime') + chip(by('forge') && by('forge').installed, 'Outil PKG', true) + (window.FWOK === undefined ? '' : chip(window.FWOK, 'Firmware', true));
}
function updateSum() {
  const out = $('inplace').checked ? 'dans le dossier du dump' : ($('output').value.trim() || '—');
  $('dockSum').innerHTML = 'Sortie : <b style="color:var(--fg)">' + esc(out) + '</b>' + ($('mkpkg').checked ? ' · + .pkg dans ' + esc(CURRENT ? parentDir(CURRENT.path) : '') : '');
}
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
    $('fwBtn').classList.toggle('hidden', f.ready); $('fwBtn').disabled = f.busy; window.FWOK = !!f.ready; renderChips();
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
    const seen = new Set();
    games.filter(g => !seen.has(g.path) && seen.add(g.path)).forEach(g => {
      const d = document.createElement('div'); d.className = 'game'; d.dataset.path = g.path;
      const img = g.icon ? '<img loading="lazy" src="api.php?a=icon&path='+encodeURIComponent(g.path)+'" alt="">' : '<img alt="">';
      d.innerHTML = img + '<div class="t"><b>'+esc(g.title||g.name)+'</b><small>'+esc(g.title_id||'')+' · '+esc(g.path)+'</small>'
        + (g.error ? '<small style="color:var(--err)">'+esc(g.error)+'</small>' : '')+'</div><div class="act"><span class="badge '+(g.prepared?'ok':'')+'">'+(g.prepared?'préparé':'à préparer')+'</span></div>';
      if (!g.error) {
        d.onclick = () => openCfg(g);
        if (g.prepared) { const k = document.createElement('button'); k.className = 'sec sm'; k.textContent = 'PKG'; k.title = 'Créer le .pkg PS5 de ce jeu préparé'; k.onclick = ev => { ev.stopPropagation(); makePkg(g); }; d.querySelector('.act').appendChild(k); }
      }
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
$('inplace').onchange = () => { $('outRow').classList.toggle('hidden', $('inplace').checked); updateSum(); };
$('output').oninput = updateSum;
$('mkpkg').onchange = () => { $('pkgOpts').classList.toggle('hidden', !$('mkpkg').checked); forgeHint(); updateSum(); };

async function openCfg(g) {
  CURRENT = g;
  if (!SCHEMA) {
    try { SCHEMA = await api('settings'); } catch(e) { alert(e.message); return; }
    $('display').innerHTML = SCHEMA.display_modes.map(m => '<option>'+esc(m)+'</option>').join('');
    $('spu').innerHTML = SCHEMA.spu_modes.map(m => '<option'+(m===SCHEMA.default_spu_mode?' selected':'')+'>'+esc(m)+'</option>').join('');
    $('flags').innerHTML = Object.entries(SCHEMA.flags).map(([k,v]) => '<div class="chk"><input type="checkbox" data-flag="'+k+'" id="f_'+k+'"><label for="f_'+k+'" style="margin:0;color:var(--fg)">'+esc(v)+'</label></div>').join('');
    setTab('base');
  }
  $('cfgIcon').src = g.icon ? 'api.php?a=icon&path=' + encodeURIComponent(g.path) : ''; $('cfgIcon').classList.toggle('hidden', !g.icon);
  $('cfgSub').textContent = (g.title_id || '') + ' · ' + g.path;
  $('cfgName').textContent = g.title || g.name;
  document.querySelectorAll('#games .game').forEach(x => x.classList.toggle('sel', x.dataset.path === g.path));
  $('empty').classList.add('hidden'); $('cfg').classList.remove('hidden'); $('jobBox').classList.add('hidden'); showTab('general'); updateSum();
  if (innerWidth < 980) $('cfg').scrollIntoView({behavior:'smooth'});
  $('output').value = parentDir(g.path) + '/' + g.name + '-ps5'; $('inplace').checked = false; $('outRow').classList.remove('hidden'); forgeHint();
  PATCHES = []; PKGDATA = null; resetExtras(); updateSum();
}

$('go').onclick = async () => {
  if (!CURRENT) return;
  const flags = {}; document.querySelectorAll('[data-flag]').forEach(c => flags[c.dataset.flag] = c.checked);
  const art = {}; ['icon0','pic0','pic1','snd0'].forEach(k => { const v = $('a_'+k).value.trim(); if (v) art[k] = v; });
  const body = {disc: CURRENT.path, title: $('title').value.trim(), ppsa: $('ppsa').value.trim().toUpperCase(), display: $('display').value,
    spu_mode: $('spu').value, flags, art, inplace: $('inplace').checked, output: $('output').value.trim(), settings: VALUES.base,
    make_pkg: $('mkpkg').checked, kraken: $('kraken').value, pkg_dir: parentDir(CURRENT.path)};
  if (!$('proSame').checked) body.settings_pro = VALUES.pro;
  $('go').disabled = true; $('jobBox').classList.remove('hidden'); $('jobMsg').textContent = 'Envoi…'; $('jobMsg').className='msg'; $('jobLog').textContent='';
  try {
    const {job} = await api('start', body);
    pollJob(job, st => { $('go').disabled = false; if (st.state==='done') $('scanBtn').click(); }, {msg:$('jobMsg'), log:$('jobLog')});
  } catch(e) { $('jobMsg').textContent = e.message; $('jobMsg').className='msg err'; $('go').disabled = false; }
};


const fmt = n => n >= 1048576 ? (n/1048576).toFixed(1)+' Mo' : (n/1024).toFixed(0)+' Ko';
let COMP = null, DL = false;
const badge = (ok, txt) => '<span class="badge '+(ok?'ok':'bad')+'">'+txt+'</span>';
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
      t += '<div class="comp"><div class="t"><b>'+esc(r.label)+'</b><small>bin/'+esc(r.file)+(r.size?' · '+fmt(r.size):'')+'</small>'
        + '<div class="hint">'+esc(r.desc)+'</div><div class="bar hidden" id="bar_'+r.id+'"><i></i></div><div class="hint" id="msg_'+r.id+'"></div></div>'
        + st+'<button data-comp="'+r.id+'" class="'+(r.installed && !r.update?'sec':'')+'">'+label+'</button></div>';
    });
    if (c.engine_info && c.engine_info.engine) t += '<div class="hint">Moteur : '+esc(c.engine_info.engine)+'</div>';
    $('comp').innerHTML = t;
    document.querySelectorAll('[data-comp]').forEach(b => b.onclick = () => installComp(b.dataset.comp));
    document.querySelectorAll('[data-comp]').forEach(b => b.disabled = DL || c.busy);
    $('allBtn').disabled = DL || c.busy || c.components.every(r => r.installed);
    $('pwBlock').classList.toggle('hidden', c.password_in_config);
    renderChips(); if (!c.ready && !window.SETSHOWN) { window.SETSHOWN = true; openSettings(); }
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
  try { const r = await api('latest'); $('latestInfo').textContent = 'Dernière release du moteur : '+r.tag+' · '+fmt(r.size)+' · SHA-256 '+r.sha256.slice(0,12)+'…'; await loadComponents(true); }
  catch(e) { $('latestInfo').textContent = e.message; }
};
$('pwBtn').onclick = async () => {
  $('pwMsg').textContent = '…';
  try {
    await api('password', {current:$('pwCur').value, new:$('pwNew').value, confirm:$('pwNew2').value});
    $('pwMsg').textContent = 'Mot de passe modifié.'; ['pwCur','pwNew','pwNew2'].forEach(i => $(i).value = '');
  } catch(e) { $('pwMsg').textContent = e.message; }
};

// ---------- Dossiers du NAS : liste et explorateur ----------
let PICK = null, PICKCB = null;
const FORGE_OK = () => !!(COMP && COMP.components.find(c => c.id === 'forge' && c.installed));
function forgeHint() {
  const on = $('mkpkg').checked, ok = FORGE_OK();
  $('forgeHint').innerHTML = on && !ok ? '<span style="color:var(--warn)">L’outil de création de PKG n’est pas installé : ouvre ⚙ Paramètres et télécharge « ps5-dump-forge ».</span>' : '';
}
async function loadRoots() {
  try {
    const r = await api('roots');
    const h = r.roots.length ? r.roots.map(x => '<span title="'+esc(x)+'">'+esc(x)+(r.removable.includes(x) ? '<a href="#" data-rm="'+esc(x)+'">✕</a>' : '')+'</span>').join('') : '<span>aucun dossier</span>';
    $('rootsList').innerHTML = h; $('rootsList2').innerHTML = h;
    document.querySelectorAll('[data-rm]').forEach(a => a.onclick = async ev => { ev.preventDefault(); await api('roots_remove', {path: a.dataset.rm}); loadRoots(); });
  } catch(e) {}
}
async function browse(path) {
  $('pickMsg').textContent = '';
  try {
    const r = await api('browse', undefined, '&path=' + encodeURIComponent(path || '/')); PICK = r;
    $('pickPath').textContent = r.path === '/' ? 'Volumes du NAS' : r.path;
    let h = r.parent !== null ? '<div class="game" style="cursor:pointer" data-go="' + esc(r.parent) + '"><div class="t"><b>⬆ Dossier parent</b></div></div>' : '';
    h += r.dirs.map(d => '<div class="game" style="cursor:pointer" data-go="' + esc(d.path) + '"><div class="t"><b>📁 ' + esc(d.name) + '</b></div></div>').join('');
    if (!r.dirs.length) h += '<span class="hint">Aucun sous-dossier.</span>';
    $('pickList').innerHTML = h;
    $('pickList').querySelectorAll('[data-go]').forEach(d => d.onclick = () => browse(d.dataset.go));
    const select = !!PICKCB;
    $('pickAdd').disabled = r.path === '/' || (!select && r.allowed);
    $('pickAdd').textContent = select ? 'Choisir ce dossier' : (r.allowed ? 'Déjà analysé' : 'Ajouter ce dossier');
    if (r.path !== '/' && !r.readable) $('pickMsg').textContent = 'Attention : PHP (compte http) ne peut pas lire ce dossier. Donne-lui les droits dans File Station.';
    else if (select && r.path !== '/' && !r.writable) $('pickMsg').textContent = 'Attention : PHP (compte http) ne peut pas écrire dans ce dossier. Donne-lui les droits dans File Station.';
  } catch(e) { $('pickMsg').textContent = e.message; }
}
function openPicker(cb, start) {
  PICKCB = cb || null; $('pickTitle').textContent = cb ? 'Choisir le dossier de destination' : 'Ajouter un dossier à analyser';
  $('picker').classList.remove('hidden'); browse(start || '/');
}
$('pickBtn').onclick = () => openPicker(null);
$('pickBtn2').onclick = () => openPicker(null);
$('outPick').onclick = () => openPicker(async dir => { $('output').value = dir.replace(/\/+$/, '') + '/' + (CURRENT ? CURRENT.name : 'jeu') + '-ps5'; updateSum(); }, '/');
$('pickClose').onclick = () => $('picker').classList.add('hidden');
$('pickAdd').onclick = async () => {
  if (!PICK) return;
  try {
    await api('roots_add', {path: PICK.path}); await loadRoots(); $('picker').classList.add('hidden');
    if (PICKCB) { await PICKCB(PICK.path); PICKCB = null; } else { $('scanBtn').click(); }
  } catch(e) { $('pickMsg').textContent = e.message; }
};

// --- Créer le .pkg d'un jeu déjà préparé ---
async function makePkg(g) {
  $('mkBox').classList.remove('hidden'); $('mkMsg').textContent = 'Envoi…'; $('mkMsg').className = 'msg'; $('mkLog').textContent = '';
  try {
    const {job} = await api('pkg_make', {game: g.path, pkg_dir: parentDir(g.path), kraken: 'fast'});
    $('go').disabled = true;
    pollJob(job, () => { $('go').disabled = false; }, {msg: $('mkMsg'), log: $('mkLog')});
  } catch(e) { $('mkMsg').textContent = e.message; $('mkMsg').className = 'msg err'; }
}
loadRoots();
// ---------- Contenu supplémentaire : PKG, vérification, compatibilité, patchs, audio ----------
const BUSY = (b, v) => { b.disabled = v; };
function parentDir(p) { return p.replace(/\/+$/, '').replace(/\/[^\/]*$/, '') || '/'; }

function resetExtras() {
  $('pkgDir').value = parentDir(CURRENT.path); $('pkgList').innerHTML = ''; $('pkgState').textContent = ''; $('pkgBtnRow').classList.add('hidden'); $('pkgJob').classList.add('hidden');
  $('verOut').innerHTML = ''; $('patchList').innerHTML = ''; $('patchState').textContent = ''; $('patchSaveRow').classList.add('hidden');
  $('recoState').textContent = ''; $('sndState').textContent = ''; $('sndAudio').classList.add('hidden'); $('sndAudio').removeAttribute('src');
  $('compatLine').textContent = '';
  if (CURRENT.title_id) loadCompat();
  api('pkg_list', {disc: CURRENT.path, dir: CURRENT.path}).then(r => { const i = r.installed || {};
    $('pkgState').textContent = (i.update_version ? 'Update installée : ' + i.update_version + '. ' : '') + (i.dlc_files ? i.dlc_files + ' fichier(s) DLC installé(s).' : ''); }).catch(() => {});
}

async function loadCompat(refresh) {
  const line = $('compatLine');
  try {
    if (refresh) { line.textContent = 'Actualisation de l’index RPCS3…'; await api('compat_refresh', {}); }
    const c = await api('compat', undefined, '&serial=' + encodeURIComponent(CURRENT.title_id));
    const st = c.status ? '<span class="badge ' + (c.status === 'Playable' ? 'ok' : '') + '">' + esc(c.status) + '</span>' : '<span class="badge">inconnu</span>';
    line.innerHTML = 'Compatibilité RPCS3 : ' + st + ' · <a href="' + esc(c.url) + '" target="_blank" rel="noopener noreferrer" style="color:var(--acc,#6cf)">fiche</a> · index du ' + esc(c.checked || '—')
      + ' · <a href="#" id="compatRef" style="color:var(--acc,#6cf)">actualiser</a>';
    $('compatRef').onclick = ev => { ev.preventDefault(); loadCompat(true); };
  } catch(e) { line.innerHTML = '<span class="msg err">' + esc(e.message) + '</span>'; }
}

$('recoBtn').onclick = async () => {
  if (!CURRENT || !CURRENT.title_id) return;
  BUSY($('recoBtn'), true); $('recoState').textContent = 'Recherche dans la base RPCS3…'; $('recoState').className = 'hint';
  try {
    const r = await api('recommend', undefined, '&serial=' + encodeURIComponent(CURRENT.title_id));
    if (!r.settings.length) { $('recoState').textContent = 'Aucun réglage graphique recommandé pour ce jeu.'; return; }
    r.settings.forEach(x => { VALUES.base[x.key] = x.value; if (!$('proSame').checked) VALUES.pro[x.key] = x.value; });
    renderSettings();
    $('recoState').textContent = r.settings.length + ' réglage(s) appliqué(s)' + (r.skipped.length ? ', ' + r.skipped.length + ' ignoré(s)' : '') + (r.cached ? ' (base en cache)' : '') + '. Vérifie-les puis lance la préparation.';
  } catch(e) { $('recoState').textContent = e.message; $('recoState').className = 'hint msg err'; }
  finally { BUSY($('recoBtn'), false); }
};

// --- PKG ---
let PKGDATA = null;
$('pkgFind').onclick = async () => {
  if (!CURRENT) return;
  BUSY($('pkgFind'), true); $('pkgState').textContent = 'Analyse…'; $('pkgList').innerHTML = ''; $('pkgBtnRow').classList.add('hidden');
  try {
    const r = await api('pkg_list', {disc: CURRENT.path, dir: $('pkgDir').value.trim()}); PKGDATA = r;
    const i = r.installed || {};
    $('pkgState').textContent = (i.update_version ? 'Update installée : ' + i.update_version + '. ' : '') + (i.dlc_files ? i.dlc_files + ' fichier(s) DLC installé(s). ' : '')
      + (r.ignored ? r.ignored + ' PKG d’autres jeux ignoré(s).' : '');
    let h = '';
    r.packages.forEach((p, n) => {
      h += '<div class="chk"><input type="checkbox" class="pk" data-n="' + n + '" id="pk' + n + '" checked><label for="pk' + n + '" style="margin:0;color:var(--fg)">'
        + '<b>' + esc(p.title) + '</b> · ' + (p.update ? 'update ' + esc(p.version) : 'DLC') + ' · ' + fmt(p.size) + '<br><small>' + esc(p.name) + (p.licenses.length ? ' · licence associée' : '') + '</small></label></div>';
    });
    r.licenses.forEach((l, n) => {
      h += '<div class="chk"><input type="checkbox" class="lc" data-n="' + n + '" id="lc' + n + '" checked><label for="lc' + n + '" style="margin:0;color:var(--fg)">Licence · <small>' + esc(l.split('/').pop()) + '</small></label></div>';
    });
    r.errors.forEach(e => { h += '<div class="hint" style="color:var(--err)">' + esc(e) + '</div>'; });
    if (!h) h = '<span class="hint">Aucun PKG ni licence pour ce jeu dans ce dossier (recherche sur 2 niveaux).</span>';
    $('pkgList').innerHTML = h; $('pkgBtnRow').classList.toggle('hidden', !r.packages.length && !r.licenses.length);
  } catch(e) { $('pkgState').textContent = e.message; }
  finally { BUSY($('pkgFind'), false); }
};
$('pkgGo').onclick = async () => {
  if (!PKGDATA) return;
  const pkgs = [...document.querySelectorAll('.pk:checked')].map(c => PKGDATA.packages[+c.dataset.n].path);
  const lic = [...document.querySelectorAll('.lc:checked')].map(c => PKGDATA.licenses[+c.dataset.n]);
  if (!pkgs.length && !lic.length) { $('pkgState').textContent = 'Rien de sélectionné.'; return; }
  BUSY($('pkgGo'), true); BUSY($('go'), true); $('pkgJob').classList.remove('hidden'); $('pkgMsg').textContent = 'Envoi…'; $('pkgMsg').className = 'msg'; $('pkgLog').textContent = '';
  try {
    const {job} = await api('pkg_import', {disc: CURRENT.path, pkgs, licenses: lic});
    pollJob(job, st => { BUSY($('pkgGo'), false); BUSY($('go'), false); if (st.state === 'done') $('pkgFind').click(); }, {msg: $('pkgMsg'), log: $('pkgLog')});
  } catch(e) { $('pkgMsg').textContent = e.message; $('pkgMsg').className = 'msg err'; BUSY($('pkgGo'), false); BUSY($('go'), false); }
};

// --- Vérification IRD / clé / ISO ---
$('verGo').onclick = async () => {
  if (!CURRENT) return;
  BUSY($('verGo'), true); $('verOut').innerHTML = '<span class="hint">Vérification…</span>';
  try {
    const r = await api('verify', {disc: CURRENT.path, ird: $('v_ird').value.trim(), key: $('v_key').value.trim(), iso: $('v_iso').value.trim()});
    $('verOut').innerHTML = (r.notes.length ? r.notes : ['Dump valide : ' + (r.report.title_id || '')]).map(n => '<div class="msg ok">' + esc(n) + '</div>').join('');
  } catch(e) { $('verOut').innerHTML = '<div class="msg err">' + esc(e.message) + '</div>'; }
  finally { BUSY($('verGo'), false); }
};

// --- Patchs RPCS3 ---
let PATCHES = [];
async function loadPatches() {
  if (!CURRENT) return;
  $('patchState').textContent = 'Chargement…';
  try {
    const r = await api('patch_list', undefined, '&disc=' + encodeURIComponent(CURRENT.path)); PATCHES = r.patches;
    if (!r.catalog) { $('patchState').textContent = 'Catalogue absent : télécharge-le d’abord.'; $('patchList').innerHTML = ''; $('patchSaveRow').classList.add('hidden'); return; }
    $('patchState').textContent = r.patches.length ? r.patches.length + ' patch(s) pour ' + r.serial + ' v' + (r.version || '?') : 'Aucun patch pour ' + r.serial + ' v' + (r.version || '?') + '.';
    $('patchList').innerHTML = r.patches.map(p => '<div class="chk"><input type="checkbox" class="pt" data-id="' + p.id + '" data-g="' + esc(p.group) + '" id="pt' + p.id + '"' + (p.enabled ? ' checked' : '') + '>'
      + '<label for="pt' + p.id + '" style="margin:0;color:var(--fg)"><b>' + esc(p.name) + '</b> · ' + esc(p.version) + (p.group ? ' · groupe ' + esc(p.group) : '')
      + (p.notes ? '<br><small>' + esc(p.notes) + '</small>' : '') + '</label></div>').join('');
    document.querySelectorAll('.pt').forEach(c => c.onchange = () => { if (c.checked && c.dataset.g) document.querySelectorAll('.pt').forEach(o => { if (o !== c && o.dataset.g === c.dataset.g) o.checked = false; }); });
    $('patchSaveRow').classList.toggle('hidden', !r.patches.length);
  } catch(e) { $('patchState').textContent = e.message; }
}
$('patchCat').onclick = async () => {
  BUSY($('patchCat'), true); $('patchState').textContent = 'Téléchargement du catalogue…';
  try { const r = await api('patch_catalog', {}); await loadPatches(); if (!r.updated) $('patchState').textContent += ' (catalogue déjà à jour)'; }
  catch(e) { $('patchState').textContent = e.message; }
  finally { BUSY($('patchCat'), false); }
};
$('patchSave').onclick = async () => {
  const ids = [...document.querySelectorAll('.pt:checked')].map(c => +c.dataset.id);
  BUSY($('patchSave'), true);
  try { const r = await api('patch_save', {disc: CURRENT.path, ids}); $('patchState').textContent = r.saved + ' patch(s) activé(s) : inclus à la prochaine préparation.'; }
  catch(e) { $('patchState').textContent = e.message; }
  finally { BUSY($('patchSave'), false); }
};

// --- Audio SND0 ---
async function sndAction(kind) {
  if (!CURRENT) return;
  const v = $('a_snd0').value.trim() || CURRENT.path + '/PS3_GAME/SND0.AT3';
  const btn = kind === 'preview' ? $('sndPlay') : $('sndExport');
  BUSY($('sndPlay'), true); BUSY($('sndExport'), true); $('sndState').textContent = kind === 'preview' ? 'Décodage…' : 'Conversion ATRAC9…';
  try {
    const r = await api(kind === 'preview' ? 'audio_preview' : 'audio_export', {path: v});
    if (kind === 'preview') { const a = $('sndAudio'); a.src = r.url; a.classList.remove('hidden'); a.play().catch(() => {}); $('sndState').textContent = ''; }
    else { $('sndState').innerHTML = 'AT9 prêt (' + fmt(r.size) + ') · <a href="' + esc(r.url) + '" style="color:var(--acc,#6cf)">télécharger</a>'; }
  } catch(e) { $('sndState').textContent = e.message; }
  finally { BUSY($('sndPlay'), false); BUSY($('sndExport'), false); }
}
$('sndPlay').onclick = () => sndAction('preview');
$('sndExport').onclick = () => sndAction('export');

loadComponents(true);
// Rafraîchissement de la page pendant une tâche : on se rattache à la tâche en cours (elle tourne côté NAS).
(async () => {
  try {
    const c = await api('current');
    if (!c.job) return;
    if (c.kind === 'pkgmake') {
      $('mkBox').classList.remove('hidden'); $('go').disabled = true;
      pollJob(c.job, () => { $('go').disabled = false; }, {msg:$('mkMsg'), log:$('mkLog')});
    } else if (c.kind === 'pkg') {
      $('cfg').classList.remove('hidden'); showTab('content'); $('empty').classList.add('hidden'); $('go').disabled = true; $('pkgJob').classList.remove('hidden');
      pollJob(c.job, () => { $('go').disabled = false; }, {msg:$('pkgMsg'), log:$('pkgLog')});
    } else if (c.kind === 'run') {
      $('empty').classList.add('hidden'); $('cfg').classList.remove('hidden'); $('go').disabled = true; $('jobBox').classList.remove('hidden');
      pollJob(c.job, st => { $('go').disabled = false; if (st.state==='done') $('scanBtn').click(); }, {msg:$('jobMsg'), log:$('jobLog')});
    } else {
      $('fwState').innerHTML = '<div class="msg" id="fwMsg">…</div><pre id="fwLog"></pre>';
      pollJob(c.job, () => loadFw(), {msg:$('fwMsg'), log:$('fwLog')});
    }
  } catch(e) {}
})();
</script>
</body></html>
