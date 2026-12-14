"""
ui/styles.py — Design system + animation library, injected once per run.

Everything visual lives here: colour tokens, typography, Streamlit widget
overrides and the keyframes used by the components in ui/components.py.

Animations are pure CSS (st.markdown strips <script>), so they:
  * replay whenever Streamlit re-mounts an element (new content / tab switch)
  * respect `prefers-reduced-motion`
"""
import streamlit as st

_FONTS = (
    "https://fonts.googleapis.com/css2?"
    "family=Orbitron:wght@600;700;800;900"
    "&family=Chakra+Petch:wght@500;600;700"
    "&family=Inter:wght@400;500;600;700"
    "&family=JetBrains+Mono:wght@500;700&display=swap"
)

_CSS = r"""
/* ════════════════════════════════════════════════════════════════════
   TOKENS
   ════════════════════════════════════════════════════════════════════ */
:root {
  /* Sentinel · dark machine-room palette */
  --bg:          #070B10;
  --surface:     rgba(148,197,255,0.045);
  --surface-2:   rgba(148,197,255,0.08);
  --surface-3:   rgba(148,197,255,0.14);
  --line:        rgba(125,211,252,0.13);
  --line-2:      rgba(125,211,252,0.26);
  --panel:       linear-gradient(160deg, #111A25, #0B1219);

  /* Text */
  --text:        #E6EDF5;
  --muted:       #9FB0C3;
  --faint:       #6E8096;

  /* Secondary · plasma violet — closing shift, secondary series */
  --navy:        #A78BFA;
  --navy-2:      #7C5CE0;
  --navy-rgb:    167,139,250;

  /* Primary · sentinel cyan — accent + opening shift */
  --accent:      #22D3EE;
  --accent-2:    #67E8F9;   /* text / icons on dark */
  --accent-deep: #0891B2;
  --accent-rgb:  34,211,238;
  --on-accent:   #031318;

  /* Status colours (semantic only) */
  --teal:        #34D399;   /* success */
  --warn:        #FBBF24;   /* warnings / unfilled */
  --warn-rgb:    251,191,36;
  --rose:        #FB7185;   /* violations */

  --r-sm: 6px;  --r-md: 10px;  --r-lg: 14px;
  --ease: cubic-bezier(.22,.9,.24,1);
  --spring: cubic-bezier(.34,1.56,.64,1);
  --shadow: 0 14px 40px -18px rgba(0,0,0,.8);
  --font-display: 'Chakra Petch', 'Inter', sans-serif;
  --font-brand: 'Orbitron', 'Chakra Petch', sans-serif;
  --font-body: 'Inter', system-ui, sans-serif;
  --font-mono: 'JetBrains Mono', ui-monospace, monospace;
}

/* Animated numeric properties (count-up numbers) */
@property --n { syntax: '<integer>'; inherits: false; initial-value: 0; }
@property --i { syntax: '<integer>'; inherits: false; initial-value: 0; }
@property --d { syntax: '<integer>'; inherits: false; initial-value: 0; }

/* ════════════════════════════════════════════════════════════════════
   KEYFRAMES
   ════════════════════════════════════════════════════════════════════ */
@keyframes fadeUp   { from { opacity: 0; transform: translateY(14px); } to { opacity: 1; transform: none; } }
@keyframes fadeIn   { from { opacity: 0; } to { opacity: 1; } }
@keyframes popIn    { 0% { opacity: 0; transform: scale(.86); } 100% { opacity: 1; transform: none; } }
@keyframes slideIn  { from { opacity: 0; transform: translateX(-16px); } to { opacity: 1; transform: none; } }
@keyframes count    { from { --n: 0; } }
@keyframes ringFill { from { stroke-dashoffset: var(--circ); } }
@keyframes growX    { from { transform: scaleX(0); } to { transform: scaleX(1); } }
@keyframes eq       { 0%,100% { transform: scaleY(.25); } 50% { transform: scaleY(1); } }
@keyframes spin     { to { transform: rotate(360deg); } }
@keyframes drift    { 0% { transform: translate3d(0,0,0) scale(1); }
                      50% { transform: translate3d(4%,-3%,0) scale(1.08); }
                      100% { transform: translate3d(0,0,0) scale(1); } }
@keyframes shimmer  { from { background-position: -200% 0; } to { background-position: 200% 0; } }
@keyframes sheen    { 0% { transform: translateX(-120%) skewX(-20deg); } 60%,100% { transform: translateX(260%) skewX(-20deg); } }
@keyframes pulse    { 0%,100% { box-shadow: 0 0 0 0 rgba(var(--warn-rgb),.45); } 50% { box-shadow: 0 0 0 6px rgba(var(--warn-rgb),0); } }
@keyframes breathe  { 0%,100% { opacity: .55; } 50% { opacity: 1; } }
@keyframes float    { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-6px); } }
@keyframes scan     { from { transform: translateX(-100%); } to { transform: translateX(100%); } }
@keyframes blink    { 0%,92%,100% { transform: scaleY(1); } 95% { transform: scaleY(.1); } }
@keyframes sweep    { 0%,100% { left: 8%; } 50% { left: calc(92% - 22px); } }
@keyframes beacon   { 0%,100% { opacity: .35; box-shadow: 0 0 0 0 var(--rose); } 50% { opacity: 1; box-shadow: 0 0 10px 2px var(--rose); } }

/* ════════════════════════════════════════════════════════════════════
   BASE / CHROME
   ════════════════════════════════════════════════════════════════════ */
html, body, .stApp, .stMarkdown, p, label, input, textarea, button {
  font-family: var(--font-body) !important;
}
.stApp { background: var(--bg) !important; }
.stApp::before {                       /* slow-moving aurora backdrop */
  content: ''; position: fixed; inset: -20%; z-index: 0; pointer-events: none;
  background:
    radial-gradient(40% 35% at 18% 12%, rgba(var(--accent-rgb),.10), transparent 70%),
    radial-gradient(35% 30% at 85% 20%, rgba(var(--navy-rgb),.06), transparent 70%),
    radial-gradient(45% 40% at 60% 95%, rgba(var(--accent-rgb),.05), transparent 70%);
  animation: drift 26s ease-in-out infinite;
}
.stApp::after {                        /* CRT scanlines + circuit grid */
  content: ''; position: fixed; inset: 0; z-index: 0; pointer-events: none;
  background:
    repeating-linear-gradient(0deg, rgba(255,255,255,.018) 0 1px, transparent 1px 3px),
    linear-gradient(rgba(var(--accent-rgb),.035) 1px, transparent 1px) 0 0 / 48px 48px,
    linear-gradient(90deg, rgba(var(--accent-rgb),.035) 1px, transparent 1px) 0 0 / 48px 48px;
}
[data-testid="stAppViewContainer"] { background: transparent !important; z-index: 1; }   /* keep Streamlit's own positioning — overriding it stops the sidebar scrolling */
[data-testid="stMain"] { background: transparent !important; position: relative; z-index: 1; }
[data-testid="stHeader"] { background: transparent !important; }
.block-container { padding-top: 1.6rem !important; padding-bottom: 3rem !important; max-width: 1440px !important; }

[data-testid="stMain"] h1, [data-testid="stMain"] h2,
[data-testid="stMain"] h3, [data-testid="stMain"] h4 { color: var(--text) !important; font-family: var(--font-display) !important; }
[data-testid="stMain"] p { color: var(--muted); }
[data-testid="stCaptionContainer"] { color: var(--faint) !important; }

/* Material Symbols (bundled with Streamlit) */
.ms {
  font-family: 'Material Symbols Rounded' !important;
  font-variation-settings: 'FILL' 1, 'wght' 500, 'GRAD' 0, 'opsz' 24;
  font-weight: normal; font-style: normal; line-height: 1;
  display: inline-block; vertical-align: middle; user-select: none;
  font-size: 1.15em; letter-spacing: normal; text-transform: none; white-space: nowrap;
}

/* Scrollbars */
::-webkit-scrollbar { width: 10px; height: 10px; }
::-webkit-scrollbar-thumb { background: var(--surface-3); border-radius: 10px; border: 2px solid transparent; background-clip: padding-box; }
::-webkit-scrollbar-track { background: transparent; }

/* ════════════════════════════════════════════════════════════════════
   SIDEBAR
   ════════════════════════════════════════════════════════════════════ */
[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #0B121B, #06090D) !important;
  border-right: 1px solid var(--line) !important;
  backdrop-filter: blur(14px);
}
[data-testid="stSidebar"] label, [data-testid="stSidebar"] p,
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] * { color: var(--muted) !important; font-size: .82rem !important; }
[data-testid="stSidebar"] hr { border-color: var(--line) !important; margin: .9rem 0 !important; }

.brand { display: flex; align-items: center; gap: 12px; padding: .4rem .2rem 1rem; animation: fadeIn .6s var(--ease) both; }
.brand-logo { position: relative; width: 48px; height: 52px; flex-shrink: 0; }
.bot-antenna { position: absolute; left: 50%; top: 2px; width: 2px; height: 10px; margin-left: -1px; background: var(--line-2); }
.bot-antenna::after { content: ''; position: absolute; left: -3px; top: -4px; width: 8px; height: 8px; border-radius: 50%; background: var(--rose); animation: beacon 1.6s ease-in-out infinite; }
.bot-head {
  position: absolute; left: 4px; right: 4px; bottom: 0; height: 40px; border-radius: 10px;
  background: linear-gradient(160deg, #1A2633, #0B1219); border: 1px solid var(--line-2);
  box-shadow: 0 0 18px -4px rgba(var(--accent-rgb),.55), inset 0 1px 0 rgba(255,255,255,.06);
  display: flex; align-items: center; justify-content: center; gap: 9px;
}
.bot-head::before, .bot-head::after {               /* ear bolts */
  content: ''; position: absolute; top: 14px; width: 4px; height: 12px; border-radius: 2px; background: var(--line-2);
}
.bot-head::before { left: -5px; } .bot-head::after { right: -5px; }
.bot-eye {
  width: 9px; height: 9px; border-radius: 2px; background: var(--accent);
  box-shadow: 0 0 8px var(--accent), 0 0 16px rgba(var(--accent-rgb),.6); animation: blink 4.5s infinite;
}
.brand-name { font-family: var(--font-brand); font-weight: 800; font-size: 1.02rem; color: var(--text); letter-spacing: 1.5px; text-transform: uppercase; line-height: 1.15; }
.brand-name span { color: var(--accent); text-shadow: 0 0 12px rgba(var(--accent-rgb),.6); }
.brand-tag  { font-family: var(--font-mono); font-size: .66rem; color: var(--faint); margin-top: 3px; letter-spacing: .5px; }

.side-label {
  display: flex; align-items: center; gap: 8px; margin: .2rem 0 .5rem;
  font-family: var(--font-display); font-weight: 700; font-size: .78rem;
  text-transform: uppercase; letter-spacing: 1.4px; color: var(--faint);
}
.side-label .ms { font-size: 1rem; color: var(--accent-2); }

.side-result { border: 1px solid var(--line); border-radius: var(--r-md); background: var(--surface); padding: .8rem; animation: fadeUp .5s var(--ease) both; }
.side-row { display: flex; justify-content: space-between; align-items: center; padding: .32rem 0; font-size: .8rem; }
.side-row + .side-row { border-top: 1px dashed var(--line); }
.side-row span:first-child { color: var(--faint); }
.side-row span:last-child { color: var(--text); font-family: var(--font-mono); font-weight: 700; font-size: .78rem; }

/* ════════════════════════════════════════════════════════════════════
   WIDGETS
   ════════════════════════════════════════════════════════════════════ */
[data-baseweb="select"] > div, [data-testid="stDateInput"] > div > div,
[data-baseweb="input"], [data-baseweb="textarea"] {
  background: var(--surface) !important; border-color: var(--line) !important;
  border-radius: var(--r-sm) !important; transition: border-color .2s, box-shadow .2s;
}
[data-baseweb="select"] > div:hover, [data-baseweb="input"]:hover { border-color: var(--line-2) !important; }
[data-baseweb="select"] > div:focus-within, [data-baseweb="input"]:focus-within {
  border-color: rgba(var(--accent-rgb),.6) !important; box-shadow: 0 0 0 3px rgba(var(--accent-rgb),.12) !important;
}
[data-baseweb="popover"] [role="listbox"], [data-baseweb="menu"] { background: #0E1620 !important; border: 1px solid var(--line-2) !important; border-radius: var(--r-sm) !important; }
[data-baseweb="tag"] { background: rgba(var(--accent-rgb),.14) !important; color: var(--accent-2) !important; border-radius: 8px !important; }
[data-baseweb="tag"] * { color: var(--accent-2) !important; }

/* Segmented control */
[data-testid="stButtonGroup"] button {
  border-color: var(--line) !important; background: var(--surface) !important; color: var(--muted) !important;
  transition: all .25s var(--ease) !important; font-weight: 600 !important;
}
[data-testid="stButtonGroup"] button:hover { color: var(--text) !important; background: var(--surface-2) !important; }
[data-testid="stButtonGroup"] button[kind*="Active"], [data-testid="stButtonGroup"] button[aria-checked="true"] {
  background: linear-gradient(135deg, rgba(var(--accent-rgb),.22), rgba(var(--accent-rgb),.16)) !important;
  border-color: rgba(var(--accent-rgb),.5) !important; color: var(--accent-2) !important;
}

/* Buttons */
[data-testid="stBaseButton-primary"], button[kind="primary"], button[kind="primaryFormSubmit"] {
  position: relative; overflow: hidden;
  background: linear-gradient(135deg, var(--accent-deep) 0%, var(--accent) 100%) !important;
  color: var(--on-accent) !important; border: none !important; border-radius: 8px !important;
  font-weight: 700 !important;
  box-shadow: 0 8px 24px -8px rgba(var(--accent-rgb),.7) !important;
  transition: transform .25s var(--spring), box-shadow .25s var(--ease), filter .2s !important;
}
[data-testid="stBaseButton-primary"] *, button[kind="primary"] *, button[kind="primaryFormSubmit"] * { color: var(--on-accent) !important; }
/* Label text only — icons are ligature fonts and must keep their own family + lowercase name */
[data-testid="stBaseButton-primary"] p, button[kind="primary"] p, button[kind="primaryFormSubmit"] p {
  font-family: var(--font-display) !important; text-transform: uppercase; letter-spacing: 1px;
}
[data-testid="stIconMaterial"] { font-family: 'Material Symbols Rounded' !important; text-transform: none !important; letter-spacing: normal !important; }
[data-testid="stBaseButton-primary"]:disabled, button[kind="primary"]:disabled {
  background: var(--surface-2) !important; box-shadow: none !important; filter: none !important;
  transform: none !important; cursor: not-allowed;
}
[data-testid="stBaseButton-primary"]:disabled *, button[kind="primary"]:disabled * { color: var(--faint) !important; }
[data-testid="stBaseButton-primary"]:disabled::after, button[kind="primary"]:disabled::after { display: none; }
[data-testid="stBaseButton-primary"]::after, button[kind="primary"]::after {
  content: ''; position: absolute; top: 0; bottom: 0; left: 0; width: 35%;
  background: linear-gradient(90deg, transparent, rgba(255,255,255,.45), transparent);
  animation: sheen 3.6s ease-in-out infinite; pointer-events: none;
}
[data-testid="stBaseButton-primary"]:hover, button[kind="primary"]:hover, button[kind="primaryFormSubmit"]:hover {
  transform: translateY(-2px) scale(1.01); filter: brightness(1.06);
  box-shadow: 0 14px 30px -10px rgba(var(--accent-rgb),.85) !important;
}
[data-testid="stBaseButton-primary"]:active, button[kind="primary"]:active { transform: translateY(0) scale(.98); }

[data-testid="stBaseButton-secondary"], button[kind="secondary"],
[data-testid="stDownloadButton"] button {
  background: var(--surface) !important; border: 1px solid var(--line-2) !important; color: var(--text) !important;
  border-radius: 8px !important; transition: all .25s var(--ease) !important;
}
[data-testid="stBaseButton-secondary"]:hover, button[kind="secondary"]:hover, [data-testid="stDownloadButton"] button:hover {
  border-color: rgba(var(--accent-rgb),.55) !important; color: var(--accent-2) !important; transform: translateY(-1px);
}

/* Toggles */
[data-testid="stToggle"] label > div:first-child { transition: background .3s var(--ease) !important; }

/* Expanders */
[data-testid="stExpander"] details {
  border: 1px solid var(--line) !important; border-radius: var(--r-md) !important;
  background: var(--surface) !important; transition: border-color .25s;
}
[data-testid="stExpander"] details:hover { border-color: var(--line-2) !important; }
[data-testid="stExpander"] summary { color: var(--text) !important; font-weight: 600; }
[data-testid="stExpanderDetails"] { animation: fadeUp .35s var(--ease) both; }

/* Alerts */
[data-testid="stAlert"] { border-radius: var(--r-md) !important; animation: fadeUp .4s var(--ease) both; }

/* Data frames */
[data-testid="stDataFrame"] { border-radius: var(--r-md) !important; overflow: hidden; border: 1px solid var(--line); }

/* Tabs — pill rail with a gliding highlight */
/* (covers both the react-aria tabs of Streamlit ≥1.67 and older baseweb tabs) */
.stTabs [role="tablist"] {
  display: inline-flex !important; gap: 4px; padding: 5px !important; border-radius: 14px;
  width: fit-content; max-width: 100%; overflow-x: auto;
  background: var(--surface) !important; border: 1px solid var(--line) !important; box-shadow: none !important;
}
.stTabs [role="tablist"]::before, .stTabs [role="tablist"]::after { display: none !important; }
.stTabs [role="tab"] {
  position: relative; height: 40px; padding: 0 18px !important; border-radius: 10px; border: none !important;
  display: inline-flex; align-items: center; background: transparent !important; margin: 0 !important;
  color: var(--muted) !important; transition: color .25s, background .3s var(--ease);
}
.stTabs [role="tab"] p { font-weight: 600 !important; font-size: .88rem !important; color: inherit !important; margin: 0 !important; }
.stTabs [role="tab"]:hover { color: var(--text) !important; background: var(--surface-2) !important; }
.stTabs [role="tab"][aria-selected="true"] {
  color: var(--text) !important; background: linear-gradient(135deg, rgba(var(--accent-rgb),.18), rgba(var(--accent-rgb),.08)) !important;
  box-shadow: inset 0 0 0 1px rgba(var(--accent-rgb),.35);
}
.stTabs [role="tab"][aria-selected="true"] [role="img"] { color: var(--accent-2) !important; }
.stTabs .react-aria-SelectionIndicator, .stTabs [data-baseweb="tab-highlight"] {
  position: absolute; left: 22%; right: 22%; bottom: 4px !important; height: 2px !important; width: auto !important;
  border-radius: 2px; background: linear-gradient(90deg, var(--accent), var(--accent-2)) !important;
  transition: left .35s var(--ease), right .35s var(--ease) !important;
}
.stTabs [data-baseweb="tab-border"] { display: none; }
.stTabs [data-testid="stTabPanel"], .stTabs [data-baseweb="tab-panel"] { padding-top: 1.4rem; animation: fadeUp .45s var(--ease) both; }

/* ════════════════════════════════════════════════════════════════════
   HERO
   ════════════════════════════════════════════════════════════════════ */
.hero {
  position: relative; overflow: hidden; isolation: isolate;
  border-radius: var(--r-lg); padding: 2rem 2.2rem; margin-bottom: 1.4rem;
  border: 1px solid var(--line-2); background: linear-gradient(135deg, #0F1B27 0%, #070C12 100%);
  box-shadow: var(--shadow); animation: fadeUp .6s var(--ease) both;
}
.hero-blob { position: absolute; border-radius: 50%; filter: blur(48px); opacity: .55; z-index: -1; animation: drift 14s ease-in-out infinite; }
.hero-blob.b1 { width: 340px; height: 340px; background: rgba(var(--accent-rgb),.38); top: -170px; left: -60px; }
.hero-blob.b2 { width: 300px; height: 300px; background: rgba(var(--navy-rgb),.14); bottom: -170px; right: 18%; animation-delay: -5s; }
.hero-blob.b3 { width: 200px; height: 200px; background: rgba(var(--accent-rgb),.24); top: -60px; right: -40px; animation-delay: -9s; }
.hero-grid {
  position: absolute; inset: 0; z-index: -1; opacity: .5;
  background-image: linear-gradient(var(--line) 1px, transparent 1px), linear-gradient(90deg, var(--line) 1px, transparent 1px);
  background-size: 34px 34px;
  mask-image: radial-gradient(ellipse 70% 90% at 70% 50%, #000 10%, transparent 75%);
  -webkit-mask-image: radial-gradient(ellipse 70% 90% at 70% 50%, #000 10%, transparent 75%);
}
.hero-row { display: flex; align-items: center; justify-content: space-between; gap: 2rem; }
.hero-row > div:first-child { flex: 1 1 auto; min-width: 0; }
@media (max-width: 1150px) { .hero-viz { display: none !important; } }
@media (max-width: 640px) { .hero { padding: 1.4rem 1.2rem; } }
.hero-kicker {
  display: inline-flex; align-items: center; gap: 8px; padding: 5px 12px 5px 8px; border-radius: 99px;
  background: rgba(255,255,255,.05); border: 1px solid var(--line); color: var(--muted);
  font-family: var(--font-mono); font-size: .7rem; font-weight: 600; letter-spacing: .5px;
  animation: fadeUp .6s .1s var(--ease) both;
}
.live-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--teal); box-shadow: 0 0 10px var(--teal); animation: breathe 1.8s ease-in-out infinite; }
.hero h1 {
  font-family: var(--font-display) !important; font-weight: 700 !important; letter-spacing: -.3px; text-transform: uppercase;
  font-size: clamp(1.7rem, 3.2vw, 2.6rem) !important; line-height: 1.08 !important;
  margin: .8rem 0 .5rem !important; padding: 0 !important; animation: fadeUp .6s .18s var(--ease) both;
}
.grad-text {
  background: linear-gradient(90deg, var(--accent), #E0FBFF, var(--navy), var(--accent));
  background-size: 300% 100%; -webkit-background-clip: text; background-clip: text; color: transparent;
  animation: shimmer 9s linear infinite;
}
.hero-sub { color: var(--muted); font-size: .95rem; max-width: 620px; margin: 0; animation: fadeUp .6s .26s var(--ease) both; }
.hero-chips { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 1.1rem; }
.chip {
  display: inline-flex; align-items: center; gap: 6px; padding: 6px 12px; border-radius: 8px;
  background: rgba(255,255,255,.045); border: 1px solid var(--line); color: var(--text);
  font-size: .78rem; font-weight: 600; animation: popIn .45s var(--spring) both;
  animation-delay: calc(.32s + var(--k, 0) * 60ms);
}
.chip .ms { font-size: 1rem; color: var(--c, var(--accent-2)); }
.chip.on  { border-color: rgba(52,211,153,.35); }
.chip.off { color: var(--faint); }
.chip.off .ms { color: var(--faint); }

.hero-viz { position: relative; width: 170px; height: 150px; flex-shrink: 0; margin-right: .5rem; animation: fadeIn .8s .3s both, float 4s 1s ease-in-out infinite; }
.hv-antenna { position: absolute; left: 50%; top: 6px; width: 3px; height: 18px; margin-left: -1.5px; background: var(--line-2); }
.hv-antenna::after { content: ''; position: absolute; left: -4.5px; top: -6px; width: 12px; height: 12px; border-radius: 50%; background: var(--rose); animation: beacon 1.6s ease-in-out infinite; }
.hv-head {
  position: absolute; left: 14px; right: 14px; top: 24px; height: 96px; border-radius: 22px;
  background: linear-gradient(160deg, #1B2836, #0A1118); border: 1px solid var(--line-2);
  box-shadow: 0 0 40px -10px rgba(var(--accent-rgb),.6), inset 0 1px 0 rgba(255,255,255,.07);
}
.hv-head::before, .hv-head::after { content: ''; position: absolute; top: 30px; width: 8px; height: 34px; border-radius: 4px; background: #1B2836; border: 1px solid var(--line-2); }
.hv-head::before { left: -10px; } .hv-head::after { right: -10px; }
.hv-visor {
  position: absolute; left: 16px; right: 16px; top: 22px; height: 30px; border-radius: 15px; overflow: hidden;
  background: #02070A; border: 1px solid rgba(var(--accent-rgb),.35);
}
.hv-eye {
  position: absolute; top: 7px; width: 22px; height: 14px; border-radius: 7px; background: var(--accent);
  box-shadow: 0 0 12px var(--accent), 0 0 28px rgba(var(--accent-rgb),.8); animation: sweep 3.2s ease-in-out infinite;
}
.hv-grille { position: absolute; left: 36px; right: 36px; bottom: 16px; height: 14px; display: flex; gap: 5px; }
.hv-grille i { flex: 1; border-radius: 2px; background: rgba(var(--accent-rgb),.35); transform-origin: bottom; animation: eq 1s ease-in-out infinite; }
.hv-grille i:nth-child(2) { animation-delay: -.3s; } .hv-grille i:nth-child(3) { animation-delay: -.6s; }
.hv-grille i:nth-child(4) { animation-delay: -.15s; } .hv-grille i:nth-child(5) { animation-delay: -.45s; }
.hv-neck { position: absolute; left: 66px; right: 66px; top: 120px; height: 10px; background: repeating-linear-gradient(90deg, var(--line-2) 0 3px, transparent 3px 6px); }
.hv-base { position: absolute; left: 38px; right: 38px; top: 130px; height: 18px; border-radius: 9px 9px 4px 4px; background: linear-gradient(180deg, #1B2836, #0A1118); border: 1px solid var(--line-2); }

/* ════════════════════════════════════════════════════════════════════
   SECTION HEADERS / PANELS
   ════════════════════════════════════════════════════════════════════ */
.sec { display: flex; align-items: flex-end; justify-content: space-between; gap: 1rem; margin: 2rem 0 .9rem; animation: slideIn .5s var(--ease) both; }
.sec-title { display: flex; align-items: center; gap: 10px; }
.sec-icon {
  width: 34px; height: 34px; border-radius: 10px; display: grid; place-items: center;
  background: linear-gradient(135deg, rgba(var(--accent-rgb),.18), rgba(var(--navy-rgb),.12)); border: 1px solid var(--line);
}
.sec-icon .ms { color: var(--accent-2); font-size: 1.15rem; }
.sec h3 { margin: 0 !important; padding: 0 !important; font-size: 1.05rem !important; font-weight: 700 !important; letter-spacing: 1.2px; text-transform: uppercase; }
.sec-hint { color: var(--faint); font-size: .8rem; }

.panel { background: var(--surface); border: 1px solid var(--line); border-radius: var(--r-lg); padding: 1.2rem; }

/* ════════════════════════════════════════════════════════════════════
   STATUS BANNER
   ════════════════════════════════════════════════════════════════════ */
.status {
  --c: var(--teal);
  position: relative; overflow: hidden; display: flex; align-items: center; gap: 14px;
  padding: 1rem 1.2rem; border-radius: var(--r-md); margin-bottom: 1rem;
  border: 1px solid color-mix(in srgb, var(--c) 35%, transparent);
  background: linear-gradient(90deg, color-mix(in srgb, var(--c) 14%, transparent), transparent 70%);
  animation: fadeUp .5s var(--ease) both;
}
.status::after {
  content: ''; position: absolute; inset: 0; pointer-events: none;
  background: linear-gradient(90deg, transparent, color-mix(in srgb, var(--c) 18%, transparent), transparent);
  animation: scan 2.4s .3s var(--ease) 1 both;
}
.status.warn { --c: var(--warn); }
.status.bad  { --c: var(--rose); }
.status-icon {
  width: 40px; height: 40px; border-radius: 12px; display: grid; place-items: center; flex-shrink: 0;
  background: color-mix(in srgb, var(--c) 20%, transparent); animation: popIn .5s .15s var(--spring) both;
}
.status-icon .ms { color: var(--c); font-size: 1.4rem; }
.status b { color: var(--text); font-family: var(--font-display); font-size: 1rem; display: block; }
.status small { color: var(--muted); font-size: .82rem; }

/* ════════════════════════════════════════════════════════════════════
   METRICS: rings + stat tiles
   ════════════════════════════════════════════════════════════════════ */
.metrics { display: grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap: 14px; }
.metrics .ring-card { grid-column: span 2; }
/* Roster tab: 3 rings over 4 stat tiles on a 12-column grid */
.metrics.m3 { grid-template-columns: repeat(12, minmax(0,1fr)); }
.metrics.m3 > .card { grid-column: span 3; }
.metrics.m3 > .ring-card { grid-column: span 4; }
@media (max-width: 1300px) { .metrics.m3 > .ring-card { flex-direction: column; text-align: center; } }
@media (max-width: 1100px) { .metrics { grid-template-columns: repeat(2, minmax(0,1fr)); } }
@media (max-width: 1100px) { .metrics.m3 { grid-template-columns: repeat(2, minmax(0,1fr)); }
                             .metrics.m3 > .card, .metrics.m3 > .ring-card { grid-column: span 1; } }
@media (max-width: 640px)  { .metrics, .metrics.m3 { grid-template-columns: 1fr; } .metrics .ring-card { grid-column: auto; } }

.card {
  position: relative; overflow: hidden; border-radius: var(--r-lg); border: 1px solid var(--line);
  background: var(--panel); box-shadow: inset 0 1px 0 rgba(255,255,255,.04);
  transition: transform .35s var(--spring), border-color .3s, box-shadow .35s;
  animation: fadeUp .6s var(--ease) both; animation-delay: calc(var(--k, 0) * 80ms);
}
.card:hover { transform: translateY(-4px); border-color: var(--line-2); box-shadow: 0 18px 40px -18px color-mix(in srgb, var(--c, var(--accent-2)) 55%, transparent); }
.card::before {
  content: ''; position: absolute; width: 180px; height: 180px; border-radius: 50%; right: -60px; top: -80px;
  background: radial-gradient(circle, color-mix(in srgb, var(--c, var(--accent-2)) 22%, transparent), transparent 70%);
  pointer-events: none; transition: transform .5s var(--ease);
}
.card:hover::before { transform: scale(1.25); }

.ring-card { display: flex; align-items: center; gap: 1.1rem; padding: 1.2rem 1.3rem; }
.ring { position: relative; width: 124px; height: 124px; flex-shrink: 0; }
.ring svg { width: 100%; height: 100%; transform: rotate(-90deg); overflow: visible; }
.ring .track { stroke: rgba(255,255,255,.07); }
.ring .bar { stroke: var(--c); stroke-linecap: round; animation: ringFill 1.6s .2s var(--ease) both; filter: drop-shadow(0 0 6px color-mix(in srgb, var(--c) 60%, transparent)); }
.ring-val { position: absolute; inset: 0; display: grid; place-items: center; text-align: center; }
.ring-val .num { font-family: var(--font-display); font-weight: 800; font-size: 1.65rem; color: var(--text); line-height: 1; }
.ring-val .num small { font-size: .9rem; color: var(--muted); font-weight: 600; }
.ring-meta .lbl { font-size: .72rem; text-transform: uppercase; letter-spacing: 1.2px; color: var(--faint); font-weight: 700; }
.ring-meta .big { font-family: var(--font-display); font-weight: 700; color: var(--text); font-size: 1.05rem; margin: 4px 0 2px; }
.ring-meta .sub { color: var(--muted); font-size: .8rem; }

.stat { padding: 1rem 1.1rem; display: flex; align-items: center; gap: .9rem; }
.stat-icon {
  width: 44px; height: 44px; border-radius: 13px; display: grid; place-items: center; flex-shrink: 0;
  background: color-mix(in srgb, var(--c) 16%, transparent); border: 1px solid color-mix(in srgb, var(--c) 30%, transparent);
}
.stat-icon .ms { color: var(--c); font-size: 1.35rem; }
.stat .lbl { font-size: .7rem; text-transform: uppercase; letter-spacing: 1.1px; color: var(--faint); font-weight: 700; }
.stat .val { font-family: var(--font-display); font-weight: 800; font-size: 1.45rem; color: var(--text); line-height: 1.15; }
.stat .sub { font-size: .76rem; color: var(--muted); }

/* Count-up numbers (integer, and one-decimal variant) */
.cu { --n: var(--to); counter-reset: n var(--n); animation: count 1.5s .15s var(--ease) both; font-variant-numeric: tabular-nums; }
.cu::before { content: counter(n); }
.cu1 { --n: var(--to); --i: calc((var(--n) - 5) / 10); --d: calc(var(--n) - var(--i) * 10);
       counter-reset: i var(--i) d var(--d); animation: count 1.5s .15s var(--ease) both; font-variant-numeric: tabular-nums; }
.cu1::before { content: counter(i) "." counter(d); }

/* ════════════════════════════════════════════════════════════════════
   ROSTER CALENDAR
   ════════════════════════════════════════════════════════════════════ */
.cal-wrap { overflow-x: auto; padding-bottom: 4px; }
.cal { display: grid; grid-template-columns: 52px repeat(7, minmax(116px, 1fr)); gap: 8px; min-width: 900px; }
.cal-head { font-size: .7rem; text-transform: uppercase; letter-spacing: 1.3px; color: var(--faint); font-weight: 700; padding: 0 4px 2px; }
.cal-week {
  display: flex; flex-direction: column; justify-content: center; align-items: center; gap: 4px;
  border-radius: var(--r-md); background: var(--surface); border: 1px solid var(--line);
  font-family: var(--font-display); color: var(--muted); font-weight: 700; font-size: .78rem;
  animation: fadeIn .5s var(--ease) both; animation-delay: calc(var(--k) * 22ms);
}
.cal-week b { font-size: 1.3rem; color: var(--text); line-height: 1; }
.day {
  position: relative; border-radius: var(--r-md); padding: .6rem; min-height: 150px;
  background: var(--panel);
  border: 1px solid var(--line); display: flex; flex-direction: column; gap: 6px;
  transition: transform .3s var(--spring), border-color .25s, background .25s;
  animation: popIn .45s var(--ease) both; animation-delay: calc(var(--k) * 22ms);
}
.day:hover { transform: translateY(-3px); border-color: rgba(var(--accent-rgb),.45); background: #121D29; box-shadow: var(--shadow); z-index: 2; }
@media (max-width: 760px) {
  .cal { grid-template-columns: repeat(2, minmax(0,1fr)); min-width: 0; }
  .cal-head, .cal-week { display: none; }
  .day { min-height: 0; }
}
.day.gap { border-color: rgba(var(--warn-rgb),.35); }
.day.weekend { background: linear-gradient(170deg, rgba(var(--navy-rgb),.09), #0B1219); }
.day-top { display: flex; justify-content: space-between; align-items: baseline; }
.day-num { font-family: var(--font-display); font-weight: 800; font-size: 1.1rem; color: var(--text); }
.day-num small { font-size: .7rem; font-weight: 600; color: var(--faint); margin-left: 4px; }
.day-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--teal); box-shadow: 0 0 8px var(--teal); }
.day.gap .day-dot { background: var(--warn); box-shadow: 0 0 8px var(--warn); animation: breathe 1.4s infinite; }
.lane { border-radius: 10px; padding: 5px; display: flex; flex-direction: column; gap: 4px; }
.lane.open  { background: rgba(var(--accent-rgb),.12); border: 1px solid rgba(var(--accent-rgb),.30); }
.lane.close { background: rgba(var(--navy-rgb),.08); border: 1px solid rgba(var(--navy-rgb),.16); }
.lane-h { display: flex; align-items: center; gap: 4px; font-size: .62rem; font-weight: 700; letter-spacing: .8px; text-transform: uppercase; }
.lane.open  .lane-h { color: var(--accent-2); }
.lane.close .lane-h { color: var(--navy); }
.lane-h .ms { font-size: .85rem; }
.person {
  display: flex; align-items: center; gap: 6px; min-width: 0; padding: 2px 6px 2px 2px; border-radius: 8px;
  background: rgba(255,255,255,.05); font-size: .74rem; color: var(--text); font-weight: 500;
  transition: opacity .3s, transform .25s var(--spring), background .2s;
}
.person:hover { transform: translateX(2px); background: rgba(255,255,255,.1); }
.person span:last-child { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.av {
  width: 20px; height: 20px; border-radius: 7px; flex-shrink: 0; display: grid; place-items: center;
  font-size: .62rem; font-weight: 800; color: #04121A; background: var(--h);
}
.person.viol { background: rgba(251,113,133,.12); box-shadow: inset 0 0 0 1px rgba(251,113,133,.5); }
.person.viol span:last-child { color: #FDA4AF; }
.person.offpref { box-shadow: inset 0 0 0 1px rgba(var(--warn-rgb),.7); }
.person.dim { opacity: .18; }
.person.hl  { box-shadow: inset 0 0 0 1px var(--h); background: color-mix(in srgb, var(--h) 18%, transparent); }
.person.empty {
  border: 1px dashed rgba(var(--warn-rgb),.55); background: rgba(var(--warn-rgb),.08); color: #FCD34D;
  justify-content: center; padding: 3px 6px; animation: pulse 2s ease-in-out infinite;
}
.person.empty .ms { font-size: .85rem; }

.legend { display: flex; gap: 14px; flex-wrap: wrap; margin: .8rem 0 .2rem; font-size: .76rem; color: var(--muted); }
.legend i { display: inline-block; width: 12px; height: 12px; border-radius: 4px; margin-right: 6px; vertical-align: -2px; }

/* ════════════════════════════════════════════════════════════════════
   WORKLOAD BARS / BAR RACE
   ════════════════════════════════════════════════════════════════════ */
.bars { display: grid; gap: 10px; }
.bar-row { display: grid; grid-template-columns: 150px 1fr 92px; align-items: center; gap: 12px; animation: fadeUp .45s var(--ease) both; animation-delay: calc(var(--k) * 45ms); }
@media (max-width: 640px) { .bar-row, .race .bar-row { grid-template-columns: 88px 1fr 84px; gap: 8px; } }
.bar-name { display: flex; align-items: center; gap: 8px; color: var(--text); font-size: .84rem; font-weight: 600; min-width: 0; }
.bar-name span:last-child { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.bar-track { position: relative; height: 12px; border-radius: 99px; background: rgba(255,255,255,.06); overflow: hidden; }
.bar-fill {
  position: absolute; left: 0; top: 0; bottom: 0; border-radius: 99px; width: var(--w); transform-origin: left;
  background: linear-gradient(90deg, var(--c1, var(--accent)), var(--c2, var(--accent-2)));
  animation: growX 1.1s var(--ease) both; animation-delay: calc(.15s + var(--k) * 45ms);
}
.bar-fill::after {
  content: ''; position: absolute; inset: 0;
  background: linear-gradient(90deg, transparent, rgba(255,255,255,.35), transparent); background-size: 200% 100%;
  animation: shimmer 2.6s linear infinite;
}
.bar-cap { position: absolute; top: -3px; bottom: -3px; width: 2px; left: var(--cap); background: var(--text); opacity: .5; border-radius: 2px; }
.bar-val { white-space: nowrap; text-align: right; font-family: var(--font-mono); font-size: .78rem; color: var(--muted); }
.bar-val b { color: var(--text); }

.race-grid { display: grid; grid-template-columns: repeat(2, minmax(0,1fr)); gap: 14px; }
.race-grid > .race:last-child:nth-child(odd) { grid-column: 1 / -1; }
@media (max-width: 900px) { .race-grid { grid-template-columns: 1fr; } }
.race { padding: 1.1rem 1.2rem; }
.race-h { display: flex; justify-content: space-between; align-items: center; margin-bottom: .9rem; }
.race-h b { font-family: var(--font-display); color: var(--text); font-size: .98rem; }
.race-h small { color: var(--faint); font-size: .72rem; text-transform: uppercase; letter-spacing: 1px; }
.race .bar-row { grid-template-columns: 130px 1fr 78px; }
.race .bar-track { height: 26px; border-radius: 9px; }
.race .bar-fill { border-radius: 9px; opacity: .55; }
.race .best .bar-fill { opacity: 1; box-shadow: 0 0 18px -2px var(--c1); }
.race .best .bar-name { color: var(--accent-2); }
.trophy { color: var(--accent-2); font-size: 1rem; animation: float 2.4s ease-in-out infinite; }

.winner { display: flex; align-items: center; gap: 1rem; padding: 1.2rem 1.4rem; margin-bottom: 14px; --c: var(--accent-2); }
.winner-medal {
  width: 56px; height: 56px; border-radius: 18px; display: grid; place-items: center; flex-shrink: 0;
  background: linear-gradient(135deg, var(--accent-deep), var(--accent)); box-shadow: 0 10px 30px -8px rgba(var(--accent-rgb),.8);
  animation: popIn .6s .2s var(--spring) both, float 3s 1s ease-in-out infinite;
}
.winner-medal .ms { color: var(--on-accent); font-size: 1.8rem; }
.winner .lbl { font-size: .72rem; text-transform: uppercase; letter-spacing: 1.2px; color: var(--faint); font-weight: 700; }
.winner .big { font-family: var(--font-display); font-weight: 800; font-size: 1.35rem; color: var(--text); }
.winner .sub { color: var(--muted); font-size: .84rem; }

/* ════════════════════════════════════════════════════════════════════
   EMPLOYEES
   ════════════════════════════════════════════════════════════════════ */
.emp-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 12px; }
.emp { padding: 1rem 1.1rem; display: flex; flex-direction: column; gap: .7rem; --c: var(--h); }
.emp-top { display: flex; align-items: center; gap: .8rem; }
.emp-av {
  width: 46px; height: 46px; border-radius: 15px; display: grid; place-items: center; flex-shrink: 0;
  font-family: var(--font-display); font-weight: 700; font-size: 1.15rem; color: #04121A;
  background: linear-gradient(135deg, var(--h), color-mix(in srgb, var(--h) 55%, #fff));
  box-shadow: 0 8px 22px -8px var(--h); transition: transform .4s var(--spring);
}
.emp:hover .emp-av { transform: rotate(-8deg) scale(1.08); }
.emp-name { font-family: var(--font-display); font-weight: 700; color: var(--text); font-size: 1.02rem; }
.emp-id { font-family: var(--font-mono); color: var(--faint); font-size: .72rem; }
.pref {
  display: inline-flex; align-items: center; gap: 4px; margin-top: 4px; padding: 2px 8px; border-radius: 6px;
  font-size: .68rem; font-weight: 700; letter-spacing: .3px; border: 1px solid var(--line);
}
.pref .ms { font-size: .82rem; }
.pref.open  { color: var(--accent-2); background: rgba(var(--accent-rgb),.10); border-color: rgba(var(--accent-rgb),.35); }
.pref.close { color: var(--navy); background: rgba(var(--navy-rgb),.10); border-color: rgba(var(--navy-rgb),.35); }
.pref.any   { color: var(--muted); background: var(--surface); }
.emp-hours { margin-left: auto; text-align: right; }
.emp-hours b { font-family: var(--font-display); font-size: 1.15rem; color: var(--text); }
.emp-hours small { display: block; color: var(--faint); font-size: .68rem; }
.tags { display: flex; flex-wrap: wrap; gap: 5px; }
.tag {
  display: inline-flex; align-items: center; gap: 4px; padding: 3px 8px; border-radius: 8px;
  background: rgba(251,113,133,.10); border: 1px solid rgba(251,113,133,.28); color: #FDA4AF;
  font-size: .7rem; font-weight: 600; animation: popIn .35s var(--spring) both; animation-delay: calc(.2s + var(--j) * 50ms);
}
.tag .ms { font-size: .8rem; }
.emp .bar-track { height: 8px; }
.emp-load { display: flex; justify-content: space-between; font-size: .72rem; color: var(--faint); margin-bottom: 5px; }
.emp-load b { color: var(--muted); font-family: var(--font-mono); }

/* Day-off heat strip */
.heat { display: grid; grid-template-columns: repeat(14, minmax(0,1fr)); gap: 4px; }
@media (max-width: 760px) { .heat { grid-template-columns: repeat(7, minmax(0,1fr)); } }
.heat div {
  aspect-ratio: 1; border-radius: 6px; display: grid; place-items: center; font-size: .62rem; font-weight: 700;
  color: var(--text); background: rgba(251,113,133, var(--a));
  border: 1px solid var(--line); animation: popIn .4s var(--ease) both; animation-delay: calc(var(--k) * 18ms);
  transition: transform .2s var(--spring);
}
.heat div:hover { transform: scale(1.18); }

/* Mini stat row (dataset overview) */
.mini-grid { display: grid; grid-template-columns: repeat(3, minmax(0,1fr)); gap: 14px; }
@media (max-width: 900px) { .mini-grid { grid-template-columns: 1fr; } }
.mini { padding: 1.1rem 1.2rem; }
.mini-h { font-size: .72rem; text-transform: uppercase; letter-spacing: 1.2px; color: var(--faint); font-weight: 700; margin-bottom: .8rem; }
.split { display: flex; height: 14px; border-radius: 99px; overflow: hidden; gap: 3px; margin: .4rem 0 .7rem; }
.split div { transform-origin: left; animation: growX 1s .2s var(--ease) both; }
.split-legend { display: flex; justify-content: space-between; font-size: .8rem; color: var(--muted); }
.split-legend b { color: var(--text); font-family: var(--font-display); }

/* Personal timeline */
.tl { display: grid; grid-template-columns: repeat(14, minmax(0,1fr)); gap: 6px; }
@media (max-width: 760px) { .tl { grid-template-columns: repeat(7, minmax(0,1fr)); } }
.tl-day {
  border-radius: 10px; padding: 6px 4px; text-align: center; border: 1px solid var(--line); background: var(--surface);
  animation: popIn .4s var(--ease) both; animation-delay: calc(var(--k) * 20ms); transition: transform .2s var(--spring);
}
.tl-day:hover { transform: translateY(-3px); }
.tl-day .d { font-size: .62rem; color: var(--faint); font-weight: 700; text-transform: uppercase; }
.tl-day .n { font-family: var(--font-display); font-weight: 800; color: var(--text); font-size: .95rem; }
.tl-day .ms { font-size: 1rem; color: var(--faint); opacity: .35; }
.tl-day.open  { background: rgba(var(--accent-rgb),.18); border-color: rgba(var(--accent-rgb),.55); }
.tl-day.open .ms  { color: var(--accent-2); opacity: 1; }
.tl-day.close { background: rgba(var(--navy-rgb),.12); border-color: rgba(var(--navy-rgb),.35); }
.tl-day.close .ms { color: var(--navy); opacity: 1; }
.tl-day.req   { box-shadow: inset 0 0 0 1px rgba(52,211,153,.6); }
.tl-day.req.open, .tl-day.req.close { box-shadow: inset 0 0 0 2px var(--rose); }
.tl-day.offpref { outline: 1px dashed var(--warn); outline-offset: -3px; }

/* ════════════════════════════════════════════════════════════════════
   VIOLATIONS
   ════════════════════════════════════════════════════════════════════ */
.viol-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 10px; }
.viol {
  --c: var(--rose); padding: .8rem .9rem; border-radius: var(--r-md);
  background: color-mix(in srgb, var(--c) 8%, transparent); border: 1px solid color-mix(in srgb, var(--c) 28%, transparent);
  animation: fadeUp .4s var(--ease) both; animation-delay: calc(var(--k) * 40ms);
}
.viol.soft { --c: var(--warn); }
.viol-type { display: inline-flex; align-items: center; gap: 5px; font-size: .68rem; font-weight: 800; letter-spacing: .8px; text-transform: uppercase; color: var(--c); }
.viol-main { color: var(--text); font-weight: 600; font-size: .86rem; margin: 4px 0 2px; }
.viol-detail { color: var(--muted); font-size: .78rem; }

/* ════════════════════════════════════════════════════════════════════
   EMPTY / LOADING
   ════════════════════════════════════════════════════════════════════ */
.empty { text-align: center; padding: 3.2rem 1.5rem; border-radius: var(--r-lg); border: 1px dashed var(--line-2); background: var(--surface); animation: fadeUp .6s var(--ease) both; }
.empty-art { position: relative; width: 120px; height: 120px; margin: 0 auto 1.2rem; }
.empty-art .orb { position: absolute; inset: 0; border-radius: 50%; background: conic-gradient(var(--accent), var(--accent-2), var(--navy), var(--accent)); animation: spin 8s linear infinite; filter: blur(18px); opacity: .55; }
.empty-art .core { position: absolute; inset: 16px; border-radius: 22px; background: #0B1219; border: 1px solid var(--line-2); display: grid; place-items: center; animation: float 3.2s ease-in-out infinite; }
.empty-art .core .ms { font-size: 2.6rem; color: var(--accent-2); }
.empty h4 { font-family: var(--font-display) !important; font-size: 1.3rem !important; margin: 0 0 .4rem !important; }
.empty p { color: var(--muted); font-size: .92rem; max-width: 460px; margin: 0 auto; line-height: 1.6; }
.steps { display: flex; justify-content: center; gap: 10px; flex-wrap: wrap; margin-top: 1.3rem; }
.step { display: flex; align-items: center; gap: 8px; padding: 8px 12px; border-radius: 12px; background: var(--surface-2); border: 1px solid var(--line); color: var(--muted); font-size: .8rem; animation: popIn .45s var(--spring) both; animation-delay: calc(.3s + var(--k) * 90ms); }
.step b { width: 22px; height: 22px; border-radius: 7px; display: grid; place-items: center; background: rgba(var(--accent-rgb),.16); color: var(--accent-2); font-size: .72rem; }

.loading { padding: 1.4rem; border-radius: var(--r-lg); border: 1px solid var(--line); background: var(--surface); animation: fadeIn .3s both; }
.loading-h { display: flex; align-items: center; gap: 10px; color: var(--text); font-family: var(--font-display); font-weight: 700; margin-bottom: 1rem; }
.spinner { width: 20px; height: 20px; border-radius: 50%; border: 2.5px solid rgba(var(--accent-rgb),.2); border-top-color: var(--accent-2); animation: spin .8s linear infinite; }
.skel-grid { display: grid; grid-template-columns: repeat(7, minmax(0,1fr)); gap: 8px; }
.skel { height: 64px; border-radius: 8px; background: linear-gradient(90deg, rgba(var(--accent-rgb),.03), rgba(var(--accent-rgb),.10), rgba(var(--accent-rgb),.03)); background-size: 200% 100%; animation: shimmer 1.4s linear infinite; animation-delay: calc(var(--k) * -60ms); }

/* ════════════════════════════════════════════════════════════════════
   ACCESSIBILITY
   ════════════════════════════════════════════════════════════════════ */
.sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration: .001ms !important; animation-iteration-count: 1 !important; transition-duration: .001ms !important; }
}
"""


def inject_css() -> None:
    st.markdown(f'<link rel="stylesheet" href="{_FONTS}">', unsafe_allow_html=True)
    st.markdown(f"<style>{_CSS}</style>", unsafe_allow_html=True)
