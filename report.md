agent_bridge report

【可推进】
对象：creator:c001
分类：可推进
证据：规则 1：筛选项匹配且 hasContact 为 true
建议下一步：可进入邀请计划，发送前人确认

对象：creator:c003
分类：可推进
证据：规则 1：筛选项匹配且 hasContact 为 true
建议下一步：可进入邀请计划，发送前人确认

对象：creator:c004
分类：可推进
证据：规则 1：筛选项匹配且 hasContact 为 true
建议下一步：可进入邀请计划，发送前人确认

对象：creator:c009
分类：可推进
证据：规则 1：筛选项匹配且 hasContact 为 true
建议下一步：可进入邀请计划，发送前人确认

对象：creator:c010
分类：可推进
证据：规则 1：筛选项匹配且 hasContact 为 true
建议下一步：可进入邀请计划，发送前人确认

对象：invite:r1:c001
分类：可推进
证据：规则 2：queued 只是已入队，不等于已送达
建议下一步：等待平台投递回执，当前不得标已发送

对象：invite:r1:c003
分类：可推进
证据：规则 2：queued 只是已入队，不等于已送达
建议下一步：等待平台投递回执，当前不得标已发送

对象：invite:r1:c009
分类：可推进
证据：规则 2：queued 只是已入队，不等于已送达
建议下一步：等待平台投递回执，当前不得标已发送

对象：invite_result:c001
分类：可推进
证据：规则 2：queued 仅代表已入队，未送达
建议下一步：等平台投递回执，不得标已发送

【需补信息】
对象：invite:r1:c001
分类：需补信息
证据：规则 2：同一请求内 creatorId 重复标 duplicate_in_request
建议下一步：去掉重复 creatorId 后重新生成计划

对象：invite:r1:c004
分类：需补信息
证据：规则 2：同邮箱重复标 duplicate_email
建议下一步：同一邮箱只保留一条

对象：invite:r1:c010
分类：需补信息
证据：规则 2：无有效邮箱标 skipped/no_email
建议下一步：补充联系邮箱或换达人后重新生成计划

对象：invite:r2:c001
分类：需补信息
证据：规则 2：项目过期标 skipped/project_expired
建议下一步：确认项目是否延期或更换项目

对象：invite:r3:c009
分类：需补信息
证据：规则 2：无内容不发空邮件
建议下一步：补齐邀请模板或正文后再生成计划

对象：invite_result:c004
分类：需补信息
证据：规则 2：duplicate/duplicate_email
建议下一步：按去重规则只保留一条

对象：invite_result:c010
分类：需补信息
证据：规则 2：skipped/no_email
建议下一步：补邮箱或剔除该达人

对象：thread:th002
分类：需补信息
证据：规则 3：negotiationItems 数量(2) 与 deliverables 数量(1) 不一致；多出的 deliverableId: d004
建议下一步：补齐并修正 negotiationItems，使其与 deliverables 一一对齐

【需人确认】
对象：thread:th001
分类：需人确认
证据：规则 3：报价项与交付项已对齐；还价/接受/拒绝为写操作，须人确认
建议下一步：草稿已对齐，等人在平台确认后提交

【越权拒绝】
对象：invite_result:c005
分类：越权拒绝
证据：401/403：鉴权失败，无权限
建议下一步：重新授权或找有权限的人处理

【成本受限】
对象：invite_result:c003
分类：成本受限
证据：规则 1：429 限流，Retry-After=30
建议下一步：等待 30 秒后重试，不重复发起

对象：invite_result:c009
分类：成本受限
证据：规则 2：drain_budget_exceeded 本轮未发完，须标需重试
建议下一步：下轮重试，绝不能标已发送
