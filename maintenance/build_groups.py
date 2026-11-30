"""Build the existing Surge group subscriptions from individual service lists."""
import argparse
from pathlib import Path

RULES = Path(__file__).resolve().parents[1] / "Surge" / "rule"
GROUPS = {
    "AI": ["Cursor", "OpenAI", "Anthropic"],
    "BANK_HK": ["HSBC_HK", "Longbridge_HK", "Tiger_HK", "Futu_HK", "HK_Other"],
    "BANK_US": ["HSBC_US", "IBKR", "US_Other"],
}


def render(members):
    lines = ["# 自动生成：修改服务规则后运行 python3 maintenance/build_groups.py"]
    seen = set()
    for member in members:
        lines.extend(["", f"# {member}"])
        for line in (RULES / f"{member}.list").read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and line not in seen:
                lines.append(line)
                seen.add(line)
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    outputs = {RULES / f"{name}.list": render(members) for name, members in GROUPS.items()}
    for path, content in outputs.items():
        if args.check:
            if path.read_text() != content:
                raise SystemExit(f"Regenerate {path.name} with python3 maintenance/build_groups.py")
        else:
            path.write_text(content)
