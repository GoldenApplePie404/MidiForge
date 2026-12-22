"""蔚蓝档案（Blue Archive）风格主题令牌与全局 QSS。

设计口径：
- 主色只使用青蓝 #72DAFF、浅蓝 #EAF4FF、白 #FFFFFF、黄 #FFD340 四种按钮填充；
- 藏青 #2D4664 / 深蓝 #2D4C72 用于正文、标题块、描边与结构；
- 浅蓝 #D9EEFB 为窗口底色，内容卡为白底 + 青色左边线；
- 错误只通过文字/图标/描边颜色表达，不使用红色填充按钮；
- UI 不使用紫色。
保留旧常量名，插件无需同步修改即可获取新主题色。
"""

from pathlib import Path

# ---- 基础令牌 ----
BG = "#D9EEFB"          # 窗口背景：浅蓝
PANEL = "#FFFFFF"       # 面板 / 卡片底色
CARD = "#FFFFFF"        # 旧代码中的卡片底色
PRIMARY = "#72DAFF"     # 青蓝：主操作、强调
ACCENT = "#FFD340"      # 黄色：少量确认 / 强调
TEXT = "#2D4664"        # 藏青：正文
MUTED = "#4C5866"       # 蓝灰：次要文字
ERROR = "#9B3A3A"       # 暗红：只用于错误文字 / 描边
BORDER = "#C8DFF0"      # 浅蓝描边

# ---- BA 语义令牌 ----
INK = "#2D4664"         # 藏青内容色
NAVY = "#2D4C72"        # 深蓝结构色
CYAN = "#72DAFF"        # 青蓝按钮面 / 装饰
PALE = "#EAF4FF"        # 浅蓝按钮面
WHITE = "#FFFFFF"       # 白色按钮面
YELLOW = "#FFD340"      # 黄色按钮面
YELLOW_LINE = "#FFEE00"  # 标题黄色细线
PAPER = "#FFFFFF"       # 纸面白
POPUP = "#F4F7F9"       # 弹窗内容区浅灰
FIELD = "#F3F8FC"       # 输入框底色
FIELD_BORDER = "#A6BFD1"  # 输入框描边
TABLE_ALT = "#F4FAFF"   # 表格交替行
SELECTED = "#CDEFFF"    # 选中行底色
HOVER = "#D6F3FF"       # 悬停浅蓝
PRESS = "#5BCBF2"       # 按下青蓝
DISABLED_BG = "#DCE3E9"  # 禁用底色
DISABLED_TEXT = "#617386"  # 禁用文字
ICON = "#466397"        # 蓝灰图标色

_ASSETS = Path(__file__).resolve().parent / "assets" / "ba"
_CHECK_URI = (_ASSETS / "check.svg").as_uri()
_CHECK_MINUS_URI = (_ASSETS / "check-minus.svg").as_uri()

