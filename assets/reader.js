const p = new URLSearchParams(location.search).get("path") || "";
const main = document.querySelector("#content");
const title = document.querySelector("#reader-title");
const link = (path) => "browse.html?path=" + encodeURIComponent(path);
const el = (tag, value) => {const node = document.createElement(tag); node.textContent = value; return node;};
async function show() {
  const res = await fetch("assets/coursework.json");
  if (!res.ok) throw Error("Coursework index is unavailable");
  const files = await res.json();
  const name = p.split("/").pop() || "Coursework files";
  title.textContent = name;
  document.title = name + " · Saksham Katiyar";
  const file = Object.hasOwn(files,p) ? files[p] : null;
  main.replaceChildren();
  if (file) {
    if (file.pdf) {
      const pdf = el("a","↓ Download PDF"); pdf.href = file.pdf; pdf.download = ""; pdf.className = "button primary";
      document.querySelector(".reader-top").append(pdf);
    }
    if (file.html !== undefined) {
      // HTML is sanitized by tools/build_audit.py before it is published.
      const article = document.createElement("article"); article.innerHTML = file.html; main.append(article);
    } else if (file.url) {
      if (file.image) { const img = document.createElement("img"); img.src = file.url; img.alt = name; main.append(img); }
      else {const a=el("a","Download file"); a.href=file.url; a.download=""; main.append(a);}
    } else {
      const pre = document.createElement("pre"); pre.append(el("code",file.text)); main.append(pre);
    }
    if (location.hash) document.getElementById(decodeURIComponent(location.hash.slice(1)))?.scrollIntoView();
    return;
  }
  const prefix = p ? p + "/" : "";
  const children = new Map();
  for (const path of Object.keys(files)) {
    if (!path.startsWith(prefix)) continue;
    const [first, ...rest] = path.slice(prefix.length).split("/");
    children.set(first, rest.length > 0);
  }
  if (!children.size) {main.append(el("p","This file is not available in the coursework viewer."));return;}
  const list = document.createElement("ul"); list.className="source-list";
  for (const [name,dir] of [...children].sort((a,b)=>Number(b[1])-Number(a[1])||a[0].localeCompare(b[0]))) {
    const item = document.createElement("li"); const a = el("a", name + (dir ? "/" : ""));
    a.href = link(prefix+name); item.append(a); list.append(item);
  }
  main.append(list);
}
const up = document.querySelector("#parent");
if (p) {up.hidden=false; up.href=link(p.split("/").slice(0,-1).join("/"));}
show().catch(()=>{main.textContent="The coursework could not load. Refresh the page or return to the lab index.";});
