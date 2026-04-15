import sys
import random
from PyQt5.QtWidgets import QApplication, QLabel, QMainWindow, QMenu, qApp, QGraphicsDropShadowEffect
from PyQt5.QtCore import Qt, QTimer, QPoint, QPropertyAnimation, QEasingCurve, QSequentialAnimationGroup, QSize
from PyQt5.QtGui import QMovie, QIcon
import sys
import os

def resource_path(relative_path):
    """ 获取资源的绝对路径，兼容开发环境和 PyInstaller 打包环境 """
    if hasattr(sys, '_MEIPASS'):
        # PyInstaller 打包后的临时目录
        return os.path.join(sys._MEIPASS, relative_path)
    # 未打包时的当前目录
    return os.path.join(os.path.abspath("."), relative_path)

# 以后引用图片就这样写：
sit_path = resource_path("image/sit.gif")
sit1_path = resource_path("image/sit1.png")
sit2_path = resource_path("image/sit2.png")
walk_path = resource_path("image/walk.gif")
hover_path = resource_path("image/hover.gif")
eat_path = resource_path("image/eat.gif")
drink_path = resource_path("image/drink.gif")
talk_path = resource_path("image/talk.gif")
drag_path = resource_path("image/drag.png")
wow_path = resource_path("image/wow.png")
water_path = resource_path("image/water.png")
food_path = resource_path("image/food.png")
hungry_path = resource_path("image/hungry.png")

class FoodItem(QMainWindow):
    def __init__(self, item_type, pos):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.SubWindow)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        self.label = QLabel(self)
        self.label.setScaledContents(True)
        # 根据类型加载图片：比如 food.png 或 water.png
        # 如果你暂时没有图，可以用纯色块代替测试
        self.img = food_path if item_type == "food" else water_path
        self.label.setPixmap(QIcon(self.img).pixmap(60, 60)) 
        
        self.resize(100, 100)
        self.move(pos)
        self.show()


