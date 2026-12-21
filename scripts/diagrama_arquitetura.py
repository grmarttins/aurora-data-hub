import html, json, sys
F="fontFamily=Inter;fontSource=https%3A%2F%2Ffonts.googleapis.com%2Fcss%3Ffamily%3DInter;"
FAB="https://icons.diagrams.net/assets/microsoft-fabric/1/"
cells=[]; pos={}
def esc(s): return html.escape(s, quote=True)
def v(id, val, style, x, y, w, h, parent="1"):
    pos[id]=(x,y)
    px,py = pos.get(parent,(0,0)) if parent!="1" else (0,0)
    cells.append(f'<mxCell id="{id}" value="{esc(val)}" style="{style}" vertex="1" parent="{parent}"><mxGeometry x="{x-px}" y="{y-py}" width="{w}" height="{h}" as="geometry"/></mxCell>')
def e(id, s, t, val="", cor="#475569", w=1.5, extra="", pts=None, dash=False, lx=None):
    st=f"edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;strokeColor={cor};strokeWidth={w};endArrow=block;endFill=1;endSize=5;fontSize=11;fontColor={cor};labelBackgroundColor=#FFFFFF;{F}{extra}"
    if dash: st+="dashed=1;dashPattern=4 3;"
    g='<mxGeometry relative="1" as="geometry"'+(f' x="{lx}"' if lx is not None else '')+'>'
    if pts: g+='<Array as="points">'+"".join(f'<mxPoint x="{a}" y="{b}"/>' for a,b in pts)+'</Array>'
    g+='</mxGeometry>'
    cells.append(f'<mxCell id="{id}" value="{esc(val)}" style="{st}" edge="1" parent="1" source="{s}" target="{t}">{g}</mxCell>')
def lbl(nome, sub=""):
    return f"<b>{nome}</b>" + (f"<br><font color='#64748B'>{sub}</font>" if sub else "")
def icon(id, img, x, y, w, h, nome, sub="", parent="1", shape=None):
    base = f"verticalLabelPosition=bottom;verticalAlign=top;labelBackgroundColor=none;html=1;fontSize=12;fontColor=#0F172A;{F}"
    style = (shape + ";" + base) if shape else f"shape=image;imageAspect=0;aspect=fixed;image={img};" + base
    v(id, lbl(nome, sub), style, x, y, w, h, parent)
def etapa(id, num, titulo, cor, clara, x, y, w, h):
    v(id, "", f"rounded=1;arcSize=2;html=1;fillColor={clara};strokeColor={cor};strokeWidth=1.5;container=1;pointerEvents=0;", x, y, w, h)
    v(id+"_h", f"<b>{titulo}</b>", f"rounded=1;arcSize=12;html=1;fillColor={cor};strokeColor=none;fontColor=#FFFFFF;fontSize=15;align=left;spacingLeft=48;{F}", x+10, y+10, w-20, 36, id)
    v(id+"_n", f"<b>{num}</b>", f"ellipse;html=1;fillColor=#FFFFFF;strokeColor=none;fontColor={cor};fontSize=15;{F}", x+18, y+14, 28, 28, id)
def grupo(id, titulo, x, y, w, h, cor, parent, img=None, fill="#FFFFFF"):
    v(id, "", f"rounded=1;arcSize=3;html=1;fillColor={fill};strokeColor={cor};dashed=1;dashPattern=6 3;container=1;pointerEvents=0;", x, y, w, h, parent)
    v(id+"_t", titulo, f"text;html=1;fontSize=12;fontStyle=1;fontColor={cor};align=left;verticalAlign=middle;{F}", x+(30 if img else 10), y+6, w-40, 22, id)
    if img: v(id+"_i", "", f"shape=image;imageAspect=0;aspect=fixed;image={img};", x+8, y+8, 18, 18, id)
def chip(id, txt, x, y, w, h, parent, fill="#FFFFFF", stroke="#CBD5E1", fc="#0F172A", fs=11, align="center"):
    v(id, txt, f"rounded=1;arcSize=14;whiteSpace=wrap;html=1;fillColor={fill};strokeColor={stroke};fontColor={fc};fontSize={fs};align={align};spacingLeft=6;spacingRight=6;{F}", x, y, w, h, parent)

