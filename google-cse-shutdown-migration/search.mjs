// Google Custom Search JSON API to SpecStream: change one host, keep the rest. Node 18+.
// const BASE = "https://www.googleapis.com/customsearch/v1";
const BASE = "https://api.specstream.ai/customsearch/v1";

export async function search(q, num = 10, start = 1) {
  const url = new URL(BASE);
  url.search = new URLSearchParams({ key: process.env.SPECSTREAM_API_KEY, q, num, start });
  const reply = await fetch(url);
  if (!reply.ok) throw new Error(`SpecStream ${reply.status}: ${await reply.text()}`);
  return (await reply.json()).items ?? [];
}

for (const item of await search("eu ai act guidance")) console.log(item.title, "\n ", item.link);
