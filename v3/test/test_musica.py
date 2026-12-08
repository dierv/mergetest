"""Prove delle musiche di fondo (v3/musica.js) e dei due interruttori Suoni / Musiche (6/12/2026).
Audio vero (senza ?fast): menu nella Home, «gioco» nei livelli, «difficile» nei livelli difficili, un solo brano decodificato,
ripresa dal punto lasciato, interruttori separati e salvati, pausa uscendo dall'app, salvataggi col vecchio interruttore unico.
Uso: python3 v3/test/test_musica.py"""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=ROOT)); threading.Thread(target=srv.serve_forever,daemon=True).start()
BASE=f'http://127.0.0.1:{srv.server_port}/v3/'
N=BAD=0
def ok(c,m):
    global N,BAD; N+=1
    if not c: BAD+=1; print('NO  ',m)
with sync_playwright() as p:
    br=p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    ctx=br.new_context(locale='it-IT', viewport={'width':400,'height':860})
    pg=ctx.new_page(); errs=[]
    pg.on('pageerror',lambda e: errs.append(str(e)))
    pg.goto(BASE+'index.html'); pg.wait_for_timeout(1500)
    pg.mouse.click(200,300); 
    pg.wait_for_function("__v3.mus().playing === 'menu'", timeout=15000)
    st=pg.evaluate('__v3.mus()'); ok(st['want']=='menu' and st['ctx']=='running', f'Home: suona il menu {st}')
    pg.evaluate("__v3.start(0)"); pg.wait_for_function("__v3.mus().playing === 'gioco'", timeout=15000)
    ok(True,'livello normale: musica «gioco»')
    hard=pg.evaluate("window.V3_LEVELS.findIndex(l => l.hard)")
    pg.evaluate("__v3.home()"); pg.wait_for_function("__v3.mus().playing === 'menu'", timeout=15000); ok(True,'tornando alla Home: di nuovo il menu')
    pg.evaluate(f"__v3.P().lives = 5; __v3.start({hard})"); pg.wait_for_function("__v3.mus().playing === 'difficile'", timeout=15000)
    ok(True,f'livello difficile ({hard+1}): musica «difficile»')
    ok(pg.evaluate("__v3.mus().decoded") == 'difficile', 'decodificato solo il brano che suona')
    pg.evaluate("__v3.home()"); pg.wait_for_function("__v3.mus().playing === 'menu'", timeout=15000)
    pos=pg.evaluate("__v3.mus().pos"); ok(pos is not None and pos>0, f'il menu riprende da dove era ({pos:.1f}s)')
    # switches
    pg.evaluate("(() => { document.getElementById('gear').click(); document.querySelector('[data-st=\"snd\"]').click(); })()"); pg.wait_for_timeout(300)
    ok(pg.locator('#sndBtn').get_attribute('aria-checked')=='true' and pg.locator('#musBtn').get_attribute('aria-checked')=='true','due interruttori accesi')
    pg.locator('#musBtn').click(); pg.wait_for_timeout(1200)
    st=pg.evaluate('__v3.mus()'); P=pg.evaluate('__v3.P()')
    ok(st['playing'] is None and P['muteMus'] is True and P['mute'] is False, f'spengo le musiche: silenzio, suoni ancora accesi {st}')
    ok(pg.locator('#musBtn').get_attribute('aria-checked')=='false','interruttore musiche spento')
    pg.locator('#sndBtn').click(); pg.wait_for_timeout(200)
    ok(pg.evaluate('__v3.P().mute') is True and pg.evaluate('__v3.P().muteMus') is True,'spengo anche i suoni')
    pg.locator('#sndBtn').click(); pg.wait_for_timeout(200)
    ok(pg.evaluate('__v3.P().mute') is False and pg.evaluate('__v3.P().muteMus') is True,'riaccendo i suoni: le musiche restano spente')
    pg.reload(); pg.wait_for_timeout(1500); pg.mouse.click(200,300); pg.wait_for_timeout(1500)
    ok(pg.evaluate('__v3.mus().playing') is None and pg.evaluate('__v3.P().muteMus') is True,'dopo la ricarica le musiche restano spente')
    pg.evaluate("(() => { document.getElementById('gear').click(); document.querySelector('[data-st=\"snd\"]').click(); })()"); pg.wait_for_timeout(300)
    pg.locator('#musBtn').click(); pg.wait_for_function("__v3.mus().playing === 'menu'", timeout=15000); ok(True,'riaccendo le musiche: torna il menu')
    # hidden page
    pg.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>true}); document.dispatchEvent(new Event('visibilitychange'))"); pg.wait_for_timeout(300)
    ok(pg.evaluate('__v3.mus().playing') is None,'uscendo dall\'app la musica si ferma')
    pg.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>false}); document.dispatchEvent(new Event('visibilitychange'))")
    pg.wait_for_function("__v3.mus().playing === 'menu'", timeout=15000); ok(True,'tornando riparte')
    # old save with single switch off
    pg.evaluate("(() => { const o = JSON.parse(localStorage.getItem('semeV3.gioco')); o.mute = true; delete o.muteMus; localStorage.setItem('semeV3.gioco', JSON.stringify(o)); })()")
    pg.reload(); pg.wait_for_timeout(1500)
    ok(pg.evaluate('__v3.P().muteMus') is True and pg.evaluate('__v3.P().mute') is True,'salvataggio di prima con «Suoni e musica» spento: restano spenti entrambi')
    # 8/12: nell'app per iPhone i file audio arrivano con status 0 (ok = false) dal gestore dei file di Capacitor: la musica deve partire lo stesso
    c2=br.new_context(locale='it-IT', viewport={'width':400,'height':860})
    c2.add_init_script("""(() => { const f = window.fetch.bind(window);
      window.fetch = (u, o) => String(u).includes('musica/') ? f(u, o).then(r => r.arrayBuffer()).then(b => ({ ok: false, status: 0, arrayBuffer: async () => b })) : f(u, o); })()""")
    q=c2.new_page(); q.on('pageerror',lambda e: errs.append(str(e)))
    q.goto(BASE+'index.html'); q.wait_for_timeout(1500); q.mouse.click(200,300)
    try: q.wait_for_function("__v3.mus().playing === 'menu'", timeout=15000); good=True
    except Exception: good=False
    ok(good and not q.evaluate('__v3.mus().err'), f"app per iPhone (status 0): la musica parte {q.evaluate('__v3.mus()')}")
    # 8/12, l'utente: "musica e suono funzionano solo se apro l'app, appena non è in primo piano si ferma e non riparte". Come sull'iPhone:
    # uscendo dall'app l'audio si ferma e resume() non lo fa più ripartire; tornando, al primo tocco se ne fa uno nuovo e la musica riparte
    c3=br.new_context(locale='it-IT', viewport={'width':400,'height':860})
    c3.add_init_script("(() => { const C = window.AudioContext; window.__ctxs = []; window.AudioContext = class extends C { constructor(...a) { super(...a); window.__ctxs.push(this); } }; })()")
    r=c3.new_page(); r.on('pageerror',lambda e: errs.append(str(e)))
    r.goto(BASE+'index.html'); r.wait_for_timeout(1500); r.mouse.click(200,300)
    r.wait_for_function("__v3.mus().playing === 'menu'", timeout=15000)
    n0=r.evaluate('__ctxs.length')
    r.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>true}); document.dispatchEvent(new Event('visibilitychange'))"); r.wait_for_timeout(300)
    r.evaluate("(async () => { const c = __ctxs[__ctxs.length - 1]; await c.suspend(); c.resume = () => Promise.resolve(); })()"); r.wait_for_timeout(300)   # bloccato
    r.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>false}); document.dispatchEvent(new Event('visibilitychange'))"); r.wait_for_timeout(900)
    ok(r.evaluate('SUONI.ctxState()') == 'suspended', 'tornando all\'app l\'audio è ancora fermo (come sull\'iPhone)')
    r.mouse.click(200,300)
    try: r.wait_for_function("__v3.mus().playing === 'menu' && __v3.mus().ctx === 'running'", timeout=15000); good=True
    except Exception: good=False
    ok(good and r.evaluate('__ctxs.length') == n0 + 1 and r.evaluate('SUONI.ctxState()') == 'running' and r.evaluate('__ctxs[0].state') == 'closed',
       f"al primo tocco: audio nuovo, la musica riparte ({r.evaluate('__v3.mus()')}, audio {r.evaluate('__ctxs.map(c => c.state)')})")
    r.evaluate("SUONI.play('tasto', 'A')")
    ok(r.evaluate('SUONI.ctxState()') == 'running' and r.evaluate('__ctxs.length') == n0 + 1, 'i suoni vanno sull\'audio nuovo (nessun altro rifatto)')
    ok(not errs, f'nessun errore {errs}')
    print(f'tutte {N} le prove vanno' if not BAD else f'{BAD} prove su {N} NON vanno')
    br.close()
