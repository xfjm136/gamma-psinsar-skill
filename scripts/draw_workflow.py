"""Render the approved PS workflow layout in Chinese and English, without private case metadata."""
from pathlib import Path
from html import escape
import argparse,json,re
from reportlab.pdfbase.pdfmetrics import Font
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
import math
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor

BASE = Path(__file__).resolve().parents[1]

def render(language, output, font=None):
    stages={s["id"] for s in json.loads((BASE/"scripts/workflow_spec.json").read_text(encoding="utf-8"))}
    mapping=json.loads((BASE/"assets/figure_stage_map.json").read_text(encoding="utf-8"))
    if set(mapping["nodes"].values())|set(mapping["annotations"].values()) != stages:
        raise ValueError("Diagram does not cover canonical workflow")
    labels = json.loads((BASE/"assets/figure_labels.en.json").read_text(encoding="utf-8"))
    def translate(value):
        if language=="en" and re.search(r"[\u4e00-\u9fff]", value):
            if value not in labels: raise ValueError("Missing English translation: "+value)
            return labels[value]
        return value
    OUT = output
    W, H = 1200, 1140
    body_font, bold_font = "Song", "Hei"
    if language == "zh":
        candidate = font or Path("C:/Windows/Fonts/simsun.ttc")
        if candidate.is_file():
            pdfmetrics.registerFont(TTFont("Song", str(candidate), subfontIndex=0))
            pdfmetrics.registerFont(TTFont("Hei", str(candidate), subfontIndex=0))
        else:
            pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
            body_font = bold_font = "STSong-Light"
    else:
        roman=next((p for p in [Path("C:/Windows/Fonts/times.ttf"),Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf")] if p.is_file()),None)
        if roman:
            pdfmetrics.registerFont(TTFont("Song",str(roman)))
            pdfmetrics.registerFont(TTFont("Hei",str(roman)))
        else:
            pdfmetrics.registerFont(Font("Song", "Times-Roman", "WinAnsiEncoding"))
            pdfmetrics.registerFont(Font("Hei", "Times-Bold", "WinAnsiEncoding"))
    C = canvas.Canvas(str(OUT / f"workflow_{language}.pdf"), pagesize=(W, H))
    C.setTitle("PS-InSAR workflow and inversion models")
    C.setAuthor("PS-InSAR Skill Contributors")
    SVG = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        '<title>PS-InSAR数据处理流程</title>',
        '<desc>数据准备、影像预处理、PS点筛选与网络反演、大气与潮汐改正、结果检验和成果输出。</desc>',
        '<rect width="1200" height="1140" fill="white"/>',
    ]
    C.setFillColor(HexColor("#FFFFFF"))
    C.rect(0, 0, W, H, fill=1, stroke=0)
    INK, BORDER = "#202020", "#404040"
    PALETTE = {"data": "#F3F3F3", "pre": "#F1F4F6", "ps": "#EAF1F7",
               "corr": "#F7F0E7", "qc": "#F1EFF5", "mdl": "#F3F0E7", "out": "#EDF3E8"}
    NODES, EDGES, GROUPS = {}, [], {}

    def rect(x, y, w, h, fill="white", stroke=BORDER, width=1.15, dashed=False):
        C.setFillColor(HexColor("#FFFFFF" if fill == "white" else fill))
        C.setStrokeColor(HexColor(stroke))
        C.setLineWidth(width)
        C.setDash(6, 4) if dashed else C.setDash()
        C.rect(x, H-y-h, w, h, fill=1, stroke=1)
        C.setDash()
        dash = ' stroke-dasharray="6 4"' if dashed else ""
        SVG.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"{dash}/>')

    def polygon(points, fill="white", width=1.15):
        C.setFillColor(HexColor("#FFFFFF" if fill == "white" else fill))
        C.setStrokeColor(HexColor(BORDER))
        C.setLineWidth(width)
        p = C.beginPath()
        p.moveTo(points[0][0], H-points[0][1])
        for x, y in points[1:]:
            p.lineTo(x, H-y)
        p.close()
        C.drawPath(p, fill=1, stroke=1)
        coords = " ".join(f"{x},{y}" for x,y in points)
        SVG.append(f'<polygon points="{coords}" fill="{fill}" stroke="{BORDER}" stroke-width="{width}"/>')

    def text(x, y, content, size=18, bold=False, anchor="middle"):
        content = translate(content)
        font = bold_font if bold else body_font
        C.setFont(font, size)
        C.setFillColor(HexColor(INK))
        if anchor == "middle":
            C.drawCentredString(x, H-y, content)
        else:
            C.drawString(x, H-y, content)
        family = ("'SimHei',sans-serif" if bold else "'SimSun',serif") if language == "zh" else "'Times New Roman',serif"
        SVG.append(f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" fill="{INK}" text-anchor="{anchor}">{escape(content)}</text>')

    def panel(key, title, x, y, w, h):
        rect(x, y, w, h, PALETTE[key], width=1.1, dashed=True)
        text(x+16, y+25, title, 17, bold=True, anchor="start")
        GROUPS[key] = {"title":translate(title), "nodes":[]}

    def node(key, label, x, y, w, h, group, sub="", shape="box", size=18):
        if shape == "stack":
            rect(x+8, y-8, w, h, "white")
            rect(x+4, y-4, w, h, "white")
            rect(x, y, w, h, "white")
        elif shape == "diamond":
            polygon([(x+w/2,y),(x+w,y+h/2),(x+w/2,y+h),(x,y+h/2)])
        elif shape == "input":
            polygon([(x+15,y),(x+w,y),(x+w-15,y+h),(x,y+h)])
        else:
            rect(x, y, w, h)
        label, sub = translate(label), translate(sub)
        if pdfmetrics.stringWidth(label, body_font, size) > w-22:
            size = size*(w-22)/pdfmetrics.stringWidth(label, body_font, size)
        sub_size = min(15, 15*(w-20)/max(pdfmetrics.stringWidth(sub, body_font, 15),1))
        if sub:
            if pdfmetrics.stringWidth(sub, body_font, sub_size) > w-19:
                raise ValueError(f"Subtitle exceeds node {key}")
            text(x+w/2, y+h/2-3, label, size)
            text(x+w/2, y+h/2+18, sub, sub_size)
        else:
            text(x+w/2, y+h/2+size*.33, label, size)
        NODES[key] = {"label":translate(label), "sub":translate(sub), "group":group}
        GROUPS[group]["nodes"].append(key)

    def line(points, arrow=True, dashed=False):
        C.setStrokeColor(HexColor(INK))
        C.setFillColor(HexColor(INK))
        C.setLineWidth(1.3)
        C.setDash(5,3) if dashed else C.setDash()
        p = C.beginPath()
        p.moveTo(points[0][0], H-points[0][1])
        for x,y in points[1:]:
            p.lineTo(x,H-y)
        C.drawPath(p)
        C.setDash()
        coords = " ".join(f"{x},{y}" for x,y in points)
        dash = ' stroke-dasharray="5 3"' if dashed else ""
        SVG.append(f'<polyline points="{coords}" fill="none" stroke="{INK}" stroke-width="1.3"{dash}/>')
        if arrow:
            (ax,ay),(bx,by) = points[-2:]
            angle = math.atan2(by-ay,bx-ax)
            head=[(bx,by),(bx-7*math.cos(angle-.42),by-7*math.sin(angle-.42)),
                  (bx-7*math.cos(angle+.42),by-7*math.sin(angle+.42))]
            polygon(head, INK, .6)

    def edge(a,b,points,dashed=False):
        line(points, dashed=dashed)
        EDGES.append((a,b,dashed))


    text(W/2,32,"PS-InSAR 数据处理流程与反演模型",25,bold=True)
    panel("data","数据准备",24,56,1152,112)
    panel("pre","影像预处理",24,194,700,94)
    panel("ps","PS网络建立与形变反演",24,314,700,660)
    panel("corr","大气与潮汐改正",760,194,416,262)
    panel("mdl","相位与形变模型",760,478,416,234)
    panel("qc","稳健性检验与独立验证",760,742,416,232)
    panel("out","成果输出",24,1010,1152,94)

    node("slc","Sentinel-1 SLC影像",45,92,245,58,"data",
         "升降轨分别处理","stack")
    node("aux","精密轨道与DEM",330,92,373,58,"data",
         "精轨与DEM高程基准核验","input")
    node("met","ERA5气象场 / PySolid固体潮",795,92,346,58,"data",shape="input")
    node("import","影像导入与参考几何",45,228,200,44,"pre",size=17)
    node("reg","TOPS精密配准",275,228,200,44,"pre","强度匹配与ESD",size=17)
    node("mask","配准检验与区域掩膜",505,228,198,44,"pre",size=17)

    node("candidate","幅度离散度筛选",55,353,260,46,"ps")
    node("network","空间网络构建",55,427,260,46,"ps")
    node("arc","空间弧联合参数估计",55,550,260,52,"ps","GAMMA def_mod_pt")
    node("unwrap","时空解缠与相位重建",55,626,260,48,"ps")
    node("gate","相干性与闭合检验",65,712,240,70,"ps",shape="diamond",size=17)
    node("backbone","PS骨干点确定",55,811,260,50,"ps")
    node("ifg","多参考点目标干涉",410,353,280,46,"ps","时空基线筛选与点相位提取")
    node("geom","平地与地形相位去除",410,427,280,46,"ps")
    node("correct","大气与潮汐相位改正",410,501,280,46,"ps")
    node("reject","剔除不一致弧段",410,718,280,58,"ps","补连边方案另行重算检验")
    node("dense","多锚点一致性检验与加密",410,811,280,50,"ps")
    node("model","速率与逐景位移恢复",230,908,320,50,"ps","联合估计高程，保留非线性变化")

    node("delay","干湿延迟与固体潮计算",795,236,346,48,"corr","ERA5 / PySolid")
    node("project","观测几何投影",795,306,346,48,"corr")
    node("phase","各景相位改正量",795,376,346,48,"corr")
    node("arc_model","弧段相位模型",795,523,346,60,"mdl",
         "φ = a·Δv + b·Δh + r")
    node("epoch_model","历元相位模型",795,624,346,60,"mdl",
         "φ(t) = c + a(t)v + H(t)h + r(t)")

    node("robust","参数与参考敏感性检验",790,785,356,54,"qc",
         "阈值、日期取舍、参考组与整周分支")
    node("independent","独立影像验证",790,905,356,54,"qc",
         "预留景，短基线与跨年预测检验")
    node("geocode","地理编码",868,980,200,30,"out",size=17)
    node("rate","平均LOS形变速率",45,1049,250,40,"out",size=18)
    node("series","LOS位移时间序列",320,1049,250,40,"out",size=18)
    node("quality","逐点质量与不确定性",595,1049,270,40,"out",size=18)
    node("candidate_area","沉降候选区",890,1049,265,40,"out",size=18)

    line([(167.5,150),(167.5,182)],arrow=False)
    line([(516.5,150),(516.5,182),(145,182)],arrow=False)
    line([(145,182),(145,228)])
    EDGES.extend([("slc","import",False),("aux","import",False)])
    edge("import","reg",[(245,250),(275,250)])
    edge("reg","mask",[(475,250),(505,250)])
    edge("mask","candidate",[(604,272),(604,303),(365,303),(365,344),(185,344),(185,353)])
    edge("mask","ifg",[(550,303),(550,353)])
    edge("candidate","network",[(185,399),(185,427)])
    edge("candidate","ifg",[(315,376),(410,376)])
    edge("network","arc",[(185,473),(185,550)])
    edge("ifg","geom",[(550,399),(550,427)])
    edge("geom","correct",[(550,473),(550,501)])
    edge("correct","arc",[(550,547),(550,576),(315,576)])
    edge("arc","unwrap",[(185,602),(185,626)])
    edge("unwrap","gate",[(185,674),(185,712)])
    edge("gate","backbone",[(185,782),(185,811)])
    text(200,804,"通过",13,anchor="start")
    edge("gate","reject",[(305,747),(410,747)])
    text(358,738,"不通过",13)
    edge("backbone","dense",[(315,836),(410,836)])
    edge("dense","model",[(550,861),(550,891),(390,891),(390,908)])
    edge("met","delay",[(968,150),(968,236)])
    edge("delay","project",[(968,284),(968,306)])
    edge("project","phase",[(968,354),(968,376)])
    edge("phase","correct",[(968,424),(968,469),(738,469),(738,524),(690,524)])
    edge("arc_model","arc",[(795,553),(735,553),(735,611),(330,611),(330,590),(315,590)],True)
    edge("epoch_model","model",[(795,654),(705,654),(705,898),(390,898),(390,908)],True)
    edge("model","robust",[(550,933),(746,933),(746,812),(790,812)])
    edge("robust","independent",[(968,839),(968,905)])
    rect(906,861,124,23,PALETTE["qc"],stroke=PALETTE["qc"],width=0)
    text(968,878,"模型与参数固定",15)
    edge("independent","geocode",[(968,959),(968,980)])
    line([(968,1010),(968,1035),(170,1035)],arrow=False)
    for key,cx in [("rate",170),("series",445),("quality",730),("candidate_area",1022.5)]:
        if cx>968:
            line([(968,1035),(cx,1035)],arrow=False)
        line([(cx,1035),(cx,1049)])
        EDGES.append(("geocode",key,False))

    text(550,651,"模型相干性：按训练标定",14)
    text(550,677,"时空闭合：按一致性界限验收",14)
    text(968,607,"v：速率；h：残余高程；r：模型残差",13)
    text(968,702,"a、b、H由成像时间与观测几何确定",13)
    text(W/2,1127,"注：虚线表示模型约束。升降轨分别处理，结果采用内部相对基准，逐景位移保留模型残差。",14)
    if set(NODES)!=set(mapping["nodes"]): raise ValueError("Diagram node mapping is incomplete")
    C.showPage()
    C.save()
    SVG.append("</svg>")
    (OUT/f"workflow_{language}.svg").write_text("\n".join(SVG),encoding="utf-8")
    m=["flowchart TB"]
    for k,g in GROUPS.items():
        m.append(f'    subgraph {k}["{g["title"]}"]')
        m.append("        direction TB")
        for key in g["nodes"]:
            v=NODES[key]
            label=v["label"]+("<br/>"+v["sub"] if v["sub"] else "")
            if key=="gate":
                m.append(f'        {key}{{"{label}"}}')
            else:
                m.append(f'        {key}["{label}"]')
        m.append("    end")
    for a,b,dashed in EDGES:
        op="-.->" if dashed else "-->"
        tag={"gate,backbone":"通过","gate,reject":"不通过",
             "robust,independent":"模型与参数固定"}.get(a+","+b)
        m.append(f"    {a} {op}{'|'+tag+'|' if tag else ''} {b}")
    for k,col in PALETTE.items():
        m.append(f"    style {k} fill:{col},stroke:#404040,stroke-dasharray:6 4")
    (OUT/f"workflow_{language}.mmd").write_text("\n".join(m)+"\n",encoding="utf-8")
    print("Created workflow with arc/epoch models, phase acceptance and independent validation.")



def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=BASE/"assets/figures")
    parser.add_argument("--font",type=Path)
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    for language in ["zh","en"]:render(language,args.output,args.font)
if __name__=="__main__":main()
