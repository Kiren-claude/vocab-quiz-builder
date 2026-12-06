---
name: vocab-quiz-builder
display_name: 单词测试
description: 从词库生成单文件 HTML 单词测试应用。当用户需要制作英语单词测试、词汇测验、背单词练习网页时使用。支持 AI 出题与七种题型（英译中/中译英选择、词性转换、名词复数、动词过去式、动词过去分词、语法填空）、整册测试、按主题的整体测试、自定义题数、30秒倒计时、美式发音、多用户成绩、排行榜（本地榜 + 可选在线榜，端点由使用者自建）、错题本（按课本/单元分组）、掌握度统计、薄弱词优先出题、错题回顾、例句、词汇表（含单词详情弹窗：多词性释义、单词变形、固定搭配、讲义搭配）。集成 DeepSeek 12655 词库。输出为可直接在浏览器打开的单个 HTML 文件。
---

# 单词测试

从词库数据生成功能完整的单文件单词测试 HTML 应用。

## 快速生成（推荐）

使用脚本自动完成数据匹配和注入：

```bash
python3 scripts/generate.py <词库.json> <输出.html> [--title "自定义标题"]
```

脚本会自动：
1. 从 `assets/global-words.json`（12655词）匹配多词性释义和固定搭配
2. 从 `assets/inflections-cache.json` 匹配单词变形数据
3. 从 `assets/examples-cache.json` 匹配例句数据（可选；词库里的 `ex`/`exCn` 优先级更高）
4. 从 `assets/cloze-cache.json` 匹配语法填空数据（只注入本次词库命中的词条）
5. 注入模板、JS 语法验证、输出 HTML

## 手动生成流程

1. **获取词库**：从用户提供的讲义、图片、PDF、文本中提取单词和短语
2. **组织数据**：按 [references/wordlist-schema.md](references/wordlist-schema.md) 的 JSON 格式组织
3. **匹配丰富数据**：从 `assets/global-words.json` 查找本次词库单词的释义和搭配；从 `assets/inflections-cache.json` 查找变形；从 `assets/cloze-cache.json` 查找语法填空
4. **注入模板**：读取 `assets/quiz-template.html`，替换三个占位符（`WORD_DATA`、`DEEPSEEK_DATA`、`CLOZE_DATA`）
5. **语法验证**：提取 `<script>` 内容用 `node --check` 验证
6. **交付**：保存为单个 .html 文件

## 数据注入方式

将模板中的 `/*WORD_DATA_PLACEHOLDER*/` 替换为：

```js
const WORD_DATA = { "themes": [...] };
```

将 `/*DEEPSEEK_DATA_PLACEHOLDER*/` 替换为（仅包含本次测试用到的单词）：

```js
const DEEPSEEK_DATA = {
  "protect": {
    "translations": [{"type":"v","translation":"保护"}],
    "phrases": [{"phrase":"protect from","translation":"保护免受"}],
    "inflections": [{"type":"名词","word":"protection","cn":"保护"}],
    "examples": [{"en":"We must protect the environment.","cn":"我们必须保护环境。"}]
  }
};
```

若无需丰富数据，替换为 `const DEEPSEEK_DATA = {};`。

将 `/*CLOZE_DATA_PLACEHOLDER*/` 替换为（仅包含本次测试用到的单词）：

```js
const CLOZE_DATA = {
  "improve": {
    "items": [["His English has ___ a lot.", "improved", "improve"]],
    "forms": [["动词", "improve"], ["名词", "improvement"], ["过去式", "improved"], ["过去分词", "improved"]]
  }
};
```

无语法填空数据时替换为 `const CLOZE_DATA = {};`。模板会在没有显式数据时自动从单词例句中挖空变形形式作为回退。

## 功能清单

### 导航结构
- **首页**：四个大按钮 —— 📝 单词默写、📖 词汇表、🏆 排行榜、📕 错题本（带未清错题数角标）
- **单词默写**：选择课本 → 选择单元 → 输入题数 → 开始测试
- **词汇表**：选择课本 → 选择单元 → 浏览单词（点击弹出详情）
- **错题本**：错词列表（按错误次数排序）→ 一键重练 / 单个移除 / 清空
- 词库数据结构：themes（课本/册）→ lessons（单元）→ words/phrases；lesson 可带 `bg`（本单元背景图），详见「大词库 / 整册编排」