GLOBAL_QSS = f"""
* {{
    font-family: "Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI", sans-serif;
}}
QWidget {{
    background-color: transparent;
    color: {TEXT};
}}
QMainWindow, QDialog {{
    background-color: {BG};
}}
QFrame#panel {{
    background-color: {PAPER};
    border: 1px solid {BORDER};
    border-left: 5px solid {CYAN};
    border-radius: 10px;
}}
QLabel {{
    background-color: transparent;
    color: {TEXT};
}}
QLabel:disabled {{
    color: {DISABLED_TEXT};
}}
QLabel#sectionTitle {{
    color: {NAVY};
    font-size: 14px;
    font-weight: 800;
    border-left: 5px solid {CYAN};
    padding-left: 8px;
}}

/* ---- 按钮：四种填充 + 描边 / 文字形态 ---- */
QPushButton {{
    background-color: {PALE};
    color: {INK};
    border: 1px solid #9FD3EF;
    border-radius: 6px;
    padding: 6px 14px;
    min-height: 22px;
    font-weight: 600;
}}
QPushButton:hover {{
    background-color: {HOVER};
    border-color: {CYAN};
}}
QPushButton:pressed {{
    background-color: {CYAN};
    border-color: #4FB9DF;
}}
QPushButton:checked {{
    background-color: {CYAN};
    color: {INK};
    border-color: #4FB9DF;
}}
QPushButton:focus {{
    border: 2px solid {NAVY};
    padding: 5px 13px;
}}
QPushButton:disabled {{
    background-color: {DISABLED_BG};
    color: {DISABLED_TEXT};
    border-color: #C9D5DF;
}}
QPushButton:default {{
    background-color: {CYAN};
    color: {INK};
    border-color: #4FB9DF;
}}
QPushButton[ba="primary"] {{
    background-color: {CYAN};
    color: {INK};
    border-color: #4FB9DF;
}}
QPushButton[ba="primary"]:hover {{
    background-color: #8BE2FF;
}}
QPushButton[ba="primary"]:pressed,
QPushButton[ba="primary"]:checked {{
    background-color: {PRESS};
}}
QPushButton[ba="primary"]:disabled {{
    background-color: {DISABLED_BG};
    color: {DISABLED_TEXT};
    border-color: #C9D5DF;
}}
QPushButton[ba="accent"] {{
    background-color: {YELLOW};
    color: {NAVY};
    border-color: #E3BC2B;
}}
QPushButton[ba="accent"]:hover {{
    background-color: #FFE06B;
}}
QPushButton[ba="accent"]:pressed,
QPushButton[ba="accent"]:checked {{
    background-color: #F2C22F;
}}
QPushButton[ba="accent"]:disabled {{
    background-color: {DISABLED_BG};
    color: {DISABLED_TEXT};
    border-color: #C9D5DF;
}}
QPushButton[ba="pale"] {{
    background-color: {PALE};
    color: {INK};
    border-color: #9FD3EF;
}}
QPushButton[ba="white"] {{
    background-color: {WHITE};
    color: {INK};
    border-color: {BORDER};
}}
QPushButton[ba="white"]:hover {{
    background-color: {PALE};
    border-color: {CYAN};
}}
QPushButton[ba="white"]:pressed,
QPushButton[ba="white"]:checked {{
    background-color: {CYAN};
}}
QPushButton[ba="white"]:disabled {{
    background-color: {DISABLED_BG};
    color: {DISABLED_TEXT};
}}
QPushButton[ba="ghost"] {{
    background-color: transparent;
    color: {NAVY};
    border-color: transparent;
}}
QPushButton[ba="ghost"]:hover {{
    background-color: {PALE};
    border-color: {BORDER};
}}
QPushButton[ba="ghost"]:pressed {{
    background-color: {CYAN};
}}

/* ---- 输入类控件 ---- */
QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit {{
    background-color: {FIELD};
    color: {INK};
    border: 1px solid {FIELD_BORDER};
    border-radius: 4px;
    padding: 4px 8px;
    min-height: 22px;
    selection-background-color: {CYAN};
    selection-color: {INK};
}}
QComboBox:hover, QSpinBox:hover, QDoubleSpinBox:hover, QLineEdit:hover {{
    border-color: {ICON};
}}
QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QLineEdit:focus {{
    border: 2px solid {ICON};
    padding: 3px 7px;
}}
QComboBox:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled, QLineEdit:disabled {{
    background-color: {DISABLED_BG};
    color: {DISABLED_TEXT};
    border-color: #C9D5DF;
}}
QComboBox QAbstractItemView {{
    background-color: {WHITE};
    color: {INK};
    border: 1px solid {FIELD_BORDER};
    selection-background-color: {SELECTED};
    selection-color: {INK};
    outline: 0;
}}
QPlainTextEdit, QTextEdit {{
    background-color: {FIELD};
    color: {INK};
    border: 1px solid {FIELD_BORDER};
    border-radius: 6px;
    padding: 4px 6px;
    selection-background-color: {CYAN};
    selection-color: {INK};
}}
QPlainTextEdit:focus, QTextEdit:focus {{
    border-color: {ICON};
}}
QScrollArea {{
    background: transparent;
    border: none;
}}

/* ---- 表格 / 列表 ---- */
QTableWidget, QTableView, QListWidget, QTreeWidget {{
    background-color: {WHITE};
    alternate-background-color: {TABLE_ALT};
    gridline-color: #D7E8F4;
    color: {INK};
    border: 1px solid #D4E5F1;
    border-radius: 6px;
    selection-background-color: {SELECTED};
    selection-color: {INK};
    outline: 0;
}}
QTableWidget::item, QTableView::item, QListWidget::item {{
    padding: 4px 6px;
}}
QTableWidget::item:selected, QTableView::item:selected, QListWidget::item:selected {{
    background-color: {SELECTED};
    color: {INK};
}}
QTableWidget::item:disabled, QTableView::item:disabled {{
    color: {DISABLED_TEXT};
}}
QHeaderView {{
    background-color: {PALE};
}}
QHeaderView::section {{
    background-color: {PALE};
    color: {NAVY};
    border: none;
    border-right: 1px solid #D4E5F1;
    border-bottom: 1px solid {BORDER};
    padding: 6px 8px;
    font-weight: 700;
}}
QTableCornerButton::section {{
    background-color: {PALE};
    border: none;
    border-bottom: 1px solid {BORDER};
}}

/* ---- 复选框 / 单选框 ---- */
QCheckBox, QRadioButton {{
    color: {INK};
    spacing: 6px;
    background: transparent;
}}
QCheckBox::indicator, QRadioButton::indicator {{
    width: 18px;
    height: 18px;
    border: 1px solid {FIELD_BORDER};
    border-radius: 3px;
    background-color: {WHITE};
}}
QCheckBox::indicator:hover, QRadioButton::indicator:hover {{
    border-color: {ICON};
}}
QCheckBox::indicator:checked {{
    background-color: {CYAN};
    border-color: #3FA9CF;
    image: url("{_CHECK_URI}");
}}
QCheckBox::indicator:indeterminate {{
    background-color: {CYAN};
    border-color: #3FA9CF;
    image: url("{_CHECK_MINUS_URI}");
}}
QCheckBox::indicator:disabled, QRadioButton::indicator:disabled {{
    background-color: #E7EEF4;
    border-color: #C5D3DF;
}}
QRadioButton::indicator {{
    border-radius: 9px;
}}
QRadioButton::indicator:checked {{
    background-color: {CYAN};
    border: 5px solid {WHITE};
}}

/* ---- 页签 ---- */
QTabWidget::pane {{
    border: 1px solid {BORDER};
    border-radius: 8px;
    background-color: {WHITE};
    top: -1px;
}}
QTabBar::tab {{
    background-color: {PALE};
    color: {NAVY};
    border: 1px solid {BORDER};
    border-bottom: none;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    padding: 8px 18px;
    margin-right: 4px;
    min-height: 20px;
    font-weight: 700;
}}
QTabBar::tab:hover {{
    background-color: {HOVER};
}}
QTabBar::tab:selected {{
    background-color: {CYAN};
    color: {INK};
    border-color: #55C4EA;
}}
QTabBar::tab:disabled {{
    background-color: #EEF4F8;
    color: {DISABLED_TEXT};
}}

/* ---- 菜单 / 状态栏 / 提示 ---- */
QMenuBar {{
    background-color: {WHITE};
    color: {INK};
    border-bottom: 1px solid #D4E5F1;
    padding: 2px 6px;
}}
QMenuBar::item {{
    background-color: transparent;
    color: {NAVY};
    padding: 6px 12px;
    border-radius: 4px;
    font-weight: 700;
}}
QMenuBar::item:selected, QMenuBar::item:pressed {{
    background-color: {PALE};
    color: {INK};
}}
QMenu {{
    background-color: #F7FAFC;
    color: {INK};
    border: 1px solid #BBD6E8;
    border-radius: 6px;
    padding: 4px;
}}
QMenu::item {{
    padding: 7px 20px;
    border-radius: 3px;
    background-color: transparent;
}}
QMenu::item:selected {{
    background-color: #CFF0FC;
    color: {INK};
}}
QMenu::item:disabled {{
    color: {DISABLED_TEXT};
}}
QMenu::separator {{
    height: 1px;
    background-color: {BORDER};
    margin: 4px 8px;
}}
QStatusBar {{
    background-color: {PALE};
    color: {MUTED};
    border-top: 1px solid {BORDER};
}}
QStatusBar::item {{
    border: none;
}}
QToolTip {{
    background-color: {NAVY};
    color: {WHITE};
    border: 1px solid {CYAN};
    padding: 4px 6px;
}}

/* ---- 滚动条 / 滑杆 ---- */
QScrollBar:vertical {{
    background-color: #E6F2FA;
    width: 10px;
    margin: 0;
    border: none;
    border-radius: 5px;
}}
QScrollBar::handle:vertical {{
    background-color: #9FD9F5;
    min-height: 24px;
    border-radius: 4px;
    margin: 1px;
}}
QScrollBar::handle:vertical:hover {{
    background-color: {PRIMARY};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
    background: none;
    border: none;
}}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: transparent;
}}
QScrollBar:horizontal {{
    background-color: #E6F2FA;
    height: 10px;
    margin: 0;
    border: none;
    border-radius: 5px;
}}
QScrollBar::handle:horizontal {{
    background-color: #9FD9F5;
    min-width: 24px;
    border-radius: 4px;
    margin: 1px;
}}
QScrollBar::handle:horizontal:hover {{
    background-color: {PRIMARY};
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0;
    background: none;
    border: none;
}}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
    background: transparent;
}}
QSlider::groove:horizontal {{
    background-color: #D7E8F4;
    height: 4px;
    border-radius: 2px;
}}
QSlider::sub-page:horizontal {{
    background-color: {CYAN};
    border-radius: 2px;
}}
QSlider::handle:horizontal {{
    background-color: {WHITE};
    border: 2px solid {CYAN};
    width: 16px;
    height: 16px;
    margin: -8px 0;
    border-radius: 10px;
}}
QSlider::handle:horizontal:hover {{
    border-color: {ICON};
}}
QSlider::groove:vertical {{
    background-color: #D7E8F4;
    width: 4px;
    border-radius: 2px;
}}
QSlider::add-page:vertical {{
    background-color: {CYAN};
    border-radius: 2px;
}}
QSlider::handle:vertical {{
    background-color: {WHITE};
    border: 2px solid {CYAN};
    width: 16px;
    height: 16px;
    margin: 0 -8px;
    border-radius: 10px;
}}

/* ---- 进度条 / 分割条 / 弹窗按钮盒 ---- */
QProgressBar {{
    background-color: #E2EAF0;
    border: none;
    border-radius: 3px;
    height: 6px;
    text-align: center;
    color: {INK};
}}
QProgressBar::chunk {{
    background-color: {CYAN};
    border-radius: 3px;
}}
QSplitter::handle {{
    background-color: #D7E9F5;
}}
QMessageBox {{
    background-color: {POPUP};
}}
QDialogButtonBox QPushButton {{
    min-width: 84px;
}}
"""
