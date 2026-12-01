"""Regenerate coursework pages and PDFs; see tools/README.md."""
import argparse
import json
import posixpath
import re
import subprocess
from html import escape
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

from bs4 import BeautifulSoup
import markdown
import nh3
from weasyprint import HTML
from pypdf import PdfReader, PdfWriter

parser = argparse.ArgumentParser()
parser.add_argument("--original", required=True, type=Path)
parser.add_argument("--fastapi", required=True, type=Path)
args = parser.parse_args()
main_repo = "https://github.com/saksham001k/Backend-Development-"
fast_repo = "https://github.com/saksham001k/fastapi-docker-handson"
site = "https://saksham001k.github.io/Backend-Development-/"
pdf_dir = Path("reports")
pdf_dir.mkdir(exist_ok=True)
original = BeautifulSoup(args.original.read_text(), "html.parser")
rows = []
for tr in original.select("#lab-status tbody tr"):
    name = tr.th.get_text(strip=True)
    topic, source, report = tr.select("td")[:3]
    rows.append((name, topic.get_text(strip=True), source.a["href"].split("/tree/main/")[1], report.a["href"].split("/blob/main/")[1]))
assert len(rows) == 13
pdfs = {p: "reports/" + d.rsplit("/",1)[-1] + ".pdf" for _,_,d,p in rows}

def browse(path):
    return "browse.html?path=" + quote(path, safe="")