- **AI 出题**：右下角「⚡ AI 出题」默认关闭；可接硅基流动、智谱、百度千帆、本地模拟或自定义 OpenAI 兼容接口。API Key 只存本机浏览器，答题时按钮自动隐藏。

### 测试核心
- 7 种题型混合：英译中选择、中译英选择、词性转换、名词复数、动词过去式、动词过去分词、语法填空
- 短语只出英译中/中译英选择题，不参与变形和语法填空
- **整册测试 / 主题测试**：进入某一册（theme）后，单元列表顶部有一张整册卡。theme 名以「主题」开头时显示「主题X测试」，否则显示「XX 整册测试」；整册卡合并该 theme 下全部 lesson 的词条，成绩单独记录（`t{ti}all`），不占用单元成绩
- 题数 ≥7 时优先保证 7 种题型各至少 1 题；题数不足 7 时按加权抽样出题
- 自定义题数：点击课时后弹出**网页内题数选择弹窗**（5/10/20/全部快捷按钮 + 自定义数字输入），默认 10 题，词库不足则全抽
- 每题 30 秒倒计时，最后 5 秒数字变红脉冲
- 答对 +1 分 + 连击 +1，答错/超时连击清零
- **答错/超时后在反馈条直接显示正确答案**（英文 + 中文释义，七种题型与超时统一），并延长停留时间（答错约 1.6–1.9 秒）方便看清
- 测试结束展示错题回顾（题目、你的答案、正确答案、中文释义、该词的例句）

### 词汇表（原"单词朗读"）
- 按课时分组列出所有单词和短语
- 点击单词弹出详情弹窗，点击短语直接发音
- 详情弹窗包含五个板块：
  - 📖 **释义**：多词性释义（来自 DeepSeek 词库）
  - 💬 **例句**：英文例句 + 中文翻译，点击例句可直接朗读（来自词库 `ex`/`exCn` 或 `assets/examples-cache.json`，最多显示 3 条）
  - 🔄 **单词变形**：名词/动词/形容词/副词变形链（来自变形缓存）
  - 🔗 **固定搭配**：最多 8 条（来自 DeepSeek 词库）
  - 💡 **讲义搭配**：用户词库 `col` 字段中的搭配

### 发音
- 美式发音 lang='en-US'，rate 0.78，pitch 0.95
- 每道题自动朗读，可点击单词或🔊按钮重听
- 词汇表点击单词/短语单独发音

### 大词库 / 整册编排（硬规则）
当词库规模很大（如一整本教材 1500–2000 词）时，**必须按「册 → 单元」两级编排，且每个单元配一张与本单元主题相关的背景图**，不要拉成一个平平的单层词表。

**编排规则**
- **一册 = 一个 `theme`**：`name` 写清版本与册号（如「译林版 必修一」「人教版 选择性必修二」）；多册就多个 theme，顺序与教材一致。
- **一单元 = 一个 `lesson`**：`name` 保留教材原单元名（如「Unit 3 The art of painting」），**顺序、数量、每个单元的词表都照课本原样**，不要合并单元、不要重排、不要为了凑整数拆并词条。
- `ti`（theme 下标）/`li`（lesson 下标）是**稳定坐标**：单元背景、错题归属、成绩记录、复习池都靠它定位。后期加册只能往后追加，不能插队。
- 词多但单元少的情况（如四六级词表），按主题/字母段自拟 lesson，同样保持「一屏能选完」的层级，不要一屏列 2000 个词。

**单元背景图（每单元一张，必须与本单元主题相关）**
- 数据写法：在 lesson 里加 `bg`，值是**本地图片路径**或 `data:image/jpeg;base64,...`。用路径最省事，`generate.py` 会在生成时自动内联成 base64（离线单文件，不依赖网络）。
- 主题对应：按单元标题/话题出图——校园生活（教室/操场）、自然生态（森林/湿地）、科技（实验室/航天）、艺术（画室/美术馆）、音乐（舞台/乐器）、体育（球场/跑道）、历史（古城/博物馆）、职业（办公室/车间）、饮食（厨房/餐桌）等。**同一单元内不要用无关的风景图充数**，也不要 32 个单元复用同一张图。
- 风格统一：写实摄影感、无人物正脸、避免大面积纯白（会压住白色毛玻璃卡片），构图留出中间区域给文字。
- 体积红线：单张压到 **≤120 KB**（建议 512–1024 px、JPEG 质量 70）；一张约 60–100 KB，32 单元合计 2–3 MB，**成品单文件控制在 5 MB 以内**（微信内置浏览器打开才不会卡）。
- 校验：生成日志必须打印「单元背景图: N/M」，N 要等于单元数；漏图会打印「跳过背景图（文件不存在）」。
- 运行时行为：进入答题页/词汇表自动切到该单元背景（`body.unit-bg.bg-{ti}_{li}` + 半透明压暗层）；回首页、选课本、选单元、错题本、排行榜自动恢复默认渐变。没有 `bg` 的单元自动退回默认渐变，不报错。

