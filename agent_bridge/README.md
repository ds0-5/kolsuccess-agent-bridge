agent_bridge 说明

1. 依赖

Python 3.10 及以上。
只用标准库，不用安装第三方包。
测试用标准库 unittest。

2. 运行

进入 agent_bridge 目录，运行：

    python agent_bridge.py

需要换数据文件或模式时，在命令后跟两个位置参数：

    python agent_bridge.py fixtures/fixtures.json mock

第一个是数据文件路径，第二个是模式：mock 或 https，默认 mock。
https 是真实 HTTPS 接入预留位，需要两个环境变量：
AGENT_BRIDGE_BASE_URL
AGENT_BRIDGE_TOKEN
凭据不写进代码。

跑完会写 4 个文件：
agent_bridge/report.md
agent_bridge/errors.log
根目录 report.md
根目录 errors.log
根目录两份与里面两份内容一致。

3. 测试

进入 agent_bridge 目录，运行：

    python -m unittest -v test_agent_bridge

4. 输出示例（实际跑出来的）

report.md 开头：

    agent_bridge report

    【可推进】
    对象：creator:c001
    分类：可推进
    证据：规则 1：筛选项匹配且 hasContact 为 true
    建议下一步：可进入邀请计划，发送前人确认

errors.log：

    agent_bridge errors

    type=json_parse object=m1 message=JSON 解析失败: Expecting ',' delimiter: line 1 column 40 (char 39)
    type=missing_field object=m2 message=缺少 creatorId

5. 实测结果

python agent_bridge.py 成功，report.md 共 111 行，errors.log 共 2 条。
同一份 fixtures 连跑两次，report.md 的 sha256 都是 0652dada26172736001b98eea580088d180d093c9d28bd05d2113f3036acddc2，完全一致。
report.md 与根目录 report.md、errors.log 与根目录 errors.log 哈希一致。
python -m unittest -v test_agent_bridge：14 个测试全部通过（Ran 14 tests, OK）。

覆盖规则：
hasContact 过滤与稳定排序
200 个有效邮箱上限
超 1000 行拒绝
no_email、project_expired、no_content、duplicate_email、duplicate_in_request
报价项与交付项对齐检查
429、401、drain_budget_exceeded 归类
缺字段与坏 JSON 隔离进 errors.log
