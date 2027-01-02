import http.client
import json
import time
import urllib.request

URL = "https://recalls-rappels.canada.ca/sites/default/files/opendata-donneesouvertes/HCRSAMOpenData.json"
OUT = "canada.json"
WAITS = [30, 60, 120, 240]  # seconds to wait between attempts


def clean(value):
    if not isinstance(value, str):
        return ""
    return value.replace("\u200b", "").strip()


def fetch():
    for attempt in range(len(WAITS) + 1):
        try:
            req = urllib.request.Request(URL, headers={"User-Agent": "foodok.org"})
            with urllib.request.urlopen(req, timeout=120) as resp:
                return json.loads(resp.read().decode("utf-8-sig"))
        # Connection, HTTP, cut-off download and bad JSON errors
        except (OSError, http.client.HTTPException, ValueError) as e:
            print(f"Attempt {attempt + 1} failed: {e!r}", flush=True)
            if attempt == len(WAITS):
                raise
            time.sleep(WAITS[attempt])


def main():
    data = fetch()

    rows = []
    for it in data:
        if clean(it.get("Organization")) != "CFIA":
            continue
        recall_class = clean(it.get("Recall class"))
        rtype = "Food Recall"
        if recall_class:
            rtype = "Food Recall (" + recall_class + ")"
        rows.append({
            "id": clean(it.get("NID")),
            "date": clean(it.get("Last updated"))[:10],
            "type": rtype,
            "title": clean(it.get("Title")),
            "product": clean(it.get("Product")),
            "reason": clean(it.get("Issue")),
            "url": clean(it.get("URL")),
            "country": "Canada",
            "source": "Canada CFIA",
        })

    if not rows:
        raise SystemExit("No items returned; keeping existing file")

    rows.sort(key=lambda r: r["date"], reverse=True)

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    print(f"Saved {len(rows)} alerts")


if __name__ == "__main__":
    main()
