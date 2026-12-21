import html, json, sys
F="fontFamily=Inter;fontSource=https%3A%2F%2Ffonts.googleapis.com%2Fcss%3Ffamily%3DInter;"
FAB="https://icons.diagrams.net/assets/microsoft-fabric/1/"
import os
SPARK="data:image/svg+xml,"+__import__("base64").b64encode(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"assets","apache_spark.svg"),"rb").read()).decode()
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
grupo("rg", "Grupo de recursos · Brazil South", 225, 172, 460, 622, AZ, "s1", img="https://app.diagrams.net/img/lib/mscae/ResourceGroup.svg")
icon("la", "https://icons.diagrams.net/assets/azure-integration-services/1/Logic_Apps.svg", 300, 276, 48, 48, "Logic App de ingestão", "gatilho: novo e-mail<br>grava anexo + registro", "rg")
icon("st", "https://icons.diagrams.net/assets/azure/1/Data_Lake_Store.svg", 527, 274, 66, 52, "Data Lake Gen2", "conta de armazenamento", "rg")
chip("pastas", "<b>Pastas</b><br>├ anexos por setor<br>├ registros dos e-mails<br>├ registros das mensagens<br>└ pedidos do painel", 470, 382, 200, 96, "rg", fill="#FFFFFF", stroke="#BFD7F2", align="left", fs=11)
icon("lae", "https://icons.diagrams.net/assets/azure-integration-services/1/Logic_Apps.svg", 300, 590, 48, 48, "Logic App de envio", "gatilho: pedido do painel<br>responde na mesma conversa", "rg")
icon("api", "https://icons.diagrams.net/assets/azure-integration-services/1/API_Connections.svg", 290, 712, 44, 44, "Conexões de API", "Outlook · Blob", "rg")
icon("cap", "https://app.diagrams.net/img/lib/azure2/other/Reserved_Capacity_Groups.svg", 455, 708, 40, 47, "Capacidade Fabric F2", "pausável", "rg")
icon("cost", "https://app.diagrams.net/img/lib/azure2/general/Cost_Management.svg", 600, 712, 49, 44, "Orçamento", "alerta de gasto", "rg")

# Etapa 2 — Fabric
def cil(id, txt, x, y, w, h, parent, fill, stroke):
    v(id, txt, f"shape=cylinder3;boundedLbl=1;backgroundOutline=1;size=9;whiteSpace=wrap;html=1;fillColor={fill};strokeColor={stroke};strokeWidth=1.5;fontColor=#0F172A;fontSize=11;{F}", x, y, w, h, parent)
etapa("s2", "2", "Dados · Microsoft Fabric", FB, FBC, 730, 120, 600, 690)
grupo("ws", "Workspace do Fabric (capacidade F2)", 745, 172, 570, 622, FB, "s2", img=FAB+"Workspace.svg")
chip("pl", "<b>Data Pipeline diário</b> · Bronze → Silver → espera 60 s → Gold", 800, 206, 500, 32, "ws", fill="#FFFFFF", stroke=FB, fc="#0B5345", fs=11)
v("pl_i", "", f"shape=image;imageAspect=0;aspect=fixed;image={FAB}Data_Pipeline.svg;", 808, 211, 22, 22, "ws")
grupo("lh", "Lakehouse", 760, 258, 260, 300, FB, "ws", img=FAB+"Lakehouse.svg", fill="#FFFFFF")
chip("lh1", "<b>Atalho OneLake</b><br>lê o Data Lake sem copiar", 775, 290, 230, 40, "lh", fill="#F2FAF7", stroke="#9FD3C3")
cil("bz", "<b>Bronze</b><br>dados brutos<br>+ registros", 782, 368, 96, 96, "lh", "#F3D3B0", "#B0753A")
cil("sv", "<b>Silver</b><br>limpo e<br>tipado", 902, 368, 96, 96, "lh", "#E5E9F0", "#8C99AD")
icon("nb_i", FAB+"Notebook.svg", 812, 480, 30, 31, "Notebooks", "PySpark", "lh")
icon("sp_i", SPARK, 910, 478, 66, 34, "Apache Spark", "processamento", "lh")
grupo("wh", "Warehouse", 1060, 258, 240, 330, FB, "ws", img=FAB+"Data_Warehouse.svg", fill="#FFFFFF")
cil("gd", "<b>Gold</b><br>modelo estrela", 1120, 290, 120, 92, "wh", "#FBE7A6", "#C9A227")
chip("wh2", "<b>Dimensões e fatos</b> dos 5 setores", 1075, 398, 210, 34, "wh", fill="#FFFBEB", stroke="#E9C46A")
chip("wh3", "<b>Gerência</b> · confirmações, insights<br>e envios", 1075, 440, 210, 42, "wh", fill="#FFF4E6", stroke=OR)
chip("wh4", "<b>Procedures T-SQL</b><br>carga Gold → registros → insights", 1075, 492, 210, 42, "wh", fill="#F8FAFC", stroke="#CBD5E1")

