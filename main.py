import sys
import os
import socket
from datetime import datetime
import json
import pymysql
from PyQt5 import QtWidgets, QtCore, QtGui
import traceback
import logging
from logging.handlers import RotatingFileHandler

os.environ["CRYPTOGRAPHY_OPENSSL_NO_LEGACY"] = "1"
CONFIG_DIR = r"D:\SignInClient"
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")
LOG_FILE = os.path.join(CONFIG_DIR, "signin_app.log")

DB_CONFIG = {
    "host": "192.168.3.12",  # MySQL 服务器地址
    "user": "gyl",  # MySQL 用户名
    "password": "123456",  # MySQL 密码
    "database": "nsyy_gyl",  # 数据库名称
}


class SignInReminder(QtWidgets.QWidget):
    def setup_logging(self):
        """设置日志系统"""
        os.makedirs(CONFIG_DIR, exist_ok=True)

        # 创建logger
        self.logger = logging.getLogger('SignInApp')
        self.logger.setLevel(logging.DEBUG)

        # 防止重复添加handler
        if not self.logger.handlers:
            # 创建formatter
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )

            # 文件handler，自动轮转，最大5MB，保留3个备份
            file_handler = RotatingFileHandler(
                LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=3, encoding='utf-8'
            )
            file_handler.setLevel(logging.DEBUG)
            file_handler.setFormatter(formatter)

            # 控制台handler
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)
            console_handler.setFormatter(formatter)

            # 添加handler到logger
            self.logger.addHandler(file_handler)
            self.logger.addHandler(console_handler)

        self.logger.info("=" * 50)
        self.logger.info("签到应用程序启动")
        self.logger.info(f"日志文件位置: {LOG_FILE}")

    def resource_path(self, relative_path):
        import sys, os
        if hasattr(sys, '_MEIPASS'):
            return os.path.join(sys._MEIPASS, relative_path)
        return os.path.join(os.path.abspath("."), relative_path)

    def __init__(self):
        super().__init__()

        # 先设置日志
        self.setup_logging()
        self.logger.info("初始化应用程序界面")

        self.init_ui()
        self.load_config()

        # 设置图标
        icon_path = self.resource_path('icon.ico')
        if not os.path.exists(icon_path):
            self.logger.warning(f"图标文件不存在: {icon_path}")
            # 创建一个默认图标
            pixmap = QtGui.QPixmap(32, 32)
            pixmap.fill(QtGui.QColor("blue"))
            icon = QtGui.QIcon(pixmap)
        else:
            icon = QtGui.QIcon(icon_path)
            self.logger.info("图标加载成功")

        # 检查系统是否支持托盘图标
        if not QtWidgets.QSystemTrayIcon.isSystemTrayAvailable():
            self.logger.error("系统不支持托盘图标")
            QtWidgets.QMessageBox.critical(None, "系统错误", "该系统不支持托盘图标")
            return

        if not QtWidgets.QSystemTrayIcon.supportsMessages():
            self.logger.warning("系统不支持托盘消息")

        # 托盘图标
        self.tray_icon = QtWidgets.QSystemTrayIcon(icon, self)
        self.tray_icon.setToolTip("签到提醒工具")

        # 创建右键菜单
        self.tray_menu = QtWidgets.QMenu()

        # 显示主窗口菜单项
        self.show_action = self.tray_menu.addAction("显示主窗口")
        self.show_action.triggered.connect(self.show_main_window)

        # 设置菜单项
        self.settings_action = self.tray_menu.addAction("设置提醒时间段")
        self.settings_action.triggered.connect(self.show_time_settings)

        # 重新签到菜单项
        self.re_sign_action = self.tray_menu.addAction("重新签到")
        self.re_sign_action.triggered.connect(self.show_popup)

        # 分隔线
        self.tray_menu.addSeparator()

        # 退出菜单项
        self.exit_action = self.tray_menu.addAction("退出")
        self.exit_action.triggered.connect(self.exit_app)

        # 设置托盘图标的上下文菜单
        self.tray_icon.setContextMenu(self.tray_menu)

        # 连接托盘图标的激活信号（点击事件）
        self.tray_icon.activated.connect(self.on_tray_icon_activated)

        # 显示托盘图标
        if self.tray_icon.isSystemTrayAvailable():
            self.tray_icon.show()
            self.logger.info("托盘图标设置完成")
        else:
            self.logger.error("无法显示托盘图标")

        # 设置定时器每2分钟检查一次
        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.check_reminder)
        self.timer.start(self.config['reminder_interval'] * 60 * 1000)
        self.logger.info(f"定时器启动，检查间隔: {self.config['reminder_interval']} 分钟")

    def init_ui(self):
        # 样式表常量
        STYLESHEET = {
            'label': "font-size: 22px; font-weight: bold;",
            'button': """
                    font-size: 20px; 
                    padding: 20px 30px;
                    background-color: #4CAF50;
                    color: white;
                    border: none;
                    border-radius: 5px;
                """,
            'button_hover': """
                    font-size: 20px; 
                    padding: 20px 30px;
                    background-color: #45a049;
                    color: white;
                    border: none;
                    border-radius: 5px;
                """
        }
        """初始化界面"""
        self.logger.info("初始化用户界面")
        self.setWindowTitle("签到提醒")
        self.resize(600, 300)
        self.setWindowIcon(QtGui.QIcon(self.resource_path('icon.ico')))

        # 创建控件
        self.label = QtWidgets.QLabel("请点击下方按钮进行签到", self)
        self.label.setAlignment(QtCore.Qt.AlignCenter)
        self.label.setStyleSheet(STYLESHEET['label'])

        self.sign_btn = QtWidgets.QPushButton("签到", self)
        self.sign_btn.clicked.connect(self.sign_in)
        self.sign_btn.setStyleSheet(STYLESHEET['button'])

        # 添加悬停效果
        self.sign_btn.enterEvent = lambda e: self.sign_btn.setStyleSheet(STYLESHEET['button_hover'])
        self.sign_btn.leaveEvent = lambda e: self.sign_btn.setStyleSheet(STYLESHEET['button'])

        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(self.label)
        layout.addWidget(self.sign_btn)
        self.logger.info("用户界面初始化完成")

        # # 增加按钮和字体的大小
        # self.label = QtWidgets.QLabel("请点击下方按钮进行签到", self)
        # self.label.setAlignment(QtCore.Qt.AlignCenter)
        # self.label.setStyleSheet("font-size: 16px;")
        #
        # self.sign_btn = QtWidgets.QPushButton("签到", self)
        # self.sign_btn.clicked.connect(self.sign_in)
        # self.sign_btn.setStyleSheet("font-size: 18px; padding: 10px 20px;")
        #
        # layout = QtWidgets.QVBoxLayout(self)
        # layout.addWidget(self.label)
        # layout.addWidget(self.sign_btn)
        # self.logger.info("用户界面初始化完成")

    def show_warning_message(self, title, message):
        """显示自定义样式的警告消息框"""
        msg_box = QtWidgets.QMessageBox(self)
        msg_box.setWindowTitle(title)
        msg_box.setText(message)
        msg_box.setIcon(QtWidgets.QMessageBox.Warning)

        # 设置样式
        msg_box.setStyleSheet("""
            QMessageBox {
                background-color: white;
                min-width: 400px;
                min-height: 200px;
            }
            QMessageBox QLabel {
                font-size: 19px;
                color: #d35400;
                font-weight: bold;
                padding: 10px;
            }
            QMessageBox QPushButton {
                font-size: 13px;
                background-color: #f39c12;
                color: white;
                border: none;
                padding: 8px 15px;
                border-radius: 4px;
                min-width: 80px;
            }
            QMessageBox QPushButton:hover {
                background-color: #e67e22;
            }
            QMessageBox QPushButton:pressed {
                background-color: #d35400;
            }
        """)

        # 设置按钮
        msg_box.setStandardButtons(QtWidgets.QMessageBox.Ok)
        msg_box.setDefaultButton(QtWidgets.QMessageBox.Ok)

        # 调整大小
        msg_box.resize(400, 200)

        return msg_box.exec_()

    def load_config(self):
        """加载配置文件，若文件不存在则初始化生成"""
        self.logger.info(f"加载配置文件: {CONFIG_FILE}")
        if not os.path.exists(CONFIG_FILE):
            self.logger.info("配置文件不存在，创建默认配置")
            self.config = {
                "morning_start": "07:00",
                "morning_end": "11:00",
                "afternoon_start": "13:50",
                "afternoon_end": "16:00",
                "reminder_count": 300,  # 默认提醒次数为 10
                "reminder_interval": 1  # 默认提醒间隔为 2 分钟
            }
            self.save_config()  # 配置文件初始化
            self.logger.info("默认配置文件创建完成")
        else:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                self.config = json.load(f)
            self.logger.info("配置文件加载成功")

    def save_config(self):
        """保存配置到文件"""
        self.logger.info("保存配置文件")
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(self.config, f, indent=2)
        self.logger.info("配置文件保存完成")

    def insert_sign_record(self, emp_no, emp_name):
        """插入签到记录到数据库"""
        self.logger.info(f"开始插入签到记录: 员工号={emp_no}, 姓名={emp_name}")
        ip = self.get_ip()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ampm = '1' if datetime.now().hour < 12 else '2'
        current_date = datetime.now().date()

        try:
            with pymysql.connect(**DB_CONFIG) as conn:
                with conn.cursor() as cursor:
                    # 检查是否已签到
                    cursor.execute('''
                                   SELECT *
                                   FROM nsyy_gyl.sign_records
                                   WHERE ip = %s
                                     AND DATE (sign_time) = %s
                                     AND ampm = %s
                                   ''', (ip, current_date, ampm))
                    count = cursor.fetchall()

                    if count:
                        self.logger.info(f"发现已有签到记录，进行更新")
                        # 更新签到记录
                        cursor.execute("UPDATE nsyy_gyl.sign_records SET emp_no = %s, emp_name = %s "
                                       "WHERE ip = %s AND ampm = %s AND DATE(sign_time) = %s",
                                       (emp_no, emp_name, ip, ampm, current_date))
                        self.logger.info("签到记录更新成功")
                    else:
                        self.logger.info("插入新的签到记录")
                        cursor.execute("INSERT INTO nsyy_gyl.sign_records (emp_no, emp_name, ampm, ip, sign_time) "
                                       "VALUES (%s, %s, %s, %s, %s)", (emp_no, emp_name, ampm, ip, now))
                        self.logger.info("签到记录插入成功")
                    conn.commit()

        except Exception as e:
            self.logger.error(f"数据库操作失败: {str(e)}")
            raise

    def get_ip(self):
        """可靠获取本机局域网IP地址（非 127.0.0.1）"""
        try:
            # 创建一个 UDP socket（不会真正发送数据）
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                # 连接到一个外部地址（如 Google DNS 或任意公网 IP）
                # 系统会自动选择默认路由的网卡，并返回其本地 IP
                s.connect(("8.8.8.8", 80))
                ip = s.getsockname()[0]
            self.logger.info(f"获取到IP地址: {ip}")
            return ip
        except Exception as e:
            self.logger.error(f"获取IP地址失败: {str(e)}")
            return "Unknown"

    def check_reminder(self):
        """检查是否需要弹框提醒"""
        current_time = datetime.now().time()
        current_date = datetime.now().date()

        # 从配置中获取时间段
        morning_start = datetime.strptime(self.config["morning_start"], "%H:%M").time()
        morning_end = datetime.strptime(self.config["morning_end"], "%H:%M").time()
        afternoon_start = datetime.strptime(self.config["afternoon_start"], "%H:%M").time()
        afternoon_end = datetime.strptime(self.config["afternoon_end"], "%H:%M").time()

        if (morning_start <= current_time <= morning_end) or (afternoon_start <= current_time <= afternoon_end):
            self.logger.info("当前时间在签到时间段内，进行检查")
            ip = self.get_ip()
            if ip == "Unknown" or not ip:
                self.logger.warning("无法获取当前电脑IP地址")
                self.show_warning_message("提示", "无法获取当前电脑IP地址, 请检查网络.")
                # QtWidgets.QMessageBox.warning(self, "提示", "无法获取当前电脑IP地址, 请检查网络.")
                return

            if self.check_sign_in(ip, current_date):
                self.logger.info("今日已签到，跳过提醒")
                return  # 如果已签到 跳过提醒

            self.logger.info("未检测到签到记录，显示提醒窗口")
            self.show_popup()

    def check_sign_in(self, ip, current_date):
        """检查当天是否已经签到"""
        ampm = '1' if datetime.now().hour < 12 else '2'
        self.logger.debug(f"检查签到: IP={ip}, 日期={current_date}, 时段={ampm}")

        try:
            with pymysql.connect(**DB_CONFIG) as conn:
                with conn.cursor() as cursor:
                    cursor.execute('''
                                   SELECT COUNT(*)
                                   FROM nsyy_gyl.sign_records
                                   WHERE ip = %s
                                     AND DATE (sign_time) = %s
                                     AND ampm = %s
                                   ''', (ip, current_date, ampm))
                    count = cursor.fetchone()[0]

            self.logger.debug(f"签到检查结果: 记录数={count}")
            return count > 0  # 如果已签到，返回 True

        except Exception as e:
            self.logger.error(f"检查签到状态失败: {str(e)}")
            return False

    def get_emp_no(self):
        """获取员工号"""
        self.logger.info("弹出员工号输入对话框")
        # 创建输入对话框
        dialog = QtWidgets.QInputDialog(self)
        dialog.setWindowTitle("签到")
        dialog.setLabelText("请输入员工号：")
        dialog.setTextValue("")

        # 设置对话框大小
        dialog.setFixedSize(400, 250)  # 宽度400像素，高度150像素
        # 使用样式表设置字体大小
        dialog.setStyleSheet("""
            QInputDialog {
                font-size: 14px;
            }
            QLabel {
                font-size: 16px;
                font-weight: bold;
            }
            QLineEdit {
                font-size: 15px;
                padding: 5px;
            }
            QPushButton {
                font-size: 14px;
                min-width: 80px;
                min-height: 30px;
            }
        """)

        ok = dialog.exec_()
        emp_no = dialog.textValue()

        # emp_no, ok = QtWidgets.QInputDialog.getText(self, "签到", "请输入员工号：")
        if ok and emp_no.strip():
            self.logger.info(f"用户输入员工号: {emp_no}")
            return emp_no.strip()
        self.logger.warning("用户未输入员工号或输入为空")
        return None

    def show_popup(self):
        """弹出签到提示框"""
        self.logger.info("显示签到提示窗口")
        self.show()
        self.raise_()
        self.activateWindow()

    def show_main_window(self):
        """显示主窗口"""
        self.logger.info("显示主窗口")
        self.show()
        self.raise_()
        self.activateWindow()

    def sign_in(self):
        """签到逻辑"""
        self.logger.info("开始签到流程")
        try:
            emp_no = self.get_emp_no()
            if not emp_no:
                self.logger.warning("员工号为空，签到取消")
                self.show_warning_message("警告", "员工号不能为空！")
                # QtWidgets.QMessageBox.warning(self, "警告", "员工号不能为空！")
                return

            self.logger.info(f"查询员工信息: {emp_no}")
            emp_name = None

            # 使用参数化查询防止SQL注入
            try:
                with pymysql.connect(**DB_CONFIG) as conn:
                    with conn.cursor() as cursor:
                        cursor.execute("SELECT name FROM nsyy_gyl.appt_doctor WHERE emp_nub = %s", (emp_no,))
                        records = cursor.fetchall()
                        if records:
                            emp_name = records[0][0]
                            self.logger.info(f"找到员工信息: 员工号={emp_no}, 姓名={emp_name}")
                        else:
                            self.logger.warning(f"未找到员工号对应的员工: {emp_no}")
                            self.show_warning_message("警告", "员工号错误 员工号为四位数字")
                            # QtWidgets.QMessageBox.warning(self, "警告", "员工号异常 未找到对应的员工")
                            return
            except Exception as e:
                self.logger.error(f"查询员工信息失败: {str(e)}")
                QtWidgets.QMessageBox.critical(self, "错误", f"查询员工信息失败: {str(e)}")
                return

            if not emp_name:
                self.logger.warning(f"员工姓名为空: {emp_no}")
                self.show_warning_message("警告", "员工号错误 员工号为四位数字")
                # QtWidgets.QMessageBox.warning(self, "警告", "员工号异常 未找到对应的员工")
                return

            # 插入签到记录到数据库
            try:
                self.insert_sign_record(emp_no, emp_name)
                self.logger.info("签到记录保存成功")

                self.show_warning_message("签到成功", f"{emp_name}({emp_no}) 签到成功！ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                # QtWidgets.QMessageBox.information(self, "签到成功", f"员工 {emp_no} {emp_name} 签到成功！")
                self.logger.info("签到完成，隐藏窗口")
                self.hide()  # 隐藏窗口

            except Exception as e:
                self.logger.error(f"保存签到记录失败: {str(e)}")
                QtWidgets.QMessageBox.critical(self, "错误", f"签到失败: {str(e)}")

        except Exception as e:
            self.logger.error(f"签到过程发生未知错误: {str(e)}")
            self.logger.error(traceback.format_exc())
            QtWidgets.QMessageBox.critical(self, "错误", f"签到过程发生未知错误: {str(e)}")

    def show_time_settings(self):
        """显示设置时间段和提醒次数/间隔的窗口"""
        self.logger.info("打开时间设置对话框")
        dialog = TimeSettingsDialog(self.config, self)
        if dialog.exec_():
            new_config = dialog.get_config()
            self.config.update(new_config)  # 更新当前内存中的配置
            self.save_config()  # 保存配置到文件

            # 配置更新后 更新定时器的提醒时间间隔
            self.timer.start(self.config['reminder_interval'] * 60 * 1000)
            self.logger.info(f"配置已更新，新的提醒间隔: {self.config['reminder_interval']} 分钟")

    def exit_app(self):
        """退出应用程序"""
        self.logger.info("用户请求退出应用程序")
        QtWidgets.QApplication.quit()

    def on_tray_icon_activated(self, reason):
        """托盘图标激活事件"""
        self.logger.info(f"托盘图标被激活，原因: {reason}")
        if reason == QtWidgets.QSystemTrayIcon.DoubleClick:
            self.logger.info("双击托盘图标，显示主窗口")
            self.show_main_window()
        elif reason == QtWidgets.QSystemTrayIcon.Trigger:
            self.logger.info("单击托盘图标")
            # 单击可以显示消息或什么都不做

    def closeEvent(self, event):
        """重写关闭事件，最小化到托盘而不是退出"""
        self.logger.info("主窗口关闭事件，最小化到托盘")
        event.ignore()
        self.hide()
        if self.tray_icon.isSystemTrayAvailable():
            self.tray_icon.showMessage(
                "签到提醒",
                "程序已最小化到系统托盘",
                QtWidgets.QSystemTrayIcon.Information,
                2000
            )


class TimeSettingsDialog(QtWidgets.QDialog):
    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.config = config
        self.setWindowTitle("设置提醒时间段")
        self.setFixedSize(300, 300)
        self.setWindowFlags(self.windowFlags() & ~QtCore.Qt.WindowContextHelpButtonHint)

        # 创建输入框用于设置时间段
        self.morning_start_input = QtWidgets.QLineEdit(self.config["morning_start"])
        self.morning_end_input = QtWidgets.QLineEdit(self.config["morning_end"])
        self.afternoon_start_input = QtWidgets.QLineEdit(self.config["afternoon_start"])
        self.afternoon_end_input = QtWidgets.QLineEdit(self.config["afternoon_end"])

        # 提醒次数和间隔输入框
        self.reminder_count_input = QtWidgets.QSpinBox()
        self.reminder_count_input.setRange(1, 100)
        self.reminder_count_input.setValue(self.config["reminder_count"])
        self.reminder_interval_input = QtWidgets.QSpinBox()
        self.reminder_interval_input.setRange(1, 60)
        self.reminder_interval_input.setValue(self.config["reminder_interval"])

        self.save_btn = QtWidgets.QPushButton("保存", self)
        self.save_btn.clicked.connect(self.accept)

        self.cancel_btn = QtWidgets.QPushButton("取消", self)
        self.cancel_btn.clicked.connect(self.reject)

        layout = QtWidgets.QFormLayout(self)
        layout.addRow("早上开始时间", self.morning_start_input)
        layout.addRow("早上结束时间", self.morning_end_input)
        layout.addRow("下午开始时间", self.afternoon_start_input)
        layout.addRow("下午结束时间", self.afternoon_end_input)
        layout.addRow("提醒次数", self.reminder_count_input)
        layout.addRow("提醒间隔 (分钟)", self.reminder_interval_input)

        button_layout = QtWidgets.QHBoxLayout()
        button_layout.addWidget(self.save_btn)
        button_layout.addWidget(self.cancel_btn)

        layout.addRow(button_layout)

    def get_config(self):
        """获取用户设置的时间段和提醒配置"""
        return {
            "morning_start": self.morning_start_input.text(),
            "morning_end": self.morning_end_input.text(),
            "afternoon_start": self.afternoon_start_input.text(),
            "afternoon_end": self.afternoon_end_input.text(),
            "reminder_count": self.reminder_count_input.value(),
            "reminder_interval": self.reminder_interval_input.value()
        }

def excepthook(exc_type, exc_value, exc_tb):
    """全局异常处理"""
    error_msg = ''.join(traceback.format_exception(exc_type, exc_value, exc_tb))
    with open(os.path.join(CONFIG_DIR, "error.log"), 'w', encoding="utf-8") as f:
        f.write(error_msg)

if __name__ == "__main__":
    try:
        sys.excepthook = excepthook
        # 确保应用程序对象在创建任何窗口之前创建
        app = QtWidgets.QApplication(sys.argv)
        app.setQuitOnLastWindowClosed(False)

        # 设置应用程序名称
        app.setApplicationName("签到提醒工具")
        app.setApplicationDisplayName("签到提醒工具")

        # 创建日志目录
        os.makedirs(CONFIG_DIR, exist_ok=True)

        # 创建主窗口
        win = SignInReminder()
        win.hide()

        # 记录应用程序启动信息
        win.logger.info("应用程序启动完成，进入主循环")

        # 运行应用程序
        result = app.exec_()
        win.logger.info("应用程序退出")
        sys.exit(result)

    except Exception as e:
        # 最后的异常捕获
        error_msg = f"应用程序启动失败: {str(e)}\n{traceback.format_exc()}"
        # 确保日志目录存在
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(os.path.join(CONFIG_DIR, "critical_error.log"), 'w', encoding='utf-8') as f:
            f.write(error_msg)
        print(error_msg)
        # 尝试显示错误消息框
        try:
            error_box = QtWidgets.QMessageBox()
            error_box.critical(None, "启动错误", f"应用程序启动失败: {str(e)}")
        except:
            pass
        sys.exit(1)