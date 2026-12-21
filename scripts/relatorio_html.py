"""Gera o layout "app desktop" do rel_aurora (1440x900).

Cria medidas DAX que montam HTML/SVG animado (tabela _Html do modelo) e os visuais
"HTML Content" de cada página, mais a barra lateral (HTML + botões nativos
transparentes por cima para navegar), o cabeçalho e o tema.

    python scripts/relatorio_html.py
    python scripts/fabric_modelo.py enviar
    python scripts/fabric_modelo.py enviar-relatorio

Rodar de novo é seguro: a tabela _Html e os visuais de layout são recriados do zero.
"""
import glob
import json
import os
import secrets
import shutil
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent / "fabric"
MODELO = RAIZ / "sm_aurora.SemanticModel" / "definition"
RELATORIO = RAIZ / "rel_aurora.Report"
DEF = RELATORIO / "definition"
HTML_VISUAL = "htmlContent443BE3AD55E043BF878BED274D3A6855"
SCHEMA_V = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.4.0/schema.json"
LARG, ALT = 1440, 900
CORES = ["#18181B", "#52525B", "#A1A1AA", "#D4D4D8", "#E7E7E4"]
ORDEM = ["Visão geral", "Vendas", "Logística", "Financeiro", "RH", "Marketing", "Recebimentos", "Insights"]

# ===================================================================== ícones (SVG 24x24, traço)
def _svg(corpo, tam=18):
    return (f"<svg width='{tam}' height='{tam}' viewBox='0 0 24 24' fill='none' stroke='currentColor' "
            f"stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'>{corpo}</svg>")

ICONES = {
    "home": "<path d='M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z'/>",
    "vendas": "<circle cx='9' cy='20' r='1.4'/><circle cx='18' cy='20' r='1.4'/><path d='M2 3h3l2.4 11.2a1 1 0 0 0 1 .8h9.3a1 1 0 0 0 1-.8L21 7H6'/>",
    "logistica": "<path d='M3 6h11v10H3zM14 9h4l3 3v4h-7'/><circle cx='7' cy='18' r='2'/><circle cx='17' cy='18' r='2'/>",
    "financeiro": "<path d='M3 7a2 2 0 0 1 2-2h13v4'/><path d='M3 7v10a2 2 0 0 0 2 2h15V9H5a2 2 0 0 1-2-2z'/><circle cx='16' cy='14' r='1'/>",
    "rh": "<circle cx='9' cy='8' r='3.5'/><path d='M2.5 20a6.5 6.5 0 0 1 13 0M16 4.6a3.5 3.5 0 0 1 0 6.8M18 14.2a5 5 0 0 1 3.5 5.8'/>",
    "marketing": "<path d='M3 10v4h4l8 5V5l-8 5z'/><path d='M18.5 9a4 4 0 0 1 0 6'/>",
    "trend": "<path d='M3 17l6-6 4 4 8-8'/><path d='M15 7h6v6'/>",
    "clock": "<circle cx='12' cy='12' r='9'/><path d='M12 7v5l3 2'/>",
    "check": "<rect x='4' y='4' width='16' height='16' rx='3'/><path d='M8 12l3 3 5-6'/>",
    "target": "<circle cx='12' cy='12' r='9'/><circle cx='12' cy='12' r='5'/><circle cx='12' cy='12' r='1'/>",
    "box": "<path d='M3 7l9-4 9 4-9 4zM3 7v10l9 4 9-4V7M12 11v10'/>",
    "ticket": "<path d='M5 3h14v18l-3-2-2 2-2-2-2 2-2-2-3 2z'/><path d='M9 8h6M9 12h6'/>",
    "x": "<circle cx='12' cy='12' r='9'/><path d='M9 9l6 6M15 9l-6 6'/>",
    "coins": "<circle cx='12' cy='12' r='9'/><path d='M14.5 9.3c-.4-.8-1.3-1.3-2.5-1.3-1.5 0-2.5.8-2.5 1.9 0 2.6 5 1.3 5 4 0 1.1-1 1.9-2.5 1.9-1.2 0-2.1-.5-2.5-1.3M12 6.5V8M12 16v1.5'/>",
    "percent": "<path d='M19 5 5 19'/><circle cx='6.5' cy='6.5' r='2.5'/><circle cx='17.5' cy='17.5' r='2.5'/>",
    "star": "<path d='M12 3l2.8 5.8 6.2.9-4.5 4.4 1.1 6.2L12 17.3l-5.6 3 1.1-6.2L3 9.7l6.2-.9z'/>",
    "users": "<circle cx='12' cy='8' r='4'/><path d='M4 21a8 8 0 0 1 16 0'/>",
    "calendar": "<rect x='3' y='5' width='18' height='16' rx='2'/><path d='M3 10h18M8 3v4M16 3v4'/>",
    "alert": "<path d='M12 3 2 20h20z'/><path d='M12 10v4M12 17h.01'/>",
    "mail": "<rect x='3' y='5' width='18' height='14' rx='2'/><path d='M3 7l9 6 9-6'/>",
    "bulb": "<path d='M9 18h6M10 21h4'/><path d='M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2V16h5v-.1c0-.8.4-1.5 1-2A6 6 0 0 0 12 3z'/>",
    "send": "<path d='M21 3 10 14M21 3l-7 18-4-7-7-4z'/>",
    "money": "<rect x='2' y='6' width='20' height='12' rx='2'/><circle cx='12' cy='12' r='2.5'/><path d='M6 12h.01M18 12h.01'/>",
}
def icone(nome, tam=18): return _svg(ICONES[nome], tam)

