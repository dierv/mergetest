/* Stelladrop — lingue (6/12/2026, l'utente: "prepara anche la versione inglese"; 10/12: "procediamo con le tue traduzioni": tedesco,
   francese, spagnolo, portoghese brasiliano, giapponese). La prima lingua del telefono, se c'è; altrimenti inglese. Si cambia in
   Impostazioni (salvato in localStorage 'semeV3.lingua'), o con ?lang=xx. Ogni lingua ha il suo vocabolario lingua_xx.js (V3_XX_DICT,
   V3_XX_HINTS…), caricato da index.html; l'inglese c'è sempre e fa da riserva per le frasi che mancano (menu di prova).
   Nel codice: T('testo') per le stringhe, tl`testo ${x}` per i modelli (la chiave è il testo con {0}, {1} al posto dei valori).
   Il vocabolario inglese è in lingua_en.js (V3_EN_DICT); qui ci sono anche i nomi dei livelli e i suggerimenti. */
(function (root) {
  'use strict';
  let q = null, saved = null;
  try { q = new URLSearchParams(location.search).get('lang'); } catch (e) { /* senza location */ }
  try { saved = localStorage.getItem('semeV3.lingua'); } catch (e) { /* niente storage */ }
  /* 10/12, l'utente: "se telefono italiano la lingua predefinita è italiano, altrimenti inglese". Nell'app per iPhone navigator.language
     segue le lingue dichiarate dall'app (fino alla build 31 solo «it»: anche i telefoni in inglese vedevano l'italiano), quindi l'app
     passa le lingue vere del telefono in window.__natLangs (SceneDelegate.swift); sul sito e su Android vale navigator. Senza niente: inglese. */
  const natL = typeof window !== 'undefined' && Array.isArray(window.__natLangs) && window.__natLangs[0];
  const nav = natL || (typeof navigator !== 'undefined' && ((navigator.languages && navigator.languages[0]) || navigator.language)) || 'en';
  const SUP = ['it', 'en', 'de', 'fr', 'es', 'pt', 'ja'];
  const pick = x => { const c = String(x || '').slice(0, 2).toLowerCase(); return SUP.includes(c) ? c : 'en'; };
  const LANG = pick(q || saved || nav), X = 'V3_' + LANG.toUpperCase() + '_';
  const EN = root.V3_EN_DICT || {}, DL = LANG === 'en' ? EN : (root[X + 'DICT'] || {});
  const has = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
  const data = n => Object.assign({}, root['V3_EN_' + n] || {}, LANG === 'en' ? {} : root[X + n] || {});   /* nomi, suggerimenti…: inglese di riserva */
  const FMT = Object.assign({ /* inglese */
    lvl: (p, t) => 'The ' + p + ' of ' + t,
    newPiece: 'New piece: the <b>{0}</b>!', toGet: 'To get it, merge two {0}.', plurLower: true,
    date: (d, mon) => d + ' ' + mon, sep: ',' }, LANG === 'it' ? { sep: '.' } : root[X + 'FMT'] || {});
  const MISS = new Set();
  const looksIt = s => /[àèéìòù]|\b(il|la|le|di|del|della|con|per|che|non|una|ogni|vite|monete|livello|mosse|pezzi|pezzo|Tocca|Serve|Prendi|nuovo|cariche|stelle|premio)\b/.test(s);
  const fill = (t, a) => a.length ? t.replace(/\{(\d+)\}/g, (m, i) => a[+i] !== undefined ? a[+i] : m) : t;
  function look(key) {
    if (LANG === 'it') return key;
    if (has(DL, key)) return DL[key];
    if (looksIt(key)) MISS.add(key);
    return has(EN, key) ? EN[key] : key;
  }
  function T(s, ...a) { return fill(look(String(s)), a); }
  function tl(str, ...v) {
    let key = str[0]; for (let i = 1; i < str.length; i++) key += '{' + (i - 1) + '}' + str[i];
    const t = look(key);
    return t === key ? v.reduce((acc, x, i) => acc + x + str[i + 1], str[0]) : fill(t, v);
  }
  /* testi fissi della pagina (HTML): si traducono una volta all'avvio */
  function trDom(rootEl) {
    if (LANG === 'it' || !rootEl) return;
    const w = document.createTreeWalker(rootEl, NodeFilter.SHOW_TEXT);
    const todo = [];
    for (let n = w.nextNode(); n; n = w.nextNode()) { const t = n.nodeValue.trim(); if (t && (has(DL, t) || has(EN, t))) todo.push([n, t]); }
    todo.forEach(([n, t]) => { n.nodeValue = n.nodeValue.replace(t, look(t)); });
    rootEl.querySelectorAll('[aria-label],[placeholder],[title]').forEach(e => ['aria-label', 'placeholder', 'title'].forEach(a => {
      const v = e.getAttribute(a); if (v && (has(DL, v) || has(EN, v))) e.setAttribute(a, look(v)); }));
  }
  /* livelli: i nomi 1–100 dal vocabolario, dal 101 «posto + tema» (The Path of Tomatoes; FMT.lvl della lingua); i suggerimenti a pezzi fra <br> */
  function enLevelName(n) {
    if (LANG === 'it' || !n) return n;
    const N = data('NAMES'), PL = data('PLACES'), TH = data('THEMES');
    if (N[n]) return N[n];
    for (const p in PL) if (n.startsWith(p + ' ')) { const t = n.slice(p.length + 1); if (TH[t]) return FMT.lvl(PL[p], TH[t]); }
    return n;
  }
  function enHint(h) {
    if (LANG === 'it' || !h) return h;
    const H = data('HINTS'), PC = data('PIECES'), PLU = data('PLUR');
    return h.split('<br>').map(seg => {
      if (H[seg]) return H[seg];
      let m = /^Nuovo pezzo: (?:la |il |lo |l')?<b>(.+)<\/b>!$/.exec(seg); if (m && PC[m[1]]) return fill(FMT.newPiece, [PC[m[1]]]);
      m = /^Per ottenerl[ao], unisci due (.+)\.$/.exec(seg); const pu = m && m[1][0].toUpperCase() + m[1].slice(1);
      if (m && PLU[pu]) return fill(FMT.toGet, [FMT.plurLower ? PLU[pu].toLowerCase() : PLU[pu]]);
      if (seg && looksIt(seg)) MISS.add(seg);
      return seg;
    }).join('<br>');
  }
  /* «31 dicembre» nella lingua del gioco (mon = nome del mese già tradotto) e separatore delle migliaia (1.000, 1,000, 1 000) */
  const dayMonth = (d, mon) => LANG === 'it' ? d + ' ' + mon : FMT.date(d, mon);
  root.LANG = LANG; root.T = T; root.tl = tl; root.trDom = trDom; root.V3_MISS = MISS; root.enLevelName = enLevelName; root.enHint = enHint;
  root.dayMonth = dayMonth; root.NUM_SEP = FMT.sep; root.LANGS = SUP;
  root.setLang = l => { try { localStorage.setItem('semeV3.lingua', l); } catch (e) { /* niente */ } };
})(typeof window !== 'undefined' ? window : globalThis);