# Etapa 3 — Power BI
etapa("s3", "3", "Consumo e ação · Power BI", PB, PBC, 1360, 120, 520, 690)
icon("sm", FAB+"Model.svg", 1405, 276, 47, 48, "Modelo semântico", "Direct Lake<br>medidas DAX", "s3")
grupo("rel", "", 1500, 172, 365, 214, PB, "s3", fill="#FFFFFF")
v("pbi", "", "shape=image;imageAspect=0;aspect=fixed;image=https://app.diagrams.net/img/lib/azure2/power_platform/PowerBI.svg;", 1516, 186, 36, 48, "rel")
v("rel_tt", "<b>Relatório Power BI</b><br><font color='#64748B'>8 páginas</font>", f"text;html=1;fontSize=14;fontColor=#0F172A;align=left;verticalAlign=middle;{F}", 1562, 190, 280, 40, "rel")
lista = ("• Visão geral<br>"
         "• Vendas · Logística · Financeiro · RH · Marketing<br>"
         f"• <b>Recebimentos</b> — caixa de entrada<br>&nbsp;&nbsp;e botão <font color='{OR}'><b>Confirmar e enviar</b></font><br>"
         f"• <b>Insights</b> — alertas por setor<br>&nbsp;&nbsp;e botão <font color='{OR}'><b>Enviar ao gestor</b></font>")
v("rel_l", lista, f"text;html=1;whiteSpace=wrap;fontSize=12;fontColor=#334155;align=left;verticalAlign=top;spacing=0;{F}", 1516, 244, 336, 130, "rel")
icon("udf", "", 1555, 576, 45, 48, "User Data Function", "Python · ações dos botões", "s3", shape="sketch=0;aspect=fixed;pointerEvents=1;strokeColor=none;shape=mxgraph.mscae.enterprise.udf_function;fillColor=#117865")
icon("app", FAB+"Microsoft_Fabric.svg", 1768, 556, 50, 50, "Fabric App", "publicado à gerência", "s3")
icon("ger", "", 1665, 690, 58, 56, "Gerente", "", "s3", shape="sketch=0;pointerEvents=1;strokeColor=none;fillColor=#334155;outlineConnect=0;shape=mxgraph.office.users.administrator")

# Arestas
e("x1", "set", "outlook", "planilhas .xlsx", extra="exitX=0.5;exitY=1;entryX=0.5;entryY=0;")
e("x2", "outlook", "la", "novo e-mail", extra="exitX=1;exitY=0.25;entryX=0;entryY=0.5;", pts=[(195,572),(195,300)], lx=0.75)
e("x3", "la", "st", "anexo + registro")
e("x4", "st", "lh1", "")
e("x5", "lh1", "bz", "", extra="exitX=0.2;exitY=1;entryX=0.5;entryY=0;")
e("x6", "bz", "sv", "", extra="exitX=1;exitY=0.5;entryX=0;entryY=0.5;")
e("x7", "sv", "gd", "", extra="exitX=1;exitY=0.5;entryX=0;entryY=0.5;", pts=[(1040,416),(1040,336)])
e("x8", "wh", "sm", "Direct Lake", extra="exitX=1;exitY=0.13;entryX=0;entryY=0.5;")
e("x9", "sm", "rel", "", extra="exitX=1;exitY=0.5;entryX=0;entryY=0.38;")
e("x10", "rel", "app", "publicado", extra="exitX=0.84;exitY=1;entryX=0.5;entryY=0;")
e("x11", "app", "ger", "", extra="startArrow=block;startFill=1;startSize=5;exitX=0;exitY=0.5;entryX=0.5;entryY=0;", pts=[(1694,581)])
e("o1", "rel", "udf", "botões", cor=OR, w=2, extra="exitX=0.17;exitY=1;entryX=0.5;entryY=0;")
e("o2", "udf", "wh3", "grava", cor=OR, w=2, extra="exitX=0;exitY=0.3;entryX=1;entryY=0.5;", pts=[(1345,590),(1345,461)])
e("o3", "udf", "lae", "pedido de envio", cor=OR, w=2, extra="exitX=0;exitY=0.8;entryX=1;entryY=0.5;", pts=[(1540,614),(330,614)])
e("o4", "lae", "outlook", "resposta na conversa", cor=OR, w=2, extra="exitX=0;exitY=0.5;entryX=1;entryY=0.75;", pts=[(240,614),(240,597)])
e("o5", "outlook", "set", "e-mail ao setor", cor=OR, w=2, extra="exitX=0;exitY=0.5;entryX=0.12;entryY=1;", pts=[(40,585)])
e("d3", "pl", "lh", "", cor=FB, w=1, dash=True, extra="endArrow=none;exitX=0.12;exitY=1;entryX=0.5;entryY=0;")
e("d4", "pl", "wh", "", cor=FB, w=1, dash=True, extra="endArrow=none;exitX=0.82;exitY=1;entryX=0.5;entryY=0;")

