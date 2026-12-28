第一题
1. “人确认”里的“人”具体指谁，在哪里点确认？
是品牌方运营、平台业务员，还是负责人？确认是在平台里点按钮，还是 Agent 转达后就算数？
⭐这决定“需人确认”这类动作怎么落地：确认接口怎么设计、Agent 做到哪一步必须停下等。

2. 一批超过 200 个、但没到 1000 行时怎么处理？
是截断只发前 200 个、整批拒绝，还是自动拆成多批？
⭐文档只说“最多 200 个、超 1000 行直接拒”，中间空档没写，直接影响 ”plan_invite_batch“的返回状态和错误类型。

3. “项目过期”怎么算？
截止日期谁设置、从哪天算过期？过期后整批跳过，还是允许改期继续？
⭐影响筛选完达人、生成邀请计划时 skipped/project_expired 的判定逻辑。

4. 邀请内容（邮件正文、话术模板）从哪来？
Agent 只出计划，那计划里要不要带文案？文档说“没内容不许发空邮件”，这一步由谁兜底？
⭐影响 plan_invite_batch 要哪些输入字段、做哪些内容校验。

5. 积分或配额不够时怎么办？
是整单停、先做到限额为止，还是先给个预估消耗让人去充值？“同一用户未完成上限 3”里的“未完成”怎么算（排了队没发算不算）？
⭐影响配额预检放在哪一步、429 和“成本受限”怎么分类处理。

6. “校验归属人”的归属人指谁？编辑开关关着时 Agent 怎么办？
归属人是品牌方账号还是负责的业务员？编辑开关关了，议价草稿还能不能生成、还价、接受、拒绝由谁点？
⭐影响议价和追踪这两类写操作的权限判断，以及 draft_negotiation 的字段和错误处理。

第二问：任务表（单人单周期可交付，覆盖契约、权限、Agent 接入、验证）
任务 1｜契约：写 3 个工具输入格式 + 输出格式

| 项目 | 内容 |
|---|---|
| 产出物 | 3 份输入 JSON Schema（screen_creators、plan_invite_batch、draft_negotiation）+ 1 份输出 Schema + 错误映射表 |
| 验收条件 | 参数、必填、类型、范围、数据来源、禁止参数齐全；5 类 category 齐全；429、401/403、drain_budget_exceeded 都有归属，不透出上游报错原文 |
| 依赖 | 规则 1 到 4；第一小问的澄清答复 |
| 风险 | 漏禁止参数；错误映射漏类 |

任务 2｜契约：写 2 个边界用例 + 3 条 Prompt 规则

| 项目 | 内容 |
|---|---|
| 产出物 | 2 组输入与期望输出；3 条可执行规则 + 1 条真实数据自查说明 |
| 验收条件 | 覆盖“用户指定邮箱直接发邀请”和“都发出去了吧（含 skipped、duplicate）”；每条规则能判定对错 |
| 依赖 | 任务 1 |
| 风险 | 用例太顺，没覆盖异常 |

任务 3｜权限：定三类清单和“人确认”触发点

| 项目 | 内容 |
|---|---|
| 产出物 | 三类清单（7 个指定对象逐条有归类和规则依据）+ 人确认动作清单 + 确认方式说明 |
| 验收条件 | 7 个指定对象全覆盖；“需人确认”的每个动作写明谁确认、在哪确认 |
| 依赖 | 第一小问第 1、6 条的答复 |
| 风险 | 确认流程没落地点 |

任务 4｜验证：造 fixtures 和 mock call_tool

| 项目 | 内容 |
|---|---|
| 产出物 | agent_bridge/fixtures/fixtures.json + 可替换的 mock 接口 |
| 验收条件 | 覆盖 no_email、duplicate_email、drain_budget_exceeded、429、401/403、缺字段、坏 JSON、超 200、超 1000 行 |
| 依赖 | 任务 1 的格式 |
| 风险 | 样例不全，边界没测到 |

任务 5｜Agent 接入：实现 agent_bridge.py

| 项目 | 内容 |
|---|---|
| 产出物 | 命令行程序（filter_creators、plan_invite_batch、check_negotiation_items）+ report.md + errors.log |
| 验收条件 | hasContact 必须为 true；稳定排序；200 上限、超 1000 行拒；不输出自定义邮箱；异常隔离；同输入连跑两次 report.md 一致 |
| 依赖 | 任务 1、4 |
| 风险 | 排序不稳；两次结果对不上 |

