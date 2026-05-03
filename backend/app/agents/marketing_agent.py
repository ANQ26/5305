from typing import Dict, Any, List, Optional
from datetime import datetime
import asyncio
import json
import uuid

from backend.app.agents.base import (
    BaseAgent, MessageType, AgentMessage, AgentState
)
from backend.app.config import settings

TARGET_MARKET_DATA = {
    "CN": {
        "market_name": "中国市场",
        "population_segment": {
            "total_population": "14.1亿",
            "fashion_conscious": "约3.5亿",
            "online_shoppers": "约8.5亿"
        },
        "key_cities": ["上海", "北京", "广州", "深圳", "杭州", "成都", "武汉"],
        "platforms": ["天猫", "淘宝", "京东", "抖音", "小红书", "微信小程序"],
        "price_sensitivity": {
            "low_end": "¥99-299",
            "mid_range": "¥300-999",
            "premium": "¥1000-5000",
            "luxury": "¥5000+"
        },
        "consumer_preferences": [
            "注重性价比",
            "关注品牌故事",
            "受KOL影响大",
            "喜欢独特设计",
            "关注可持续发展"
        ]
    },
    "US": {
        "market_name": "美国市场",
        "population_segment": {
            "total_population": "3.3亿",
            "fashion_conscious": "约1.2亿",
            "online_shoppers": "约2.5亿"
        },
        "key_cities": ["New York", "Los Angeles", "Chicago", "Houston", "Miami", "Seattle"],
        "platforms": ["Amazon", "Shopify", "Instagram", "TikTok", "Pinterest", "Etsy"],
        "price_sensitivity": {
            "low_end": "$20-50",
            "mid_range": "$50-200",
            "premium": "$200-500",
            "luxury": "$500+"
        },
        "consumer_preferences": [
            "注重品牌",
            "关注品质",
            "喜欢个性化",
            "受社交媒体影响",
            "关注可持续发展"
        ]
    },
    "EU": {
        "market_name": "欧盟市场",
        "population_segment": {
            "total_population": "4.47亿",
            "fashion_conscious": "约1.5亿",
            "online_shoppers": "约3亿"
        },
        "key_cities": ["Paris", "London", "Milan", "Berlin", "Madrid", "Amsterdam"],
        "platforms": ["Zalando", "ASOS", "Amazon", "Instagram", "TikTok", "Etsy"],
        "price_sensitivity": {
            "low_end": "€20-50",
            "mid_range": "€50-150",
            "premium": "€150-400",
            "luxury": "€400+"
        },
        "consumer_preferences": [
            "注重可持续发展",
            "关注品质",
            "喜欢独特设计",
            "受社交媒体影响",
            "关注品牌故事"
        ]
    }
}

PRICING_STRATEGIES = {
    "cost_plus": {
        "description": "成本加成定价法",
        "formula": "成本 × (1 + 利润率)",
        "typical_margins": {
            "fashion": 0.5,
            "premium": 1.0,
            "luxury": 2.0
        },
        "advantages": ["计算简单", "利润有保障", "易于理解"],
        "disadvantages": ["不考虑市场需求", "可能定价过高或过低"]
    },
    "market_based": {
        "description": "市场导向定价法",
        "formula": "参考竞品价格 ± 差异化价值",
        "factors": ["竞品定价", "品牌定位", "产品差异化", "市场需求"],
        "advantages": ["符合市场实际", "考虑竞争环境", "灵活调整"],
        "disadvantages": ["需要市场调研", "可能影响利润"]
    },
    "value_based": {
        "description": "价值导向定价法",
        "formula": "基于客户感知价值定价",
        "factors": ["品牌价值", "设计独特性", "客户体验", "情感价值"],
        "advantages": ["能实现更高利润", "强化品牌价值", "客户愿意支付溢价"],
        "disadvantages": ["需要强大品牌", "需要价值沟通"]
    },
    "penetration": {
        "description": "渗透定价法",
        "formula": "低定价快速占领市场",
        "scenarios": ["新品上市", "进入新市场", "建立用户基础"],
        "advantages": ["快速占领市场", "建立用户基础", "阻止竞争对手"],
        "disadvantages": ["利润低", "可能损害品牌形象", "难以提价"]
    },
    "skimming": {
        "description": "撇脂定价法",
        "formula": "高定价获取早期用户",
        "scenarios": ["创新产品", "限量发售", "高端市场"],
        "advantages": ["高利润", "建立高端形象", "回收研发成本"],
        "disadvantages": ["限制销量", "吸引竞争对手", "可能错过大众市场"]
    }
}

DISTRIBUTION_CHANNELS = {
    "online": {
        "direct_to_consumer": {
            "description": "品牌官网/小程序",
            "advantages": ["直接触达客户", "数据可控", "利润更高"],
            "disadvantages": ["获客成本高", "需要技术支持"],
            "typical_commission": 0,
            "platforms": ["品牌官网", "微信小程序", "独立站"]
        },
        "marketplaces": {
            "description": "电商平台",
            "advantages": ["流量大", "基础设施完善", "支付便捷"],
            "disadvantages": ["佣金高", "竞争激烈", "数据不完整"],
            "typical_commission": 0.05,
            "platforms_by_region": {
                "CN": ["天猫", "淘宝", "京东", "拼多多"],
                "US": ["Amazon", "Walmart.com", "Target.com"],
                "EU": ["Zalando", "ASOS", "Amazon.de", "Amazon.co.uk"]
            }
        },
        "social_commerce": {
            "description": "社交电商",
            "advantages": ["社交传播", "KOL/KOC带货", "互动性强"],
            "disadvantages": ["内容运营成本高", "依赖KOL资源"],
            "typical_commission": 0.10,
            "platforms_by_region": {
                "CN": ["抖音", "小红书", "微信视频号"],
                "US": ["Instagram Shop", "TikTok Shop", "Facebook Marketplace"],
                "EU": ["Instagram Shop", "TikTok Shop"]
            }
        }
    },
    "offline": {
        "retail_stores": {
            "description": "线下零售店",
            "advantages": ["体验式购物", "品牌形象展示", "即时交付"],
            "disadvantages": ["租金高", "库存压力大", "覆盖范围有限"],
            "typical_markup": 2.0,
            "models": ["直营门店", "加盟门店", "快闪店"]
        },
        "department_stores": {
            "description": "百货商场",
            "advantages": ["高端形象", "客流稳定", "配套服务完善"],
            "disadvantages": ["扣点高", "竞争激烈", "进入门槛高"],
            "typical_deduction": 0.25,
            "examples_by_region": {
                "CN": ["SKP", "恒隆广场", "太古汇", "万象城"],
                "US": ["Macy's", "Nordstrom", "Bloomingdale's"],
                "EU": ["Harrods", "Selfridges", "Galeries Lafayette"]
            }
        },
        "pop_up_stores": {
            "description": "快闪店",
            "advantages": ["成本低", "灵活性高", "营销效果好"],
            "disadvantages": ["短期效应", "需要营销配合"],
            "typical_duration": "1-3个月",
            "use_cases": ["新品发布", "品牌推广", "市场测试"]
        }
    },
    "wholesale": {
        "description": "批发渠道",
        "advantages": ["批量销售", "稳定订单", "风险共担"],
        "disadvantages": ["利润低", "品牌控制力弱", "依赖经销商"],
        "typical_margin": 0.3,
        "models": ["经销商", "代理商", "分销商"]
    }
}