def page(title, body, script=""):
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{escape(title)}</title>
<link rel="stylesheet" href="assets/portal.css"></head><body>
<a class="skip" href="#main">Skip to content</a><header class="bar"><div class="wrap">
<a class="brand" href="./">Saksham Katiyar</a><nav aria-label="Main navigation">
<a href="./#lab-status">Lab work</a><a href="./#coursework">Theory</a><a href="./#assignments">Assignments</a><a href="browse.html">Browse files</a></nav></div></header>
{body}
<footer><div class="wrap">Saksham Katiyar · UPES · Backend Development</div></footer>{script}</body></html>
'''

files = {}
allow = {".css",".ejs",".html",".js",".json",".md",".mjs",".py",".sql",".txt",".yaml",".yml",".png",".docx"}
def collect(root, prefix=""):
    for f in subprocess.check_output(["git","-C",str(root),"ls-files","-z"]).decode().split("\0"):
        p = Path(f)
        # Keep source previews limited to coursework and explicit project files.
        if not f or (not prefix and not f.startswith(("Theory/","LAB/","Assignment/","Todo/")) and f != "README.md" and not f.startswith(".github/workflows/")) or any(part.startswith(".") and part != ".github" for part in p.parts) or p.name == "package-lock.json":
            continue
        if p.suffix not in allow and p.name != "Dockerfile" and f != "nginx.conf":
            continue
        k = prefix+f
        if p.suffix in {".png",".docx"}:
            if not prefix:
                files[k] = {"url":quote(f), "image":p.suffix == ".png"}
        else:
            files[k] = {"text":(root/p).read_text(encoding="utf-8",errors="replace")}
collect(Path("."))
collect(args.fastapi, "Docker hands-on/")
dirs = {str(parent) for f in files for parent in Path(f).parents}
assert all(p in files for p in pdfs)

def resolve(url, source=""):
    for repo,prefix in [(main_repo,""),(fast_repo,"Docker hands-on/")]:
        if url.rstrip("/") == repo:
            return browse(prefix.rstrip("/"))
        if url.startswith(repo+"/"):
            suffix = url[len(repo)+1:]
            m=re.match(r"(?:blob|tree)/main(?:/(.*))?$",suffix)
            if m:
                path, _, fragment = (m[1] or "").partition("#")
                path = prefix+unquote(path.rstrip("/"))
                if path in files or path in dirs:
                    return browse(path.rstrip("/")) + ("#"+fragment if fragment else "")
            return url
    if not source or url.startswith("#"):
        return url
    parts = urlsplit(url)
    if not parts.scheme and not parts.netloc and parts.path:
        path = posixpath.normpath(posixpath.join(posixpath.dirname(source),unquote(parts.path)))
        if path in files or path in dirs:
            return browse(path) + ("#"+parts.fragment if parts.fragment else "")
        if path in pdfs.values():
            return path
    return url

def rendered(src, content, printing=False):
    if printing:
        content = re.sub(r"^\[Download report as PDF\]\([^\n]*\)\s*$", "", content, flags=re.M)
    raw = markdown.markdown(content,extensions=["extra","sane_lists","toc"])
    clean = nh3.clean(raw, tags={"p","h1","h2","h3","h4","h5","h6","strong","em","del","s","code","pre","a","ol","ul","li","blockquote","hr","br","img","table","thead","tbody","tr","td","th","dl","dt","dd","div","span","kbd","details","summary","sup","sub"},attributes={"a":{"href","title"},"img":{"src","alt","title"},"*":{"id"}},link_rel="noopener noreferrer")
    dom = BeautifulSoup(clean,"html.parser")
    for a in dom.select("a[href]"):
        a["href"] = resolve(a["href"],src)
        if printing and a["href"].startswith("browse.html"):
            a["href"] = site+a["href"]
    for img in dom.select("img[src]"):
        src_url = img["src"]
        resource = files.get(posixpath.normpath(posixpath.join(posixpath.dirname(src),unquote(src_url))))
        if resource and resource.get("image"):
            img["src"] = resource["url"]
        else:
            img.replace_with(dom.new_string(img.get("alt","")))
    return str(dom)

def download(path,label="↓ PDF",name=""):
    return f'<a class="button" href="{escape(path)}" download aria-label="Download PDF for {escape(name)}">{escape(label)}</a>'

for key, data in files.items():
    if key.endswith(".md"):
        source = data.pop("text")
        data["html"] = rendered(key,source)
        if key in pdfs:
            data["pdf"] = pdfs[key]

Path("assets/coursework.json").write_text(json.dumps(files,ensure_ascii=False,separators=(",",":"))+"\n")
Path("browse.html").write_text(page("Coursework viewer",'''<main id="main" class="wrap">
<div class="reader-top"><a class="button" href="./#lab-status">Lab index</a><a class="button" id="parent" hidden>Parent folder</a></div>
<h1 id="reader-title">Coursework viewer</h1><div class="panel" id="content" aria-live="polite">Loading coursework…</div></main>''','<script src="assets/reader.js" defer></script>'))

def lab_table(title, entries):
    out = f'<h3>{title}</h3><div class="tablebox"><table><thead><tr><th scope="col">Item</th><th scope="col">Topic</th><th scope="col">Files</th><th scope="col">Report</th><th scope="col">Download</th></tr></thead><tbody>'
    for name,topic,folder,report in entries:
        out+=f'<tr><th scope="row">{escape(name)}</th><td class="topic">{escape(topic)}</td><td class="actions"><a class="button" href="{browse(folder)}" aria-label="Files for {escape(name)}">Files</a></td><td class="actions"><a class="button" href="{browse(report)}" aria-label="Read report for {escape(name)}">Read report</a></td><td class="actions">{download(pdfs[report],"↓ PDF",name)}</td></tr>'
    return out+'</tbody></table></div>'

def retained(sid):
    s = original.select_one("#"+sid)
    if not s: return ""
    s["class"]=["panel"]
    for a in s.select("a[href]"):
        new=resolve(a["href"])
        if new.startswith("browse.html"):
            a["href"]=new
            a.attrs.pop("target",None)
            if "↗" in a.get_text():
                a.string=a.get_text(strip=True).replace(" ↗","")
        elif a["href"].startswith(fast_repo+"/actions/"):
            a.decompose()
    return str(s)

hero='''<div class="hero"><div class="wrap"><div class="eyebrow">UPES · Semester 5 · CSFS3008P</div>
<h1>Backend Development</h1><p>My lab experiments, theory work and course assignments in one place.</p>
<a class="button" href="#lab-status">View lab work</a></div></div>'''
lab = '''<section id="lab-status"><div class="section-head"><div><p class="tag">Practical work</p><h2>Lab reports</h2><p>11 experiments · 2 exam applications</p></div>
<a class="button primary" href="reports/all-lab-reports.pdf" download>↓ Download all reports</a></div>'''
lab += lab_table("Exam applications", rows[:2])+lab_table("Experiments", rows[2:])+"</section>"
theory = '''<section id="coursework" class="panel"><p class="tag">Course notes</p><h2>Theory coursework</h2><p>Exercises, source files and run instructions.</p><p><a href="browse.html?path=Theory%2FREADME.md">Theory index</a> · <a href="browse.html?path=Theory">Browse theory files</a></p></section>'''
extra = "".join(retained(x) for x in ["unit2","unit3","unit4","assignments"])
Path("index.html").write_text(page("Backend Development · Saksham Katiyar",hero+'<main class="wrap" id="main">'+lab+theory+extra+'<section id="repository" class="panel"><h2>Coursework files</h2><p>Browse source, reports and setup instructions.</p><a class="button" href="browse.html">Open file browser</a></section></main>'))

print_css = """@page{size:A4;margin:18mm 17mm 18mm}body{font:11pt/1.48 system-ui;color:#172821}h1,h2,h3,caption{line-height:1.15;break-after:avoid}h1{font: bold 26pt Georgia;color:#185340}h2{font-size:17pt}h3{font-size:13pt}p,li{orphans:3;widows:3;overflow-wrap:anywhere}a{color:#185340}img{display:block;max-width:100%;max-height:140mm;object-fit:contain;break-inside:avoid}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#eef3ef;padding:8pt;font-size:9pt}code{overflow-wrap:anywhere}table{width:100%;border-collapse:collapse;font-size:9.5pt;overflow-wrap:anywhere}tr{break-inside:avoid}th,td{border-bottom:1px solid #d8e1d9;text-align:left;padding:5pt}thead{background:#e7efe8}header{border-bottom:1px solid #b7c8bf;padding-bottom:7pt;color:#185340;font-size:9pt;letter-spacing:.06em}"""
def print_pdf(path,title,html):
    footer = '@page{@bottom-center{content:counter(page) " / " counter(pages);font:9pt sans-serif;color:#51615a}}'
    markup = f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{escape(title)}</title><style>{print_css}{footer}</style></head><body><header>UPES · BACKEND DEVELOPMENT · SAKSHAM KATIYAR</header>{html}</body></html>'
    HTML(string=markup,base_url=Path.cwd().as_uri()+"/").write_pdf(path)
toc = []
number = 2
for name, topic, folder, slug in rows:
    out=pdfs[slug]
    print_pdf(out,name,rendered(slug,Path(slug).read_text(),True))
    count=len(PdfReader(out).pages)
    toc.append((name,topic,number))
    number+=count
print_pdf("/tmp/audit-contents.pdf","Lab report collection",'<h1>Backend Development</h1><p>Lab report collection · 11 experiments and 2 exam applications</p><h2>Contents</h2><table><thead><tr><th>Item</th><th>Topic</th><th>Page</th></tr></thead><tbody>'+''.join(f'<tr><td>{escape(n)}</td><td>{escape(t)}</td><td>{p}</td></tr>' for n,t,p in toc)+'</tbody></table>')
assert len(PdfReader("/tmp/audit-contents.pdf").pages)==1
writer=PdfWriter()
writer.add_metadata({"/Title":"Backend Development — Lab Reports","/Author":"Saksham Katiyar"})
writer.append("/tmp/audit-contents.pdf", outline_item="Contents")
for name, _, _, src in rows:
    writer.append(pdfs[src],outline_item=name)
assert len(writer.pages)==number-1
writer.write(pdf_dir/"all-lab-reports.pdf")
writer.close()
for src, pdf in pdfs.items():
    path=Path(src)
    text=path.read_text()
    target=posixpath.relpath(pdf,str(path.parent))
    line=f"[Download report as PDF]({target})"
    if line not in text:
        first,sep,rest=text.partition("\n")
        path.write_text(first+sep+"\n"+line+"\n\n"+rest.lstrip("\n"))
print(f"Verified {len(rows)} PDFs and {number-1} combined pages")