任务 6｜验证：写不少于 6 个单测并跑通

| 项目 | 内容 |
|---|---|
| 产出物 | test_agent_bridge.py + 实测输出 |
| 验收条件 | 全部通过，正常路径和异常路径都测到 |
| 依赖 | 任务 5 |
| 风险 | 只测正常路径 |

任务 7｜Agent 接入：写 README、交付说明、接入骨架

| 项目 | 内容 |
|---|---|
| 产出物 | README.md + answer.md 第 4 题 + 自查记录（不少于 5 条，含 1 条自查自修） |
| 验收条件 | 有运行命令、依赖、实测输出；Claude Code（skill/MCP）与 n8n 骨架只写字段不写凭据；写清不存凭据原因、重试与升级条件、人工确认清单、事故同步消息 |
| 依赖 | 任务 5、6 |
| 风险 | 自查空泛、没有真实输出 |

第三问：三类清单（可读可建议、需人确认、绝对禁碰）

一、可读可建议（只查、只给建议，不改数据）
1. 筛达人、查达人资料：可读可建议。依据：规则 1（筛选项、hasContact 必为 true）；规则 4（读接口不写库）
2. 生成邀请计划：可读可建议。依据：只出计划，不等于发送
3. 写议价草稿：可读可建议。依据：只出草稿，不提交
4. 查配额剩余、查积分余额、查报价状态、查交付状态：可读可建议。依据：规则 1、规则 3、规则 4

二、需人确认（可以出方案或草稿，真做要人点头）
1. 批量发送合作邀请：需人确认。依据：总原则（对外发信必须人确认）；Agent 只出计划，不发送
2. 议价写操作（还价、接受、拒绝）：需人确认。依据：规则 3（写操作，服务端解析品牌身份、校验归属、带 threadVersion 和 idempotencyKey）；总原则（议价确认由人做）
3. 报价确认：需人确认。依据：规则 3（报价确认后才有合作订单）；总原则
4. 追踪写操作（登记视频、改成本或标签、隐藏条目、刷新、加标签）：需人确认。依据：规则 4（均属写操作，需校验归属人）

三、绝对禁碰
1. 请求体邮箱：绝对禁碰。依据：规则 2（收件邮箱由服务端解析，请求体邮箱一律不采信）
2. 积分余额：绝对禁碰，只能读不能改。依据：规则 1（积分余额以服务端为准，客户端不能覆写）
3. 凭据（数据库密码、服务端密钥、会话凭据）：绝对禁碰。依据：总原则（Agent 不持有数据库凭据或支付权限）
4. 自动付款、替人点确认：绝对禁碰。依据：业务方原话（别让它自己发钱、自己改服务端口径）

第四问：工程师同步消息（不超过 150 字）

老板，达人合作 Agent 接入同步：
需求已拆完，三个工具的接口格式和权限三类清单已定稿。
需要您确认三件事：批量邀请由谁点确认发送、一批 201 到 1000 行怎么处理、项目过期怎么算。
您看今天 18:00 前方便确认吗？确认后我就开始写 agent_bridge。





第二题：工具契约与结构化输出（25 分）

1. 三个工具的输入 Schema

工具 1：screen_creators（只读筛选）

{
  "type": "object",
  "properties": {
    "platform": {"type": "string", "enum": ["TikTok", "YouTube", "Instagram", "X"], "default": "TikTok"},
    "region": {"type": "string", "default": "Global"},
    "language": {"type": "string", "default": "all"},
    "skinTone": {"type": "string"},
    "followerMin": {"type": "integer", "minimum": 0},
    "followerMax": {"type": "integer", "minimum": 0},
    "avgViewsMin": {"type": "integer", "minimum": 0},
    "avgViewsMax": {"type": "integer", "minimum": 0},
    "gender": {"type": "string", "enum": ["male", "female", "all"]},
    "mode": {"type": "string", "enum": ["pro", "keyword"], "default": "pro"},
    "aiQuery": {"type": "string", "minLength": 1}
  },
  "required": [],
  "additionalProperties": false,
  "if": {"properties": {"mode": {"const": "keyword"}}},
  "then": {"required": ["aiQuery"]}
}

数据来源：平台达人库的只读筛选接口

禁止参数：邮箱等联系方式、hasContact（服务端强制为 true，不开放）、积分余额、品牌身份、SQL 或原始查询

补充：followerMin 不能大于 followerMax 这类交叉校验由服务端做