MARKETING_CAMPAIGNS = {
    "launch_campaign": {
        "name": "新品上市推广",
        "duration": "4-8周",
        "phases": {
            "pre_launch": {
                "duration": "1-2周",
                "activities": [
                    "社交媒体预热",
                    "KOL/KOC种草",
                    "悬念营销",
                    "预约/预售开启"
                ],
                "goals": ["建立期待", "积累意向用户", "制造话题"]
            },
            "launch_week": {
                "duration": "1周",
                "activities": [
                    "全平台同步上市",
                    "直播带货",
                    "广告投放",
                    "KOL集中推广"
                ],
                "goals": ["销量爆发", "品牌曝光", "用户转化"]
            },
            "post_launch": {
                "duration": "2-5周",
                "activities": [
                    "用户运营",
                    "口碑营销",
                    "复购激励",
                    "数据分析优化"
                ],
                "goals": ["留存用户", "口碑传播", "数据优化"]
            }
        },
        "budget_allocation": {
            "content_creation": 0.2,
            "influencer_marketing": 0.3,
            "advertising": 0.3,
            "events": 0.1,
            "others": 0.1
        }
    },
    "seasonal_campaign": {
        "name": "季节性营销",
        "seasons": ["春季", "夏季", "秋季", "冬季"],
        "key_moments": [
            {"name": "新春", "timing": "1-2月", "focus": "红色系、喜庆、礼品"},
            {"name": "春夏新品", "timing": "3-4月", "focus": "轻薄、清新、色彩"},
            {"name": "618年中大促", "timing": "6月", "focus": "折扣、满减、清仓"},
            {"name": "秋装上市", "timing": "8-9月", "focus": "温暖、质感、复古"},
            {"name": "双11购物节", "timing": "11月", "focus": "大促、预售、直播"},
            {"name": "双12/年终", "timing": "12月", "focus": "清仓、礼品、年终总结"}
        ],
        "strategy": "季节主题 + 节日营销 + 促销活动"
    },
    "content_marketing": {
        "name": "内容营销",
        "content_types": {
            "educational": {
                "description": "穿搭教学、面料知识、搭配技巧",
                "platforms": ["小红书", "B站", "抖音", "公众号"],
                "frequency": "每周2-3篇"
            },
            "inspirational": {
                "description": "时尚趋势、街拍、名人穿搭",
                "platforms": ["Instagram", "小红书", "抖音"],
                "frequency": "每日更新"
            },
            "behind_scenes": {
                "description": "设计过程、工厂探访、团队故事",
                "platforms": ["公众号", "微博", "抖音"],
                "frequency": "每周1篇"
            },
            "user_generated": {
                "description": "用户穿搭、真实评价、晒单",
                "platforms": ["全平台"],
                "frequency": "持续运营"
            }
        },
        "kpi": ["阅读量", "互动率", "转化率", "品牌提及"]
    },
    "influencer_marketing": {
        "name": "KOL/KOC营销",
        "influencer_tiers": {
            "celebrity": {
                "description": "明星/头部KOL",
                "followers": "100万+",
                "cost_range": "¥10万-100万",
                "goals": ["品牌曝光", "形象背书", "话题制造"],
                "selection_criteria": ["品牌调性匹配", "受众重合度", "合作历史"]
            },
            "mid_tier": {
                "description": "腰部KOL",
                "followers": "10万-100万",
                "cost_range": "¥1万-10万",
                "goals": ["深度种草", "圈层渗透", "内容传播"],
                "selection_criteria": ["内容质量", "互动率", "粉丝精准度"]
            },
            "micro": {
                "description": "尾部KOL/KOC",
                "followers": "1万-10万",
                "cost_range": "¥1000-1万",
                "goals": ["口碑传播", "真实感", "长尾效应"],
                "selection_criteria": ["真实度", "内容自然", "粉丝信任度"]
            },
            "koc": {
                "description": "素人体验官",
                "followers": "1000-1万",
                "cost_range": "产品置换+小额佣金",
                "goals": ["真实评价", "社交传播", "UGC积累"],
                "selection_criteria": ["真实分享", "内容自然", "场景真实"]
            }
        },
        "platforms_by_region": {
            "CN": ["小红书", "抖音", "微博", "B站"],
            "US": ["Instagram", "TikTok", "YouTube", "Pinterest"],
            "EU": ["Instagram", "TikTok", "YouTube"]
        }
    }
}

COMPETITIVE_ANALYSIS_FRAMEWORK = {
    "direct_competitors": {
        "factors": [
            "价格定位",
            "产品风格",
            "目标人群",
            "销售渠道",
            "品牌影响力",
            "营销策略"
        ],
        "analysis_method": "SWOT分析 + 对比矩阵"
    },
    "indirect_competitors": {
        "examples": ["快时尚品牌", "奢侈品牌", "独立设计师品牌"],
        "factors": [
            "市场重叠度",
            "价格区间",
            "风格相似度",
            "渠道竞争"
        ]
    },
    "competitive_advantage": {
        "potential_sources": [
            "设计独特性",
            "价格优势",
            "品牌故事",
            "供应链优势",
            "技术创新",
            "客户体验"
        ]
    }
}

