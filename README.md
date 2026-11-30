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
| Google、Apple | Google.list、Apple.list |
| AI | Anthropic.list、OpenAI.list、Cursor.list |
| 香港金融 | Longbridge_HK.list、Tiger_HK.list、Futu_HK.list、HSBC_HK.list |
| 美国金融 | HSBC_US.list、IBKR.list |

AI.list、BANK_HK.list、BANK_US.list 保留原订阅路径。更新单项后运行 `python3 maintenance/build_groups.py` 生成聚合文件，使用 `--check` 核对结果。香港和美国原配置中的其他服务分别保存在 HK_Other.list、US_Other.list。地区名称表示预期出口，同一机构的域名可能供多个地区共用。

各服务文件的注释记录域名来源。OpenAI 另有每日官方清单差异检查，其他服务目前按官方资料与实际请求记录人工维护。若为单个机构指定不同出口，把其单项规则放在对应聚合规则之前。
