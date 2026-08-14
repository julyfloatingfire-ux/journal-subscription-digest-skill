# “期刊订阅推送”Skill 使用说明手册

版本：1.4

更新日期：2026-08-13

## 一、Skill 能做什么

“期刊订阅推送”用于建立可复用的学术期刊周报流程，技术调用标识为 `$journal-subscription-digest`。使用者只需日常维护两份配置：

1. `digest-config/research-directions.yaml`：研究方向、关键词、排除词和概述优先级；
2. `digest-config/journals.yaml`：期刊目录、分组、ISSN、数据源和题录收录规则。

Skill 负责指导 Codex 执行日期计算、元数据检索、去重、分类、题名翻译、摘要约束、Markdown 周报、异常清单和可选的 Zotero 写入预演。

所有周报默认执行以下格式：

- 所有论文按阅读顺序连续编号，不在不同章节之间重新起号；
- 研究方向在配置文件中的先后顺序，就是周报分类和阅读顺序；同时命中多个方向时，归入排在最前的方向；
- 英文题名显示为“英文原题（中文译名）”；
- 中文译名保存于 `title_zh`，不覆盖用于 DOI 查重和 Zotero 写入的原始题名；
- 每篇论文的题名只在标题处显示一次；下方题录行只保留作者、期刊和发表日期；
- 所有论文均显示数据源可获取的摘要；英文论文先显示原文摘要，再显示 GPT 中文概要；
- RSS仅返回摘要节选时明确标注“待补全”，不把节选冒充完整摘要；
- 可另行生成 1242×1660 像素的手机竖版图集：含封面，长摘要一篇一图，较短摘要一至两篇一图；
- 重点论文只能依据作者或出版者摘要生成中文概述；
- 无摘要时可以翻译题名，但不得生成内容性概述；
- 每次运行同时产出周报和异常清单，但异常和无发文期刊不放入供阅读的周报正文。

## 二、安装方式

### 1. 准备项目目录

为新学科建立一个独立文件夹，例如：

```text
公共卫生期刊推送/
```

不要把真实 API Key、Cookie 或 `.env` 放入分享目录。

### 2. 解压 Skill

将 `期刊订阅推送-skill.zip` 解压到项目根目录。正确结构应为：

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

