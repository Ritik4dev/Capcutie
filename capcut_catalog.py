"""CapCut 9.9 free built-in metadata catalog, bilingual resolver, and stylesheet recommender."""

from __future__ import annotations

import re
from enum import Enum
from typing import Any, TypeVar

import pycapcut as cc

E = TypeVar("E", bound=Enum)

# ---------------------------------------------------------------------------
# Curated English display names for pycapcut enum members
# ---------------------------------------------------------------------------

_TEXT_INTRO_EN: dict[str, str] = {
    "丁达尔光效": "Tyndall Light",
    "七彩散光": "Prism Scatter",
    "交响弹动": "Symphony Bounce",
    "侧身翻转": "Side Flip",
    "俏皮旋入": "Playful Spin In",
    "光晕": "Halo Glow",
    "光线扫描": "Light Scan",
    "冲屏位移": "Rush Shift",
    "卡拉OK": "Karaoke",
    "可爱悦动": "Cute Bounce",
    "向上弹入": "Bounce Up",
    "向上滑动": "Slide Up",
    "向上露出": "Reveal Up",
    "向下溶解": "Dissolve Down",
    "向右滑动": "Slide Right",
    "向左模糊": "Blur Left",
    "向左滑动": "Slide Left",
    "声纹弹跳": "Voice Beat",
    "左移弹动": "Left Bounce",
    "开幕": "Curtain Open",
    "弹出": "Pop Out",
    "弹性伸缩_II": "Elastic Stretch II",
    "微光弹入": "Glow In",
    "微光弹入_2": "Glow In 2",
    "打字机": "Typewriter",
    "打字机_I": "Typewriter I",
    "打字机_II": "Typewriter II",
    "扫光入场": "Light Sweep In",
    "扭曲模糊": "Warp Blur",
    "放大": "Zoom In",
    "故障": "Glitch",
    "故障弹跳": "Glitch Pop",
    "故障打字机": "Glitch Typewriter",
    "旋入": "Spin In",
    "模糊": "Blur In",
    "模糊拼凑": "Blur Assemble",
    "波浪弹入": "Wave Pop In",
    "波浪律动": "Wave Rhythm",
    "波浪翻转": "Wave Flip",
    "渐显": "Fade In",
    "溶解_入场": "Dissolve In",
    "滑动上升": "Glide Up",
    "漂浮翻页": "Float Page Flip",
    "炫彩弹入": "Color Pop",
    "炫彩翻页": "Color Page Flip",
    "甩出": "Whip In",
    "空翻": "Somersault Flip",
    "翻转入场": "Flip In",
    "翻页入场": "Page Turn In",
    "翻页渐显": "Page Fade In",
    "荧光聚合": "Neon Gather",
    "荧光聚合_2": "Neon Gather 2",
    "荧光聚合_3": "Neon Gather 3",
    "螺旋丸": "Spiral Sphere",
    "辉光入场": "Radiance In",
    "辉光降临": "Radiance Descend",
    "辉光飞入": "Radiance Fly In",
    "逆转回旋": "Reverse Spin",
    "逐字": "Word-by-Word",
    "闪动": "Flash In",
    "随机打字机": "Random Typewriter",
    "魔幻渐显": "Magic Fade In",
}

_TEXT_OUTRO_EN: dict[str, str] = {
    "信号失真": "Signal Distortion",
    "向上溶解": "Dissolve Up",
    "向下滑动": "Slide Down",
    "向右滑动": "Slide Right",
    "向左滑动": "Slide Left",
    "展开": "Unfold Out",
    "弹簧": "Spring Out",
    "打字机": "Typewriter Out",
    "扭曲模糊": "Warp Blur Out",
    "拖尾": "Trail Out",
    "故障": "Glitch Out",
    "故障打字机": "Glitch Typewriter Out",
    "旋出": "Spin Out",
    "时光隧道": "Time Tunnel",
    "时空旋转": "Spacetime Spin",
    "格式化": "Format Wipe",
    "模糊": "Blur Out",
    "水墨晕开": "Ink Bleed",
    "流紫": "Violet Flow",
    "涟漪": "Ripple Out",
    "渐隐": "Fade Out",
    "溶解_出场": "Dissolve Out",
    "滑动下落": "Glide Down",
    "滚出": "Roll Out",
    "狂风呼啸": "Gale Wind",
    "电光碎裂": "Electric Shatter",
    "破开文字_英文": "Split Text Out",
    "缩小": "Shrink Out",
    "翻动": "Flip Out",
    "螺旋下降": "Spiral Drop",
    "辉光渐隐": "Radiance Fade Out",
    "辉光渐隐_2": "Radiance Fade Out 2",
    "闭幕": "Curtain Close",
    "随机打字机": "Random Typewriter Out",
    "飞出": "Fly Out",
}

_TEXT_LOOP_EN: dict[str, str] = {
    "上弧": "Upper Arc Ring",
    "像素跳动": "Pixel Bounce",
    "刷屏": "Screen Flood",
    "呼喊": "Shout Pulse",
    "心跳频闪": "Heartbeat Pulse",
    "投影颤抖": "Shadow Tremor",
    "故障闪动": "Glitch Flash",
    "晃动": "Swing Shake",
    "波浪": "Wave Bounce",
    "波浪_II": "Wave Bounce II",
    "波浪_III": "Wave Bounce III",
    "漂浮": "Float",
    "漂浮发光": "Glow Float",
    "甜甜圈": "Donut Orbit",
    "色差故障": "Chromatic Glitch",
    "调皮": "Playful Wiggle",
    "超强波浪_II": "Super Wave II",
    "逐字放大": "Word Magnify",
    "闪动脉冲": "Flash Pulse",
    "随机弹跳": "Random Pop",
    "频闪渐显渐隐": "Strobe Fade",
    "颤抖_II": "Tremble II",
    "颤抖_III": "Tremble III",
}

_MASK_EN: dict[str, str] = {
    "线性": "Linear",
    "镜面": "Mirror",
    "圆形": "Circle",
    "矩形": "Rectangle",
    "爱心": "Heart",
    "星形": "Star",
}

