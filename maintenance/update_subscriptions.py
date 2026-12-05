"""Refresh source-owned sections of the published Surge lists."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from ipaddress import ip_network
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from openai.check_openai import SOURCE as OPENAI_URL, domains
from vendors.check import fetch

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / "Surge/rule"
TARGET = {"Telegram": "US_CHAT", "GitHub": "GitHub", "Google": "Google",
          "Apple": "Apple", "Microsoft": "Microsoft", "OpenAI": "US_AI"}
LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
HOST = re.compile(rf"{LABEL}(?:\.{LABEL})*")
# Only import service-specific namespaces. Shared CDNs and login providers need review.
SCOPES = {
    "Google": "google.com googleapis.com gstatic.com gvt1.com gvt2.com gvt3.com googlezip.net pki.goog android.com",
    "Apple": "apple.com apple.com.cn icloud.com icloud.com.cn icloud-content.com apple-cloudkit.com apple-mapkit.com cdn-apple.com mzstatic.com networking.apple safebrowsing.apple appleschoolcontent.com axm-usercontent-apple.com",
    "Microsoft": "microsoft.com cloud.microsoft office.com office365.com live.com outlook.com sharepoint.com sharepointonline.com msn.com bing.com bing.net office.net msftauth.net msocdn.com onenote.net officeapps.live.com onmicrosoft.com",
    "OpenAI": "openai.com chatgpt.com oaistatic.com oaiusercontent.com oaistatsig.com openaimerge.com",
}


def download(url):
    return subprocess.check_output(["curl", "-fsSL", "--retry", "2", "--max-time", "60", url], text=True)


def rules_from_source(source):
    if source == "Telegram":
        nets = {ip_network(x) for x in download("https://core.telegram.org/resources/cidr.txt").split()}
        if {n.version for n in nets} != {4, 6} or len(nets) < 5 or any(
                not n.is_global or n.prefixlen < (16 if n.version == 4 else 28) for n in nets):
            raise ValueError("Unexpected Telegram network list")
        return {f"IP-CIDR{'6' if n.version == 6 else ''},{n},no-resolve" for n in nets}
    if source == "GitHub":
        if os.environ.get("GH_TOKEN"):
            body = subprocess.check_output(["gh", "api", "meta"], text=True, timeout=60)
        else:
            body = download("https://api.github.com/meta")
        data = json.loads(body)["domains"]
        if "*.github.com" not in data["website"] or not data["packages"]:
            raise ValueError("Unexpected GitHub domains")
        # Website section is GitHub's own namespace; only exact package storage hosts on shared clouds.
        hosts = set(data["website"]) | {h for h in data["packages"] if "*" not in h}
    else:
        hosts = domains(download(OPENAI_URL)) if source == "OpenAI" else fetch(source)
        hosts = {h for h in hosts if any(h.removeprefix("*.") == root or h.endswith("." + root)
                                         for root in SCOPES[source].split())}
    result = set()
    for item in hosts:
        host = item.removeprefix("*.")
        if "." not in host or not HOST.fullmatch(host):
            continue
        result.add(("DOMAIN-SUFFIX," if item.startswith("*.") else "DOMAIN,") + host)
    if not result:
        raise ValueError("Empty endpoint selection")
    return result


def update(source):
    path = RULES / (TARGET[source] + ".list")
    start, end = f"# BEGIN AUTO {source}", f"# END AUTO {source}"
    text = path.read_text()
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError(f"Check markers in {path.name}")
    before, rest = text.split(start)
    old, after = rest.split(end)
    generated = rules_from_source(source)
    manual = set((before + "\n" + after).splitlines())
    suffixes = [x.split(",")[1] for x in manual if x.startswith("DOMAIN-SUFFIX,")]
    def covered(rule):
        kind, host, *_ = rule.split(",")
        return rule in manual or (kind in ("DOMAIN", "DOMAIN-SUFFIX") and
                                  any(host == s or host.endswith("." + s) for s in suffixes))
    selected = sorted(x for x in generated if not covered(x))
    content = before + start + "\n" + "".join(x + "\n" for x in selected) + end + after
    prior = len(old.strip().splitlines())
    if prior >= 8 and len(selected) < prior / 2:
        raise ValueError(f"Large removal in {path.name}; inspect before publishing")
    if text != content:
        path.write_text(content)
    print(f"{source}: {len(generated)} source rules, {len(selected)} outside manual coverage")


def validate():
    for path in sorted(RULES.glob("*.list")):
        rows = [x for x in path.read_text().splitlines() if x and not x.startswith("#")]
        if not rows or len(rows) != len(set(rows)):
            raise ValueError(f"Empty or duplicate rules in {path.name}")
        for row in rows:
            kind, value, *options = row.split(",")
            if kind in {"DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD"}:
                ok = HOST.fullmatch(value) and not options
            elif kind in {"IP-CIDR", "IP-CIDR6"}:
                ok = ip_network(value).version == (4 if kind == "IP-CIDR" else 6) and options in ([], ["no-resolve"])
            else:
                ok = kind == "IP-ASN" and value.isdigit() and options in ([], ["no-resolve"])
            if not ok:
                raise ValueError(f"{path.name}: {row}")
    subprocess.run([sys.executable, str(ROOT / "maintenance/ai_cn/check.py")], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    errors = []
    if not args.validate_only:
        with ThreadPoolExecutor(max_workers=6) as pool:
            futures = {source: pool.submit(update, source) for source in TARGET}
            for source, future in futures.items():
                try:
                    future.result()
                except Exception as error:
                    errors.append(f"{source}: {error}")
    validate()
    if errors:
        raise SystemExit("\n".join(errors))
