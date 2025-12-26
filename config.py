import os
from enum import Enum
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from qfluentwidgets import (qconfig, QConfig, ConfigItem, OptionsConfigItem, 
                            BoolConfigItem, RangeConfigItem, ColorConfigItem, 
                            OptionsValidator, RangeValidator, ConfigSerializer)

class Language(Enum):
    CHINESE = "zh_CN"
    ENGLISH = "en_US"

class AppConfig(QConfig):
    """ 应用程序配置类 """
    # 外观设置
    fontSize = RangeConfigItem("Appearance", "FontSize", 72, RangeValidator(20, 300))
    fontColor = ColorConfigItem("Appearance", "FontColor", QColor(255, 255, 255))
    opacity = RangeConfigItem("Appearance", "Opacity", 100, RangeValidator(0, 100))
    acrylicOpacity = RangeConfigItem("Appearance", "AcrylicOpacity", 150, RangeValidator(0, 255))
    
    # 时间设置
    timezone = OptionsConfigItem(
        "Time", "Timezone", "Local", 
        OptionsValidator(["Local", "Asia/Shanghai", "America/New_York", "Europe/London", "UTC"]),
        ConfigSerializer()
    )
    showSeconds = BoolConfigItem("Time", "ShowSeconds", True)
    is24Hour = BoolConfigItem("Time", "Is24Hour", True)
    
    # 窗口设置
    isAlwaysOnTop = BoolConfigItem("Window", "AlwaysOnTop", True)
    windowPosition = ConfigItem("Window", "Position", (100, 100))

cfg = AppConfig()
# 配置文件存储在用户目录下的 .fluent_clock 文件夹
PATH = os.path.join(os.path.expanduser("~"), ".fluent_clock", "config.json")
os.makedirs(os.path.dirname(PATH), exist_ok=True)
qconfig.load(PATH, cfg)