_CHAR_EFFECT_EN: dict[str, str] = {
    "CRASH": "CRASH Impact",
    "Pop_Out": "Pop Out",
    "丁达尔效应": "Tyndall Light Rays",
    "中轴旋转": "Center Axis Spin",
    "九尾狐": "Nine-Tails Aura",
    "人影爆闪": "People Flash",
    "健美写真": "Fitness Portrait",
    "光环_I": "Halo Aura I",
    "光环_II": "Halo Aura II",
    "分身": "Clone Split",
    "分身_II": "Clone Split II",
    "分身_III": "Clone Split III",
    "动感爱心": "Dynamic Hearts",
    "千层1": "Layered Echo 1",
    "千禧辣妹": "Y2K Pop",
    "单向移动": "One-Way Slide",
    "啦啦队队长": "Cheerleader",
    "喜欢": "Like Badge",
    "声波": "Voice Beat Wave",
    "大嘴": "Big Mouth",
    "大头": "Big Head",
    "天使翅膀": "Angel Wings",
    "委屈脸": "Puppy Eyes",
    "嬉皮士": "Hippie Vibe",
    "害羞": "Blush Shy",
    "尴尬脸": "Awkward Face",
    "局部扭曲": "Local Warp",
    "局部模糊": "Local Blur",
    "幻影": "Phantom Trail",
    "幻影脸": "Phantom Face",
    "幽灵": "Ghost Trail",
    "彩色蜡笔描边": "Color Crayon Outline",
    "彩色负片": "Color Negative",
    "彩色重影": "Color Ghosting",
    "彩虹流体": "Rainbow Fluid",
    "彩虹眼泪": "Rainbow Tears",
    "怦然心动": "Heartthrob",
    "恶魔之翼": "Devil Wings",
    "恶魔印记": "Devil Mark",
    "情绪定格": "Emotion Freeze",
    "意识流": "Stream of Consciousness",
    "我麻了": "Numb Shock",
    "打击": "Impact Hit",
    "扫描_I": "Scan I",
    "拽酷": "Cool Swag",
    "描边发散_II": "Outline Burst II",
    "故障描边_I": "Glitch Outline I",
    "敲打": "Knock Beat",
    "文字环绕": "Text Orbit",
    "星光放射": "Starlight Burst",
    "星星拖尾": "Star Trail",
    "机械几何": "Mech Geometry",
    "机械姬_II": "Cyborg II",
    "机械环绕_I": "Mech Orbit I",
    "机械环绕_II": "Mech Orbit II",
    "棒球选手": "Baseball Player",
    "气体流动": "Vapor Flow",
    "气泡_I": "Bubbles I",
    "气泡_II": "Bubbles II",
    "气波": "Shockwave Aura",
    "沉沦": "Sink Drift",
    "波点分身": "Halftone Clone",
    "流光描边": "Flowing Glow Outline",
    "涂鸦鬼影": "Doodle Ghost",
    "火焰拖尾": "Flame Trail",
    "火焰描边II": "Flame Outline II",
    "火焰描边_I": "Flame Outline I",
    "火焰眼_I": "Flame Eyes I",
    "火焰翅膀I": "Flame Wings I",
    "灵机一动_I": "Spark Idea I",
    "灵魂出走": "Soul Astral",
    "热力光谱": "Thermal Spectrum",
    "热力光谱_II": "Thermal Spectrum II",
    "热恋": "Passionate Glow",
    "焰火": "Fireworks",
    "爱心攻击": "Heart Attack",
    "爱心眼": "Heart Eyes",
    "爱心美瞳": "Heart Lenses",
    "狼人": "Werewolf",
    "猩猩脸": "Ape Face",
    "生气": "Angry Steam",
    "电光扫描": "Electric Scan",
    "电光描边_II": "Electric Outline II",
    "电光放射": "Electric Burst",
    "电光氛围": "Electric Ambience",
    "电光灼烧": "Electric Burn",
    "电光眼": "Electric Eyes",
    "电击": "Electric Shock",
    "眼神光": "Eye Sparkle",
    "碎片分身": "Shatter Clone",
    "移形幻影_I": "Warp Mirage I",
    "立体相册": "3D Photo Album",
    "笑哭": "Laughing Tears",
    "篮球运动员": "Basketball Star",
    "纸质描边": "Paper Cutout Outline",
    "美国女性_I": "Retro Pop Woman I",
    "美国男性_II": "Retro Pop Man II",
    "美式橄榄球": "Football Gear",
    "老钱风": "Old Money Frame",
    "背景拖影": "Background Trail",
    "背景旋转": "Background Spin",
    "背景氛围II": "Background Ambience II",
    "脸红": "Rosy Blush",
    "脸部马赛克": "Face Mosaic",
    "舞者_II": "Dancer II",
    "色差扩散": "Chromatic Spread",
    "荧光闪屏": "Neon Flash Screen",
    "萤火": "Fireflies",
    "蝴蝶翅膀": "Butterfly Wings",
    "血迹_II": "Crimson Splash II",
    "视线遮挡": "Eye Bar Censor",
    "赛博朋克_I": "Cyberpunk I",
    "赛博朋克_II": "Cyberpunk II",
    "迷茫": "Dizzy Daze",
    "镭射眼_I": "Laser Eyes I",
    "镭射眼_II": "Laser Eyes II",
    "闪电": "Lightning",
    "闪电眼": "Lightning Eyes",
    "难过": "Blue Mood",
    "霓虹涂鸦": "Neon Graffiti",
    "霓虹渐变": "Neon Gradient",
    "音符拖尾_II": "Music Note Trail II",
    "飞翔的帽子": "Flying Cap",
}

