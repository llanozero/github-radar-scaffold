# Awesome 生态参考源清单

本文件整理了常用的 Awesome 元仓库、GitHub 原生入口、聚合检索站以及已确认失效的避坑列表。向用户推荐任何第三方站点前，仍需先联网确认当前可访问。

## 1. 主流 Awesome 元仓库与套娃合集

| 仓库 | 链接 | 定位与特点 |
| :--- | :--- | :--- |
| **sindresorhus/awesome** | https://github.com/sindresorhus/awesome (短链: https://awesome.re/) | 事实上的官方总目录，遵循 Awesome Manifesto 规范，审核严格，覆盖主流技术与非技术领域；可在 README 右上角打开 Outline 目录大纲快速跳读 |
| **bayandin/awesome-awesomeness** | https://github.com/bayandin/awesome-awesomeness | 偏向硬核开发，分类直接，聚焦主流与小众编程语言及开发工具生态 |
| **awelist/awesome** | https://github.com/awelist/awesome | 较新且活跃维护的元列表，侧重 AI、量子计算、可持续技术与现代 Web 生态，支持多语言（含中文） |
| **emijrp/awesome-awesome** | https://github.com/emijrp/awesome-awesome | 早期经典综合型元列表，按系统管理、数据处理、编辑器等大类归档 |
| **t3chnoboy/awesome-awesome-awesome** | https://github.com/t3chnoboy/awesome-awesome-awesome | 三层套娃合集，汇总上述多个 Awesome 元仓库 |
| **sindresorhus/awesome-awesome-awesome-awesome** | https://github.com/sindresorhus/awesome-awesome-awesome-awesome | 四层套娃（官方彩蛋仓库），仅指向三层套娃仓库 |

## 2. 聚合检索与追踪网站（推荐前需联网验活）

| 网站 | 链接 | 收录规模与核心亮点 | 适用场景 |
| :--- | :--- | :--- | :--- |
| **Ecosyste.ms: Awesome** | https://awesome.ecosyste.ms/ | 由开源基础设施项目 Ecosyste.ms 维护，展示 Star/Fork 数、收录项目数、最近同步时间与主题标签，支持子标签二次过滤，提供免鉴权开放 REST API | 综合找细分主题列表、顺便筛掉僵尸仓库 |
| **Context Awesome** | https://www.context-awesome.com/browse | 收录 8,500+ 个列表、150 万+ 条资源，按日自动同步；提供托管 MCP Server (`https://www.context-awesome.com/api/mcp`) 可接入 Cursor、Claude Code 等工具 | 跨库搜具体开源工具、AI 编程工具查库 |
| **Track Awesome List** | https://www.trackawesomelist.com/ | 追踪 500+ 热门 Awesome 仓库的每日增量，附实时 Star 数，支持关键词检索与 RSS 订阅 | 每日追踪各领域新冒头的开源项目 |
| **LibHunt** | https://www.libhunt.com/ | 索引近 60 万个开源项目，提供多语言专属 Awesome 子站（如 `go.libhunt.com`、`js.libhunt.com`、`dotnet.libhunt.com`），附同类项目横向对比、活跃度评分与 HN/Reddit/dev.to 讨论热度 | 技术选型、寻找开源软件替代品 |

## 3. GitHub 原生兜底入口与检索语法

不依赖第三方网页前端，长期稳定可用：

- **GitHub Topic 聚合页**: https://github.com/topics/awesome （支持按语言与最近更新时间筛选）
- **Track Awesome List 仓库直读**: https://github.com/trackawesomelist/trackawesomelist （按日期归档每日新增的 Markdown 记录）
- **查细分/冷门领域列表**: `topic:awesome <关键词>`
- **筛高星活跃 Awesome 列表**: `in:name awesome stars:>500 pushed:>YYYY-01-01`（按当前时间动态填写年份）
- **按编程语言限定**: `topic:awesome language:<语言>`

## 4. 已确认失效 / 404 避坑记录

以下个人维护的聚合前端已出现 404 失效，严禁直接推荐：

- `https://awexplor.github.io/` (Awesome Explorer) - 已 404
- `https://awesomelists.top` - 已 404
