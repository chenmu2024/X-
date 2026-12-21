# X 公开信息简报

用 FxTwitter 公开 RSS 和 API 采集 X 原帖，按发布时间和作者核验、去重，再整理成中文简报。不需要登录 X。本仓库是公开副本，不存私聊、阅读反馈、个人目标、私人文档、凭据或原始时间线。

- [Skill](personal-x-brief/SKILL.md) · [信源清单](x-source-list.md) · [RSS 订阅 OPML](x-sources.opml)
- 日报、周报、月报分别放在 `archive/daily/YYYY/MM/`、`archive/weekly/YYYY/MM/`、`archive/monthly/YYYY/MM/`；日期按北京时间。试刊文件名加 `-trial`，与正式日报区分。
- 只归档核实过的公开来源、中文摘要和采集覆盖。不把失联、限流或超时当成没有发帖。

## 本地采集

需要 Python 3，不依赖第三方 Python 包。以下命令只采集并输出本地 JSON，不生成简报、不自动发布。输出保留在仓库外。

```sh
python3 personal-x-brief/scripts/collector.py personal-x-brief/references/sources.json /tmp/x-collection.json
```

日常定时运行由现有定时任务负责，不另外启用 GitHub Actions、付费 API 或新服务。