AZ, AZC = "#0078D4", "#F3F8FD"
FB, FBC = "#117865", "#F2FAF7"
PB, PBC = "#B7791F", "#FFFAEB"
OR = "#D97706"

# Cabeçalho
v("tit", "Aurora Data Hub — Arquitetura", f"text;html=1;fontSize=26;fontStyle=1;fontColor=#0F172A;align=left;verticalAlign=middle;{F}", 20, 14, 700, 40)
v("sub", "Do e-mail do setor ao painel da gerência — ingestão no Azure, medalhão no Microsoft Fabric e resposta ao setor pelo botão do painel", f"text;html=1;fontSize=13;fontColor=#475569;align=left;verticalAlign=middle;{F}", 20, 52, 1100, 24)
v("leg", "", "rounded=1;arcSize=6;html=1;fillColor=#FFFFFF;strokeColor=#CBD5E1;", 1500, 14, 380, 82)
v("leg_t", "<b>Legenda</b>", f"text;html=1;fontSize=12;fontColor=#0F172A;align=left;{F}", 1512, 18, 100, 20)
for i,(txt,cor,d) in enumerate([("Fluxo de dados","#475569",False),("Mensagem da gerência (botão → e-mail)",OR,False),("Orquestração / conexão","#64748B",True)]):
    y=44+i*16
    v(f"leg_l{i}", "", f"line;html=1;strokeColor={cor};strokeWidth={2 if not d else 1.5};{'dashed=1;dashPattern=4 3;' if d else ''}", 1514, y, 40, 10)
    v(f"leg_x{i}", txt, f"text;html=1;fontSize=11;fontColor=#334155;align=left;verticalAlign=middle;{F}", 1562, y-5, 300, 20)

# Setores + Outlook
v("set", "", "rounded=1;arcSize=4;html=1;fillColor=#F8FAFC;strokeColor=#CBD5E1;container=1;pointerEvents=0;", 20, 120, 160, 350)
v("set_t", "<b>Setores</b><br><font color='#64748B' style='font-size:11px'>planilha mensal .xlsx</font>", f"text;html=1;fontSize=13;fontColor=#0F172A;align=center;{F}", 20, 128, 160, 36, "set")
for i,s in enumerate(["Vendas","Logística","Financeiro","RH","Marketing"]):
    v(f"set_i{i}", "", f"shape=image;imageAspect=0;aspect=fixed;image=https://icons.diagrams.net/assets/office365/1/Excel.svg;", 38, 180+i*56, 26, 23, "set")
    chip(f"set_c{i}", s, 70, 175+i*56, 96, 32, "set", align="left")
icon("outlook", "https://icons.diagrams.net/assets/office365/1/Outlook.svg", 72, 560, 56, 49, "Outlook do gerente", "pasta aurora")

# Etapa 1 — Azure
etapa("s1", "1", "Captura e resposta · Azure", AZ, AZC, 210, 120, 490, 690)
grupo("rg", "rg-aurora-data-hub · Brazil South · Azure for Students", 225, 172, 460, 622, AZ, "s1", img="https://app.diagrams.net/img/lib/mscae/ResourceGroup.svg")
icon("la", "https://icons.diagrams.net/assets/azure-integration-services/1/Logic_Apps.svg", 300, 276, 48, 48, "la-aurora", "Logic App · gatilho Outlook<br>grava anexo + registro", "rg")
icon("st", "https://icons.diagrams.net/assets/azure/1/Data_Lake_Store.svg", 527, 274, 66, 52, "staurorahub2027", "Data Lake Gen2", "rg")
chip("pastas", "<b>entrada-email/</b><br>├ &lt;setor&gt;/ … .xlsx<br>├ _log/recebimentos<br>├ _log/mensagens<br>└ _saida (pedidos do painel)", 470, 382, 200, 96, "rg", fill="#FFFFFF", stroke="#BFD7F2", align="left", fs=11)
icon("api", "https://icons.diagrams.net/assets/azure-integration-services/1/API_Connections.svg", 290, 712, 44, 44, "Conexões de API", "outlook · azureblob", "rg")
icon("lae", "https://icons.diagrams.net/assets/azure-integration-services/1/Logic_Apps.svg", 300, 590, 48, 48, "la-aurora-envio", "gatilho blob em _saida (1 min)<br>Responder e-mail (V3)", "rg")
icon("cap", FAB+"Microsoft_Fabric.svg", 450, 712, 44, 44, "fabauroraf2", "capacidade F2 (pausável)", "rg")
icon("cost", "https://app.diagrams.net/img/lib/azure2/general/Cost_Management.svg", 600, 712, 49, 44, "Orçamento", "alerta de gasto", "rg")

