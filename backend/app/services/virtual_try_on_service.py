from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum
import uuid


class BodyType(str, Enum):
    SLIM = "slim"
    NORMAL = "normal"
    ATHLETIC = "athletic"
    CURVY = "curvy"
    PETITE = "petite"
    PLUS_SIZE = "plus_size"


class SkinTone(str, Enum):
    FAIR = "fair"
    LIGHT = "light"
    MEDIUM = "medium"
    TAN = "tan"
    BROWN = "brown"
    DARK = "dark"


class FitStyle(str, Enum):
    LOOSE = "loose"
    OVERSIZED = "oversized"
    REGULAR = "regular"
    SLIM_FIT = "slim_fit"
    FITTED = "fitted"
    BODYCON = "bodycon"


class OutfitStyle(str, Enum):
    CASUAL = "casual"
    BUSINESS = "business"
    STREET = "street"
    ELEGANT = "elegant"
    SPORTS = "sports"
    BOHEMIAN = "bohemian"
    MINIMALIST = "minimalist"
    RETRO = "retro"


@dataclass
class VirtualTryOnConfig:
    body_type: BodyType = BodyType.NORMAL
    skin_tone: SkinTone = SkinTone.MEDIUM
    height_cm: int = 170
    weight_kg: int = 65
    gender: str = "unisex"
    fit_preference: FitStyle = FitStyle.REGULAR


@dataclass
class ClothingItem:
    id: str
    name: str
    clothing_type: str
    color: str
    pattern: str
    fabric: str
    style: str
    size: str
    fit: FitStyle
    image_url: Optional[str] = None
    description: str = ""


@dataclass
class OutfitCombination:
    id: str
    name: str
    style: OutfitStyle
    items: List[ClothingItem]
    accessories: List[Dict[str, Any]]
    total_color_count: int
    is_monochromatic: bool
    description: str
    suitable_occasions: List[str]
    season: str


BODY_TYPE_DATA = {
    BodyType.SLIM: {
        "description": "纤细体型",
        "characteristics": "肩宽适中，腰线明显，体型修长",
        "recommended_styles": ["fitted", "tailored", "structured"],
        "avoid_styles": ["oversized", "baggy"],
        "height_range": "160-185cm",
        "weight_range": "45-60kg"
    },
    BodyType.NORMAL: {
        "description": "标准体型",
        "characteristics": "比例匀称，身材适中",
        "recommended_styles": ["regular", "slim", "relaxed"],
        "avoid_styles": [],
        "height_range": "155-190cm",
        "weight_range": "50-80kg"
    },
    BodyType.ATHLETIC: {
        "description": "运动体型",
        "characteristics": "肩膀较宽，肌肉线条明显",
        "recommended_styles": ["regular", "relaxed", "structured"],
        "avoid_styles": ["slim", "fitted"],
        "height_range": "165-195cm",
        "weight_range": "65-90kg"
    },
    BodyType.CURVY: {
        "description": "曲线体型",
        "characteristics": "腰线明显，曲线优美",
        "recommended_styles": ["fitted", "wrap", "A-line"],
        "avoid_styles": ["baggy", "shapeless"],
        "height_range": "155-185cm",
        "weight_range": "55-85kg"
    },
    BodyType.PETITE: {
        "description": "娇小型",
        "characteristics": "身材娇小，比例匀称",
        "recommended_styles": ["fitted", "high-waisted", "cropped"],
        "avoid_styles": ["oversized", "longline"],
        "height_range": "145-160cm",
        "weight_range": "40-55kg"
    },
    BodyType.PLUS_SIZE: {
        "description": "大码体型",
        "characteristics": "身材丰满，需要强调比例",
        "recommended_styles": ["structured", "A-line", "empire"],
        "avoid_styles": ["bodycon", "tight"],
        "height_range": "150-190cm",
        "weight_range": "70-120kg"
    }
}


SKIN_TONE_COLOR_MATCHING = {
    SkinTone.FAIR: {
        "description": "白皙肤色",
        "best_colors": [
            {"color": "柔和粉色", "hex": "#FFB6C1", "effect": "提升气色"},
            {"color": "薰衣草紫", "hex": "#E6E6FA", "effect": "增加柔和感"},
            {"color": "薄荷绿", "hex": "#98FF98", "effect": "清新自然"},
            {"color": "珊瑚色", "hex": "#FF7F50", "effect": "增添活力"},
            {"color": "藏蓝色", "hex": "#191970", "effect": "优雅对比"}
        ],
        "avoid_colors": [
            {"color": "亮黄色", "hex": "#FFFF00", "reason": "显得肤色更苍白"},
            {"color": "荧光色", "hex": "#39FF14", "reason": "过于刺眼"}
        ],
        "neutral_colors": ["白色", "浅灰", "象牙白", "米色"]
    },
    SkinTone.LIGHT: {
        "description": "浅肤色",
        "best_colors": [
            {"color": "天蓝色", "hex": "#87CEEB", "effect": "清新活力"},
            {"color": "桃粉色", "hex": "#FFDAB9", "effect": "柔和甜美"},
            {"color": "军绿色", "hex": "#556B2F", "effect": "自然和谐"},
            {"color": "铁锈红", "hex": "#B7410E", "effect": "温暖对比"},
            {"color": "海军蓝", "hex": "#000080", "effect": "经典优雅"}
        ],
        "avoid_colors": [
            {"color": "柠檬黄", "hex": "#FFF44F", "reason": "与肤色过于接近"},
            {"color": "裸色", "hex": "#F2D2BD", "reason": "缺乏对比"}
        ],
        "neutral_colors": ["白色", "灰色", "驼色", "海军蓝"]
    },
    SkinTone.MEDIUM: {
        "description": "中等肤色",
        "best_colors": [
            {"color": "宝石蓝", "hex": "#191970", "effect": "高贵典雅"},
            {"color": "芥末黄", "hex": "#FFDB58", "effect": "温暖明亮"},
            {"color": "酒红色", "hex": "#722F37", "effect": "成熟魅力"},
            {"color": "森林绿", "hex": "#228B22", "effect": "自然和谐"},
            {"color": "橙色", "hex": "#FF6347", "effect": "活力四射"}
        ],
        "avoid_colors": [
            {"color": "暗灰色", "hex": "#808080", "reason": "显得肤色暗沉"},
            {"color": "橄榄绿", "hex": "#808000", "reason": "与肤色过于接近"}
        ],
        "neutral_colors": ["白色", "黑色", "灰色", "米色", "棕色"]
    },
    SkinTone.TAN: {
        "description": "小麦色",
        "best_colors": [
            {"color": "亮橙色", "hex": "#FF4500", "effect": "活力四射"},
            {"color": "热粉色", "hex": "#FF69B4", "effect": "鲜明对比"},
            {"color": "青色", "hex": "#00CED1", "effect": "清新对比"},
            {"color": "金黄色", "hex": "#FFD700", "effect": "温暖阳光"},
            {"color": "绿松石", "hex": "#40E0D0", "effect": "异国风情"}
        ],
        "avoid_colors": [
            {"color": "棕色", "hex": "#A52A2A", "reason": "与肤色过于接近"},
            {"color": "暗橙色", "hex": "#FF8C00", "reason": "缺乏对比"}
        ],
        "neutral_colors": ["白色", "黑色", "浅灰色", "海军蓝"]
    },
    SkinTone.BROWN: {
        "description": "棕色肤色",
        "best_colors": [
            {"color": "象牙白", "hex": "#FFFFF0", "effect": "优雅对比"},
            {"color": "亮紫色", "hex": "#8A2BE2", "effect": "高贵神秘"},
            {"color": "亮绿色", "hex": "#00FF00", "effect": "活力四射"},
            {"color": "亮红色", "hex": "#FF0000", "effect": "热情奔放"},
            {"color": "金黄色", "hex": "#FFD700", "effect": "温暖华贵"}
        ],
        "avoid_colors": [
            {"color": "深棕色", "hex": "#654321", "reason": "与肤色过于接近"},
            {"color": "暗绿色", "hex": "#006400", "reason": "缺乏对比"}
        ],
        "neutral_colors": ["白色", "浅灰色", "米色", "金色"]
    },
    SkinTone.DARK: {
        "description": "深色肤色",
        "best_colors": [
            {"color": "亮黄色", "hex": "#FFFF00", "effect": "活力鲜明"},
            {"color": "亮粉色", "hex": "#FF1493", "effect": "对比强烈"},
            {"color": "天蓝色", "hex": "#87CEEB", "effect": "清新优雅"},
            {"color": "纯白色", "hex": "#FFFFFF", "effect": "经典对比"},
            {"color": "亮橙色", "hex": "#FF4500", "effect": "活力四射"}
        ],
        "avoid_colors": [
            {"color": "深黑色", "hex": "#000000", "reason": "与肤色过于接近，缺乏层次感"},
            {"color": "深灰色", "hex": "#A9A9A9", "reason": "显得沉闷"}
        ],
        "neutral_colors": ["白色", "浅灰色", "米色", "金属色"]
    }
}


