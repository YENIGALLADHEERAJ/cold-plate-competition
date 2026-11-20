"""Build the white paper (.docx) from the official template + results.json + figures.
Markup in text: _{sub}  ^{sup}  *italic*  **bold**.   Usage: py build_paper.py"""
import json, re, zipfile, os, struct
from xml.sax.saxutils import escape
HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(HERE, "..", "White Paper Template.docx")
OUT = os.path.join(HERE, "white_paper.docx")
r = json.load(open(os.path.join(HERE, "results.json")))
from content import content, appendix, abstract, table_values    # text lives in content.py

def runs(text, base=""):
    out = []
    for tok in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|_\{[^}]*\}|\^\{[^}]*\})", text):
        if not tok: continue
        rp = base
        if tok.startswith("**"): tok, rp = tok[2:-2], rp + "<w:b/><w:bCs/>"
        elif tok.startswith("*"): tok, rp = tok[1:-1], rp + "<w:i/><w:iCs/>"
        elif tok.startswith("_{"): tok, rp = tok[2:-1], rp + '<w:vertAlign w:val="subscript"/>'
        elif tok.startswith("^{"): tok, rp = tok[2:-1], rp + '<w:vertAlign w:val="superscript"/>'
        out.append('<w:r>%s<w:t xml:space="preserve">%s</w:t></w:r>' % ("<w:rPr>%s</w:rPr>" % rp if rp else "", escape(tok)))
    return "".join(out)
def P(style, text, ppr=""):
    return '<w:p><w:pPr><w:pStyle w:val="%s"/>%s</w:pPr>%s</w:p>' % (style, ppr, runs(text))

media = []
def png_size(fn):
    with open(fn, "rb") as f: d = f.read(24)
    return struct.unpack(">II", d[16:24])
def FIG(fn, caption, width_in=3.35):
    w, h = png_size(fn); cx = int(width_in * 914400); cy = int(cx * h / w)
    rid = "rIdImg%d" % (len(media) + 1); media.append((rid, fn)); n = len(media)
    pic = ('<w:p><w:pPr><w:jc w:val="center"/><w:spacing w:before="120" w:after="0"/></w:pPr><w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
           '<wp:extent cx="%d" cy="%d"/><wp:docPr id="%d" name="Figure %d"/><a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
           '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
           '<pic:nvPicPr><pic:cNvPr id="%d" name="fig%d.png"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="%s"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
           '<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="%d" cy="%d"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic>'
           '</wp:inline></w:drawing></w:r></w:p>') % (cx, cy, 1000 + n, n, 1000 + n, n, rid, cx, cy)
    return pic + P("figurecaption", caption)

def build_blocks(items):
    xml = []
    for it in items:
        kind = it[0]
        if kind == "fig": xml.append(FIG(os.path.join(HERE, it[1]), it[2], *(it[3:] or [])))
        elif kind == "raw": xml.append(it[1])
        else: xml.append(P(kind, it[1]))
    return "".join(xml)

z = zipfile.ZipFile(TPL); doc = z.read("word/document.xml").decode("utf8")
b0 = doc.index("<w:body>") + 8
blocks = re.findall(r"<w:p[ >].*?</w:p>|<w:tbl>.*?</w:tbl>", doc[b0:], flags=re.S)
tail = doc[doc.rindex("<w:sectPr"):]
# --- Table I
tbl = blocks[13]
tbl = tbl.replace("Basekube", "Baseline")
def fill(tbl, label, val):
    for row in re.findall(r"<w:tr[ >].*?</w:tr>", tbl, flags=re.S):
        txt = "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", row))
        cells = re.findall(r"<w:tc>.*?</w:tc>", row, flags=re.S)
        if txt.replace("  ", " ").startswith(label) and len(cells) == 2:
            c = cells[1]; k = c.rindex("</w:p>")
            c2 = c[:k] + '<w:r><w:rPr><w:b/><w:sz w:val="16"/><w:szCs w:val="16"/></w:rPr><w:t>%s</w:t></w:r>' % escape(val) + c[k:]
            return tbl.replace(row, row.replace(c, c2))
    raise KeyError(label)
for label, val in table_values(r):
    tbl = fill(tbl, label, val)
# keep the template's FoM definition paragraphs (with their equations): blocks 15..21
fom_def = "".join(blocks[15:22])
# organizers' correction (Nov 19, 2026): dP = P_inlet - P_outlet (positive), template still reads P_out - P_inlet
_i = fom_def.index("<m:t>out</m:t>"); _j = fom_def.index("<m:t>inlet</m:t>", _i)
assert fom_def.count("<m:t>out</m:t>") == 1
fom_def = fom_def[:_j] + "<m:t>outlet</m:t>" + fom_def[_j + len("<m:t>inlet</m:t>"):]     # second subscript first (index unchanged before it)
fom_def = fom_def[:_i] + "<m:t>inlet</m:t>" + fom_def[_i + len("<m:t>out</m:t>"):]
title = blocks[0]; authors = "".join(blocks[1:6])
body = build_blocks(content(r, tbl, fom_def))
abs_xml = blocks[6]
abs_xml = re.sub(r"(<w:p[ >].*?</w:pPr>).*(</w:p>)", lambda m: m.group(1) + runs(abstract(r), "<w:b/><w:bCs/>").replace("<w:r>", "<w:r>", 1) + m.group(2), abs_xml, flags=re.S)
abs_xml = abs_xml.replace("<w:r><w:rPr><w:b/><w:bCs/></w:rPr><w:t xml:space=\"preserve\">", "<w:r><w:rPr><w:b/><w:bCs/></w:rPr><w:t xml:space=\"preserve\">", 1)
kw = P("Keywords", "*Index Terms*—cold plate competition, additive manufacturing, manifold microchannel, conjugate heat transfer, GPU/HBM cooling")
sect2 = blocks[41]
newbody = title + authors + abs_xml + kw + body + sect2 + blocks[42] + blocks[43] + build_blocks(appendix(r))
newdoc = doc[:b0] + newbody + tail
# --- write package (+ images)
zo = zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED)
for it in z.infolist():
    data = z.read(it.filename)
    if it.filename == "word/document.xml": data = newdoc.encode("utf8")
    elif it.filename == "word/_rels/document.xml.rels":
        s = data.decode("utf8"); add = "".join('<Relationship Id="%s" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/fig%d.png"/>' % (rid, i + 1) for i, (rid, _) in enumerate(media))
        data = s.replace("</Relationships>", add + "</Relationships>").encode("utf8")
    elif it.filename == "[Content_Types].xml":
        s = data.decode("utf8")
        if 'Extension="png"' not in s: s = s.replace("<Default Extension=\"rels\"", '<Default Extension="png" ContentType="image/png"/><Default Extension="rels"')
        data = s.encode("utf8")
    zo.writestr(it, data)
for i, (rid, fn) in enumerate(media): zo.write(fn, "word/media/fig%d.png" % (i + 1))
zo.close(); print("wrote", OUT, "figures:", len(media))
