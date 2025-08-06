#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
import datetime

def add_title_slide(prs, title, subtitle):
    """添加标题幻灯片"""
    slide_layout = prs.slide_layouts[0]  # 标题布局
    slide = prs.slides.add_slide(slide_layout)
    
    title_shape = slide.shapes.title
    title_shape.text = title
    
    subtitle_shape = slide.placeholders[1]
    subtitle_shape.text = subtitle
    
    return slide

def add_section_title_slide(prs, title):
    """添加章节标题幻灯片"""
    slide_layout = prs.slide_layouts[2]  # 章节标题布局
    slide = prs.slides.add_slide(slide_layout)
    
    title_shape = slide.shapes.title
    title_shape.text = title
    
    # 设置标题格式
    for paragraph in title_shape.text_frame.paragraphs:
        paragraph.alignment = PP_ALIGN.CENTER
        for run in paragraph.runs:
            run.font.size = Pt(40)
            run.font.bold = True
    
    return slide

def add_content_slide(prs, title, content):
    """添加内容幻灯片"""
    slide_layout = prs.slide_layouts[1]  # 标题和内容布局
    slide = prs.slides.add_slide(slide_layout)
    
    title_shape = slide.shapes.title
    title_shape.text = title
    
    body_shape = slide.placeholders[1]
    text_frame = body_shape.text_frame
    text_frame.clear()  # 清除默认内容
    
    # 添加内容
    for item in content:
        p = text_frame.add_paragraph()
        p.text = item
        p.level = 0
        p.font.size = Pt(18)
    
    # 移除第一个空段落
    if len(text_frame.paragraphs) > 1 and text_frame.paragraphs[0].text == '':
        text_frame._element.remove(text_frame.paragraphs[0]._element)
    
    return slide

def add_two_content_slide(prs, title, left_title, left_content, right_title, right_content):
    """添加双栏内容幻灯片"""
    slide_layout = prs.slide_layouts[3]  # 两栏内容布局
    slide = prs.slides.add_slide(slide_layout)
    
    title_shape = slide.shapes.title
    title_shape.text = title
    
    # 左侧内容
    left_shape = slide.placeholders[1]
    left_text_frame = left_shape.text_frame
    left_text_frame.clear()
    
    # 添加左侧标题
    p = left_text_frame.add_paragraph()
    p.text = left_title
    p.font.bold = True
    p.font.size = Pt(20)
    
    # 添加左侧内容
    for item in left_content:
        p = left_text_frame.add_paragraph()
        p.text = item
        p.font.size = Pt(16)
    
    # 右侧内容
    right_shape = slide.placeholders[2]
    right_text_frame = right_shape.text_frame
    right_text_frame.clear()
    
    # 添加右侧标题
    p = right_text_frame.add_paragraph()
    p.text = right_title
    p.font.bold = True
    p.font.size = Pt(20)
    
    # 添加右侧内容
    for item in right_content:
        p = right_text_frame.add_paragraph()
        p.text = item
        p.font.size = Pt(16)
    
    return slide