CLOTHING_LAYER_DATA = {
    "top": {
        "layer": 1,
        "types": ["T恤", "衬衫", "毛衣", "卫衣", "夹克", "西装外套", "大衣", "背心"],
        "pairing_rules": {
            "T恤": {
                "bottom": ["牛仔裤", "休闲裤", "运动裤", "短裤", "半身裙"],
                "outer": ["夹克", "西装外套", "大衣", "卫衣"],
                "style_match": ["casual", "street", "sports", "minimalist"]
            },
            "衬衫": {
                "bottom": ["西裤", "休闲裤", "牛仔裤", "半身裙"],
                "outer": ["西装外套", "夹克", "毛衣", "大衣"],
                "style_match": ["business", "elegant", "casual", "minimalist"]
            },
            "毛衣": {
                "bottom": ["牛仔裤", "休闲裤", "西裤", "半身裙"],
                "outer": ["夹克", "大衣", "西装外套"],
                "style_match": ["casual", "elegant", "minimalist", "bohemian"]
            },
            "卫衣": {
                "bottom": ["运动裤", "牛仔裤", "休闲裤", "短裤"],
                "outer": ["夹克", "大衣"],
                "style_match": ["street", "sports", "casual"]
            },
            "夹克": {
                "bottom": ["牛仔裤", "休闲裤", "西裤", "半身裙"],
                "inner": ["T恤", "衬衫", "毛衣", "卫衣"],
                "style_match": ["casual", "street", "business", "minimalist"]
            },
            "西装外套": {
                "bottom": ["西裤", "半身裙", "牛仔裤", "休闲裤"],
                "inner": ["衬衫", "T恤", "毛衣"],
                "style_match": ["business", "elegant", "casual"]
            },
            "大衣": {
                "bottom": ["牛仔裤", "休闲裤", "西裤", "半身裙", "连衣裙"],
                "inner": ["毛衣", "衬衫", "卫衣", "西装外套", "夹克"],
                "style_match": ["elegant", "minimalist", "casual", "business"]
            }
        }
    },
    "bottom": {
        "layer": 2,
        "types": ["牛仔裤", "休闲裤", "西裤", "运动裤", "短裤", "半身裙", "连衣裙"],
        "pairing_rules": {
            "牛仔裤": {
                "top": ["T恤", "衬衫", "毛衣", "卫衣", "夹克", "西装外套", "大衣"],
                "style_match": ["casual", "street", "business", "minimalist"]
            },
            "休闲裤": {
                "top": ["T恤", "衬衫", "毛衣", "卫衣", "夹克", "西装外套", "大衣"],
                "style_match": ["casual", "business", "minimalist"]
            },
            "西裤": {
                "top": ["衬衫", "毛衣", "西装外套", "夹克", "大衣"],
                "style_match": ["business", "elegant", "minimalist"]
            },
            "运动裤": {
                "top": ["T恤", "卫衣", "夹克", "大衣"],
                "style_match": ["sports", "street", "casual"]
            },
            "短裤": {
                "top": ["T恤", "衬衫", "卫衣", "夹克"],
                "style_match": ["casual", "sports", "street"]
            },
            "半身裙": {
                "top": ["T恤", "衬衫", "毛衣", "卫衣", "西装外套", "夹克", "大衣"],
                "style_match": ["elegant", "casual", "business", "bohemian"]
            },
            "连衣裙": {
                "outer": ["夹克", "西装外套", "大衣", "毛衣"],
                "style_match": ["elegant", "casual", "business", "bohemian"]
            }
        }
    },
    "outerwear": {
        "layer": 3,
        "types": ["夹克", "西装外套", "大衣", "风衣", "羽绒服"],
        "seasonal": {
            "夹克": ["春季", "秋季", "夏季"],
            "西装外套": ["四季"],
            "大衣": ["冬季", "秋季"],
            "风衣": ["春季", "秋季"],
            "羽绒服": ["冬季"]
        }
    }
}


COLOR_COMBINATION_RULES = {
    "monochromatic": {
        "description": "单色系搭配",
        "rule": "同一色系不同深浅搭配",
        "suitability": "适合所有场合，经典优雅",
        "examples": [
            {"main": "深蓝色", "accent": "浅蓝色"},
            {"main": "深灰色", "accent": "浅灰色"},
            {"main": "深棕色", "accent": "米色"}
        ]
    },
    "complementary": {
        "description": "互补色搭配",
        "rule": "色轮上相对的颜色搭配",
        "suitability": "适合派对、休闲场合，鲜明对比",
        "examples": [
            {"main": "蓝色", "accent": "橙色"},
            {"main": "红色", "accent": "绿色"},
            {"main": "紫色", "accent": "黄色"}
        ]
    },
    "analogous": {
        "description": "邻近色搭配",
        "rule": "色轮上相邻的颜色搭配",
        "suitability": "适合日常、休闲场合，和谐自然",
        "examples": [
            {"main": "蓝色", "accent": "紫色"},
            {"main": "红色", "accent": "橙色"},
            {"main": "绿色", "accent": "黄色"}
        ]
    },
    "triadic": {
        "description": "三色搭配",
        "rule": "色轮上均匀分布的三种颜色",
        "suitability": "适合创意场合，活泼有趣",
        "examples": [
            {"main": "红色", "accent1": "黄色", "accent2": "蓝色"},
            {"main": "橙色", "accent1": "绿色", "accent2": "紫色"}
        ]
    },
    "neutral_plus_one": {
        "description": "中性色+亮点",
        "rule": "黑白灰等中性色为主，搭配一个亮点颜色",
        "suitability": "适合所有场合，经典百搭",
        "examples": [
            {"neutral": "黑色", "accent": "红色"},
            {"neutral": "白色", "accent": "蓝色"},
            {"neutral": "灰色", "accent": "黄色"}
        ]
    }
}


