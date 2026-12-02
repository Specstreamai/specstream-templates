# Google Custom Search JSON API shutdown: move in one line

Google shuts down the Custom Search JSON API on January 1, 2027, and it is already closed to new projects.
SpecStream serves the same route, the same parameters (`q`, `num`, `start`) and the same reply (`items[].title`, `link`, `snippet`).
Change the host and the key. Nothing else: `cx` is accepted and can stay, and the key also works in `X-Goog-Api-Key` or as a Bearer token.

```diff
- https://www.googleapis.com/customsearch/v1?key=GOOGLE_KEY&cx=ENGINE_ID&q=...
+ https://api.specstream.ai/customsearch/v1?key=SPECSTREAM_KEY&cx=ENGINE_ID&q=...
```

$1 per 1,000 searches, on the most accurate web search API in the world.

| Language | File | Run |
|---|---|---|
| curl | [`curl.sh`](curl.sh) | `SPECSTREAM_API_KEY=ss_live_... sh curl.sh` |
| Python | [`search.py`](search.py) | `pip install requests && python search.py` |
| Node.js 18+ | [`search.mjs`](search.mjs) | `node search.mjs` |
| Go | [`main.go`](main.go) | `go run main.go` |

Get a key at [specstream.ai/workspace](https://specstream.ai/workspace): new accounts get $2 of credit, no card, which is 2,000 searches on this route.

The full migration kit, with LangChain and TypeScript wrappers and a parity benchmark against Google's results: [Specstreamai/google-custom-search-migration](https://github.com/Specstreamai/google-custom-search-migration) and [Specstreamai/google-custom-search-replacement](https://github.com/Specstreamai/google-custom-search-replacement).