def create_ondo_finance_ppt():
    """创建Ondo Finance介绍PPT"""
    prs = Presentation()
    
    # 设置幻灯片大小为16:9
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    
    # 1. 封面页
    add_title_slide(
        prs,
        "Ondo Finance 系统介绍",
        "将机构级金融产品带给所有人\n\n" + datetime.datetime.now().strftime("%Y年%m月")
    )
    
    # 2. 目录页
    add_content_slide(
        prs,
        "目录",
        [
            "一、公司概况",
            "二、主要产品体系",
            "三、注册流程",
            "四、购买流程",
            "五、收益与费用",
            "六、风险与合规",
            "七、生态系统合作伙伴",
            "八、未来发展路线",
            "九、联系方式与重要提示"
        ]
    )
    
    # 3. 公司概况章节
    add_section_title_slide(prs, "一、公司概况")
    
    # 3.1 公司简介
    add_content_slide(
        prs,
        "公司简介",
        [
            "• 成立时间：2021年",
            "• 公司定位：加密金融科技公司",
            "• 核心使命：将机构级金融产品和服务带给所有人",
            "• 业务模式：通过代币化现实世界资产（RWA）",
            "• 战略目标：连接传统金融（TradFi）和去中心化金融（DeFi）"
        ]
    )
    
    # 3.2 创始团队与投资背景
    add_two_content_slide(
        prs,
        "创始团队与投资背景",
        "创始团队",
        [
            "• Nathan Allman",
            "  - 联合创始人",
            "  - 前高盛数字资产团队",
            "",
            "• Pinku Suran",
            "  - 联合创始人",
            "  - 前高盛副总裁",
            "  - 领导区块链开发团队"
        ],
        "投资背景",
        [
            "• 融资总额：2400万美元",
            "",
            "• 主要投资方：",
            "  - Founders Fund (Peter Thiel)",
            "  - Pantera Capital",
            "  - Coinbase Ventures",
            "  - Digital Currency Group"
        ]
    )
    
    # 4. 主要产品体系章节
    add_section_title_slide(prs, "二、主要产品体系")
    
    # 4.1 USDY
    add_two_content_slide(
        prs,
        "USDY - 美元收益代币",
        "产品特点",
        [
            "• 由短期美国国债和银行活期存款支撑",
            "• 专为非美国居民设计",
            "• 当前年化收益率：约5.3%",
            "• 最低3%超额抵押",
            "• 当前实际抵押率：约10%"
        ],
        "安全保障",
        [
            "• 每日独立验证",
            "  - Ankura Trust负责",
            "• 破产隔离结构保护",
            "• 第三方托管和监督",
            "• 透明的储备金报告"
        ]
    )
    
    # 4.2 OUSG
    add_two_content_slide(
        prs,
        "OUSG - 短期美国国债",
        "产品特点",
        [
            "• 投资于BlackRock短期国债ETF (SHV)",
            "• 24/7即时稳定币铸造和赎回",
            "• 管理规模：超过1.74亿美元",
            "• 价格随收益增长（累积型）"
        ],
        "投资门槛",
        [
            "• 最低初始投资：10万美元",
            "• 最低赎回金额：5万美元",
            "• 即时赎回：1万美元",
            "• 适合机构投资者"
        ]
    )
    
    # 4.3 OMMF和Flux Finance
    add_two_content_slide(
        prs,
        "OMMF与Flux Finance",
        "OMMF - 货币市场基金",
        [
            "• 投资于BlackRock货币市场基金",
            "• 可转让的再平衡代币",
            "• 价格保持1美元",
            "• 收益通过额外代币分配"
        ],
        "Flux Finance - DeFi借贷",
        [
            "• 首个支持RWA抵押品的借贷协议",
            "• 使用OUSG作为抵押品借入稳定币",
            "• 基于Compound V2改进",
            "• 超额抵押系统确保安全"
        ]
    )
    
    # 5. 注册流程章节
    add_section_title_slide(prs, "三、注册流程")
    
    # 5.1 基本KYC流程
    add_content_slide(
        prs,
        "基本KYC流程（适用于USDY）",
        [
            "1. 访问Ondo Finance平台",
            "   • 进入 https://ondo.finance",
            "   • 点击'Launch App'",
            "",
            "2. 身份验证",
            "   • 提供个人基本信息",
            "   • 上传身份证明文件",
            "   • 完成地址验证",
            "",
            "3. 合规审查",
            "   • 确认非美国居民身份",
            "   • 通过AML（反洗钱）筛查",
            "   • 签署相关法律文件",
            "",
            "4. 等待批准（一般需要1-3个工作日）"
        ]
    )
    
    # 5.2 合格购买者认证
    add_two_content_slide(
        prs,
        "合格购买者认证（适用于OUSG）",
        "资格要求",
        [
            "• 个人投资者",
            "  - 净资产超过500万美元",
            "",
            "• 机构投资者",
            "  - 管理资产超过2500万美元"
        ],
        "额外步骤",
        [
            "• 提供财务证明文件",
            "• 完成详细背景调查",
            "• 专业投资者认证",
            "• 更严格的合规审查"
        ]
    )
    
    # 6. 购买流程章节
    add_section_title_slide(prs, "四、购买流程")
    
    # 6.1 USDY购买步骤
    add_content_slide(
        prs,
        "USDY购买步骤 - 使用稳定币",
        [
            "1. 准备USDC或USDT",
            "   • 在支持的交易所购买稳定币",
            "   • 转入连接的钱包",
            "",
            "2. 连接钱包",
            "   • 支持MetaMask、WalletConnect等",
            "   • 确保在正确的网络（Ethereum、Polygon、Mantle等）",
            "",
            "3. 执行购买",
            "   • 输入购买金额",
            "   • 确认交易",
            "   • 即时收到USDY代币",
            "",
            "4. 锁定期：首次购买需持有40天才能转账"
        ]
    )
    
    # 6.2 多链支持
    add_two_content_slide(
        prs,
        "多链支持与跨链桥接",
        "支持的区块链",
        [
            "• Ethereum（主网）",
            "• Polygon",
            "• Solana",
            "• Mantle"
        ],
        "跨链桥接",
        [
            "• 使用Ondo Bridge转移",
            "• 支持Axelar技术",
            "• 支持LayerZero技术",
            "• 安全的销毁-铸造机制"
        ]
    )
    
    # 7. 收益与费用章节
    add_section_title_slide(prs, "五、收益与费用")
    
    add_two_content_slide(
        prs,
        "收益来源与费用结构",
        "收益来源",
        [
            "• USDY",
            "  - 美国短期国债收益",
            "  - 当前约5.3% APY",
            "",
            "• OUSG",
            "  - BlackRock ETF收益",
            "  - 目标4%+",
            "",
            "• Flux Finance",
            "  - 借贷利差收益"
        ],
        "费用结构",
        [
            "• 管理费：0.15%年费",
            "  - OUSG至2025年1月1日前免费",
            "",
            "• 基金费用：最高0.35%",
            "",
            "• 无隐藏费用",
            "  - 透明定价",
            "  - 所有费用公开"
        ]
    )
    
    # 8. 风险与合规章节
    add_section_title_slide(prs, "六、风险与合规")
    
    add_two_content_slide(
        prs,
        "主要风险与合规措施",
        "主要风险",
        [
            "• 市场风险",
            "  - 美国国债价格波动",
            "",
            "• 监管风险",
            "  - 加密货币法规变化",
            "",
            "• 智能合约风险",
            "  - 技术漏洞可能性",
            "",
            "• 流动性风险",
            "  - 大额赎回可能延迟"
        ],
        "合规措施",
        [
            "• 严格的KYC/AML程序",
            "",
            "• 地理限制",
            "  - USDY不对美国居民开放",
            "",
            "• 与顶级金融机构合作",
            "",
            "• 定期第三方审计"
        ]
    )
    
    # 9. 生态系统合作伙伴章节
    add_section_title_slide(prs, "七、生态系统合作伙伴")
    
    add_two_content_slide(
        prs,
        "战略合作伙伴",
        "金融服务提供商",
        [
            "• BlackRock - 基金管理",
            "• Coinbase - 托管和经纪服务",
            "• Morgan Stanley - 金融服务",
            "• NAV Consulting - 基金管理",
            "• Ankura Trust - 独立验证"
        ],
        "区块链合作伙伴",
        [
            "• Polygon - 多链部署",
            "• Solana - 多链部署",
            "• Mantle - 多链部署",
            "• Axelar - 跨链技术",
            "• LayerZero - 跨链技术",
            "• Wintermute - 做市服务"
        ]
    )
    
    # 10. 未来发展路线章节
    add_section_title_slide(prs, "八、未来发展路线")
    
    add_content_slide(
        prs,
        "三阶段发展计划",
        [
            "第一阶段：推动代币化现金等价物的使用",
            "• 扩展到更多区块链",
            "• 提供即时铸造和赎回",
            "• 增强流动性和集成",
            "",
            "第二阶段：扩展到其他公开证券",
            "• 股票代币化",
            "• 债券代币化",
            "• 更多投资产品",
            "",
            "第三阶段：RWA及更多创新",
            "• 完整的金融服务生态系统",
            "• 机构级工具和服务",
            "• 全球金融基础设施整合"
        ]
    )
    
    # 11. 联系方式与重要提示
    add_section_title_slide(prs, "九、联系方式与重要提示")
    
    add_two_content_slide(
        prs,
        "联系我们",
        "联系方式",
        [
            "• 官方网站",
            "  https://ondo.finance",
            "",
            "• 客户支持",
            "  investors@ondo.finance",
            "",
            "• 合作咨询",
            "  partnerships@ondo.finance"
        ],
        "重要提示",
        [
            "• 投资前请仔细阅读所有法律文件",
            "",
            "• 了解您的投资资格和当地法规",
            "",
            "• 投资涉及风险，可能损失本金",
            "",
            "• 过往表现不代表未来收益"
        ]
    )
    
    # 12. 结束页
    add_title_slide(
        prs,
        "谢谢",
        "Ondo Finance - 将机构级金融产品带给所有人\n\n免责声明：本文档仅供参考，不构成投资建议"
    )
    
    # 保存PPT
    prs.save('Ondo_Finance_系统介绍.pptx')
    print("PPT已成功生成：Ondo_Finance_系统介绍.pptx")

if __name__ == "__main__":
    create_ondo_finance_ppt()