SEASONAL_FABRIC_GUIDE = {
    "春季": {
        "description": "温暖多变的季节",
        "recommended_fabrics": ["棉麻混纺", "薄针织", "天丝", "雪纺", "薄牛仔"],
        "avoid_fabrics": ["厚羊毛", "羽绒", "厚重毛呢"],
        "style_tips": "轻薄透气，层次搭配应对温差"
    },
    "夏季": {
        "description": "炎热潮湿的季节",
        "recommended_fabrics": ["纯棉", "亚麻", "天丝", "雪纺", "真丝", "莫代尔"],
        "avoid_fabrics": ["合成纤维", "厚针织", "羊毛"],
        "style_tips": "透气舒适，浅色系为主"
    },
    "秋季": {
        "description": "凉爽干燥的季节",
        "recommended_fabrics": ["厚牛仔", "灯芯绒", "厚针织", "羊毛混纺", "皮革", "麂皮"],
        "avoid_fabrics": ["超薄雪纺", "网眼"],
        "style_tips": "温暖质感，大地色系"
    },
    "冬季": {
        "description": "寒冷干燥的季节",
        "recommended_fabrics": ["羊毛", "羊绒", "厚针织", "毛呢", "羽绒", "皮革", "羊羔绒"],
        "avoid_fabrics": ["超薄面料", "透气网眼"],
        "style_tips": "保暖为主，深色系增加温暖感"
    }
}


OCCASION_STYLE_GUIDE = {
    "日常休闲": {
        "styles": ["casual", "street", "minimalist"],
        "key_pieces": ["牛仔裤", "T恤", "卫衣", "夹克", "运动鞋"],
        "colors": ["白色", "黑色", "灰色", "牛仔蓝", "大地色"],
        "accessories": ["棒球帽", "帆布包", "运动鞋", "时尚手表"]
    },
    "职场办公": {
        "styles": ["business", "elegant", "minimalist"],
        "key_pieces": ["西装", "衬衫", "西裤", "半身裙", "高跟鞋", "皮鞋"],
        "colors": ["白色", "黑色", "灰色", "藏蓝色", "驼色", "米色"],
        "accessories": ["公文包", "简约手表", "丝巾", "精致耳环"]
    },
    "商务会议": {
        "styles": ["business", "elegant"],
        "key_pieces": ["西装套装", "衬衫", "领带", "正装鞋"],
        "colors": ["黑色", "藏蓝色", "深灰色", "白色"],
        "accessories": ["公文包", "简约手表", "精致领带夹"]
    },
    "约会派对": {
        "styles": ["elegant", "street", "bohemian"],
        "key_pieces": ["连衣裙", "精致上衣", "时尚裤子", "高跟鞋"],
        "colors": ["黑色", "红色", "粉色", "金属色", "柔色系"],
        "accessories": ["时尚手包", "精致首饰", "高跟鞋", "时尚腰带"]
    },
    "运动健身": {
        "styles": ["sports"],
        "key_pieces": ["运动服", "运动鞋", "运动袜", "运动内衣"],
        "colors": ["黑色", "灰色", "藏蓝色", "荧光色"],
        "accessories": ["运动包", "运动手表", "头带", "护具"]
    },
    "婚礼宴会": {
        "styles": ["elegant", "minimalist"],
        "key_pieces": ["礼服", "正装套装", "高跟鞋", "皮鞋"],
        "colors": ["黑色", "藏蓝色", "灰色", "柔粉色", "米色", "白色(非新娘)"],
        "accessories": ["晚装手包", "精致首饰", "高跟鞋", "丝巾"]
    },
    "旅行度假": {
        "styles": ["casual", "bohemian", "street"],
        "key_pieces": ["舒适服装", "防晒外套", "休闲鞋", "连衣裙"],
        "colors": ["白色", "浅色系", "鲜艳色", "印花"],
        "accessories": ["太阳镜", "帽子", "背包", "舒适鞋", "防晒用品"]
    }
}


