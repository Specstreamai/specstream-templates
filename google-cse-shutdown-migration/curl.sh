#!/bin/sh
# Before: https://www.googleapis.com/customsearch/v1?key=$GOOGLE_API_KEY&cx=$CX&q=...
# After:  same query, same reply shape (items[].title, link, snippet). Only the host and the key change.
curl -s "https://api.specstream.ai/customsearch/v1?key=${SPECSTREAM_API_KEY}&q=eu+ai+act+guidance&num=10&start=1"
