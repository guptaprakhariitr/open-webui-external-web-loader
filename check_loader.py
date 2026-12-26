#!/usr/bin/env python3
"""Test an Open WebUI external web loader before you save its URL in the settings.

Sends the same JSON request as Open WebUI (POST {"urls": [...]}, Bearer key), checks the answer format,
and looks for one known fact on each page in pages.json. Python 3.9+, no packages.

  LOADER_KEY=... python3 check_loader.py https://your-loader.example/path
  python3 check_loader.py --plain            # baseline: a plain download without JavaScript or PDF support
"""
import argparse, html, json, os, pathlib, re, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).parent


def squash(text):
    """Compare words only: ignore markdown marks, line breaks and case."""
    return re.sub(r"\s+", " ", re.sub(r"[*_`\[\]#|\\]", "", html.unescape(text))).lower()


def ask_loader(page, args):
    body = json.dumps({"urls": [page["url"]]}).encode()
    headers = {"Content-Type": "application/json", "User-Agent": args.user_agent,
               "Authorization": "Bearer " + os.environ.get("LOADER_KEY", "")}
    with urllib.request.urlopen(urllib.request.Request(args.url, body, headers), timeout=args.timeout) as r:
        answer = json.load(r)
    if not isinstance(answer, list):
        raise ValueError("format: the answer must be a JSON list")
    if not answer:
        raise ValueError("no page in the answer")
    doc = answer[0]
    if not isinstance(doc, dict) or not isinstance(doc.get("page_content"), str) or not isinstance(doc.get("metadata"), dict):
        raise ValueError("format: each entry needs page_content (text) and metadata (object)")
    if doc["metadata"].get("source") != page["url"]:
        return doc["page_content"], "metadata.source is not the address that was asked for"
    return doc["page_content"], ""


def plain(page, args):
    headers = {"User-Agent": args.user_agent, "Accept": "text/html,*/*"}
    with urllib.request.urlopen(urllib.request.Request(page["url"], None, headers), timeout=args.timeout) as r:
        raw = r.read(20_000_000).decode("utf-8", "replace")
    raw = re.sub(r"<(script|style|noscript)\b.*?</\1>", " ", raw, flags=re.S | re.I)
    return re.sub(r"<[^>]+>", " ", raw), ""


def check(page, args):
    start, note, text = time.time(), "", ""
    try:
        text, note = (plain if args.plain else ask_loader)(page, args)
    except urllib.error.HTTPError as e:
        note = f"HTTP {e.code}"
    except (OSError, ValueError) as e:
        note = str(e)[:80]
    found = squash(page["fact"]) in squash(text)
    return {**page, "found": found, "characters": len(text), "seconds": round(time.time() - start, 1), "note": note}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("url", nargs="?", help="the loader URL, as you would type it in Open WebUI")
    p.add_argument("--plain", action="store_true", help="test a plain download instead of a loader")
    p.add_argument("--parallel", type=int, default=1, help="pages at the same time (default 1)")
    p.add_argument("--timeout", type=float, default=60)
    p.add_argument("--user-agent", default="open-webui-loader-check/1.0")
    p.add_argument("--json", metavar="FILE", help="also write the results to this file")
    args = p.parse_args()
    if bool(args.url) == args.plain:
        p.error("give a loader URL, or --plain")
    pages = json.loads((HERE / "pages.json").read_text())
    with ThreadPoolExecutor(max(1, args.parallel)) as pool:
        rows = []
        for row in pool.map(lambda page: check(page, args), pages):
            rows.append(row)
            print(f"{'found  ' if row['found'] else 'MISSING'} {row['seconds']:5.1f} s {row['characters']:8d} chars  {row['id']}  {row['note']}", flush=True)
    good = sum(r["found"] for r in rows)
    print(f"\n{good} of {len(rows)} facts found")
    if args.json:
        pathlib.Path(args.json).write_text(json.dumps({"date": time.strftime("%Y-%m-%d"), "loader": "plain download" if args.plain else args.url, "found": good, "pages": rows}, indent=1) + "\n")
    return 0 if good == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
