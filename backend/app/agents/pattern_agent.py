from typing import Dict, Any, List, Optional
from datetime import datetime
import asyncio
import json
import uuid

from backend.app.agents.base import (
    BaseAgent, MessageType, AgentMessage, AgentState
)
from backend.app.config import settings

GARMENT_TYPES = {
    "连衣裙": {
        "typical_styles": ["A字裙", "直筒裙", "伞裙", "包臀裙", "衬衫裙"],
        "silhouette": "修身或宽松",
        "length_options": ["迷你", "及膝", "中长", "及踝"]
    },
    "衬衫": {
        "typical_styles": ["经典款", "oversize", "立领", "翻领", "蝴蝶结领"],
        "silhouette": "合身或宽松",
        "sleeve_options": ["无袖", "短袖", "七分袖", "长袖"]
    },
    "西装外套": {
        "typical_styles": ["经典西装", "oversize", "短款", "长款", "双排扣"],
        "silhouette": "合身或宽松",
        "shoulder_options": ["垫肩", "自然肩", "落肩"]
    },
    "牛仔裤": {
        "typical_styles": ["直筒裤", "紧身裤", "阔腿裤", "喇叭裤", "老爹裤"],
        "silhouette": "根据款式变化",
        "rise_options": ["低腰", "中腰", "高腰"]
    },
    "T恤": {
        "typical_styles": ["圆领", "V领", "翻领", "oversize", "紧身"],
        "silhouette": "合身或宽松",
        "sleeve_options": ["无袖", "短袖", "七分袖", "长袖"]
    },
    "毛衣": {
        "typical_styles": ["套头衫", "开衫", "高领", "圆领", "oversize"],
        "silhouette": "合身或宽松",
        "knit_options": ["平针", "罗纹", "绞花", "镂空"]
    },
    "大衣": {
        "typical_styles": ["风衣", "毛呢大衣", "派克大衣", "廓形大衣", "H型大衣"],
        "silhouette": "宽松或合身",
        "length_options": ["短款", "中长款", "及膝", "及踝"]
    },
    "半身裙": {
        "typical_styles": ["A字裙", "包臀裙", "百褶裙", "伞裙", "铅笔裙"],
        "silhouette": "根据款式变化",
        "length_options": ["迷你", "及膝", "中长", "及踝"]
    }
}

STANDARD_SIZE_CHART = {
    "XS": {
        "bust": "80-84cm",
        "waist": "60-64cm",
        "hip": "84-88cm",
        "shoulder": "34-35cm",
        "sleeve": "52-53cm",
        "back_length": "58-59cm"
    },
    "S": {
        "bust": "84-88cm",
        "waist": "64-68cm",
        "hip": "88-92cm",
        "shoulder": "35-36cm",
        "sleeve": "53-54cm",
        "back_length": "59-60cm"
    },
    "M": {
        "bust": "88-92cm",
        "waist": "68-72cm",
        "hip": "92-96cm",
        "shoulder": "36-37cm",
        "sleeve": "54-55cm",
        "back_length": "60-61cm"
    },
    "L": {
        "bust": "92-96cm",
        "waist": "72-76cm",
        "hip": "96-100cm",
        "shoulder": "37-38cm",
        "sleeve": "55-56cm",
        "back_length": "61-62cm"
    },
    "XL": {
        "bust": "96-100cm",
        "waist": "76-80cm",
        "hip": "100-104cm",
        "shoulder": "38-39cm",
        "sleeve": "56-57cm",
        "back_length": "62-63cm"
    },
    "XXL": {
        "bust": "100-104cm",
        "waist": "80-84cm",
        "hip": "104-108cm",
        "shoulder": "39-40cm",
        "sleeve": "57-58cm",
        "back_length": "63-64cm"
    }
}