### 用户系统
- 多用户支持（添加/切换/删除），成绩独立
- 排行榜（总分/正确率/最高连击排序）
- 所有数据存储在 localStorage，无需联网
- 清除数据按钮重置全部

- **离开答题页必须收尾会话**：`renderHome()` / `showBookSelect()` / `showUnitSelect()` / `showReader()` / `showLeaderboard()` / `showWrongBook()` / `showOnlineGuide()` 一进来就调 `stopQuizUI()`（清 `quizState.timer`、`quizState.nextTimer`，`speechSynthesis.cancel()`，`hideVK()`）；`renderQuiz()` / `nextQuestion()` / `startTimer()` 开头都要有 `quizState.active` 守卫；答题后的跳题延时统一走 `queueNext()`。否则「答完最后一题 / 中途回首页」时，残留的 30 秒计时器或 700–1900ms 跳题延时会把答题页重新渲染一遍，表现为**返回首页后突然朗读单词、英文键盘自动弹出**。
- **倒计时要按绝对截止时刻算**：`startTimer()` 里存 `quizState.deadline = Date.now() + 30000`，每 250ms `tickTimer()` 用 `Math.round/ceil((deadline - Date.now())/1000)` 算剩余，**不要用「每秒 -1」**；`visibilitychange` 回前台补 tick 一次，并用 `quizState.timeoutDone` 保证超时只触发一次。否则手机锁屏/切后台被浏览器降频后，30 秒会变成 40–60 秒。

## 在线排行榜（可选，默认关闭）
面向"全班共用一张榜"的进阶需求，采用**使用者自建端点**模式：作者不托管任何数据，分发出去的 HTML 默认纯本地。

- 配置项在模板脚本顶部：`const ONLINE_CONFIG={endpoint:''}`；留空 = 纯本地，填了才启用
- 端点地址末尾斜杠会自动去掉；`ONLINE_CONFIG` 必须是 `const`，不要改成别的变量名
- 交卷后若已配置，上传一条成绩（`nick/theme/lesson/total/correct/duration`）；请求失败**不阻塞结果页**，只在卡片状态行里提示并可重试
- 前端提交**优先走 GET 查询串**（`/submit?nick=...&total=...`），失败且返回 400/403/405 时自动回退 `POST` JSON。原因：阿里云函数计算的默认 HTTP 触发器只放行部分方法（常不勾 POST），GET 也避免 CORS 预检，`file://` 打开（Origin 为 `null`）同样能用
- 排行榜页底部固定一张卡片：未配置显示"可选"+教程入口；已配置显示"已配置"+「检测连接 / 刷新」
- 在线榜每条展示三行信息：昵称 / `总分 X / Y 题 · 正确率 Z%` / `答 N 次 · 单次最高 X[/Y] · 总用时 ... · 最近单元 · 最近时间`，右侧大数字为总分；后端若未返回 `quizzes/best/duration/lesson`（如旧版 Cloudflare Worker）这些片段自动隐藏，不报错
- **填写端点 ≠ 已连通**：卡片文案必须写清"点「检测连接」才知道"，并用 `onlineState()` 把结果写进 `#onlineState`（ok 绿 / bad 红）；读取失败时框内出现「重试」
- 请求统一走 `onlineFetch()`（AbortController + 12s 超时），`onlineErrMsg()` 转中文；`/top` 必须先 `r.text()` 再判 `r.ok` 与 `JSON.parse`，返回 HTML 时提示"返回的是网页而不是榜单数据，地址或路由可能不对"
- **绝不能静默吞掉失败**（早期版本用空 `.catch()`，导致"学生看不到榜却以为连上了"）
- 教程页 `showOnlineGuide()` 是独立屏幕，**含两套可选分支**（顶部两个按钮切换，默认看 `ONLINE_CONFIG.variant`，缺省 `aliyun`）：
  - **国内版 · 阿里云**（10 步）：注册实名 → 开通 FC → 建 Web 函数（Node.js 22 自定义运行时 Debian 12 / `node index.js` / 端口 9000 / 最小实例 0）→ 开通 OSS 建 Bucket → 生成 AccessKey → 三个文件（`FC_CODE` 后端程序、`FC_PKG` package.json、`FC_CONFIG` config.json 模板）→ `npm install ali-oss` 打 zip → 上传代码包 → **触发器改「无需认证」并勾 POST** → 取 `xxx.fcapp.run` 自测 → 回填 `ONLINE_CONFIG`
  - **国外版 · Cloudflare**（6 步）：建 D1（`WORKER_SQL`）→ 建 Worker 贴 `WORKER_CODE` → 绑定变量名 `DB` → 填 `workers.dev` 地址 → 自测
  - 两套都带一键复制按钮、逐步「点哪里」描述、注意事项（额度/保密/清空榜单/合规/停用），并共用同一接口契约，前端不用改；独立的《国内版在线榜搭建教程-阿里云》HTML 可随商品一起交付做图文版
