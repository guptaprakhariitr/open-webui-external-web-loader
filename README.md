# Open WebUI external web loader: setup and test

Open WebUI can send web pages to an **external web loader**: a server that turns page addresses into text. Use one when web search in Open WebUI gives empty pages (JavaScript), PDF bytes, or HTTP 403.

This repo has:

- `check_loader.py`: tests **any** external loader before you save its URL. It checks the answer format and looks for a known fact on 12 public pages. Python 3.9+, no packages.
- `docker-compose.yml`: Open WebUI with the three loader settings.
- The request and answer format, if you want to write your own loader.

> We make [Citrel Reader](https://reader.citrel.ai), one of the loaders below, and we chose the 12 pages. Change `pages.json` to the pages you need. This project is not part of Open WebUI.

## Get started with Claude Code

Paste this into Claude Code (or Cursor):

```text
Clone https://github.com/guptaprakhariitr/open-webui-external-web-loader and read its README.md.
Ask me which external web loader I use (its URL, and where the key is; never print the key).
Run check_loader.py against it and against --plain, explain which pages differ and why,
then show me the three Open WebUI settings to fill in.
```

## The settings

In Open WebUI: **Settings > Web Search > Loader**. Or use environment variables on a new installation (saved settings win over them):

| Setting | Variable | Value |
|---|---|---|
| Web Loader Engine | `WEB_LOADER_ENGINE` | `external` |
| External Web Loader URL | `EXTERNAL_WEB_LOADER_URL` | the full address of the loader, with its path |
| External Web Loader API Key | `EXTERNAL_WEB_LOADER_API_KEY` | the key, sent as `Authorization: Bearer ...` |

With Docker: copy `.env.example` to `.env`, fill it in, run `docker compose up -d`, and open http://localhost:3000.

## Test a loader

```bash
export LOADER_KEY=your-key
python3 check_loader.py https://reader.citrel.ai/v1/loader   # or http://localhost:8000/
python3 check_loader.py --plain                              # baseline: a plain download
```

## Results

26 December 2026, from a home connection. "Plain download" is a simple HTTP request with the tags removed. It is not the exact default loader of Open WebUI.

| Page | Kind | Plain download | Citrel Reader |
|---|---|---|---|
| quotes.toscrape.com/js | JavaScript | missing | found |
| arXiv 1706.03762 | PDF | missing | found |
| IRS form W-9 | PDF | found, among PDF bytes | found |
| Stack Overflow question | refuses scripts | missing (403) | found |
| npm package page | refuses scripts | missing (403) | found |
| MDN Fetch API | docs | found | found |
| 6 other pages: React, Python and SQLite docs, Wikipedia, an RFC, a GitHub repo | docs, text | found on all 6 | found on all 6 |
| **Total** | | **8 of 12** | **12 of 12** |

The first run of this check gave Citrel Reader 11 of 12: our reader lost the first paragraph of the MDN page. We fixed that the same day and ran it again. Both result files are in `results/`.

If you read mostly docs and articles, the built-in loader is enough, and it is free. Twelve pages is a small test.

## Loaders you can use

| Loader | Where it runs | Notes |
|---|---|---|
| Built-in `playwright` engine | your server | Runs a browser for JavaScript pages. No external loader needed. |
| [Archmonger/OpenWebUI-Markdown-Webloader](https://github.com/Archmonger/OpenWebUI-Markdown-Webloader) | your server (Bun) | MIT. Markdown output, PDF text. |
| [Edgaras0x4E/web-loader-engine](https://github.com/Edgaras0x4E/web-loader-engine) | your server (Rust, Chromium) | MIT. Renders JavaScript. |
| [Citrel Reader](https://reader.citrel.ai/guides/open-webui-external-web-loader) | hosted, ours | Free trial key, then $1 per 1,000 pages ($2 when a page needs a browser), no subscription. Page addresses go to our server. It does not get around bot checks, logins or paywalls. |

We tested only Citrel Reader here. The notes on the others come from their READMEs. If you run the check against another loader, send a pull request with the results file.

## Write your own loader

Open WebUI sends:

```http
POST /your/path
Authorization: Bearer <key>
Content-Type: application/json

{"urls": ["https://example.com/a", "https://example.com/b"]}
```

Your server answers with a JSON list:

```json
[{"page_content": "# Title\n\nText...", "metadata": {"source": "https://example.com/a", "title": "Title"}}]
```

- Up to 20 addresses come in one request.
- Set `metadata.source` to the address that was asked for.
- Leave out pages that failed. An HTTP error loses the whole batch.
- Open WebUI sets no time limit on this request, so your server must always answer.
- Refuse private addresses (`127.0.0.1`, `10.0.0.0/8`, `169.254.169.254`), or your loader opens your network to anyone who can chat.

Read in the Open WebUI source on 26 December 2026: `backend/open_webui/retrieval/loaders/external_web.py`.

## License

MIT