FABRIC_DATABASE = {
    "纯棉": {
        "category": "天然纤维",
        "properties": ["透气", "吸汗", "舒适", "易染色", "易皱"],
        "suitable_for": ["衬衫", "T恤", "连衣裙", "裤子"],
        "cost_per_meter": {
            "low": 20,
            "medium": 50,
            "high": 100
        },
        "weight_options": ["轻量", "中量", "重量"],
        "weave_types": ["平纹", "斜纹", "缎纹", "提花"]
    },
    "亚麻": {
        "category": "天然纤维",
        "properties": ["透气", "吸汗", "凉爽", "有肌理", "易皱"],
        "suitable_for": ["衬衫", "连衣裙", "裤子", "西装"],
        "cost_per_meter": {
            "low": 40,
            "medium": 80,
            "high": 150
        },
        "weight_options": ["轻量", "中量"],
        "weave_types": ["平纹", "斜纹"]
    },
    "丝绸": {
        "category": "天然纤维",
        "properties": ["光泽好", "垂坠感强", "透气", "舒适", "高级感"],
        "suitable_for": ["连衣裙", "衬衫", "礼服", "丝巾"],
        "cost_per_meter": {
            "low": 80,
            "medium": 200,
            "high": 500
        },
        "weight_options": ["轻量", "中量"],
        "weave_types": ["缎纹", "平纹", "提花", "乔其"]
    },
    "羊毛": {
        "category": "天然纤维",
        "properties": ["保暖", "弹性好", "透气", "有光泽", "抗皱"],
        "suitable_for": ["西装", "大衣", "毛衣", "裤子"],
        "cost_per_meter": {
            "low": 100,
            "medium": 300,
            "high": 600
        },
        "weight_options": ["中量", "重量"],
        "weave_types": ["平纹", "斜纹", "法兰绒", "花呢"]
    },
    "牛仔布": {
        "category": "棉质斜纹",
        "properties": ["耐磨", "挺括", "有垂感", "经典", "百搭"],
        "suitable_for": ["牛仔裤", "夹克", "衬衫", "裙子"],
        "cost_per_meter": {
            "low": 30,
            "medium": 60,
            "high": 120
        },
        "weight_options": ["轻量", "中量", "重量"],
        "weave_types": ["斜纹"]
    },
    "针织": {
        "category": "针织面料",
        "properties": ["弹性好", "舒适", "透气", "柔软", "易穿脱"],
        "suitable_for": ["T恤", "毛衣", "连衣裙", "运动服"],
        "cost_per_meter": {
            "low": 25,
            "medium": 50,
            "high": 100
        },
        "weight_options": ["轻量", "中量", "重量"],
        "weave_types": ["平针", "罗纹", "绞花", "提花"]
    },
    "雪纺": {
        "category": "合成或混纺",
        "properties": ["轻盈", "飘逸", "透明感", "垂坠感", "浪漫"],
        "suitable_for": ["连衣裙", "上衣", "礼服", "丝巾"],
        "cost_per_meter": {
            "low": 20,
            "medium": 40,
            "high": 80
        },
        "weight_options": ["轻量"],
        "weave_types": ["平纹"]
    },
    "蕾丝": {
        "category": "装饰性面料",
        "properties": ["精致", "女性化", "透明", "有图案", "浪漫"],
        "suitable_for": ["连衣裙", "上衣", "礼服", "内衣"],
        "cost_per_meter": {
            "low": 30,
            "medium": 60,
            "high": 150
        },
        "weight_options": ["轻量"],
        "weave_types": ["经编", "花边"]
    },
    "聚酯纤维": {
        "category": "合成纤维",
        "properties": ["耐用", "不易皱", "易打理", "价格实惠", "弹性好"],
        "suitable_for": ["运动服", "外套", "衬衫", "裙子"],
        "cost_per_meter": {
            "low": 15,
            "medium": 30,
            "high": 60
        },
        "weight_options": ["轻量", "中量"],
        "weave_types": ["平纹", "斜纹", "缎纹"]
    },
    "尼龙": {
        "category": "合成纤维",
        "properties": ["耐磨", "弹性好", "轻量", "快干", "耐用"],
        "suitable_for": ["运动服", "外套", "裤子", "内衣"],
        "cost_per_meter": {
            "low": 20,
            "medium": 40,
            "high": 80
        },
        "weight_options": ["轻量", "中量"],
        "weave_types": ["平纹", "斜纹"]
    }
}

STYLE_TO_FABRIC_MAPPING = {
    "极简主义": ["纯棉", "亚麻", "丝绸", "羊毛"],
    "街头风": ["牛仔布", "针织", "聚酯纤维", "尼龙"],
    "优雅风": ["丝绸", "雪纺", "蕾丝", "羊毛"],
    "运动风": ["针织", "聚酯纤维", "尼龙"],
    "复古风": ["纯棉", "羊毛", "亚麻", "丝绸"],
    "职业风": ["羊毛", "纯棉", "亚麻", "聚酯纤维"],
    "休闲风": ["纯棉", "亚麻", "针织", "牛仔布"]
}

SUPPLY_CHAIN_ESTIMATES = {
    "fabric_cost_factors": {
        "quantity_discount": {
            "1-50": 1.0,
            "51-200": 0.85,
            "201-500": 0.75,
            "501-1000": 0.65,
            "1000+": 0.55
        },
        "complexity_multiplier": {
            "simple": 1.0,
            "medium": 1.3,
            "complex": 1.6
        }
    },
    "labor_cost_per_hour": {
        "CN": 30,
        "VN": 15,
        "ID": 10,
        "TH": 20,
        "IN": 8
    },
    "production_days_estimate": {
        "simple": {
            "small": 7,
            "medium": 14,
            "large": 21
        },
        "medium": {
            "small": 14,
            "medium": 21,
            "large": 30
        },
        "complex": {
            "small": 21,
            "medium": 30,
            "large": 45
        }
    },
    "shipping_days": {
        "domestic": 3,
        "asia": 7,
        "europe": 14,
        "americas": 21
    }
}