_FILTER_EN: dict[str, str] = {
    "BW_2": "B&W 2",
    "BW_3": "B&W 3",
    "Daisies_Glow": "Daisies Glow",
    "Lover_Blue": "Lover Blue",
    "Party_Tonight": "Party Tonight",
    "Peach_Fuzz": "Peach Fuzz",
    "Purple_Sunset": "Purple Sunset",
    "Short_n_Sweet": "Short n' Sweet",
    "Soft_Grain": "Soft Grain",
    "Tropical_Velvet": "Tropical Velvet",
    "Tyler_s_Play": "Tyler's Play",
    "VHS_I": "VHS I",
    "VHS_II": "VHS II",
    "VHS_III": "VHS III",
    "_1980": "1980 Retro",
    "cowboy_retro": "Cowboy Retro",
    "不要抬头": "Don't Look Up",
    "傍晚": "Dusk Evening",
    "冰城": "Ice City",
    "冷蓝": "Cold Blue",
    "冷调": "Cool Tone",
    "净透": "Crystal Clear",
    "十二月": "December",
    "南瓜": "Pumpkin",
    "复古2": "Vintage 2",
    "复古3": "Vintage 3",
    "夜视仪": "Night Vision",
    "奶绿": "Matcha Cream",
    "好梦": "Sweet Dream",
    "姜饼红": "Gingerbread Red",
    "布达佩斯": "Budapest",
    "幻境": "Dreamscape",
    "幽灵": "Phantom",
    "幽蓝": "Deep Blue",
    "怦然心动": "Heartflutter",
    "拉斯维加斯": "Las Vegas",
    "拐杖糖": "Candy Cane",
    "敦刻尔克": "Dunkirk",
    "料理": "Culinary",
    "日常1": "Daily 1",
    "日常2": "Daily 2",
    "日食": "Solar Eclipse",
    "旧金山": "San Francisco",
    "普林斯顿": "Princeton",
    "晴空": "Clear Sky",
    "晴空_ll": "Clear Sky II",
    "暖黄": "Warm Amber",
    "暗棕": "Dark Espresso",
    "暗调": "Moody Dark",
    "月夜": "Moonlight",
    "有一天": "Someday",
    "松果棕": "Pinecone Brown",
    "柏林": "Berlin",
    "槲寄生": "Mistletoe",
    "橙蓝": "Teal & Orange",
    "比佛利": "Beverly Hills",
    "江浙沪": "Jiangnan Soft",
    "法餐": "French Bistro",
    "流光金属": "Liquid Metal",
    "深沙滩色": "Deep Sand",
    "深褐": "Sepia Brown",
    "温柔": "Gentle Soft",
    "灰调": "Slate Gray",
    "烘焙": "Warm Roast",
    "焰色": "Flame Hue",
    "照片展位": "Photo Booth",
    "熔金": "Molten Gold",
    "爵士": "Jazz",
    "牛皮纸": "Kraft Paper",
    "白茶": "White Tea",
    "砂金": "Sandstone Gold",
    "硬朗": "Crisp Punchy",
    "磨砂肌": "Matte Skin",
    "秋天": "Autumn",
    "简餐": "Light Meal",
    "紫红": "Magenta Tint",
    "红与蓝": "Red & Blue",
    "红棕": "Russet Brown",
    "绝对红": "Pure Crimson",
    "绿湖": "Emerald Lake",
    "美食1": "Foodie 1",
    "美食2": "Foodie 2",
    "自然": "Natural",
    "自由": "Freedom",
    "航程": "Voyage",
    "落日": "Sunset",
    "蒸汽波": "Vaporwave",
    "蓝魔": "Cobalt Pop",
    "蜜桃": "Peach",
    "西西里": "Sicily",
    "西餐": "Western Dining",
    "谦逊": "Muted Humble",
    "贝松绿": "Pine Green",
    "赛博朋克": "Cyberpunk",
    "迷林": "Misty Forest",
    "酚蓝": "Cyan Phenol",
    "金200": "Kodak Gold 200",
    "金属": "Metallic",
    "铃儿响叮当": "Jingle Bells",
    "隧道": "Tunnel",
    "青橙": "Teal Orange",
    "青灰": "Slate Cyan",
    "青黄": "Olive Amber",
    "骄傲": "Pride",
    "高光肌": "Glow Skin",
    "高饱和战士": "High Saturation",
    "鲜艳_I": "Vivid I",
    "鲜艳_II": "Vivid II",
    "黄铜": "Brass",
    "默片": "Silent Film",
}