- 服务端契约（买家可自行换实现）：

| 接口 | 说明 |
|---|---|
| `GET /submit?nick=&theme=&lesson=&total=&correct=&duration=` 或 `POST /submit` JSON | 写入一条成绩；返回 `{"ok":true}` |
| `GET /top?limit=50` | **按昵称聚合**返回 `[{nick, score, total, acc, quizzes, best, bestTotal, duration, at, lesson}]`：score=总分(累加答对数)、total=累计题量、acc=正确率、quizzes=答题次数、best=单次最高、duration=累计用时(秒)、at=最近提交时间、lesson=最近单元；排序 总分↓ → 正确率↓ → 最近↓ |
| `GET /del?key=&nick=` 或 `?key=&all=1` | 口令删除单人成绩 / 清空整榜；返回 `{ok, removed, left}`；口令错 403 `bad key`、昵称不存在 404 |
| `GET /` | 返回纯文本健康检查（如 `vocab rank api`） |

  - **删除走服务端口令**（`adminKey`，放服务端 `config.json` 或环境变量 `ADMIN_KEY`，**不要写进前端 HTML**）：网页排行榜卡片加「管理」按钮，教师输入一次口令（存本设备 localStorage，键 `vocab_online_admin_key`），列表里每条右侧 `✕` **双点确认**删除，另有「清空整张榜」双点确认。学生版 HTML 虽然也带着管理入口，但没口令删不动，也不会泄露口令。

  - 必须返回 `Access-Control-Allow-Origin: *`，并对 `OPTIONS` 返回 204
  - **国内版（阿里云 FC Web 函数）实现要点**：Node `http.createServer` 监听 `FC_SERVER_PORT || PORT || 9000`；启动命令 `node index.js`；运行环境 Node.js 22 自定义运行时 Debian 12；依赖 `ali-oss` 随 ZIP 一起上传（`node_modules` 必须在包里）；存储用 OSS 单对象追加日志（`scores.log`，`head` 取长度后 `append`，遇 `PositionNotEqualToLength` 重试）；凭据优先读环境变量，缺省读包内 `config.json`（`region/bucket/accessKeyId/accessKeySecret`）
  - **国内版必查的四个坑**：① 触发器默认「签名认证」→ 必须改「无需认证」，否则网关返回 `MissingRequiredHeader`；② 默认请求方法不含 `POST` → 勾上或走 GET；③ AccessKey 手抄极易串字符 → 报 `does not exist` / `SignatureDoesNotMatch`，直接重新生成并把 Secret 用 DOM 文本读出来核对；④ **别用 `putObject` 去“整理”`scores.log`**——一旦被 `put` 覆盖，对象从 Appendable 变成 Normal，后续 `append` 全部报 `The object is not appendable`，榜单从此只读不写（症状是页面显示已连接、但一条成绩都不进）。要删数据必须走 `/del` 接口，它内部用「删除对象 + 按行重新 `append`」重建 Appendable 日志；实现里还应把 `not appendable` 当可自愈错误自动修复再重试