# Etapa 2 — Fabric
etapa("s2", "2", "Dados · Microsoft Fabric", FB, FBC, 730, 120, 600, 690)
grupo("ws", "Workspace aurora-data-hub (capacidade F2)", 745, 172, 570, 622, FB, "s2", img=FAB+"Workspace.svg")
chip("pl", "<b>pl_aurora_diario</b> · Bronze → Silver → espera 60 s → Gold · agendado diariamente", 800, 206, 500, 32, "ws", fill="#FFFFFF", stroke=FB, fc="#0B5345", fs=11)
v("pl_i", "", f"shape=image;imageAspect=0;aspect=fixed;image={FAB}Data_Pipeline.svg;", 808, 211, 22, 22, "ws")
grupo("lh", "lh_aurora · Lakehouse", 760, 258, 260, 250, FB, "ws", img=FAB+"Lakehouse.svg", fill="#FFFFFF")
chip("lh1", "<b>Files/entrada-email</b><br>atalho OneLake (sem cópia)", 775, 290, 230, 40, "lh", fill="#F2FAF7", stroke="#9FD3C3")
chip("lh2", "<b>Bronze</b> · bronze.&lt;setor&gt;<br>log_emails · log_mensagens · log_cargas", 775, 354, 230, 52, "lh", fill="#FBF3EA", stroke="#E3B98A")
chip("lh3", "<b>Silver</b> · silver.&lt;setor&gt; limpo e tipado<br>log_qualidade", 775, 430, 230, 52, "lh", fill="#F1F5F9", stroke="#A7B4C6")
grupo("wh", "wh_aurora · Warehouse (Gold)", 1060, 258, 240, 330, FB, "ws", img=FAB+"Data_Warehouse.svg", fill="#FFFFFF")
chip("wh1", "<b>Dimensões (7)</b><br>data · setor · filial · produto<br>cliente · vendedor · campanha", 1075, 290, 210, 56, "wh", fill="#FFFBEB", stroke="#E9C46A")
chip("wh2", "<b>Fatos (7)</b><br>vendas · entregas · financeiro · rh<br>marketing · recebimentos · mensagens", 1075, 354, 210, 56, "wh", fill="#FFFBEB", stroke="#E9C46A")
chip("wh3", "<b>Gerência</b><br>confirmacoes · insights<br>insights_envios", 1075, 418, 210, 56, "wh", fill="#FFF4E6", stroke=OR)
chip("wh4", "<b>Procedures</b><br>sp_carregar_gold → sp_carregar_registros<br>→ sp_gerar_insights", 1075, 482, 210, 90, "wh", fill="#F8FAFC", stroke="#CBD5E1")
v("nbt", "<font color='#64748B'>notebooks PySpark 01_bronze · 02_silver</font>", f"text;html=1;fontSize=11;align=left;{F}", 760, 516, 300, 20, "ws")