_SCENE_EFFECT_EN: dict[str, str] = {
    "Beat_Shots": "Beat Shots",
    "Betamax": "Betamax",
    "Blinking": "Blinking",
    "Doll": "Doll",
    "Flickery_Shots": "Flickery Shots",
    "Infrared_Lights": "Infrared Lights",
    "JVC": "JVC VHS",
    "New_Year": "New Year",
    "Shaky_Dolly": "Shaky Dolly",
    "Slit_Lighting": "Slit Lighting",
    "Spinning_Focus": "Spinning Focus",
    "Surreal": "Surreal",
    "X_Signal": "X-Signal",
    "_1998": "1998 Cam",
    "_70s": "70s Retro",
    "kirakira": "Kirakira Sparkle",
    "CD播放": "CD Player",
    "DV纹理": "DV Grain",
    "KTV灯光": "KTV Lights",
    "_3D动态照片": "3D Dynamic Photo",
    "_3D运镜": "3D Dynamic Camera",
    "丁达尔光线": "Tyndall Rays",
    "万向镜像": "Omni Mirror",
    "下雨": "Rain",
    "两屏分割": "Split Screen 2",
    "九屏": "Grid 9-Screen",
    "五彩纸屑": "Confetti",
    "低画质": "Lo-Fi Low Res",
    "倒带": "Rewind",
    "像素画": "Pixel Art",
    "光晕": "Halation Glow",
    "光晕_II": "Halation Glow II",
    "光谱扫描": "Spectrum Scan",
    "冲刺": "Speed Dash",
    "动感模糊": "Motion Blur",
    "卡机": "Lag Freeze",
    "发光": "Glow",
    "变焦推镜": "Zoom Push",
    "噪点": "Film Grain",
    "四屏": "Split Screen 4",
    "复古_DV": "Vintage DV",
    "复古发光": "Retro Glow",
    "夜视仪": "Night Vision",
    "大雪": "Heavy Snow",
    "失焦": "Out of Focus",
    "定格闪烁": "Freeze Flash",
    "屏幕律动": "Screen Pulse",
    "左右摇晃": "Horizontal Shake",
    "广角": "Wide Angle",
    "开幕_I": "Curtain Open I",
    "开幕_II": "Curtain Open II",
    "弹跳运镜": "Bounce Camera",
    "强锐化": "Sharp Boost",
    "心跳": "Heartbeat",
    "抖动": "Camera Shake",
    "抖动运镜": "Handheld Shake",
    "摇摆_I": "Sway I",
    "摇摆_II": "Sway II",
    "斜向模糊": "Diagonal Blur",
    "无限穿越": "Infinite Zoom",
    "星夜": "Starry Night",
    "暗角": "Vignette",
    "柔光": "Soft Focus Glow",
    "梦境": "Dream Blur",
    "模糊": "Blur",
    "模糊开幕": "Blur Open",
    "横纹故障_II": "Scanline Glitch II",
    "水波纹": "Water Ripple",
    "油画": "Oil Painting",
    "泛光爆闪": "Bloom Strobe",
    "浓雾": "Heavy Fog",
    "渐显开幕": "Fade Open",
    "渐隐闭幕": "Fade Close",
    "火光": "Fire Glow",
    "爆炸": "Explosion",
    "电光漩涡": "Electric Vortex",
    "电影感": "Cinematic",
    "电视关机": "TV Power Off",
    "电视开机": "TV Power On",
    "百叶窗_I": "Venetian Blinds I",
    "精细锐化": "Fine Sharpen",
    "胶片": "Film",
    "胶片框": "Film Frame",
    "胶片漏光": "Film Light Leak",
    "胶片漏光_II": "Film Light Leak II",
    "脉搏跳动": "Pulse Beat",
    "色差": "Chromatic Aberration",
    "色差放大": "Chromatic Zoom",
    "色差放射": "Chromatic Burst",
    "色差故障_II": "Chromatic Glitch II",
    "荧光线描": "Neon Outline",
    "虚化": "Bokeh Defocus",
    "裸眼3D": "Naked-Eye 3D",
    "负片闪烁": "Negative Flash",
    "赛博未来": "Cyber Future",
    "蹦迪光": "Club Strobe",
    "轻微抖动": "Subtle Shake",
    "轻微放大": "Subtle Push In",
    "边缘发光": "Edge Glow",
    "迷雾": "Misty Haze",
    "重复变焦": "Repeat Zoom",
    "镜像": "Mirror",
    "镜头变焦": "Lens Zoom",
    "闪光灯": "Camera Flash",
    "闪屏": "Screen Flash",
    "闪电": "Lightning",
    "闪白": "White Flash",
    "闪黑": "Black Flash",
    "闭幕": "Curtain Close",
    "隔行扫描": "Interlaced Scan",
    "震动": "Shock Shake",
    "震动发光": "Shake Glow",
    "霓虹光线": "Neon Rays",
    "马赛克": "Mosaic",
    "鱼眼": "Fisheye",
    "黑白VHS": "B&W VHS",
    "黑白漫画": "B&W Manga",
    "黑白胶片": "B&W Film",
}

_TRANSITION_EN: dict[str, str] = {
    "Cutout_Flip": "Cutout Flip",
    "Fold_Over": "Fold Over",
    "White_Flash": "White Flash",
    "_3D空间": "3D Space",
    "上移": "Move Up",
    "下移": "Move Down",
    "中轴旋转": "Center Axis Spin",
    "云朵": "Clouds",
    "云朵_II": "Clouds II",
    "亮点模糊": "Highlight Blur",
    "倒影": "Reflection",
    "光束": "Light Beam",
    "分割_I": "Split I",
    "分割_II": "Split II",
    "分割_III": "Split III",
    "分割_IV": "Split IV",
    "压缩": "Compress",
    "叠化": "Cross Dissolve",
    "右移": "Move Right",
    "向上": "Slide Up",
    "向上擦除": "Wipe Up",
    "向下": "Slide Down",
    "向下擦除": "Wipe Down",
    "向右": "Slide Right",
    "向右拉伸": "Stretch Right",
    "向右擦除": "Wipe Right",
    "向左": "Slide Left",
    "向左拉伸": "Stretch Left",
    "向左擦除": "Wipe Left",
    "回忆": "Flashback",
    "回忆_II": "Flashback II",
    "圆形扫描": "Circle Scan",
    "圆形遮罩": "Circle Mask",
    "复古放映": "Retro Projector",
    "左移": "Move Left",
    "开幕": "Curtain Open",
    "弹跳": "Bounce",
    "彩色故障": "Color Glitch",
    "快门": "Shutter",
    "快门_II": "Shutter II",
    "扭曲": "Warp",
    "抖动": "Shake",
    "抖动_II": "Shake II",
    "拉伸": "Stretch",
    "拉远": "Pull Out",
    "推近": "Push In",
    "摄像机": "Camera Cut",
    "撕纸": "Paper Rip",
    "放射": "Radial Burst",
    "故障": "Glitch",
    "故障爆闪": "Glitch Strobe",
    "斜向分割": "Diagonal Split",
    "旋焦": "Spin Focus",
    "无限穿越_I": "Infinite Zoom I",
    "无限穿越_II": "Infinite Zoom II",
    "旧胶片": "Old Film",
    "横向分割": "Horizontal Split",
    "横向模糊": "Horizontal Blur",
    "水墨": "Ink Wash",
    "泛光": "Bloom",
    "泛白": "White Fade",
    "渐变擦除": "Gradient Wipe",
    "滑动": "Slide",
    "漩涡": "Vortex",
    "炫光": "Lens Flare",
    "炫光_II": "Lens Flare II",
    "炫光_III": "Lens Flare III",
    "烟雾转场": "Smoke",
    "燃烧_I": "Burn I",
    "燃烧_II": "Burn II",
    "燃烧_III": "Burn III",
    "百叶窗": "Blinds",
    "眨眼": "Blink",
    "眩光叠化": "Glare Dissolve",
    "立方体": "Cube",
    "竖向分割": "Vertical Split",
    "竖向模糊": "Vertical Blur",
    "粒子": "Particles",
    "翻页": "Page Turn",
    "色差故障": "Chromatic Glitch",
    "色彩溶解": "Color Dissolve",
    "辉光运镜": "Glow Whip",
    "逆时针旋转": "Spin CCW",
    "闪光灯": "Camera Flash",
    "闪白": "Flash White",
    "闪黑": "Flash Black",
    "震动": "Impact Shake",
    "顺时针旋转": "Spin CW",
    "频闪": "Strobe",
    "风车": "Pinwheel",
    "马赛克": "Mosaic",
    "黑白闪光": "B&W Flash",
}