# Faixa de fluxos
fluxos = [
 ("A", "Fluxo de entrada (diário)", "#475569", ["Setor envia a planilha para o Outlook do gerente", "Logic App de ingestão grava o anexo e o registro no Data Lake", "Pipeline diário: Bronze → Silver → Gold", "Painel atualiza sozinho (Direct Lake)"]),
 ("B", "Fluxo de confirmação", OR, ["Gerente abre Recebimentos e escolhe o e-mail", "Revisa o rascunho e clica Confirmar e enviar", "A função grava a confirmação e o pedido de envio", "Logic App de envio responde na mesma conversa (≤ 1 min)"]),
 ("C", "Fluxo de insights", OR, ["Procedure compara cada indicador com a média (Financeiro: orçado)", "Página Insights mostra 2 indicadores por setor", "Gerente clica Enviar ao gestor e o envio fica registrado", "Gestor do setor recebe a análise por e-mail"]),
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
for i,t in enumerate(["<b>Scripts SQL</b><br>procedures T-SQL", "<b>Script Python</b><br>modelo (TMDL) e função", "<b>Script Python</b><br>páginas (PBIR) e botões", "<b>API REST do Fabric</b><br>publica sem cliques"]):
    chip(f"git_c{i}", t, 290+i*240, 1070, 225, 46, "1", fs=11)
v("custo", "", "rounded=1;arcSize=6;html=1;fillColor=#FFFBEB;strokeColor=#E9C46A;", 1270, 1056, 610, 74)
v("custo_t", "💰 <b>Custos</b><br><font color='#64748B'>capacidade F2 cobrada por hora (pausar fora do uso) · Logic Apps no plano Consumo (&lt; US$ 1/mês) · Storage: centavos</font>", f"text;html=1;fontSize=12;fontColor=#0F172A;align=left;verticalAlign=middle;whiteSpace=wrap;{F}", 1286, 1062, 580, 62)

xml = '<mxGraphModel adaptiveColors="auto" grid="1" gridSize="10" page="1" pageWidth="1900" pageHeight="1150" background="#FFFFFF"><root><mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(cells) + '</root></mxGraphModel>'
out='<mxfile host="app.diagrams.net"><diagram id="arquitetura" name="Arquitetura">'+xml+'</diagram></mxfile>\n'
open(sys.argv[1],"w",encoding="utf-8").write(out)
cfg={"highlight":"none","nav":False,"resize":False,"toolbar":"","lightbox":False,"xml":out}
open(sys.argv[2],"w",encoding="utf-8").write(f'''<!doctype html><html><head><meta charset="utf-8"><link href="https://fonts.googleapis.com/css?family=Inter:400,700" rel="stylesheet"><style>html,body{{margin:0;background:#fff}} #w{{padding:10px;width:1910px}}</style></head><body><div id="w"><div class="mxgraph" data-mxgraph="{html.escape(json.dumps(cfg))}"></div></div><script src="https://viewer.diagrams.net/js/viewer-static.min.js"></script></body></html>''')
import xml.dom.minidom; xml.dom.minidom.parseString(out.encode()); print("ok", len(cells))