# Etapa 3 — Power BI
etapa("s3", "3", "Consumo e ação · Power BI", PB, PBC, 1360, 120, 520, 690)
icon("sm", FAB+"Model.svg", 1405, 276, 47, 48, "sm_aurora", "Direct Lake<br>17 tabelas<br>121 medidas", "s3")
grupo("rel", "rel_aurora · relatório (8 páginas)", 1500, 172, 365, 330, PB, "s3", img=FAB+"Report.svg", fill="#FFFFFF")
for i,p in enumerate(["Visão geral","Vendas","Logística","Financeiro","RH","Marketing"]):
    chip(f"pg{i}", p, 1515+(i%2)*172, 206+(i//2)*40, 163, 32, "rel")
chip("pgr", "<b>Recebimentos</b> · caixa de entrada, rascunho editável<br>e botão <b>Confirmar e enviar</b>", 1515, 332, 335, 64, "rel", fill="#FFF4E6", stroke=OR)
chip("pgi", "<b>Insights</b> · alertas ⚠️/✅ por setor e mês<br>e botão <b>Enviar ao gestor</b>", 1515, 412, 335, 64, "rel", fill="#FFF4E6", stroke=OR)
icon("udf", "", 1555, 576, 45, 48, "udf_aurora", "User Data Function (Python)<br>fn_confirmar_recebimento<br>fn_enviar_insights", "s3", shape="sketch=0;aspect=fixed;pointerEvents=1;strokeColor=none;shape=mxgraph.mscae.enterprise.udf_function;fillColor=#117865")
icon("app", FAB+"App.svg", 1770, 560, 47, 48, "Fabric App", "Aurora Data Hub", "s3")
icon("ger", "", 1765, 690, 58, 56, "Gerente", "", "s3", shape="sketch=0;pointerEvents=1;strokeColor=none;fillColor=#334155;outlineConnect=0;shape=mxgraph.office.users.administrator")

# Arestas
e("x1", "set", "outlook", "planilhas .xlsx", extra="exitX=0.5;exitY=1;entryX=0.5;entryY=0;")
e("x2", "outlook", "la", "novo e-mail", extra="exitX=1;exitY=0.25;entryX=0;entryY=0.5;", pts=[(195,572),(195,300)], lx=0.75)
e("x3", "la", "st", "anexo + registro JSON")
e("x4", "st", "lh1", "")
e("x5", "lh1", "lh2", "", extra="exitX=0.5;exitY=1;entryX=0.5;entryY=0;")
e("x6", "lh2", "lh3", "", extra="exitX=0.5;exitY=1;entryX=0.5;entryY=0;")
e("x7", "lh3", "wh", "Gold", extra="exitX=1;exitY=0.5;entryX=0;entryY=0.6;")
e("x8", "wh", "sm", "Direct Lake", extra="exitX=1;exitY=0.13;entryX=0;entryY=0.5;")
e("x9", "sm", "rel", "", extra="exitX=1;exitY=0.5;entryX=0;entryY=0.38;")
e("x10", "rel", "app", "publicado", extra="exitX=0.84;exitY=1;entryX=0.5;entryY=0;")
e("x11", "app", "ger", "", extra="startArrow=block;startFill=1;startSize=5;exitX=1;exitY=0.5;entryX=1;entryY=0.5;", pts=[(1852,584),(1852,718)])
e("o1", "rel", "udf", "botões", cor=OR, w=2, extra="exitX=0.17;exitY=1;entryX=0.5;entryY=0;")
e("o2", "udf", "wh3", "grava", cor=OR, w=2, extra="exitX=0;exitY=0.3;entryX=1;entryY=0.5;", pts=[(1345,590),(1345,446)])
e("o3", "udf", "lae", "pedido JSON em _saida", cor=OR, w=2, extra="exitX=0;exitY=0.8;entryX=1;entryY=0.5;", pts=[(1540,614),(330,614)])
e("o4", "lae", "outlook", "resposta na conversa", cor=OR, w=2, extra="exitX=0;exitY=0.5;entryX=1;entryY=0.75;", pts=[(240,614),(240,597)])
e("o5", "outlook", "set", "e-mail ao setor", cor=OR, w=2, extra="exitX=0;exitY=0.5;entryX=0.12;entryY=1;", pts=[(40,585)])
e("d3", "pl", "lh", "", cor=FB, w=1, dash=True, extra="endArrow=none;exitX=0.12;exitY=1;entryX=0.5;entryY=0;")
e("d4", "pl", "wh", "", cor=FB, w=1, dash=True, extra="endArrow=none;exitX=0.82;exitY=1;entryX=0.5;entryY=0;")

# Faixa de fluxos
fluxos = [
 ("A", "Fluxo de entrada (diário)", "#475569", ["Setor envia a planilha para o Outlook do gerente", "la-aurora grava o .xlsx e o registro no Data Lake", "pl_aurora_diario: Bronze → Silver → Gold", "Painel atualiza sozinho (Direct Lake)"]),
 ("B", "Fluxo de confirmação", OR, ["Gerente abre Recebimentos e escolhe o e-mail", "Revisa o rascunho e clica Confirmar e enviar", "udf_aurora grava gold.confirmacoes + pedido em _saida", "la-aurora-envio responde na mesma conversa (≤ 1 min)"]),
 ("C", "Fluxo de insights", OR, ["sp_gerar_insights compara com a média (Financeiro: orçado)", "Página Insights mostra 2 indicadores por setor ⚠️/✅", "Gerente clica Enviar ao gestor → gold.insights_envios", "Gestor do setor recebe a análise por e-mail"]),
]
for k,(letra,tit,cor,passos) in enumerate(fluxos):
    x=20+k*625; y=840
    v(f"f{k}", "", "rounded=1;arcSize=4;html=1;fillColor=#FFFFFF;strokeColor=#CBD5E1;", x, y, 610, 200)
    v(f"f{k}_t", f"<b>{tit}</b>", f"text;html=1;fontSize=14;fontColor=#0F172A;align=left;verticalAlign=middle;{F}", x+48, y+10, 500, 26)
    v(f"f{k}_b", f"<b>{letra}</b>", f"rounded=1;arcSize=30;html=1;fillColor={cor};strokeColor=none;fontColor=#FFFFFF;fontSize=13;{F}", x+14, y+12, 26, 22)
    for j,p in enumerate(passos):
        yy=y+46+j*36
        v(f"f{k}_n{j}", f"<b>{j+1}</b>", f"ellipse;html=1;fillColor=#FFFFFF;strokeColor={cor};strokeWidth=1.5;fontColor={cor};fontSize=12;{F}", x+16, yy, 24, 24)
        v(f"f{k}_p{j}", p, f"text;html=1;fontSize=12;fontColor=#334155;align=left;verticalAlign=middle;{F}", x+50, yy-2, 550, 28)

# Rodapé: versionamento + custos
v("gitb", "", "rounded=1;arcSize=6;html=1;fillColor=#F8FAFC;strokeColor=#CBD5E1;", 20, 1056, 1235, 74)
v("git_i", "", "dashed=0;outlineConnect=0;html=1;shape=mxgraph.weblogos.github;", 36, 1074, 38, 38)
v("git_t", "<b>Versionamento e deploy</b><br><font color='#64748B'>repositório GitHub</font>", f"text;html=1;fontSize=13;fontColor=#0F172A;align=left;verticalAlign=middle;{F}", 84, 1070, 190, 44)
for i,t in enumerate(["<b>sql/gold</b> · procedures T-SQL", "<b>scripts/fabric_modelo.py</b><br>modelo TMDL e função", "<b>scripts/relatorio_html.py</b><br>páginas PBIR e botões", "<b>API REST do Fabric</b><br>getDefinition / updateDefinition"]):
    chip(f"git_c{i}", t, 290+i*240, 1070, 225, 46, "1", fs=11)
v("custo", "", "rounded=1;arcSize=6;html=1;fillColor=#FFFBEB;strokeColor=#E9C46A;", 1270, 1056, 610, 74)
v("custo_t", "💰 <b>Custos</b><br><font color='#64748B'>capacidade F2 cobrada por hora (pausar fora do uso) · Logic Apps no plano Consumo (&lt; US$ 1/mês) · Storage: centavos</font>", f"text;html=1;fontSize=12;fontColor=#0F172A;align=left;verticalAlign=middle;whiteSpace=wrap;{F}", 1286, 1062, 580, 62)

xml = '<mxGraphModel adaptiveColors="auto" grid="1" gridSize="10" page="1" pageWidth="1900" pageHeight="1150" background="#FFFFFF"><root><mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(cells) + '</root></mxGraphModel>'
out='<mxfile host="app.diagrams.net"><diagram id="arquitetura" name="Arquitetura">'+xml+'</diagram></mxfile>\n'
open(sys.argv[1],"w",encoding="utf-8").write(out)
cfg={"highlight":"none","nav":False,"resize":False,"toolbar":"","lightbox":False,"xml":out}
open(sys.argv[2],"w",encoding="utf-8").write(f'''<!doctype html><html><head><meta charset="utf-8"><link href="https://fonts.googleapis.com/css?family=Inter:400,700" rel="stylesheet"><style>html,body{{margin:0;background:#fff}} #w{{padding:10px;width:1910px}}</style></head><body><div id="w"><div class="mxgraph" data-mxgraph="{html.escape(json.dumps(cfg))}"></div></div><script src="https://viewer.diagrams.net/js/viewer-static.min.js"></script></body></html>''')
import xml.dom.minidom; xml.dom.minidom.parseString(out.encode()); print("ok", len(cells))
