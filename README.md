# SpecStream workflow templates

[![WideSearch #1](https://img.shields.io/badge/WideSearch-%231-111111)](https://specstream.ai/benchmarks)
[![SimpleQA Verified 99%](https://img.shields.io/badge/SimpleQA%20Verified-99%25-111111)](https://specstream.ai/benchmarks)
[![TRACE Extract v6 88.51%](https://img.shields.io/badge/TRACE%20Extract%20v6-88.51%25-111111)](https://specstream.ai/benchmarks)
[![License: MIT](https://img.shields.io/badge/license-MIT-111111)](LICENSE)
[![SpecStream Authority](https://api.specstream.ai/v1/badge/authority?domain=specstream.ai)](https://specstream.ai/tools/backlink-checker?domain=specstream.ai)

Ready to import workflows for **n8n**, **Open WebUI**, **Dify** and **Activepieces**, built on [SpecStream](https://specstream.ai), the live web data engine.
Each one searches or reads the live web and returns every value with the page it came from.

Get a key at [specstream.ai/workspace](https://specstream.ai/workspace): new accounts get $2 of credit, no card. Keys start with `ss_live_`.

## The templates

| Template | Platform | What it does |
|---|---|---|
| [`n8n_01_google_cse_dropin.json`](n8n/n8n_01_google_cse_dropin.json) | n8n | Replace the Google Custom Search JSON API in one node, same request and reply |
| [`n8n_02_b2b_lead_enrichment_clearbit_alt.json`](n8n/n8n_02_b2b_lead_enrichment_clearbit_alt.json) | n8n | Enrich company domains from the live web, a Clearbit replacement |
| [`n8n_03_eu_dora_subprocessor_monitor.json`](n8n/n8n_03_eu_dora_subprocessor_monitor.json) | n8n | Watch vendors' sub-processor lists daily for DORA and GDPR, alert in Slack |
| [`n8n_04_deep_web_research_citations.json`](n8n/n8n_04_deep_web_research_citations.json) | n8n | A cited research report from the live web for any question |
| [`n8n_05_competitor_pricing_change_radar.json`](n8n/n8n_05_competitor_pricing_change_radar.json) | n8n | A Slack alert when a competitor changes its pricing page |
| [`openwebui_specstream_search.py`](open-webui/openwebui_specstream_search.py) | Open WebUI | Search the live web, read pages, and look up any domain's authority, backlinks and anchor texts from the Link Graph |
| [`openwebui_specstream_find.py`](open-webui/openwebui_specstream_find.py) | Open WebUI | Deep Search: every match on the live web as structured rows |
| [`openwebui_specstream_dora.py`](open-webui/openwebui_specstream_dora.py) | Open WebUI | DORA vendor check: a vendor's subprocessors as Register of Information rows with LEIs, and a cited report on its ICT third parties |
| [`dify_specstream_research.yml`](dify/dify_specstream_research.yml) | Dify | A research workflow that answers with a cited report |
| [`activepieces_specstream_search.json`](activepieces/activepieces_specstream_search.json) | Activepieces | Webhook to live web answer with sources, posted to Slack |

## Import in one step

### n8n
1. Open a new workflow, click **...** at the top right, then **Import from URL**.
2. Paste the raw link, for example `https://raw.githubusercontent.com/Specstreamai/specstream-templates/main/n8n/n8n_04_deep_web_research_citations.json`
3. Add a **Bearer Auth** credential with your SpecStream key and pick it on each HTTP Request node. The Google CSE flow (`n8n_01`) sends the key as `key=`, as Google does: give it a **Query Auth** credential named `key`.

### Open WebUI
1. Go to **Workspace**, **Tools**, then **+**.
2. Paste the file's code (for example [`openwebui_specstream_search.py`](https://raw.githubusercontent.com/Specstreamai/specstream-templates/main/open-webui/openwebui_specstream_search.py)) and click **Save**.
3. Open the tool's **Valves** (gear icon) and paste your key in `api_key`. Turn the tool on in a chat or a model.

To make SpecStream the built in web search of Open WebUI instead, go to **Admin Settings**, **Web Search**, pick **External**, and set the External Web Search URL to `https://api.specstream.ai/openwebui/search` and the External Web Loader URL to `https://api.specstream.ai/openwebui/loader`, with your key in each API key field.

### Dify
1. In **Studio**, click **Import DSL file**, open the **URL** tab and paste `https://raw.githubusercontent.com/Specstreamai/specstream-templates/main/dify/dify_specstream_research.yml`
2. Set the environment variable `SPECSTREAM_API_KEY` (a secret) to your key, then publish.

### Activepieces
1. Download [`activepieces_specstream_search.json`](https://raw.githubusercontent.com/Specstreamai/specstream-templates/main/activepieces/activepieces_specstream_search.json).
2. In **Flows**, open a new flow, click the flow name menu, then **Import** and pick the file.
3. Add a **Secret text** connection named `specstream_api_key` with your key, and connect Slack.

## Google Custom Search JSON API shuts down on January 1, 2027

One line moves any Google CSE client to SpecStream. Same parameters, same `items[]` reply:

```diff
- https://www.googleapis.com/customsearch/v1?key=GOOGLE_KEY&cx=ENGINE_ID&q=...
+ https://api.specstream.ai/customsearch/v1?key=SPECSTREAM_KEY&cx=ENGINE_ID&q=...
```

Runnable curl, Python, Node.js and Go examples are in [`google-cse-shutdown-migration/`](google-cse-shutdown-migration/). The full kit: [Specstreamai/google-custom-search-migration](https://github.com/Specstreamai/google-custom-search-migration).

## Drop-in routes for other search APIs

Move a client written for another API by changing its base address to `https://api.specstream.ai` and its key:

| From | SpecStream route |
|---|---|
| Google Custom Search | `GET /customsearch/v1` |
| Tavily | `POST /tavily/search`, `POST /tavily/extract`, `POST /compat/tavily/search` |
| Exa | `POST /exa/search`, `POST /exa/contents`, `POST /compat/exa/search` |
| Firecrawl | `POST /firecrawl/v2/search`, `POST /firecrawl/v2/scrape` |
| Serper | `POST /serper/search` |
| SerpApi | `GET /serpapi/search.json` |
| DataForSEO | `POST /dataforseo/v3/serp/google/organic/live/regular` |
| Brave | `GET /res/v1/web/search` |
| Bing | `GET /v7.0/search` |
| SearXNG | `GET /searxng/search` |
| Open WebUI | `/openwebui/search`, `/openwebui/loader` |
| Jina, Kagi, Linkup, Parallel, Perplexity, You.com, ValueSERP, Zenserp, SearchApi, Yandex, Bocha, Apify | see [specstream.ai/migrate](https://specstream.ai/migrate) (70 APIs on 78 routes) |

Every search on a drop-in route runs on the fast tier: $1 per 1,000.

## The API

| API | Route | Price |
|---|---|---|
| Search | `GET https://api.specstream.ai/v1/web-search` | $5 per 1,000, or $1 per 1,000 with `speed=fast` |
| Extract | `POST https://api.specstream.ai/v1/extract` | $0.80 per 1,000 pages |
| Research reports | `POST https://api.specstream.ai/v1/research` | $0.10, $0.30 or $1.00 a report by depth |

SpecStream is first on WideSearch, scores 99 on SimpleQA Verified and leads TRACE Extract v6 at 88.51%. Scores and method: [specstream.ai/benchmarks](https://specstream.ai/benchmarks).

Also for agents: an MCP server and SDK starters in [Specstreamai/specstream-agent-starters](https://github.com/Specstreamai/specstream-agent-starters), and Clay columns in [Specstreamai/specstream-clay-templates](https://github.com/Specstreamai/specstream-clay-templates).

## Related data and plans

* Side by side: [SerpApi alternative](https://specstream.ai/alternatives/serpapi), [Exa alternative](https://specstream.ai/alternatives/exa), [Tavily alternative](https://specstream.ai/alternatives/tavily), [Firecrawl alternative](https://specstream.ai/alternatives/firecrawl)
* Open samples with DOIs: [SpecStream tools](https://zenodo.org/records/23904369) and [Open Web Authority 100K](https://zenodo.org/records/24798026)
* API reference, quickstarts and the MCP server: [specstream.ai/docs](https://specstream.ai/docs)
* Every request ready to run in Postman: [SpecStream API collection](https://www.postman.com/specstream-9463290/specstream/collection/b1o0cmn/specstream-api)
* Ready datasets searched in plain words: [dataset finder](https://specstream.ai/tools/dataset-finder)
* Current offers: [specstream.ai/deals](https://specstream.ai/deals)
* Monthly plans: Starter $49, Growth $199 and Scale $499, each fee paid back as API credit; Enterprise from $2,500 a month. Every new account starts with $2 of credit, no card: [specstream.ai/pricing](https://specstream.ai/pricing)

## License

MIT
