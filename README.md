# 期刊订阅推送 Skill

一个面向 Codex 的通用学术期刊周报 Skill。使用者只需维护“研究方向”和“期刊目录”两份配置，即可将其改造成法学、公共卫生、经济学或其他学科的期刊订阅流程。

技术调用名称：`$journal-subscription-digest`

## 功能

- 根据研究方向筛选重点论文；
- 按研究方向在配置中的顺序分类排列；
- 对全部论文连续编号；
- 英文题名保留原文并附中文译名；
- 题名只显示一次，题录行仅保留作者、期刊和发表日期；
- 中文论文显示可获取的来源摘要；
- 所有论文均显示可获取的摘要，英文论文的GPT中文概要紧随原摘要；
- 仅取得RSS摘要节选时标注“待补全”，不冒充完整摘要；
- 可生成1242×1660像素、每张1—2篇论文的手机竖版PNG图集；
- 仅在存在作者或出版者摘要时生成中文概述；
- 每次运行同时生成 Markdown 周报与独立异常清单，周报正文不列空期刊或数据异常；
- 支持 Crossref、RSS、期刊网页和人工来源配置；
- 支持在人工选文后进行 Zotero 写入预演；
- 不将 API Key、Cookie 或 Zotero 凭据写入配置文件。

## 安装

下载 [`dist/期刊订阅推送-skill.zip`](dist/%E6%9C%9F%E5%88%8A%E8%AE%A2%E9%98%85%E6%8E%A8%E9%80%81-skill.zip)，解压到目标项目根目录。正确结构为：

```text
项目根目录/
└── .agents/
    └── skills/
        └── journal-subscription-digest/
            ├── SKILL.md
            ├── agents/openai.yaml
            ├── scripts/
            ├── references/
            └── assets/
```

也可以直接复制仓库中的 `.agents/skills/journal-subscription-digest/` 目录。

## 快速开始

在目标项目根目录执行：

```bash
python3 .agents/skills/journal-subscription-digest/scripts/init_digest_project.py \
  --target .
```

脚本会创建两份日常配置：

```text
digest-config/research-directions.yaml
digest-config/journals.yaml
```

修改配置后运行校验：

```bash
python3 .agents/skills/journal-subscription-digest/scripts/validate_config.py \
  --profile digest-config/research-directions.yaml \
  --journals digest-config/journals.yaml
```

然后在 Codex 中发送：

> 使用 `$journal-subscription-digest`，根据 `digest-config/research-directions.yaml` 和 `digest-config/journals.yaml`，生成上一自然周的期刊周报与异常清单。这次不要写入 Zotero。

## 示例

仓库内提供一套公共卫生示例：

```bash
python3 .agents/skills/journal-subscription-digest/scripts/init_digest_project.py \
  --target . \
  --preset public-health
```

## 文档

- [中文使用说明手册](docs/%E6%9C%9F%E5%88%8A%E8%AE%A2%E9%98%85%E6%8E%A8%E9%80%81-Skill-%E4%BD%BF%E7%94%A8%E8%AF%B4%E6%98%8E%E6%89%8B%E5%86%8C.md)
- [配置字段说明](.agents/skills/journal-subscription-digest/references/configuration-schema.md)
- [数据源适配说明](.agents/skills/journal-subscription-digest/references/source-adapters.md)
- [标准化记录格式](.agents/skills/journal-subscription-digest/references/record-contract.md)
- [Zotero 安全规则](.agents/skills/journal-subscription-digest/references/zotero-safety.md)

## 隐私与安全

请勿提交或分享 `.env`、API Key、Cookie、Zotero User ID、机构登录凭据、个人文献库存清单或未获授权传播的论文全文。Skill 默认要求 Zotero 写入前先进行 dry-run，并禁止删除或覆盖既有条目、笔记、附件、分类和人工标签。

## 运行环境

- Codex 项目级 Skill；
- Python 3.9 或更高版本；
- 配置文件扩展名为 `.yaml`，内容采用 JSON 语法，仅依赖 Python 标准库。

## License

[MIT License](LICENSE)