class MarketingAgent(BaseAgent):
    def __init__(self, agent_id: str):
        super().__init__(
            agent_id=agent_id,
            agent_type="marketing",
            name="营销策划Agent",
            description="负责市场定位、价格策略制定、渠道选择和营销推广方案设计"
        )
        self.market_data = TARGET_MARKET_DATA
        self.pricing_strategies = PRICING_STRATEGIES
        self.distribution_channels = DISTRIBUTION_CHANNELS
        self.marketing_campaigns = MARKETING_CAMPAIGNS
    
    async def execute_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        action = task.get("action")
        
        if action == "develop_marketing_plan":
            return await self._develop_marketing_plan(task)
        elif action == "define_target_market":
            return await self._define_target_market(task)
        elif action == "formulate_pricing_strategy":
            return await self._formulate_pricing_strategy(task)
        elif action == "select_distribution_channels":
            return await self._select_distribution_channels(task)
        elif action == "design_marketing_campaign":
            return await self._design_marketing_campaign(task)
        elif action == "perform_competitive_analysis":
            return await self._perform_competitive_analysis(task)
        elif action == "conduct_swot_analysis":
            return await self._conduct_swot_analysis(task)
        else:
            return {"error": f"Unknown action: {action}"}
    
    async def _develop_marketing_plan(self, task: Dict[str, Any]) -> Dict[str, Any]:
        creative_concept = task.get("creative_concept", {})
        supply_chain_estimate = task.get("supply_chain_estimate", {})
        target_region = task.get("target_region", "CN")
        budget_level = task.get("budget_level", "medium")
        
        style = creative_concept.get("style", "极简主义")
        target_audience = creative_concept.get("target_audience", {})
        
        target_market = await self._define_target_market({
            "style": style,
            "target_audience": target_audience,
            "target_region": target_region
        })
        
        pricing_strategy = await self._formulate_pricing_strategy({
            "supply_chain_estimate": supply_chain_estimate,
            "style": style,
            "target_market": target_market,
            "target_region": target_region
        })
        
        distribution_channels = await self._select_distribution_channels({
            "style": style,
            "target_audience": target_audience,
            "target_region": target_region,
            "price_level": pricing_strategy.get("price_level", "mid_range")
        })
        
        marketing_campaign = await self._design_marketing_campaign({
            "style": style,
            "target_audience": target_audience,
            "target_region": target_region,
            "budget_level": budget_level,
            "campaign_type": "launch_campaign"
        })
        
        competitive_analysis = await self._perform_competitive_analysis({
            "style": style,
            "price_level": pricing_strategy.get("price_level", "mid_range"),
            "target_region": target_region
        })
        
        swot_analysis = await self._conduct_swot_analysis({
            "creative_concept": creative_concept,
            "supply_chain_estimate": supply_chain_estimate,
            "competitive_analysis": competitive_analysis,
            "target_region": target_region
        })
        
        return {
            "executive_summary": self._generate_executive_summary(
                style, target_audience, target_region, pricing_strategy
            ),
            "target_market": target_market,
            "pricing_strategy": pricing_strategy,
            "distribution_channels": distribution_channels,
            "marketing_campaign": marketing_campaign,
            "competitive_analysis": competitive_analysis,
            "swot_analysis": swot_analysis,
            "budget_estimate": self._generate_budget_estimate(
                budget_level, target_region
            ),
            "timeline": self._generate_timeline(),
            "kpis": self._define_kpis(),
            "risk_assessment": self._generate_marketing_risks()
        }
    
    async def _define_target_market(self, task: Dict[str, Any]) -> Dict[str, Any]:
        style = task.get("style", "极简主义")
        target_audience = task.get("target_audience", {})
        target_region = task.get("target_region", "CN")
        
        region_data = self.market_data.get(target_region, self.market_data["CN"])
        
        style_market_fit = self._analyze_style_market_fit(style, target_region)
        
        audience_segmentation = self._segment_audience(target_audience, style)
        
        return {
            "region": target_region,
            "region_data": region_data,
            "style_market_fit": style_market_fit,
            "audience_segmentation": audience_segmentation,
            "primary_segment": audience_segmentation.get("primary", {}),
            "secondary_segments": audience_segmentation.get("secondary", []),
            "market_size_estimate": self._estimate_market_size(style, target_region),
            "growth_potential": self._assess_growth_potential(style, target_region)
        }
    
    def _analyze_style_market_fit(self, style: str, region: str) -> Dict[str, Any]:
        style_popularity = {
            "极简主义": {
                "CN": {"popularity": "高", "trend": "上升", "reason": "都市白领、简约生活理念流行"},
                "US": {"popularity": "中高", "trend": "稳定", "reason": "经典审美、北欧风格影响"},
                "EU": {"popularity": "高", "trend": "稳定", "reason": "北欧、巴黎极简主义传统"}
            },
            "街头风": {
                "CN": {"popularity": "高", "trend": "上升", "reason": "年轻一代、国潮兴起"},
                "US": {"popularity": "高", "trend": "稳定", "reason": "街头文化发源地"},
                "EU": {"popularity": "中高", "trend": "上升", "reason": "伦敦、巴黎街头文化"}
            },
            "优雅风": {
                "CN": {"popularity": "中高", "trend": "上升", "reason": "中产阶级崛起、职场需求"},
                "US": {"popularity": "中", "trend": "稳定", "reason": "商务休闲趋势"},
                "EU": {"popularity": "高", "trend": "稳定", "reason": "巴黎、米兰时尚传统"}
            },
            "运动风": {
                "CN": {"popularity": "高", "trend": "上升", "reason": "健康意识、国潮运动品牌"},
                "US": {"popularity": "高", "trend": "稳定", "reason": "运动文化浓厚"},
                "EU": {"popularity": "中高", "trend": "上升", "reason": "运动休闲趋势"}
            }
        }
        
        style_data = style_popularity.get(style, style_popularity["极简主义"])
        return style_data.get(region, style_data["CN"])
    
    def _segment_audience(self, target_audience: Dict[str, Any], style: str) -> Dict[str, Any]:
        age_range = target_audience.get("age_range", "25-40")
        characteristics = target_audience.get("characteristics", "")
        
        primary_segment = {
            "age_range": age_range,
            "lifestyle": self._infer_lifestyle(style),
            "shopping_habits": self._infer_shopping_habits(style),
            "media_usage": self._infer_media_usage(age_range),
            "price_sensitivity": target_audience.get("price_sensitivity", "中等"),
            "key_drivers": self._identify_key_drivers(style, characteristics)
        }
        
        secondary_segments = []
        
        if "25-40" in age_range:
            secondary_segments.append({
                "age_range": "18-24",
                "relation": "年轻群体，风格追求者",
                "potential": "品牌未来用户"
            })
        
        if style in ["极简主义", "优雅风"]:
            secondary_segments.append({
                "age_range": "35-50",
                "relation": "成熟消费群体，购买力强",
                "potential": "高价值用户"
            })
        
        return {
            "primary": primary_segment,
            "secondary": secondary_segments
        }
    
    def _infer_lifestyle(self, style: str) -> List[str]:
        lifestyle_map = {
            "极简主义": ["都市生活", "品质追求", "简约生活", "设计爱好者"],
            "街头风": ["年轻活力", "潮流追逐", "社交活跃", "音乐/艺术爱好者"],
            "优雅风": ["职场精英", "品质生活", "社交活动", "文化艺术爱好者"],
            "运动风": ["健康生活", "运动爱好者", "活力四射", "实用主义"]
        }
        return lifestyle_map.get(style, lifestyle_map["极简主义"])
    
    def _infer_shopping_habits(self, style: str) -> List[str]:
        shopping_map = {
            "极简主义": ["品质优先", "品牌忠诚", "关注设计", "线上线下结合"],
            "街头风": ["潮流敏感", "限量版追逐", "社交分享", "线上为主"],
            "优雅风": ["品牌意识强", "注重体验", "品质优先", "线下体验线上购买"],
            "运动风": ["功能优先", "品牌忠诚", "关注性价比", "线上为主"]
        }
        return shopping_map.get(style, shopping_map["极简主义"])
    
    def _infer_media_usage(self, age_range: str) -> List[str]:
        if "18-24" in age_range:
            return ["抖音", "小红书", "B站", "Instagram", "TikTok"]
        elif "25-40" in age_range:
            return ["微信", "小红书", "微博", "抖音", "电商平台"]
        else:
            return ["微信", "微博", "电商平台", "线下渠道"]
    
    def _identify_key_drivers(self, style: str, characteristics: str) -> List[str]:
        drivers = []
        
        style_drivers = {
            "极简主义": ["设计感", "品质", "简约美学", "品牌调性"],
            "街头风": ["独特性", "限量感", "潮流度", "社交属性"],
            "优雅风": ["品质感", "品牌", "设计细节", "场合适用性"],
            "运动风": ["功能性", "舒适度", "性价比", "品牌认可"]
        }
        
        drivers.extend(style_drivers.get(style, style_drivers["极简主义"]))
        
        if "品质" in characteristics:
            drivers.append("高品质面料")
        if "个性" in characteristics:
            drivers.append("独特设计")
        if "价格" in characteristics:
            drivers.append("性价比")
        
        return drivers
    
    def _estimate_market_size(self, style: str, region: str) -> Dict[str, Any]:
        region_data = self.market_data.get(region, self.market_data["CN"])
        
        style_market_share = {
            "极简主义": 0.15,
            "街头风": 0.20,
            "优雅风": 0.10,
            "运动风": 0.25
        }
        
        share = style_market_share.get(style, 0.15)
        
        return {
            "total_fashion_market": f"根据{region}市场数据估算",
            "target_segment_size": f"约占时尚市场的{share*100:.0f}%",
            "estimated_annual_growth": "5-15%",
            "key_growth_drivers": [
                "中产阶级崛起",
                "消费升级",
                "个性化需求",
                "线上购物普及"
            ]
        }
    
    def _assess_growth_potential(self, style: str, region: str) -> Dict[str, Any]:
        style_growth = {
            "极简主义": {
                "potential": "高",
                "reasons": ["消费升级", "简约生活理念", "设计意识提升"]
            },
            "街头风": {
                "potential": "高",
                "reasons": ["年轻消费群体", "国潮兴起", "社交传播"]
            },
            "优雅风": {
                "potential": "中高",
                "reasons": ["职场需求", "品质生活", "女性消费力提升"]
            },
            "运动风": {
                "potential": "高",
                "reasons": ["健康意识", "运动休闲趋势", "运动品牌时尚化"]
            }
        }
        
        return style_growth.get(style, style_growth["极简主义"])
    
    async def _formulate_pricing_strategy(self, task: Dict[str, Any]) -> Dict[str, Any]:
        supply_chain_estimate = task.get("supply_chain_estimate", {})
        style = task.get("style", "极简主义")
        target_market = task.get("target_market", {})
        target_region = task.get("target_region", "CN")
        
        cost_estimate = supply_chain_estimate.get("cost_estimate", {})
        cost_per_garment = cost_estimate.get("total_cost_per_garment", 100)
        
        region_data = self.market_data.get(target_region, self.market_data["CN"])
        
        price_level = self._determine_price_level(style, target_region)
        
        pricing_strategy = self._select_pricing_strategy(style, price_level)
        
        recommended_margin = self._recommend_margin(style, price_level)
        
        suggested_price = cost_per_garment * (1 + recommended_margin)
        
        price_range = self._calculate_price_range(suggested_price, price_level, target_region)
        
        competitive_pricing = self._analyze_competitive_pricing(style, price_level, target_region)
        
        return {
            "recommended_strategy": pricing_strategy,
            "price_level": price_level,
            "cost_per_unit": round(cost_per_garment, 2),
            "recommended_margin": f"{recommended_margin*100:.0f}%",
            "suggested_retail_price": round(suggested_price, 2),
            "price_range": price_range,
            "currency": region_data.get("currency", "CNY"),
            "competitive_analysis": competitive_pricing,
            "discount_strategy": self._recommend_discount_strategy(price_level),
            "promotional_pricing": self._recommend_promotional_pricing(price_level)
        }
    
    def _determine_price_level(self, style: str, region: str) -> str:
        style_price_mapping = {
            "极简主义": "mid_range",
            "街头风": "mid_range",
            "优雅风": "premium",
            "运动风": "mid_range",
            "复古风": "mid_range",
            "职业风": "premium",
            "前卫艺术": "premium",
            "浪漫风": "mid_range"
        }
        
        return style_price_mapping.get(style, "mid_range")
    
    def _select_pricing_strategy(self, style: str, price_level: str) -> Dict[str, Any]:
        if price_level == "luxury":
            return {
                "strategy": "value_based",
                "description": "价值导向定价法",
                "reason": "高端市场注重品牌价值和情感价值"
            }
        elif price_level == "premium":
            return {
                "strategy": "market_based",
                "description": "市场导向定价法",
                "reason": "中高端市场需要平衡价值和竞争"
            }
        else:
            return {
                "strategy": "cost_plus",
                "description": "成本加成定价法",
                "reason": "中端市场注重性价比"
            }
    
    def _recommend_margin(self, style: str, price_level: str) -> float:
        margin_by_level = {
            "low_end": 0.4,
            "mid_range": 0.6,
            "premium": 1.0,
            "luxury": 2.0
        }
        
        style_margin_adjustment = {
            "极简主义": 1.0,
            "街头风": 1.1,
            "优雅风": 1.3,
            "运动风": 0.9,
            "复古风": 1.0,
            "职业风": 1.2
        }
        
        base_margin = margin_by_level.get(price_level, 0.6)
        adjustment = style_margin_adjustment.get(style, 1.0)
        
        return base_margin * adjustment
    
    def _calculate_price_range(
        self,
        base_price: float,
        price_level: str,
        target_region: str
    ) -> Dict[str, Any]:
        range_percentage = {
            "low_end": 0.2,
            "mid_range": 0.25,
            "premium": 0.3,
            "luxury": 0.4
        }
        
        percentage = range_percentage.get(price_level, 0.25)
        
        lower_bound = round(base_price * (1 - percentage), 2)
        upper_bound = round(base_price * (1 + percentage), 2)
        
        region_data = self.market_data.get(target_region, self.market_data["CN"])
        price_ranges = region_data.get("price_sensitivity", {})
        
        return {
            "recommended_price": round(base_price, 2),
            "lower_bound": lower_bound,
            "upper_bound": upper_bound,
            "market_reference": price_ranges.get(price_level, "N/A")
        }
    
    def _analyze_competitive_pricing(
        self,
        style: str,
        price_level: str,
        target_region: str
    ) -> Dict[str, Any]:
        competitive_brands = {
            "极简主义": {
                "mid_range": ["COS", "Arket", "Everlane"],
                "premium": ["The Row", "Jil Sander", "Helmut Lang"]
            },
            "街头风": {
                "mid_range": ["Stüssy", "Palace", "Supreme"],
                "premium": ["Fear of God", "Off-White"]
            },
            "优雅风": {
                "mid_range": ["&OtherStories", "Mango", "Zara Premium"],
                "premium": ["Chanel", "Dior", "Valentino"]
            },
            "运动风": {
                "mid_range": ["Nike", "Adidas", "Lululemon"],
                "premium": ["Nike Lab", "Adidas Consortium"]
            }
        }
        
        style_brands = competitive_brands.get(style, competitive_brands["极简主义"])
        level_brands = style_brands.get(price_level, style_brands.get("mid_range", []))
        
        return {
            "key_competitors": level_brands,
            "price_positioning": {
                "strategy": "差异化定价",
                "recommendation": "根据品牌定位和产品差异化调整价格"
            },
            "competitive_advantage": self._identify_pricing_advantage(style, price_level)
        }
    
    def _identify_pricing_advantage(self, style: str, price_level: str) -> List[str]:
        advantages = []
        
        if price_level == "mid_range":
            advantages.append("性价比优势 - 设计感媲美高端品牌，价格更亲民")
        
        if style in ["街头风", "运动风"]:
            advantages.append("设计独特性 - 避免同质化竞争")
        
        advantages.append("小单快反模式 - 更低的库存风险，更灵活的定价")
        
        return advantages
    
    def _recommend_discount_strategy(self, price_level: str) -> Dict[str, Any]:
        strategies = {
            "low_end": {
                "regular_discount": "10-20%",
                "promotional_discount": "20-30%",
                "clearance_discount": "30-50%",
                "frequency": "频繁促销"
            },
            "mid_range": {
                "regular_discount": "0-10%",
                "promotional_discount": "15-25%",
                "clearance_discount": "25-40%",
                "frequency": "大促期间"
            },
            "premium": {
                "regular_discount": "0%",
                "promotional_discount": "10-15%",
                "clearance_discount": "15-25%",
                "frequency": "每年1-2次大促"
            },
            "luxury": {
                "regular_discount": "0%",
                "promotional_discount": "0-5%",
                "clearance_discount": "10-15%",
                "frequency": "极少促销"
            }
        }
        
        return strategies.get(price_level, strategies["mid_range"])
    
    def _recommend_promotional_pricing(self, price_level: str) -> Dict[str, Any]:
        promotions = {
            "mid_range": [
                {"type": "首单优惠", "discount": "10-15%", "goal": "新客转化"},
                {"type": "满减活动", "threshold": "2件或满额", "discount": "200-500元", "goal": "提高客单价"},
                {"type": "会员专享", "discount": "额外5-10%", "goal": "会员留存"},
                {"type": "限时秒杀", "discount": "30-50%", "goal": "清库存、造流量"}
            ],
            "premium": [
                {"type": "满赠活动", "threshold": "满额", "gift": "配饰或小样", "goal": "不打折也能促销"},
                {"type": "会员积分", "reward": "积分抵现或专属礼品", "goal": "长期留存"},
                {"type": "限量发售", "scarcity": "限量款、独家款", "goal": "制造稀缺感"},
                {"type": "私人定制", "premium": "定制服务", "goal": "高价值客户"}
            ]
        }
        
        if price_level in ["low_end", "mid_range"]:
            return {"strategies": promotions["mid_range"]}
        else:
            return {"strategies": promotions["premium"]}
    
    async def _select_distribution_channels(self, task: Dict[str, Any]) -> Dict[str, Any]:
        style = task.get("style", "极简主义")
        target_audience = task.get("target_audience", {})
        target_region = task.get("target_region", "CN")
        price_level = task.get("price_level", "mid_range")
        
        region_data = self.market_data.get(target_region, self.market_data["CN"])
        
        primary_channels = self._determine_primary_channels(style, price_level, target_region)
        
        secondary_channels = self._determine_secondary_channels(style, price_level, target_region)
        
        channel_strategy = self._develop_channel_strategy(
            style, price_level, target_region, primary_channels, secondary_channels
        )
        
        return {
            "primary_channels": primary_channels,
            "secondary_channels": secondary_channels,
            "channel_strategy": channel_strategy,
            "platforms_by_channel": self._list_platforms(primary_channels, target_region),
            "launch_phase_strategy": self._develop_launch_phase_strategy(style, target_region),
            "expansion_phase_strategy": self._develop_expansion_phase_strategy(style, target_region)
        }
    
    def _determine_primary_channels(
        self,
        style: str,
        price_level: str,
        target_region: str
    ) -> List[Dict[str, Any]]:
        channels = []
        
        if price_level in ["premium", "luxury"]:
            channels.append({
                "channel": "direct_to_consumer",
                "type": "online",
                "description": "品牌官网/小程序",
                "priority": "高",
                "reason": "品牌体验、数据可控、利润更高"
            })
            
            if target_region == "CN":
                channels.append({
                    "channel": "social_commerce",
                    "type": "online",
                    "description": "社交电商",
                    "priority": "高",
                    "reason": "KOL带货、社交传播"
                })
        else:
            channels.append({
                "channel": "marketplaces",
                "type": "online",
                "description": "电商平台",
                "priority": "高",
                "reason": "流量大、基础设施完善"
            })
            
            channels.append({
                "channel": "social_commerce",
                "type": "online",
                "description": "社交电商",
                "priority": "高",
                "reason": "年轻用户、社交传播"
            })
        
        return channels
    
    def _determine_secondary_channels(
        self,
        style: str,
        price_level: str,
        target_region: str
    ) -> List[Dict[str, Any]]:
        channels = []
        
        if price_level in ["premium", "luxury"]:
            channels.append({
                "channel": "department_stores",
                "type": "offline",
                "description": "高端百货",
                "priority": "中",
                "reason": "品牌形象、高端客户"
            })
            
            channels.append({
                "channel": "pop_up_stores",
                "type": "offline",
                "description": "快闪店",
                "priority": "中",
                "reason": "品牌体验、营销活动"
            })
        else:
            channels.append({
                "channel": "direct_to_consumer",
                "type": "online",
                "description": "品牌官网/小程序",
                "priority": "中",
                "reason": "建立品牌、数据积累"
            })
            
            channels.append({
                "channel": "wholesale",
                "type": "offline",
                "description": "批发渠道",
                "priority": "低",
                "reason": "快速扩张、风险共担"
            })
        
        return channels
    
    def _develop_channel_strategy(
        self,
        style: str,
        price_level: str,
        target_region: str,
        primary_channels: List[Dict[str, Any]],
        secondary_channels: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        return {
            "overall_strategy": "线上为主，线下为辅" if price_level == "mid_range" else "线上线下融合",
            "priority_ranking": [
                ch["channel"] for ch in primary_channels + secondary_channels
                if ch["priority"] in ["高", "中"]
            ],
            "integration_strategy": {
                "omnichannel": True,
                "description": "全渠道融合，线上线下同价同权",
                "features": ["线上下单线下取货", "会员积分通用", "库存共享"]
            },
            "phased_rollout": {
                "phase_1": ["线上核心渠道"],
                "phase_2": ["多渠道扩张"],
                "phase_3": ["线下体验店"]
            }
        }
    
    def _list_platforms(self, channels: List[Dict[str, Any]], target_region: str) -> Dict[str, List[str]]:
        platforms = {}
        
        region_data = self.market_data.get(target_region, self.market_data["CN"])
        
        for channel in channels:
            channel_name = channel["channel"]
            channel_type = channel["type"]
            
            if channel_type == "online":
                if channel_name == "marketplaces":
                    platforms[channel_name] = region_data.get("platforms", [])
                elif channel_name == "social_commerce":
                    social_platforms = self.distribution_channels["online"]["social_commerce"]["platforms_by_region"]
                    platforms[channel_name] = social_platforms.get(target_region, social_platforms["CN"])
                elif channel_name == "direct_to_consumer":
                    platforms[channel_name] = ["品牌官网", "微信小程序"]
        
        return platforms
    
    def _develop_launch_phase_strategy(self, style: str, target_region: str) -> Dict[str, Any]:
        return {
            "duration": "1-3个月",
            "focus": "核心渠道验证",
            "activities": [
                "选择1-2个核心线上渠道",
                "小批量测试市场反应",
                "收集用户反馈优化",
                "积累初始销量和评价"
            ],
            "success_metrics": [
                "转化率达到3-5%",
                "用户留存率达到20%",
                "复购率达到10%"
            ]
        }
    
    def _develop_expansion_phase_strategy(self, style: str, target_region: str) -> Dict[str, Any]:
        return {
            "duration": "3-12个月",
            "focus": "多渠道扩张",
            "activities": [
                "拓展更多线上渠道",
                "考虑线下体验店",
                "建立会员体系",
                "品牌建设投入"
            ],
            "expansion_criteria": [
                "核心渠道稳定运营",
                "验证产品市场匹配",
                "积累足够的用户数据"
            ]
        }
    
    async def _design_marketing_campaign(self, task: Dict[str, Any]) -> Dict[str, Any]:
        style = task.get("style", "极简主义")
        target_audience = task.get("target_audience", {})
        target_region = task.get("target_region", "CN")
        budget_level = task.get("budget_level", "medium")
        campaign_type = task.get("campaign_type", "launch_campaign")
        
        campaign_template = self.marketing_campaigns.get(
            campaign_type, 
            self.marketing_campaigns["launch_campaign"]
        )
        
        tailored_campaign = self._tailor_campaign_to_style(
            campaign_template, style, target_region, budget_level
        )
        
        influencer_strategy = self._design_influencer_strategy(
            style, target_region, budget_level
        )
        
        content_strategy = self._design_content_strategy(
            style, target_audience, target_region
        )
        
        advertising_strategy = self._design_advertising_strategy(
            style, target_region, budget_level
        )
        
        return {
            "campaign_name": campaign_template.get("name", "新品上市推广"),
            "campaign_type": campaign_type,
            "tailored_campaign": tailored_campaign,
            "influencer_strategy": influencer_strategy,
            "content_strategy": content_strategy,
            "advertising_strategy": advertising_strategy,
            "budget_allocation": campaign_template.get("budget_allocation", {}),
            "kpis": self._define_campaign_kpis(campaign_type),
            "timeline": campaign_template.get("phases", {})
        }
    
    def _tailor_campaign_to_style(
        self,
        campaign_template: Dict[str, Any],
        style: str,
        target_region: str,
        budget_level: str
    ) -> Dict[str, Any]:
        style_specific_adjustments = {
            "极简主义": {
                "tone": "简约、现代、高品质",
                "visual_style": "干净、构图简洁、低饱和度",
                "key_messages": ["设计感", "品质", "简约美学"]
            },
            "街头风": {
                "tone": "活力、个性、年轻",
                "visual_style": "大胆、色彩鲜艳、动感",
                "key_messages": ["独特", "限量", "潮流"]
            },
            "优雅风": {
                "tone": "精致、优雅、女性化",
                "visual_style": "柔和、光影细腻、高级感",
                "key_messages": ["品质", "设计细节", "场合适用性"]
            },
            "运动风": {
                "tone": "活力、健康、积极",
                "visual_style": "动感、充满能量、功能性",
                "key_messages": ["舒适", "功能", "性价比"]
            }
        }
        
        adjustments = style_specific_adjustments.get(style, style_specific_adjustments["极简主义"])
        
        return {
            **campaign_template,
            "style_adjustments": adjustments,
            "region_specific": self._tailor_to_region(target_region),
            "budget_adjusted": self._adjust_budget(budget_level)
        }
    
    def _tailor_to_region(self, target_region: str) -> Dict[str, Any]:
        region_adjustments = {
            "CN": {
                "platform_priority": ["抖音", "小红书", "天猫"],
                "content_format": ["短视频", "直播", "图文"],
                "key_dates": ["双11", "618", "双12", "新年"],
                "cultural_elements": ["国潮", "东方美学", "节日元素"]
            },
            "US": {
                "platform_priority": ["Instagram", "TikTok", "Amazon"],
                "content_format": ["短视频", "Reels", "直播"],
                "key_dates": ["Black Friday", "Cyber Monday", "Holiday Season"],
                "cultural_elements": ["美式休闲", "街头文化", "节日元素"]
            },
            "EU": {
                "platform_priority": ["Instagram", "TikTok", "Zalando"],
                "content_format": ["短视频", "Reels", "博主合作"],
                "key_dates": ["Black Friday", "Summer Sale", "Christmas"],
                "cultural_elements": ["简约美学", "可持续发展", "设计感"]
            }
        }
        
        return region_adjustments.get(target_region, region_adjustments["CN"])
    
    def _adjust_budget(self, budget_level: str) -> Dict[str, Any]:
        budget_multipliers = {
            "low": 0.5,
            "medium": 1.0,
            "high": 1.5,
            "premium": 2.0
        }
        
        multiplier = budget_multipliers.get(budget_level, 1.0)
        
        return {
            "budget_level": budget_level,
            "multiplier": multiplier,
            "recommended_allocation": {
                "content_creation": round(0.2 * multiplier, 2),
                "influencer": round(0.3 * multiplier, 2),
                "advertising": round(0.3 * multiplier, 2),
                "events": round(0.1 * multiplier, 2),
                "others": round(0.1 * multiplier, 2)
            }
        }
    
    def _design_influencer_strategy(
        self,
        style: str,
        target_region: str,
        budget_level: str
    ) -> Dict[str, Any]:
        influencer_data = self.marketing_campaigns["influencer_marketing"]
        
        tier_allocation = self._determine_influencer_tier_allocation(
            style, budget_level
        )
        
        platform_selection = influencer_data["platforms_by_region"].get(
            target_region, influencer_data["platforms_by_region"]["CN"]
        )
        
        style_specific_types = self._identify_style_specific_influencers(style)
        
        return {
            "tier_allocation": tier_allocation,
            "platform_selection": platform_selection,
            "style_specific_types": style_specific_types,
            "selection_criteria": self._influencer_selection_criteria(style),
            "outreach_strategy": self._influencer_outreach_strategy(budget_level)
        }
    
    def _determine_influencer_tier_allocation(
        self,
        style: str,
        budget_level: str
    ) -> Dict[str, Any]:
        base_allocation = {
            "mid_range": {
                "celebrity": 0.1,
                "mid_tier": 0.4,
                "micro": 0.3,
                "koc": 0.2
            },
            "premium": {
                "celebrity": 0.2,
                "mid_tier": 0.3,
                "micro": 0.25,
                "koc": 0.25
            }
        }
        
        if budget_level in ["high", "premium"]:
            return base_allocation.get("premium", base_allocation["mid_range"])
        else:
            return base_allocation.get("mid_range")
    
    def _identify_style_specific_influencers(self, style: str) -> List[str]:
        style_influencer_types = {
            "极简主义": ["时尚博主", "穿搭博主", "生活方式博主"],
            "街头风": ["潮牌博主", "穿搭博主", "街头文化博主"],
            "优雅风": ["职场博主", "穿搭博主", "品质生活博主"],
            "运动风": ["健身博主", "运动博主", "户外博主"]
        }
        
        return style_influencer_types.get(style, style_influencer_types["极简主义"])
    
    def _influencer_selection_criteria(self, style: str) -> List[str]:
        return [
            "品牌调性匹配度",
            "粉丝重合度",
            "内容质量",
            "互动率（优先于粉丝数）",
            "合作历史",
            "商业变现能力"
        ]
    
    def _influencer_outreach_strategy(self, budget_level: str) -> Dict[str, Any]:
        return {
            "approach": "分层合作策略",
            "celebrity": "品牌代言、深度合作",
            "mid_tier": "长期合作、系列内容",
            "micro": "产品置换+佣金",
            "koc": "产品置换+口碑传播"
        }
    
    def _design_content_strategy(
        self,
        style: str,
        target_audience: Dict[str, Any],
        target_region: str
    ) -> Dict[str, Any]:
        content_data = self.marketing_campaigns["content_marketing"]
        
        style_content_priority = self._determine_content_priority(style)
        
        platform_content_format = self._match_content_to_platform(target_region)
        
        return {
            "content_types": content_data["content_types"],
            "style_priority": style_content_priority,
            "platform_matching": platform_content_format,
            "content_calendar": self._suggest_content_calendar(style),
            "ugc_strategy": self._design_ugc_strategy(style)
        }
    
    def _determine_content_priority(self, style: str) -> Dict[str, Any]:
        priorities = {
            "极简主义": {
                "top_content": ["educational", "inspirational"],
                "focus": ["穿搭教学", "品质展示", "设计理念"]
            },
            "街头风": {
                "top_content": ["inspirational", "user_generated"],
                "focus": ["潮流穿搭", "街拍", "限量发售"]
            },
            "优雅风": {
                "top_content": ["inspirational", "behind_scenes"],
                "focus": ["场合穿搭", "品质生活", "品牌故事"]
            },
            "运动风": {
                "top_content": ["educational", "inspirational"],
                "focus": ["功能性展示", "运动穿搭", "健康生活"]
            }
        }
        
        return priorities.get(style, priorities["极简主义"])
    
    def _match_content_to_platform(self, target_region: str) -> Dict[str, Any]:
        if target_region == "CN":
            return {
                "抖音/视频号": ["短视频", "直播", "短剧情"],
                "小红书": ["图文笔记", "短视频", "测评"],
                "B站": ["长视频", "测评", "穿搭教学"],
                "微信公众号": ["深度文章", "品牌故事", "用户故事"]
            }
        else:
            return {
                "Instagram": ["图片", "Reels", "Stories"],
                "TikTok": ["短视频", "挑战"],
                "YouTube": ["长视频", "测评", "穿搭教学"],
                "Pinterest": ["图片", "穿搭灵感"]
            }
    
    def _suggest_content_calendar(self, style: str) -> Dict[str, Any]:
        return {
            "frequency": {
                "短视频平台": "每日更新",
                "图文平台": "每周2-3篇",
                "长视频": "每周1篇",
                "公众号": "每周1篇"
            },
            "themes_by_day": {
                "周一": "穿搭灵感",
                "周三": "品牌故事/设计理念",
                "周五": "用户穿搭/UGC",
                "周末": "限时活动/促销"
            }
        }
    
    def _design_ugc_strategy(self, style: str) -> Dict[str, Any]:
        return {
            "strategy": "激励用户创造真实内容",
            "tactics": [
                "买家秀征集活动",
                "品牌 hashtag 话题",
                "用户穿搭大赛",
                "会员晒单积分奖励",
                "精选UGC返现/优惠券"
            ],
            "content_guidelines": {
                "要求": "真实场景、真实穿着",
                "禁止": "过度美颜、非真实评价",
                "推荐": "生活场景、自然光线"
            }
        }
    
    def _design_advertising_strategy(
        self,
        style: str,
        target_region: str,
        budget_level: str
    ) -> Dict[str, Any]:
        return {
            "platform_allocation": self._allocate_ad_budget(style, target_region),
            "ad_formats": self._recommend_ad_formats(style),
            "targeting_strategy": self._design_targeting_strategy(style),
            "optimization_goals": ["转化", "品牌曝光", "加购"],
            "measurement_kpis": ["ROI", "CTR", "CPC", "转化率"]
        }
    
    def _allocate_ad_budget(self, style: str, target_region: str) -> Dict[str, float]:
        if target_region == "CN":
            return {
                "抖音": 0.35,
                "小红书": 0.25,
                "天猫/淘宝": 0.20,
                "微信": 0.15,
                "其他": 0.05
            }
        else:
            return {
                "Instagram/Facebook": 0.40,
                "Google": 0.25,
                "TikTok": 0.20,
                "Pinterest": 0.10,
                "其他": 0.05
            }
    
    def _recommend_ad_formats(self, style: str) -> List[str]:
        formats = ["信息流广告", "开屏广告", "搜索广告"]
        
        if style in ["街头风", "运动风"]:
            formats.append("挑战赛广告")
            formats.append("短视频广告")
        
        if style in ["优雅风", "极简主义"]:
            formats.append("品牌广告")
            formats.append("内容营销广告")
        
        return formats
    
    def _design_targeting_strategy(self, style: str) -> Dict[str, Any]:
        return {
            "demographic": self._demographic_targeting(style),
            "behavioral": self._behavioral_targeting(style),
            "interest_based": self._interest_targeting(style),
            "lookalike": self._lookalike_strategy()
        }
    
    def _demographic_targeting(self, style: str) -> Dict[str, Any]:
        demographics = {
            "极简主义": {"age": "25-45", "gender": "男女皆宜"},
            "街头风": {"age": "18-35", "gender": "男女皆宜"},
            "优雅风": {"age": "25-50", "gender": "女性为主"},
            "运动风": {"age": "18-45", "gender": "男女皆宜"}
        }
        
        return demographics.get(style, demographics["极简主义"])
    
    def _behavioral_targeting(self, style: str) -> List[str]:
        behaviors = {
            "极简主义": ["品质消费", "设计爱好者", "品牌忠诚"],
            "街头风": ["潮流敏感", "社交活跃", "限量版追逐"],
            "优雅风": ["品质生活", "社交活动", "品牌意识"],
            "运动风": ["运动爱好者", "健康生活", "功能优先"]
        }
        
        return behaviors.get(style, behaviors["极简主义"])
    
    def _interest_targeting(self, style: str) -> List[str]:
        interests = {
            "极简主义": ["设计", "建筑", "艺术", "品质生活", "北欧风格"],
            "街头风": ["潮流", "音乐", "艺术", "滑板", "球鞋"],
            "优雅风": ["时尚", "品质生活", "职场", "文化艺术"],
            "运动风": ["健身", "跑步", "瑜伽", "户外运动", "健康生活"]
        }
        
        return interests.get(style, interests["极简主义"])
    
    def _lookalike_strategy(self) -> Dict[str, Any]:
        return {
            "seed_audience": ["购买用户", "高价值用户", "加购用户"],
            "lookalike_size": "1-10%",
            "optimization": "根据种子用户特征扩展"
        }
    
    async def _perform_competitive_analysis(self, task: Dict[str, Any]) -> Dict[str, Any]:
        style = task.get("style", "极简主义")
        price_level = task.get("price_level", "mid_range")
        target_region = task.get("target_region", "CN")
        
        direct_competitors = self._identify_direct_competitors(style, price_level, target_region)
        
        indirect_competitors = self._identify_indirect_competitors(style, price_level, target_region)
        
        competitive_advantages = self._identify_competitive_advantages(style, price_level)
        
        return {
            "direct_competitors": direct_competitors,
            "indirect_competitors": indirect_competitors,
            "competitive_advantages": competitive_advantages,
            "competitive_weaknesses": self._identify_competitive_weaknesses(price_level),
            "market_positioning": self._suggest_market_positioning(style, price_level)
        }
    
    def _identify_direct_competitors(
        self,
        style: str,
        price_level: str,
        target_region: str
    ) -> List[Dict[str, Any]]:
        competitor_data = {
            "极简主义": {
                "mid_range": [
                    {"name": "COS", "strengths": ["设计感", "品牌认知", "品质"], "weaknesses": ["价格偏高", "更新慢"]},
                    {"name": "Arket", "strengths": ["可持续", "品质", "北欧设计"], "weaknesses": ["知名度较低"]},
                    {"name": "Everlane", "strengths": ["透明定价", "可持续", "品质"], "weaknesses": ["进入中国晚"]}
                ],
                "premium": [
                    {"name": "The Row", "strengths": ["高端极简", "品质", "设计"], "weaknesses": ["价格极高"]},
                    {"name": "Jil Sander", "strengths": ["极简鼻祖", "品牌", "设计"], "weaknesses": ["价格高"]}
                ]
            },
            "街头风": {
                "mid_range": [
                    {"name": "Stüssy", "strengths": ["街头鼻祖", "品牌", "设计"], "weaknesses": ["仿冒多"]},
                    {"name": "Palace", "strengths": ["英国街头", "设计", "稀缺性"], "weaknesses": ["难买"]}
                ]
            },
            "优雅风": {
                "mid_range": [
                    {"name": "Mango", "strengths": ["设计感", "性价比", "更新快"], "weaknesses": ["品质一般"]},
                    {"name": "&OtherStories", "strengths": ["设计感", "北欧风格"], "weaknesses": ["知名度较低"]}
                ],
                "premium": [
                    {"name": "Chanel", "strengths": ["品牌", "设计", "品质"], "weaknesses": ["价格极高"]},
                    {"name": "Dior", "strengths": ["品牌", "设计", "工艺"], "weaknesses": ["价格高"]}
                ]
            }
        }
        
        style_competitors = competitor_data.get(style, competitor_data["极简主义"])
        return style_competitors.get(price_level, style_competitors.get("mid_range", []))
    
    def _identify_indirect_competitors(
        self,
        style: str,
        price_level: str,
        target_region: str
    ) -> List[Dict[str, Any]]:
        indirect_competitors = []
        
        if price_level == "mid_range":
            indirect_competitors.append({
                "type": "快时尚品牌",
                "examples": ["Zara", "H&M", "优衣库"],
                "competition": ["价格竞争", "更新速度", "款式多样"]
            })
        
        if target_region == "CN":
            indirect_competitors.append({
                "type": "本土设计师品牌",
                "examples": ["众多独立设计师"],
                "competition": ["设计独特", "价格灵活", "文化共鸣"]
            })
        
        indirect_competitors.append({
            "type": "线上原生品牌",
            "examples": ["淘品牌", "DTC品牌"],
            "competition": ["价格优势", "数据驱动", "快速反应"]
        })
        
        return indirect_competitors
    
    def _identify_competitive_advantages(
        self,
        style: str,
        price_level: str
    ) -> List[Dict[str, Any]]:
        advantages = [
            {
                "advantage": "AI驱动设计",
                "description": "更快的设计迭代，更精准的市场匹配",
                "impact": "降低成本，提高效率"
            },
            {
                "advantage": "小单快反模式",
                "description": "更低的库存风险，更灵活的市场测试",
                "impact": "降低风险，提高资金效率"
            },
            {
                "advantage": "个性化设计",
                "description": "根据用户需求定制设计",
                "impact": "提高用户满意度，差异化竞争"
            },
            {
                "advantage": "全流程数字化",
                "description": "从设计到生产全链路数字化",
                "impact": "提高效率，降低成本"
            }
        ]
        
        if price_level == "mid_range":
            advantages.append({
                "advantage": "性价比优势",
                "description": "设计感媲美高端品牌，价格更亲民",
                "impact": "吸引更大消费群体"
            })
        
        return advantages
    
    def _identify_competitive_weaknesses(self, price_level: str) -> List[Dict[str, Any]]:
        weaknesses = [
            {
                "weakness": "品牌认知度低",
                "description": "新品牌缺乏市场认知",
                "mitigation": "品牌建设投入，KOL合作"
            },
            {
                "weakness": "渠道资源有限",
                "description": "缺乏成熟的销售渠道",
                "mitigation": "多渠道布局，线上优先"
            },
            {
                "weakness": "供应链经验",
                "description": "小单快反需要供应链配合",
                "mitigation": "寻找专业小单供应商"
            }
        ]
        
        return weaknesses
    
    def _suggest_market_positioning(
        self,
        style: str,
        price_level: str
    ) -> Dict[str, Any]:
        positioning = {
            "value_proposition": "AI驱动的个性化服装设计，小单快反模式",
            "target_customer": self._define_target_customer(style, price_level),
            "differentiators": [
                "个性化设计能力",
                "更低的设计成本",
                "更快的市场反应",
                "更低的库存风险"
            ],
            "positioning_statement": self._create_positioning_statement(style, price_level)
        }
        
        return positioning
    
    def _define_target_customer(self, style: str, price_level: str) -> Dict[str, Any]:
        target_customer_map = {
            "极简主义": {
                "mid_range": {
                    "age": "25-40岁",
                    "lifestyle": "都市白领、品质追求者、设计爱好者",
                    "values": ["简约美学", "品质感", "功能性"],
                    "shopping_behavior": "线上线下结合，注重品牌和设计"
                },
                "premium": {
                    "age": "30-50岁",
                    "lifestyle": "高端消费者、艺术爱好者、行业精英",
                    "values": ["设计感", "品质", "品牌故事"],
                    "shopping_behavior": "注重体验，愿意为设计溢价"
                }
            },
            "街头风": {
                "mid_range": {
                    "age": "18-30岁",
                    "lifestyle": "年轻群体、潮流爱好者、社交活跃者",
                    "values": ["独特性", "限量感", "社交属性"],
                    "shopping_behavior": "线上为主，受KOL影响大"
                }
            },
            "优雅风": {
                "mid_range": {
                    "age": "25-45岁",
                    "lifestyle": "职场女性、品质生活追求者",
                    "values": ["优雅气质", "品质", "场合适用性"],
                    "shopping_behavior": "线下体验线上购买"
                },
                "premium": {
                    "age": "30-55岁",
                    "lifestyle": "高端职场女性、社交名流",
                    "values": ["品质感", "设计细节", "品牌"],
                    "shopping_behavior": "注重品牌和体验"
                }
            }
        }
        
        style_customers = target_customer_map.get(style, target_customer_map["极简主义"])
        return style_customers.get(price_level, style_customers.get("mid_range", {}))
    
    def _create_positioning_statement(self, style: str, price_level: str) -> str:
        statements = {
            "极简主义": {
                "mid_range": "为追求简约美学的都市人群，提供设计感与品质兼具的高性价比服装",
                "premium": "为品味独特的高端消费者，提供极简美学与卓越品质的设计师服装"
            },
            "街头风": {
                "mid_range": "为热爱潮流文化的年轻群体，提供独特设计与个性表达的街头时尚",
                "premium": "为追求限量稀缺的潮流玩家，提供独家设计与文化共鸣的高端街头品牌"
            },
            "优雅风": {
                "mid_range": "为注重场合形象的职场女性，提供优雅气质与品质兼具的女性时装",
                "premium": "为追求精致生活的高端女性，提供卓越品质与设计细节的优雅时装"
            },
            "运动风": {
                "mid_range": "为热爱运动生活的活力人群，提供功能性与时尚感兼具的运动休闲装"
            }
        }
        
        style_statements = statements.get(style, statements["极简主义"])
        return style_statements.get(price_level, style_statements.get("mid_range", ""))
    
    async def _conduct_swot_analysis(self, task: Dict[str, Any]) -> Dict[str, Any]:
        creative_concept = task.get("creative_concept", {})
        supply_chain_estimate = task.get("supply_chain_estimate", {})
        competitive_analysis = task.get("competitive_analysis", {})
        target_region = task.get("target_region", "CN")
        
        style = creative_concept.get("style", "极简主义")
        
        swot = {
            "strengths": [
                {
                    "strength": "AI驱动设计能力",
                    "description": "快速生成多种设计方案，降低设计成本",
                    "strategic_importance": "高"
                },
                {
                    "strength": "小单快反模式",
                    "description": "更低的库存风险，更灵活的市场测试",
                    "strategic_importance": "高"
                },
                {
                    "strength": "个性化定制能力",
                    "description": "根据用户需求快速调整设计",
                    "strategic_importance": "中"
                },
                {
                    "strength": "数据驱动决策",
                    "description": "全流程数字化，更好的数据分析",
                    "strategic_importance": "高"
                }
            ],
            "weaknesses": [
                {
                    "weakness": "品牌认知度低",
                    "description": "新品牌缺乏市场认知和用户信任",
                    "mitigation": "品牌建设投入，KOL合作，内容营销"
                },
                {
                    "weakness": "渠道资源有限",
                    "description": "缺乏成熟的销售渠道和流量入口",
                    "mitigation": "多渠道布局，线上优先，平台合作"
                },
                {
                    "weakness": "供应链经验",
                    "description": "小单快反需要特殊的供应链配合",
                    "mitigation": "寻找专业小单供应商，建立长期合作"
                },
                {
                    "weakness": "设计原创性",
                    "description": "AI生成设计可能存在版权风险",
                    "mitigation": "人工审核，修改优化，确保原创性"
                }
            ],
            "opportunities": [
                {
                    "opportunity": "消费升级趋势",
                    "description": "消费者越来越注重品质和设计，愿意为设计买单",
                    "timeframe": "长期"
                },
                {
                    "opportunity": "小单快反需求",
                    "description": "品牌需要更灵活的供应链，降低库存风险",
                    "timeframe": "中期"
                },
                {
                    "opportunity": "个性化定制趋势",
                    "description": "消费者越来越追求个性化和独特性",
                    "timeframe": "长期"
                },
                {
                    "opportunity": "DTC品牌崛起",
                    "description": "直接触达消费者的模式越来越成熟",
                    "timeframe": "中期"
                },
                {
                    "opportunity": "AI技术应用",
                    "description": "AI在设计领域的应用越来越广泛",
                    "timeframe": "短期"
                }
            ],
            "threats": [
                {
                    "threat": "竞争激烈",
                    "description": "服装市场竞争激烈，快时尚品牌和设计师品牌众多",
                    "likelihood": "高",
                    "impact": "中"
                },
                {
                    "threat": "消费者偏好变化",
                    "description": "时尚潮流变化快，需要快速反应",
                    "likelihood": "高",
                    "impact": "中"
                },
                {
                    "threat": "供应链风险",
                    "description": "原材料价格波动、供应商不稳定",
                    "likelihood": "中",
                    "impact": "中"
                },
                {
                    "threat": "经济不确定性",
                    "description": "宏观经济影响消费者购买力",
                    "likelihood": "中",
                    "impact": "高"
                },
                {
                    "threat": "知识产权风险",
                    "description": "AI生成设计可能涉及版权问题",
                    "likelihood": "低",
                    "impact": "高"
                }
            ]
        }
        
        style_specific = self._style_specific_swot(style)
        if style_specific:
            swot["strengths"].extend(style_specific.get("strengths", []))
            swot["weaknesses"].extend(style_specific.get("weaknesses", []))
            swot["opportunities"].extend(style_specific.get("opportunities", []))
            swot["threats"].extend(style_specific.get("threats", []))
        
        swot["strategic_recommendations"] = self._generate_swot_recommendations(swot)
        
        return swot
    
    def _style_specific_swot(self, style: str) -> Dict[str, Any]:
        style_specific = {
            "极简主义": {
                "strengths": [
                    {
                        "strength": "经典美学",
                        "description": "极简风格不易过时，生命周期长",
                        "strategic_importance": "高"
                    }
                ],
                "weaknesses": [
                    {
                        "weakness": "差异化困难",
                        "description": "极简设计容易被模仿",
                        "mitigation": "注重面料品质和细节处理"
                    }
                ],
                "opportunities": [
                    {
                        "opportunity": "简约生活趋势",
                        "description": "越来越多人追求简约生活方式",
                        "timeframe": "长期"
                    }
                ],
                "threats": []
            },
            "街头风": {
                "strengths": [
                    {
                        "strength": "文化共鸣",
                        "description": "年轻群体有强烈的文化认同感",
                        "strategic_importance": "高"
                    }
                ],
                "weaknesses": [
                    {
                        "weakness": "潮流变化快",
                        "description": "街头潮流变化迅速，需要快速反应",
                        "mitigation": "小单快反，快速迭代"
                    }
                ],
                "opportunities": [
                    {
                        "opportunity": "国潮崛起",
                        "description": "中国本土潮流文化正在崛起",
                        "timeframe": "中期"
                    }
                ],
                "threats": [
                    {
                        "threat": "仿冒问题",
                        "description": "街头品牌容易被仿冒",
                        "likelihood": "高",
                        "impact": "中"
                    }
                ]
            }
        }
        
        return style_specific.get(style, {})
    
    def _generate_swot_recommendations(self, swot: Dict[str, Any]) -> List[Dict[str, Any]]:
        recommendations = []
        
        strengths = [s["strength"] for s in swot.get("strengths", [])]
        weaknesses = [w["weakness"] for w in swot.get("weaknesses", [])]
        opportunities = [o["opportunity"] for o in swot.get("opportunities", [])]
        threats = [t["threat"] for t in swot.get("threats", [])]
        
        if "AI驱动设计能力" in strengths and "个性化定制趋势" in opportunities:
            recommendations.append({
                "strategy": "SO策略 - 优势利用机会",
                "recommendation": "利用AI设计能力，大力发展个性化定制服务，满足个性化定制趋势"
            })
        
        if "小单快反模式" in strengths and "消费升级趋势" in opportunities:
            recommendations.append({
                "strategy": "SO策略 - 优势利用机会",
                "recommendation": "利用小单快反模式，快速响应消费升级带来的多样化需求"
            })
        
        if "品牌认知度低" in weaknesses and "DTC品牌崛起" in opportunities:
            recommendations.append({
                "strategy": "WO策略 - 弥补劣势抓住机会",
                "recommendation": "抓住DTC品牌崛起的机会，直接触达消费者，建立品牌认知"
            })
        
        if "供应链经验" in weaknesses and "小单快反需求" in opportunities:
            recommendations.append({
                "strategy": "WO策略 - 弥补劣势抓住机会",
                "recommendation": "寻找专业小单供应商，建立长期合作，将供应链劣势转化为优势"
            })
        
        if "AI驱动设计能力" in strengths and "竞争激烈" in threats:
            recommendations.append({
                "strategy": "ST策略 - 利用优势应对威胁",
                "recommendation": "利用AI设计的效率优势，快速推出多款设计，应对激烈竞争"
            })
        
        if "品牌认知度低" in weaknesses and "竞争激烈" in threats:
            recommendations.append({
                "strategy": "WT策略 - 弥补劣势应对威胁",
                "recommendation": "加大品牌建设投入，通过KOL合作和内容营销建立品牌认知"
            })
        
        return recommendations
    
    def _generate_executive_summary(
        self,
        style: str,
        target_audience: Dict[str, Any],
        target_region: str,
        pricing_strategy: Dict[str, Any]
    ) -> str:
        price_level = pricing_strategy.get("price_level", "mid_range")
        suggested_price = pricing_strategy.get("suggested_retail_price", 0)
        
        price_level_desc = {
            "low_end": "平价",
            "mid_range": "中端",
            "premium": "中高端",
            "luxury": "高端"
        }
        
        return f"""
本营销方案针对{style}风格的服装产品，目标市场为{target_region}地区。

目标客户：
- 年龄段：{target_audience.get('age_range', '25-40岁')}
- 消费特征：{target_audience.get('characteristics', '注重品质和设计')}
- 价格敏感度：{target_audience.get('price_sensitivity', '中等')}

定价策略：
- 价格定位：{price_level_desc.get(price_level, '中端')}
- 建议零售价：约{suggested_price}元
- 定价方式：{pricing_strategy.get('recommended_strategy', {}).get('strategy', '成本加成')}

销售渠道：
- 主要渠道：线上电商平台、社交电商
- 辅助渠道：品牌官网、线下体验店

推广策略：
- KOL/KOC营销：腰部和尾部博主为主
- 内容营销：穿搭教学、品牌故事
- 广告投放：信息流广告、搜索广告

核心建议：
1. 利用AI设计优势，快速迭代产品
2. 采用小单快反模式，降低库存风险
3. 聚焦线上渠道，优先验证产品市场匹配
4. 逐步建立品牌认知和用户忠诚度
        """.strip()
    
    def _generate_budget_estimate(self, budget_level: str, target_region: str) -> Dict[str, Any]:
        base_budgets = {
            "low": {
                "launch": 50000,
                "monthly": 20000
            },
            "medium": {
                "launch": 150000,
                "monthly": 50000
            },
            "high": {
                "launch": 300000,
                "monthly": 100000
            },
            "premium": {
                "launch": 500000,
                "monthly": 200000
            }
        }
        
        budget = base_budgets.get(budget_level, base_budgets["medium"])
        
        allocation = {
            "content_creation": 0.2,
            "influencer_marketing": 0.3,
            "advertising": 0.3,
            "events": 0.1,
            "others": 0.1
        }
        
        return {
            "budget_level": budget_level,
            "launch_budget": budget["launch"],
            "monthly_budget": budget["monthly"],
            "currency": "CNY",
            "allocation": {
                k: f"{v*100:.0f}% ({budget['launch']*v:.0f}元)"
                for k, v in allocation.items()
            }
        }
    
    def _generate_timeline(self) -> Dict[str, Any]:
        return {
            "phase_1": {
                "name": "市场验证期",
                "duration": "1-3个月",
                "activities": [
                    "选择1-2个核心线上渠道",
                    "小批量测试市场反应",
                    "收集用户反馈优化",
                    "积累初始销量和评价"
                ],
                "success_metrics": [
                    "转化率达到3-5%",
                    "用户留存率达到20%",
                    "复购率达到10%"
                ]
            },
            "phase_2": {
                "name": "渠道扩张期",
                "duration": "3-6个月",
                "activities": [
                    "拓展更多线上渠道",
                    "加大营销投入",
                    "建立会员体系",
                    "考虑线下快闪店"
                ],
                "success_metrics": [
                    "月销售额达到目标",
                    "渠道数量增加",
                    "品牌提及度提升"
                ]
            },
            "phase_3": {
                "name": "品牌建设期",
                "duration": "6-12个月",
                "activities": [
                    "品牌形象升级",
                    "线下体验店布局",
                    "品牌联名活动",
                    "用户社区运营"
                ],
                "success_metrics": [
                    "品牌认知度提升",
                    "用户忠诚度提升",
                    "复购率提升"
                ]
            }
        }
    
    def _define_kpis(self) -> Dict[str, Any]:
        return {
            "sales_metrics": [
                {"name": "月销售额", "target": "根据预算设定"},
                {"name": "转化率", "target": "3-5%"},
                {"name": "客单价", "target": "根据定价设定"},
                {"name": "复购率", "target": "15-25%"},
                {"name": "用户留存率", "target": "30天留存20%"}
            ],
            "marketing_metrics": [
                {"name": "品牌曝光量", "target": "根据预算设定"},
                {"name": "点击率(CTR)", "target": "1-3%"},
                {"name": "获客成本(CAC)", "target": "客单价的10-20%"},
                {"name": "ROI", "target": ">3:1"}
            ],
            "brand_metrics": [
                {"name": "品牌提及度", "target": "持续提升"},
                {"name": "用户满意度", "target": ">4.5/5"},
                {"name": "NPS评分", "target": ">50"}
            ],
            "operational_metrics": [
                {"name": "库存周转率", "target": "根据小单快反模式优化"},
                {"name": "订单处理时间", "target": "<48小时"},
                {"name": "退货率", "target": "<10%"}
            ]
        }
    
    def _define_campaign_kpis(self, campaign_type: str) -> Dict[str, Any]:
        campaign_kpis = {
            "launch_campaign": {
                "awareness": [
                    {"name": "曝光量", "target": "根据预算设定"},
                    {"name": "到达率", "target": ">10%"},
                    {"name": "品牌搜索量提升", "target": ">50%"}
                ],
                "engagement": [
                    {"name": "互动率", "target": ">3%"},
                    {"name": "内容分享率", "target": ">1%"},
                    {"name": "KOL内容互动量", "target": "根据量级设定"}
                ],
                "conversion": [
                    {"name": "点击率(CTR)", "target": ">1.5%"},
                    {"name": "页面停留时间", "target": ">30秒"},
                    {"name": "加购率", "target": ">5%"},
                    {"name": "转化率", "target": ">2%"}
                ],
                "retention": [
                    {"name": "注册转化率", "target": ">10%"},
                    {"name": "会员注册量", "target": "根据目标设定"}
                ]
            },
            "seasonal_campaign": {
                "sales": [
                    {"name": "销售额增长", "target": ">30% vs 平时"},
                    {"name": "客单价提升", "target": ">10%"},
                    {"name": "转化率提升", "target": ">20%"}
                ],
                "inventory": [
                    {"name": "清仓率", "target": "根据库存目标"},
                    {"name": "售罄率", "target": ">80%"}
                ]
            }
        }
        
        return campaign_kpis.get(campaign_type, campaign_kpis["launch_campaign"])
    
    def _generate_marketing_risks(self) -> List[Dict[str, Any]]:
        return [
            {
                "risk": "市场反应不及预期",
                "description": "产品设计或定价不符合市场需求",
                "likelihood": "中",
                "impact": "高",
                "mitigation": "小单快反测试，快速迭代，收集用户反馈"
            },
            {
                "risk": "营销投入ROI不足",
                "description": "广告投放或KOL合作效果不佳",
                "likelihood": "中",
                "impact": "中",
                "mitigation": "小预算测试，数据驱动优化，选择合适的KOL"
            },
            {
                "risk": "竞争加剧",
                "description": "竞品加大营销投入或推出类似产品",
                "likelihood": "高",
                "impact": "中",
                "mitigation": "差异化定位，快速迭代，建立品牌壁垒"
            },
            {
                "risk": "负面舆情风险",
                "description": "KOL合作或产品质量问题引发负面评价",
                "likelihood": "低",
                "impact": "高",
                "mitigation": "严格KOL筛选，品质控制，危机公关预案"
            },
            {
                "risk": "平台政策变化",
                "description": "电商平台或社交媒体政策调整",
                "likelihood": "中",
                "impact": "中",
                "mitigation": "多渠道布局，降低单一渠道依赖"
            }
        ]
    
    async def collaborate(self, other_agents: List[str], task: Dict[str, Any]) -> Dict[str, Any]:
        collaboration_result = {
            "collaborating_with": other_agents,
            "task": task,
            "messages_exchanged": [],
            "decisions_made": []
        }
        
        if "creative_agent" in other_agents:
            collaboration_result["messages_exchanged"].append({
                "from": "marketing_agent",
                "to": "creative_agent",
                "content": "分享市场趋势、竞品分析、消费者偏好数据，指导创意方向"
            })
            collaboration_result["decisions_made"].append({
                "decision": "市场数据驱动设计",
                "details": "根据营销分析调整创意方向，确保产品市场匹配"
            })
        
        if "pattern_agent" in other_agents:
            collaboration_result["messages_exchanged"].append({
                "from": "marketing_agent",
                "to": "pattern_agent",
                "content": "获取成本和生产周期数据，支持定价策略制定"
            })
            collaboration_result["decisions_made"].append({
                "decision": "成本数据驱动定价",
                "details": "根据供应链成本制定合理的定价策略"
            })
        
        return collaboration_result
    
    async def _handle_request(self, message: AgentMessage):
        content = message.content
        action = content.get("action")
        
        task = {
            "action": action,
            **content
        }
        
        result = await self.execute_task(task)
        
        if message.conversation_id and self.message_bus:
            await self.send_message(
                self.message_bus,
                message.sender,
                MessageType.RESPONSE,
                result,
                message.conversation_id
            )
    
    async def _handle_response(self, message: AgentMessage):
        pass
    
    async def _handle_notification(self, message: AgentMessage):
        pass
    
    async def _handle_query(self, message: AgentMessage):
        content = message.content
        query_type = content.get("query_type")
        
        response = {}
        
        if query_type == "market_data":
            region = content.get("region", "CN")
            response = self.market_data.get(region, self.market_data["CN"])
        elif query_type == "pricing_strategies":
            response = self.pricing_strategies
        elif query_type == "distribution_channels":
            response = self.distribution_channels
        elif query_type == "marketing_campaigns":
            response = self.marketing_campaigns
        
        if message.conversation_id and self.message_bus:
            await self.send_message(
                self.message_bus,
                message.sender,
                MessageType.RESPONSE,
                response,
                message.conversation_id
            )
    
    async def _handle_proposal(self, message: AgentMessage):
        pass
    
    async def _handle_decision(self, message: AgentMessage):
        pass
    
    async def _handle_unknown_message(self, message: AgentMessage):
        pass