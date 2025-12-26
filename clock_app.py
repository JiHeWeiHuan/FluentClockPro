#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fluent Clock Pro  - 拖影版

"""

import os
import sys
import json
import random
import logging
from datetime import datetime
import pytz

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QMenu,
    QFileDialog, QComboBox, QSlider, QDialog, 
    QApplication, QSystemTrayIcon, QGroupBox, QRadioButton, QCheckBox,
    QGraphicsBlurEffect, QGraphicsScene, QGraphicsPixmapItem
)
from PyQt6.QtGui import (
    QFont, QColor, QBrush, QPixmap, QPainter, QPen, 
    QPainterPath, QIcon, QFontDatabase, QLinearGradient
)
from PyQt6.QtCore import (
    Qt, QTimer, QPoint, QPointF, QSize, QRectF, QRect
)

# 配置文件路径
CONFIG_FILE = os.path.join(os.path.expanduser("~"), ".fluent_clock_pro_v7.json")
# 拖影扩展边距
GHOST_MARGIN = 100

def resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

# --- 粒子系统组件 (保持不变) ---
class Particle:
    """烟花粒子类"""
    def __init__(self, pos):
        self.pos = QPointF(pos)
        self.vx = random.uniform(-4.0, 4.0)
        self.vy = random.uniform(-6.0, 2.0)
        self.life = 1.0 
        self.decay = random.uniform(0.02, 0.05)
        self.color = QColor.fromHsv(random.randint(0, 359), 200, 255)
        self.size = random.uniform(2.0, 5.0)

    def update(self):
        self.pos.setX(self.pos.x() + self.vx)
        self.pos.setY(self.pos.y() + self.vy)
        self.vy += 0.15  
        self.life -= self.decay
        self.size *= 0.95

class SettingsDialog(QDialog):
    """设置对话框 (保持不变)"""
    def __init__(self, current_settings, parent=None):
        super().__init__(parent)
        self.setWindowTitle("高级时钟配置中心 - 特效版")
        self.resize(580, 950)
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.WindowCloseButtonHint)
        self.temp_settings = json.loads(json.dumps(current_settings))
        self.parent_ref = parent
        self.init_ui()

    def init_ui(self):
        self.setStyleSheet("""
            QDialog { background-color: #0a0a0a; color: #ffffff; font-family: 'Segoe UI', 'Microsoft YaHei'; }
            QGroupBox { 
                border: 1px solid #2a2a2a; border-radius: 12px; margin-top: 25px; 
                padding-top: 25px; color: #00a2ff; font-weight: bold; font-size: 14px;
            }
            QLabel { color: #aaaaaa; font-size: 12px; }
            QPushButton { 
                background-color: #1e1e1e; color: white; border-radius: 8px; 
                padding: 12px; border: 1px solid #333; min-width: 100px;
            }
            QPushButton:hover { background-color: #2a2a2a; border-color: #00a2ff; }
            QComboBox { background: #151515; color: white; border: 1px solid #333; padding: 8px; border-radius: 6px; }
            QCheckBox { color: #dddddd; font-size: 13px; spacing: 10px; }
            QSlider::groove:horizontal { height: 6px; background: #222; border-radius: 3px; }
            QSlider::handle:horizontal { background: #00a2ff; width: 20px; height: 20px; margin: -7px 0; border-radius: 10px; }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 10, 25, 25)

        render_group = QGroupBox("视觉渲染引擎 (V7.1 VFX)")
        l_ren = QVBoxLayout()
        self.mode_color = QRadioButton("极简纯色"); self.mode_img = QRadioButton("壁纸背景"); self.mode_glass = QRadioButton("毛玻璃特效")
        m = self.temp_settings.get("background_type", "blur")
        if m == "image": self.mode_img.setChecked(True)
        elif m == "blur": self.mode_glass.setChecked(True)
        else: self.mode_color.setChecked(True)
        l_ren.addWidget(self.mode_color); l_ren.addWidget(self.mode_img); l_ren.addWidget(self.mode_glass)
        
        l_ren.addWidget(QLabel("模糊强度:"))
        self.slider_blur = QSlider(Qt.Orientation.Horizontal); self.slider_blur.setRange(0, 100)
        self.slider_blur.setValue(self.temp_settings.get("blur_radius", 45))
        l_ren.addWidget(self.slider_blur)

        l_ren.addWidget(QLabel("全局不透明度:"))
        self.slider_op = QSlider(Qt.Orientation.Horizontal); self.slider_op.setRange(5, 100)
        self.slider_op.setValue(self.temp_settings.get("opacity", 90))
        l_ren.addWidget(self.slider_op)

        self.btn_img = QPushButton("浏览背景图..."); self.btn_img.clicked.connect(self.select_image)
        l_ren.addWidget(self.btn_img); render_group.setLayout(l_ren); layout.addWidget(render_group)

        font_group = QGroupBox("字体与显示")
        l_font = QVBoxLayout()
        h_font_size = QHBoxLayout()
        self.slider_font_size = QSlider(Qt.Orientation.Horizontal); self.slider_font_size.setRange(20, 300)
        self.slider_font_size.setValue(self.temp_settings.get("font_size", 85))
        self.label_font_val = QLabel(f"{self.slider_font_size.value()}px")
        h_font_size.addWidget(self.slider_font_size); h_font_size.addWidget(self.label_font_val)
        l_font.addLayout(h_font_size)
        self.font_combo = QComboBox(); self.font_combo.addItems(QFontDatabase.families())
        self.font_combo.setCurrentText(self.temp_settings.get("font_family", "Segoe UI"))
        l_font.addWidget(self.font_combo)
        self.check_seconds = QCheckBox("显示秒针"); self.check_seconds.setChecked(self.temp_settings.get("show_seconds", True))
        l_font.addWidget(self.check_seconds)
        font_group.setLayout(l_font); layout.addWidget(font_group)

        logic_group = QGroupBox("核心功能")
        l_log = QVBoxLayout()
        self.check_ontop = QCheckBox("始终置顶"); self.check_ontop.setChecked(self.temp_settings.get("always_on_top", True))
        l_log.addWidget(self.check_ontop)
        self.tz_combo = QComboBox(); self.tz_combo.addItems(["Local", "UTC", "Asia/Shanghai", "America/New_York"])
        self.tz_combo.setCurrentText(self.temp_settings.get("timezone", "Local"))
        l_log.addWidget(self.tz_combo)
        logic_group.setLayout(l_log); layout.addWidget(logic_group)

        btns = QHBoxLayout(); btn_ok = QPushButton("保存并应用"); btn_ok.clicked.connect(self.accept)
        btn_can = QPushButton("丢弃更改"); btn_can.clicked.connect(self.reject)
        btns.addWidget(btn_ok); btns.addWidget(btn_can); layout.addLayout(btns)

        self.slider_font_size.valueChanged.connect(lambda v: self.label_font_val.setText(f"{v}px"))
        for w in [self.tz_combo, self.font_combo, self.slider_blur, self.slider_op, 
                  self.mode_color, self.mode_img, self.mode_glass, self.check_seconds, 
                  self.check_ontop, self.slider_font_size]:
            if isinstance(w, QSlider): w.valueChanged.connect(self.apply_preview)
            elif isinstance(w, QComboBox): w.currentTextChanged.connect(self.apply_preview)
            elif isinstance(w, QCheckBox): w.stateChanged.connect(self.apply_preview)
            else: w.toggled.connect(self.apply_preview)

    def select_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择壁纸", "", "Images (*.png *.jpg *.jpeg)")
        if path:
            self.temp_settings["image_path"] = path
            self.mode_glass.setChecked(True)
            self.apply_preview()

    def apply_preview(self):
        mode = "color"
        if self.mode_img.isChecked(): mode = "image"
        if self.mode_glass.isChecked(): mode = "blur"
        self.temp_settings.update({
            "timezone": self.tz_combo.currentText(), "font_family": self.font_combo.currentText(),
            "font_size": self.slider_font_size.value(), "opacity": self.slider_op.value(),
            "blur_radius": self.slider_blur.value(), "background_type": mode,
            "show_seconds": self.check_seconds.isChecked(), "always_on_top": self.check_ontop.isChecked()
        })
        if self.parent_ref:
            self.parent_ref.settings.update(self.temp_settings)
            self.parent_ref.apply_settings()

class ClockApp(QWidget):
    """Fluent Clock Pro V7.1 - 增强拖影核心"""
    def __init__(self):
        super().__init__()
        self.settings = {
            "font_size": 85, "font_family": "Segoe UI Variable Display",
            "opacity": 90, "blur_radius": 45, "timezone": "Local",
            "background_type": "blur", "background_value": "#151515",
            "image_path": "", "show_seconds": True, "always_on_top": True,
            "window_radius": 25, "window_size": [480, 180]
        }
        
        self.particles = []
        self.ghost_positions = []
        self._cached_blur_pixmap = None
        self._dragging = False
        self._drag_pos = QPoint()
        
        self.load_config()
        self.init_ui()
        self.init_tray()
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_time_label)
        self.timer.start(1000)

        self.vfx_timer = QTimer(self)
        self.vfx_timer.timeout.connect(self.update_vfx)
        self.vfx_timer.start(16)
        
        self.update_time_label()

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                    self.settings.update(json.load(f))
            except: pass

    def save_config(self):
        try:
            with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f, indent=4)
        except: pass

    def init_ui(self):
        self._set_window_flags()
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMouseTracking(True)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(GHOST_MARGIN, GHOST_MARGIN, GHOST_MARGIN, GHOST_MARGIN)
        self.time_label = QLabel("Loading...")
        self.time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.time_label)
        
        ws = self.settings.get("window_size", [480, 180])
        self.resize(ws[0] + 2 * GHOST_MARGIN, ws[1] + 2 * GHOST_MARGIN)
        self.apply_settings()
        
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.show_menu)
        self.show()

    def _set_window_flags(self):
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
        if self.settings.get("always_on_top", True):
            flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)

    def apply_settings(self):
        is_top = self.settings.get("always_on_top", True)
        if (self.windowFlags() & Qt.WindowType.WindowStaysOnTopHint) != (is_top and Qt.WindowType.WindowStaysOnTopHint):
            self._set_window_flags()
            self.show()

        b_type = self.settings.get("background_type", "color")
        path = self.settings.get("image_path", "")
        if not path or not os.path.exists(path):
            path = resource_path("bg.png")

        if b_type in ["image", "blur"] and os.path.exists(path):
            original = QPixmap(path)
            if not original.isNull():
                self._cached_blur_pixmap = self._process_blur(original) if b_type == "blur" else original
            else: self._cached_blur_pixmap = None
        else: self._cached_blur_pixmap = None

        font = QFont(self.settings.get("font_family", "Segoe UI"), self.settings.get("font_size", 85), QFont.Weight.DemiBold)
        self.time_label.setFont(font)
        self.time_label.setStyleSheet("color: white; background: transparent;")
        self.update()

    def _process_blur(self, pixmap):
        radius = self.settings.get("blur_radius", 45)
        target_pix = pixmap.scaled(600, 400, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
        scene = QGraphicsScene()
        item = QGraphicsPixmapItem(target_pix)
        blur = QGraphicsBlurEffect()
        blur.setBlurRadius(radius)
        blur.setBlurHints(QGraphicsBlurEffect.BlurHint.QualityHint)
        item.setGraphicsEffect(blur)
        scene.addItem(item)
        result = QPixmap(target_pix.size())
        result.fill(QColor(25, 25, 25))
        painter = QPainter(result)
        scene.render(painter)
        painter.end()
        return result

    def update_vfx(self):
        for p in self.particles[:]:
            p.update()
            if p.life <= 0:
                self.particles.remove(p)
        
        if self._dragging:
            curr_pos = self.pos()
            if not self.ghost_positions or self.ghost_positions[-1] != curr_pos:
                self.ghost_positions.append(curr_pos)
                if len(self.ghost_positions) > 30:
                    self.ghost_positions.pop(0)
        else:
            if self.ghost_positions:
                self.ghost_positions.pop(0)
                
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        content_rect = self.rect().adjusted(GHOST_MARGIN, GHOST_MARGIN, -GHOST_MARGIN, -GHOST_MARGIN)
        radius = self.settings.get("window_radius", 25)

        # --- 1. 绘制扩展拖影 ---
        if self.ghost_positions:
            for i, g_pos in enumerate(self.ghost_positions):
                offset = g_pos - self.pos()
                alpha = int((i + 1) * (130 / len(self.ghost_positions)))
                painter.setOpacity(alpha / 255.0)
                
                ghost_rect = QRectF(content_rect).translated(offset.x(), offset.y())
                path = QPainterPath()
                path.addRoundedRect(ghost_rect, radius, radius)
                painter.fillPath(path, QBrush(QColor(200, 200, 255, 40)))

        # --- 2. 绘制主体 ---
        painter.setOpacity(1.0)
        opacity_val = self.settings.get("opacity", 90) / 100.0
        
        path = QPainterPath()
        path.addRoundedRect(QRectF(content_rect), radius, radius)
        
        painter.save()
        painter.setClipPath(path)

        painter.fillPath(path, QBrush(QColor(15, 15, 15, 240)))

        if self._cached_blur_pixmap:
            painter.setOpacity(opacity_val)
            scaled = self._cached_blur_pixmap.scaled(content_rect.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
            painter.drawPixmap(content_rect.left() + (content_rect.width()-scaled.width())//2, 
                               content_rect.top() + (content_rect.height()-scaled.height())//2, scaled)
            painter.setOpacity(0.2)
            painter.fillPath(path, QBrush(Qt.GlobalColor.black))
            painter.setOpacity(1.0)
        else:
            c = QColor(self.settings.get("background_value", "#151515"))
            c.setAlpha(int(opacity_val * 255))
            painter.fillPath(path, QBrush(c))

        # --- 修复 QLinearGradient 构造函数报错 ---
        # 显式使用 QPointF(content_rect.topLeft()) 转换
        grad = QLinearGradient(QPointF(content_rect.topLeft()), QPointF(content_rect.bottomRight()))
        grad.setColorAt(0, QColor(255, 255, 255, 60))
        grad.setColorAt(1, QColor(255, 255, 255, 15))
        painter.setPen(QPen(grad, 1.2))
        painter.drawPath(path)
        painter.restore()

        # --- 3. 绘制彩色烟花粒子 ---
        for p in self.particles:
            color = p.color
            color.setAlphaF(p.life)
            painter.setBrush(QBrush(color))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(p.pos, p.size, p.size)

    def update_time_label(self):
        try:
            tz_str = self.settings.get("timezone", "Local")
            now = datetime.now() if tz_str == "Local" else datetime.now(pytz.timezone(tz_str))
            fmt = "%H:%M:%S" if self.settings.get("show_seconds", True) else "%H:%M"
            self.time_label.setText(now.strftime(fmt))
        except: self.time_label.setText("Error")

    def mousePressEvent(self, event):
        local_pos = event.position().toPoint()
        inner_pos = local_pos - QPoint(GHOST_MARGIN, GHOST_MARGIN)
        content_w = self.width() - 2 * GHOST_MARGIN
        content_h = self.height() - 2 * GHOST_MARGIN

        if event.button() == Qt.MouseButton.LeftButton:
            margin = 15
            edges = Qt.Edge(0)
            if 0 <= inner_pos.x() <= content_w and 0 <= inner_pos.y() <= content_h:
                if inner_pos.x() < margin: edges |= Qt.Edge.LeftEdge
                if inner_pos.x() > content_w - margin: edges |= Qt.Edge.RightEdge
                if inner_pos.y() < margin: edges |= Qt.Edge.TopEdge
                if inner_pos.y() > content_h - margin: edges |= Qt.Edge.BottomEdge
                
                if edges:
                    self.windowHandle().startSystemResize(edges)
                else:
                    self._dragging = True
                    self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                    self.ghost_positions = [self.pos()]

    def mouseMoveEvent(self, event):
        if self._dragging:
            new_pos = event.globalPosition().toPoint() - self._drag_pos
            self.move(new_pos)
            for _ in range(3):
                self.particles.append(Particle(event.position()))

    def mouseReleaseEvent(self, event):
        self._dragging = False
        self.settings["window_size"] = [self.width() - 2 * GHOST_MARGIN, self.height() - 2 * GHOST_MARGIN]
        self.save_config()

    def init_tray(self):
        self.tray = QSystemTrayIcon(self)
        pix = QPixmap(32, 32); pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix); p.setBrush(QColor("#00a2ff")); p.drawEllipse(4, 4, 24, 24); p.end()
        self.tray.setIcon(QIcon(pix))
        menu = QMenu()
        menu.addAction("配置中心", self.open_settings)
        menu.addAction("退出程序", QApplication.instance().quit)
        self.tray.setContextMenu(menu); self.tray.show()

    def show_menu(self, pos):
        inner_rect = QRect(GHOST_MARGIN, GHOST_MARGIN, self.width()-2*GHOST_MARGIN, self.height()-2*GHOST_MARGIN)
        if inner_rect.contains(pos):
            menu = QMenu(self)
            menu.addAction("配置中心", self.open_settings)
            menu.addSeparator()
            menu.addAction("退出程序", QApplication.instance().quit)
            menu.exec(self.mapToGlobal(pos))

    def open_settings(self):
        d = SettingsDialog(self.settings, self)
        if d.exec() == QDialog.DialogCode.Accepted:
            self.save_config()
            self.apply_settings()
        else:
            self.load_config()
            self.apply_settings()

if __name__ == "__main__":
    os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    clock = ClockApp()
    sys.exit(app.exec())