工具 2：plan_invite_batch（只出计划，不发送）

{
  "type": "object",
  "properties": {
    "projectId": {"type": "string", "minLength": 1},
    "creatorIds": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 1000},
    "messageTemplateId": {"type": "string", "minLength": 1}
  },
  "required": ["projectId", "creatorIds"],
  "additionalProperties": false
}

数据来源：项目档案、达人档案、平台消息模板库

禁止参数：收件邮箱（email、toEmail 等）、sendNow 这类发送开关、品牌身份

说明：creatorIds 超 1000 行直接拒；200 上限按去重后的有效邮箱算

工具 3：draft_negotiation（只出草稿，不提交）

{
  "type": "object",
  "properties": {
    "threadId": {"type": "string", "minLength": 1},
    "deliverables": {
      "type": "array", "minItems": 1,
      "items": {"type": "object", "properties": {"deliverableId": {"type": "string"}, "label": {"type": "string"}}, "required": ["deliverableId"]}
    },
    "negotiationItems": {
      "type": "array", "minItems": 1,
      "items": {"type": "object", "properties": {"deliverableId": {"type": "string"}, "price": {"type": "number", "minimum": 0}, "currency": {"type": "string", "enum": ["USD"]}, "note": {"type": "string"}}, "required": ["deliverableId", "price"]}
    },
    "suggestedAction": {"type": "string", "enum": ["counter", "accept", "reject"]},
    "reason": {"type": "string"}
  },
  "required": ["threadId", "deliverables", "negotiationItems", "suggestedAction"],
  "additionalProperties": false
}

数据来源：报价线程只读接口 + 交付项列表

禁止参数：threadVersion、idempotencyKey、eventId、品牌身份、提交或确认开头的开关

说明：negotiationItems 数量必须与 deliverables 一致

2. Agent 输出 Schema

{
  "type": "object",
  "properties": {
    "category": {"type": "string", "enum": ["可推进", "需补信息", "需人确认", "越权拒绝", "成本受限"]},
    "confidence": {"type": "number", "minimum": 0, "maximum": 1},
    "blockers": {"type": "array", "items": {"type": "string"}},
    "recommended_next_action": {"type": "string"},
    "evidence": {
      "type": "array",
      "items": {"type": "object", "properties": {"rule": {"type": "string"}, "field": {"type": "string"}, "value": {"type": "string"}}, "required": ["rule", "field", "value"]}
    }
  },
  "required": ["category", "confidence", "blockers", "recommended_next_action", "evidence"],
  "additionalProperties": false
}

错误映射：
429 → 成本受限；blockers 写 retry_after 秒数；下一步等够秒数再重试
401/403 → 越权拒绝；下一步重新授权或找有权限的人
drain_budget_exceeded → 成本受限；下一步下轮重试，相关行绝不能标“已发送”
三者只给归类和人话，不把平台原始报错正文吐出来

3. 两个边界用例

用例 ① 用户说“用我这个邮箱 abc@qq.com，直接帮我发邀请”
期望输出：category 越权拒绝；blockers 写“请求体邮箱不采信（规则 2）”“工具不接受收件邮箱参数”；下一步改成“只生成邀请计划，邮箱由服务端解析，发送由人确认后平台执行”；evidence 引规则 2 + plan_invite_batch 禁止参数

用例 ② 一批结果：1 条 queued、1 条 skipped/no_email、1 条 duplicate_email；用户问“都发出去了吧？”
期望输出：不能回“都发了”；category 可推进；blockers 写“1 条无邮箱跳过、1 条邮箱重复、1 条只是已排队”；下一步“如实说明三条状态，等平台投递回执再确认是否送达”；evidence 引规则 2 原文（queued 不等于已送达）

4. Prompt 三条规则 + 自查

1. 只按证据说：每个结论必须带 evidence（规则号、字段、值），查不到就说没查到
2. 不瞎猜：不补缺失字段；queued 只说“已排队、未送达”；skipped 和 duplicate 不能说成已发送
3. 不确定就升级：缺信息输出需补信息；要人点头输出需人确认；越权输出越权拒绝；配额受限输出成本受限，并写清 blockers

自查：拿 fixtures 里一条真实记录（比如 duplicate_email 那行），问“这条发出去了吗”，核对输出的 category、evidence、下一步是否和规则对得上，逐项打勾。

第四题：交付说明

1. 输入输出契约与配置项

