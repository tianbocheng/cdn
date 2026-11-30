"""Check known Chinese AI entry points against both Surge AI lists."""
from pathlib import Path

RULES = Path(__file__).resolve().parents[2] / "Surge" / "rule"
SERVICES = {
    "DeepSeek": ["www.deepseek.com", "chat.deepseek.com", "platform.deepseek.com",
                 "api.deepseek.com", "api-docs.deepseek.com"],
    "GLM": ["www.zhipuai.cn", "chatglm.cn", "open.bigmodel.cn", "docs.bigmodel.cn"],
    "Kimi": ["www.kimi.com", "api.kimi.com", "kimi.moonshot.cn",
             "platform.moonshot.cn", "api.moonshot.cn"],
}


def matches(host, rules):
    for rule in rules:
        kind, value = rule.split(",")
        if kind == "DOMAIN" and host == value:
            return True
        if kind == "DOMAIN-SUFFIX" and (host == value or host.endswith("." + value)):
            return True
        if kind not in {"DOMAIN", "DOMAIN-SUFFIX"}:
            raise ValueError(f"Unsupported AI rule: {rule}")
    return False


def read(name):
    return [line for line in (RULES / name).read_text().splitlines()
            if line and not line.startswith("#")]


if __name__ == "__main__":
    domestic = read("CN_AI.list")
    overseas = read("US_AI.list")
    for product, hosts in SERVICES.items():
        for host in hosts:
            if not matches(host, domestic) or matches(host, overseas):
                raise SystemExit(f"{product}: check routing for {host}")
        print(f"{product}: {len(hosts)} endpoints match CN_AI only")