# ===================================================================== CSS
CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%;overflow:hidden!important;margin:0;padding:0}
body{font-family:'Segoe UI',system-ui,sans-serif;color:#18181B;-webkit-font-smoothing:antialiased}
::-webkit-scrollbar{display:none}
body{font-size:12px}
.ic svg{width:18px;height:18px}.it svg{width:17px;height:17px;flex:none}
.root{height:100vh;max-height:100vh;display:flex;flex-direction:column;overflow:hidden}
.hd{display:flex;flex:none;justify-content:space-between;align-items:center;margin-bottom:6px;animation:fade .5s ease both}
.t{font-size:13.5px;font-weight:600;letter-spacing:-.15px}
.s{font-size:10.5px;color:#8A8A85;margin-top:1px}
.dots{width:26px;height:26px;border:1px solid #E7E7E4;border-radius:8px;display:flex;align-items:center;justify-content:center;color:#52525B;font-size:13px;letter-spacing:1px;line-height:0}
.ch{display:inline-flex;align-items:center;gap:2px;font-size:10px;font-weight:600;padding:2px 7px;border-radius:6px;white-space:nowrap}
.ch.g{background:#E9F7EE;color:#15803D}.ch.r{background:#FDECEC;color:#B91C1C}.ch.o{background:#FEF3E2;color:#B45309}.ch.n{background:#F1F1EF;color:#52525B}.ch.k{background:#18181B;color:#fff}
@keyframes fade{from{opacity:0}}
@keyframes up{from{opacity:0;transform:translateY(8px)}}
@keyframes rise{from{transform:scaleY(0)}}
@keyframes grow{from{width:0}}
@keyframes dash{from{stroke-dasharray:0 100}}
/* kpis */
.kpis{display:grid;gap:12px;height:100vh;overflow:hidden}
.kc{background:#fff;border:1px solid #E7E7E4;border-radius:14px;padding:14px 16px;display:flex;gap:14px;align-items:flex-start;animation:up .6s cubic-bezier(.2,.7,.2,1) both;transition:box-shadow .25s,border-color .25s}
.kc:hover{border-color:#D6D6D2;box-shadow:0 6px 18px rgba(24,24,27,.06)}
.ic{width:38px;height:38px;border-radius:50%;border:1px solid #E7E7E4;display:flex;align-items:center;justify-content:center;flex:none;color:#18181B;background:#FAFAF9}
.kb{min-width:0}
.kb .lb{font-size:11px;color:#6B6B66;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.kb .vr{display:flex;align-items:center;gap:8px;margin:2px 0 1px}
.kb .vl{font-size:23px;font-weight:600;letter-spacing:-.6px;white-space:nowrap}
.kb .sb{font-size:10.5px;color:#8A8A85;white-space:nowrap}
/* colunas */
.cw{flex:1;display:flex;min-height:0;gap:8px}
.ya{display:flex;flex-direction:column;justify-content:space-between;font-size:9.5px;color:#8A8A85;text-align:right;padding-bottom:16px;min-width:34px}
.pl{flex:1;display:flex;flex-direction:column;min-width:0}
.bx{flex:1;position:relative;background-image:linear-gradient(to bottom,#EFEFEC 1px,transparent 1px);background-size:100% 33.33%;border-bottom:1px solid #E7E7E4}
.bars{position:absolute;left:0;right:0;top:0;bottom:0;display:flex;align-items:flex-end;gap:var(--gap,3px);padding:0 2px}
.bc{flex:1;max-width:var(--mw,none);height:100%;display:flex;flex-direction:column-reverse;position:relative;transform-origin:bottom;animation:rise .8s cubic-bezier(.2,.7,.2,1) both;transition:opacity .2s}
.bc.pr{flex-direction:row;align-items:flex-end;gap:1px}
.bc.pr i{flex:1}
.bc i{display:block;border-radius:3px 3px 1px 1px}
.bc i.a{background:#18181B}.bc i.b{background:#D6D6D2}
.bc.pr i.b{background:#A1A1AA}
.bars:hover .bc{opacity:.4}.bars .bc:hover{opacity:1}
.pk{position:absolute;left:50%;transform:translateX(-50%);background:#18181B;color:#fff;font-size:9.5px;font-weight:600;padding:3px 7px;border-radius:6px;white-space:nowrap;margin-bottom:6px;animation:fade .5s ease 1s both;z-index:2}
.pk:after{content:'';position:absolute;left:50%;bottom:-4px;margin-left:-4px;border:4px solid transparent;border-top-color:#18181B;border-bottom:0}
.xa{display:flex;justify-content:space-between;font-size:9.5px;color:#8A8A85;margin-top:5px;height:12px}
.xa.c{justify-content:center}.xa.c span{flex:1;max-width:var(--mw);text-align:center}
.ft{display:flex;justify-content:space-between;align-items:center;margin-top:8px;font-size:10.5px;color:#52525B}
.ft .lg{display:flex;gap:14px}
.ft .lg span:before{content:'';display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px;background:var(--c);vertical-align:-1px}
.ft .tt{display:flex;align-items:center;gap:8px;color:#8A8A85}
.ft .tt b{font-size:17px;color:#18181B;font-weight:600;letter-spacing:-.4px}
/* colunas por categoria */
.cc{flex:1;display:flex;align-items:flex-end;gap:14px;min-height:0;padding:0 4px}
.cq{flex:1;min-width:0;height:100%;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;gap:4px;animation:up .6s ease both}
.cq .v{font-size:10px;font-weight:600;color:#3F3F46;white-space:nowrap}
.cq .bar{width:100%;max-width:44px;display:flex;flex-direction:column;border-radius:6px;overflow:hidden;transform-origin:bottom;animation:rise .9s cubic-bezier(.2,.7,.2,1) both}
.cq .bar i{display:block}.cq .bar i.b{background:#E4E4E1;height:10px}.cq .bar i.a{background:#18181B}
.cq .n{font-size:9.5px;color:#8A8A85;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:100%}
/* donut */
.dn{display:flex;align-items:center;gap:16px;flex:1;min-height:0}
.dw{position:relative;height:100%;max-height:150px;aspect-ratio:1;flex:none}
.dw svg{width:100%;height:100%}
.sg{animation:dash 1.2s cubic-bezier(.4,0,.2,1) both}
.ct{position:absolute;left:0;top:0;right:0;bottom:0;display:flex;flex-direction:column;align-items:center;justify-content:center;animation:fade .8s ease .5s both}
.ct b{font-size:24px;font-weight:600;letter-spacing:-.6px}.ct span{font-size:10px;color:#8A8A85;max-width:70%;text-align:center}
.lgd{flex:1;display:flex;flex-direction:column;gap:9px;min-width:0}
.lgd div{display:grid;grid-template-columns:8px minmax(0,1fr) 30px auto;align-items:center;gap:6px;font-size:11px;animation:up .5s ease both}
.lgd i{width:8px;height:8px;border-radius:50%}
.lgd b{font-weight:600;text-align:right;order:3}.lgd em{order:4}.lgd span{order:2}.lgd i{order:1}.lgd span{color:#52525B;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.lgd em{font-style:normal;font-weight:600;text-align:right}
/* distribuição */
.ds{flex:1;display:flex;flex-direction:column;justify-content:space-around;min-height:0}
.dr{display:grid;grid-template-columns:40% 1fr 62px 34px;align-items:center;gap:10px;font-size:11px;animation:up .5s ease both}
.dr span{color:#3F3F46;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.dr .tk{height:8px;background:#EFEFEC;border-radius:4px;overflow:hidden}
.dr .fl{height:100%;background:#18181B;border-radius:4px;animation:grow 1.1s cubic-bezier(.4,0,.2,1) both}
.dr b{font-weight:600;text-align:right;white-space:nowrap}.dr em{font-style:normal;color:#8A8A85;text-align:right}
/* lista */
.ls{flex:1;display:flex;flex-direction:column;justify-content:space-around;min-height:0}
.lr{display:grid;grid-template-columns:28px 1fr auto auto;align-items:center;gap:10px;animation:up .5s ease both}
.av{width:28px;height:28px;border-radius:50%;background:#F1F1EF;border:1px solid #E7E7E4;display:flex;align-items:center;justify-content:center;font-size:10px;font-weight:600;color:#3F3F46}
.lr .nm{min-width:0}.lr .nm div{font-size:11.5px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.lr .nm small{display:block;font-size:10px;color:#8A8A85;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.lr .md{font-size:11px;color:#3F3F46;white-space:nowrap}.lr .md:before{content:'';display:inline-block;width:6px;height:6px;border-radius:50%;background:var(--c,#16A34A);margin-right:6px;vertical-align:1px}
/* tabela */
.tb{width:100%;border-collapse:collapse;font-size:11px}
.tb th{text-align:left;font-weight:400;color:#8A8A85;font-size:10px;padding:0 6px 4px;border-bottom:1px solid #EFEFEC}
.tb td{padding:4px 6px;border-bottom:1px solid #F3F3F1;white-space:nowrap;max-width:160px;overflow:hidden;text-overflow:ellipsis}
.tb tr{animation:up .5s ease both}
.tb td.r,.tb th.r{text-align:right}
.tb .p{display:flex;align-items:center;gap:7px}.tb .p .av{width:20px;height:20px;font-size:8px}
.tb td.m{color:#6B6B66}
/* sidebar */
.sb2{position:relative;height:100vh;background:#0E0E10;overflow:hidden;color:#E4E4E7}
.sb2:before{content:'';position:absolute;left:-30%;top:-20%;width:160%;height:45%;background:radial-gradient(closest-side,rgba(255,255,255,.07),transparent);pointer-events:none}
.sb2 .it{position:absolute;left:6.9%;width:86.2%;display:flex;align-items:center;gap:11px;padding-left:14px;border-radius:10px;font-size:12.5px;color:#A1A1AA;animation:up .5s ease both}
.sb2 .it.on{background:#FFFFFF;color:#0E0E10;font-weight:600;box-shadow:0 6px 18px rgba(0,0,0,.35)}
.sb2 .it .cv{margin-left:auto;margin-right:12px;opacity:.45;font-size:11px}
.sb2 .sc{position:absolute;left:10.3%;font-size:9px;font-weight:700;letter-spacing:1px;color:#52525B}
.sb2 .lo{position:absolute;left:9%;top:3%;display:flex;align-items:center;gap:10px;font-size:17px;font-weight:700;letter-spacing:-.3px;color:#fff}
.sb2 .lo i{width:32px;height:32px;border-radius:9px;background:#fff;display:flex;align-items:center;justify-content:center;color:#0E0E10;font-style:normal;font-size:16px;font-weight:800}
.sb2 .lo small{display:block;font-size:9.5px;font-weight:400;color:#71717A;letter-spacing:0;margin-top:1px}
.sb2 .us{position:absolute;left:6.9%;width:86.2%;bottom:2%;background:#18181B;border:1px solid #27272A;border-radius:12px;padding:10px 12px;display:flex;align-items:center;gap:10px}
.sb2 .us .av{width:34px;height:34px;background:#fff;color:#0E0E10;border:0;font-size:11px}
.sb2 .us b{display:block;font-size:12px;color:#fff}.sb2 .us small{font-size:10px;color:#71717A}
.sb2 .up{position:absolute;left:6.9%;width:86.2%;bottom:11.5%;background:#18181B;border:1px solid #27272A;border-radius:12px;padding:12px}
.sb2 .up div{display:flex;justify-content:space-between;font-size:11px;margin-bottom:8px;color:#D4D4D8}.sb2 .up b{font-weight:600;color:#fff}
.sb2 .up .tk{height:6px;background:#27272A;border-radius:3px;overflow:hidden}.sb2 .up .fl{height:100%;background:#fff;border-radius:3px;animation:grow 1.2s ease both}
.sb2 .up small{display:block;font-size:9.5px;color:#71717A;margin-top:7px}
/* cabeçalho */
.hb{height:100vh;overflow:hidden;padding:0 2px;display:flex;align-items:center;justify-content:space-between;animation:fade .5s ease both}
.hb h1{font-size:19px;line-height:24px;font-weight:600;letter-spacing:-.4px;white-space:nowrap}.hb p{font-size:11px;line-height:15px;color:#8A8A85;white-space:nowrap}
.pill{display:flex;align-items:center;gap:7px;background:#fff;border:1px solid #E7E7E4;border-radius:10px;padding:8px 12px;font-size:11.5px;color:#3F3F46;white-space:nowrap}
.pill .dt{width:7px;height:7px;border-radius:50%;background:#16A34A;box-shadow:0 0 0 3px #E9F7EE}
/* recebimentos: grade por competência */
.gd{flex:1;display:grid;grid-template-columns:72px repeat(12,1fr);align-content:space-between;row-gap:2px;column-gap:4px;min-height:0;overflow:hidden;font-size:10px}
.gd .h{font-size:9.5px;color:#8A8A85;text-align:center}
.gd .r{color:#3F3F46;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;align-self:center}
.gd i{height:13px;border-radius:5px;display:flex;align-items:center;justify-content:center;font-style:normal;font-size:10px;font-weight:700;animation:up .4s ease both}
.gd i.g{background:#18181B;color:#fff}.gd i.n{background:#D6D6D2;color:#3F3F46}.gd i.o{background:#FEF3E2;color:#B45309}.gd i.f{background:#F6F6F4}
.lgx{display:flex;flex:none;gap:14px;font-size:9.5px;color:#52525B;margin-top:4px;white-space:nowrap}
.lgx span:before{content:'';display:inline-block;width:8px;height:8px;border-radius:3px;margin-right:5px;background:var(--c);vertical-align:-1px}
/* recebimentos: detalhe do recebimento (o campo de edição e o botão são visuais nativos por cima) */
.dt1{display:flex;flex:none;align-items:center;gap:12px;padding-bottom:12px;border-bottom:1px solid #EFEFEC;animation:fade .4s ease both}
.dt1 .ic{width:40px;height:40px}
.dt1 b{display:block;font-size:13.5px;font-weight:600;letter-spacing:-.15px}
.dt1 small{font-size:10.5px;color:#8A8A85}
.dt1 .ch{margin-left:auto}
.arq{display:flex;flex:none;align-items:center;gap:10px;border:1px solid #EFEFEC;border-radius:10px;padding:9px 12px;margin-top:12px;animation:up .4s ease both}
.arq .x{width:28px;height:32px;border-radius:6px;background:#18181B;color:#fff;font-size:8px;font-weight:700;display:flex;align-items:flex-end;justify-content:center;padding-bottom:4px}
.arq b{display:block;font-size:11.5px}.arq small{font-size:10px;color:#8A8A85}.arq .ch{margin-left:auto}
.sec{flex:none;font-size:9px;font-weight:700;letter-spacing:1px;color:#A1A1AA;margin:16px 0 10px}
.tl{position:relative;flex:none;display:flex;flex-direction:column;gap:12px}
.tl:before{content:'';position:absolute;left:11px;top:10px;bottom:10px;width:2px;background:#EFEFEC}
.st{display:grid;grid-template-columns:24px 1fr auto;gap:12px;align-items:center;position:relative;animation:up .45s ease both}
.dot{width:24px;height:24px;border-radius:50%;background:#18181B;color:#fff;display:flex;align-items:center;justify-content:center;z-index:1}
.dot svg{width:11px;height:11px}
.st.wt .dot{background:#fff;border:2px dashed #A1A1AA}
.st b{font-size:11.5px;font-weight:600}.st small{display:block;font-size:10px;color:#8A8A85}
.st time{font-size:10.5px;color:#6B6B66;white-space:nowrap}
.bb{flex:1;min-height:0;overflow:hidden;white-space:pre-line;background:#F6F6F4;border:1px solid #EFEFEC;border-radius:4px 14px 14px 14px;padding:11px 14px;font-size:11.5px;line-height:1.5;color:#27272A;animation:up .5s ease .2s both}
.bb .rh{display:flex;justify-content:space-between;white-space:normal;font-size:10px;color:#8A8A85;margin-bottom:4px}
.ed{flex:none;height:124px;padding-top:12px;font-size:9px;font-weight:700;letter-spacing:1px;color:#A1A1AA}
.ed span{font-weight:400;letter-spacing:0;font-size:10px}
.ins{flex:none;display:flex;flex-direction:column;gap:9px}
.in{display:grid;grid-template-columns:24px 1fr;gap:10px;align-items:start;animation:up .45s ease both}
.in .dot.o{background:#FEF3E2;color:#B45309}
.in b{font-size:11.5px;font-weight:600}.in small{display:block;font-size:10.5px;line-height:1.45;color:#52525B}
.vz{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;color:#8A8A85;font-size:12px;text-align:center}
.vz .ic{width:46px;height:46px}
""".strip()

# ===================================================================== DAX helpers
def fmt(expr, tipo):
    if tipo == "brl":
        return (f'( VAR __f = {expr} RETURN IF ( ISBLANK ( __f ), "–", IF ( __f < 0, "-", "" ) & "R$ " & '
                f'IF ( ABS ( __f ) >= 1000000, FORMAT ( ABS ( __f ) / 1000000, "#,0.0", "pt-BR" ) & " mi", '
                f'IF ( ABS ( __f ) >= 1000, FORMAT ( ABS ( __f ) / 1000, "#,0.0", "pt-BR" ) & " mil", '
                f'FORMAT ( ABS ( __f ), "#,0", "pt-BR" ) ) ) ) )')
    if tipo == "num":   # número abreviado sem moeda
        return (f'( VAR __f = {expr} RETURN IF ( ISBLANK ( __f ), "–", '
                f'IF ( ABS ( __f ) >= 1000000, FORMAT ( __f / 1000000, "#,0.0", "pt-BR" ) & " mi", '
                f'IF ( ABS ( __f ) >= 100000, FORMAT ( __f / 1000, "#,0", "pt-BR" ) & " mil", IF ( ABS ( __f ) >= 1000, FORMAT ( __f / 1000, "#,0.0", "pt-BR" ) & " mil", FORMAT ( __f, "#,0", "pt-BR" ) ) ) ) ) )')
    if tipo == "seg":   # segundos -> "17 s" / "2,5 min"
        return (f'( VAR __f = {expr} RETURN IF ( ISBLANK ( __f ), "–", IF ( __f >= 90, FORMAT ( __f / 60, "0.0", "pt-BR" ) & " min", FORMAT ( __f, "0", "pt-BR" ) & " s" ) ) )')
    mascara = {"int": "#,0", "pct": "0.0%", "pct0": "0%", "dec1": "0.0", "dec2": "0.00"}[tipo]
    return f'( VAR __f = {expr} RETURN IF ( ISBLANK ( __f ), "–", FORMAT ( __f, "{mascara}", "pt-BR" ) ) )'


def txt(col):
    return f'SUBSTITUTE ( SUBSTITUTE ( {col} & "", "<", "‹" ), "\'", "’" )'


def iniciais(col):
    return (f'( VAR __nm = TRIM ( SUBSTITUTE ( SUBSTITUTE ( {col} & "", " - ", " " ), "|", "" ) ) '
            f'VAR __ult = PATHITEMREVERSE ( SUBSTITUTE ( __nm, " ", "|" ), 1 ) '
            f'RETURN UPPER ( LEFT ( __nm, 1 ) & IF ( __ult <> __nm, LEFT ( __ult, 1 ) ) ) )')


def delta(medida, inverso=False, sufixo=""):
    """VARs __chip: variação do último mês com dados contra o anterior."""
    return f"""
    VAR __dm = FILTER ( ADDCOLUMNS ( SUMMARIZE ( dim_data, dim_data[ano_mes] ), "__dv", {medida} ), NOT ISBLANK ( [__dv] ) )
    VAR __du = MAXX ( __dm, dim_data[ano_mes] )
    VAR __da = MAXX ( FILTER ( __dm, dim_data[ano_mes] < __du ), dim_data[ano_mes] )
    VAR __dvu = MAXX ( FILTER ( __dm, dim_data[ano_mes] = __du ), [__dv] )
    VAR __dva = MAXX ( FILTER ( __dm, dim_data[ano_mes] = __da ), [__dv] )
    VAR __dd = IF ( NOT ISBLANK ( __da ) && __dva <> 0, DIVIDE ( __dvu - __dva, ABS ( __dva ) ) )
    VAR __chip = IF ( ISBLANK ( __dd ), "", "<span class='ch " & IF ( ( __dd >= 0 ) <> {"TRUE ()" if inverso else "FALSE ()"}, "g", "r" ) & "'>"
        & IF ( __dd >= 0, "↑ ", "↓ " ) & FORMAT ( ABS ( __dd ), "0.0%", "pt-BR" ) & "</span>{sufixo}" )
"""


def cab(titulo, sub, extra='""'):
    return (f'"<div class=\'hd\'><div><div class=\'t\'>{titulo}</div><div class=\'s\'>{sub}</div></div>" & {extra} & '
            f'"<div class=\'dots\'>···</div></div>"')


# ===================================================================== widgets
def w_kpis(itens):
    """itens: (rotulo, icone, medida, tipo, inverso, sub_dax); inverso=None -> sem chip de variação"""
    partes = []
    for k, (rot, ic, med, tipo, inv, sub) in enumerate(itens):
        partes.append(f"""
VAR __k{k} =
    VAR __vv = {fmt(med, tipo)}
    {delta(med, inv) if inv is not None else 'VAR __chip = ""'}
    RETURN "<div class='kc' style='animation-delay:{k * 90}ms'><div class='ic'>{icone(ic)}</div><div class='kb'><div class='lb'>{rot}</div>"
        & "<div class='vr'><span class='vl'>" & __vv & "</span>" & __chip & "</div><div class='sb'>" & {sub} & "</div></div></div>"
""")
    return "".join(partes) + f"""
RETURN "<div class='kpis' style='grid-template-columns:repeat({len(itens)},1fr)'>" & {' & '.join(f'__k{k}' for k in range(len(itens)))} & "</div>"
"""


def w_colunas(titulo, sub, a, b, rot_a, rot_b, tipo, modo="stack", grao="dia", ultimo=False):
    """Colunas por dia (ou mês). modo: stack (a embaixo, b em cima) | pair (lado a lado) | single."""
    chave, summ, rot = ("dim_data[data]", "dim_data[data]", 'FORMAT ( dim_data[data], "dd/mm" )') if grao == "dia" else \
                       ("dim_data[ano_mes]", "dim_data[ano_mes], dim_data[nome_mes]", "LEFT ( dim_data[nome_mes], 3 )")
    cols_b = f', "__b", {b}' if b else ', "__b", BLANK ()'
    topo = "[__a] + [__b]" if modo == "stack" else "MAX ( [__a], [__b] )"
    if modo == "pair":
        barra = ("\"<div class='bc pr' style='animation-delay:\" & __d & \"ms'\" & __tt & \"><i class='a' style='height:\" & __ha & \"%'></i><i class='b' style='height:\" & __hb & \"%'></i>\" & __pk & \"</div>\"")
    else:
        barra = ("\"<div class='bc' style='animation-delay:\" & __d & \"ms'\" & __tt & \"><i class='a' style='height:\" & __ha & \"%'></i>\" & IF ( [__b] > 0, \"<i class='b' style='height:\" & __hb & \"%'></i>\" ) & __pk & \"</div>\"")
    tooltip = f'" title=\'" & __rt & ": {rot_a} " & {fmt("[__a]", tipo)} & {(chr(34) + " · " + rot_b + " " + chr(34) + " & " + fmt("[__b]", tipo)) if b else chr(34) + chr(34)} & "\'"'
    leg = f"<span style='--c:#18181B'>{rot_a}</span>" + (f"<span style='--c:{'#A1A1AA' if modo == 'pair' else '#D6D6D2'}'>{rot_b}</span>" if b else "")
    return f"""
VAR __t = FILTER ( ADDCOLUMNS ( SUMMARIZE ( dim_data, {summ} ), "__a", {a}{cols_b} ), NOT ( ISBLANK ( [__a] ) && ISBLANK ( [__b] ) ) )
VAR __n = COUNTROWS ( __t )
VAR __r = ADDCOLUMNS ( __t, "__i", RANKX ( __t, {chave}, , ASC ), "__top", {topo} )
VAR __mx = MAXX ( __r, [__top] ) * 1.12
VAR __mxv = MAXX ( __r, [__top] )
VAR __passo = MAX ( 1, ROUNDUP ( __n / 7, 0 ) )
VAR __bars = CONCATENATEX ( __r,
    VAR __ha = FORMAT ( DIVIDE ( [__a], __mx ) * 100, "0.0", "en-US" )
    VAR __hb = FORMAT ( DIVIDE ( [__b], __mx ) * 100, "0.0", "en-US" )
    VAR __d = MIN ( [__i] * 14, 900 )
    VAR __rt = {rot}
    VAR __tt = {tooltip}
    VAR __pk = IF ( [__top] = __mxv, "<span class='pk' style='bottom:" & FORMAT ( DIVIDE ( [__top], __mx ) * 100, "0.0", "en-US" ) & "%'>" & {fmt("[__top]", tipo)} & "</span>" )
    RETURN {barra},
    "", {chave}, ASC )
VAR __xs = CONCATENATEX ( FILTER ( __r, MOD ( [__i] - 1, __passo ) = 0 || [__i] = __n ), "<span>" & {rot} & "</span>", "", {chave}, ASC )
VAR __tot = {"MAXX ( TOPN ( 1, __t, " + chave + ", DESC ), [__a] )" if ultimo else "SUMX ( __t, [__a] )"}
{delta(a)}
RETURN
    "<div class='root'>" & {cab(titulo, sub)}
        & "<div class='cw'><div class='ya'><span>" & {fmt("__mx", "num" if tipo != "pct" else tipo)} & "</span><span>" & {fmt("__mx * 2 / 3", "num" if tipo != "pct" else tipo)} & "</span><span>" & {fmt("__mx / 3", "num" if tipo != "pct" else tipo)} & "</span><span>0</span></div>"
        & "<div class='pl'><div class='bx'><div class='bars' style='justify-content:center;--mw:" & IF ( __n <= 6, "90rem", "none" ) & ";--gap:" & IF ( __n > 40, "2rem", IF ( __n > 15, "4rem", "40rem" ) ) & "'>" & __bars & "</div></div><div class='xa" & IF ( __n <= 6, " c' style='--mw:90rem;gap:40rem", "" ) & "'>" & __xs & "</div></div></div>"
        & "<div class='ft'><div class='lg'>{leg}</div><div class='tt'>{"Atual" if ultimo else "Total " + rot_a.lower()} <b>" & {fmt("__tot", tipo)} & "</b>" & __chip & "</div></div></div>"
"""


def w_donut(titulo, sub, coluna, medida, tipo, top=4):
    cor = "SWITCH ( TRUE (), " + ", ".join(f'[__k] = {i + 1}, "{c}"' for i, c in enumerate(CORES[:-1])) + f', "{CORES[-1]}" )'
    return f"""
VAR __t = FILTER ( ADDCOLUMNS ( VALUES ( {coluna} ), "__v", {medida} ), [__v] > 0 )
VAR __tot = SUMX ( __t, [__v] )
VAR __r = ADDCOLUMNS ( __t, "__k", RANKX ( __t, [__v], , DESC ) )
VAR __c = ADDCOLUMNS ( __r, "__p", [__v] / __tot * 100,
    "__o", VAR __kk = [__k] RETURN SUMX ( FILTER ( __r, [__k] < __kk ), [__v] ) / __tot * 100, "__cor", {cor} )
VAR __seg = CONCATENATEX ( __c,
    "<circle class='sg' r='15.9155' cx='21' cy='21' fill='none' stroke='" & [__cor] & "' stroke-width='5' stroke-linecap='round' stroke-dasharray='"
        & FORMAT ( MAX ( [__p] - 3.2, 0.2 ), "0.00", "en-US" ) & " " & FORMAT ( 100 - MAX ( [__p] - 3.2, 0.2 ), "0.00", "en-US" )
        & "' stroke-dashoffset='" & FORMAT ( 25 - [__o] - 1.6, "0.00", "en-US" ) & "' style='animation-delay:" & [__k] * 120 & "ms'/>", "", [__k], ASC )
VAR __lider = MAXX ( FILTER ( __c, [__k] = 1 ), [__p] )
VAR __nlider = MAXX ( FILTER ( __c, [__k] = 1 ), {txt(coluna)} )
VAR __leg = CONCATENATEX ( TOPN ( {top}, __c, [__k], ASC ),
    "<div style='animation-delay:" & 300 + [__k] * 90 & "ms'><i style='background:" & [__cor] & "'></i><b>" & FORMAT ( [__p] / 100, "0%", "pt-BR" )
        & "</b><span>" & {txt(coluna)} & "</span><em>" & {fmt("[__v]", tipo)} & "</em></div>", "", [__k], ASC )
RETURN
    "<div class='root'>" & {cab(titulo, sub)}
        & "<div class='dn'><div class='dw'><svg viewBox='0 0 42 42'><circle r='15.9155' cx='21' cy='21' fill='none' stroke='#F1F1EF' stroke-width='5'/>" & __seg & "</svg>"
        & "<div class='ct'><b>" & FORMAT ( __lider / 100, "0%", "pt-BR" ) & "</b><span>" & __nlider & "</span></div></div>"
        & "<div class='lgd'>" & __leg & "</div></div></div>"
"""


def w_dist(titulo, sub, coluna, medida, tipo, top=4):
    return f"""
VAR __all = FILTER ( ADDCOLUMNS ( VALUES ( {coluna} ), "__v", {medida} ), NOT ISBLANK ( [__v] ) && [__v] > 0 )
VAR __tot = SUMX ( __all, [__v] )
VAR __t = TOPN ( {top}, __all, [__v], DESC )
VAR __mx = MAXX ( __t, [__v] )
VAR __rows = CONCATENATEX ( __t,
    VAR __k = RANKX ( __t, [__v], , DESC )
    RETURN "<div class='dr' style='animation-delay:" & __k * 70 & "ms'><span>" & {txt(coluna)} & "</span><div class='tk'><div class='fl' style='width:"
        & FORMAT ( DIVIDE ( [__v], __mx ) * 100, "0.0", "en-US" ) & "%;animation-delay:" & 150 + __k * 70 & "ms;opacity:" & IF ( __k <= 2, "1", ".55" ) & "'></div></div><b>"
        & {fmt("[__v]", tipo)} & "</b><em>" & FORMAT ( DIVIDE ( [__v], __tot ), "0%", "pt-BR" ) & "</em></div>",
    "", [__v], DESC )
RETURN "<div class='root'>" & {cab(titulo, sub)} & "<div class='ds'>" & __rows & "</div></div>"
"""


def w_lista(titulo, sub, tabela, ordem, nome, detalhe, meio, chip, top=3, avatar=True, extra_cab='""'):
    """tabela: DAX com colunas; nome/detalhe/meio: DAX texto por linha; chip: DAX -> (classe|texto)."""
    av = f"\"<div class='av'>\" & {iniciais(nome)} & \"</div>\"" if avatar else "\"<div class='av'>\" & [__k] & \"</div>\""
    return f"""
VAR __base = {tabela}
VAR __t = TOPN ( {top}, __base, {ordem}, DESC )
VAR __media = AVERAGEX ( __base, {ordem} )
VAR __rows = CONCATENATEX ( ADDCOLUMNS ( __t, "__k", RANKX ( __t, {ordem}, , DESC ) ),
    VAR __ch = {chip}
    RETURN "<div class='lr' style='animation-delay:" & [__k] * 80 & "ms'>" & {av} & "<div class='nm'><div>" & {txt(nome)} & "</div><small>" & {detalhe} & "</small></div>"
        & "<div class='md'>" & {meio} & "</div><span class='ch " & LEFT ( __ch, 1 ) & "'>" & MID ( __ch, 3, 40 ) & "</span></div>",
    "", {ordem}, DESC )
RETURN "<div class='root'>" & {cab(titulo, sub, extra_cab)} & "<div class='ls'>" & __rows & "</div></div>"
"""


def w_cat(titulo, sub, coluna, ordem_col, medida, tipo, rotulo=None):
    """Colunas por categoria (ex.: dia da semana) com valor em cima."""
    rot = rotulo or f"LEFT ( {coluna}, 3 )"
    base = f"VALUES ( {coluna} )" if ordem_col == coluna else f"SUMMARIZE ( {coluna.split('[')[0]}, {ordem_col}, {coluna} )"
    return f"""
VAR __t = FILTER ( ADDCOLUMNS ( {base}, "__v", {medida} ), NOT ISBLANK ( [__v] ) && NOT ISBLANK ( {coluna} ) )
VAR __mx = MAXX ( __t, [__v] )
VAR __cols = CONCATENATEX ( __t,
    VAR __k = RANKX ( __t, {ordem_col}, , ASC )
    RETURN "<div class='cq' style='animation-delay:" & __k * 70 & "ms'><span class='v'>" & {fmt("[__v]", tipo)} & "</span><div class='bar' style='height:"
        & FORMAT ( DIVIDE ( [__v], __mx ) * 72 + 6, "0.0", "en-US" ) & "%;animation-delay:" & __k * 70 & "ms'><i class='b'></i><i class='a' style='flex:1'></i></div><span class='n'>" & {rot} & "</span></div>",
    "", {ordem_col}, ASC )
RETURN "<div class='root'>" & {cab(titulo, sub)} & "<div class='cc'>" & __cols & "</div></div>"
"""


def w_tabela(titulo, sub, tabela, ordem, colunas, top=3):
    """colunas: (cabeçalho, DAX html da célula, classe)"""
    th = "".join(f"<th class='{c}'>{h}</th>" for h, _, c in colunas)
    tds = " & ".join(f"\"<td class='{c}'>\" & {d} & \"</td>\"" for _, d, c in colunas)
    return f"""
VAR __t = TOPN ( {top}, {tabela}, {ordem}, DESC )
VAR __rows = CONCATENATEX ( ADDCOLUMNS ( __t, "__k", RANKX ( __t, {ordem}, , DESC, Dense ) ),
    "<tr style='animation-delay:" & [__k] * 60 & "ms'>" & {tds} & "</tr>", "", {ordem}, DESC )
RETURN "<div class='root'>" & {cab(titulo, sub)} & "<table class='tb'><tr>{th}</tr>" & __rows & "</table></div>"
"""


def chip_media(expr, inverso=False):
    """Chip relativo à média da lista: Acima / Na média / Abaixo."""
    bom, ruim = ("g", "o") if not inverso else ("o", "g")
    return (f'VAR __x = {expr} RETURN IF ( __x >= __media * 1.1, "{bom}|' + ("Acima" if not inverso else "Acima") + '", '
            f'IF ( __x >= __media * 0.9, "n|Na média", "{ruim}|Abaixo" ) )')


def chip_status(col, mapa):
    casos = ", ".join(f'"{k}", "{v}|{k}"' for k, v in mapa.items())
    return f'SWITCH ( {col}, {casos}, "n|" & {col} )'


# ===================================================================== conteúdo das páginas
def sub_txt(rot, med, tipo, depois=""):
    return (f'"{rot} " & ' if rot else "") + fmt(med, tipo) + (f' & "{depois}"' if depois else "")

VENDAS_CANC = 'CALCULATE ( SUM ( fato_vendas[valor_total] ), fato_vendas[status] <> "Faturado" )'
NO_PRAZO = "CALCULATE ( [Entregas Concluídas], fato_entregas[no_prazo] = 1 )"
ATRASADAS = "CALCULATE ( [Entregas Concluídas], fato_entregas[no_prazo] = 0 )"

TAB_PEDIDOS = ('ADDCOLUMNS ( SUMMARIZE ( fato_vendas, fato_vendas[pedido_id], dim_data[data], dim_cliente[cliente], dim_vendedor[vendedor], fato_vendas[status] ), '
               '"__v", CALCULATE ( SUM ( fato_vendas[valor_total] ) ), "__o", INT ( dim_data[data] ) * 100000 + VALUE ( RIGHT ( fato_vendas[pedido_id], 6 ) ) )')
COLS_PEDIDOS = [
    ("Pedido", txt("fato_vendas[pedido_id]"), "m"),
    ("Cliente", f"\"<div class='p'><div class='av'>\" & {iniciais('dim_cliente[cliente]')} & \"</div>\" & {txt('dim_cliente[cliente]')} & \"</div>\"", ""),
    ("Vendedor", txt("dim_vendedor[vendedor]"), "m"),
    ("Data", 'FORMAT ( dim_data[data], "dd/mm/yyyy" )', "m"),
    ("Valor", fmt("[__v]", "brl"), "r"),
    ("Status", "\"<span class='ch \" & SWITCH ( fato_vendas[status], \"Faturado\", \"g\", \"Cancelado\", \"r\", \"o\" ) & \"'>\" & fato_vendas[status] & \"</span>\"", ""),
]


def pagina_vendas(pref, geral=False):
    return {
        f"Html {pref} Colunas": w_colunas("Receita diária", "Faturado e cancelado/devolvido por dia", "[Receita]", VENDAS_CANC, "Faturado", "Cancelado/devolvido", "brl"),
        f"Html {pref} Donut": w_donut("Receita por canal", "Participação de cada canal de venda", "fato_vendas[canal]", "[Receita]", "brl"),
        f"Html {pref} Lista": w_lista("Top vendedores", "Receita faturada no período",
            'ADDCOLUMNS ( VALUES ( dim_vendedor[vendedor] ), "__v", [Receita], "__s", [Pedidos] )', "[__v]",
            "dim_vendedor[vendedor]", '[__s] & " pedidos"', fmt("[__v]", "brl"), chip_media("[__v]")),
        f"Html {pref} Semana": w_cat("Receita por dia da semana", "Média do período", "dim_data[dia_semana]", "dim_data[dia_semana_num]", "[Receita]", "num"),
        f"Html {pref} Dist": w_dist("Receita por categoria", "Ranking de categorias de produto", "dim_produto[categoria]", "[Receita]", "brl"),
        f"Html {pref} Tabela": w_tabela("Últimos pedidos", "Pedidos mais recentes do período", TAB_PEDIDOS, "[__o]", COLS_PEDIDOS),
        f"Html {pref} Extra": (w_dist("Despesa por centro de custo", "Financeiro · realizado", "fato_financeiro[centro_custo]", "[Despesa Realizada]", "brl")
                               if geral else
                               w_lista("Top clientes", "Clientes com maior receita",
                                       'ADDCOLUMNS ( VALUES ( dim_cliente[cliente] ), "__v", [Receita], "__s", [Pedidos] )', "[__v]",
                                       "dim_cliente[cliente]", '[__s] & " pedidos"', fmt("[__v]", "brl"), chip_media("[__v]"), top=3)),
    }


MEDIDAS = {}
# ---------------- Visão geral
MEDIDAS["Html Geral KPIs"] = w_kpis([
    ("Receita · Vendas", "trend", "[Receita]", "brl", False, sub_txt("Ticket médio", "[Ticket Médio]", "brl")),
    ("Entregas no prazo · Logística", "clock", "[% No Prazo]", "pct", False, sub_txt("de", "[Entregas Concluídas]", "int", " concluídas")),
    ("Resultado · Financeiro", "coins", "[Resultado]", "brl", False, sub_txt("Margem", "[Margem %]", "pct")),
    ("Headcount · RH", "users", "[Headcount]", "int", False, sub_txt("Turnover", "[Turnover %]", "pct")),
    ("Leads · Marketing", "target", "[Total de Leads]", "int", False, sub_txt("CPL", "[CPL]", "brl")),
])
MEDIDAS.update(pagina_vendas("Geral", geral=True))
# ---------------- Vendas
MEDIDAS["Html Vendas KPIs"] = w_kpis([
    ("Receita faturada", "trend", "[Receita]", "brl", False, sub_txt("Média diária", "DIVIDE ( [Receita], COUNTROWS ( FILTER ( VALUES ( dim_data[data] ), [Receita] > 0 ) ) )", "brl")),
    ("Pedidos", "box", "[Pedidos]", "int", False, sub_txt("", "[Itens Vendidos]", "int", " itens vendidos")),
    ("Ticket médio", "ticket", "[Ticket Médio]", "brl", False, '"por pedido faturado"'),
    ("Taxa de cancelamento", "x", "[Taxa de Cancelamento]", "pct", True, '"dos pedidos do período"'),
])
MEDIDAS.update(pagina_vendas("Vendas"))
# ---------------- Logística
MEDIDAS["Html Logistica KPIs"] = w_kpis([
    ("Entregas", "logistica", "[Entregas]", "int", False, sub_txt("", "[Em Trânsito] + 0", "int", " em trânsito")),
    ("Entregas no prazo", "clock", "[% No Prazo]", "pct", False, sub_txt("", "[Entregas Concluídas]", "int", " concluídas")),
    ("Atraso médio", "alert", "[Atraso Médio (dias)]", "dec1", True, '"dias, entregas atrasadas"'),
    ("Custo de frete", "money", "[Custo Frete]", "brl", True, sub_txt("", "[Frete % Receita]", "pct", " da receita")),
])
MEDIDAS["Html Logistica Colunas"] = w_colunas("Entregas diárias", "Concluídas no prazo e com atraso, por data de envio", NO_PRAZO, ATRASADAS, "No prazo", "Com atraso", "int")
MEDIDAS["Html Logistica Donut"] = w_donut("Status das entregas", "Distribuição por situação", "fato_entregas[status_entrega]", "[Entregas]", "int")
MEDIDAS["Html Logistica Lista"] = w_lista("Transportadoras", "% de entregas no prazo",
    'ADDCOLUMNS ( VALUES ( fato_entregas[transportadora] ), "__v", [% No Prazo], "__s", [Entregas] )', "[__v]",
    "fato_entregas[transportadora]", '[__s] & " entregas"', fmt("[__v]", "pct"),
    'IF ( [__v] >= 0.8, "g|Bom", IF ( [__v] >= 0.7, "o|Atenção", "r|Crítico" ) )')
MEDIDAS["Html Logistica Semana"] = w_cat("No prazo por dia da semana", "Dia do envio", "dim_data[dia_semana]", "dim_data[dia_semana_num]", "[% No Prazo]", "pct0")
MEDIDAS["Html Logistica Dist"] = w_dist("Entregas por UF de destino", "Top estados", "fato_entregas[uf_destino]", "[Entregas]", "int")
MEDIDAS["Html Logistica Tabela"] = w_tabela("Entregas com atraso", "Envios mais recentes entregues fora do prazo",
    'ADDCOLUMNS ( SUMMARIZE ( FILTER ( fato_entregas, fato_entregas[dias_atraso] > 0 ), fato_entregas[entrega_id], fato_entregas[pedido_id], fato_entregas[transportadora], '
    'fato_entregas[uf_destino], dim_data[data], fato_entregas[dias_atraso] ), "__o", INT ( dim_data[data] ) * 100000 + VALUE ( RIGHT ( fato_entregas[entrega_id], 5 ) ) )', "[__o]", [
        ("Entrega", txt("fato_entregas[entrega_id]"), "m"), ("Pedido", txt("fato_entregas[pedido_id]"), "m"),
        ("Transportadora", txt("fato_entregas[transportadora]"), ""), ("UF", "fato_entregas[uf_destino]", "m"),
        ("Envio", 'FORMAT ( dim_data[data], "dd/mm/yyyy" )', "m"),
        ("Atraso", "\"<span class='ch \" & IF ( fato_entregas[dias_atraso] >= 5, \"r\", IF ( fato_entregas[dias_atraso] >= 2, \"o\", \"n\" ) ) & \"'>\" & fato_entregas[dias_atraso] & IF ( fato_entregas[dias_atraso] = 1, \" dia\", \" dias\" ) & \"</span>\"", "")])
MEDIDAS["Html Logistica Extra"] = w_dist("Custo de frete por transportadora", "Valor total de frete", "fato_entregas[transportadora]", "[Custo Frete]", "brl")
# ---------------- Financeiro
FIN_STATUS = {"Pago": "g", "Pendente": "o", "Atrasado": "r"}
MEDIDAS["Html Financeiro KPIs"] = w_kpis([
    ("Receita realizada", "trend", "[Receita Realizada]", "brl", False, '"lançamentos de receita"'),
    ("Despesa realizada", "money", "[Despesa Realizada]", "brl", True, sub_txt("Orçado", "[Despesa Orçada]", "brl")),
    ("Resultado", "coins", "[Resultado]", "brl", False, sub_txt("Margem", "[Margem %]", "pct")),
    ("Valor em atraso", "alert", "[Valor em Atraso]", "brl", True, sub_txt("Desvio do orçamento", "[Desvio Orçamento Despesa %]", "pct")),
])
MEDIDAS["Html Financeiro Colunas"] = w_colunas("Receita x despesa", "Valores realizados por dia", "[Receita Realizada]", "[Despesa Realizada]", "Receita", "Despesa", "brl", modo="pair")
MEDIDAS["Html Financeiro Donut"] = w_donut("Despesa por categoria", "Composição das despesas realizadas", "fato_financeiro[categoria]", "[Despesa Realizada]", "brl")
MEDIDAS["Html Financeiro Lista"] = w_lista("Lançamentos por status", "Valor realizado por situação",
    'ADDCOLUMNS ( VALUES ( fato_financeiro[status] ), "__v", CALCULATE ( SUM ( fato_financeiro[valor_realizado] ) ), "__s", CALCULATE ( COUNTROWS ( fato_financeiro ) ) )', "[__v]",
    "fato_financeiro[status]", '[__s] & " lançamentos"', fmt("[__v]", "brl"), chip_status("fato_financeiro[status]", FIN_STATUS), top=3, avatar=False)
MEDIDAS["Html Financeiro Semana"] = w_cat("Despesa por dia da semana", "Data do lançamento", "dim_data[dia_semana]", "dim_data[dia_semana_num]", "[Despesa Realizada]", "num")
MEDIDAS["Html Financeiro Dist"] = w_dist("Despesa por centro de custo", "Ranking de centros de custo", "fato_financeiro[centro_custo]", "[Despesa Realizada]", "brl")
MEDIDAS["Html Financeiro Tabela"] = w_tabela("Pendentes e em atraso", "Lançamentos mais recentes ainda não pagos",
    'ADDCOLUMNS ( SUMMARIZE ( FILTER ( fato_financeiro, fato_financeiro[status] <> "Pago" ), dim_data[data], fato_financeiro[tipo], fato_financeiro[centro_custo], '
    'fato_financeiro[categoria], fato_financeiro[forma_pagamento], fato_financeiro[status] ), "__v", CALCULATE ( SUM ( fato_financeiro[valor_realizado] ) ), '
    '"__o", INT ( dim_data[data] ) * 1000000 + CALCULATE ( SUM ( fato_financeiro[valor_realizado] ) ) / 1000 )', "[__o]", [
        ("Data", 'FORMAT ( dim_data[data], "dd/mm/yyyy" )', "m"), ("Tipo", "fato_financeiro[tipo]", "m"),
        ("Centro de custo", txt("fato_financeiro[centro_custo]"), ""), ("Categoria", txt("fato_financeiro[categoria]"), "m"),
        ("Pagamento", txt("fato_financeiro[forma_pagamento]"), "m"), ("Valor", fmt("[__v]", "brl"), "r"),
        ("Status", "\"<span class='ch \" & IF ( fato_financeiro[status] = \"Atrasado\", \"r\", \"o\" ) & \"'>\" & fato_financeiro[status] & \"</span>\"", "")])
MEDIDAS["Html Financeiro Extra"] = w_dist("Despesa por forma de pagamento", "Valor realizado", "fato_financeiro[forma_pagamento]", "[Despesa Realizada]", "brl")
# ---------------- RH
MEDIDAS["Html RH KPIs"] = w_kpis([
    ("Headcount", "users", "[Headcount]", "int", False, sub_txt("", "[Admissões]", "int", " admissões no período")),
    ("Folha mensal", "money", "[Folha Mensal]", "brl", True, '"salários do último mês"'),
    ("Turnover", "rh", "[Turnover %]", "pct", True, sub_txt("", "[Desligamentos]", "int", " desligamentos")),
    ("Nota média", "star", "[Nota Média Avaliação]", "dec2", False, sub_txt("", "[Horas Extras]", "int", " horas extras")),
])
MEDIDAS["Html RH Colunas"] = w_colunas("Quadro de pessoal", "Headcount no fim de cada mês", "[Headcount]", None, "Headcount", "", "int", modo="single", grao="mes", ultimo=True)
MEDIDAS["Html RH Donut"] = w_donut("Headcount por departamento", "Distribuição do quadro atual", "fato_rh[departamento]", "[Headcount]", "int")
MEDIDAS["Html RH Lista"] = w_lista("Mais horas extras", "Colaboradores no período",
    'ADDCOLUMNS ( SUMMARIZE ( fato_rh, fato_rh[nome], fato_rh[cargo] ), "__v", CALCULATE ( SUM ( fato_rh[horas_extras] ) ) )', "[__v]",
    "fato_rh[nome]", txt("fato_rh[cargo]"), '[__v] & " h"', chip_media("[__v]", inverso=True))
MEDIDAS["Html RH Semana"] = w_cat("Faltas por departamento", "Total de faltas no período", "fato_rh[departamento]", "fato_rh[departamento]", "[Total de Faltas]", "int", rotulo="fato_rh[departamento]")
MEDIDAS["Html RH Dist"] = w_dist("Folha por departamento", "Salários do último mês", "fato_rh[departamento]", "[Folha Mensal]", "brl")
MEDIDAS["Html RH Tabela"] = w_tabela("Destaques da avaliação", "Maiores notas médias no período",
    'ADDCOLUMNS ( SUMMARIZE ( fato_rh, fato_rh[nome], fato_rh[cargo], fato_rh[departamento] ), "__v", CALCULATE ( AVERAGE ( fato_rh[nota_avaliacao] ) ), '
    '"__h", CALCULATE ( SUM ( fato_rh[horas_extras] ) ), "__f", CALCULATE ( SUM ( fato_rh[faltas] ) ), '
    '"__o", CALCULATE ( AVERAGE ( fato_rh[nota_avaliacao] ) ) * 100000 + CALCULATE ( SUM ( fato_rh[horas_extras] ) ) )', "[__o]", [
        ("Colaborador", f"\"<div class='p'><div class='av'>\" & {iniciais('fato_rh[nome]')} & \"</div>\" & {txt('fato_rh[nome]')} & \"</div>\"", ""),
        ("Cargo", txt("fato_rh[cargo]"), "m"), ("Departamento", txt("fato_rh[departamento]"), "m"),
        ("Horas extras", '[__h] & " h"', "r"), ("Faltas", "[__f]", "r"),
        ("Nota", "\"<span class='ch \" & IF ( [__v] >= 4.5, \"g\", IF ( [__v] >= 3.5, \"n\", \"o\" ) ) & \"'>\" & FORMAT ( [__v], \"0.0\", \"pt-BR\" ) & \"</span>\"", "")])
MEDIDAS["Html RH Extra"] = w_dist("Turnover por departamento", "Desligamentos sobre o quadro", "fato_rh[departamento]", "[Turnover %]", "pct")
# ---------------- Marketing
MEDIDAS["Html Marketing KPIs"] = w_kpis([
    ("Investimento", "money", "[Investimento Total]", "brl", False, '"em mídia paga"'),
    ("Leads", "target", "[Total de Leads]", "int", False, sub_txt("", "[Conversões]", "int", " conversões")),
    ("Custo por lead", "coins", "[CPL]", "brl", True, sub_txt("CTR", "[CTR %]", "pct")),
    ("ROAS", "trend", "[ROAS]", "dec2", False, sub_txt("Conversão", "[Taxa de Conversão %]", "pct")),
])
MEDIDAS["Html Marketing Colunas"] = w_colunas("Leads diários", "Convertidos e demais leads por dia", "[Conversões]", "[Total de Leads] - [Conversões]", "Convertidos", "Demais leads", "int")
MEDIDAS["Html Marketing Donut"] = w_donut("Investimento por canal", "Distribuição da verba de mídia", "dim_campanha[canal]", "[Investimento Total]", "brl")
MEDIDAS["Html Marketing Lista"] = w_lista("Canais", "Leads e custo por lead",
    'FILTER ( ADDCOLUMNS ( VALUES ( dim_campanha[canal] ), "__v", [Total de Leads], "__c", [CPL] ), NOT ISBLANK ( dim_campanha[canal] ) )', "[__v]",
    "dim_campanha[canal]", '"CPL " & ' + fmt("[__c]", "brl"), fmt("[__v]", "int") + ' & " leads"',
    'VAR __x = [__c] VAR __mc = AVERAGEX ( __base, [__c] ) RETURN IF ( __x <= __mc * 0.9, "g|Eficiente", IF ( __x <= __mc * 1.1, "n|Na média", "o|Caro" ) )', avatar=False)
MEDIDAS["Html Marketing Semana"] = w_cat("CTR por canal", "Cliques sobre impressões", "dim_campanha[canal]", "dim_campanha[canal]", "[CTR %]", "pct", rotulo="dim_campanha[canal]")
MEDIDAS["Html Marketing Dist"] = w_dist("Leads por região", "Origem geográfica", "fato_marketing[regiao]", "[Total de Leads]", "int")
MEDIDAS["Html Marketing Tabela"] = w_tabela("Campanhas", "Desempenho por campanha no período",
    'ADDCOLUMNS ( SUMMARIZE ( fato_marketing, dim_campanha[campanha], dim_campanha[canal] ), "__i", [Investimento Total], "__l", [Total de Leads], "__c", [Conversões], "__p", [CPL] )', "[__l]", [
        ("Campanha", txt("dim_campanha[campanha]"), ""), ("Canal", txt("dim_campanha[canal]"), "m"),
        ("Investimento", fmt("[__i]", "brl"), "r"), ("Leads", fmt("[__l]", "int"), "r"), ("Conversões", fmt("[__c]", "int"), "r"),
        ("CPL", "\"<span class='ch n'>\" & " + fmt("[__p]", "brl") + " & \"</span>\"", "r")], top=4)
MEDIDAS["Html Marketing Extra"] = w_dist("Conversões por canal", "Leads convertidos", "dim_campanha[canal]", "[Conversões]", "int")


# ---------------- barra lateral e cabeçalho (uma medida por página)
SIDE_ITENS = [("Visão geral", "home", 108), ("Vendas", "vendas", 184), ("Logística", "logistica", 226),
              ("Financeiro", "financeiro", 268), ("RH", "rh", 310), ("Marketing", "marketing", 352),
              ("Recebimentos", "mail", 428), ("Insights", "bulb", 470)]
SIDE_H = ALT
SUB = {"Visão geral": "Resumo das cinco áreas da Aurora", "Vendas": "Receita, pedidos, canais e equipe comercial",
       "Logística": "Entregas, prazos e transportadoras", "Financeiro": "Receitas, despesas, orçamento e pendências",
       "RH": "Quadro de pessoal, folha e avaliação", "Marketing": "Investimento, leads e campanhas",
       "Recebimentos": "Arquivos dos setores por e-mail e confirmação pela gerência",
       "Insights": "Alertas por setor a partir das planilhas enviadas e mensagem ao gestor"}
DATA_REF = ('VAR __dk = CALCULATE ( MAX ( fato_vendas[data_key] ), REMOVEFILTERS () ) '
            'VAR __dt = DATE ( INT ( __dk / 10000 ), MOD ( INT ( __dk / 100 ), 100 ), MOD ( __dk, 100 ) )')


def pct_alt(px): return f"{px / SIDE_H * 100:.3f}%"


def w_sidebar(ativa):
    itens = []
    for i, (nome, ic, top) in enumerate(SIDE_ITENS):
        on = " on" if nome == ativa else ""
        itens.append(f"<div class='it{on}' style='top:{pct_alt(top)};height:{pct_alt(36)};animation-delay:{i * 50}ms'>{icone(ic, 17)}<span>{nome}</span>"
                     + ("" if nome == "Visão geral" else "<span class='cv'>›</span>") + "</div>")
    return f"""
{DATA_REF}
VAR __meses = CALCULATE ( COUNTROWS ( SUMMARIZE ( fato_vendas, dim_data[ano_mes] ) ), REMOVEFILTERS () )
RETURN "<div class='sb2'><div class='lo'><i>A</i><div>Aurora<small>Data Hub</small></div></div>"
    & "<div class='sc' style='top:{pct_alt(86)}'>GERAL</div><div class='sc' style='top:{pct_alt(162)}'>ÁREAS</div><div class='sc' style='top:{pct_alt(406)}'>OPERAÇÃO</div>"
    & "{''.join(itens)}"
    & "<div class='up'><div><span>Meses carregados</span><b>" & __meses & "/12</b></div><div class='tk'><div class='fl' style='width:"
    & FORMAT ( MIN ( __meses / 12, 1 ) * 100, "0", "en-US" ) & "%'></div></div>"
    & "<small>Última carga: " & FORMAT ( __dt, "dd mmm yyyy", "pt-BR" ) & "</small></div>"
    & "<div class='us'><div class='av'>GA</div><div><b>Gerência</b><small>Aurora Data Hub</small></div></div></div>"
"""


def w_header(pagina):
    return f"""
{DATA_REF}
RETURN "<div class='hb'><div><h1>{pagina}</h1><p>{SUB[pagina]}</p></div>"
    & "<div class='pill'><span class='dt'></span>Atualizado · dados até " & FORMAT ( __dt, "mmm/yyyy", "pt-BR" ) & "</div></div>"
"""


# ---------------- Recebimentos (registros do Logic App: gold.fato_recebimentos / fato_mensagens)
# Competência atual = mês mais recente com e-mail registrado ou com dados carregados.
COMP_ATUAL = (DATA_REF + ' VAR __cu = MAXX ( { CALCULATE ( MAX ( fato_recebimentos[competencia] ), REMOVEFILTERS () ), '
              'FORMAT ( __dt, "yyyy-mm" ) }, [Value] ) '
              'VAR __cun = FORMAT ( DATE ( VALUE ( LEFT ( __cu, 4 ) ), VALUE ( RIGHT ( __cu, 2 ) ), 1 ), "mmm/yyyy", "pt-BR" )')
FATO_SETOR = {"vendas": "fato_vendas", "logistica": "fato_entregas", "financeiro": "fato_financeiro", "rh": "fato_rh", "marketing": "fato_marketing"}


def dados_setor(setor, comp):
    """Linhas carregadas no fato do setor para a competência (AAAA-MM)."""
    casos = ", ".join(f'"{k}", CALCULATE ( COUNTROWS ( {t} ), REMOVEFILTERS (), dim_data[ano_mes] = {comp} )' for k, t in FATO_SETOR.items())
    return f"SWITCH ( {setor}, {casos}, BLANK () )"


ICONE_SETOR = "SWITCH ( __s, " + ", ".join(f'"{k}", "{icone(k)}"' for k in FATO_SETOR) + f', "{icone("users")}" )'
REC_COMP = "REMOVEFILTERS ( dim_data ), fato_recebimentos[competencia] = __cu"
SETORES_OK = ('VAR __cm = CALCULATE ( MAX ( fato_recebimentos[competencia] ), REMOVEFILTERS () ) '
              'RETURN COUNTROWS ( FILTER ( VALUES ( dim_setor[setor] ), CALCULATE ( COUNTROWS ( fato_recebimentos ), REMOVEFILTERS ( dim_data ), '
              'fato_recebimentos[competencia] = __cm, fato_recebimentos[status] <> "invalido" ) > 0 ) )')

MEDIDAS["Html Recebimentos KPIs"] = w_kpis([
    ("Setores que enviaram", "check", SETORES_OK, "int", None, '"de " & COUNTROWS ( dim_setor ) & " na competência mais recente"'),
    ("E-mails recebidos", "mail", "COUNTROWS ( fato_recebimentos )", "int", None, sub_txt("", "SUM ( fato_recebimentos[qtd_anexos_validos] )", "int", " anexos processados")),
    ("A conferir", "alert", "[Recebimentos pendentes]", "int", None, '"aguardando a confirmação da gerência"'),
    ("Tempo até confirmar", "clock", "[Horas até confirmar]", "dec1", None, '"horas, da chegada à confirmação"'),
    ("Mensagens enviadas", "send", "COUNTROWS ( fato_mensagens )", "int", None,
     sub_txt("", 'CALCULATE ( COUNTROWS ( fato_mensagens ), fato_mensagens[status] <> "enviado" ) + 0', "int", " com falha")),
])

# Detalhe do e-mail selecionado na caixa de entrada (tabela nativa). A parte de baixo do cartão fica livre para o
# campo "Editar mensagem" (segmentação de entrada) e o botão "Confirmar e enviar mensagem" (função de dados udf_aurora).
OK_SVG = "<svg viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'><path d='M5 12l5 5 9-10'/></svg>"
MEDIDAS["Html Recebimentos Detalhe"] = f"""
VAR __um = HASONEVALUE ( fato_recebimentos[recebimento_id] )
VAR __s = SELECTEDVALUE ( fato_recebimentos[setor] )
VAR __nome = COALESCE ( LOOKUPVALUE ( dim_setor[nome_setor], dim_setor[setor], __s ), __s )
VAR __assunto = SELECTEDVALUE ( fato_recebimentos[assunto] )
VAR __rec = SELECTEDVALUE ( fato_recebimentos[recebido_em] )
VAR __proc = SELECTEDVALUE ( fato_recebimentos[processado_em] )
VAR __comp = SELECTEDVALUE ( fato_recebimentos[competencia] )
VAR __arq = SELECTEDVALUE ( fato_recebimentos[anexos_validos] )
VAR __inv = SUM ( fato_recebimentos[qtd_anexos_invalidos] )
VAR __linhas = {dados_setor("__s", "__comp")}
VAR __conf = CALCULATE ( MIN ( confirmacoes[confirmado_em] ) )
VAR __enviada = CALCULATE ( MAX ( confirmacoes[mensagem] ) )
VAR __compn = IF ( LEN ( __comp ) = 7, FORMAT ( DATE ( VALUE ( LEFT ( __comp, 4 ) ), VALUE ( RIGHT ( __comp, 2 ) ), 1 ), "mmmm/yyyy", "pt-BR" ) )
VAR __passo = "<div class='st' style='animation-delay:"
VAR __tl =
    __passo & "150ms'><div class='dot'>{OK_SVG}</div><div><b>E-mail recebido</b><small>Pasta aurora do Outlook · gatilho do Logic App</small></div><time>" & FORMAT ( __rec, "dd/mm · hh:nn" ) & "</time></div>"
    & __passo & "230ms'><div class='dot'>{OK_SVG}</div><div><b>Anexo salvo no Data Lake</b><small>entrada-email/" & __s & "/" & {txt("__arq")} & "</small></div><time>" & FORMAT ( __proc, "dd/mm · hh:nn" ) & "</time></div>"
    & IF ( __linhas > 0,
        __passo & "310ms'><div class='dot'>{OK_SVG}</div><div><b>Dados carregados no painel</b><small>pl_aurora_diario · " & FORMAT ( __linhas, "#,0", "pt-BR" ) & " linhas de " & __compn & "</small></div><time>✓</time></div>",
        "<div class='st wt' style='animation-delay:310ms'><div class='dot'></div><div><b>Dados carregados no painel</b><small>aguardando a próxima carga diária</small></div><time>—</time></div>" )
    & IF ( ISBLANK ( __conf ),
        "<div class='st wt' style='animation-delay:390ms'><div class='dot'></div><div><b>Confirmação da gerência</b><small>Confira os dados e envie a mensagem ao setor</small></div><time>—</time></div>",
        __passo & "390ms'><div class='dot'>{OK_SVG}</div><div><b>Confirmado pela gerência</b><small>Mensagem enviada ao setor por e-mail</small></div><time>" & FORMAT ( __conf, "dd/mm · hh:nn" ) & "</time></div>" )
VAR __texto = IF ( ISBLANK ( __conf ), [Rascunho mensagem], __enviada )
RETURN
    "<div class='root'>" & {cab("Detalhe do recebimento", "E-mail selecionado na caixa de entrada")}
    & IF ( NOT __um,
        "<div class='vz'><div class='ic'>{icone("mail")}</div><div><b>Selecione um e-mail na caixa de entrada</b><br>para ver a linha do tempo e confirmar o recebimento.</div></div>",
        "<div class='dt1'><div class='ic'>" & {ICONE_SETOR} & "</div><div><b>" & {txt("__assunto")} & "</b><small>Equipe de " & __nome & " · " & FORMAT ( __rec, "ddd, dd/mm/yyyy hh:nn", "pt-BR" ) & "</small></div>"
        & IF ( ISBLANK ( __conf ), "<span class='ch o'>A conferir</span>", "<span class='ch g'>Confirmado</span>" ) & "</div>"
        & "<div class='arq'><div class='x'>XLSX</div><div><b>" & COALESCE ( {txt("__arq")}, "sem anexo válido" ) & "</b><small>competência " & __compn & IF ( __linhas > 0, " · " & FORMAT ( __linhas, "#,0", "pt-BR" ) & " linhas" ) & "</small></div>"
        & IF ( __inv > 0, "<span class='ch r'>" & __inv & " recusado(s)</span>", "<span class='ch g'>válido</span>" ) & "</div>"
        & "<div class='sec'>LINHA DO TEMPO</div><div class='tl'>" & __tl & "</div>"
        & "<div class='sec'>MENSAGEM PARA O SETOR</div>"
        & "<div class='bb'><div class='rh'><span>Para: <b>Equipe de " & __nome & "</b> · RE: " & {txt("__assunto")} & "</span><span>"
        & IF ( ISBLANK ( __conf ), "Rascunho automático", "Enviada em " & FORMAT ( __conf, "dd/mm hh:nn" ) ) & "</span></div>" & {txt("__texto")} & "</div>"
        & IF ( ISBLANK ( __conf ),
            "<div class='ed'>EDITAR MENSAGEM <span>· opcional: em branco, o rascunho acima é enviado</span></div>",
            "<div class='ed' style='height:56px'>MENSAGEM JÁ ENVIADA <span>· um novo clique no botão não envia de novo</span></div>" ) )
    & "</div>"
"""

MEDIDAS["Html Recebimentos Grade"] = f"""
{COMP_ATUAL}
VAR __ano = IF ( HASONEVALUE ( dim_data[ano] ), VALUES ( dim_data[ano] ), YEAR ( __dt ) )
VAR __meses = ADDCOLUMNS ( GENERATESERIES ( 1, 12, 1 ), "__am", __ano & "-" & FORMAT ( [Value], "00" ) )
VAR __cab = "<span></span>" & CONCATENATEX ( __meses, "<span class='h'>" & FORMAT ( DATE ( __ano, [Value], 1 ), "mmm", "pt-BR" ) & "</span>", "", [Value], ASC )
VAR __linhas = CONCATENATEX ( SUMMARIZE ( dim_setor, dim_setor[setor], dim_setor[nome_setor], dim_setor[ordem] ),
    VAR __o = dim_setor[ordem]
    RETURN "<span class='r'>" & dim_setor[nome_setor] & "</span>" & CONCATENATEX ( __meses,
        VAR __am = [__am]
        VAR __log = CALCULATE ( COUNTROWS ( fato_recebimentos ), REMOVEFILTERS ( dim_data ), fato_recebimentos[competencia] = __am, fato_recebimentos[status] <> "invalido" )
        VAR __dados = {dados_setor("dim_setor[setor]", "__am")}
        VAR __cl = IF ( __log > 0, "g", IF ( __am > __cu, "f", IF ( __dados > 0, "n", "o" ) ) )
        RETURN "<i class='" & __cl & "' style='animation-delay:" & ( __o * 40 + [Value] * 15 ) & "ms' title='" & __am & "'>"
            & SWITCH ( __cl, "g", "✓", "n", "•", "o", "!", "" ) & "</i>",
        "", [Value], ASC ),
    "", dim_setor[ordem], ASC )
RETURN
    "<div class='root'>" & {cab("Envios por competência", "Quem mandou o arquivo de cada mês", "\"<span class='ch n' style='margin-left:auto;margin-right:8px'>\" & __ano & \"</span>\"")}
        & "<div class='gd'>" & __cab & __linhas & "</div>"
        & "<div class='lgx'><span style='--c:#18181B'>✓ recebido por e-mail</span><span style='--c:#D6D6D2'>• carregado sem registro</span>"
        & "<span style='--c:#FEF3E2'>! pendente</span></div></div>"
"""

# ---------------- Insights (gold.insights: um indicador por setor × competência; envio ao gestor pelo botão)
INS_CM = "VAR __cm = MAX ( insights[competencia] ) RETURN "
MEDIDAS["Html Insights KPIs"] = w_kpis([
    ("Alertas no mês", "alert", INS_CM + 'CALCULATE ( COUNTROWS ( insights ), insights[situacao] = "alerta", insights[competencia] = __cm ) + 0', "int", None,
     '"indicadores piores que a base na competência mais recente"'),
    ("Setores com alerta", "users", INS_CM + 'CALCULATE ( DISTINCTCOUNT ( insights[setor] ), insights[situacao] = "alerta", insights[competencia] = __cm ) + 0', "int", None,
     '"de " & COUNTROWS ( dim_setor ) & " setores"'),
    ("A enviar", "send", INS_CM + 'COUNTROWS ( FILTER ( CALCULATETABLE ( SUMMARIZE ( insights, insights[setor], insights[competencia] ), insights[competencia] = __cm ), ISBLANK ( [Insights enviado em] ) ) ) + 0',
     "int", None, '"análises da competência mais recente sem envio"'),
    ("Enviados aos gestores", "mail", "COUNTROWS ( insights_envios ) + 0", "int", None, '"mensagens de insights enviadas"'),
    ("Destaques positivos", "check", INS_CM + 'CALCULATE ( COUNTROWS ( insights ), insights[situacao] = "ok", insights[competencia] = __cm ) + 0', "int", None,
     '"indicadores melhores que a base"'),
])

MEDIDAS["Html Insights Grade"] = f"""
{COMP_ATUAL}
VAR __ano = IF ( HASONEVALUE ( dim_data[ano] ), VALUES ( dim_data[ano] ), YEAR ( __dt ) )
VAR __meses = ADDCOLUMNS ( GENERATESERIES ( 1, 12, 1 ), "__am", __ano & "-" & FORMAT ( [Value], "00" ) )
VAR __cab = "<span></span>" & CONCATENATEX ( __meses, "<span class='h'>" & FORMAT ( DATE ( __ano, [Value], 1 ), "mmm", "pt-BR" ) & "</span>", "", [Value], ASC )
VAR __linhas = CONCATENATEX ( SUMMARIZE ( dim_setor, dim_setor[setor], dim_setor[nome_setor], dim_setor[ordem] ),
    VAR __o = dim_setor[ordem]
    RETURN "<span class='r'>" & dim_setor[nome_setor] & "</span>" & CONCATENATEX ( __meses,
        VAR __am = [__am]
        VAR __n = CALCULATE ( COUNTROWS ( insights ), REMOVEFILTERS ( dim_data ), insights[competencia] = __am )
        VAR __al = CALCULATE ( COUNTROWS ( insights ), REMOVEFILTERS ( dim_data ), insights[competencia] = __am, insights[situacao] = "alerta" ) + 0
        VAR __cl = IF ( ISBLANK ( __n ), "f", IF ( __al = 0, "g", "o" ) )
        RETURN "<i class='" & __cl & "' style='animation-delay:" & ( __o * 40 + [Value] * 15 ) & "ms' title='" & __am & "'>"
            & SWITCH ( __cl, "g", "✓", "o", __al, "" ) & "</i>",
        "", [Value], ASC ),
    "", dim_setor[ordem], ASC )
RETURN
    "<div class='root'>" & {cab("Alertas por competência", "Indicadores fora do esperado em cada planilha", "\"<span class='ch n' style='margin-left:auto;margin-right:8px'>\" & __ano & \"</span>\"")}
        & "<div class='gd'>" & __cab & __linhas & "</div>"
        & "<div class='lgx'><span style='--c:#18181B'>✓ sem alertas</span><span style='--c:#FEF3E2'>nº de alertas</span>"
        & "<span style='--c:#F6F6F4'>sem análise (primeiro mês ou sem dados)</span></div></div>"
"""

MEDIDAS["Html Insights Detalhe"] = f"""
VAR __um = HASONEVALUE ( insights[setor] ) && HASONEVALUE ( insights[competencia] )
VAR __s = SELECTEDVALUE ( insights[setor] )
VAR __c = SELECTEDVALUE ( insights[competencia] )
VAR __nome = COALESCE ( LOOKUPVALUE ( dim_setor[nome_setor], dim_setor[setor], __s ), __s )
VAR __mes = IF ( LEN ( __c ) = 7, FORMAT ( DATE ( VALUE ( LEFT ( __c, 4 ) ), VALUE ( RIGHT ( __c, 2 ) ), 1 ), "mmmm/yyyy", "pt-BR" ) )
VAR __rec = CALCULATE ( MAX ( fato_recebimentos[recebido_em] ), REMOVEFILTERS (), fato_recebimentos[setor] = __s, fato_recebimentos[competencia] = __c )
VAR __arq = CALCULATE ( MAX ( fato_recebimentos[anexos_validos] ), REMOVEFILTERS (), fato_recebimentos[setor] = __s, fato_recebimentos[competencia] = __c )
VAR __assunto = CALCULATE ( MAX ( fato_recebimentos[assunto] ), REMOVEFILTERS (), fato_recebimentos[setor] = __s, fato_recebimentos[competencia] = __c )
VAR __al = [Alertas]
VAR __env = [Insights enviado em]
VAR __enviada = CALCULATE ( MAX ( insights_envios[mensagem] ), TREATAS ( VALUES ( insights[setor] ), insights_envios[setor] ), TREATAS ( VALUES ( insights[competencia] ), insights_envios[competencia] ) )
VAR __lista = CONCATENATEX ( insights,
    "<div class='in' style='animation-delay:" & ( 120 + insights[ordem] * 80 ) & "ms'><div class='dot" & IF ( insights[situacao] = "alerta", " o'>!", "'>{OK_SVG}" ) & "</div>"
    & "<div><b>" & insights[indicador] & "</b><small>" & {txt('MID ( insights[texto], FIND ( " ", insights[texto] ) + 1, 500 )')} & "</small></div></div>",
    "", insights[ordem], ASC )
VAR __texto = IF ( ISBLANK ( __env ), [Rascunho insights], __enviada )
RETURN
    "<div class='root'>" & {cab("Análise do setor", "Indicadores da planilha comparados com a base")}
    & IF ( NOT __um,
        "<div class='vz'><div class='ic'>{icone("bulb")}</div><div><b>Selecione uma análise na lista</b><br>para ver os indicadores e a mensagem ao gestor.</div></div>",
        "<div class='dt1'><div class='ic'>" & {ICONE_SETOR} & "</div><div><b>" & __nome & " · " & __mes & "</b><small>"
        & IF ( ISBLANK ( __rec ), "Dados carregados no painel", {txt("__arq")} & " · recebida em " & FORMAT ( __rec, "dd/mm/yyyy hh:nn" ) ) & "</small></div>"
        & IF ( NOT ISBLANK ( __env ), "<span class='ch g'>Enviado</span>", IF ( __al > 0, "<span class='ch o'>" & __al & " alerta(s)</span>", "<span class='ch n'>Sem alertas</span>" ) ) & "</div>"
        & "<div class='sec'>INDICADORES</div><div class='ins'>" & __lista & "</div>"
        & "<div class='sec'>MENSAGEM PARA O GESTOR</div>"
        & "<div class='bb'><div class='rh'><span>Para: <b>Equipe de " & __nome & "</b>" & IF ( NOT ISBLANK ( __assunto ), " · RE: " & {txt("__assunto")} ) & "</span><span>"
        & IF ( ISBLANK ( __env ), "Rascunho automático", "Enviada em " & FORMAT ( __env, "dd/mm hh:nn" ) ) & "</span></div>" & {txt("__texto")} & "</div>"
        & IF ( ISBLANK ( __env ),
            "<div class='ed'>EDITAR MENSAGEM <span>· opcional: em branco, o rascunho acima é enviado</span></div>",
            "<div class='ed' style='height:56px'>MENSAGEM JÁ ENVIADA <span>· um novo clique no botão não envia de novo</span></div>" ) )
    & "</div>"
"""

SLUG = {"Visão geral": "Geral", "Vendas": "Vendas", "Logística": "Logistica", "Financeiro": "Financeiro", "RH": "RH", "Marketing": "Marketing",
        "Recebimentos": "Recebimentos", "Insights": "Insights"}
for p in ORDEM:
    MEDIDAS[f"Html Menu {SLUG[p]}"] = w_sidebar(p)
    MEDIDAS[f"Html Cabecalho {SLUG[p]}"] = w_header(p)

# ===================================================================== layout (px na página 1440x900)
X, W = 244, 1184
XR, WR = X + 776 + 12, 396
LAYOUT = {  # bloco -> (x, y, w, h, sem_moldura)
    "KPIs": (X, 76, W, 100, True),
    "Colunas": (X, 188, 776, 322, False),
    "Donut": (XR, 188, WR, 322, False),
    "Lista": (X, 522, 382, 182, False),
    "Semana": (X + 394, 522, 382, 182, False),
    "Dist": (XR, 522, WR, 182, False),
    "Tabela": (X, 716, 776, 172, False),
    "Extra": (XR, 716, WR, 172, False),
}
LAYOUT_PAGINA = {
    "Recebimentos": {
        "KPIs": (X, 76, W, 100, True),
        "Grade": (X, 664, 584, 224, False),
        "Detalhe": (840, 188, 588, 700, False),
    },
}
LAYOUT_PAGINA["Insights"] = {"KPIs": (X, 76, W, 100, True), "Grade": (X, 664, 584, 224, False), "Detalhe": (840, 188, 588, 700, False)}
# Ação do botão: função de dados fn_confirmar_recebimento do item udf_aurora (IDs: URL do item no Fabric, ou a lista de itens da API)
WORKSPACE_ID = "611163e5-064a-4888-ac97-d4b77230c0e2"
UDF_ID = "6c9c8967-1802-47ec-9fbc-936f2a7d5be4"

# Páginas de ação: lista nativa (clicar numa linha seleciona), campo de edição e botão que chama uma função de dados.
# Nomes fixos dos visuais: usados nas interações e no parâmetro "slicer" do botão.
LISTA_POS, EDITAR_POS, BOTAO_POS = (X, 188, 584, 464), (856, 780, 556, 44), (856, 832, 556, 42)
ACOES = {
    "Recebimentos": {
        "lista": "recCaixaEntrada", "editar": "recEditarMensagem", "botao": "recBotaoConfirmar",
        "titulo": ("Caixa de entrada", "Clique num e-mail para ver o detalhe e confirmar"),
        "campos": [("c", "dim_setor", "nome_setor", "Setor", 110), ("c", "fato_recebimentos", "competencia", "Competência", 88),
                   ("c", "fato_recebimentos", "recebido_em", "Recebido em", 116), ("c", "fato_recebimentos", "anexos_validos", "Arquivo", 150),
                   ("m", "_Medidas", "Situação gerência", "Situação", 90)],
        "ordem": ("fato_recebimentos", "recebido_em"),
        "texto": "Confirmar e enviar mensagem", "funcao": "fn_confirmar_recebimento",
        "parametros": [("recebimentoId", "Recebimento selecionado")],
        "detalhe": "Html Recebimentos Detalhe"},
    "Insights": {
        "lista": "insLista", "editar": "insEditarMensagem", "botao": "insBotaoEnviar",
        "titulo": ("Análises por setor", "Clique numa linha para ver os indicadores e enviar ao gestor"),
        "campos": [("c", "dim_setor", "nome_setor", "Setor", 130), ("c", "insights", "competencia", "Competência", 110),
                   ("m", "_Medidas", "Alertas", "Alertas", 90), ("m", "_Medidas", "Situação envio insights", "Situação", 120)],
        "ordem": ("insights", "competencia"),
        "texto": "Enviar ao gestor", "funcao": "fn_enviar_insights",
        "parametros": [("setor", "Insights setor selecionado"), ("competencia", "Insights competência selecionada")],
        "detalhe": "Html Insights Detalhe"},
}

# ===================================================================== tema
TEMA = {
    "name": "Aurora App",
    "dataColors": ["#18181B", "#71717A", "#A1A1AA", "#D4D4D8", "#3F3F46", "#52525B", "#E4E4E7", "#27272A"],
    "background": "#FFFFFF", "foreground": "#18181B", "tableAccent": "#18181B",
    "visualStyles": {
        "*": {"*": {
            "background": [{"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
            "border": [{"show": True, "color": {"solid": {"color": "#E7E7E4"}}, "radius": 14}],
            "dropShadow": [{"show": False}],
            "padding": [{"top": 14, "bottom": 12, "left": 16, "right": 16}],
            "visualHeader": [{"show": False}],
        }},
        "page": {"*": {"background": [{"color": {"solid": {"color": "#F1F1EF"}}, "transparency": 0}],
                       "outspace": [{"color": {"solid": {"color": "#F1F1EF"}}, "transparency": 0}]}},
        "slicer": {"*": {"border": [{"show": True, "color": {"solid": {"color": "#E7E7E4"}}, "radius": 10}],
                         "padding": [{"top": 4, "bottom": 4, "left": 10, "right": 10}],
                         "header": [{"fontColor": {"solid": {"color": "#8A8A85"}}, "textSize": 8}],
                         "items": [{"fontColor": {"solid": {"color": "#18181B"}}, "textSize": 10}]}},
        "actionButton": {"*": {"background": [{"show": False}], "border": [{"show": False}],
                               "padding": [{"top": 0, "bottom": 0, "left": 0, "right": 0}]}},
    },
}


# ===================================================================== geração
def gerar_modelo():
    linhas = ['/// Medidas que montam o HTML/SVG dos visuais "HTML Content" do relatório (geradas por scripts/relatorio_html.py).', "table _Html", ""]
    for nome, dax in MEDIDAS.items():
        corpo = "\n".join("\t\t\t" + l if l.strip() else "" for l in dax.strip("\n").splitlines())
        linhas += [f"\tmeasure '{nome}' = ```", corpo, "\t\t\t```", "\t\tdisplayFolder: HTML", ""]
    linhas += ["\tcolumn Coluna", "\t\tisHidden", "\t\tsummarizeBy: none", "\t\tsourceColumn: [Coluna]", "",
               "\tpartition _Html = calculated", "\t\tmode: import", '\t\tsource = ROW ( "Coluna", 1 )', ""]
    (MODELO / "tables" / "_Html.tmdl").write_text("\n".join(linhas), encoding="utf-8", newline="\n")
    m = (MODELO / "model.tmdl").read_text(encoding="utf-8")
    if "ref table _Html" not in m:
        (MODELO / "model.tmdl").write_text(m.rstrip("\n") + "\nref table _Html\n", encoding="utf-8", newline="\n")


def lit(v): return {"expr": {"Literal": {"Value": v}}}
def s(t): return lit("'" + t.replace("'", "''") + "'")
def cor(h): return {"solid": {"color": s(h)}}
def ler(p): return json.load(open(p, encoding="utf-8"))
def gravar(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)


def sem_moldura():
    return {"background": [{"properties": {"show": lit("false")}}], "border": [{"properties": {"show": lit("false")}}],
            "padding": [{"properties": {k: lit("0D") for k in ("top", "bottom", "left", "right")}}]}


def css_visual(largura_util):
    """CSS em rem: 1rem = 1px de projeto, escalado pela largura real do visual."""
    import re
    css = re.sub(r"(\d*\.?\d+)px", r"\1rem", CSS)
    return "html{font-size:calc(100vw / " + str(largura_util) + ")}\n" + css


def visual_html(medida, x, y, w, h, z, moldura=True):
    vid = secrets.token_hex(10)
    return vid, {"$schema": SCHEMA_V, "name": vid,
                 "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
                 "visual": {"visualType": HTML_VISUAL,
                            "query": {"queryState": {"content": {"projections": [{
                                "field": {"Measure": {"Expression": {"SourceRef": {"Entity": "_Html"}}, "Property": medida}},
                                "queryRef": f"_Html.{medida}", "nativeQueryRef": medida}]}}},
                            "objects": {"contentFormatting": [{"properties": {"showRawHtml": lit("false"), "format": s("html")}}],
                                        "stylesheet": [{"properties": {"stylesheet": s(css_visual(w - (32 if moldura else 0)))}}]},
                            "visualContainerObjects": {} if moldura else sem_moldura(),
                            "drillFilterOtherVisuals": True}}


def botao_nav(destino, x, y, w, h, z):
    vid = secrets.token_hex(10)
    estados = [{"properties": {"show": lit("true" if sel != "default" else "false"), "fillColor": cor("#FFFFFF"),
                               "transparency": lit({"default": "100D", "hover": "94D", "press": "90D"}[sel])}, "selector": {"id": sel}}
               for sel in ("default", "hover", "press")]
    return vid, {"$schema": SCHEMA_V, "name": vid,
                 "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
                 "visual": {"visualType": "actionButton",
                            "objects": {"icon": [{"properties": {"show": lit("false")}}], "fill": estados,
                                        "outline": [{"properties": {"show": lit("false")}}],
                                        "text": [{"properties": {"show": lit("false")}}],
                                        "shape": [{"properties": {"roundEdge": lit("10D")}}]},
                            "visualContainerObjects": {**sem_moldura(), "visualLink": [{"properties": {
                                "show": lit("true"), "type": s("PageNavigation"), "navigationSection": s(destino)}}]},
                            "drillFilterOtherVisuals": True}}


def col(ent, prop): return {"Column": {"Expression": {"SourceRef": {"Entity": ent}}, "Property": prop}}
def med(ent, prop): return {"Measure": {"Expression": {"SourceRef": {"Entity": ent}}, "Property": prop}}


def titulo_nativo(titulo, sub):
    """Título e subtítulo dos visuais nativos no mesmo estilo do cabeçalho .hd dos cartões HTML."""
    return {"title": [{"properties": {"show": lit("true"), "text": s(titulo), "fontColor": cor("#18181B"), "fontSize": lit("12D"),
                                      "bold": lit("true"), "fontFamily": s("Segoe UI Semibold")}}],
            "subTitle": [{"properties": {"show": lit("true"), "text": s(sub), "fontColor": cor("#8A8A85"), "fontSize": lit("8D"),
                                         "fontFamily": s("Segoe UI")}}],
            "divider": [{"properties": {"show": lit("false")}}]}


def visual_lista(cfg, x, y, w, h, z):
    """Lista nativa (tabela). Clicar numa linha filtra o detalhe e o botão."""
    campos = [((col if t == "c" else med)(ent, prop), f"{ent}.{prop}", prop, rot, lg) for t, ent, prop, rot, lg in cfg["campos"]]
    proj = [{"field": f, "queryRef": q, "nativeQueryRef": n, "displayName": d} for f, q, n, d, _ in campos]
    larguras = [{"properties": {"value": lit(f"{lg}D")}, "selector": {"metadata": q}} for _, q, _, _, lg in campos]
    return {"$schema": SCHEMA_V, "name": cfg["lista"],
            "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
            "visual": {"visualType": "tableEx",
                       "query": {"queryState": {"Values": {"projections": proj}},
                                 "sortDefinition": {"sort": [{"field": col(*cfg["ordem"]), "direction": "Descending"}],
                                                    "isDefaultSort": True}},
                       "objects": {
                           "grid": [{"properties": {"gridVertical": lit("false"), "gridHorizontal": lit("true"),
                                                    "gridHorizontalColor": cor("#F3F3F1"), "gridHorizontalWeight": lit("1D"),
                                                    "rowPadding": lit("9D"), "outlineColor": cor("#EFEFEC"), "outlineWeight": lit("1D")}}],
                           "columnHeaders": [{"properties": {"fontColor": cor("#8A8A85"), "backColor": cor("#FFFFFF"), "fontSize": lit("8D"),
                                                             "fontFamily": s("Segoe UI Semibold"), "outline": s("BottomOnly")}}],
                           "values": [{"properties": {"fontColorPrimary": cor("#27272A"), "backColorPrimary": cor("#FFFFFF"),
                                                      "fontColorSecondary": cor("#27272A"), "backColorSecondary": cor("#FFFFFF"),
                                                      "fontSize": lit("9D"), "fontFamily": s("Segoe UI")}}],
                           "total": [{"properties": {"totals": lit("false")}}],
                           "columnWidth": larguras},
                       "visualContainerObjects": {**titulo_nativo(*cfg["titulo"]),
                                                  "padding": [{"properties": {"top": lit("12D"), "bottom": lit("8D"), "left": lit("14D"), "right": lit("14D")}}]},
                       "drillFilterOtherVisuals": True}}


def visual_editar(cfg, x, y, w, h, z):
    """Segmentação de entrada (input slicer): texto opcional para o parâmetro mensagem do botão."""
    return {"$schema": SCHEMA_V, "name": cfg["editar"],
            "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
            "visual": {"visualType": "textSlicer",
                       "objects": {"inputText": [{"properties": {"backShow": lit("true"), "backColor": cor("#FAFAF9"), "backTransparency": lit("0D"),
                                                                 "borderShow": lit("true"), "borderColor": cor("#E7E7E4"), "borderWidth": lit("1D")}}]},
                       "visualContainerObjects": {**sem_moldura(), "title": [{"properties": {"show": lit("false")}}]},
                       "drillFilterOtherVisuals": True}}


def acao_funcao(cfg):
    """visualLink do tipo DataFunction (formato salvo pelo editor do Power BI no navegador).
    Parâmetros obrigatórios <- medidas; mensagem <- segmentação de entrada (limpa após o envio)."""
    params = [{"name": nome, "dataType": "string", "isOptional": False, "defaultValue": None,
               "type": "ValueParameter", "value": {"expr": med("_Medidas", medida)}} for nome, medida in cfg["parametros"]]
    params.append({"name": "mensagem", "dataType": "string", "isOptional": True, "defaultValue": "",
                   "type": "SlicerParameter", "slicer": cfg["editar"], "autoClear": True})
    return {"properties": {
        "show": lit("true"), "type": s("DataFunction"),
        "dataFunction": {
            "kind": "ItemLocation",
            "byReference": {"itemId": s(UDF_ID), "workspaceId": s(WORKSPACE_ID)},
            "metadata": {"dataFunction": {"name": cfg["funcao"], "autoRefresh": True, "parameters": params}}}}}


def visual_botao(cfg, x, y, w, h, z):
    """Botão escuro que chama a função de dados do udf_aurora."""
    estados = {"default": "#18181B", "hover": "#27272A", "press": "#3F3F46", "disabled": "#D4D4D8"}
    return {"$schema": SCHEMA_V, "name": cfg["botao"],
            "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
            "visual": {"visualType": "actionButton",
                       "objects": {"icon": [{"properties": {"show": lit("false")}}],
                                   "fill": [{"properties": {"show": lit("true")}}] + [
                                       {"properties": {"fillColor": cor(c), "transparency": lit("0D")}, "selector": {"id": k}} for k, c in estados.items()],
                                   "outline": [{"properties": {"show": lit("false")}}],
                                   "shape": [{"properties": {"roundEdge": lit("10D")}}],
                                   "text": [{"properties": {"show": lit("true")}},
                                            {"properties": {"text": s(cfg["texto"]), "fontColor": cor("#FFFFFF"), "fontSize": lit("11D"),
                                                            "fontFamily": s("Segoe UI Semibold"), "bold": lit("true")}, "selector": {"id": "default"}}]},
                       "visualContainerObjects": {**sem_moldura(), "visualLink": [acao_funcao(cfg)]},
                       "drillFilterOtherVisuals": True}}


def gerar_relatorio():
    # tema
    pasta_tema = RELATORIO / "StaticResources" / "RegisteredResources"
    if pasta_tema.exists():
        shutil.rmtree(pasta_tema)
    gravar(str(pasta_tema / "AuroraApp.json"), TEMA)
    rp = DEF / "report.json"; rep = ler(rp)
    rep["themeCollection"]["customTheme"] = {"name": "AuroraApp.json", "type": "RegisteredResources",
        "reportVersionAtImport": rep["themeCollection"]["baseTheme"]["reportVersionAtImport"]}
    rep["resourcePackages"] = [p for p in rep["resourcePackages"] if p["name"] != "RegisteredResources"] + [
        {"name": "RegisteredResources", "type": "RegisteredResources",
         "items": [{"name": "AuroraApp.json", "path": "AuroraApp.json", "type": "CustomTheme"}]}]
    rep.setdefault("objects", {})["outspacePane"] = [{"properties": {"visible": lit("false")}}]
    gravar(str(rp), rep)

    paginas = {}
    for pj in glob.glob(str(DEF / "pages" / "*" / "page.json")):
        p = ler(pj); paginas[p["displayName"]] = (p["name"], os.path.dirname(pj), pj, p)

    for nome in [n for n in ORDEM if n not in paginas]:   # páginas novas (copia o filtro de ano da Visão geral)
        if True:
            pid = secrets.token_hex(10); pasta = str(DEF / "pages" / pid); pj = os.path.join(pasta, "page.json")
            base = paginas["Visão geral"][1]
            for vj in glob.glob(os.path.join(base, "visuals", "*", "visual.json")):
                v = ler(vj)
                if v["visual"]["visualType"] == "slicer" and "dim_data" in json.dumps(v["visual"].get("query", {})):
                    v["name"] = secrets.token_hex(10)
                    gravar(os.path.join(pasta, "visuals", v["name"], "visual.json"), v)
            p = {"$schema": ler(paginas["Visão geral"][2])["$schema"], "name": pid, "displayName": nome}
            paginas[nome] = (pid, pasta, pj, p)

    for nome in ORDEM:
        pid, pasta, pj, p = paginas[nome]
        p["width"], p["height"], p["displayOption"] = LARG, ALT, "FitToPage"
        if nome != "Visão geral":
            p["visibility"] = "HiddenInViewMode"
        else:
            p.pop("visibility", None)
        gravar(pj, p)
        slicers = []
        for vj in glob.glob(os.path.join(pasta, "visuals", "*", "visual.json")):
            v = ler(vj)
            if v["visual"]["visualType"] == "slicer":
                slicers.append((vj, v))
            else:
                shutil.rmtree(os.path.dirname(vj))
        xs = [1072, 1256] if len(slicers) > 1 else [1256]
        for (vj, v), x in zip(sorted(slicers, key=lambda t: t[1]["position"]["x"]), xs):
            v["position"].update({"x": x, "y": 18, "width": 172, "height": 40, "z": 900, "tabOrder": 900})
            obj = v["visual"].setdefault("objects", {})   # mesmo formato nos dois filtros
            obj["header"] = [{"properties": {"show": lit("false"), "textSize": lit("8D"), "fontColor": cor("#8A8A85"),
                                             "fontFamily": s("Segoe UI")}}]
            obj["items"] = [{"properties": {"textSize": lit("10D"), "fontColor": cor("#18181B"), "fontFamily": s("Segoe UI")}}]
            v["visual"]["visualContainerObjects"] = {
                "background": [{"properties": {"show": lit("true"), "color": cor("#FFFFFF"), "transparency": lit("0D")}}],
                "border": [{"properties": {"show": lit("true"), "color": cor("#E7E7E4"), "radius": lit("10D")}}],
                "padding": [{"properties": {"top": lit("2D"), "bottom": lit("2D"), "left": lit("6D"), "right": lit("6D")}}],
                "title": [{"properties": {"show": lit("false")}}],
                "dropShadow": [{"properties": {"show": lit("false")}}]}
            gravar(vj, v)
        slug = SLUG[nome]
        itens = [(f"Html Menu {slug}", 0, 0, 232, SIDE_H, False), (f"Html Cabecalho {slug}", X, 12, 800, 52, False)]
        lay = LAYOUT_PAGINA.get(nome, LAYOUT)
        itens += [(f"Html {slug} {bloco}", *lay[bloco][:4], not lay[bloco][4]) for bloco in lay]
        for z, (medida, x, y, w, h, moldura) in enumerate(itens):
            vid, v = visual_html(medida, x, y, w, h, 10 + z, moldura)
            gravar(os.path.join(pasta, "visuals", vid, "visual.json"), v)
        for i, (dest, _, top) in enumerate(SIDE_ITENS):
            vid, v = botao_nav(paginas[dest][0], 16, top, 200, 36, 1000 + i)
            gravar(os.path.join(pasta, "visuals", vid, "visual.json"), v)
        p.pop("visualInteractions", None)
        cfg = ACOES.get(nome)
        if cfg:
            for fabrica, pos, z, chave in [(visual_lista, LISTA_POS, 500, "lista"), (visual_editar, EDITAR_POS, 950, "editar"),
                                           (visual_botao, BOTAO_POS, 960, "botao")]:
                gravar(os.path.join(pasta, "visuals", cfg[chave], "visual.json"), fabrica(cfg, *pos, z))
            # a lista filtra só o detalhe, o campo de edição e o botão; o campo de edição não filtra nada
            todos = os.listdir(os.path.join(pasta, "visuals"))
            nativos = (cfg["lista"], cfg["editar"], cfg["botao"])
            detalhe = [n for n in todos if cfg["detalhe"] in json.dumps(ler(os.path.join(pasta, "visuals", n, "visual.json")))]
            p["visualInteractions"] = [{"source": cfg["lista"], "target": n, "type": "NoFilter"}
                                       for n in todos if n not in nativos and n not in detalhe]
            p["visualInteractions"] += [{"source": cfg["editar"], "target": n, "type": "NoFilter"} for n in todos if n != cfg["editar"]]
        gravar(pj, p)

    pages_json = DEF / "pages" / "pages.json"
    pj = ler(pages_json); pj["pageOrder"] = [paginas[n][0] for n in ORDEM]; pj["activePageName"] = paginas["Visão geral"][0]
    gravar(str(pages_json), pj)


if __name__ == "__main__":
    gerar_modelo()
    gerar_relatorio()
    print(f"{len(MEDIDAS)} medidas HTML e o layout das {len(ORDEM)} páginas foram gerados.")
