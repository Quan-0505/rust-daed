#!/usr/bin/env python3
"""Inject OpenWrt LuCI inline embed assets (?embed=1) into a built DaedNext dist directory."""
import pathlib
import shutil
import sys

LOADER_SNIPPET = (
    "    <script>(function(){var s=location.search||'',h=location.hash||'';"
    "if(/[?&]embed=1(?:&|$)/.test(s)||/[?&]embed=1(?:&|$)/.test(h))"
    "{document.documentElement.classList.add('openwrt-luci-embed','u60-luci-embed');}})();</script>\n"
    '    <link rel="stylesheet" href="./embed-luci.css">\n'
    '    <script defer src="./embed-luci.js"></script>\n'
)


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(f"Usage: {sys.argv[0]} <web_dist_dir>")
    repo = pathlib.Path(__file__).resolve().parents[1]
    luci_dir = repo / "source" / "luci"
    web_dir = pathlib.Path(sys.argv[1]).resolve()
    index_path = web_dir / "index.html"
    if not index_path.is_file():
        raise SystemExit(f"Missing index.html in {web_dir}")

    for name in ("embed-luci.css", "embed-luci.js"):
        src = luci_dir / name
        dst = web_dir / name
        if not src.is_file() or src.stat().st_size == 0:
            raise SystemExit(f"Missing source asset: {src}")
        shutil.copyfile(src, dst)
        dst.chmod(0o644)

    html = index_path.read_text(encoding="utf-8")
    if "embed-luci.css" not in html:
        if "</head>" not in html:
            raise SystemExit(f"Missing </head> tag in {index_path}")
        html = html.replace("</head>", LOADER_SNIPPET + "</head>", 1)
        index_path.write_text(html, encoding="utf-8", newline="\n")
    index_path.chmod(0o644)

    final_html = index_path.read_text(encoding="utf-8")
    assert "embed-luci.css" in final_html and "embed-luci.js" in final_html
    assert (web_dir / "embed-luci.css").stat().st_size > 0
    assert (web_dir / "embed-luci.js").stat().st_size > 0
    print(f"Injected OpenWrt LuCI embed assets into {web_dir}")


if __name__ == "__main__":
    main()