class DesktopPet(QMainWindow):
    def __init__(self):
        super().__init__()

        # 1. 基础设置
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.SubWindow)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.canvas_size = 200  # 定义一个足够大的固定画布数值
        self.fixed_size = 100   # 保留你原来的基准大小
        
        # 使用 canvas_size 设置窗口物理大小
        self.resize(self.canvas_size, self.canvas_size)

        # 2. 素材定义 (请确保文件名对应，且为透明背景)
        self.pics = {
            "idle": [sit_path,sit1_path,sit2_path],      # 原地/发呆
            "walk": walk_path,     # 走路 (必须有双腿交替动画)
            "hover": hover_path,# 鼠标停留/打招呼
            "eat": eat_path,       # 吃饭
            "drink": drink_path,    # 喝水
            "talk": talk_path,
            "drag": drag_path,
            "wow": wow_path,
            "hungry": hungry_path

            
        }
        

        # 3. 初始化显示组件
        self.label = QLabel(self)
        self.label.setScaledContents(True) # 核心：允许图片自动缩放填充标签
        self.setCentralWidget(self.label)
        
        self.hunger = 100  # 饥饿值，100为饱，0为饿
        self.thirst = 100  # 喝水值

        # 初始状态
        self.state = None
        self._current_movie = None # 用于持有 QMovie 对象，防止被垃圾回收
        self.change_state("idle")
        

       
        
        self.stats_label = QLabel(self)
        self.stats_label.setStyleSheet("color: white; font-weight: bold; background-color: rgba(0,0,0,0.5); border-radius: 5px;")
        self.stats_label.setGeometry(0, self.height() - 20, self.width(), 20)
        self.update_stats_display()
        self.stats_label.hide()

        self.consume_timer = QTimer(self)
        self.consume_timer.timeout.connect(self.consume_values)
        self.consume_timer.start(60000)

        # 4. 初始化位移动画对象
        self.animation = QPropertyAnimation(self, b"pos")
        self.animation.setDuration(2000)  # 移动耗时 2 秒，让它走慢点
        self.animation.setEasingCurve(QEasingCurve.InOutQuad) # 平滑加速度
        
        # --- 核心修改：连接动画结束信号 ---
        # 当自主移动动画结束时，强制切回 idle 状态
        self.animation.finished.connect(self.on_move_finished)

        
        self.msg_label = QLabel(self)
        self.msg_label.setStyleSheet("""
            QLabel {
                background-color: rgba(255, 255, 255, 0.9);
                border: 2px solid #555;
                border-radius: 10px;
                padding: 5px;
                font-weight: bold;
                color: #333;
                font-size: 14px;
            }
        """)
        self.msg_label.setAlignment(Qt.AlignCenter)
        self.msg_label.hide()  # 初始状态隐藏

        # 5. 设置逻辑定时器：每 8 秒尝试做一次自主动作
        self.logic_timer = QTimer()
        self.logic_timer.timeout.connect(self.auto_logic)
        random_time = random.randrange(10000,30000)
        self.logic_timer.start(random_time) 

        # 6. 道具系统 (这里简单演示坐标判定)
        self.target_item = None 

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(15)          # 阴影模糊范围，数值越大越柔和
        shadow.setColor(Qt.black)         # 阴影颜色，可以改为深灰色以显得更自然
        shadow.setOffset(3, 3)            # 阴影相对于猫咪的偏移量 (x, y)
        
        self.label.setGraphicsEffect(shadow) # 将阴影应用到猫咪标签上

        # 统一窗口大小
        self.screen_geo = QApplication.primaryScreen().geometry()

    def consume_values(self):
        self.hunger = max(0, self.hunger - 1)
        self.thirst = max(0, self.thirst - 1)
        self.update_stats_display()

        # 自动提醒逻辑：如果数值低于 30，猫咪主动要吃的
        if self.hunger < 30 and random.random() < 0.5:
            self.talk("好饿呀...想吃小鱼干了喵！")
            self.spawn_item("food")
        elif self.thirst < 30 and random.random() < 0.5:
            self.talk("嗓子要冒烟了，想喝水喵！")
            self.spawn_item("water")

    def update_stats_display(self):
        self.stats_label.setText(f" 🍔 {self.hunger} | 💧 {self.thirst}")
        
    def spawn_item(self, item_type):
        """生成真实的食物/水图片窗口"""
        # 如果之前已经有道具了，先关掉旧的
        if hasattr(self, 'active_item_window') and self.active_item_window:
            self.active_item_window.close()

        # 随机生成坐标
        target_pos = QPoint(random.randint(200, 800), random.randint(200, 600))
        
        # 创建并保存道具窗口实例
        self.active_item_window = FoodItem(item_type, target_pos)
        
        self.target_item = {
            "type": item_type,
            "pos": target_pos
        }
        
        self.talk(f"喵！带我去找{item_type}！")
        self.change_state("wow", force=True)


    def change_state(self, new_state, force=False):
        """统一管理状态切换和 GIF 播放"""
        # 如果已经是这个状态，且不是强制切换，则什么都不做
        if self.state == new_state and not force:
            return
        
        # 在吃饭喝水时，拒绝其他状态切换（除了强制）
        if self.state in ["eat", "drink"] and not force:
            return

        if self._current_movie is not None:
            self._current_movie.stop()
            self.label.setMovie(None) # 断开 Label 引用
            self._current_movie = None # 释放内存


        self.state = new_state
        self.resize(int(self.fixed_size *1.4), self.fixed_size)


        # 停止旧动画
        if self._current_movie:
            self._current_movie.stop()
            
        # 加载并启动新动画
        if self.state == "idle":
            pick = self.pics['idle'][random.randrange(0,len(self.pics['idle']))]
            self._current_movie = QMovie(pick)
        else:  
            self._current_movie = QMovie(self.pics[new_state])

        if (self.hunger <30 or self.thirst < 30) and self.state not in ["eat", "drink"]:
            self._current_movie = QMovie(self.pics["hungry"])

        image_size = 120
        self._current_movie.setScaledSize(QSize(image_size, image_size))
        self.label.setMovie(self._current_movie)
        self._current_movie.start()
        # print(f"状态切换为: {new_state}")
        self.label.setGeometry(
                                (self.canvas_size - image_size) // 2, # 水平居中
                                self.canvas_size - image_size- 10,        # 贴着底部
                                image_size, 
                                image_size
                            )

    # --- 核心逻辑：自主移动 ---
    def smooth_move(self):
        """让猫咪丝滑地'走'到新位置"""
        # 如果当前正忙（被摸、吃饭、喝水），不启动自主移动
        if self.state in ["hover", "eat", "drink", "drag"]:
            return

        # 1. 随机计算目标坐标
        max_x = self.screen_geo.width() - self.width()
        max_y = self.screen_geo.height() - self.height()
        target_x = random.randint(50, max_x - 50)
        target_y = random.randint(50, max_y - 50)
        target_pos = QPoint(target_x, target_y)

        # 2. 计算距离，如果太近就不动了
        dist = (target_pos - self.pos()).manhattanLength()
        if dist < 100: return


        # --- 核心修改：启动移动前，先切换到走路 GIF ---
        self.change_state("walk", force=True) 

        # 3. 配置并启动位移动画
        self.animation.setStartValue(self.pos())
        self.animation.setEndValue(target_pos)
        self.animation.start()

    def on_move_finished(self):
        """位移动画结束时的回调"""
        # 只有在自主走路状态下结束，才切回 idle
        if self.state == "walk":
            self.change_state("idle", force=True)

    # --- 功能实现：Menu 与 交互 ---
    def contextMenuEvent(self, event):
        menu = QMenu(self)
        menu.setStyleSheet("QMenu { background-color: white; border: 1px solid gray; }")
        
        eat_act = menu.addAction("喂食")
        drink_act = menu.addAction("喂水")
        talk_act = menu.addAction("聊天")
        menu.addSeparator()
        quit_act = menu.addAction("送它回家")

        action = menu.exec_(self.mapToGlobal(event.pos()))

        if action == eat_act: self.spawn_item("food")
        elif action == drink_act: self.spawn_item("water")
        elif action == talk_act: self.talk()
        elif action == quit_act: qApp.quit()

    def check_collision(self):
        """检查猫是否被拖到了道具窗口附近"""
        if self.target_item and self.state == "drag":
            # 计算猫咪中心和道具窗口中心的距离
            cat_center = self.pos() + QPoint(self.width()//2, self.height()//2)
            item_center = self.target_item['pos'] + QPoint(30, 30) # 30是道具半径
            dist = (cat_center - item_center).manhattanLength()
            
            if dist < 80:
                state = "eat" if self.target_item['type'] == "food" else "drink"
                self.change_state(state, force=True)
                
                # 吃到东西后，关闭道具窗口并清空
                if self.active_item_window:
                    self.active_item_window.close()
                    self.active_item_window = None
                    
                if self.target_item['type'] == "food":
                    self.hunger = min(100, self.hunger + 30)
                    self.talk("真好吃！喵~")
                else:
                    self.thirst = min(100, self.thirst + 30)
                    self.talk("好喝！爱喝！ 喵~")

                self.target_item = None
                self.update_stats_display()
            
            QTimer.singleShot(4000, lambda: self.change_state("idle", force=True))
            self.resize(int(self.fixed_size *1.4), self.fixed_size)

    def talk(self, text=None):
        if not text:
            quotes = ["喵喵？", "铲屎的，你在看什么？", "今天心情不错喵", "想睡觉了...", "记得给我也买个Switch"]
            text = random.choice(quotes)
        self.msg_label.setText(text)
    
        # 动态计算气泡大小以适应文字
        self.msg_label.adjustSize()
        self.msg_label.setWordWrap(True)
        
        # 调整位置：放在猫咪头顶正中间
        # x 坐标 = (窗口宽度 - 气泡宽度) / 2
        # y 坐标 = 0 (窗口最顶部)
        msg_x = (self.width() - self.msg_label.width()) // 2
        self.msg_label.move(msg_x, 10) # 10像素是距离顶部的偏移
        
        
        self.msg_label.show()
        
        # 3秒后自动消失
        QTimer.singleShot(3000, self.msg_label.hide)
        self.change_state("talk")
        self.resize(self.fixed_size , int(self.fixed_size*1.4))

    # --- 自动逻辑定时器 ---
    def auto_logic(self):
        # 如果正忙，不启动新逻辑
        if self.state not in ["idle", "talk", "wow"]: return
        # 随机决定是继续发呆还是走动
        r = random.random()
        if r < 0.4 and self.hunger >= 30 and self.thirst >= 30: 
            self.smooth_move()
        elif r < 0.7 and self.hunger >= 30 and self.thirst >= 30:
            self.talk()
        

    # --- 鼠标交互：状态判定 ---
    def enterEvent(self, event):
        """鼠标移入：如果闲置，则打招呼"""
        self.stats_label.show()
        if self.state in ["idle", "walk", "talk"]:
            # 如果正在自主移动，先停止移动
            if self.animation.state() == QPropertyAnimation.Running:
                self.animation.stop()
            self.change_state("hover")
        super().enterEvent(event)

    def leaveEvent(self, event):
        """鼠标移开：切回发呆"""
        self.stats_label.hide()
        if self.state == "hover":
            self.change_state("idle")
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.m_drag = True
            # 在吃饭喝水时不允许拖动，防止打断
            if self.state in ["eat", "drink"]:
                self.m_drag = False
                return
            self.m_DragPosition = event.globalPos() - self.pos()
            self.state_before_drag = self.state
            self.change_state("drag", force=True) # 进入拖拽状态
            self.resize(self.fixed_size , int(self.fixed_size*1.4))
            event.accept()

    def mouseMoveEvent(self, event):
        if Qt.LeftButton and hasattr(self, 'm_drag') and self.m_drag:
            self.move(event.globalPos() - self.m_DragPosition)
            self.check_collision() # 拖动时实时检测是否碰到食物
            event.accept()

    def mouseReleaseEvent(self, event):
        if hasattr(self, 'm_drag') and self.m_drag:
            self.m_drag = False
            # 拖拽结束，如果没有触发吃饭，则还原状态
            if self.state == "drag":
                self.change_state("idle", force=True)

if __name__ == '__main__':
    # 适配高DPI屏幕
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    
    app = QApplication(sys.argv)
    pet = DesktopPet()
    pet.show()
    sys.exit(app.exec_())