### 掌握度与错题本
每个用户的数据里新增两个字段（都在 localStorage，自动初始化）：

```js
wordStats: { "protect": { s:10, c:8, w:2, streak:2, last:ts } }
wrongBook: { "protect": { en, cn, ph, isPhrase, ti, li, count, added, lastWrong } }
```

- `s/c/w` = 出现次数/答对/答错，`streak` = 当前连续答对次数
- **掌握度四档**：未练（没做过）→ 未掌握（答错且未连对）→ 待巩固（连对 1 次）→ 已掌握（连对 ≥2 次）
- **错题本**：答错或超时自动收录；同一词**连续答对 2 次自动移出**；支持手动移除与清空（二次点击确认）
- **错题本按「课本 → 单元」分组**：每个单元一行，**默认折叠**只显示单元名 + 红色圆形数字徽标（该单元错题数）；点单元行展开看具体单词，再点收起。错题 ≥2 个的单元行右侧有「重练本单元」，只抽该单元错题；顶部另有「全部重练」。错题记录带 `ti/li`，旧数据缺位置时用 `locateWord()` 在当前词库中反查；从错题本重练时按本题的 `ti/li` 回写，避免归属被覆盖成 null；展开状态存在 `wbOpen`，重渲染后保留
- **薄弱词优先出题**：加权随机抽样（Efraimidis-Spirakis），权重 未掌握 3.0 / 待巩固 1.6 / 未练 1.3 / 已掌握 0.4，既优先薄弱词又保留随机性
- **可视化**：词汇表单元顶部显示四档统计条，每个单词右侧显示掌握度徽章
- 错题本重练走 `startQuiz(null, null, n, pool)`，以错题作为题目池，不影响原有课本成绩记录

### 界面
- 清新海洋风：天蓝→靛蓝→紫渐变背景 + 白色毛玻璃卡片
- 响应式设计，适配手机和电脑
- 按钮悬停上浮+发光，弹窗弹性缩放动画
- 输入框同时设置 autocomplete/correct/capitalize="off"、spellcheck="false"（仅基础措施，**不足以阻止第三方输入法联想**，真正方案见下）

### 手机端兼容（硬要求，模板已内置，禁止回退）
目标场景是学生在手机浏览器（含微信/QQ 内置浏览器）中作答，必须遵守：

1. **禁止使用 `prompt()`、`alert()`、`confirm()`**：手机浏览器（尤其微信/QQ 内置浏览器）会直接屏蔽 `prompt()`，表现为点击卡片只有按压动画但不跳转。
   - 题数输入 → 网页内自定义模态框（模板中的 `#countModal`：5/10/20/全部 + 自定义数字框，数字框用 `type="number" inputmode="numeric"`）
   - 错误/提示 → 网页内 `showToast()` 浮动提示条
2. **本版本七种题型全部是四选一选择题**：不弹出系统键盘，也不依赖第三方输入法的联想控制；点击选项即可作答。
   - 答题、结果页、切换任何页面时调用 `hideVK()` 收起可能残留的旧键盘
   - 模板中保留的 `.vk-wrap` 仅用于兼容旧词库生成的历史页面，新生成的七题版不会触发
3. 题数选择、删除确认等所有交互都用网页内 modal/toast，不使用原生弹窗。

## 例句数据（examples）

三个来源，按优先级从高到低：

1. **词库自身的 `ex` + `exCn`**（推荐）：在组织词库 JSON 时直接写进每个单词条目。
   适合为某套讲义/某次测验定制例句。`ex` 也支持数组形式写多条。
2. **`assets/examples-cache.json`**：公共例句缓存，格式 `{"word": [{"en":"...","cn":"..."}]}`，
   适合把已有例句沉淀下来跨主题复用。生成脚本会自动合并。**这就是词库的「例句数据库」**：往里加词条，之后任何一次生成都会自动带例句，不需要联网、不依赖第三方接口。
   - **不推荐直接抓开源词典当例句**：实测 Wiktionary 机器可读版（kaikki.org）对高中词库覆盖率约 93%（必修一 179/192），但句子质量不可控——抽样里出现过粗口、国情政治话题、专业术语、古文腔；严格过滤后只剩 58%。且 Wiktionary 正文是 CC BY-SA 3.0（传染式共享许可），把它的句子嵌进要卖的 HTML 有合规风险。词典数据只适合人工挑选参考，正式例句建议自己写或让 AI 写，中英双语、贴合教材单元主题。
