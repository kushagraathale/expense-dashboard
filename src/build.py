#!/usr/bin/env python3
"""Build the self-hosted (GitHub Pages) version of the Expense Dashboard.

Reads ../index.html (the Claude artifact version) and writes ../site/:
  index.html  markup + styles, strict Content-Security-Policy, lock screen
  app.js      the dashboard script, saving through the encrypted vault
  lock.js     vault, lock screen, auto-lock, backups (copied from hosted/lock.js)
  fonts/      Inter, used where the system font isn't SF Pro (self-hosted, no Google Fonts requests)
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
s, _n = re.subn(r'<link[^>]*https://fonts\.(?:googleapis|gstatic)\.com[^>]*>\n?', '', s)
if _n != 1 or 'fonts.g' in s:
    sys.exit(f'build: expected 1 Google Fonts stylesheet link, found {_n}')
CSP = ("default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
       "font-src 'self'; connect-src 'self'; worker-src 'self' blob:; form-action 'none'; base-uri 'none'; "
       "object-src 'none'; manifest-src 'self'")
INTER_W = (400, 500, 600, 700)
SUBSETS = {  # unicode ranges from @fontsource/inter 5.1.0; latin-ext carries the rupee sign
    'latin': 'U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+2074,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD',
    'latin-ext': 'U+0100-02AF,U+0304,U+0308,U+0329,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF',
}
FONTS = '\n'.join(
    f"@font-face{{font-family:Inter;font-style:normal;font-weight:{w};font-display:swap;src:url(fonts/inter-{sub}-{w}-normal.woff2) format('woff2');unicode-range:{rng}}}"
    for sub, rng in SUBSETS.items() for w in INTER_W)
R('<meta name="viewport" content="width=device-width, initial-scale=1">',
  '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
  f'<meta http-equiv="Content-Security-Policy" content="{CSP}">\n'
  '<meta name="referrer" content="no-referrer">\n'
  '<meta name="robots" content="noindex, nofollow">\n'
  '<script src="lock.js"></script>')
R('<style>\n', '<style>\n' + FONTS + '\n')

# ---------- lock screen + security styles ----------
R('</style>\n</head>', '''body.locked .app,body.locked .fab,body.locked .skip{display:none!important}
.lock{min-height:100vh;display:grid;place-items:center;padding:24px 16px;background:var(--bg)}
.lkc{width:min(420px,100%);background:var(--card);border-radius:24px;padding:28px 24px;display:grid;gap:14px;box-shadow:0 8px 40px rgba(0,0,0,.08)}
.lkc h1{font-size:28px;line-height:34px;font-weight:700;letter-spacing:-.02em;margin:0}
.lkc p{margin:0;color:var(--label2);font-size:15px;line-height:20px}
.pw{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px}
.lkmsg{min-height:1.4em;font-size:14px;margin:0;color:var(--ink)}
.lkmsg.err{color:var(--red)}
.lkmeter{height:6px;background:var(--soft);border-radius:3px;overflow:hidden}
.lkmeter i{display:block;height:100%;width:0;transition:width .2s}
.lkrow{display:flex;gap:10px;flex-wrap:wrap;align-items:center;justify-content:space-between;font-size:14px}
.linkbtn{background:none;border:0;color:var(--link);font:inherit;font-size:15px;font-weight:400;cursor:pointer;padding:8px 10px;min-height:40px;border-radius:999px}
.linkbtn:hover{background:var(--fill)}
.lkbox{background:var(--redS);color:var(--label);border-radius:14px;padding:16px;display:grid;gap:8px;font-size:15px}
.shield{width:52px;height:52px;border-radius:12px;background:linear-gradient(180deg,#4f97ff,#1e6ef4);display:grid;place-items:center;color:#fff}
.shield .ic{width:28px;height:28px}
.sbtns{display:flex;gap:6px;margin-top:10px}
.sbtns .btn{flex:1;min-height:38px;font-size:13px;padding:0 8px}
.secsec{border-top:1px solid var(--line);padding-top:14px;display:grid;gap:10px}
</style>
</head>''')

SHIELD = '<div class="shield" aria-hidden="true"><svg class="ic" aria-hidden="true"><use href="#i-lock"/></svg></div>'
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
R('<div class="sfoot"><span class="sync" id="sync">Loading…</span><p id="foot"></p></div>',
  '<div class="sfoot"><span class="sync" id="sync">Loading…</span><p id="foot"></p>'
  '<div class="sbtns"><button class="btn" type="button" data-lock>Lock</button><button class="btn" type="button" data-security>Security</button></div></div>')

# ---------- hosted copy: features that need Claude are removed ----------
R('<button class="btn" id="aiRead" type="button" hidden>Read with Claude</button>', '')
R('<button class="btn s" id="aiCat" hidden>Categorise "Other" with Claude</button>', '')
R('<button class="btn" type="button" id="bAsk" hidden>Ask Claude for a second opinion</button>', '')
R('<button class="btn" type="button" id="ivAsk" hidden>Ask Claude to check this plan</button>', '')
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
J("$('#ivAsk').onclick=async()=>", "const _offIvAsk=async()=>")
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
    for sub in SUBSETS:
        for w in INTER_W:
            shutil.copy(VEND / f'fontsource-inter-5.1.0/package/files/inter-{sub}-{w}-normal.woff2', OUT / 'fonts')
    shutil.copy(VEND / 'fontsource-inter-5.1.0/package/LICENSE', OUT / 'fonts' / 'INTER-LICENSE.txt')
    # icons are Material Symbols (Apache 2.0), inlined as SVG in index.html
    shutil.copy(VEND / 'material-symbols/LICENSE', OUT / 'vendor' / 'MATERIAL-SYMBOLS-LICENSE.txt')
    p = VEND / 'pdfjs-dist-3.11.174/package'
    shutil.copy(p / 'build/pdf.min.js', OUT / 'vendor')
    shutil.copy(p / 'build/pdf.worker.min.js', OUT / 'vendor')
    shutil.copy(p / 'LICENSE', OUT / 'vendor' / 'PDFJS-LICENSE.txt')
print('built', OUT)
