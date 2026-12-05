# 词库 JSON 格式规范

生成测试应用时，需将词库数据按以下 JSON 格式组织，并注入模板的 `/*WORD_DATA_PLACEHOLDER*/` 位置。

## 顶层结构

```json
{
  "themes": [
    {
      "name": "课本名称（如 必修一、必修二）",
      "bgSeed": "背景关键词（如 back-to-school / nature-forest）",
      "lessons": [
        {
          "name": "单元名称（如 Unit 1 Back to school）",
          "bg": "本单元背景图（可选；本地图片路径或 data URI）",
          "words": [...],
          "phrases": [...]
        }
      ]
    }
  ]
}
```

> 数据结构中 `themes` 对应课本（整册就用一个 theme），`lessons` 对应单元。首页三按钮导航：单词默写/词汇表 → 选课本 → 选单元。
>
> **整册编排（一本教材 1500–2000 词）**：一册 = 一个 theme，一单元 = 一个 lesson，单元顺序与课本一致，不要合并/重排；`ti`/`li` 是稳定坐标（背景图、错题归属、成绩都靠它定位），加册只能往后追加。
>
> **单元背景图**：每个 lesson 的 `bg` 配一张与本单元主题相关的图（校园/自然/科技/艺术/音乐/体育/历史/职业/饮食等），单张压到 ≤120 KB、512–1024 px JPEG，成品单文件控制在 5 MB 以内。`generate.py` 会把本地路径自动内联成 base64，并在日志里打印「单元背景图: N/M」。没有 `bg` 的单元退回默认渐变，不报错。

## 单词条目（words）

```json
{
  "en": "英文单词",
  "cn": "中文释义（多个用分号分隔，如 \"保护；保存\"）",
  "ph": "/音标/（如 /prəˈtekt/）",
  "col": "讲义搭配（可选，如 \"protect the ecosystem 保护生态系统\"）",
  "ex": "英文例句（可选）",
  "exCn": "例句中文翻译（可选）"
}
```

字段说明：
- `en`：英文单词（必填）
- `cn`：中文释义，多个意思用分号 `；` 分隔（必填）
- `ph`：国际音标（可选，短语可无）
- `col`：讲义中的核心搭配，点击单词详情弹窗时在「💡 讲义搭配」板块显示（可选）
- `ex`：英文例句（可选）。支持两种写法：
  - 字符串：`"ex": "We must protect the environment."`
  - 数组（多条例句）：`"ex": [{"en": "...", "cn": "..."}, {"en": "...", "cn": "..."}]`
- `exCn`：单条例句时的中文翻译（可选）。若 `ex` 是数组，翻译直接写在各条的 `cn` 里

例句会在单词详情弹窗的「💬 例句」板块显示（最多 3 条），点击可朗读；错题回顾中也会显示第一条例句。

## 短语条目（phrases）

```json
{
  "en": "英文短语",
  "cn": "中文释义"
}
```

短语规则：
- `phrases` 可省略（模板按空数组处理，不会报错）
- 无音标字段
- 不参与词性转换、名词复数、过去式/过去分词、语法填空等变形题（因含空格）
- 只出英译中/中译英四选一
- 英译中匹配同样支持近义词/分号分隔容错
- 在词汇表页面点击短语仅发音，不弹出详情

## 示例

```json
{
  "themes": [
    {
      "name": "Environment & Nature",
      "bgSeed": "nature-forest",
      "lessons": [
        {
          "name": "Part 1 Word Bank",
          "words": [
            {"en": "protect", "cn": "保护；保存", "ph": "/prəˈtekt/", "col": "protect the ecosystem 保护生态系统",
             "ex": "We must protect the environment for future generations.", "exCn": "我们必须为子孙后代保护环境。"},
            {"en": "environment", "cn": "环境", "ph": "/ɪnˈvaɪrənmənt/",
             "ex": [{"en": "Plastic waste threatens the environment.", "cn": "塑料垃圾威胁环境。"},
                    {"en": "She studies environmental science.", "cn": "她学习环境科学。"}]}
          ],
          "phrases": [
            {"en": "water resource", "cn": "水资源"},
            {"en": "natural wetland", "cn": "天然湿地"}
          ]
        }
      ]
    }
  ]
}
```

## 规则

- themes 数组通常只放一个元素，name 作为页面大标题
- 每个 theme 下有多个 lesson，首页直接列出所有课时
- 每个 lesson 有 words（单词）和 phrases（短语）两个数组
- 中文释义支持分号分隔多个意思，答题时任一即可匹配
- bgSeed 用于生成与主题相关的背景图（可选，不填则用默认图）
- 测试题数由用户在点击课时后弹窗输入（默认 10），不再固定 25 题
