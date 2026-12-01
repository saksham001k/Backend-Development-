# Rebuild the coursework reader and report downloads

The site ships prebuilt static files. From the repository root, use Python with WeasyPrint and its system libraries installed:

```bash
python -m pip install markdown beautifulsoup4 nh3 weasyprint pypdf
git show 5cadbfcd4abe5622112f7bc11bba912640b7be78:index.html > /tmp/coursework-structure.html
git clone https://github.com/saksham001k/fastapi-docker-handson.git ../fastapi-docker-handson
python tools/build_audit.py --original /tmp/coursework-structure.html --fastapi ../fastapi-docker-handson
python -m http.server 8000
```

If the Docker repository is already cloned, point `--fastapi` at that checkout. The base HTML provides the lab order and theory section copy; the Markdown, screenshots and code previews are read from the current checkouts. Use the local HTTP server to preview the reader.
