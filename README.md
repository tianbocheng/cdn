# Surge 自用规则

本仓库维护个人 Surge 配置使用的分流规则和策略组图标。

| 目录 | 用途 |
| --- | --- |
| [Surge/rule/](Surge/rule/) | 按服务或用途维护的规则集，每份规则集使用一个 `.list` 文件 |
| [Surge/icon/](Surge/icon/) | 策略组使用的 PNG 图标 |

在 Surge 配置的 `[Rule]` 段引用规则集，例如将自有服务交给已有的 `Lantian` 策略组：

```ini
RULE-SET,https://raw.githubusercontent.com/tianbocheng/cdn/master/Surge/rule/Lantian.list,Lantian
```

已订阅文件的目录和文件名是订阅地址的一部分，重命名时需要同步更新引用它的配置。

## 按服务订阅

| 用途 | Surge/rule 内的文件 |
| --- | --- |
| Google、Apple、Microsoft | Google.list、Apple.list、Microsoft.list |
| 国外 AI | US_AI.list |
| 国内 AI | CN_AI.list |
| 香港金融及奖赏服务 | HK_BANK.list |
| 美国金融 | US_BANK.list |
| 远程控制工具 | Remote-Control.list |
| 广告、隐私追踪与已知劫持跳转 | Reject.list |
| 海外社交、视频和直播 | US_CHAT.list |
| 局域网 | Lan.list |
| 代码托管、容器及云服务 | GitHub.list、Docker.list、Oracle.list |

AI 与金融规则直接在对应地区文件中按服务维护。发布后，将旧 AI 聚合和单项订阅替换为以下两条，放在 Google、Microsoft、GitHub、GEOIP 之前：

```ini
RULE-SET,https://raw.githubusercontent.com/tianbocheng/cdn/master/Surge/rule/US_AI.list,AI
RULE-SET,https://raw.githubusercontent.com/tianbocheng/cdn/master/Surge/rule/CN_AI.list,DIRECT
```

OpenAI 的每日官方清单检查继续报告上游差异，需补充的域名写入 US_AI.list。

Google、Apple、Microsoft 各有每日官方端点差异检查，分别监测 Android 企业联网表、Apple 企业网络主机表、Microsoft 365 全球端点。出现变更时查看工作流差异，按用途更新对应规则，再运行 `python3 maintenance/vendors/check.py Google --record` 更新来源快照（厂商名可替换）。US_AI、Remote-Control 等细分规则应排在厂商规则之前。

US_CHAT 合并 Telegram、TikTok 和常用海外社交视频服务。接入时使用「海外社交」策略组，默认美国节点，放在 Google.list 之前以覆盖 YouTube 视频流。Telegram 官方 CIDR 使用 no-resolve，裸 IP 仍可匹配。Lan.list 保留解析后匹配内网地址的行为。

专项规则优先匹配。沿用当前香港出口时，配置末尾为：

```ini
GEOIP,HK,香港服务
GEOIP,CN,DIRECT
FINAL,漏网之鱼
```

「漏网之鱼」首选「节点选择」。

发布后可在 Surge 的 `[Rule]` 中引用拦截清单。显式放行例外放在这条规则之前，常规服务分流放在其后。

```ini
RULE-SET,https://raw.githubusercontent.com/tianbocheng/cdn/master/Surge/rule/Reject.list,REJECT
```

## 自动更新订阅

GitHub Actions 每天北京时间 06:17 从官方来源更新 Telegram 网段、GitHub 网站及 Packages、Google Android、Apple 企业网络、Microsoft 365 全球版和 OpenAI 的服务端点。只有规则变化才提交到 master，订阅地址保持不变。Google、Apple、Microsoft 和 OpenAI 仅自动收录指定服务域名下的端点；现有来源快照检查继续提示其他变化。

每份清单里 BEGIN AUTO 与 END AUTO 之间由脚本管理，手工规则写在区块之外。某个来源失败时，该来源保留上次内容，其他通过校验的更新仍可发布。每轮检查全部清单的语法及重复项，并运行国内 AI 路由检查。金融、自有服务、拦截等人工分类继续由仓库维护。

可在 Actions 中手动运行 Update Surge subscriptions，或在仓库根目录执行 `python3 maintenance/update_subscriptions.py`。
