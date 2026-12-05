"""Compare vendor-published endpoint lists with reviewed snapshots."""
import argparse
import difflib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
from uuid import uuid4

ROOT = Path(__file__).resolve().parent
URLS = {
    "Google": "https://support.google.com/work/android/answer/10513641?hl=en",
    "Apple": "https://support.apple.com/en-us/101555",
    "Microsoft": "https://endpoints.office.com/endpoints/worldwide",
}
ANCHORS = {"Google": "play.google.com", "Apple": "albert.apple.com"}
HOST = re.compile(r"(?<![\w.-])(?:\*\.)?(?:[a-z0-9-]+\.)+[a-z]{2,63}\b", re.I)


class TableHosts(HTMLParser):
    """Collect text from the first data cell of each endpoint row."""

    def __init__(self):
        super().__init__()
        self.first = self.collect = False
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.first = True
        elif tag in ("td", "th"):
            self.collect = self.first and tag == "td"
            self.first = False

    def handle_endtag(self, tag):
        if tag in ("td", "th", "tr"):
            self.collect = False

    def handle_data(self, data):
        if self.collect:
            self.parts.append(data)


def fetch(vendor):
    url = URLS[vendor]
    if vendor == "Microsoft":
        url += f"?ClientRequestId={uuid4()}"
    retry = ["--retry", "2"]
    if vendor == "Apple":
        retry = ["--retry", "3", "--retry-delay", "25", "--retry-max-time", "150"]
    body = subprocess.check_output([
        "curl", "--fail", "--silent", "--show-error", "--location",
        "--max-time", "45", *retry, url,
    ], text=True)
    if vendor == "Microsoft":
        hosts = {h.lower() for row in json.loads(body) for h in row.get("urls", [])}
        anchor = "outlook.office365.com"
    else:
        table = TableHosts()
        table.feed(body)
        hosts = set(HOST.findall(" ".join(table.parts).lower()))
        anchor = ANCHORS[vendor]
    if anchor not in hosts or len(hosts) < 10:
        raise ValueError(f"Unexpected {vendor} endpoint source; inspect before updating.")
    return sorted(hosts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vendor", choices=URLS)
    parser.add_argument("--record", action="store_true", help="Save the reviewed source baseline.")
    args = parser.parse_args()
    current = fetch(args.vendor)
    snapshot = ROOT / (args.vendor + ".txt")
    if args.record:
        snapshot.write_text("\n".join(current) + "\n")
    else:
        diff = list(difflib.unified_diff(snapshot.read_text().splitlines(), current,
                                         "reviewed", "official", lineterm=""))
        if diff:
            raise SystemExit("\n".join(diff))
    print(f"{args.vendor}: {len(current)} source patterns")