# Aliases used by capcut_draft_ops.py or shorthand calls
_EXTRA_ALIASES: dict[str, dict[str, str]] = {
    "TextIntro": {
        "elastic stretch (弹性伸缩)": "弹性伸缩_II",
        "elastic stretch": "弹性伸缩_II",
    },
    "VideoCharacterEffectType": {
        "[face] pop out": "Pop_Out",
        "[face] halo aura i": "光环_I",
        "[face] halo aura ii": "光环_II",
        "[face] voice beat wave": "声波",
        "[face] clone split": "分身",
        "[face] people flash": "人影爆闪",
        "[face] center axis spin": "中轴旋转",
        "[face] tyndall light rays": "丁达尔效应",
        "[face] crash impact": "CRASH",
    },
    "VideoSceneEffectType": {
        "[scene] beat shots": "Beat_Shots",
        "[scene] spinning focus": "Spinning_Focus",
        "[scene] shaky dolly": "Shaky_Dolly",
        "[scene] slit lighting": "Slit_Lighting",
        "[scene] kirakira sparkle": "kirakira",
        "[scene] flickery shots": "Flickery_Shots",
        "[scene] 3d dynamic camera": "_3D运镜",
    },
}


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _is_free_member(member: Enum) -> bool:
    if member.name == "undefined":
        return False
    return not bool(getattr(member.value, "is_vip", False))


def _raw_label(member: Enum) -> str:
    val = member.value
    lbl = getattr(val, "title", None) or getattr(val, "name", None) or member.name
    return str(lbl).strip()


def _friendly_english(member: Enum, table: dict[str, str]) -> str:
    if member.name in table:
        return table[member.name]
    raw = _raw_label(member)
    if raw.isascii():
        return raw.replace("_", " ").strip()
    if member.name.isascii():
        return member.name.lstrip("_").replace("_", " ").strip()
    return raw


def _format_display_name(member: Enum, table: dict[str, str]) -> str:
    en = _friendly_english(member, table)
    if en == member.name:
        return en
    return f"{en} ({member.name})"


def _list_free_enum(enum_cls: type[E], table: dict[str, str]) -> list[tuple[str, E]]:
    items: list[tuple[str, E]] = []
    for member in enum_cls:
        if _is_free_member(member):
            items.append((_format_display_name(member, table), member))
    return items


