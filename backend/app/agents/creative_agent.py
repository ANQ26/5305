from typing import Dict, Any, List, Optional
from datetime import datetime
import asyncio
import json
import uuid

from backend.app.agents.base import (
    BaseAgent, MessageType, AgentMessage, AgentState
)
from backend.app.config import settings

FASHION_STYLES = [
    "极简主义", "街头风", "优雅风", "运动风", "复古风",
    "波西米亚", "职业风", "休闲风", "前卫艺术", "浪漫风",
    "朋克风", "哥特风", "田园风", "民族风", "未来主义"
]

COLOR_PALETTES = {
    "春夏流行": [
        {"name": "活力橙", "hex": "#FF6B35", "rgb": [255, 107, 53]},
        {"name": "清新蓝", "hex": "#4ECDC4", "rgb": [78, 205, 196]},
        {"name": "柠檬黄", "hex": "#FFE66D", "rgb": [255, 230, 109]},
        {"name": "薄荷绿", "hex": "#98D8C8", "rgb": [152, 216, 200]}
    ],
    "秋冬流行": [
        {"name": "焦糖色", "hex": "#D2691E", "rgb": [210, 105, 30]},
        {"name": "深酒红", "hex": "#8B0000", "rgb": [139, 0, 0]},
        {"name": "森林绿", "hex": "#228B22", "rgb": [34, 139, 34]},
        {"name": "炭灰色", "hex": "#36454F", "rgb": [54, 69, 79]}
    ],
    "经典黑白": [
        {"name": "纯黑", "hex": "#000000", "rgb": [0, 0, 0]},
        {"name": "纯白", "hex": "#FFFFFF", "rgb": [255, 255, 255]},
        {"name": "深灰", "hex": "#505050", "rgb": [80, 80, 80]},
        {"name": "浅灰", "hex": "#D3D3D3", "rgb": [211, 211, 211]}
    ],
    "柔和裸色": [
        {"name": "裸粉", "hex": "#F8C8DC", "rgb": [248, 200, 220]},
        {"name": "驼色", "hex": "#C19A6B", "rgb": [193, 154, 107]},
        {"name": "米色", "hex": "#F5F5DC", "rgb": [245, 245, 220]},
        {"name": "燕麦色", "hex": "#F2E6D8", "rgb": [242, 230, 216]}
    ]
}

TARGET_AUDIENCES = {
    "Z世代": {
        "age_range": "18-24",
        "characteristics": "追求个性、潮流、社交属性强，喜欢快时尚",
        "price_sensitivity": "中等",
        "shopping_channels": ["线上电商", "社交媒体", "快时尚品牌店"]
    },
    "千禧一代": {
        "age_range": "25-40",
        "characteristics": "注重品质、个性化、可持续发展，愿意为设计买单",
        "price_sensitivity": "中等偏高",
        "shopping_channels": ["线上电商", "品牌官网", "设计师集合店"]
    },
    "职场精英": {
        "age_range": "30-50",
        "characteristics": "注重专业形象、品质、品牌，追求经典与现代的平衡",
        "price_sensitivity": "低",
        "shopping_channels": ["高端商场", "品牌专柜", "私人定制"]
    },
    "休闲生活家": {
        "age_range": "25-55",
        "characteristics": "追求舒适、实用、高品质生活，注重面料质感",
        "price_sensitivity": "中等",
        "shopping_channels": ["线上电商", "运动品牌店", "生活方式店"]
    },
    "潮流先锋": {
        "age_range": "16-30",
        "characteristics": "追求限量、联名、独特设计，愿意为稀缺性支付溢价",
        "price_sensitivity": "低",
        "shopping_channels": ["潮牌店", "线上发售平台", "二手交易平台"]
    }
}

INSPIRATION_SOURCES = {
    "自然元素": ["花卉", "植物", "山水", "动物纹理", "自然色彩"],
    "艺术运动": ["包豪斯", "超现实主义", "极简艺术", "波普艺术", "未来主义"],
    "文化传统": ["东方元素", "西方古典", "民族特色", "复古时尚", "街头文化"],
    "科技未来": ["数字艺术", "赛博朋克", "太空探索", "可持续科技", "智能面料"],
    "生活方式": ["城市通勤", "户外运动", "居家休闲", "派对社交", "旅行度假"]
}

