#!/usr/bin/env python3
"""Build the self-hosted (GitHub Pages) version of the Expense Dashboard.

Reads ../index.html (the Claude artifact version) and writes ../site/:
  index.html  markup + styles, strict Content-Security-Policy, lock screen
  app.js      the dashboard script, saving through the encrypted vault
  lock.js     vault, lock screen, auto-lock, backups (copied from hosted/lock.js)
  fonts/      Inter + Manrope (self-hosted, no Google Fonts requests)
  vendor/     pdf.js 3.11.174 (self-hosted, no CDN requests)
Usage: python3 hosted/build.py <path to unpacked npm packages>
"""
import pathlib, re, shutil, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / 'index.html'
OUT = ROOT / 'site'
VEND = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None

s = SRC.read_text()

def R(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        sys.exit(f'build: expected {count} match(es), found {n}: {old[:90]!r}')
    s = s.replace(old, new)

# ---------- Gmail sync needs Claude's connectors: leave it out ----------
s, _n = re.subn(r'<!--gm-->.*?<!--/gm-->\n?', '', s, flags=re.S)
if _n != 2:
    sys.exit(f'build: expected 2 Gmail blocks, found {_n}')

# ---------- head: no third-party requests, strict CSP ----------
s = re.sub(r'<link rel="preconnect"[^>]*>\n', '', s)
s = re.sub(r'<link href="https://fonts\.googleapis\.com[^>]*>\n', '', s)
CSP = ("default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
       "font-src 'self'; connect-src 'self'; worker-src 'self' blob:; form-action 'none'; base-uri 'none'; "
       "object-src 'none'; manifest-src 'self'")
FONTS = '\n'.join(
    f"@font-face{{font-family:{fam};font-style:normal;font-weight:{w};font-display:swap;src:url(fonts/{fam.lower()}-latin-{w}-normal.woff2) format('woff2')}}"
    for fam, ws in (('Inter', (400, 500, 600)), ('Manrope', (600, 700, 800))) for w in ws)
R('<meta name="viewport" content="width=device-width, initial-scale=1">',
  '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
  f'<meta http-equiv="Content-Security-Policy" content="{CSP}">\n'
  '<meta name="referrer" content="no-referrer">\n'
  '<meta name="robots" content="noindex, nofollow">\n'
  '<script src="lock.js"></script>')
R('<style>\n', '<style>\n' + FONTS + '\n')

# ---------- lock screen + security styles ----------
R('</style>\n</head>', '''body.locked .app,body.locked .fab,body.locked .skip{display:none!important}
.lock{min-height:100vh;display:grid;place-items:center;padding:24px 16px;background:linear-gradient(160deg,#eef1ff,#f6f7fa 55%)}
.lkc{width:min(440px,100%);background:#fff;border:1px solid var(--line);border-radius:20px;padding:28px;box-shadow:0 20px 50px rgba(17,19,24,.08);display:grid;gap:14px}
.lkc h1{font-size:26px;font-weight:800;margin:0}
.lkc p{margin:0;color:var(--mut);font-size:15px}
.pw{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px}
.lkmsg{min-height:1.4em;font-size:14px;margin:0;color:var(--ink)}
.lkmsg.err{color:var(--red)}
.lkmeter{height:6px;background:var(--soft);border-radius:3px;overflow:hidden}
.lkmeter i{display:block;height:100%;width:0;transition:width .2s}
.lkrow{display:flex;gap:10px;flex-wrap:wrap;align-items:center;justify-content:space-between;font-size:14px}
.linkbtn{background:none;border:0;color:var(--pri);font-weight:600;cursor:pointer;padding:8px 0;min-height:44px}
.lkbox{border:1px solid var(--redS);background:#fff7f7;border-radius:12px;padding:12px;display:grid;gap:8px;font-size:14px}
.shield{width:44px;height:44px;border-radius:12px;background:var(--tint);display:grid;place-items:center;color:var(--pri)}
.sbtns{display:flex;gap:6px;margin-top:10px}
.sbtns .btn{flex:1;min-height:38px;font-size:13px;padding:0 8px}
.secsec{border-top:1px solid var(--line);padding-top:14px;display:grid;gap:10px}
</style>
</head>''')

SHIELD = '<div class="shield" aria-hidden="true"><svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="10" width="16" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/></svg></div>'
LOCK_HTML = f'''<div class="lock" id="lock" hidden>
 <div class="lkc">
  {SHIELD}
  <form id="lkUnlock" class="f" hidden>
   <h1>Expenses is locked</h1>
   <p>Enter your passphrase to decrypt your data. It never leaves this device.</p>
   <label for="lkPass">Passphrase</label>
   <div class="pw"><input type="password" id="lkPass" autocomplete="current-password" required><button class="btn" type="button" data-show-pass="lkPass" aria-pressed="false">Show</button></div>
   <button class="btn p" type="submit">Unlock</button>
   <div class="lkrow"><button class="linkbtn" type="button" id="lkForgot">Forgot passphrase?</button><button class="linkbtn" type="button" id="lkRestoreBtn">Restore a backup</button></div>
   <div class="lkbox" id="lkEraseBox" hidden>
    <b>Your data can't be recovered without the passphrase.</b>
    <span>That's what keeps it safe. You can erase everything stored in this browser and start again, or restore a backup if you know its passphrase.</span>
    <label for="lkEraseTxt">Type ERASE to delete all data in this browser</label>
    <div class="pw"><input id="lkEraseTxt" autocomplete="off"><button class="btn" type="button" id="lkEraseGo" style="color:var(--red)">Erase</button></div>
   </div>
  </form>
  <form id="lkSetup" class="f" hidden>
   <h1>Protect your dashboard</h1>
   <p>Choose a passphrase. Everything you enter is encrypted with it in this browser and nothing is sent anywhere. There's no reset: if you forget it, the data can't be recovered.</p>
   <label for="lkNew">New passphrase (at least 10 characters)</label>
   <div class="pw"><input type="password" id="lkNew" autocomplete="new-password" required><button class="btn" type="button" data-show-pass="lkNew" aria-pressed="false">Show</button></div>
   <div class="lkmeter" aria-hidden="true"><i id="lkBar"></i></div><span class="hint" id="lkStr" aria-live="polite"></span>
   <label for="lkConf">Type it again</label>
   <input type="password" id="lkConf" autocomplete="new-password" required>
   <button class="btn p" type="submit">Encrypt and continue</button>
   <div class="lkrow"><span class="hint">Moving from another browser?</span><button class="linkbtn" type="button" id="lkRestoreBtn2">Restore a backup</button></div>
  </form>
  <p class="lkmsg" id="lkMsg" role="alert"></p>
  <input type="file" id="lkRestore" accept=".json,application/json" hidden>
 </div>
</div>
'''
R('<a class="skip" href="#main" id="skip">', LOCK_HTML + '<a class="skip" href="#main" id="skip">')

SEC_DLG = '''<dialog id="secDlg" aria-labelledby="secTitle">
 <div class="dlg f">
  <div class="dlgh"><h2 id="secTitle">Security</h2><button class="close" type="button" data-close aria-label="Close">✕</button></div>
  <p class="hint" id="secInfo"></p>
  <label for="secMin">Lock automatically after</label>
  <select id="secMin"><option value="2">2 minutes without activity</option><option value="5">5 minutes</option><option value="10">10 minutes</option><option value="30">30 minutes</option><option value="60">1 hour</option></select>
  <div class="secsec">
   <h3>Backups</h3>
   <p class="hint">Your data lives only in this browser. Download an encrypted backup regularly; it opens only with your passphrase.</p>
   <div style="display:flex;gap:10px;flex-wrap:wrap"><button class="btn" type="button" id="secBackup">Download encrypted backup</button><button class="btn" type="button" id="secRestoreBtn">Restore a backup</button></div>
   <input type="file" id="secRestore" accept=".json,application/json" hidden>
  </div>
  <form class="secsec" id="secForm" autocomplete="off">
   <h3>Change passphrase</h3>
   <label for="secCur">Current passphrase<input type="password" id="secCur" autocomplete="current-password" required></label>
   <div class="row two"><label for="secNew">New passphrase<input type="password" id="secNew" autocomplete="new-password" required></label><label for="secConf">Type it again<input type="password" id="secConf" autocomplete="new-password" required></label></div>
   <div><button class="btn p" type="submit">Change passphrase</button></div>
  </form>
  <div class="secsec">
   <h3>Erase all data</h3>
   <label for="secErase">Type ERASE to delete everything in this browser</label>
   <div class="pw"><input id="secErase" autocomplete="off"><button class="btn" type="button" id="secEraseGo" style="color:var(--red)">Erase</button></div>
  </div>
  <p class="lkmsg" id="secMsg" role="status"></p>
 </div>
</dialog>
'''
R('<div class="toast" id="toast"', SEC_DLG + '<div class="toast" id="toast"')
R('<div class="sfoot"><span class="sync" id="sync">Sample data</span><p id="foot"></p></div>',
  '<div class="sfoot"><span class="sync" id="sync">Sample data</span><p id="foot"></p>'
  '<div class="sbtns"><button class="btn" type="button" data-lock>Lock</button><button class="btn" type="button" data-security>Security</button></div></div>')

# ---------- hosted copy: features that need Claude are removed ----------
R('<button class="btn" id="aiRead" type="button" hidden>Read with Claude</button>', '')
R('<button class="btn s" id="aiCat" hidden>Categorise "Other" with Claude</button>', '')
R('<button class="btn" type="button" id="bAsk" hidden>Ask Claude for a second opinion</button>', '')
R("goals:['Goals','Save towards the things that matter — track progress and get advice']",
  "goals:['Goals','Save towards the things that matter and track your progress']")

# ---------- script: split out, save through the vault ----------
m = re.search(r'<script>\n(.*?)\n</script>', s, re.S)
js = m.group(1)
s = s[:m.start()] + '<script src="app.js"></script>' + s[m.end():]

def J(old, new, count=1):
    global js
    n = js.count(old)
    if n != count:
        sys.exit(f'build(js): expected {count} match(es), found {n}: {old[:90]!r}')
    js = js.replace(old, new)

J("try{const L=JSON.parse(localStorage.getItem(LS)||'null');", "try{const L=window.__unlocked;")
J("else{try{localStorage.setItem(LS,JSON.stringify({S,M:sample?{}:M,G:gSample?[]:G}))}catch(e){}}}",
  "else{await window.__secure.save({S,M:sample?{}:M,G:gSample?[]:G})}}")
J("saveT=setTimeout(flush,700)", "saveT=setTimeout(flush,250)")
J("else setSync(mode==='db'?'Saved to your Claude account':'Saved in this browser only',mode!=='db')",
  "else setSync('Encrypted in this browser')")
J("const nm=Object.keys(M).filter(k=>M[k].length).length;$('#foot').textContent=sample?'Showing sample data until you add your own.':(mode==='db'?'Private to you. ':'')+`${nm} month${nm===1?'':'s'} stored.`}",
  "const nm=Object.keys(M).filter(k=>M[k].length).length;$('#foot').textContent=sample?'Showing sample data until you add your own.':`${nm} month${nm===1?'':'s'} stored, encrypted.`}")
J("const base='https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/';", "const base='vendor/';")
J("getDocument({data:new Uint8Array(await f.arrayBuffer()),isEvalSupported:false})",
  "getDocument({data:new Uint8Array(await f.arrayBuffer()),isEvalSupported:false,disableFontFace:true,useSystemFonts:false,stopAtErrors:false})")
J("else{try{await navigator.clipboard.writeText(data);toast(`Copied ${filename} contents to clipboard`)}catch(e){toast(\"Couldn't copy — your browser blocked it\")}}}",
  "else{const type=/\\.html$/.test(filename)?'text/html':/\\.json$/.test(filename)?'application/json':'text/csv';const u=URL.createObjectURL(new Blob([data],{type}));const a=document.createElement('a');a.href=u;a.download=filename;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),2000);toast(`Saved ${filename}`)}}")
J("<button class=\"btn s\" data-ga=\"ai\">${gAI[g.id]?'Refresh AI advice':'Get AI advice'}</button>", "")
J("<button class=\"btn\" type=\"button\" id=\"gPlan\" ${G.length?'':'hidden'}>Ask Claude to plan all goals</button>", "")
J("function updAiBtns(){$('#aiRead').hidden=!SAMPLE;$('#aiCat').hidden=!SAMPLE||!pv.some(x=>x.cat==='Other')}", "function updAiBtns(){}")
J("$('#bAsk').hidden=!SAMPLE;", "")
J("(SAMPLE?' Try \"Read with Claude\".':' Try a CSV export from your bank.')", "' Try a CSV export from your bank.'")
J("$('#aiRead').onclick=async()=>", "const _offAiRead=async()=>")
J("$('#aiCat').onclick=async()=>", "const _offAiCat=async()=>")
J("$('#bAsk').onclick=async()=>", "const _offAsk=async()=>")
J("\nboot();\n}", "\nwindow.__boot=boot;window.__appFlush=async()=>{clearTimeout(saveT);await flush()};\n}")
js = js.rstrip()

# ---------- write ----------
if OUT.exists():
    shutil.rmtree(OUT)
(OUT / 'fonts').mkdir(parents=True)
(OUT / 'vendor').mkdir()
(OUT / 'index.html').write_text(s)
(OUT / 'app.js').write_text('/* Expense Dashboard — self-hosted build. Generated by hosted/build.py; edit ../index.html instead. */\n' + js + '\n')
lock = (ROOT / 'hosted' / 'lock.js').read_text()
(OUT / 'lock.js').write_text(lock)
(OUT / '.nojekyll').write_text('')
if VEND:
    for fam, ws in (('inter', (400, 500, 600)), ('manrope', (600, 700, 800))):
        for w in ws:
            shutil.copy(VEND / f'fontsource-{fam}-5.1.0/package/files/{fam}-latin-{w}-normal.woff2', OUT / 'fonts')
        shutil.copy(VEND / f'fontsource-{fam}-5.1.0/package/LICENSE', OUT / 'fonts' / f'{fam.upper()}-LICENSE.txt')
    p = VEND / 'pdfjs-dist-3.11.174/package'
    shutil.copy(p / 'build/pdf.min.js', OUT / 'vendor')
    shutil.copy(p / 'build/pdf.worker.min.js', OUT / 'vendor')
    shutil.copy(p / 'LICENSE', OUT / 'vendor' / 'PDFJS-LICENSE.txt')
print('built', OUT)