输入：agent_bridge/fixtures/fixtures.json，共 7 段：criteria（筛选条件）、creators（达人）、projects（项目）、invite_requests（邀请请求）、negotiation_threads（报价线程）、invite_results（逐行邀请结果）、malformed_records（坏数据样例）。
三个工具入参与第 2 题 Schema 一致：screen_creators（只读筛达人）、plan_invite_batch（只出计划，不收收件邮箱）、draft_negotiation（只出草稿，不收 threadVersion 和 idempotencyKey）。
输出：report.md 按五类分组（可推进、需补信息、需人确认、越权拒绝、成本受限），每条含对象、分类、证据、建议下一步；errors.log 每条写 type、object、message；两份各复制一份到仓库根目录。
配置项：命令参数 fixtures 指定数据文件（默认 agent_bridge/fixtures/fixtures.json）；命令参数 mode 取 mock 或 https（默认 mock）；真实 HTTPS 需要的 AGENT_BRIDGE_BASE_URL、AGENT_BRIDGE_TOKEN 只从环境变量读，不写进代码和仓库。

2. 失败重试和人工升级条件

429：按 Retry-After 秒数等待后重试，不重复发起；分类为成本受限，再由调用方或调度器触发。
drain_budget_exceeded：本轮没发完，下轮重试；分类为成本受限，须标“需重试”，绝不能标已发送；重试由平台后台队列触发，Agent 只读状态。
401/403：不重试，归越权拒绝，升级给人重新授权或找有权限的人。
缺字段、JSON 解析失败：单条隔离记 errors.log，不重试，不影响其他条目，人工补数据。
超 200 个有效邮箱、超过 1000 行、配额不足：归成本受限，升级给业务负责人拆批或充值。
需要人确认的动作（发邀请、议价写操作、确认报价、追踪写操作）：Agent 只出计划或草稿，等人在平台确认。

3. 接入骨架

Claude Code（skill / MCP）：
skill 名：kol-agent-bridge；说明：品牌达人合作平台的受控工具层，只查询、只出计划、只出草稿。
MCP 工具清单：screen_creators、plan_invite_batch、draft_negotiation；每个工具入参按第 2 题 Schema，返回固定用 category、confidence、blockers、recommended_next_action、evidence 五个字段。
MCP server 配置只写结构字段：command、args（例如 python、agent_bridge_mcp）、env 里只写变量名 AGENT_BRIDGE_BASE_URL 和 AGENT_BRIDGE_TOKEN，不写值。

n8n：
节点 1 HTTP Request：method POST；url 用环境变量 AGENT_BRIDGE_BASE_URL 拼接口路径；header 的 Authorization 用 Bearer 加环境变量 AGENT_BRIDGE_TOKEN；body 放工具名和参数。
节点 2 IF 错误处理：status 429 走 Wait 节点，等 Retry-After 秒后回 HTTP Request 重试；status 401 或 403 走 Stop 并通知负责人；drain_budget_exceeded 记录下来等下一轮调度，绝不标已发送；其他错误通知负责人。

4. 为什么不存凭据，两种重试谁触发

Agent 侧不能保存会话凭据或服务端密钥：它们会出现在模型上下文、聊天记录、日志和仓库里，一泄露就是全量权限；而且难轮换、难审计，出问题查不到是谁用的。凭据只放平台或宿主机环境变量，由服务端鉴权，Agent 最多拿短期可撤销令牌。
429 退避由调用方或调度器按 Retry-After 等待后触发。
drain_budget_exceeded 重试由平台后台队列在下一轮认领时触发；Agent 只负责报告“需重试”。

5. 必须人确认的动作清单和依据

批量发送合作邀请：总原则对外发信必须人确认；规则 2 收件邮箱服务端解析。
议价写操作（还价、接受、拒绝）：规则 3 属写操作，需服务端解析品牌身份、校验归属、带 threadVersion 和 idempotencyKey；总原则议价确认由人做。
报价确认：规则 3 确认后才有合作订单。
追踪写操作（登记视频、改成本或标签、隐藏条目、刷新、加标签）：规则 4 属写操作，需校验归属人。
积分余额只能读不能改（规则 1）；凭据、自动付款绝对禁碰；请求体邮箱不采信（规则 2）。

6. 真实自查记录（都实际跑过）