3. **`DEEPSEEK_DATA[word].examples`**：手动注入流程下的等价字段。

若某个单词三个来源都没有例句，弹窗中不显示「💬 例句」板块，不会报错。

### 默认必须补例句（硬规则）

生成词库时，**默认要为每个单词写 1 条中英双语例句并写进 `assets/examples-cache.json`**，不要等用户额外下指令；
用户明确说"不要例句"或"只要词表"时才跳过。理由：例句板块是产品卖点，缺例句时单词详情弹窗会少一整块，用户会当成功能坏了。

执行顺序：
1. 先把用户词库里的所有单词（含短语）去重列出来
2. 逐个写例句：**英文 8–16 词、必须含目标词、高中/四六级难度、贴近教材单元主题**；英文后面必须配一句自然的中文翻译
3. 统一写进 `examples-cache.json`（`{"word":[{"en":"…","cn":"…"}]}`），跑 `generate.py` 时脚本会自动合并
4. 生成日志里检查「有例句: N/M」，N 应等于词数 M；缺的词补上再重新生成

质量红线：不出现脏话、性、暴力、宗教、国别政治、品牌名与真实人名；不抄开源词典原文（见上条许可风险）；同一单元内例句句式不要高度雷同。

同一词库若跨多个单元，可分批写（每单元 50 词左右），写完一个单元就落盘一次，避免中断丢进度。

## 语法填空数据（cloze-cache.json）

`assets/cloze-cache.json` 的格式为：

```json
{
  "improve": {
    "items": [["His English has ___ a lot.", "improved", "improve"]],
    "forms": [["动词", "improve"], ["名词", "improvement"], ["过去式", "improved"], ["过去分词", "improved"]]
  }
}
```

- `items` 每项为 `[句子, 答案, 提示词]`，句子必须含 `___`
- `forms` 为该词的词族/变形列表，用于生成四选一干扰项
- 没有显式数据时，模板会从单词例句中查找包含该词变形形式的句子，把变形形式挖空；仍找不到才退回英译中
- 生成脚本只注入本次词库命中的条目，不要把整份 `cloze-cache.json` 塞进每个成品

## DeepSeek 词库集成

`assets/global-words.json` 来自 [vocabulary-book-by-deepseek](https://github.com/vxiaozhi/vocabulary-book-by-deepseek)，包含 12655 个单词的多词性释义和固定搭配。

`assets/inflections-cache.json` 是从该项目 `result/all/{首字母}/{word}.json` 的 DeepSeek AI 分析中提取的单词变形数据，目前覆盖 1505 词。生成新主题时，可通过 GitHub API 获取对应单词的分析文件，提取"单词变形"章节后追加到缓存中。

## 关键规则

- 输出为**单个 HTML 文件**，所有 CSS/JS 内联，无需联网（发音需浏览器 Web Speech API；在线榜为可选功能，默认关闭）
- **七种题型都是四选一**：英译中、中译英、词性转换、名词复数、过去式、过去分词、语法填空；语法填空句子中的空格统一用 `___`
- **整册/主题测试**：整册卡合并该 theme 全部词条，成绩键为 `t{ti}all`；单元成绩键仍为 `t{ti}l{li}`
- **不要把作者自己的在线榜端点写死进模板**：`ONLINE_CONFIG.endpoint` 出厂必须为空字符串，由使用者自行部署后填写
- 中文释义用分号 `；` 分隔多个意思，答题时任一即可匹配
- 英译中支持近义词/包含关系容错；中译英/选择/填空精确匹配（忽略大小写和空格）
- 干扰项自动从词库随机选取，无需手动配置
- **手机端硬约束**：禁用 `prompt/alert/confirm`（用网页内 modal/toast）；本版本七种题型全部为选择题，不再依赖英文输入法，也不再需要内置键盘
- 生成后必须用 `node --check` 验证 JS 语法；验证脚本中不得出现任何 `prompt(`/`alert(` 调用

## 注意事项

- 若用户提供 PDF/DOCX/图片讲义，先提取单词和释义再按 schema 组织
- 生成后建议在浏览器中打开验证首页、词汇表弹窗和一次测试流程
- 变形缓存仅覆盖已处理的单词，新主题需补充数据后变形板块才会显示
