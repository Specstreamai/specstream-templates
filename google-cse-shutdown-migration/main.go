// Google Custom Search JSON API to SpecStream: change one host, keep the rest.
package main

import (
	"encoding/json"
	"fmt"
	"net/http"
	"net/url"
	"os"
)

// const base = "https://www.googleapis.com/customsearch/v1"
const base = "https://api.specstream.ai/customsearch/v1"

type reply struct {
	Items []struct {
		Title   string `json:"title"`
		Link    string `json:"link"`
		Snippet string `json:"snippet"`
	} `json:"items"`
}

func main() {
	q := url.Values{"key": {os.Getenv("SPECSTREAM_API_KEY")}, "q": {"eu ai act guidance"}, "num": {"10"}, "start": {"1"}}
	resp, err := http.Get(base + "?" + q.Encode())
	if err != nil {
		panic(err)
	}
	defer resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		panic(fmt.Sprintf("SpecStream %d", resp.StatusCode))
	}
	var r reply
	if err := json.NewDecoder(resp.Body).Decode(&r); err != nil {
		panic(err)
	}
	for _, it := range r.Items {
		fmt.Printf("%s\n  %s\n", it.Title, it.Link)
	}
}