class PatternAgent(BaseAgent):
    def __init__(self, agent_id: str):
        super().__init__(
            agent_id=agent_id,
            agent_type="pattern",
            name="版型设计师Agent",
            description="负责版型设计、尺寸规格制定、面料选择和供应链成本估算"
        )
        self.garment_knowledge = GARMENT_TYPES
        self.size_chart = STANDARD_SIZE_CHART
        self.fabric_database = FABRIC_DATABASE
        self.style_fabric_mapping = STYLE_TO_FABRIC_MAPPING
    
    async def execute_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        action = task.get("action")
        
        if action == "design_pattern":
            return await self._design_pattern(task)
        elif action == "select_fabric":
            return await self._select_fabric(task)
        elif action == "generate_size_specs":
            return await self._generate_size_specs(task)
        elif action == "estimate_supply_chain":
            return await self._estimate_supply_chain(task)
        elif action == "create_technical_drawing":
            return await self._create_technical_drawing(task)
        else:
            return {"error": f"Unknown action: {action}"}
    
    async def _design_pattern(self, task: Dict[str, Any]) -> Dict[str, Any]:
        concept = task.get("concept", {})
        
        style = concept.get("style", "极简主义")
        target_audience = concept.get("target_audience", {})
        color_palette = concept.get("color_palette", [])
        design_description = concept.get("design_description", "")
        
        garment_type = self._infer_garment_type(design_description, style)
        
        pattern_design = {
            "garment_type": garment_type,
            "style_reference": style,
            "silhouette": self._determine_silhouette(style, garment_type),
            "style_variation": self._select_style_variation(garment_type, style),
            "key_design_features": self._generate_design_features(garment_type, style, design_description),
            "construction_details": self._generate_construction_details(garment_type, style),
            "size_specifications": self._generate_size_specs_for_garment(garment_type),
            "fabric_requirements": self._generate_fabric_requirements(garment_type, style),
            "pattern_description": self._generate_pattern_description(garment_type, style, design_description)
        }
        
        return pattern_design
    
    def _infer_garment_type(self, design_description: str, style: str) -> str:
        description_lower = design_description.lower()
        
        garment_keywords = {
            "连衣裙": ["连衣裙", "裙子", "裙装"],
            "衬衫": ["衬衫", "衬衣", "上衣"],
            "西装外套": ["西装", "外套", "夹克"],
            "牛仔裤": ["牛仔裤", "裤子", "长裤"],
            "T恤": ["t恤", "体恤", "短袖"],
            "毛衣": ["毛衣", "针织衫", "开衫"],
            "大衣": ["大衣", "风衣", "外套"],
            "半身裙": ["半身裙", "半裙", "短裙"]
        }
        
        for garment, keywords in garment_keywords.items():
            for keyword in keywords:
                if keyword in description_lower:
                    return garment
        
        if style in ["优雅风", "浪漫风"]:
            return "连衣裙"
        elif style in ["街头风", "运动风"]:
            return "牛仔裤"
        elif style in ["极简主义", "职业风"]:
            return "衬衫"
        else:
            return "连衣裙"
    
    def _determine_silhouette(self, style: str, garment_type: str) -> str:
        silhouette_by_style = {
            "极简主义": "合身",
            "街头风": "oversize",
            "优雅风": "修身",
            "运动风": "舒适",
            "复古风": "A字型",
            "职业风": "合身",
            "休闲风": "宽松"
        }
        
        garment_info = self.garment_knowledge.get(garment_type, {})
        default_silhouette = garment_info.get("silhouette", "合身")
        
        return silhouette_by_style.get(style, default_silhouette)
    
    def _select_style_variation(self, garment_type: str, style: str) -> str:
        garment_info = self.garment_knowledge.get(garment_type, {})
        typical_styles = garment_info.get("typical_styles", [])
        
        if not typical_styles:
            return "经典款"
        
        style_priority = {
            "极简主义": 0,
            "优雅风": 0,
            "职业风": 0,
            "街头风": 1,
            "运动风": 1,
            "复古风": 2,
            "休闲风": 3
        }
        
        index = style_priority.get(style, 0)
        if index < len(typical_styles):
            return typical_styles[index]
        
        return typical_styles[0]
    
    def _generate_design_features(
        self,
        garment_type: str,
        style: str,
        design_description: str
    ) -> List[Dict[str, Any]]:
        features = []
        
        description_lower = design_description.lower()
        
        common_features = {
            "领口设计": ["圆领", "V领", "翻领", "立领", "一字领", "船型领"],
            "袖型设计": ["长袖", "短袖", "七分袖", "无袖", "泡泡袖", "喇叭袖"],
            "腰部设计": ["收腰", "宽松", "松紧带", "腰带", "高腰", "低腰"],
            "下摆设计": ["直摆", "A字摆", "圆弧摆", "不规则摆", "开叉"],
            "细节设计": ["口袋", "拉链", "纽扣", "抽绳", "褶皱", "蕾丝"]
        }
        
        style_feature_preferences = {
            "极简主义": {
                "领口设计": ["圆领", "V领", "翻领"],
                "袖型设计": ["长袖", "短袖", "无袖"],
                "腰部设计": ["收腰", "宽松"],
                "下摆设计": ["直摆", "A字摆"],
                "细节设计": ["口袋", "拉链", "纽扣"]
            },
            "街头风": {
                "领口设计": ["圆领", "V领"],
                "袖型设计": ["长袖", "短袖", "无袖"],
                "腰部设计": ["松紧带", "抽绳", "高腰"],
                "下摆设计": ["直摆", "不规则摆"],
                "细节设计": ["口袋", "拉链", "抽绳", "印花"]
            },
            "优雅风": {
                "领口设计": ["V领", "一字领", "船型领"],
                "袖型设计": ["长袖", "泡泡袖", "喇叭袖"],
                "腰部设计": ["收腰", "腰带"],
                "下摆设计": ["A字摆", "圆弧摆"],
                "细节设计": ["褶皱", "蕾丝", "纽扣"]
            }
        }
        
        preferences = style_feature_preferences.get(style, style_feature_preferences["极简主义"])
        
        for feature_category, feature_options in preferences.items():
            selected_feature = feature_options[0] if feature_options else "标准"
            
            features.append({
                "category": feature_category,
                "selected": selected_feature,
                "options_available": feature_options,
                "reason": f"根据{style}风格的特点选择{selected_feature}"
            })
        
        return features
    
    def _generate_construction_details(
        self,
        garment_type: str,
        style: str
    ) -> List[Dict[str, Any]]:
        construction_details = []
        
        base_details = [
            {
                "category": "缝合工艺",
                "details": ["平缝", "包缝", "锁边"],
                "recommended": "平缝+包缝"
            },
            {
                "category": "压烫处理",
                "details": ["整烫", "粘合衬", "压条"],
                "recommended": "根据面料特性选择"
            },
            {
                "category": "衬里工艺",
                "details": ["全衬里", "半衬里", "无衬里"],
                "recommended": "根据季节和面料选择"
            }
        ]
        
        style_specific_details = {
            "极简主义": [
                {
                    "category": "装饰工艺",
                    "details": ["无装饰", "简约装饰线", "撞色线"],
                    "recommended": "无装饰或简约装饰线"
                }
            ],
            "街头风": [
                {
                    "category": "装饰工艺",
                    "details": ["印花", "刺绣", "贴布", "铆钉"],
                    "recommended": "印花或刺绣"
                }
            ],
            "优雅风": [
                {
                    "category": "装饰工艺",
                    "details": ["蕾丝", "珠饰", "刺绣", "褶皱"],
                    "recommended": "蕾丝或精致刺绣"
                }
            ]
        }
        
        construction_details.extend(base_details)
        
        style_details = style_specific_details.get(style, [])
        construction_details.extend(style_details)
        
        return construction_details
    
    def _generate_size_specs_for_garment(self, garment_type: str) -> Dict[str, Any]:
        return {
            "size_range_available": list(self.size_chart.keys()),
            "standard_size_chart": self.size_chart,
            "size_increment_rules": {
                "bust": "每码增加4cm",
                "waist": "每码增加4cm",
                "hip": "每码增加4cm",
                "shoulder": "每码增加1cm",
                "sleeve": "每码增加1cm",
                "back_length": "每码增加1cm"
            },
            "custom_size_available": True,
            "sizing_notes": [
                "建议根据目标市场选择尺码范围",
                "亚洲市场通常从XS或S开始",
                "欧美市场通常从S或M开始",
                "建议提供详细的尺码对照表"
            ]
        }
    
    def _generate_fabric_requirements(
        self,
        garment_type: str,
        style: str
    ) -> Dict[str, Any]:
        recommended_fabrics = self.style_fabric_mapping.get(style, ["纯棉"])
        
        fabric_details = []
        for fabric in recommended_fabrics:
            if fabric in self.fabric_database:
                fabric_info = self.fabric_database[fabric]
                fabric_details.append({
                    "fabric_name": fabric,
                    "category": fabric_info["category"],
                    "properties": fabric_info["properties"],
                    "cost_range": fabric_info["cost_per_meter"],
                    "suitable_for_garment": garment_type in fabric_info["suitable_for"]
                })
        
        return {
            "primary_fabric": {
                "recommended": recommended_fabrics[0] if recommended_fabrics else "纯棉",
                "alternatives": recommended_fabrics[1:3] if len(recommended_fabrics) > 1 else []
            },
            "lining_fabric": {
                "recommended": "聚酯纤维",
                "alternatives": ["丝绸", "棉混纺"]
            },
            "interfacing": {
                "recommended": "粘合衬",
                "weight": "根据面料选择"
            },
            "notions": {
                "thread": "匹配面料颜色",
                "fasteners": "根据款式选择",
                "closures": "拉链、纽扣等"
            },
            "fabric_details": fabric_details,
            "yardage_estimate_per_garment": {
                "XS-S": "1.5-2.0米",
                "M-L": "2.0-2.5米",
                "XL-XXL": "2.5-3.0米"
            }
        }
    
    def _generate_pattern_description(
        self,
        garment_type: str,
        style: str,
        design_description: str
    ) -> str:
        garment_info = self.garment_knowledge.get(garment_type, {})
        style_variation = self._select_style_variation(garment_type, style)
        silhouette = self._determine_silhouette(style, garment_type)
        
        descriptions = {
            "极简主义": f"""
本{garment_type}版型设计采用{style_variation}款式，强调{silhouette}廓形。
设计理念：遵循极简主义美学，去除一切多余装饰，通过精准的剪裁和比例展现服装之美。
版型特点：
- 线条简洁流畅，无多余装饰
- 注重肩部和腰部的比例平衡
- 采用标准码数，适合多种身材
- 面料选择注重质感和垂坠感
适用场合：日常穿着、工作场合、正式场合
            """,
            
            "街头风": f"""
本{garment_type}版型设计采用{style_variation}款式，强调{silhouette}廓形。
设计理念：融合街头文化元素，打破传统边界，展现个性态度。
版型特点：
- 采用宽松或oversize廓形，营造随性态度
- 融入运动元素和工装细节
- 强调层次感和叠穿可能性
- 面料选择注重耐磨和舒适
适用场合：日常穿着、休闲活动、街头时尚
            """,
            
            "优雅风": f"""
本{garment_type}版型设计采用{style_variation}款式，强调{silhouette}廓形。
设计理念：通过精致的剪裁和细节设计，展现女性的优雅气质。
版型特点：
- 注重收腰和垂坠感，展现身体曲线
- 肩部设计自然柔和
- 下摆采用A字或圆弧造型
- 面料选择注重光泽感和垂坠感
适用场合：正式场合、约会、派对、商务活动
            """,
            
            "运动风": f"""
本{garment_type}版型设计采用{style_variation}款式，强调{silhouette}廓形。
设计理念：融合运动功能与时尚设计，打造既实用又时尚的运动休闲装。
版型特点：
- 采用功能性剪裁，确保活动自由度
- 融入运动元素如条纹、logo等
- 注重透气性和舒适度
- 面料选择注重功能性（速干、透气、弹力）
适用场合：运动、健身、日常休闲
            """,
            
            "复古风": f"""
本{garment_type}版型设计采用{style_variation}款式，强调{silhouette}廓形。
设计理念：融合复古元素与现代审美，创造出既有怀旧感又具现代性的设计。
版型特点：
- 借鉴经典年代的廓形特点
- 融入复古元素如垫肩、A字裙等
- 注重比例和细节的还原
- 面料选择重现经典质感
适用场合：日常穿着、派对、主题活动
            """
        }
        
        return descriptions.get(style, descriptions["极简主义"]).strip()
    
    async def _select_fabric(self, task: Dict[str, Any]) -> Dict[str, Any]:
        garment_type = task.get("garment_type", "连衣裙")
        style = task.get("style", "极简主义")
        budget_level = task.get("budget_level", "medium")
        season = task.get("season", "四季通用")
        
        recommended_fabrics = self.style_fabric_mapping.get(style, ["纯棉"])
        
        fabric_selections = []
        for fabric_name in recommended_fabrics:
            if fabric_name in self.fabric_database:
                fabric_info = self.fabric_database[fabric_name]
                
                suitable_for_garment = garment_type in fabric_info.get("suitable_for", [])
                
                cost = fabric_info["cost_per_meter"].get(budget_level, 
                    fabric_info["cost_per_meter"]["medium"])
                
                fabric_selections.append({
                    "fabric_name": fabric_name,
                    "suitable": suitable_for_garment,
                    "properties": fabric_info["properties"],
                    "estimated_cost_per_meter": cost,
                    "recommended_weight": self._recommend_weight(season),
                    "weave_options": fabric_info["weave_types"]
                })
        
        primary_selection = fabric_selections[0] if fabric_selections else None
        
        return {
            "primary_fabric": primary_selection,
            "alternative_fabrics": fabric_selections[1:3] if len(fabric_selections) > 1 else [],
            "lining_recommendation": self._recommend_lining(garment_type, season),
            "notions_recommendation": self._recommend_notions(garment_type, style),
            "fabric_care_instructions": self._generate_care_instructions(primary_selection)
        }
    
    def _recommend_weight(self, season: str) -> str:
        season_weights = {
            "春季": "中量",
            "夏季": "轻量",
            "秋季": "中量",
            "冬季": "重量",
            "四季通用": "中量"
        }
        return season_weights.get(season, "中量")
    
    def _recommend_lining(self, garment_type: str, season: str) -> Dict[str, Any]:
        season_lining = {
            "春季": {
                "fabric": "聚酯纤维",
                "reason": "轻薄透气，适合过渡季节"
            },
            "夏季": {
                "fabric": "无衬里或轻薄衬里",
                "reason": "追求透气凉爽"
            },
            "秋季": {
                "fabric": "聚酯纤维或棉混纺",
                "reason": "提供适度保暖"
            },
            "冬季": {
                "fabric": "厚衬里或加绒衬里",
                "reason": "提供额外保暖"
            },
            "四季通用": {
                "fabric": "聚酯纤维",
                "reason": "通用选择，适合大多数情况"
            }
        }
        
        return season_lining.get(season, season_lining["四季通用"])
    
    def _recommend_notions(self, garment_type: str, style: str) -> Dict[str, Any]:
        notions = {
            "thread": {
                "recommendation": "匹配面料颜色的涤纶线或棉线",
                "quantity_estimate": "每米面料约需要100米线"
            },
            "fasteners": {
                "buttons": "根据款式选择，建议3-5颗",
                "zippers": "根据需要选择长度，建议隐形拉链或金属拉链"
            },
            "interfacing": {
                "recommendation": "根据部位选择粘合衬或布衬",
                "usage": "领口、袖口、门襟等需要定型的部位"
            }
        }
        
        style_notions = {
            "极简主义": {
                "buttons": "简约设计，颜色与面料相近",
                "zippers": "隐形拉链，不破坏整体线条"
            },
            "街头风": {
                "buttons": "金属质感或个性设计",
                "zippers": "外露金属拉链，作为装饰元素"
            },
            "优雅风": {
                "buttons": "精致设计，珍珠或水晶装饰",
                "zippers": "隐形拉链，不破坏优雅感"
            }
        }
        
        style_specific = style_notions.get(style, {})
        notions["style_specific"] = style_specific
        
        return notions
    
    def _generate_care_instructions(self, fabric_selection: Optional[Dict[str, Any]]) -> List[str]:
        if not fabric_selection:
            return ["请参考具体面料标签"]
        
        fabric_name = fabric_selection.get("fabric_name", "")
        
        care_instructions = {
            "纯棉": [
                "可机洗，建议使用冷水",
                "避免使用漂白剂",
                "中温熨烫",
                "可悬挂晾干或平摊晾干"
            ],
            "亚麻": [
                "建议手洗或温和机洗",
                "使用冷水和温和洗涤剂",
                "避免拧干，自然悬挂晾干",
                "湿润时熨烫效果最佳"
            ],
            "丝绸": [
                "建议专业干洗",
                "如手洗，使用冷水和专用丝绸洗涤剂",
                "避免揉搓，轻轻按压去除水分",
                "避免阳光直射，阴凉处晾干"
            ],
            "羊毛": [
                "建议专业干洗",
                "如手洗，使用冷水和羊毛专用洗涤剂",
                "避免揉搓，轻轻按压去除水分",
                "平摊晾干，避免悬挂导致变形"
            ],
            "牛仔布": [
                "可机洗，建议反面洗涤",
                "使用冷水，避免频繁洗涤",
                "避免使用漂白剂",
                "悬挂晾干，避免烘干机"
            ],
            "针织": [
                "建议手洗或温和机洗",
                "使用冷水和温和洗涤剂",
                "避免拧干，轻轻按压去除水分",
                "平摊晾干，避免悬挂导致变形"
            ]
        }
        
        return care_instructions.get(fabric_name, ["请参考具体面料标签"])
    
    async def _generate_size_specs(self, task: Dict[str, Any]) -> Dict[str, Any]:
        garment_type = task.get("garment_type", "连衣裙")
        target_market = task.get("target_market", "CN")
        include_custom_sizes = task.get("include_custom_sizes", True)
        
        return {
            "garment_type": garment_type,
            "target_market": target_market,
            "standard_sizes": self.size_chart,
            "size_conversion": self._generate_size_conversion(target_market),
            "measurement_guide": self._generate_measurement_guide(garment_type),
            "custom_size_instructions": self._generate_custom_size_instructions() if include_custom_sizes else None,
            "sizing_tips": self._generate_sizing_tips(garment_type)
        }
    
    def _generate_size_conversion(self, target_market: str) -> Dict[str, Any]:
        conversions = {
            "CN": {
                "XS": "XS (155/80A)",
                "S": "S (160/84A)",
                "M": "M (165/88A)",
                "L": "L (170/92A)",
                "XL": "XL (175/96A)",
                "XXL": "XXL (180/100A)"
            },
            "US": {
                "XS": "XS (0-2)",
                "S": "S (4-6)",
                "M": "M (8-10)",
                "L": "L (12-14)",
                "XL": "XL (16-18)",
                "XXL": "XXL (20+)"
            },
            "EU": {
                "XS": "XS (32-34)",
                "S": "S (36-38)",
                "M": "M (40-42)",
                "L": "L (44-46)",
                "XL": "XL (48-50)",
                "XXL": "XXL (52+)"
            }
        }
        
        return conversions.get(target_market, conversions["CN"])
    
    def _generate_measurement_guide(self, garment_type: str) -> List[Dict[str, Any]]:
        guide = [
            {
                "measurement": "胸围",
                "description": "胸部最丰满处的水平围度",
                "how_to_measure": "保持自然呼吸，软尺经过乳头水平绕一周",
                "ease_recommendation": "根据款式增加2-10cm的松量"
            },
            {
                "measurement": "腰围",
                "description": "自然腰线处的水平围度（通常是最细处）",
                "how_to_measure": "保持自然呼吸，软尺经过自然腰线水平绕一周",
                "ease_recommendation": "根据款式增加0-6cm的松量"
            },
            {
                "measurement": "臀围",
                "description": "臀部最丰满处的水平围度",
                "how_to_measure": "软尺经过臀部最丰满处水平绕一周",
                "ease_recommendation": "根据款式增加2-8cm的松量"
            },
            {
                "measurement": "肩宽",
                "description": "左右肩点之间的距离",
                "how_to_measure": "从左肩端点到右肩端点的直线距离",
                "ease_recommendation": "根据款式增加0-3cm"
            },
            {
                "measurement": "袖长",
                "description": "从肩点到手腕的距离",
                "how_to_measure": "手臂自然下垂，从肩点到手腕骨的距离",
                "ease_recommendation": "根据款式增加0-2cm"
            },
            {
                "measurement": "衣长",
                "description": "从后颈点到下摆的距离",
                "how_to_measure": "从后颈点（第七颈椎）到下摆的垂直距离",
                "ease_recommendation": "根据款式和身高调整"
            }
        ]
        
        return guide
    
    def _generate_custom_size_instructions(self) -> Dict[str, Any]:
        return {
            "required_measurements": [
                "胸围", "腰围", "臀围", "肩宽", "袖长", "衣长", "身高", "体重"
            ],
            "measurement_tips": [
                "使用软尺，保持水平",
                "穿着贴身衣物测量",
                "保持自然站姿",
                "不要拉得过紧",
                "请他人协助测量以获得更准确的数据"
            ],
            "additional_info_needed": [
                "穿着习惯（喜欢紧身还是宽松）",
                "常见问题（如手臂粗、腰粗等）",
                "特殊需求（如孕妇装、老年人设计等）"
            ]
        }
    
    def _generate_sizing_tips(self, garment_type: str) -> List[str]:
        tips = [
            "建议提供详细的尺码对照表",
            "考虑目标市场的平均身材",
            "建议提供至少3-5个尺码",
            "考虑不同身材的包容性设计",
            "建议提供试穿报告和用户评价"
        ]
        
        garment_specific_tips = {
            "连衣裙": [
                "注意胸围、腰围、臀围的比例关系",
                "考虑不同身高的衣长需求",
                "建议提供不同长度选项"
            ],
            "衬衫": [
                "注意肩宽和袖长的匹配",
                "考虑不同体型的胸围需求",
                "建议提供修身和宽松两种版型"
            ],
            "牛仔裤": [
                "注意腰围和臀围的比例",
                "考虑不同身高的裤长需求",
                "建议提供不同腰高选项（低腰、中腰、高腰）"
            ]
        }
        
        specific_tips = garment_specific_tips.get(garment_type, [])
        tips.extend(specific_tips)
        
        return tips
    
    async def _estimate_supply_chain(self, task: Dict[str, Any]) -> Dict[str, Any]:
        pattern_design = task.get("pattern_design", {})
        quantity = task.get("quantity", 100)
        target_location = task.get("target_location", "CN")
        complexity = task.get("complexity", "medium")
        fabric_quality = task.get("fabric_quality", "medium")
        
        garment_type = pattern_design.get("garment_type", "连衣裙")
        fabric_requirements = pattern_design.get("fabric_requirements", {})
        
        primary_fabric = fabric_requirements.get("primary_fabric", {})
        fabric_name = primary_fabric.get("recommended", "纯棉")
        
        fabric_info = self.fabric_database.get(fabric_name, self.fabric_database["纯棉"])
        fabric_cost_per_meter = fabric_info["cost_per_meter"].get(fabric_quality, 50)
        
        quantity_range = self._get_quantity_range(quantity)
        quantity_discount = SUPPLY_CHAIN_ESTIMATES["fabric_cost_factors"]["quantity_discount"][quantity_range]
        complexity_multiplier = SUPPLY_CHAIN_ESTIMATES["fabric_cost_factors"]["complexity_multiplier"][complexity]
        
        yardage_per_garment = 2.0
        fabric_cost_per_garment = fabric_cost_per_meter * yardage_per_garment * quantity_discount * complexity_multiplier
        
        labor_hours_per_garment = {
            "simple": 1.5,
            "medium": 2.5,
            "complex": 4.0
        }
        labor_rate = SUPPLY_CHAIN_ESTIMATES["labor_cost_per_hour"].get(target_location, 30)
        labor_hours = labor_hours_per_garment[complexity]
        labor_cost_per_garment = labor_hours * labor_rate
        
        total_cost_per_garment = fabric_cost_per_garment + labor_cost_per_garment
        total_cost = total_cost_per_garment * quantity
        
        quantity_size = "small" if quantity <= 50 else "medium" if quantity <= 200 else "large"
        production_days = SUPPLY_CHAIN_ESTIMATES["production_days_estimate"][complexity][quantity_size]
        
        shipping_location = "domestic" if target_location == "CN" else "asia"
        shipping_days = SUPPLY_CHAIN_ESTIMATES["shipping_days"][shipping_location]
        
        total_days = production_days + shipping_days
        
        supplier_suggestions = self._generate_supplier_suggestions(
            garment_type,
            fabric_name,
            quantity,
            target_location
        )
        
        return {
            "cost_estimate": {
                "fabric_cost_per_garment": round(fabric_cost_per_garment, 2),
                "labor_cost_per_garment": round(labor_cost_per_garment, 2),
                "total_cost_per_garment": round(total_cost_per_garment, 2),
                "total_cost": round(total_cost, 2),
                "currency": "CNY" if target_location == "CN" else "USD"
            },
            "time_estimate": {
                "production_days": production_days,
                "shipping_days": shipping_days,
                "total_days": total_days
            },
            "assumptions": {
                "quantity": quantity,
                "complexity": complexity,
                "fabric_quality": fabric_quality,
                "fabric_name": fabric_name,
                "yardage_per_garment": f"{yardage_per_garment}米",
                "labor_rate": f"{labor_rate}元/小时",
                "quantity_discount": f"{(1-quantity_discount)*100:.0f}%",
                "complexity_multiplier": complexity_multiplier
            },
            "supplier_suggestions": supplier_suggestions,
            "material_availability": self._assess_material_availability(fabric_name),
            "risk_assessment": self._generate_risk_assessment(quantity, complexity, target_location),
            "cost_breakdown": {
                "fabric": f"{(fabric_cost_per_garment/total_cost_per_garment*100):.1f}%",
                "labor": f"{(labor_cost_per_garment/total_cost_per_garment*100):.1f}%",
                "other": f"{(1 - fabric_cost_per_garment/total_cost_per_garment - labor_cost_per_garment/total_cost_per_garment)*100:.1f}%"
            }
        }
    
    def _get_quantity_range(self, quantity: int) -> str:
        if quantity <= 50:
            return "1-50"
        elif quantity <= 200:
            return "51-200"
        elif quantity <= 500:
            return "201-500"
        elif quantity <= 1000:
            return "501-1000"
        else:
            return "1000+"
    
    def _generate_supplier_suggestions(
        self,
        garment_type: str,
        fabric_name: str,
        quantity: int,
        target_location: str
    ) -> List[Dict[str, Any]]:
        suppliers = []
        
        location_suppliers = {
            "CN": [
                {
                    "name": "广州服装供应链",
                    "location": "广州",
                    "specialties": ["女装", "连衣裙", "衬衫"],
                    "min_order": 50,
                    "lead_time": "14-21天",
                    "strengths": ["价格有竞争力", "品种丰富", "供应链成熟"],
                    "contact": "guangzhou_supply@example.com"
                },
                {
                    "name": "杭州电商供应链",
                    "location": "杭州",
                    "specialties": ["女装", "电商款", "小单快反"],
                    "min_order": 30,
                    "lead_time": "10-15天",
                    "strengths": ["小单快反", "电商经验", "设计能力强"],
                    "contact": "hangzhou_ecommerce@example.com"
                },
                {
                    "name": "深圳高端定制",
                    "location": "深圳",
                    "specialties": ["高端女装", "定制", "精品"],
                    "min_order": 20,
                    "lead_time": "21-30天",
                    "strengths": ["品质精良", "工艺精湛", "适合高端市场"],
                    "contact": "shenzhen_premium@example.com"
                }
            ],
            "VN": [
                {
                    "name": "胡志明市制造商",
                    "location": "越南胡志明市",
                    "specialties": ["基础款", "牛仔裤", "T恤"],
                    "min_order": 100,
                    "lead_time": "21-30天",
                    "strengths": ["劳动力成本低", "品质稳定", "适合大批量"],
                    "contact": "vietnam_manufacturing@example.com"
                }
            ]
        }
        
        location_based = location_suppliers.get(target_location, location_suppliers["CN"])
        
        for supplier in location_based:
            suitable = garment_type in supplier["specialties"] or "女装" in supplier["specialties"]
            meets_moq = quantity >= supplier["min_order"]
            
            suppliers.append({
                **supplier,
                "suitability": {
                    "garment_type": suitable,
                    "meets_min_order": meets_moq,
                    "overall_rating": "high" if suitable and meets_moq else "medium"
                }
            })
        
        return suppliers
    
    def _assess_material_availability(self, fabric_name: str) -> Dict[str, Any]:
        common_fabrics = ["纯棉", "聚酯纤维", "尼龙", "针织"]
        premium_fabrics = ["丝绸", "羊毛", "亚麻"]
        
        if fabric_name in common_fabrics:
            return {
                "status": "充足",
                "lead_time": "3-7天",
                "supplier_options": "多家供应商可选",
                "price_stability": "稳定"
            }
        elif fabric_name in premium_fabrics:
            return {
                "status": "充足但需确认",
                "lead_time": "7-14天",
                "supplier_options": "专业供应商",
                "price_stability": "有一定波动"
            }
        else:
            return {
                "status": "需确认",
                "lead_time": "14-30天",
                "supplier_options": "有限",
                "price_stability": "波动较大"
            }
    
    def _generate_risk_assessment(
        self,
        quantity: int,
        complexity: str,
        target_location: str
    ) -> List[Dict[str, Any]]:
        risks = []
        
        if quantity <= 50:
            risks.append({
                "risk": "小批量成本风险",
                "description": "小单量可能导致单位成本较高",
                "likelihood": "中",
                "impact": "中",
                "mitigation": "考虑与其他订单拼单，或选择小单快反供应商"
            })
        
        if complexity == "complex":
            risks.append({
                "risk": "复杂工艺风险",
                "description": "复杂设计可能导致生产周期延长和次品率增加",
                "likelihood": "中",
                "impact": "高",
                "mitigation": "先做产前样确认，选择有相关经验的工厂"
            })
        
        if target_location != "CN":
            risks.append({
                "risk": "跨境供应链风险",
                "description": "跨境生产可能涉及关税、物流延迟等问题",
                "likelihood": "中",
                "impact": "中",
                "mitigation": "预留充足时间，选择有跨境经验的供应链伙伴"
            })
        
        risks.append({
            "risk": "面料交期风险",
            "description": "面料采购可能因库存或生产原因延迟",
            "likelihood": "低",
            "impact": "中",
            "mitigation": "提前确认面料库存，选择常用面料"
        })
        
        risks.append({
            "risk": "品质控制风险",
            "description": "量产过程中可能出现品质不一致",
            "likelihood": "低",
            "impact": "中",
            "mitigation": "做产前样确认，生产过程中进行中期质检"
        })
        
        return risks
    
    async def _create_technical_drawing(self, task: Dict[str, Any]) -> Dict[str, Any]:
        garment_type = task.get("garment_type", "连衣裙")
        style = task.get("style", "极简主义")
        design_features = task.get("design_features", [])
        
        views = ["正面视图", "背面视图", "侧面视图", "细节放大图"]
        
        drawing_specs = {
            "garment_type": garment_type,
            "style": style,
            "required_views": views,
            "drawing_standards": {
                "line_weight": {
                    "轮廓线": "粗线 (0.7mm)",
                    "结构线": "中线 (0.35mm)",
                    "辅助线": "细线 (0.18mm)",
                    "标注线": "细线 (0.18mm)"
                },
                "line_type": {
                    "实线": "可见轮廓线",
                    "虚线": "不可见部分",
                    "点划线": "中心线、对称线",
                    "双点划线": "假想轮廓线"
                }
            },
            "required_annotations": [
                "关键尺寸标注",
                "工艺说明",
                "面料标注",
                "特殊工艺标注",
                "缝份说明"
            ],
            "view_specific_requirements": {
                "正面视图": [
                    "完整展示服装正面轮廓",
                    "标注领口、门襟、口袋等关键部位",
                    "标注关键尺寸（胸围、腰围、衣长等）"
                ],
                "背面视图": [
                    "完整展示服装背面轮廓",
                    "标注背部设计细节",
                    "标注后片分割线等"
                ],
                "侧面视图": [
                    "展示服装侧面轮廓",
                    "标注侧缝位置",
                    "展示前后片关系"
                ],
                "细节放大图": [
                    "领口细节",
                    "袖口细节",
                    "口袋细节",
                    "特殊工艺说明"
                ]
            }
        }
        
        if design_features:
            drawing_specs["feature_specific_notes"] = [
                f"需要特别标注: {feature['category']} - {feature['selected']}"
                for feature in design_features
            ]
        
        return drawing_specs
    
    async def collaborate(self, other_agents: List[str], task: Dict[str, Any]) -> Dict[str, Any]:
        collaboration_result = {
            "collaborating_with": other_agents,
            "task": task,
            "messages_exchanged": [],
            "decisions_made": []
        }
        
        if "creative_agent" in other_agents:
            collaboration_result["messages_exchanged"].append({
                "from": "pattern_agent",
                "to": "creative_agent",
                "content": "确认创意概念的技术可行性，包括版型实现、面料选择等"
            })
            collaboration_result["decisions_made"].append({
                "decision": "版型可行性确认",
                "details": "根据创意概念确定可实现的版型方案"
            })
        
        if "marketing_agent" in other_agents:
            collaboration_result["messages_exchanged"].append({
                "from": "pattern_agent",
                "to": "marketing_agent",
                "content": "提供成本估算和生产周期数据，支持定价策略制定"
            })
            collaboration_result["decisions_made"].append({
                "decision": "成本数据共享",
                "details": "为营销定价策略提供成本基础"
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
        
        if query_type == "fabric_info":
            fabric_name = content.get("fabric_name")
            if fabric_name in self.fabric_database:
                response = self.fabric_database[fabric_name]
        elif query_type == "size_chart":
            response = self.size_chart
        elif query_type == "garment_types":
            response = self.garment_knowledge
        elif query_type == "supply_chain_info":
            response = SUPPLY_CHAIN_ESTIMATES
        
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
