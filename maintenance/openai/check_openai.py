"""Compare the official ChatGPT domain list with its reviewed snapshot."""
import difflib
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen

SOURCE = "https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps"
SNAPSHOT = Path(__file__).with_name("openai-domains.txt")


class Lists(HTMLParser):
    def __init__(self):
        super().__init__()
        self.groups = []
        self.stack = []
        self.item = None

    def handle_starttag(self, tag, attrs):
        if tag == "ul":
            group = []
            self.groups.append(group)
            self.stack.append(group)
        if tag == "li" and self.stack:
            self.item = []

    def handle_data(self, data):
        if self.item is not None:
            self.item.append(data)

    def handle_endtag(self, tag):
        if tag == "li" and self.item is not None and self.stack:
            self.stack[-1].append("".join(self.item).strip())
            self.item = None
        if tag == "ul" and self.stack:
            self.stack.pop()


def domains(html):
    parser = Lists()
    parser.feed(html)
    matches = [group for group in parser.groups if "*.chatgpt.com" in group]
    if len(matches) != 1 or not all(re.fullmatch(r"(?:\*\.)?(?:[a-z0-9-]+\.)+[a-z]{2,}", host) for host in matches[0]):
        raise ValueError("Official domain list changed format; inspect the source.")
    return sorted(set(matches[0]))


if __name__ == "__main__":
    request = Request(SOURCE, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(request, timeout=45) as response:
        current = domains(response.read().decode())
    reviewed = SNAPSHOT.read_text().splitlines()
    if reviewed != current:
        print("\n".join(difflib.unified_diff(reviewed, current, "reviewed", "official", lineterm="")))
        sys.exit(1)
    print(f"Checked {len(current)} official domain patterns.")