Codex 会在项目的 `.agents/skills/` 中发现该 Skill。OpenAI 官方说明见 [Build skills](https://learn.chatgpt.com/docs/build-skills)。

### 3. 检查 Skill 是否被发现

重新打开项目后，在 Codex 中输入：

> 请使用 `$journal-subscription-digest` 初始化一个期刊周报项目。

如果 Codex 能识别 Skill 名称并读取 `SKILL.md`，即表示安装成功。

## 三、初始化两份配置

在项目根目录打开终端，执行：

```bash
python3 .agents/skills/journal-subscription-digest/scripts/init_digest_project.py \
  --target .
```

脚本会创建：

```text
digest-config/research-directions.yaml
digest-config/journals.yaml
```

如果文件已存在，脚本会保留原文件，不会覆盖。

如需查看公共卫生示例，可执行：

```bash
python3 .agents/skills/journal-subscription-digest/scripts/init_digest_project.py \
  --target . \
  --preset public-health
```

## 四、填写研究方向

打开 `digest-config/research-directions.yaml`。该文件虽然使用 `.yaml` 扩展名，但内容采用 JSON 语法，因此：

- 字段名和字符串使用双引号；
- 不要写注释；
- 最后一项后不要留逗号。

示例：

```json
{
  "schema_version": 1,
  "project_title": "劳动与社会政策期刊周报",
  "report_language": "zh-CN",
  "timezone": "Asia/Shanghai",
  "summary_target_characters": 200,
  "directions": [
    {
      "id": "platform-work",
      "title": "平台劳动",
      "summary_priority": true,
      "minimum_keyword_hits": 1,
      "keywords": [
        "平台劳动",
        "算法管理",
        "platform work",
        "gig work",
        "algorithmic management"
      ],
      "exclude_keywords": []
    }
  ]
}
```

字段说明：

- `id`：研究方向的唯一标识，使用小写英文、数字和连字号；
- `title`：周报中显示的中文名称；
- `summary_priority`：匹配后是否生成重点概述；
- `minimum_keyword_hits`：最少命中多少个关键词；
- `keywords`：中英文专业术语及常见变体；
- `exclude_keywords`：先于包含词检查的排除词。

请把 `directions` 按你希望的周报阅读顺序排列。例如法学订阅可依次设为“劳动法与社会保障法”、“其他经济法”、“法学与其他社会科学结合”。所有未匹配但被设置为保留的论文，统一放在最后的“其他论文”。

建议优先使用多词组成的专业术语。过于宽泛的单字或单词容易产生大量误匹配。

## 五、填写期刊目录

打开 `digest-config/journals.yaml`，逐刊填写：

```json
{
  "schema_version": 1,
  "catalogue_title": "劳动与社会政策期刊目录",
  "journals": [
    {
      "id": "industrial-law-journal",
      "title": "Industrial Law Journal",
      "group": "国外重点期刊",
      "discipline": "劳动法",
      "issn": "0305-9332",
      "include_unmatched_as_title_only": true,
      "source": {
        "type": "crossref"
      }
    }
  ]
}
```

常用数据源：

- `crossref`：根据 ISSN 查询，必须填写 `issn`；
- `crossref_title`：没有可靠 ISSN 时按刊名查询，必须严格核对刊名；
- `rss`：填写官方 RSS 地址；
- `webpage`：填写官方当期或 Online First 页面；
- `manual`：无机器可读源，每次运行进入人工复核异常。

`include_unmatched_as_title_only` 为 `true` 时，未匹配重点方向的论文仍在“其他论文”中显示。

## 六、校验配置

每次大幅修改配置后，执行：

```bash
python3 .agents/skills/journal-subscription-digest/scripts/validate_config.py \
  --profile digest-config/research-directions.yaml \
  --journals digest-config/journals.yaml
```

成功时会显示：

```text
VALID
directions=...
journals=...
```

如出现 `ERROR`，应先修正配置，不要让 Codex 在刊名、ISSN 或关键词含义不明时擅自推测。

## 七、第一次手动试运行

在 Codex 中发送：

> 使用 `$journal-subscription-digest`，根据 `digest-config/research-directions.yaml` 和 `digest-config/journals.yaml`，生成上一自然周的期刊周报与异常清单。所有论文连续编号，英文题名后附中文译名。只根据作者摘要生成重点概述；无摘要时不得生成内容性概述。这次不要写入 Zotero。

也可指定日期：

> 使用 `$journal-subscription-digest` 生成2026年8月1日至8月12日的期刊周报，只做 dry-run，不写入 Zotero。

第一次必须人工检查：

1. 日期是否落在目标区间；
2. 期刊名是否精确匹配；
3. 编号是否从1开始连续；
4. 英文原题是否保留，中文译名是否准确；
5. GPT 概述是否只复述原始摘要中的信息；
6. 无摘要记录是否没有内容性概述；
7. 异常清单是否完整保留了失败来源。

周报正文不显示“数据异常”或本周未发布论文的期刊；这些信息仅保留在独立异常清单中，供数据源维护时使用。

## 八、理解产物

典型运行会产生：

- `articles.json`：标准化后的论文记录；
- `summary_queue.json`：有摘要且需要概述的重点论文；
- `title_translation_queue.json`：需要中文译名的英文题名；
- `summaries.completed.json`：已完成的中文概述；
- `title_translations.completed.json`：已完成的中文译名；
- Markdown 周报：供阅读和选文；
- Markdown 异常清单：记录未覆盖、无记录、刊名不匹配、访问失败和人工来源。
- `图集/images/`：手机竖版 PNG 图片；
- `图集/html/`：可重新编辑和渲染的排版源页；
- `图集/manifest.json`：图片页码、论文序号与尺寸清单。

已有标准化 `articles.json` 时，可使用：

```bash
python3 .agents/skills/journal-subscription-digest/scripts/render_image_gallery.py \
  --profile digest-config/research-directions.yaml \
  --journals digest-config/journals.yaml \
  --articles work/articles.json \
  --start YYYY-MM-DD --end YYYY-MM-DD \
  --output reports/weekly-gallery
```

图集默认使用 Chrome/Chromium 的无头模式渲染。如当前环境暂时没有浏览器，可加 `--html-only`，先生成可预览 HTML。

常见异常：

- `NO_RECENT_ITEMS`：公开数据源在指定区间未发现可核验记录，不等于期刊绝对没有发文；
- `JOURNAL_MISMATCH`：检索有结果，但刊名无法与目录精确匹配；
- `CROSSREF_ERROR`：Crossref 访问、ISSN 或接口失败；
- `MANUAL_SOURCE`：当前没有可使用的机器可读源，需人工或浏览器核查；
- `missing_source_text_for_summary`：重点论文无原始摘要，已拒绝生成概述。

摘要完整性与“有无摘要”是两个不同问题。当RSS的摘要末尾带省略号或数据源声明内容可能截断时，应尝试从期刊官网或出版者论文页补全；补全失败时保留节选并准确标注，不得补写或猜测缺失内容。

尤其对中文期刊，Crossref 未返回结果不得被解释为“本周无论文”。应逐步补充期刊官网、RSS 或使用者合法访问范围内的数据源。

## 九、设置每周自动推送

先成功完成至少一次手动试运行，再在 Codex 中提出自动任务请求，例如：

> 请建立每周一上午9:00、亚洲/上海时区的自动任务。使用 `$journal-subscription-digest`，读取 `digest-config/research-directions.yaml` 和 `digest-config/journals.yaml`，整理刚结束的上一自然周，生成周报和异常清单。只发送周报，不自动写入 Zotero。

自动任务提示词应只指向 Skill 和两份配置，不要在提示词中重复整份期刊目录或关键词。

本地自动任务运行时，电脑、Codex 桌面应用、项目目录和数据源网络均需可用。

## 十、Zotero 选择性录入

默认流程是“先阅读周报，再由人选文”。阅读后回复：

> 请将以下论文进行 Zotero 写入预演：论文完整题名A；论文完整题名B。

安全步骤：

1. 用 DOI，再用原始题名、第一作者和年份查重；
2. 展示拟新建、跳过、待人工复核、目标分类和子笔记动作；
3. 用户对该次预演明确授权后才写入；
4. 作者摘要保留在 Zotero `abstractNote`；
5. GPT 概述写入子笔记，不覆盖作者摘要；
6. 不删除或覆盖既有条目、笔记、附件、分类和人工标签；
7. 不上传PDF，除非用户另行明确授权。

不要在聊天、周报、配置文件或分享包中粘贴 Zotero API Key。

## 十一、升级 Skill

新版本可以直接替换：

```text
.agents/skills/journal-subscription-digest/
```

研究方向和期刊目录位于 Skill 目录之外的 `digest-config/`，因此更新 Skill 时不应覆盖个人配置。更新前仍建议备份项目。

升级后再次运行配置校验和一次 dry-run。

## 十二、分享前的隐私检查

分享给他人前，确认压缩包中不包含：

- `.env`；
- Zotero User ID 和 API Key；
- Cookie、登录信息或机构访问凭据；
- 个人 Zotero 库存清单；
- 未授权分享的全文或附件；
- 具有个人识别性的本地路径和日志。

本手册与 Skill 压缩包应作为两个独立文件分享。