class VirtualTryOnService:
    
    def __init__(self):
        self.body_type_data = BODY_TYPE_DATA
        self.skin_tone_data = SKIN_TONE_COLOR_MATCHING
        self.clothing_layer_data = CLOTHING_LAYER_DATA
        self.color_rules = COLOR_COMBINATION_RULES
        self.seasonal_guide = SEASONAL_FABRIC_GUIDE
        self.occasion_guide = OCCASION_STYLE_GUIDE
    
    async def generate_virtual_try_on(
        self,
        creative_concept: Dict[str, Any],
        pattern_info: Dict[str, Any],
        user_config: Optional[VirtualTryOnConfig] = None
    ) -> Dict[str, Any]:
        config = user_config or VirtualTryOnConfig()
        
        style = creative_concept.get("style", "极简主义")
        color_scheme = creative_concept.get("color_scheme", {})
        silhouette = creative_concept.get("silhouette", "简约直筒")
        fabric = pattern_info.get("fabric", "纯棉")
        sizes = pattern_info.get("sizes", {})
        
        clothing_items = self._create_clothing_items(creative_concept, pattern_info)
        
        outfit_combinations = self._generate_outfit_combinations(clothing_items, style, color_scheme)
        
        body_type_analysis = self._analyze_body_type(config.body_type, style)
        
        skin_tone_analysis = self._analyze_skin_tone(config.skin_tone, color_scheme)
        
        fit_analysis = self._analyze_fit(silhouette, config.fit_preference, config.body_type)
        
        visual_description = self._generate_visual_description(
            clothing_items,
            outfit_combinations,
            body_type_analysis,
            skin_tone_analysis,
            fit_analysis,
            style,
            color_scheme
        )
        
        styling_tips = self._generate_styling_tips(
            style,
            color_scheme,
            config.body_type,
            fabric
        )
        
        return {
            "config": {
                "body_type": config.body_type.value,
                "skin_tone": config.skin_tone.value,
                "height_cm": config.height_cm,
                "weight_kg": config.weight_kg,
                "gender": config.gender,
                "fit_preference": config.fit_preference.value
            },
            "clothing_items": [
                {
                    "id": item.id,
                    "name": item.name,
                    "type": item.clothing_type,
                    "color": item.color,
                    "pattern": item.pattern,
                    "fabric": item.fabric,
                    "style": item.style,
                    "size": item.size,
                    "fit": item.fit.value,
                    "description": item.description
                }
                for item in clothing_items
            ],
            "outfit_combinations": [
                {
                    "id": oc.id,
                    "name": oc.name,
                    "style": oc.style.value,
                    "items": [item.id for item in oc.items],
                    "accessories": oc.accessories,
                    "total_color_count": oc.total_color_count,
                    "is_monochromatic": oc.is_monochromatic,
                    "description": oc.description,
                    "suitable_occasions": oc.suitable_occasions,
                    "season": oc.season
                }
                for oc in outfit_combinations
            ],
            "body_type_analysis": body_type_analysis,
            "skin_tone_analysis": skin_tone_analysis,
            "fit_analysis": fit_analysis,
            "visual_description": visual_description,
            "styling_tips": styling_tips,
            "style_reference": self._get_style_reference(style)
        }
    
    def _create_clothing_items(
        self,
        creative_concept: Dict[str, Any],
        pattern_info: Dict[str, Any]
    ) -> List[ClothingItem]:
        items = []
        
        style = creative_concept.get("style", "极简主义")
        color_scheme = creative_concept.get("color_scheme", {})
        primary_color = color_scheme.get("primary_color", "白色")
        accent_color = color_scheme.get("accent_color", "黑色")
        neutral_color = color_scheme.get("neutral_color", "灰色")
        fabric = pattern_info.get("fabric", "纯棉")
        pattern_design = creative_concept.get("pattern", "纯色")
        silhouette = creative_concept.get("silhouette", "简约直筒")
        
        clothing_type = creative_concept.get("clothing_type", "上衣")
        
        fit_style = self._get_fit_style(silhouette)
        
        item = ClothingItem(
            id=str(uuid.uuid4())[:8],
            name=f"{style}风格{clothing_type}",
            clothing_type=clothing_type,
            color=primary_color,
            pattern=pattern_design,
            fabric=fabric,
            style=style,
            size="M",
            fit=fit_style,
            description=f"{style}风格设计，采用{silhouette}廓形，{primary_color}为主色调，{pattern_design}图案设计，{fabric}面料"
        )
        items.append(item)
        
        if "组合" in creative_concept.get("design_details", "") or creative_concept.get("include_bottom"):
            bottom_item = ClothingItem(
                id=str(uuid.uuid4())[:8],
                name=f"{style}风格下装",
                clothing_type="西裤" if style in ["优雅风", "极简主义"] else "牛仔裤",
                color=neutral_color,
                pattern="纯色",
                fabric="羊毛混纺" if style == "优雅风" else "牛仔",
                style=style,
                size="M",
                fit=fit_style,
                description=f"{style}风格下装，{neutral_color}，与上衣完美搭配"
            )
            items.append(bottom_item)
        
        return items
    
    def _get_fit_style(self, silhouette: str) -> FitStyle:
        fit_map = {
            "宽松廓形": FitStyle.OVERSIZED,
            "宽松版型": FitStyle.LOOSE,
            "简约直筒": FitStyle.REGULAR,
            "修身版型": FitStyle.SLIM_FIT,
            "贴身剪裁": FitStyle.FITTED,
            "紧身版型": FitStyle.BODYCON,
            "H型廓形": FitStyle.REGULAR,
            "X型廓形": FitStyle.FITTED,
            "A字型": FitStyle.REGULAR
        }
        return fit_map.get(silhouette, FitStyle.REGULAR)
    
    def _generate_outfit_combinations(
        self,
        items: List[ClothingItem],
        style: str,
        color_scheme: Dict[str, Any]
    ) -> List[OutfitCombination]:
        combinations = []
        
        outfit_style = self._map_style_to_outfit_style(style)
        
        main_item = items[0] if items else None
        if not main_item:
            return combinations
        
        basic_combo = OutfitCombination(
            id=str(uuid.uuid4())[:8],
            name="基础单品搭配",
            style=outfit_style,
            items=[main_item],
            accessories=[
                {"type": "手表", "style": "简约风格", "color": "银色/金色"},
                {"type": "鞋子", "style": "百搭款", "color": "白色/黑色"}
            ],
            total_color_count=2,
            is_monochromatic=False,
            description=f"{style}风格基础单品，可单独穿着或作为内搭",
            suitable_occasions=self._get_suitable_occasions(style),
            season="四季"
        )
        combinations.append(basic_combo)
        
        if len(items) >= 2:
            complete_combo = OutfitCombination(
                id=str(uuid.uuid4())[:8],
                name="完整套装",
                style=outfit_style,
                items=items,
                accessories=[
                    {"type": "手表", "style": "简约风格", "color": "银色/金色"},
                    {"type": "包包", "style": "简约手袋", "color": "黑色/棕色"},
                    {"type": "鞋子", "style": "正装鞋", "color": "黑色/棕色"}
                ],
                total_color_count=3,
                is_monochromatic=False,
                description=f"完整的{style}风格套装，上下装完美搭配",
                suitable_occasions=self._get_suitable_occasions(style),
                season="四季"
            )
            combinations.append(complete_combo)
        
        layered_combo = OutfitCombination(
            id=str(uuid.uuid4())[:8],
            name="层次穿搭",
            style=outfit_style,
            items=items,
            accessories=[
                {"type": "外套", "style": "简约外套", "color": "黑色/灰色/驼色"},
                {"type": "围巾", "style": "简约围巾", "color": "同色系"},
                {"type": "鞋子", "style": "靴子/皮鞋", "color": "黑色/棕色"}
            ],
            total_color_count=4,
            is_monochromatic=False,
            description=f"多层次穿搭，适合气温变化的季节",
            suitable_occasions=self._get_suitable_occasions(style),
            season="春秋"
        )
        combinations.append(layered_combo)
        
        return combinations
    
    def _map_style_to_outfit_style(self, style: str) -> OutfitStyle:
        style_map = {
            "极简主义": OutfitStyle.MINIMALIST,
            "街头风": OutfitStyle.STREET,
            "优雅风": OutfitStyle.ELEGANT,
            "运动风": OutfitStyle.SPORTS,
            "复古风": OutfitStyle.RETRO,
            "波西米亚": OutfitStyle.BOHEMIAN,
            "商务风": OutfitStyle.BUSINESS,
            "休闲风": OutfitStyle.CASUAL
        }
        return style_map.get(style, OutfitStyle.CASUAL)
    
    def _get_suitable_occasions(self, style: str) -> List[str]:
        occasion_map = {
            "极简主义": ["日常休闲", "职场办公", "商务会议", "约会派对"],
            "街头风": ["日常休闲", "运动健身", "旅行度假"],
            "优雅风": ["职场办公", "商务会议", "约会派对", "婚礼宴会"],
            "运动风": ["运动健身", "日常休闲", "旅行度假"],
            "复古风": ["日常休闲", "约会派对"],
            "波西米亚": ["日常休闲", "旅行度假", "约会派对"],
            "商务风": ["职场办公", "商务会议", "婚礼宴会"],
            "休闲风": ["日常休闲", "旅行度假"]
        }
        return occasion_map.get(style, ["日常休闲"])
    
    def _analyze_body_type(
        self,
        body_type: BodyType,
        style: str
    ) -> Dict[str, Any]:
        data = self.body_type_data.get(body_type, self.body_type_data[BodyType.NORMAL])
        
        style_specific = self._get_style_body_type_advice(style, body_type)
        
        return {
            "body_type": body_type.value,
            "description": data["description"],
            "characteristics": data["characteristics"],
            "height_range": data["height_range"],
            "weight_range": data["weight_range"],
            "recommended_styles": data["recommended_styles"],
            "avoid_styles": data["avoid_styles"],
            "style_specific_advice": style_specific
        }
    
    def _get_style_body_type_advice(self, style: str, body_type: BodyType) -> Dict[str, Any]:
        advice = {
            "极简主义": {
                BodyType.SLIM: "选择有结构感的设计，增加体积感，避免过于贴身",
                BodyType.NORMAL: "完美适配极简风格，任何版型都能很好驾驭",
                BodyType.ATHLETIC: "选择宽松版型，避免过于贴身凸显肌肉线条",
                BodyType.CURVY: "选择能突出腰线的设计，A字版型很适合",
                BodyType.PETITE: "选择高腰设计，拉长比例，避免过长款式",
                BodyType.PLUS_SIZE: "选择简洁线条，避免过多装饰，强调比例"
            },
            "街头风": {
                BodyType.SLIM: "oversized风格很适合，可以增加层次感",
                BodyType.NORMAL: "完美适配街头风格，可尝试各种版型",
                BodyType.ATHLETIC: "运动街头风很适合，凸显身材优势",
                BodyType.CURVY: "选择oversized上装+修身下装的搭配",
                BodyType.PETITE: "选择恰到好处的oversized，避免过于宽大",
                BodyType.PLUS_SIZE: "选择oversized风格，时尚又舒适"
            },
            "优雅风": {
                BodyType.SLIM: "选择有腰线设计的款式，增加曲线感",
                BodyType.NORMAL: "完美适配优雅风格，强调腰线设计",
                BodyType.ATHLETIC: "选择柔软面料，弱化肌肉线条",
                BodyType.CURVY: "选择能突出曲线的设计，包裹式连衣裙很适合",
                BodyType.PETITE: "选择简洁线条，避免过多装饰，拉长比例",
                BodyType.PLUS_SIZE: "选择A字版型，强调腰线，避免过于紧身"
            }
        }
        
        style_advice = advice.get(style, advice.get("极简主义", {}))
        return {
            "specific_tip": style_advice.get(body_type, "根据个人喜好选择适合的版型")
        }
    
    def _analyze_skin_tone(
        self,
        skin_tone: SkinTone,
        color_scheme: Dict[str, Any]
    ) -> Dict[str, Any]:
        data = self.skin_tone_data.get(skin_tone, self.skin_tone_data[SkinTone.MEDIUM])
        
        primary_color = color_scheme.get("primary_color", "")
        accent_color = color_scheme.get("accent_color", "")
        
        color_match_analysis = self._analyze_color_match(
            skin_tone,
            primary_color,
            accent_color
        )
        
        return {
            "skin_tone": skin_tone.value,
            "description": data["description"],
            "best_colors": data["best_colors"],
            "avoid_colors": data["avoid_colors"],
            "neutral_colors": data["neutral_colors"],
            "color_match_analysis": color_match_analysis
        }
    
    def _analyze_color_match(
        self,
        skin_tone: SkinTone,
        primary_color: str,
        accent_color: str
    ) -> Dict[str, Any]:
        data = self.skin_tone_data.get(skin_tone, self.skin_tone_data[SkinTone.MEDIUM])
        
        best_color_names = [c["color"] for c in data["best_colors"]]
        avoid_color_names = [c["color"] for c in data["avoid_colors"]]
        
        primary_match = "匹配" if self._color_in_list(primary_color, best_color_names) else (
            "需注意" if self._color_in_list(primary_color, avoid_color_names) else "一般"
        )
        accent_match = "匹配" if self._color_in_list(accent_color, best_color_names) else (
            "需注意" if self._color_in_list(accent_color, avoid_color_names) else "一般"
        )
        
        return {
            "primary_color_match": {
                "color": primary_color,
                "match_level": primary_match,
                "tip": self._get_color_tip(primary_color, best_color_names, avoid_color_names)
            },
            "accent_color_match": {
                "color": accent_color,
                "match_level": accent_match,
                "tip": self._get_color_tip(accent_color, best_color_names, avoid_color_names)
            }
        }
    
    def _color_in_list(self, color: str, color_list: List[str]) -> bool:
        if not color:
            return False
        for c in color_list:
            if color in c or c in color:
                return True
        return False
    
    def _get_color_tip(self, color: str, best_colors: List[str], avoid_colors: List[str]) -> str:
        if not color:
            return "请选择具体颜色"
        
        if self._color_in_list(color, best_colors):
            return f"{color}与您的肤色非常匹配，能很好地衬托气色"
        elif self._color_in_list(color, avoid_colors):
            return f"{color}可能与您的肤色不太协调，建议作为小面积点缀或更换颜色"
        else:
            return f"{color}作为中性选择，可以搭配使用"
    
    def _analyze_fit(
        self,
        silhouette: str,
        fit_preference: FitStyle,
        body_type: BodyType
    ) -> Dict[str, Any]:
        fit_desc = {
            FitStyle.LOOSE: "宽松版型，舒适自在，适合休闲场合",
            FitStyle.OVERSIZED: "廓形设计，时尚感强，适合街头风格",
            FitStyle.REGULAR: "标准版型，经典百搭，适合大多数场合",
            FitStyle.SLIM_FIT: "修身版型，凸显身材，适合正式场合",
            FitStyle.FITTED: "贴身剪裁，展现曲线，适合优雅风格",
            FitStyle.BODYCON: "紧身版型，性感时尚，适合派对场合"
        }
        
        body_type_fit = self.body_type_data.get(body_type, self.body_type_data[BodyType.NORMAL])
        
        is_recommended = fit_preference.value in body_type_fit.get("recommended_styles", [])
        is_avoided = fit_preference.value in body_type_fit.get("avoid_styles", [])
        
        return {
            "silhouette": silhouette,
            "fit_preference": fit_preference.value,
            "fit_description": fit_desc.get(fit_preference, ""),
            "is_recommended_for_body_type": is_recommended,
            "is_avoided_for_body_type": is_avoided,
            "recommended_fits": body_type_fit.get("recommended_styles", []),
            "avoid_fits": body_type_fit.get("avoid_styles", [])
        }
    
    def _generate_visual_description(
        self,
        clothing_items: List[ClothingItem],
        outfit_combinations: List[OutfitCombination],
        body_type_analysis: Dict[str, Any],
        skin_tone_analysis: Dict[str, Any],
        fit_analysis: Dict[str, Any],
        style: str,
        color_scheme: Dict[str, Any]
    ) -> str:
        if not clothing_items:
            return "暂无服装数据"
        
        main_item = clothing_items[0]
        primary_color = color_scheme.get("primary_color", "白色")
        accent_color = color_scheme.get("accent_color", "黑色")
        
        description_parts = []
        
        description_parts.append(f"【整体风格】{style}")
        description_parts.append(f"")
        
        description_parts.append(f"【服装主体】")
        for item in clothing_items:
            description_parts.append(f"- {item.name}")
            description_parts.append(f"  类型: {item.clothing_type}")
            description_parts.append(f"  颜色: {item.color}")
            description_parts.append(f"  图案: {item.pattern}")
            description_parts.append(f"  面料: {item.fabric}")
            description_parts.append(f"  版型: {item.fit.value}")
            description_parts.append(f"  描述: {item.description}")
        description_parts.append(f"")
        
        description_parts.append(f"【色彩搭配】")
        description_parts.append(f"- 主色调: {primary_color}")
        description_parts.append(f"- 强调色: {accent_color}")
        description_parts.append(f"- 中性色: {color_scheme.get('neutral_color', '灰色')}")
        description_parts.append(f"")
        
        description_parts.append(f"【体型适配】")
        description_parts.append(f"- 体型类型: {body_type_analysis.get('body_type')}")
        description_parts.append(f"- 特点: {body_type_analysis.get('characteristics')}")
        description_parts.append(f"- 推荐版型: {', '.join(body_type_analysis.get('recommended_styles', []))}")
        specific_advice = body_type_analysis.get('style_specific_advice', {}).get('specific_tip', '')
        if specific_advice:
            description_parts.append(f"- 风格建议: {specific_advice}")
        description_parts.append(f"")
        
        description_parts.append(f"【肤色分析】")
        description_parts.append(f"- 肤色类型: {skin_tone_analysis.get('skin_tone')}")
        primary_match = skin_tone_analysis.get('color_match_analysis', {}).get('primary_color_match', {})
        description_parts.append(f"- 主色匹配: {primary_match.get('match_level', '一般')}")
        description_parts.append(f"- 推荐颜色: {', '.join([c['color'] for c in skin_tone_analysis.get('best_colors', [])[:3]])}")
        description_parts.append(f"")
        
        description_parts.append(f"【搭配方案】")
        for combo in outfit_combinations:
            description_parts.append(f"\n【{combo.name}】")
            description_parts.append(f"- 风格: {combo.style}")
            description_parts.append(f"- 颜色数量: {combo.total_color_count}色")
            description_parts.append(f"- 适合场合: {', '.join(combo.suitable_occasions)}")
            description_parts.append(f"- 季节: {combo.season}")
            description_parts.append(f"- 配饰建议:")
            for acc in combo.accessories:
                description_parts.append(f"  * {acc.get('type')}: {acc.get('style')} ({acc.get('color')})")
            description_parts.append(f"- 描述: {combo.description}")
        
        return "\n".join(description_parts)
    
    def _generate_styling_tips(
        self,
        style: str,
        color_scheme: Dict[str, Any],
        body_type: BodyType,
        fabric: str
    ) -> Dict[str, Any]:
        tips = {
            "general_tips": self._get_general_styling_tips(style),
            "color_tips": self._get_color_tips(color_scheme),
            "body_type_tips": self._get_body_type_tips(body_type, style),
            "fabric_tips": self._get_fabric_tips(fabric),
            "accessory_tips": self._get_accessory_tips(style),
            "seasonal_tips": self._get_seasonal_tips(fabric)
        }
        return tips
    
    def _get_general_styling_tips(self, style: str) -> List[str]:
        style_tips = {
            "极简主义": [
                "选择高品质面料，简约但不简单",
                "颜色以黑白灰米为主，最多2-3色",
                "款式简洁，线条利落",
                "注重细节处理，如车线、纽扣",
                "搭配简约配饰，如金属手表、简约项链"
            ],
            "街头风": [
                "可以大胆混搭不同风格",
                "oversized是关键，但注意比例",
                "可以尝试叠穿，增加层次感",
                "配饰可以夸张一些，如链饰、帽子",
                "鞋子选择运动鞋或靴子"
            ],
            "优雅风": [
                "选择合身的版型，凸显曲线",
                "颜色以低饱和度为主",
                "面料选择真丝、羊毛等高品质面料",
                "配饰精致但不过量",
                "鞋子选择高跟鞋或精致平底鞋"
            ],
            "运动风": [
                "选择功能性面料",
                "颜色可以选择撞色或荧光色",
                "款式宽松舒适",
                "搭配运动鞋或休闲鞋",
                "可以选择运动品牌单品"
            ],
            "复古风": [
                "选择经典版型，如A字裙、喇叭裤",
                "颜色选择复古色调，如酒红、墨绿",
                "面料选择灯芯绒、牛仔等",
                "配饰选择复古风格，如猫眼眼镜、丝巾",
                "可以混搭现代单品"
            ]
        }
        return style_tips.get(style, style_tips["极简主义"])
    
    def _get_color_tips(self, color_scheme: Dict[str, Any]) -> List[str]:
        primary = color_scheme.get("primary_color", "")
        accent = color_scheme.get("accent_color", "")
        neutral = color_scheme.get("neutral_color", "")
        
        tips = []
        
        if primary and accent:
            tips.append(f"主色调{primary}与强调色{accent}形成对比，增强视觉效果")
        elif primary:
            tips.append(f"以{primary}为主色调，搭配同色系不同深浅")
        
        if neutral:
            tips.append(f"{neutral}作为中性色，可用于上下装或配饰，平衡整体色彩")
        
        tips.append("遵循三色原则：全身颜色不超过3种")
        tips.append("如果不确定，选择同色系不同深浅的搭配")
        tips.append("黑白灰是万能中性色，可以搭配任何颜色")
        
        return tips
    
    def _get_body_type_tips(self, body_type: BodyType, style: str) -> List[str]:
        data = self.body_type_data.get(body_type, self.body_type_data[BodyType.NORMAL])
        
        tips = []
        
        if data.get("recommended_styles"):
            tips.append(f"推荐版型: {', '.join(data['recommended_styles'])}")
        
        if data.get("avoid_styles"):
            tips.append(f"避免版型: {', '.join(data['avoid_styles'])}")
        
        style_specific = self._get_style_body_type_advice(style, body_type)
        if style_specific.get("specific_tip"):
            tips.append(f"风格建议: {style_specific['specific_tip']}")
        
        if body_type == BodyType.PETITE:
            tips.append("选择高腰设计，拉长腿部比例")
            tips.append("避免过长的上衣或外套")
        elif body_type == BodyType.PLUS_SIZE:
            tips.append("选择垂坠感好的面料")
            tips.append("强调腰线，优化比例")
        elif body_type == BodyType.SLIM:
            tips.append("选择有结构感的面料增加体积感")
            tips.append("可以选择层次搭配")
        elif body_type == BodyType.CURVY:
            tips.append("选择能突出腰线的设计")
            tips.append("A字版型很适合")
        elif body_type == BodyType.ATHLETIC:
            tips.append("选择柔软面料弱化肌肉线条")
            tips.append("避免过于贴身的款式")
        
        return tips
    
    def _get_fabric_tips(self, fabric: str) -> List[str]:
        tips = []
        
        fabric_care = {
            "纯棉": "建议冷水机洗，避免长时间浸泡，低温熨烫",
            "亚麻": "冷水轻柔洗涤，悬挂晾干，可能需要熨烫",
            "丝绸": "建议干洗或手洗，避免阳光直射，低温熨烫",
            "羊毛": "建议干洗，避免机洗，平摊晾干",
            "牛仔布": "可以机洗，反面洗涤，避免频繁洗涤",
            "针织": "建议手洗或轻柔机洗，平摊晾干避免变形",
            "雪纺": "建议干洗，避免勾丝",
            "蕾丝": "建议干洗，小心护理",
            "聚酯纤维": "机洗方便，不易皱，适合日常",
            "尼龙": "机洗方便，耐磨，适合运动装"
        }
        
        care = fabric_care.get(fabric)
        if care:
            tips.append(f"{fabric}护理建议: {care}")
        
        if fabric in ["亚麻", "雪纺", "丝绸"]:
            tips.append(f"{fabric}适合春夏穿着，透气舒适")
        elif fabric in ["羊毛", "羊绒", "厚针织"]:
            tips.append(f"{fabric}适合秋冬穿着，保暖性好")
        elif fabric in ["纯棉", "聚酯纤维", "牛仔布"]:
            tips.append(f"{fabric}四季皆宜，实用性强")
        
        return tips
    
    def _get_accessory_tips(self, style: str) -> List[str]:
        accessory_tips = {
            "极简主义": [
                "配饰选择简约设计，如金属手表、细项链",
                "颜色以金银黑为主",
                "避免过于复杂的设计",
                "数量要少，1-2件即可"
            ],
            "街头风": [
                "可以选择夸张配饰，如链饰、宽腰带",
                "帽子是街头风格的关键单品",
                "可以混搭多种材质",
                "数量可以多一些，体现层次感"
            ],
            "优雅风": [
                "选择精致配饰，如珍珠、小颗钻石",
                "丝巾是优雅风格的经典配饰",
                "手包选择精致小巧的款式",
                "数量适中，体现品位"
            ],
            "运动风": [
                "选择运动配饰，如运动手表、头带",
                "颜色可以鲜艳一些",
                "功能优先，兼顾美观",
                "背包选择运动风格"
            ],
            "复古风": [
                "选择复古风格配饰，如猫眼眼镜、丝巾",
                "可以选择古董或二手配饰",
                "颜色选择复古色调",
                "与整体风格协调"
            ]
        }
        return accessory_tips.get(style, accessory_tips["极简主义"])
    
    def _get_seasonal_tips(self, fabric: str) -> List[str]:
        tips = []
        
        fabric_season = {
            "纯棉": "四季皆宜，夏季选择薄款，冬季选择厚款",
            "亚麻": "春夏首选，透气凉爽",
            "丝绸": "春夏穿着，优雅舒适",
            "羊毛": "秋冬保暖首选",
            "牛仔布": "四季皆宜，冬季可加内衬",
            "针织": "春秋穿着，保暖舒适",
            "雪纺": "春夏穿着，轻盈飘逸",
            "蕾丝": "春夏穿着，精致优雅",
            "聚酯纤维": "四季皆宜，实用耐磨",
            "尼龙": "四季皆宜，适合运动"
        }
        
        season = fabric_season.get(fabric)
        if season:
            tips.append(f"{fabric}季节建议: {season}")
        
        tips.append("春秋季节建议层次穿搭，应对温差")
        tips.append("夏季选择透气面料，颜色以浅色系为主")
        tips.append("冬季选择保暖面料，颜色以深色系为主")
        
        return tips
    
    def _get_style_reference(self, style: str) -> Dict[str, Any]:
        style_reference = {
            "极简主义": {
                "description": "极简主义风格追求简约、实用、高品质",
                "key_elements": ["简洁线条", "高品质面料", "中性色彩", "无多余装饰"],
                "representative_brands": ["The Row", "COS", "Jil Sander", "Everlane"],
                "style_icons": ["Victoria Beckham", "Angelina Jolie", "Michelle Obama"],
                "fashion_shows": ["巴黎时装周", "米兰时装周 - 极简主义趋势"]
            },
            "街头风": {
                "description": "街头风源自街头文化，追求个性、舒适、时尚",
                "key_elements": ["oversized", "层次感", "混搭", "运动元素"],
                "representative_brands": ["Supreme", "Off-White", "Palace", "Stussy"],
                "style_icons": ["Kanye West", "Rihanna", "Justin Bieber", "G-Dragon"],
                "fashion_shows": ["纽约时装周 - 街头风格", "东京时装周"]
            },
            "优雅风": {
                "description": "优雅风格追求精致、典雅、女性化",
                "key_elements": ["合身版型", "高品质面料", "精致细节", "柔和色彩"],
                "representative_brands": ["Chanel", "Dior", "Valentino", "Oscar de la Renta"],
                "style_icons": ["Audrey Hepburn", "Grace Kelly", "Kate Middleton"],
                "fashion_shows": ["巴黎高级定制时装周", "米兰时装周"]
            },
            "运动风": {
                "description": "运动风格结合运动功能与时尚感",
                "key_elements": ["功能性面料", "舒适版型", "运动元素", "亮色点缀"],
                "representative_brands": ["Nike", "Adidas", "Lululemon", "Under Armour"],
                "style_icons": ["Gigi Hadid", "Bella Hadid", "Hailey Bieber"],
                "fashion_shows": ["运动品牌发布会", "纽约时装周 - 运动时尚"]
            },
            "复古风": {
                "description": "复古风格借鉴过去年代的时尚元素",
                "key_elements": ["经典版型", "复古色彩", "复古面料", "怀旧配饰"],
                "representative_brands": ["Gucci", "Prada", "Miu Miu", "Marc Jacobs"],
                "style_icons": ["Taylor Swift", "Zooey Deschanel", "Dita Von Teese"],
                "fashion_shows": ["复古主题时装展", "巴黎时装周 - 复古趋势"]
            }
        }
        
        return style_reference.get(style, style_reference["极简主义"])
    
    async def generate_styling_suggestions(
        self,
        clothing_items: List[Dict[str, Any]],
        user_config: VirtualTryOnConfig,
        occasion: str = "日常休闲"
    ) -> Dict[str, Any]:
        occasion_data = self.occasion_guide.get(occasion, self.occasion_guide["日常休闲"])
        
        suggestions = {
            "occasion": occasion,
            "occasion_guide": occasion_data,
            "recommended_styles": occasion_data["styles"],
            "key_pieces": occasion_data["key_pieces"],
            "recommended_colors": occasion_data["colors"],
            "accessory_suggestions": occasion_data["accessories"],
            "outfit_suggestions": []
        }
        
        for style in occasion_data["styles"]:
            outfit = {
                "style": style,
                "top": self._suggest_top(style, occasion),
                "bottom": self._suggest_bottom(style, occasion),
                "outerwear": self._suggest_outerwear(style, occasion),
                "accessories": self._suggest_accessories(style, occasion),
                "shoes": self._suggest_shoes(style, occasion),
                "color_scheme": self._suggest_color_scheme(style, occasion),
                "tips": self._get_occasion_tips(occasion)
            }
            suggestions["outfit_suggestions"].append(outfit)
        
        return suggestions
    
    def _suggest_top(self, style: str, occasion: str) -> str:
        suggestions = {
            "casual": "T恤、卫衣、休闲衬衫",
            "business": "正装衬衫、针织衫",
            "street": "oversizedT恤、卫衣、连帽衫",
            "elegant": "真丝衬衫、针织上衣、精致上衣",
            "sports": "运动T恤、速干衣",
            "bohemian": "印花上衣、宽松上衣",
            "minimalist": "简约T恤、简洁衬衫",
            "retro": "复古衬衫、印花上衣"
        }
        return suggestions.get(style, "简约上衣")
    
    def _suggest_bottom(self, style: str, occasion: str) -> str:
        suggestions = {
            "casual": "牛仔裤、休闲裤、短裤",
            "business": "西裤、半身裙",
            "street": "运动裤、工装裤、牛仔裤",
            "elegant": "半身裙、西裤、阔腿裤",
            "sports": "运动裤、运动短裤",
            "bohemian": "长裙、阔腿裤",
            "minimalist": "西裤、简约半身裙",
            "retro": "喇叭裤、A字裙、阔腿裤"
        }
        return suggestions.get(style, "简约下装")
    
    def _suggest_outerwear(self, style: str, occasion: str) -> str:
        suggestions = {
            "casual": "牛仔外套、休闲夹克",
            "business": "西装外套、大衣",
            "street": "棒球服、工装外套、皮衣",
            "elegant": "风衣、大衣、小西装",
            "sports": "运动外套、卫衣",
            "bohemian": "披肩、长款外套",
            "minimalist": "简约风衣、简洁大衣",
            "retro": "复古外套、皮夹克"
        }
        return suggestions.get(style, "简约外套")
    
    def _suggest_accessories(self, style: str, occasion: str) -> List[str]:
        suggestions = {
            "casual": ["帆布包", "棒球帽", "时尚手表", "简约项链"],
            "business": ["公文包", "简约手表", "丝巾", "精致耳环"],
            "street": ["链饰", "帽子", "腰包", "太阳镜"],
            "elegant": ["精致手包", "珍珠首饰", "丝巾", "高跟鞋"],
            "sports": ["运动包", "运动手表", "头带", "护具"],
            "bohemian": ["流苏包", "多层首饰", "帽子", "围巾"],
            "minimalist": ["简约手包", "金属手表", "细项链", "精致耳钉"],
            "retro": ["复古手包", "猫眼眼镜", "丝巾", "复古首饰"]
        }
        return suggestions.get(style, ["简约配饰"])
    
    def _suggest_shoes(self, style: str, occasion: str) -> str:
        suggestions = {
            "casual": "运动鞋、帆布鞋、休闲鞋",
            "business": "高跟鞋、皮鞋、简约单鞋",
            "street": "运动鞋、老爹鞋、靴子",
            "elegant": "高跟鞋、精致平底鞋",
            "sports": "运动鞋、跑鞋",
            "bohemian": "凉鞋、平底鞋、靴子",
            "minimalist": "简约高跟鞋、皮鞋",
            "retro": "复古高跟鞋、乐福鞋"
        }
        return suggestions.get(style, "简约鞋款")
    
    def _suggest_color_scheme(self, style: str, occasion: str) -> List[str]:
        suggestions = {
            "casual": ["白色", "黑色", "灰色", "牛仔蓝", "大地色"],
            "business": ["白色", "黑色", "灰色", "藏蓝色", "驼色"],
            "street": ["黑色", "白色", "灰色", "亮色", "印花"],
            "elegant": ["黑色", "柔粉色", "米色", "灰色", "藏蓝色"],
            "sports": ["黑色", "灰色", "藏蓝色", "荧光色"],
            "bohemian": ["大地色", "印花色", "柔色系", "金属色"],
            "minimalist": ["白色", "黑色", "灰色", "米色", "藏蓝色"],
            "retro": ["酒红", "墨绿", "土黄", "棕色", "复古印花"]
        }
        return suggestions.get(style, ["白色", "黑色", "灰色"])
    
    def _get_occasion_tips(self, occasion: str) -> List[str]:
        tips = {
            "日常休闲": [
                "舒适为主，兼顾时尚",
                "可以选择牛仔、棉麻等舒适面料",
                "鞋子选择运动鞋或休闲鞋",
                "配饰可以个性化一些"
            ],
            "职场办公": [
                "专业得体，避免过于暴露",
                "颜色以黑白灰藏蓝为主",
                "款式简洁大方",
                "配饰精致但不过分"
            ],
            "商务会议": [
                "选择西装套装，体现专业",
                "颜色以深色为主",
                "搭配正式鞋子",
                "携带公文包"
            ],
            "约会派对": [
                "可以选择稍微性感或甜美的款式",
                "颜色可以选择粉色、红色、金属色",
                "配饰可以精致一些",
                "鞋子选择高跟鞋或精致平底鞋"
            ],
            "运动健身": [
                "选择功能性面料",
                "款式宽松舒适",
                "鞋子选择专业运动鞋",
                "可以选择亮色增加活力"
            ],
            "婚礼宴会": [
                "选择礼服或正装",
                "避免白色(非新娘)",
                "配饰精致",
                "鞋子选择高跟鞋或皮鞋"
            ],
            "旅行度假": [
                "舒适为主，方便活动",
                "选择透气面料",
                "可以选择亮色或印花",
                "配饰选择实用型"
            ]
        }
        return tips.get(occasion, tips["日常休闲"])
    
    async def analyze_wardrobe(
        self,
        wardrobe_items: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        analysis = {
            "total_items": len(wardrobe_items),
            "by_category": {},
            "by_color": {},
            "by_style": {},
            "by_season": {},
            "combinations_possible": 0,
            "gaps": [],
            "recommendations": []
        }
        
        for item in wardrobe_items:
            category = item.get("category", "其他")
            color = item.get("color", "其他")
            style = item.get("style", "其他")
            season = item.get("season", "四季")
            
            analysis["by_category"][category] = analysis["by_category"].get(category, 0) + 1
            analysis["by_color"][color] = analysis["by_color"].get(color, 0) + 1
            analysis["by_style"][style] = analysis["by_style"].get(style, 0) + 1
            analysis["by_season"][season] = analysis["by_season"].get(season, 0) + 1
        
        tops = analysis["by_category"].get("上衣", 0)
        bottoms = analysis["by_category"].get("下装", 0)
        outerwear = analysis["by_category"].get("外套", 0)
        analysis["combinations_possible"] = tops * bottoms * (1 + outerwear * 0.5)
        
        if tops == 0:
            analysis["gaps"].append("缺少上衣")
        if bottoms == 0:
            analysis["gaps"].append("缺少下装")
        if outerwear == 0:
            analysis["gaps"].append("缺少外套")
        
        if not analysis["gaps"]:
            analysis["recommendations"].append("您的衣橱基本完整，可以考虑添加配饰增加搭配变化")
        else:
            analysis["recommendations"].append(f"建议补充: {', '.join(analysis['gaps'])}")
        
        color_count = len(analysis["by_color"])
        if color_count < 3:
            analysis["recommendations"].append("建议增加颜色多样性，添加更多配色选择")
        
        style_count = len(analysis["by_style"])
        if style_count == 1:
            analysis["recommendations"].append("建议尝试不同风格，增加衣橱多样性")
        
        return analysis