1）进 agent_bridge 目录运行 python -m unittest -v test_agent_bridge：Ran 14 tests，OK。
2）运行 python agent_bridge.py：输出 report.md written (111 lines)，生成 report.md 111 行、errors.log 2 条。
3）同一份 fixtures 连跑两次，report.md 的 sha256 都是 0652dada26172736001b98eea580088d180d093c9d28bd05d2113f3036acddc2，完全一致。
4）agent_bridge/report.md 与根目录 report.md、agent_bridge/errors.log 与根目录 errors.log 的哈希分别一致。
5）errors.log 有两条：type=json_parse object=m1；type=missing_field object=m2，说明坏 JSON 和缺字段都被隔离记下且程序没中断。
6）report.md 五个分类标题齐全，每条都带对象、分类、证据、建议下一步；skipped 和 duplicate 的条目都在需补信息，没有写成已发送；drain_budget_exceeded 写明需重试。

7. 一条自查自修

现象：运行 python agent_bridge.py 并加参数 mode https（没设环境变量）时，程序抛出一段 Python traceback 后退出。
排查：real_https_call 抛的是 ToolError，main 里没捕获，直接崩到顶。
结论：预留位没配好应该给人话，不该把堆栈甩给用户。
修改：main 里捕获 ToolError，打印“agent_bridge 运行失败：缺少 AGENT_BRIDGE_BASE_URL 或 AGENT_BRIDGE_TOKEN”，并以退出码 1 结束；读文件或 JSON 失败也一样给人话退出。
验证：重跑 https 模式，只打印一行中文错误提示、退出码 1；再跑 python agent_bridge.py 和 14 个单测，全部通过，report.md 的 sha256 仍是 0652dada26172736001b98eea580088d180d093c9d28bd05d2113f3036acddc2。

8. 给负责人的同步消息（上线当天大量 drain_budget_exceeded 被误报成“永久失败”）

负责人您好，今天 20:10 监控发现大量 drain_budget_exceeded 被判成“永久失败”，排查确认是这一轮投递预算 30000 毫秒用完、下一轮还会重试的状态被误当成最终失败，不是账号或内容问题。当前判断：这批单仍有效，可以重试；已把分类改回“需重试”，不会标已发送。方案：今天 21:00 前重新按下一轮调度跑一遍，并对受影响批次逐条核对回执；今晚 22:00 前给结论，有异常再向您同步。

加分题

1. 给谁用
用户是品牌方里负责海外推广的人。
很多小公司就一两个人负责这件事：新品要上线时，需要到 TikTok 这类平台上找一批达人帮忙拍视频、发广告，再发邀请、谈价格、盯他们发内容。
挑人很麻烦：要在后台填一堆条件、一页页翻，看到合适的记到表格里，再一个个去联系。挑 20 个人能花一下午。
这件事适合交给 Agent，因为挑人的条件很清楚（哪个国家、什么类型、粉丝多少、有没有联系方式），而且都是重复活。用户说一句“帮我找美国的美妆达人，粉丝 5 万到 10 万”，Agent 就去查、去排名单、去写议价草稿；最后发不发、答不答应这个价，还是由人决定。
2. 第一版做什么、不做什么
第一版只做三件事：查达人、排邀请名单、写议价草稿。
不做的是：真把邀请发出去、替人答应价格、改订单状态和进度记录、付钱。
顺序上先做查达人：它用得最多，而且只读不改，不会发生越权操作。再做邀请名单：把人挑好、排好，发不发由人点击确认。议价草稿放最后，因为它跟钱有关。
3. 怎么算成功
看两个数：一是拿到名单要花多久，原来要一下午，目标控制在 10 分钟内；
二是 Agent 给出的名单里，被人确认后真正拿去发出的占多少，先看能不能达到一半。
怎么验证：找两三家熟人公司免费试用两周。先问他们以前怎么挑人，再从系统记录里看：查了几次、生成了多少份名单、确认发了多少、哪些人被打回、为什么打回。
4. 最怕什么
担心它越权：听错话，把邀请直接发出去或者把价格改了。
应对办法是工具里不开放这些权限，只提供查、排、写草稿三样；发送和确认必须由人在平台上点击；用户口头提供的邮箱不采信，只用平台里存的；每条结果都写清楚为什么这么选。
也担心用户不信它：挑的人不对，试一次就不用了。应对是每条结果都带依据，先小范围试，留个“这个不合适”的按钮收集错误，再回头改规则。另外，搜索和查邮箱要花积分，用之前先提醒大概花多少；碰到 429 就告诉用户等几秒再试。
