#!/usr/bin/env python3
"""Build theme.local.css for borderlands-tracker: Borderlands DA restyle + embedded OFL fonts."""
import base64
import os

HERE_SRC = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE_SRC, 'fonts')
REPO = os.path.dirname(HERE_SRC)

CSS = r'''/* ==========================================================================
   Borderlands DA restyle (theme.local.css, committed) — gold-framed ink panels,
   Bangers display + Oswald condensed UI, hazard stripes, hard comic shadows.
   Appended last by bl2_live.theme_css(), so it wins the cascade.
   ========================================================================== */
@font-face{font-family:"BL Bang";font-style:normal;font-weight:400;font-display:swap;
  src:url("data:font/woff2;base64,__BANGERS__") format("woff2")}
@font-face{font-family:"BL Cond";font-style:normal;font-weight:200 700;font-display:swap;
  src:url("data:font/woff2;base64,__OSWALD__") format("woff2")}

:root{
  --bg:#0a0805; --panel:#1a140c; --panel2:#241c11; --line:#6b5122;
  --frame:#c9973a;
  --fg:#f8eed6; --dim:#dcc89f;
  --accent:#ffc400; --accent2:#ff7a00; --ok:#c3e64a; --warn:#ffb300; --bad:#ff5233; --info:#ffb64d;
  --r:5px;
}
html{font-size:16.5px}
/* keep the app's large-screen scaling, one notch up */
@media (min-width:1700px){html{font-size:19.5px}}
@media (min-width:2400px){html{font-size:24px}}
body{
  font-family:"BL Cond","Oswald","Arial Narrow",Impact,sans-serif;
  font-weight:400;letter-spacing:.02em;color:var(--fg);
  background:
    radial-gradient(900px 480px at 12% -10%,rgba(255,170,0,.16),transparent 62%),
    radial-gradient(800px 420px at 92% 0%,rgba(255,90,0,.12),transparent 58%),
    radial-gradient(rgba(255,214,130,.07) 1px,transparent 1.6px),
    linear-gradient(180deg,#100c07,#080604) !important;
  background-size:auto,auto,8px 8px,auto !important;
  background-color:var(--bg) !important;
}
::selection{background:var(--accent);color:#000}
::-webkit-scrollbar{width:10px;height:10px}
::-webkit-scrollbar-track{background:#0a0805}
::-webkit-scrollbar-thumb{background:#8a6a2a;border:2px solid #0a0805}
::-webkit-scrollbar-thumb:hover{background:var(--accent)}
a{color:var(--accent)}

/* hazard tape across the top */
.wrap::before{content:"";display:block;height:12px;margin:2px 0 18px;
  border:2px solid #000;border-radius:2px;
  background:repeating-linear-gradient(-45deg,var(--accent) 0 14px,#141005 14px 28px);
  box-shadow:3px 3px 0 #000}

/* ---------- titles: comic ink ---------- */
h1{font-family:"BL Bang",Impact,sans-serif;font-weight:400;font-size:1.75rem;letter-spacing:.045em;
  text-transform:uppercase;background:none !important;-webkit-background-clip:border-box !important;
  background-clip:border-box !important;color:var(--accent) !important;
  -webkit-text-fill-color:var(--accent) !important;transform:rotate(-.7deg);transform-origin:left center;
  text-shadow:2px 2px 0 #000,-2px 2px 0 #000,2px -2px 0 #000,-2px -2px 0 #000,4px 5px 0 rgba(0,0,0,.55)}
.p-steam h1{color:var(--g2) !important;-webkit-text-fill-color:var(--g2) !important}
.hero h1{font-size:1.45rem}
h2{font-family:"BL Bang",Impact,sans-serif;font-weight:400;font-size:1.05rem;letter-spacing:.06em;
  color:#141005;background:var(--accent);display:inline-flex;align-items:center;gap:8px;
  padding:3px 12px 1px;border:2.5px solid #000;border-radius:3px;
  box-shadow:3px 3px 0 #000;transform:rotate(-1.1deg);text-transform:uppercase;margin:0 0 12px}
h2 .count{background:#000;color:var(--accent);border:0;border-radius:2px;
  font-family:"BL Cond";font-weight:600;letter-spacing:.02em;padding:1px 7px 0}
h2 .hint{color:#2a2107;font-weight:500;text-transform:none;letter-spacing:0}

/* ---------- hero banner ---------- */
.hero{border:3px solid var(--frame);border-radius:6px;
  box-shadow:0 0 0 3px #000, 6px 6px 0 0 #000}
.hero::before{background:linear-gradient(90deg,rgba(8,6,3,.94) 0%,rgba(8,6,3,.78) 45%,rgba(8,6,3,.18) 100%)}
.hero .logo{filter:drop-shadow(3px 4px 0 rgba(0,0,0,.85))}
.chip{background:#120e08;border:1.5px solid #6b5122;border-radius:3px;color:var(--dim);
  box-shadow:2px 2px 0 #000;font-weight:500;letter-spacing:.04em}
.chip strong{color:var(--accent)}

/* ---------- panels: gold frame, black ink ring, hard offset shadow ---------- */
.stat,.card,.zones section,.last,.alert{
  background:linear-gradient(180deg,#1f180f,#141009);
  border:2px solid var(--frame);border-radius:5px;
  box-shadow:0 0 0 2px #000, 5px 5px 0 0 #000, inset 0 0 0 1px #000}
.card.lock{border-color:var(--accent);
  background:linear-gradient(180deg,rgba(255,196,0,.16),rgba(255,196,0,0) 65%),linear-gradient(180deg,#1f180f,#141009);
  box-shadow:0 0 0 2px #000, 5px 5px 0 0 #000, inset 0 0 0 2px var(--accent), inset 0 0 0 4px #000}
.last{border-left:8px solid var(--ok)}
.stat .v{font-family:"BL Bang";font-weight:400;font-size:2.15rem;letter-spacing:.04em;line-height:1.05}
.stat .v small{color:var(--dim) !important}
.stat .k{font-weight:600;letter-spacing:.12em;font-size:.78rem}

/* ---------- progress ring ---------- */
.ring{border:3px solid #000;box-shadow:0 0 0 2px var(--frame), 4px 4px 0 0 #000}
.ring b{background:#0f0b06;border:2.5px solid #000;font-family:"BL Bang";font-weight:400;
  font-size:1.35rem;color:var(--accent)}

/* ---------- progress bars: hazard stripes ---------- */
.big{height:18px;background:#000;border:2px solid var(--frame);border-radius:3px;padding:2px;
  box-shadow:0 0 0 2px #000, 3px 3px 0 #000}
.big>i{border-radius:1px;background:repeating-linear-gradient(-45deg,var(--accent) 0 9px,var(--accent2) 9px 18px)}
.bar{height:9px;background:#000;border:1.5px solid #000;border-radius:2px;box-shadow:0 0 0 1px #6b5122}
.bar>i{border-radius:1px;background:linear-gradient(90deg,var(--accent2),var(--accent))}
.step.blk .bar>i{background:var(--accent)}
.step.done .bar>i{background:var(--ok)}

/* ---------- steps ---------- */
.step{background:#0f0b06;border:2px solid #6b5122;border-radius:3px;
  box-shadow:2px 2px 0 #000, inset 0 0 0 1px #000}
.step .n{border:1.5px solid #000;border-radius:2px;font-family:"BL Cond";font-weight:700}
.step.blk{border-color:var(--accent)} .step.done{border-color:var(--ok)}

/* ---------- tabs + game pills ---------- */
.tabs{border-bottom:0;gap:10px;margin-bottom:16px}
.tab{font-family:"BL Bang";font-weight:400;font-size:1.02rem;letter-spacing:.055em;
  text-transform:uppercase;background:#1a140c;color:var(--dim);border:2px solid var(--frame);
  border-radius:4px;box-shadow:3px 3px 0 #000;padding:7px 14px 5px;margin-bottom:0}
.tab:hover{color:var(--fg);transform:translate(-1px,-1px);box-shadow:4px 4px 0 #000}
.wrap[data-tab=challenges] .tab[data-t=challenges],.wrap[data-tab=steam] .tab[data-t=steam]{
  color:#141005;background:var(--accent);border-color:#000;
  box-shadow:0 0 0 2px var(--accent2), 3px 3px 0 #000;transform:rotate(-1deg)}
.tab .count{background:#000;color:var(--accent);border:0;border-radius:2px;
  font-family:"BL Cond";font-weight:600;padding:0 7px;letter-spacing:.02em}
.games{gap:8px}
.gpill{background:#1a140c;border:2px solid var(--frame);border-radius:4px;
  box-shadow:2.5px 2.5px 0 #000;color:var(--dim);font-family:"BL Bang";font-weight:400;
  font-size:.98rem;letter-spacing:.05em;text-transform:uppercase;padding:5px 12px 3px;line-height:1.25}
.gpill .num{font-family:"BL Cond";font-weight:600;font-size:.8rem;letter-spacing:.02em;color:var(--dim)}
.gpill:hover{color:var(--fg);transform:translate(-1px,-1px);box-shadow:3.5px 3.5px 0 #000}
.gpill.on{background:var(--g1);color:#141005;border-color:#000;
  box-shadow:0 0 0 2px var(--accent2), 3px 3px 0 #000;transform:rotate(-1.1deg)}
.gpill.on .num{color:#141005}
.gpill.on::before{background:#141005}

/* ---------- segmented switches ---------- */
.seg{background:#120e08;border:2px solid var(--frame);border-radius:4px;box-shadow:2px 2px 0 #000;padding:3px}
.seg .k{color:var(--dim);font-weight:500;text-transform:uppercase;letter-spacing:.05em;font-size:.78rem}
.seg a{border-radius:2px;color:var(--dim);font-weight:600;padding:3px 11px;text-transform:uppercase;
  letter-spacing:.035em;font-size:.8rem}
.seg a:hover{color:var(--accent)}
.wrap[data-sort=rarity] .seg a[data-s=rarity],.wrap[data-sort=zone] .seg a[data-s=zone],
.wrap[data-got="1"] .seg a[data-o="1"],.wrap[data-got="0"] .seg a[data-o="0"]{
  background:var(--accent);color:#141005;font-weight:600}
.wrap[data-only="0"] .seg a[data-z="0"],.wrap[data-only="1"] .seg a[data-z="1"]{
  background:var(--ok);color:#0d1a05;font-weight:600}
.wrap[data-sec="0"] .seg a[data-sec="0"],.wrap[data-sec="1"] .seg a[data-sec="1"]{
  background:var(--accent);color:#141005;font-weight:600}
.wrap[data-hid="0"] .seg a[data-h="0"],.wrap[data-hid="1"] .seg a[data-h="1"]{
  background:var(--accent);color:#141005;font-weight:600}

/* ---------- tags, icon, details ---------- */
.tag{font-family:"BL Cond";text-transform:uppercase;letter-spacing:.05em;font-size:.7rem;
  border:1.5px solid #6b5122;border-radius:3px;padding:1px 7px;background:#120e08;color:var(--dim)}
.tag.link{color:var(--accent);border-color:var(--accent)}
.ach .ico{border:2px solid #000;border-radius:4px;box-shadow:2px 2px 0 #000}
.det>summary{color:#141005;background:var(--accent);border:2px solid #000;border-radius:3px;
  box-shadow:2px 2px 0 #000;text-transform:uppercase;letter-spacing:.05em;font-weight:600}
.det>summary:hover{color:#000;background:#ffd84d}
.det li .st{color:var(--warn)}

/* ---------- zone bar ---------- */
.zbar{background:linear-gradient(90deg,rgba(195,230,74,.17),#17120b 60%);
  border:2px solid var(--ok);box-shadow:0 0 0 2px #000, 4px 4px 0 #000}
.zbar strong{color:var(--ok)}

/* ---------- footer + speech bubble ---------- */
.note{font-family:"BL Cond";text-transform:uppercase;letter-spacing:.08em;font-size:.72rem;
  color:var(--dim)}
#cl4p-bub{background:var(--accent);color:#141005;border:2.5px solid #000;border-radius:6px;
  box-shadow:4px 4px 0 #000;font-family:"BL Cond";font-weight:600;font-size:1rem;letter-spacing:.02em}
#cl4p-bub::after{border-top-color:var(--accent)}

/* ---------- small screens: keep the shadow/frames from eating width ---------- */
@media (max-width:520px){
  .stat,.card,.zones section,.last,.alert,.hero{box-shadow:0 0 0 2px #000, 3px 3px 0 0 #000}
  h1{font-size:1.35rem}
}

/* ---------- intro splash: a psycho runs in and goes boom ---------- */
html:has(#splash),body:has(#splash){overflow:hidden}
#splash{position:fixed;inset:0;z-index:9999;display:grid;place-items:center;overflow:hidden;
  background:radial-gradient(circle at 50% 46%, #33260c 0%, #120d05 55%, #050402 100%);
  animation:sp-out .42s ease 2.6s forwards}
#splash::before,#splash::after{content:"";position:absolute;left:0;right:0;height:16px;z-index:3;
  background:repeating-linear-gradient(-45deg,#ffc400 0 18px,#0b0a08 18px 36px);
  box-shadow:0 0 0 3px #0b0a08}
#splash::before{top:0}
#splash::after{bottom:0}
#splash .sp-stage{position:relative;display:grid;place-items:center;width:min(92vw,560px);aspect-ratio:1/1;
  animation:sp-shake .55s linear .74s both}
#splash .sp-kick{position:absolute;top:3%;z-index:4;font-family:"BL Bang";font-size:clamp(1rem,3.4vw,1.6rem);
  letter-spacing:.16em;color:var(--dim);opacity:0;animation:sp-kick .3s ease .12s forwards}
#splash .sp-burst{position:absolute;width:102%;height:102%;opacity:0;transform:scale(.1) rotate(-40deg);
  animation:sp-burst .45s cubic-bezier(.2,1.5,.4,1) .74s forwards}
#splash .sp-psycho{position:absolute;width:62%;height:auto;z-index:2;filter:drop-shadow(0 12px 0 rgba(0,0,0,.55));
  opacity:0;transform:translateX(-130vw) rotate(-20deg);
  animation:sp-run .6s cubic-bezier(.2,.8,.3,1) .1s forwards, sp-blow .18s ease .72s forwards}
#splash .sp-shard{position:absolute;left:50%;top:50%;z-index:2;width:8%;height:6%;opacity:0;
  background:#e8b33c;border:0.3vw solid #0b0a08;border-radius:12%;
  clip-path:polygon(6% 10%,96% 0,100% 68%,44% 100%,0 72%);
  animation:sp-shard .8s cubic-bezier(.12,.72,.25,1) .76s forwards}
#splash .sp-shard.s2,#splash .sp-shard.s6,#splash .sp-shard.s8{background:#ff7a00}
#splash .sp-shard.s4,#splash .sp-shard.s7{background:#7a4a16}
#splash .sp-boom{position:absolute;z-index:5;font-family:"BL Bang";font-size:clamp(2.6rem,11vw,5.8rem);
  color:#ffc400;-webkit-text-stroke:4px #0b0a08;paint-order:stroke fill;text-shadow:6px 6px 0 #0b0a08;
  letter-spacing:.02em;opacity:0;transform:rotate(-18deg) scale(.2);
  animation:sp-boom .34s cubic-bezier(.2,1.6,.4,1) .86s forwards}
#splash .sp-flash{position:absolute;inset:0;z-index:4;background:#ffe27a;opacity:0;pointer-events:none;
  animation:sp-flash 1s linear .72s forwards}
@keyframes sp-out{from{opacity:1;visibility:visible}to{opacity:0;visibility:hidden}}
@keyframes sp-kick{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
@keyframes sp-run{0%{opacity:0;transform:translateX(-120vw) rotate(-24deg)}
  18%{opacity:1}72%{transform:translateX(5%) rotate(-2deg)}
  100%{opacity:1;transform:translateX(0) rotate(-4deg)}}
@keyframes sp-blow{0%{opacity:1;transform:rotate(-4deg) scale(1)}
  55%{opacity:1;transform:rotate(0deg) scale(1.12)}
  100%{opacity:0;transform:rotate(4deg) scale(1.7)}}
@keyframes sp-burst{0%{opacity:0;transform:scale(.1) rotate(-40deg)}
  60%{opacity:1;transform:scale(1.12) rotate(3deg)}
  100%{opacity:1;transform:scale(1) rotate(0)}}
@keyframes sp-shard{0%{opacity:1;transform:translate(-50%,-50%) translate(0,0) rotate(0deg) scale(.5)}
  70%{opacity:1}
  100%{opacity:0;transform:translate(-50%,-50%) translate(var(--dx,10vmax),var(--dy,-10vmax)) rotate(var(--r,180deg)) scale(.9)}}
@keyframes sp-boom{0%{opacity:0;transform:rotate(-18deg) scale(.2)}
  70%{opacity:1;transform:rotate(-5deg) scale(1.16)}
  100%{opacity:1;transform:rotate(-7deg) scale(1)}}
@keyframes sp-flash{0%{opacity:0}14%{opacity:.95}24%{opacity:.45}38%{opacity:.8}100%{opacity:0}}
@keyframes sp-shake{0%,100%{transform:none}
  10%{transform:translate(-12px,7px) rotate(-1.2deg)}
  22%{transform:translate(11px,-8px) rotate(1.1deg)}
  36%{transform:translate(-8px,5px) rotate(-.7deg)}
  52%{transform:translate(6px,-4px) rotate(.5deg)}
  70%{transform:translate(-3px,2px)}
  85%{transform:translate(2px,-1px)}}
#splash .sp-who{position:absolute;bottom:-4%;z-index:6;display:flex;flex-direction:column;align-items:center;
  gap:.3rem;opacity:0;width:100%;animation:sp-who .38s cubic-bezier(.2,1.5,.4,1) 1.2s forwards}
#splash .sp-who .sp-name{font-family:"BL Bang";font-size:clamp(1.9rem,6vw,3.4rem);line-height:1;color:#ffc400;
  -webkit-text-stroke:2px #0b0a08;paint-order:stroke fill;text-shadow:4px 4px 0 #0b0a08;
  letter-spacing:.03em;text-transform:uppercase;text-align:center;max-width:94%}
#splash .sp-who .sp-name.long{font-size:clamp(1.1rem,3.4vw,2rem);line-height:1.06}
#splash .sp-who .sp-sub{font-family:"BL Cond";font-weight:600;font-size:clamp(.82rem,2.2vw,1.12rem);
  letter-spacing:.14em;text-transform:uppercase;color:#f7ecd2;background:#0b0a08;border:2px solid #ffc400;
  padding:.12rem .6rem;box-shadow:3px 3px 0 #000;max-width:92%;text-align:center;line-height:1.3}
@keyframes sp-who{0%{opacity:0;transform:translateY(20px) scale(.72) rotate(-2deg)}
  70%{opacity:1;transform:translateY(-2px) scale(1.06) rotate(.4deg)}
  100%{opacity:1;transform:none}}
@media (prefers-reduced-motion:reduce){#splash{display:none}}
'''


def main() -> None:
    bangers = base64.b64encode(open(os.path.join(FONTS, 'bangers-latin.woff2'), 'rb').read()).decode()
    oswald = base64.b64encode(open(os.path.join(FONTS, 'oswald-latin.woff2'), 'rb').read()).decode()
    css = CSS.replace('__BANGERS__', bangers).replace('__OSWALD__', oswald)
    out = os.path.join(REPO, 'theme.local.css')
    with open(out, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(css)
    print(f'wrote {out} ({len(css)} chars)')


if __name__ == '__main__':
    main()