class CreativeAgent(BaseAgent):
    def __init__(self, agent_id: str):
        super().__init__(
            agent_id=agent_id,
            agent_type="creative",
            name="创意设计师Agent",
            description="负责需求解析、创意概念生成、风格定义和色彩搭配设计"
        )
        self.style_knowledge = self._load_style_knowledge()
        self.color_knowledge = self._load_color_knowledge()
    
    def _load_style_knowledge(self) -> Dict[str, Any]:
        return {
            "极简主义": {
                "description": "强调简约、功能性和干净线条，去除多余装饰",
                "key_elements": ["简洁线条", "单色配色", "高品质面料", "几何剪裁"],
                "typical_fabrics": ["棉", "麻", "丝", "羊毛", "科技面料"],
                "aesthetic": "干净、现代、精致"
            },
            "街头风": {
                "description": "融合滑板、嘻哈、涂鸦等街头文化元素",
                "key_elements": ["宽松版型", "大胆印花", "混搭层次", "运动元素"],
                "typical_fabrics": ["牛仔", "帆布", "运动面料", "针织"],
                "aesthetic": "个性、叛逆、活力"
            },
            "优雅风": {
                "description": "强调精致、得体和女性化的优雅气质",
                "key_elements": ["精致剪裁", "柔和色彩", "高品质面料", "细节装饰"],
                "typical_fabrics": ["丝", "缎", "蕾丝", "雪纺", "高级羊毛"],
                "aesthetic": "精致、优雅、女人味"
            },
            "运动风": {
                "description": "融合运动功能与时尚设计",
                "key_elements": ["功能性设计", "运动元素", "舒适版型", "科技面料"],
                "typical_fabrics": ["速干面料", "弹力面料", "透气网眼", "针织"],
                "aesthetic": "活力、舒适、现代"
            },
            "复古风": {
                "description": "借鉴过去时代的经典设计元素",
                "key_elements": ["怀旧元素", "经典廓形", "复古印花", "时代特征"],
                "typical_fabrics": ["棉", "羊毛", "丝绸", "灯芯绒", "牛仔"],
                "aesthetic": "怀旧、经典、独特"
            }
        }
    
    def _load_color_knowledge(self) -> Dict[str, Any]:
        return {
            "color_psychology": {
                "红色": "热情、活力、自信",
                "蓝色": "冷静、专业、信任",
                "绿色": "自然、平衡、可持续",
                "黄色": "乐观、创意、活力",
                "紫色": "奢华、创意、神秘",
                "黑色": "优雅、专业、神秘",
                "白色": "纯净、简约、清新",
                "粉色": "温柔、浪漫、女性化",
                "橙色": "活力、温暖、创意",
                "灰色": "平衡、专业、中性"
            },
            "seasonal_trends": {
                "春季": ["柔和色调", "粉色", "浅绿", "淡蓝"],
                "夏季": ["明亮色调", "橙色", "蓝色", "白色"],
                "秋季": ["暖色调", "焦糖", "酒红", "橄榄绿"],
                "冬季": ["深色调", "黑色", "灰色", "深蓝", "酒红"]
            }
        }
    
    async def execute_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        action = task.get("action")
        
        if action == "analyze_requirements":
            return await self._analyze_requirements(task)
        elif action == "generate_concept":
            return await self._generate_concept(task)
        elif action == "define_style":
            return await self._define_style(task)
        elif action == "create_color_palette":
            return await self._create_color_palette(task)
        else:
            return {"error": f"Unknown action: {action}"}
    
    async def _analyze_requirements(self, task: Dict[str, Any]) -> Dict[str, Any]:
        requirements = task.get("requirements", {})
        
        analysis = {
            "original_input": requirements,
            "parsed_needs": [],
            "identified_style_hints": [],
            "target_audience_inferred": None,
            "season_inferred": None,
            "recommended_design_directions": []
        }
        
        user_description = requirements.get("description", "")
        style_preference = requirements.get("style", "")
        target_audience = requirements.get("target_audience", "")
        season = requirements.get("season", "")
        occasion = requirements.get("occasion", "")
        
        if style_preference:
            matched_style = self._match_style(style_preference)
            if matched_style:
                analysis["identified_style_hints"].append({
                    "style": matched_style,
                    "confidence": "high"
                })
        
        if target_audience:
            audience_match = self._match_target_audience(target_audience)
            analysis["target_audience_inferred"] = audience_match
        
        if season:
            analysis["season_inferred"] = season.lower()
        else:
            analysis["season_inferred"] = self._infer_season(occasion)
        
        if user_description:
            parsed_needs = self._parse_description(user_description)
            analysis["parsed_needs"] = parsed_needs
        
        if occasion:
            occasion_directions = self._get_design_directions_by_occasion(occasion)
            analysis["recommended_design_directions"].extend(occasion_directions)
        
        if not analysis["identified_style_hints"]:
            default_styles = ["极简主义", "优雅风", "街头风"]
            analysis["recommended_design_directions"].append({
                "type": "style_suggestion",
                "suggestions": default_styles,
                "reason": "根据输入描述，推荐以下风格方向"
            })
        
        return analysis
    
    def _match_style(self, style_input: str) -> Optional[str]:
        style_input_lower = style_input.lower()
        
        style_mappings = {
            "极简": "极简主义",
            "简约": "极简主义",
            "街头": "街头风",
            "潮流": "街头风",
            "优雅": "优雅风",
            "精致": "优雅风",
            "运动": "运动风",
            "休闲": "运动风",
            "复古": "复古风",
            "怀旧": "复古风",
            "波西米亚": "波西米亚",
            "职业": "职业风",
            "商务": "职业风",
            "前卫": "前卫艺术",
            "艺术": "前卫艺术",
            "浪漫": "浪漫风",
            "朋克": "朋克风",
            "哥特": "哥特风",
            "田园": "田园风",
            "民族": "民族风",
            "未来": "未来主义",
            "科技": "未来主义"
        }
        
        for keyword, style in style_mappings.items():
            if keyword in style_input_lower:
                return style
        
        return None
    
    def _match_target_audience(self, audience_input: str) -> Dict[str, Any]:
        audience_input_lower = audience_input.lower()
        
        if "z世代" in audience_input_lower or "年轻" in audience_input_lower:
            return TARGET_AUDIENCES["Z世代"]
        elif "千禧" in audience_input_lower or "25-40" in audience_input_lower:
            return TARGET_AUDIENCES["千禧一代"]
        elif "职场" in audience_input_lower or "商务" in audience_input_lower or "精英" in audience_input_lower:
            return TARGET_AUDIENCES["职场精英"]
        elif "休闲" in audience_input_lower or "生活" in audience_input_lower:
            return TARGET_AUDIENCES["休闲生活家"]
        elif "潮流" in audience_input_lower or "先锋" in audience_input_lower:
            return TARGET_AUDIENCES["潮流先锋"]
        else:
            return TARGET_AUDIENCES["千禧一代"]
    
    def _infer_season(self, occasion: str) -> str:
        if not occasion:
            return "四季通用"
        
        occasion_lower = occasion.lower()
        if "春夏" in occasion_lower or "夏季" in occasion_lower:
            return "夏季"
        elif "秋冬" in occasion_lower or "冬季" in occasion_lower:
            return "冬季"
        elif "春" in occasion_lower:
            return "春季"
        elif "秋" in occasion_lower:
            return "秋季"
        else:
            return "四季通用"
    
    def _parse_description(self, description: str) -> List[Dict[str, Any]]:
        parsed = []
        description_lower = description.lower()
        
        keywords = {
            "舒适": {"type": "comfort", "priority": "high"},
            "时尚": {"type": "style", "priority": "high"},
            "个性": {"type": "unique", "priority": "medium"},
            "专业": {"type": "professional", "priority": "high"},
            "休闲": {"type": "casual", "priority": "medium"},
            "优雅": {"type": "elegant", "priority": "medium"},
            "简约": {"type": "minimal", "priority": "medium"},
            "实用": {"type": "practical", "priority": "medium"}
        }
        
        for keyword, info in keywords.items():
            if keyword in description_lower:
                parsed.append({
                    "keyword": keyword,
                    "need_type": info["type"],
                    "priority": info["priority"],
                    "inferred_meaning": self._get_keyword_meaning(info["type"])
                })
        
        return parsed
    
    def _get_keyword_meaning(self, need_type: str) -> str:
        meanings = {
            "comfort": "强调穿着舒适度，需要选择柔软、透气的面料",
            "style": "强调时尚感，需要关注最新潮流元素",
            "unique": "强调个性化，需要独特的设计元素或定制化元素",
            "professional": "强调专业感，适合商务场合",
            "casual": "强调休闲感，适合日常穿着",
            "elegant": "强调优雅气质，适合正式场合",
            "minimal": "强调简约设计，避免过多装饰",
            "practical": "强调实用性，需要功能性设计"
        }
        return meanings.get(need_type, "")
    
    def _get_design_directions_by_occasion(self, occasion: str) -> List[Dict[str, Any]]:
        directions = []
        occasion_lower = occasion.lower()
        
        occasion_guidelines = {
            "日常": {
                "recommended_styles": ["极简主义", "休闲风", "街头风"],
                "fabric_suggestions": ["棉", "针织", "牛仔"],
                "color_suggestion": "春夏流行" if "春" in occasion_lower or "夏" in occasion_lower else "经典黑白"
            },
            "工作": {
                "recommended_styles": ["职业风", "优雅风", "极简主义"],
                "fabric_suggestions": ["西装面料", "丝绸", "高品质棉"],
                "color_suggestion": "经典黑白"
            },
            "约会": {
                "recommended_styles": ["优雅风", "浪漫风", "极简主义"],
                "fabric_suggestions": ["丝绸", "蕾丝", "雪纺"],
                "color_suggestion": "柔和裸色"
            },
            "派对": {
                "recommended_styles": ["优雅风", "前卫艺术", "浪漫风"],
                "fabric_suggestions": ["丝绸", "亮片", "蕾丝"],
                "color_suggestion": "秋冬流行"
            },
            "运动": {
                "recommended_styles": ["运动风", "街头风"],
                "fabric_suggestions": ["速干面料", "弹力面料"],
                "color_suggestion": "春夏流行"
            }
        }
        
        for keyword, guidelines in occasion_guidelines.items():
            if keyword in occasion_lower:
                directions.append({
                    "type": "occasion_based",
                    "occasion": keyword,
                    "guidelines": guidelines
                })
        
        return directions
    
    async def _generate_concept(self, task: Dict[str, Any]) -> Dict[str, Any]:
        analysis_result = task.get("analysis_result", {})
        
        concept = {
            "theme": "",
            "style": "",
            "target_audience": {},
            "color_palette": [],
            "inspiration_sources": [],
            "design_description": "",
            "key_design_elements": [],
            "mood_board_concept": {}
        }
        
        target_audience = analysis_result.get("target_audience_inferred", TARGET_AUDIENCES["千禧一代"])
        concept["target_audience"] = target_audience
        
        style_hints = analysis_result.get("identified_style_hints", [])
        if style_hints:
            concept["style"] = style_hints[0]["style"]
        else:
            concept["style"] = "极简主义"
        
        season = analysis_result.get("season_inferred", "四季通用")
        color_palette_key = self._get_color_palette_by_season(season)
        concept["color_palette"] = COLOR_PALETTES.get(color_palette_key, COLOR_PALETTES["经典黑白"])
        
        concept["inspiration_sources"] = self._generate_inspiration_sources(concept["style"], target_audience)
        
        concept["theme"] = self._generate_theme(concept["style"], target_audience, season)
        
        concept["design_description"] = self._generate_design_description(
            concept["style"],
            concept["theme"],
            target_audience,
            concept["color_palette"]
        )
        
        concept["key_design_elements"] = self._generate_key_elements(concept["style"])
        
        concept["mood_board_concept"] = {
            "colors": concept["color_palette"],
            "textures": self._generate_texture_concepts(concept["style"]),
            "visual_references": self._generate_visual_references(concept["style"], target_audience)
        }
        
        return concept
    
    def _get_color_palette_by_season(self, season: str) -> str:
        season_mapping = {
            "春季": "春夏流行",
            "夏季": "春夏流行",
            "秋季": "秋冬流行",
            "冬季": "秋冬流行",
            "四季通用": "经典黑白"
        }
        return season_mapping.get(season, "经典黑白")
    
    def _generate_inspiration_sources(self, style: str, target_audience: Dict[str, Any]) -> List[Dict[str, Any]]:
        inspirations = []
        
        age_range = target_audience.get("age_range", "25-40")
        if "18" in age_range or "24" in age_range:
            inspirations.append({
                "source": "街头文化",
                "elements": ["滑板文化", "嘻哈音乐", "涂鸦艺术"],
                "reason": "符合年轻群体的文化偏好"
            })
        
        if style in ["极简主义", "职业风"]:
            inspirations.append({
                "source": "包豪斯设计",
                "elements": ["几何形状", "功能主义", "简约美学"],
                "reason": "与简约风格相契合"
            })
        
        if style in ["优雅风", "浪漫风"]:
            inspirations.append({
                "source": "自然元素",
                "elements": ["花卉", "柔和曲线", "自然色彩"],
                "reason": "增强女性化气质"
            })
        
        if style == "街头风" or style == "运动风":
            inspirations.append({
                "source": "运动文化",
                "elements": ["功能性设计", "运动品牌元素", "舒适版型"],
                "reason": "符合运动风格的核心需求"
            })
        
        if not inspirations:
            inspirations.append({
                "source": "现代艺术",
                "elements": ["当代艺术", "设计展览", "流行文化"],
                "reason": "提供广泛的创意灵感"
            })
        
        return inspirations
    
    def _generate_theme(self, style: str, target_audience: Dict[str, Any], season: str) -> str:
        themes = {
            "极简主义": [
                "都市极简",
                "现代简约",
                "纯净美学"
            ],
            "街头风": [
                "都市先锋",
                "街头文化",
                "年轻态度"
            ],
            "优雅风": [
                "精致女人",
                "优雅气质",
                "经典魅力"
            ],
            "运动风": [
                "活力运动",
                "健康生活",
                "运动时尚"
            ],
            "复古风": [
                "时光回溯",
                "经典重现",
                "怀旧风情"
            ]
        }
        
        style_themes = themes.get(style, ["现代时尚"])
        return style_themes[0]
    
    def _generate_design_description(
        self,
        style: str,
        theme: str,
        target_audience: Dict[str, Any],
        color_palette: List[Dict[str, Any]]
    ) -> str:
        style_descriptions = {
            "极简主义": f"""
本设计系列以「{theme}」为核心主题，追求极致简约与功能性的完美平衡。
设计理念：去除一切多余装饰，通过精准的剪裁和高品质的面料来展现服装的本质之美。
线条与廓形：采用干净利落的几何线条，廓形注重舒适度与现代感的平衡。
色彩运用：以{[c['name'] for c in color_palette]}为主色调，营造出优雅、专业的视觉效果。
面料选择：优先选择高品质的天然面料如棉、麻、丝等，注重触感与垂坠感。
目标人群：{target_audience.get('characteristics', '现代都市人群')}
            """,
            
            "街头风": f"""
本设计系列以「{theme}」为核心主题，融合街头文化与时尚元素。
设计理念：打破传统边界，通过大胆的色彩、印花和版型展现个性态度。
线条与廓形：采用宽松、层叠的设计手法，融入运动元素和工装细节。
色彩运用：以{[c['name'] for c in color_palette]}为主色调，搭配强烈的对比色营造视觉冲击力。
面料选择：选择耐磨、舒适的面料如牛仔、帆布、运动针织等。
目标人群：{target_audience.get('characteristics', '追求个性的年轻群体')}
            """,
            
            "优雅风": f"""
本设计系列以「{theme}」为核心主题，展现女性的精致与优雅。
设计理念：通过精致的剪裁、柔和的色彩和高品质的面料，塑造优雅气质。
线条与廓形：采用流畅的曲线线条，注重收腰和垂坠感，展现女性身体曲线。
色彩运用：以{[c['name'] for c in color_palette]}为主色调，营造柔和、浪漫的氛围。
面料选择：选择丝绸、蕾丝、雪纺等精致面料，注重光泽感和触感。
目标人群：{target_audience.get('characteristics', '追求品质生活的女性')}
            """,
            
            "运动风": f"""
本设计系列以「{theme}」为核心主题，融合运动功能与时尚设计。
设计理念：打破运动与时尚的界限，打造既实用又时尚的运动休闲装。
线条与廓形：采用功能性剪裁，注重活动性和舒适度，融入运动元素。
色彩运用：以{[c['name'] for c in color_palette]}为主色调，搭配明亮的点缀色。
面料选择：选择速干、透气、弹力等功能性面料，注重穿着体验。
目标人群：{target_audience.get('characteristics', '注重健康生活的人群')}
            """,
            
            "复古风": f"""
本设计系列以「{theme}」为核心主题，致敬经典时代的时尚魅力。
设计理念：融合复古元素与现代审美，创造出既有怀旧感又具现代性的设计。
线条与廓形：借鉴经典年代的廓形特点，如A字裙、阔腿裤、垫肩等元素。
色彩运用：以{[c['name'] for c in color_palette]}为主色调，营造怀旧氛围。
面料选择：选择灯芯绒、羊毛、丝绸等传统面料，重现经典质感。
目标人群：{target_audience.get('characteristics', '喜欢独特风格的时尚爱好者')}
            """
        }
        
        return style_descriptions.get(style, style_descriptions["极简主义"]).strip()
    
    def _generate_key_elements(self, style: str) -> List[Dict[str, Any]]:
        elements = {
            "极简主义": [
                {"element": "简洁线条", "importance": "高", "reason": "是极简风格的核心特征"},
                {"element": "单色配色", "importance": "高", "reason": "营造统一、专业的视觉效果"},
                {"element": "高品质面料", "importance": "高", "reason": "极简设计依赖面料质感取胜"},
                {"element": "几何剪裁", "importance": "中", "reason": "增强现代感和结构性"}
            ],
            "街头风": [
                {"element": "宽松版型", "importance": "高", "reason": "街头风的标志性特征"},
                {"element": "大胆印花", "importance": "高", "reason": "展现个性和文化态度"},
                {"element": "混搭层次", "importance": "中", "reason": "增加造型的丰富性"},
                {"element": "运动元素", "importance": "中", "reason": "街头风与运动文化的融合"}
            ],
            "优雅风": [
                {"element": "精致剪裁", "importance": "高", "reason": "展现专业和品质感"},
                {"element": "柔和色彩", "importance": "高", "reason": "营造优雅、女性化氛围"},
                {"element": "高品质面料", "importance": "高", "reason": "体现优雅气质的关键"},
                {"element": "细节装饰", "importance": "中", "reason": "如蕾丝、刺绣等增添精致感"}
            ],
            "运动风": [
                {"element": "功能性设计", "importance": "高", "reason": "运动服装的核心需求"},
                {"element": "运动元素", "importance": "高", "reason": "如条纹、logo、拉链等"},
                {"element": "舒适版型", "importance": "高", "reason": "确保运动时的自由活动"},
                {"element": "科技面料", "importance": "中", "reason": "如速干、透气等功能"}
            ],
            "复古风": [
                {"element": "怀旧元素", "importance": "高", "reason": "复古风格的核心特征"},
                {"element": "经典廓形", "importance": "高", "reason": "如A字裙、阔腿裤等"},
                {"element": "复古印花", "importance": "中", "reason": "如波点、格纹等经典图案"},
                {"element": "传统面料", "importance": "中", "reason": "重现经典时代的质感"}
            ]
        }
        
        return elements.get(style, elements["极简主义"])
    
    def _generate_texture_concepts(self, style: str) -> List[Dict[str, Any]]:
        textures = {
            "极简主义": [
                {"type": "平滑棉麻", "description": "干净、平整的表面质感", "usage": "衬衫、连衣裙"},
                {"type": "细腻丝绸", "description": "柔和的光泽和垂坠感", "usage": "高档衬衫、裙装"},
                {"type": "紧密针织", "description": "均匀、有弹性的表面", "usage": "毛衣、开衫"}
            ],
            "街头风": [
                {"type": "粗犷牛仔", "description": "有纹理感的丹宁面料", "usage": "牛仔裤、夹克"},
                {"type": "耐磨帆布", "description": "厚实、耐用的质感", "usage": "外套、裤装"},
                {"type": "运动针织", "description": "柔软、有弹性的表面", "usage": "卫衣、运动裤"}
            ],
            "优雅风": [
                {"type": "光泽丝绸", "description": "高级的光泽感和垂坠感", "usage": "礼服、衬衫"},
                {"type": "精致蕾丝", "description": "镂空、细腻的纹理", "usage": "连衣裙、上衣"},
                {"type": "柔软雪纺", "description": "轻盈、飘逸的质感", "usage": "裙装、衬衫"}
            ]
        }
        
        return textures.get(style, textures["极简主义"])
    
    def _generate_visual_references(self, style: str, target_audience: Dict[str, Any]) -> List[Dict[str, Any]]:
        references = [
            {
                "type": "fashion_shows",
                "description": f"参考{style}风格的近期时装周发布",
                "key_brands": self._get_key_brands(style)
            },
            {
                "type": "street_style",
                "description": "关注全球主要时尚城市的街头风格",
                "cities": ["纽约", "伦敦", "巴黎", "东京", "首尔"]
            },
            {
                "type": "social_media",
                "description": "关注目标人群喜爱的社交媒体平台",
                "platforms": ["Instagram", "小红书", "抖音"]
            }
        ]
        
        return references
    
    def _get_key_brands(self, style: str) -> List[str]:
        brands = {
            "极简主义": ["The Row", "Jil Sander", "Helmut Lang", "COS"],
            "街头风": ["Supreme", "Palace", "Stüssy", "A Bathing Ape"],
            "优雅风": ["Chanel", "Dior", "Valentino", "Oscar de la Renta"],
            "运动风": ["Nike", "Adidas", "Lululemon", "Under Armour"],
            "复古风": ["Gucci", "Prada", "Miu Miu", "Marc Jacobs"]
        }
        return brands.get(style, ["Zara", "H&M"])
    
    async def _define_style(self, task: Dict[str, Any]) -> Dict[str, Any]:
        concept = task.get("concept", {})
        style_name = concept.get("style", "极简主义")
        
        style_info = self.style_knowledge.get(style_name, self.style_knowledge["极简主义"])
        
        return {
            "style_name": style_name,
            "style_info": style_info,
            "recommended_fabrics": style_info.get("typical_fabrics", []),
            "key_elements": style_info.get("key_elements", []),
            "aesthetic": style_info.get("aesthetic", ""),
            "variations": self._generate_style_variations(style_name)
        }
    
    def _generate_style_variations(self, style_name: str) -> List[Dict[str, Any]]:
        variations = [
            {
                "variation": "经典款",
                "description": f"保持{style_name}风格的核心特征，适合大多数场合",
                "target_usage": "日常穿着、工作场合"
            },
            {
                "variation": "现代款",
                "description": f"在{style_name}基础上融入现代元素，更具时尚感",
                "target_usage": "时尚场合、社交活动"
            },
            {
                "variation": "混搭款",
                "description": f"{style_name}与其他风格元素的融合，创造独特个性",
                "target_usage": "创意场合、个性表达"
            }
        ]
        return variations
    
    async def _create_color_palette(self, task: Dict[str, Any]) -> Dict[str, Any]:
        season = task.get("season", "四季通用")
        style = task.get("style", "极简主义")
        mood = task.get("mood", "专业")
        
        base_palette = COLOR_PALETTES.get(self._get_color_palette_by_season(season), COLOR_PALETTES["经典黑白"])
        
        color_meaning = {}
        for color in base_palette:
            color_meaning[color["name"]] = self.color_knowledge["color_psychology"].get(color["name"], "未定义")
        
        return {
            "base_palette": base_palette,
            "color_psychology": color_meaning,
            "season": season,
            "style": style,
            "mood": mood,
            "recommended_usage": {
                "主色": f"建议使用{base_palette[0]['name']}作为大面积主色",
                "辅助色": f"建议使用{base_palette[1]['name']}作为辅助色",
                "点缀色": f"建议使用{base_palette[2]['name']}作为点缀色"
            }
        }
    
    async def collaborate(self, other_agents: List[str], task: Dict[str, Any]) -> Dict[str, Any]:
        collaboration_result = {
            "collaborating_with": other_agents,
            "task": task,
            "messages_exchanged": [],
            "decisions_made": []
        }
        
        if "pattern_agent" in other_agents:
            collaboration_result["messages_exchanged"].append({
                "from": "creative_agent",
                "to": "pattern_agent",
                "content": "发送创意概念，包含风格、色彩、设计描述"
            })
            collaboration_result["decisions_made"].append({
                "decision": "版型设计方向",
                "details": "根据创意概念确定版型的整体风格和廓形"
            })
        
        if "marketing_agent" in other_agents:
            collaboration_result["messages_exchanged"].append({
                "from": "creative_agent",
                "to": "marketing_agent",
                "content": "发送目标人群分析和创意定位"
            })
            collaboration_result["decisions_made"].append({
                "decision": "市场定位确认",
                "details": "根据创意概念确定市场定位和目标人群"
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
        
        if query_type == "style_info":
            style_name = content.get("style_name")
            if style_name in self.style_knowledge:
                response = self.style_knowledge[style_name]
        elif query_type == "color_palette":
            season = content.get("season", "四季通用")
            palette_key = self._get_color_palette_by_season(season)
            response = {"palette": COLOR_PALETTES.get(palette_key)}
        elif query_type == "target_audience":
            audience_type = content.get("audience_type")
            if audience_type in TARGET_AUDIENCES:
                response = TARGET_AUDIENCES[audience_type]
        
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
