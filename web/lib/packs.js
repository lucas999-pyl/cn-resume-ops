/**
 * CN-Resume-Ops v3.0 — 22 Deep Orthogonal Industry Packs
 * Shared by Cloudflare Worker (web/src/worker.js) and Vercel API (web/api/analyze.js).
 */

export const PACK_RULES = {
  // === 一、互联网与泛科技 ===
  tech_backend_infra: {
    category: "互联网与科技",
    name: "后端 / 架构 / 运维 SRE / 测开 / 安全",
    theme: "tech",
    lang: "zh",
    rules:
      "突出高并发/低延迟/可用性 SLA/故障 MTTR/自动化覆盖率与架构取舍（为什么用这个方案）；严禁将“熟悉”拔高为“精通”，严禁将平均耗时偷改为 P50/P99；排雷重点查一人三岗（兼前端+运维+算法）、绩效占比≥30%、隐性大小周/无偿 on-call、外包驻场壳。",
  },
  tech_ai_algorithm: {
    category: "互联网与科技",
    name: "AI / 大模型 / Agent / 算法 / 数据科学",
    theme: "tech",
    lang: "zh",
    rules:
      "突出评测集口径（样本量+指标如召回率/准确率/BLEU/幻觉率）、推理吞吐/首字延迟 TTFT/成本优化与业务闭环；学术成果或开源项目进 custom_sections；严禁编造论文、SFT/RLHF 经验或卡规模；排雷重点查“调包侠当算法招”、算力数据全无却要求手搓大模型、高绩效压底薪。",
  },
  tech_frontend_mobile: {
    category: "互联网与科技",
    name: "前端 / 客户端 iOS·Android / 小程序 / 跨端",
    theme: "sidebar",
    lang: "zh",
    rules:
      "突出首屏 FCP/LCP、包体积裁剪、帧率/崩溃率、组件库复用率与跨端架构；严禁虚构原生底层或全栈能力；排雷重点查“前端兼 UI+测试+后端”、外包切图仔、无限改版不封需求。",
  },
  product_data_pm: {
    category: "互联网与科技",
    name: "产品经理 / 商业化 / 数据分析 / 策略产品",
    theme: "tech",
    lang: "zh",
    rules:
      "突出业务北极星指标（留存/付费率/ARPU/客单/转化漏斗）、从问题拆解→方案权衡→灰度实验 AB Test→结果复盘的闭环；严禁把整条业务线 GMV 吹成个人功劳；排雷重点查画图工具人无决策权、老板拍脑袋朝令夕改、产品兼客服/项目经理。",
  },

  // === 二、运营、内容与设计 ===
  newmedia_brand_pr: {
    category: "运营内容设计",
    name: "新媒体 / 内容运营 / 私域增长 / 品牌公关 PR",
    theme: "minimal",
    lang: "zh",
    rules:
      "突出平台属性（小红书/抖音/公众号/视频号）、自然流爆文率、CTR/完播率、私域复购/线索成本 CPL 与可复用内容 SOP；作品链接放 basic.links 或 custom_sections；严禁编造涨粉与 ROI；排雷重点查“全渠道一人包办（文案+拍摄+剪辑+投流）”、24小时追热点无调休、试用期白嫖策划案。",
  },
  ecommerce_crossborder: {
    category: "运营内容设计",
    name: "国内电商 / 直播投流 / 亚马逊 / TikTok 跨境",
    theme: "minimal",
    lang: "zh",
    rules:
      "明确类目客单价、站内外投流 ROI/ACOS/TACOS、退货率、毛利率与库存周转；跨境突出多站点/合规/红人/独立站独立运营闭环；严禁把公司总盘 GMV 写成个人操盘；排雷重点查“高提成画饼+超低底薪”、清库存背锅岗、铺货杂工、晚间盯播无补贴。",
  },
  design_ui_visual: {
    category: "运营内容设计",
    name: "UI / UX 交互 / 视觉平面 / 品牌 / 工业设计",
    theme: "sidebar",
    lang: "zh",
    rules:
      "作品集链接置于醒目位置；每条经历强调“设计解决什么业务痛点→规范/组件库沉淀→点击率/转化/研发还原效率提升”；严禁堆砌空泛审美词；排雷重点查“视觉+视频+3D+前端全包”、无休止比稿试稿白嫖、低配美工杂活。",
  },
  game_media_video: {
    category: "运营内容设计",
    name: "游戏策划 / 编导 / 后期剪辑 / MCN 制作",
    theme: "minimal",
    lang: "zh",
    rules:
      "游戏岗明确品类（SLG/二次元/休闲）与系统/数值/文案模块、留存/付费/LTV 数据；影视编导突出成片量、爆款播放/完播/带货转化与代表作链接；严禁把整个项目组流水算个人；排雷重点查“换皮快餐项目随时砍”、试用期骗完整脚本/策划案、通宵赶片无调休。",
  },

  // === 三、商业、增长与职能 ===
  sales_ka_bd: {
    category: "商业增长职能",
    name: "政企大客户 KA / SaaS 销售 / BD / 招投标",
    theme: "executive",
    lang: "zh",
    rules:
      "硬信号：年度回款额、目标完成率、平均客单价 ACV、续约/扩单率、招投标控标与决策链突破；允许基于原简历同量纲数字做合法完成率换算；严禁虚构业绩排名与客户名；排雷重点查“无底薪/极低底薪+不透明阶梯提成”、无线索纯陌拜、老客户不给分只让啃硬骨头。",
  },
  customer_success_ops: {
    category: "商业增长职能",
    name: "客户成功 CSM / 售后实施 / 商家服务运营",
    theme: "tech",
    lang: "zh",
    rules:
      "突出服务客户数与总 ARR、净留存率 NDR/续费率、增购 Upsell、上线交付周期与客户满意度 NPS；区分“纯接单客服”与“主动续费增长”；排雷重点查“名义 CSM 实为背销售指标/低薪客服”、高危烂尾项目背锅、7×24 待命。",
  },
  hr_admin_org: {
    category: "商业增长职能",
    name: "招聘 / HRBP / 薪酬绩效 / OD / 行政总助",
    theme: "classic",
    lang: "zh",
    rules:
      "招聘突出核心岗满编率/Offer 接受率/到岗周期/招聘渠道降本；HRBP/OD 突出业务线人效、离职率改善、绩效与组织诊断落地；行政总助突出预算控本、大型活动/合规零事故；排雷重点查“HRBP 实为纯打杂+裁员背锅”、招聘 KPI 虚高无预算、总助兼私人保姆。",
  },
  consulting_strategy_vc: {
    category: "商业增长职能",
    name: "管理咨询 MBB / 战投 FA / 行研 / 企业战略",
    theme: "classic",
    lang: "zh",
    rules:
      "遵循 MECE 与自上而下金字塔结构，突出项目规模、行业洞察、财务模型/尽调交付物与管理层采纳落地的商业价值；严禁夸大参与层级或虚构交易额；排雷重点查“挂战略名头做 PPT 秘书”、无休止出差/通宵画表、FA 纯佣金无底薪。",
  },

  // === 四、金融、财法与合规 ===
  finance_audit_tax: {
    category: "金融财法合规",
    name: "财务总账 / FP&A / 四大审计 / 税务内控",
    theme: "classic",
    lang: "zh",
    rules:
      "将 CPA/中级会计师/CTA/ACCA 等硬资质前置（或入 custom_sections）；突出账套规模、结账周期缩短、税务筹划合规节税、审计零重大差错与 ERP（SAP/用友/金蝶）落地；严禁虚构证书；排雷重点查“财务兼行政出纳两头跑”、两套账合规风险、旺季长期无偿加班。",
  },
  banking_securities_ins: {
    category: "金融财法合规",
    name: "银行管培·客户经理 / 券商投行 / 风控精算",
    theme: "formal",
    lang: "zh",
    rules:
      "银行突出 AUM/存贷款日均规模、不良率控制、对公授信与合规考评；券商/风控突出项目承做/建模/持牌资格（保代/CFA/FRM/精算）；校招默认教育置顶与政治面貌；排雷重点查“管培生实为长期柜员/拉存款考核”、纯拉人头保险代理壳、严苛末位淘汰。",
  },
  legal_compliance_ip: {
    category: "金融财法合规",
    name: "企业法务 / 律所非诉·诉讼 / 数据合规 / 知产",
    theme: "classic",
    lang: "zh",
    rules:
      "法律职业资格证（A 证）/专利代理师放显眼处；突出处理合同标的额、诉讼/仲裁胜诉或减损金额、合规体系搭建与专利挖掘量；严禁泄露涉密客户案号；排雷重点查“法务兼行政/催收”、律所授薪极低无案源、让法务替违法业务签字背锅。",
  },

  // === 五、硬科技、制造与工程 ===
  hardware_auto_chip: {
    category: "硬科技制造工程",
    name: "芯片 IC / 嵌入式 / 新能源汽车三电智驾 / 机器人",
    theme: "compact",
    lang: "zh",
    rules:
      "突出制程/平台（MCU/SoC/RTOS/AUTOSAR/ROS2）、流片/量产交付节点、功耗/算力/良率/BOM 降本与车规标准（ISO 26262/ASPICE）；专利放 custom_sections；排雷重点查“一人干原理图+PCB+嵌入式+测试”、车企强绩效与长期驻厂出差、画饼期权。",
  },
  supply_chain_mfg: {
    category: "硬科技制造工程",
    name: "供应链 / 采购 / PMC 计划 / 物流 / IE 与质量 QA",
    theme: "classic",
    lang: "zh",
    rules:
      "突出采购年盘子与降本率、交付准时率 OTD、库存周转天数 ITO、产线良率/UPH/CPK 与体系审核（ISO 9001/IATF 16949/6Sigma）；排雷重点查“采购背无底线压价指标”、工厂偏远无班车/两班倒、质量背锅无停线权。",
  },
  civil_arch_energy: {
    category: "硬科技制造工程",
    name: "土木建筑 / 机电造价 / 能源电力 / 化工环保",
    theme: "formal",
    lang: "zh",
    rules:
      "一级建造师/造价师/注册结构/安全工程师等执业证书前置；突出工程体量（面积/造价/装机容量）、工期控制、安全零事故与结算回款；排雷重点查“长期驻外偏远工地无休假”、垫资项目拖欠工资、证书挂靠风险。",
  },

  // === 六、体制、医教与外企 ===
  soe_gov_campus: {
    category: "体制医教外企",
    name: "国企 / 央企 / 事业单位 / 校招管培 / 综合文字",
    theme: "formal",
    lang: "zh",
    rules:
      "默认 formal 经典表格，校招教育置顶；突出政治面貌、专业对口、公文写作/综合协调/重点课题、奖学金与学生骨干经历；语言稳重得体、不浮夸；话术优先提供邮件自荐与网申开放题；排雷重点查“三方劳务派遣冒充正式编制”、岗位调剂到偏远基层。",
  },
  medical_pharma_bio: {
    category: "体制医教外企",
    name: "三甲医生规培 / 药企 MSL·CRA / 生物医药研发",
    theme: "academic",
    lang: "zh",
    rules:
      "执业医师/规培证/GCP 证书放显眼处；临床岗突出科室/手术量/病种管理；药企/科研岗在 custom_sections 单独列代表论文（标注一作/共一/IF/分区）、国自然等基金课题与专利；允许 2 页；话术优先邮件自荐；排雷重点查“无编同工不同酬”、科研指标苛刻、医药代表违规带金。",
  },
  academic_edu_teacher: {
    category: "体制医教外企",
    name: "高校教职 / 博士后 / 科研院所 / K12 与留学教培",
    theme: "academic",
    lang: "zh",
    rules:
      "高校/科研使用 academic 教育置顶，custom_sections 按规范悬挂缩进列出论文、基金项目、教学课程与专利；教培岗突出教师资格证、带班人数、提分率与续报率；排雷重点查“非升即走极端考核”、教培隐性电销指标与寒暑假无休。",
  },
  mnc_bilingual_overseas: {
    category: "体制医教外企",
    name: "外企全英文 / 双语 / 海归 / 海外求职 (English)",
    theme: "classic",
    lang: "en",
    rules:
      "【CRITICAL】Output resume in idiomatic, ATS-friendly professional English (set resume.lang='en', strong past-tense action verbs like Architected/Delivered/Reduced/Led, clean metric impact, NO age/marital status/political_status/photo in resume.basic). Keep the diagnostic report (verdict, red_flags, gaps, interview_qa) in Chinese for clear user review! 排雷重点查外企裁员/HC 冻结风险、纯中文团队却装外企、跨时区晚会常态化。",
  },
};

export const PACK_ALIASES = {
  internet_tech: "tech_backend_infra",
  ops_design_media: "newmedia_brand_pr",
  sales_bd: "sales_ka_bd",
  finance_legal_eng: "finance_audit_tax",
  soe_bank_academic: "soe_gov_campus",
};

export function resolvePack(rawKey) {
  const k = String(rawKey || "").trim();
  const mapped = PACK_ALIASES[k] || k;
  if (PACK_RULES[mapped]) {
    return { key: mapped, pack: PACK_RULES[mapped] };
  }
  return { key: "tech_backend_infra", pack: PACK_RULES.tech_backend_infra };
}
