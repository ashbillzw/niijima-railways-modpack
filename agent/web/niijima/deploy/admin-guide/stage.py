"""Stage the guide separately from dist. Never copy private roster state."""
import re
import shutil
from pathlib import Path

here = Path(__file__).resolve().parent
build = here.parents[4] / "build"


def stage(output, key):
    if not re.fullmatch("[0-9a-f]{32}", key):
        raise ValueError("Expected a 32 digit lowercase hex path")
    site = output / "site"
    site.mkdir(parents=True, exist_ok=True)
    for f in ("index.html", "guide.js", "guide.css", "translations.js"):
        shutil.copyfile(here / f, site / f)
    for f in ("roster.py", "niijima-guide.service"):
        shutil.copyfile(here / f, output / f)
    prefix = f"/tools/{key}/"
    headers = """    access_log off;
    add_header Cache-Control "private, no-store" always;
    add_header X-Robots-Tag "noindex, nofollow, noarchive" always;
    add_header Referrer-Policy no-referrer always;
    add_header Content-Security-Policy "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'" always;
    limit_except GET { deny all; }"""
    locations = [f"""location ^~ {prefix} {{
    alias /usr/local/lib/niijima-guide/site/;
    autoindex off;
    index index.html;
{headers}
}}"""]
    for sid in ("create-cn", "train-cn"):
        locations.append(f"""location = {prefix}{sid}.json {{
    alias /var/lib/niijima-guide/lists/{sid}.json;
    default_type application/json;
{headers}
}}""")
    (output / "guide-location.conf").write_text("\n\n".join(locations) + "\n", encoding="ascii")


if __name__ == "__main__":
    stage(build / "admin-guide", (build / "admin-guide.path").read_text(encoding="ascii").strip())