def _normalize_key(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def resolve_enum_member(
    enum_cls: type[E],
    query: str,
    *,
    table: dict[str, str] | None = None,
    free_only: bool = True,
) -> E:
    """Resolve a bilingual display name, enum.name, raw value title/name, or alias to a pycapcut enum member."""
    if isinstance(query, enum_cls):
        return query
    q = str(query or "").strip()
    if not q:
        raise ValueError(f"Empty query for {enum_cls.__name__}")

    candidates = [m for m in enum_cls if (not free_only or _is_free_member(m))]
    by_name = {m.name: m for m in candidates}

    # 1. Exact enum.name match
    if q in by_name:
        return by_name[q]

    # 2. Extract trailing "(enum_name)" from bilingual display strings like "Pop Out (弹出)"
    paren_match = re.search(r"\(([^()]+)\)\s*$", q)
    if paren_match:
        inner = paren_match.group(1).strip()
        if inner in by_name:
            return by_name[inner]

    # 3. Aliases (e.g., capcut_draft_ops.py FREE_CAPCUT_* keys)
    q_norm = _normalize_key(q)
    alias_map = _EXTRA_ALIASES.get(enum_cls.__name__, {})
    if q_norm in alias_map and alias_map[q_norm] in by_name:
        return by_name[alias_map[q_norm]]

    # 4. Normalized exact match against formatted display name, raw label, enum.name, or English label
    tbl = table or {}
    for m in candidates:
        disp = _format_display_name(m, tbl)
        en = _friendly_english(m, tbl)
        raw = _raw_label(m)
        if q_norm in {
            _normalize_key(disp),
            _normalize_key(en),
            _normalize_key(raw),
            _normalize_key(m.name),
            _normalize_key(m.name.replace("_", " ")),
        }:
            return m

    # 5. Prefix / substring fallback on free members
    for m in candidates:
        disp_norm = _normalize_key(_format_display_name(m, tbl))
        if q_norm in disp_norm:
            return m

    # 6. Allow VIP member fallback only if free_only=False or explicitly exact enum name
    if free_only and q in enum_cls.__members__:
        raise ValueError(f"{enum_cls.__name__}.{q} is a CapCut VIP effect/animation and is excluded from free catalog.")

    raise ValueError(f"Unknown free {enum_cls.__name__} entry: {query!r}")


# ---------------------------------------------------------------------------
# Public catalog listing functions
# ---------------------------------------------------------------------------

def list_all_free_text_intros() -> list[tuple[str, Any]]:
    """Return [(display_name, cc.TextIntro)] for all free CapCut text intro animations."""
    return _list_free_enum(cc.TextIntro, _TEXT_INTRO_EN)


def list_all_free_text_outros() -> list[tuple[str, Any]]:
    """Return [(display_name, cc.TextOutro)] for all free CapCut text outro animations."""
    return _list_free_enum(cc.TextOutro, _TEXT_OUTRO_EN)


def list_all_free_text_loops() -> list[tuple[str, Any]]:
    """Return [(display_name, cc.TextLoopAnim)] for all free CapCut text loop animations."""
    return _list_free_enum(cc.TextLoopAnim, _TEXT_LOOP_EN)


def list_all_free_character_effects() -> list[tuple[str, Any]]:
    """Return [(display_name, cc.VideoCharacterEffectType)] for all free character/face effects."""
    return _list_free_enum(cc.VideoCharacterEffectType, _CHAR_EFFECT_EN)


def list_all_free_scene_effects() -> list[tuple[str, Any]]:
    """Return [(display_name, cc.VideoSceneEffectType)] for all free scene effects."""
    return _list_free_enum(cc.VideoSceneEffectType, _SCENE_EFFECT_EN)


def list_all_free_filters() -> list[tuple[str, Any]]:
    """Return [(display_name, cc.FilterType)] for all free CapCut color filters."""
    return _list_free_enum(cc.FilterType, _FILTER_EN)


def list_all_free_masks() -> list[tuple[str, Any]]:
    """Return [(display_name, cc.MaskType)] for all free CapCut masks."""
    return _list_free_enum(cc.MaskType, _MASK_EN)


def list_all_free_transitions() -> list[tuple[str, Any]]:
    """Return [(display_name, cc.TransitionType)] for all free CapCut transitions."""
    return _list_free_enum(cc.TransitionType, _TRANSITION_EN)


# ---------------------------------------------------------------------------
# Typed resolvers for downstream automation
# ---------------------------------------------------------------------------

def resolve_text_intro(name: str) -> cc.TextIntro:
    return resolve_enum_member(cc.TextIntro, name, table=_TEXT_INTRO_EN)


def resolve_text_outro(name: str) -> cc.TextOutro:
    return resolve_enum_member(cc.TextOutro, name, table=_TEXT_OUTRO_EN)


def resolve_text_loop(name: str) -> cc.TextLoopAnim:
    return resolve_enum_member(cc.TextLoopAnim, name, table=_TEXT_LOOP_EN)


def resolve_character_effect(name: str) -> cc.VideoCharacterEffectType:
    return resolve_enum_member(cc.VideoCharacterEffectType, name, table=_CHAR_EFFECT_EN)


def resolve_scene_effect(name: str) -> cc.VideoSceneEffectType:
    return resolve_enum_member(cc.VideoSceneEffectType, name, table=_SCENE_EFFECT_EN)


def resolve_effect(name: str) -> tuple[str, cc.VideoCharacterEffectType | cc.VideoSceneEffectType]:
    """Resolve an effect name against free VideoCharacterEffectType first, then VideoSceneEffectType."""
    q = str(name or "").strip()
    if q.lower().startswith("[scene]"):
        return "scene", resolve_scene_effect(q)
    try:
        return "character", resolve_character_effect(q)
    except ValueError:
        return "scene", resolve_scene_effect(q)


def resolve_filter(name: str) -> cc.FilterType:
    return resolve_enum_member(cc.FilterType, name, table=_FILTER_EN)


def resolve_mask(name: str) -> cc.MaskType:
    return resolve_enum_member(cc.MaskType, name, table=_MASK_EN)


_MIX_MODE_EN: dict[str, str] = {
    "正片叠底": "Multiply",
    "颜色减淡": "Color Dodge",
    "颜色加深": "Color Burn",
    "线性加深": "Linear Burn",
    "柔光": "Soft Light",
    "强光": "Hard Light",
    "滤色": "Screen",
    "叠加": "Overlay",
    "变亮": "Lighten",
    "变暗": "Darken",
}


def resolve_mix_mode(name: str) -> cc.MixModeType:
    """Resolve English or Chinese blend mode names to pycapcut MixModeType."""
    return resolve_enum_member(cc.MixModeType, name, table=_MIX_MODE_EN)


def resolve_video_intro(name: str) -> cc.IntroType:
    return resolve_enum_member(cc.IntroType, name)


def resolve_video_outro(name: str) -> cc.OutroType:
    return resolve_enum_member(cc.OutroType, name)


def resolve_transition(name: str) -> cc.TransitionType:
    return resolve_enum_member(cc.TransitionType, name, table=_TRANSITION_EN)


# ---------------------------------------------------------------------------
# Semantic stylesheet matcher
# ---------------------------------------------------------------------------

def _pick_intro(kf_anim: str, enter_ms: int, overshoot: float, has_glow: bool) -> tuple[str, str]:
    kf = kf_anim.lower()
    if "typewriter" in kf or "word" in kf:
        return _format_display_name(cc.TextIntro.打字机, _TEXT_INTRO_EN), "typewriter cadence"
    if "glitch" in kf:
        return _format_display_name(cc.TextIntro.故障弹跳, _TEXT_INTRO_EN), "glitch punch entry"
    if "slide" in kf or "wipe" in kf:
        return _format_display_name(cc.TextIntro.向上滑动, _TEXT_INTRO_EN), "upward slide reveal"
    if "fade" in kf or "soft" in kf or (enter_ms >= 320 and overshoot <= 1.04):
        return _format_display_name(cc.TextIntro.渐显, _TEXT_INTRO_EN), "smooth fade entrance"
    if "zoom" in kf or "slam" in kf:
        return _format_display_name(cc.TextIntro.放大, _TEXT_INTRO_EN), "zoom-in impact"
    if has_glow and enter_ms <= 260:
        return _format_display_name(cc.TextIntro.微光弹入, _TEXT_INTRO_EN), "glow-accented pop entrance"
    if overshoot >= 1.15 or "bounce" in kf or "spring" in kf:
        return _format_display_name(cc.TextIntro.向上弹入, _TEXT_INTRO_EN), f"elastic bounce (overshoot {overshoot:.2f})"
    return _format_display_name(cc.TextIntro.弹出, _TEXT_INTRO_EN), f"snappy pop-out ({enter_ms}ms)"


def _pick_outro(kf_anim: str, cuts_per_min: float) -> str:
    kf = kf_anim.lower()
    if "glitch" in kf:
        return _format_display_name(cc.TextOutro.故障, _TEXT_OUTRO_EN)
    if "slide" in kf:
        return _format_display_name(cc.TextOutro.向下滑动, _TEXT_OUTRO_EN)
    if cuts_per_min >= 18.0 or "pop" in kf or "bounce" in kf or "slam" in kf:
        return _format_display_name(cc.TextOutro.缩小, _TEXT_OUTRO_EN)
    return _format_display_name(cc.TextOutro.渐隐, _TEXT_OUTRO_EN)


def _pick_loop(body_mode: str, has_glow: bool, sfx_tone: str, cuts_per_min: float) -> str:
    mode = body_mode.lower()
    tone = sfx_tone.lower()
    if mode == "head_arc":
        return _format_display_name(cc.TextLoopAnim.上弧, _TEXT_LOOP_EN)
    if has_glow:
        return _format_display_name(cc.TextLoopAnim.漂浮发光, _TEXT_LOOP_EN)
    if any(k in tone for k in ("hype", "bold", "punch", "cyber")) or cuts_per_min >= 20.0:
        return _format_display_name(cc.TextLoopAnim.逐字放大, _TEXT_LOOP_EN)
    if any(k in tone for k in ("calm", "minimal", "clean", "warm")):
        return _format_display_name(cc.TextLoopAnim.漂浮, _TEXT_LOOP_EN)
    return "(None)"


def _pick_effects_and_filter(
    *,
    has_glow: bool,
    glow_hex: str,
    body_mode: str,
    cuts_per_min: float,
    sfx_tone: str,
) -> tuple[str | None, str | None, str | None, list[str]]:
    tone = sfx_tone.lower()
    mode = body_mode.lower()
    notes: list[str] = []

    char_eff: str | None = None
    scene_eff: str | None = None
    flt: str | None = None

    # Character effect matched to body engagement / energy
    if mode in ("above_head", "head_arc", "behind_subject"):
        char_eff = _format_display_name(cc.VideoCharacterEffectType.Pop_Out, _CHAR_EFFECT_EN)
        notes.append("character Pop Out reinforces subject separation")
    elif any(k in tone for k in ("cyber", "tech", "neon", "glitch")):
        char_eff = _format_display_name(cc.VideoCharacterEffectType.赛博朋克_I, _CHAR_EFFECT_EN)
        notes.append("Cyberpunk I character accent matches tech/neon tone")
    elif any(k in tone for k in ("hype", "bold", "intense", "punch")):
        char_eff = _format_display_name(cc.VideoCharacterEffectType.声波, _CHAR_EFFECT_EN)
        notes.append("Voice Beat Wave adds rhythmic energy")
    elif has_glow:
        char_eff = _format_display_name(cc.VideoCharacterEffectType.光环_I, _CHAR_EFFECT_EN)
        notes.append("Halo Aura I echoes caption glow")

    # Scene effect matched to cut pace / tone
    if cuts_per_min >= 20.0 or any(k in tone for k in ("hype", "punch", "fast")):
        scene_eff = _format_display_name(cc.VideoSceneEffectType.Beat_Shots, _SCENE_EFFECT_EN)
        notes.append(f"Beat Shots fits high cut pace ({cuts_per_min:.0f}/min)")
    elif any(k in tone for k in ("cyber", "glitch", "dark")):
        scene_eff = _format_display_name(cc.VideoSceneEffectType.Slit_Lighting, _SCENE_EFFECT_EN)
        notes.append("Slit Lighting complements dark/cyber tone")
    elif any(k in tone for k in ("cinematic", "dramatic", "film")):
        scene_eff = _format_display_name(cc.VideoSceneEffectType.电影感, _SCENE_EFFECT_EN)
        notes.append("Cinematic scene look fits dramatic pacing")

    # Color filter matched to glow palette & SFX tone
    glow_low = glow_hex.lower()
    if any(k in tone for k in ("cyber", "neon", "tech")) or glow_low.startswith(("#00", "#0f", "#22", "#38")):
        flt = _format_display_name(cc.FilterType.冷调, _FILTER_EN)
        notes.append("Cool Tone filter aligns with cyan/tech aesthetic")
    elif any(k in tone for k in ("cinematic", "moody", "dark", "serious")):
        flt = _format_display_name(cc.FilterType.暗调, _FILTER_EN)
        notes.append("Moody Dark filter grounds cinematic look")
    elif any(k in tone for k in ("warm", "story", "vlog", "calm")):
        flt = _format_display_name(cc.FilterType.暖黄, _FILTER_EN)
        notes.append("Warm Amber filter softens storytelling tone")
    elif any(k in tone for k in ("vintage", "retro", "film")):
        flt = _format_display_name(cc.FilterType.Soft_Grain, _FILTER_EN)
        notes.append("Soft Grain adds subtle film texture")
    else:
        flt = _format_display_name(cc.FilterType.硬朗, _FILTER_EN)
        notes.append("Crisp Punchy filter sharpens talking-head contrast")

    return char_eff, scene_eff, flt, notes


def recommend_capcut_bundle_from_stylesheet(ref_sheet: dict[str, Any]) -> dict[str, Any]:
    """Recommend free native CapCut animations, effects, and filter matching a Reference Stylesheet."""
    cs = ref_sheet.get("caption_style") or {}
    be = ref_sheet.get("body_engagement") or {}
    tr = ref_sheet.get("transition_rules") or {}
    sr = ref_sheet.get("sfx_rules") or {}

    kf_anim = str(cs.get("kf_anim") or "pop-in")
    enter_ms = int(cs.get("enter_ms") or 220)
    overshoot = float(cs.get("overshoot_ratio") or 1.10)
    glow_hex = str(cs.get("glow_color_hex") or "").strip()
    has_glow = bool(glow_hex)

    body_mode = str(be.get("mode") or "standard_overlay")
    cuts_per_min = float(tr.get("cuts_per_min") or 12.0)
    sfx_tone = str(sr.get("tone") or "Bold")

    native_intro, intro_reason = _pick_intro(kf_anim, enter_ms, overshoot, has_glow)
    native_outro = _pick_outro(kf_anim, cuts_per_min)
    native_loop = _pick_loop(body_mode, has_glow, sfx_tone, cuts_per_min)
    char_eff, scene_eff, flt, fx_notes = _pick_effects_and_filter(
        has_glow=has_glow,
        glow_hex=glow_hex,
        body_mode=body_mode,
        cuts_per_min=cuts_per_min,
        sfx_tone=sfx_tone,
    )

    rationale_parts = [f"Intro {native_intro} ({intro_reason})"]
    if native_loop != "(None)":
        rationale_parts.append(f"loop {native_loop} for {body_mode}/{sfx_tone}")
    rationale_parts.extend(fx_notes)

    return {
        "native_intro": native_intro,
        "native_outro": native_outro,
        "native_loop": native_loop,
        "character_effect": char_eff,
        "scene_effect": scene_eff,
        "filter": flt,
        "rationale": "; ".join(rationale_parts) + ".",
    }


_OFFICIAL_CACHE: dict[str, list[dict[str, str]]] | None = None


def load_official_capcut_catalog(
    *,
    limit_per_kind: int = 160,
    ressdk_root: Path | None = None,
) -> dict[str, list[dict[str, str]]]:
    """Read official CapCut Desktop effect/filter/transition previews from local ressdk_db http_cache."""
    global _OFFICIAL_CACHE
    use_default = ressdk_root is None
    if _OFFICIAL_CACHE is not None and use_default:
        return {k: list(v[:limit_per_kind]) for k, v in _OFFICIAL_CACHE.items()}

    import json
    import os
    import sqlite3
    from pathlib import Path

    if ressdk_root is None:
        local_app = os.environ.get("LOCALAPPDATA", "")
        ressdk_root = Path(local_app) / "CapCut" / "User Data" / "Cache" / "ressdk_db" if local_app else Path("__none__")

    catalog: dict[str, list[dict[str, str]]] = {
        "video_fx": [],
        "filters": [],
        "transitions": [],
        "text_anims": [],
    }
    if not ressdk_root or not ressdk_root.exists():
        return catalog

    seen_ids: set[str] = set()
    for db_file in sorted(ressdk_root.rglob("rp.db"), key=lambda p: -p.stat().st_size):
        if db_file.stat().st_size < 50_000:
            continue
        try:
            con = sqlite3.connect(str(db_file), timeout=1.5)
            rows = con.execute("SELECT url, response_body FROM http_cache").fetchall()
            con.close()
        except Exception:
            continue

        for url, rb in rows:
            url_s = str(url or "")
            if "get_resources_by_category_id" not in url_s and "effect" not in url_s:
                continue
            try:
                raw_txt = rb.decode("utf-8", errors="ignore") if isinstance(rb, bytes) else str(rb)
                payload = json.loads(raw_txt)
            except Exception:
                continue
            items = (payload.get("data") or {}).get("effect_item_list") or []
            if not isinstance(items, list):
                continue

            u_low = url_s.lower()
            for it in items:
                if not isinstance(it, dict):
                    continue
                ca = it.get("common_attr") or {}
                eid = str(ca.get("effect_id") or ca.get("id") or "").strip()
                title = str(ca.get("title") or "").strip()
                if not eid or not title or eid in seen_ids:
                    continue
                cu = ca.get("cover_url") or {}
                if not isinstance(cu, dict):
                    continue
                cover = str(cu.get("small") or cu.get("static_img") or cu.get("medium") or "").strip()
                static_u = str(cu.get("static_img") or cover).strip()
                if not cover.startswith("http"):
                    continue

                etype = ca.get("effect_type")
                if etype == 26 or "voice" in u_low or "audio" in u_low:
                    continue
                bucket = None
                if "filter" in u_low or etype in (2, 16):
                    bucket = "filters"
                elif "transition" in u_low or etype in (14, 15, 19):
                    bucket = "transitions"
                elif "text" in u_low or "caption" in u_low or etype in (1, 10, 11):
                    bucket = "text_anims"
                elif etype in (13, 0, 3, 4, 8, 17, 25) or "video_capc" in u_low or ".gif" in cover.lower():
                    bucket = "video_fx"
                if bucket is None:
                    continue

                seen_ids.add(eid)
                catalog[bucket].append(
                    {
                        "id": f"cc_official::{eid}",
                        "effect_id": eid,
                        "title": title,
                        "effect_type": str(etype or ""),
                        "cover_url": cover,
                        "static_url": static_u,
                        "kind": bucket,
                        "_prio": 0 if ".gif" in cover.lower() else 1,
                    }
                )

    for b in catalog:
        catalog[b].sort(key=lambda x: x.pop("_prio", 1))

    if use_default:
        _OFFICIAL_CACHE = catalog
    return {k: list(v[:limit_per_kind]) for k, v in catalog.items()}


def lookup_official_capcut_cover(title_or_key: str) -> str | None:
    """Return an official CapCut GIF/image cover URL matching a title/display string if cached in rp.db."""
    cleaned = re.sub(r"\s*\([^)]*\)\s*", " ", str(title_or_key or "")).strip().lower()
    if not cleaned:
        return None
    cat = load_official_capcut_catalog(limit_per_kind=600)
    for bucket in ("video_fx", "filters", "transitions", "text_anims"):
        for item in cat.get(bucket, []):
            t = item.get("title", "").strip().lower()
            if t == cleaned or (len(cleaned) >= 4 and (cleaned in t or t in cleaned)):
                return item.get("cover_url") or None
    return None


__all__ = [
    "list_all_free_text_intros",
    "list_all_free_text_outros",
    "list_all_free_text_loops",
    "list_all_free_character_effects",
    "list_all_free_scene_effects",
    "list_all_free_filters",
    "list_all_free_masks",
    "list_all_free_transitions",
    "load_official_capcut_catalog",
    "lookup_official_capcut_cover",
    "resolve_enum_member",
    "resolve_text_intro",
    "resolve_text_outro",
    "resolve_text_loop",
    "resolve_character_effect",
    "resolve_scene_effect",
    "resolve_effect",
    "resolve_filter",
    "resolve_mask",
    "resolve_transition",
    "recommend_capcut_bundle_from_stylesheet",
]
