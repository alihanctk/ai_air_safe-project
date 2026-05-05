import sys
import cv2
import time
import numpy as np
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QVBoxLayout,
    QHBoxLayout, QPushButton, QStackedWidget
)
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtCore import QTimer, Qt
from ultralytics import YOLO


class VisionSystem:
    def __init__(self):
        self.app = QApplication(sys.argv)

        # ---------------- WINDOW ----------------
        self.win = QWidget()
        self.win.setWindowTitle("AIR DEFENSE CONTROL SYSTEM")
        self.win.setGeometry(150, 80, 1500, 900)
        self.win.setStyleSheet("background:#0b0f14;")

        # ---------------- MAIN ----------------
        self.main_layout = QHBoxLayout()
        self.win.setLayout(self.main_layout)

        # ---------------- MENU ----------------
        self.menu = QWidget()
        self.menu.setFixedWidth(300)
        self.menu.setStyleSheet("""
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 #0f1720, stop:1 #05080c);
            border-right:2px solid #00ff99;
        """)

        self.menu_layout = QVBoxLayout()
        self.menu_layout.setContentsMargins(18, 20, 18, 20)
        self.menu_layout.setSpacing(12)
        self.menu.setLayout(self.menu_layout)

        self.menu_title = QLabel("MENU")
        self.menu_title.setStyleSheet("""
            color:#00ff99;
            font-size:22px;
            font-weight:bold;
            padding:8px;
            border-bottom:1px solid #00ff99;
        """)
        self.menu_title.setAlignment(Qt.AlignCenter)
        self.menu_layout.addWidget(self.menu_title)

        # ---------------- PAGES ----------------
        self.pages = QStackedWidget()

        self.page_home = self.create_home()
        self.page_radar = self.create_page("RADAR SCREEN")
        self.page_map = self.create_page("TACTICAL MAP")
        self.page_eng = self.create_page("ENGAGEMENT PANEL")
        self.page_health = self.create_page("SYSTEM HEALTH")

        self.pages.addWidget(self.page_home)
        self.pages.addWidget(self.page_radar)
        self.pages.addWidget(self.page_map)
        self.pages.addWidget(self.page_eng)
        self.pages.addWidget(self.page_health)

        # ---------------- BUTTON STYLE ----------------
        def style(btn):
            btn.setMinimumHeight(48)
            btn.setStyleSheet("""
                QPushButton {
                    background-color:#101820;
                    color:#00ff99;
                    padding:12px;
                    border:1px solid #00ff99;
                    border-radius:10px;
                    font-size:13px;
                    font-weight:bold;
                    text-align:left;
                    padding-left:16px;
                }
                QPushButton:hover {
                    background-color:#00ff99;
                    color:black;
                }
                QPushButton:pressed {
                    background-color:#00cc7a;
                    color:black;
                }
            """)

        # ---------------- BUTTONS ----------------
        self.btn_home = QPushButton("HOME")
        self.btn_radar = QPushButton("RADAR SYSTEM")
        self.btn_map = QPushButton("TACTICAL MAP")
        self.btn_engage = QPushButton("ENGAGEMENT PANEL")
        self.btn_health = QPushButton("SYSTEM HEALTH")

        for b in [self.btn_home, self.btn_radar, self.btn_map,
                  self.btn_engage, self.btn_health]:
            style(b)
            self.menu_layout.addWidget(b)

        # ---------------- NAVIGATION ----------------
        self.btn_home.clicked.connect(lambda: self.pages.setCurrentIndex(0))
        self.btn_radar.clicked.connect(lambda: self.pages.setCurrentIndex(1))
        self.btn_map.clicked.connect(lambda: self.pages.setCurrentIndex(2))
        self.btn_engage.clicked.connect(lambda: self.pages.setCurrentIndex(3))
        self.btn_health.clicked.connect(lambda: self.pages.setCurrentIndex(4))

        self.menu_layout.addStretch()

        # ---------------- FIRE CONTROL ----------------
        self.fire_lock = False
        self.fire_btn = QPushButton("FIRE CONTROL: ON")
        self.fire_btn.setMinimumHeight(52)
        self.fire_btn.setStyleSheet("""
            QPushButton {
                background:qlineargradient(x1:0,y1:0,x2:1,y2:1,
                    stop:0 #8b0000, stop:1 #ff2a2a);
                color:white;
                font-size:14px;
                font-weight:bold;
                border:none;
                border-radius:12px;
                padding:12px;
            }
            QPushButton:hover {
                background:qlineargradient(x1:0,y1:0,x2:1,y2:1,
                    stop:0 #a00000, stop:1 #ff4444);
            }
            QPushButton:pressed {
                background:#5c0000;
            }
        """)
        self.fire_btn.clicked.connect(self.toggle_fire)

        self.menu_layout.addWidget(self.fire_btn)
        self.menu_layout.addStretch()

        # ---------------- ADD MAIN ----------------
        self.main_layout.addWidget(self.menu)
        self.main_layout.addWidget(self.pages)

        # ---------------- CAMERA ----------------
        self.cap = cv2.VideoCapture(0)
        self.model = YOLO("yolov8n.pt")

        self.last_time = 0
        self.interval = 0.1
        self.results = None

        self.fps = 0
        self.prev = 0
        self.alpha = 0.15

        self.fire_until = 0

        # ---------------- TARGET TRACKING ----------------
        self.locked_target = None
        self.lock_time = 0
        self.target_timeout = 0.8

        self.timer = QTimer()
        self.timer.timeout.connect(self.loop)
        self.timer.start(15)

    # ---------------- PAGES ----------------
    def create_home(self):
        w = QWidget()
        layout = QVBoxLayout()
        w.setLayout(layout)

        self.video = QLabel()
        self.video.setAlignment(Qt.AlignCenter)
        self.video.setStyleSheet("border:2px solid #00ff99;")

        layout.addWidget(self.video)
        return w

    def create_page(self, title):
        w = QWidget()
        layout = QVBoxLayout()
        w.setLayout(layout)

        lbl = QLabel(title)
        lbl.setStyleSheet("color:white;font-size:28px;")
        lbl.setAlignment(Qt.AlignCenter)

        layout.addWidget(lbl)
        return w

    # ---------------- FIRE TOGGLE ----------------
    def toggle_fire(self):
        self.fire_lock = not self.fire_lock

        if self.fire_lock:
            self.fire_btn.setText("FIRE CONTROL: OFF")
            self.fire_btn.setStyleSheet("""
                QPushButton {
                    background:#444;
                    color:#bbb;
                    font-size:14px;
                    font-weight:bold;
                    border:none;
                    border-radius:12px;
                    padding:12px;
                }
            """)
        else:
            self.fire_btn.setText("FIRE CONTROL: ON")
            self.fire_btn.setStyleSheet("""
                QPushButton {
                    background:qlineargradient(x1:0,y1:0,x2:1,y2:1,
                        stop:0 #8b0000, stop:1 #ff2a2a);
                    color:white;
                    font-size:14px;
                    font-weight:bold;
                    border:none;
                    border-radius:12px;
                    padding:12px;
                }
                QPushButton:hover {
                    background:qlineargradient(x1:0,y1:0,x2:1,y2:1,
                        stop:0 #a00000, stop:1 #ff4444);
                }
                QPushButton:pressed {
                    background:#5c0000;
                }
            """)

    # ---------------- TARGET HELPERS ----------------
    def box_center(self, box):
        x1, y1, x2, y2 = box
        return ((x1 + x2) // 2, (y1 + y2) // 2)

    def box_distance(self, a, b):
        ax, ay = self.box_center(a)
        bx, by = self.box_center(b)
        return ((ax - bx) ** 2 + (ay - by) ** 2) ** 0.5

    def select_target(self, enemies):
        if not enemies:
            return None

        if self.locked_target is None:
            return max(enemies, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))

        nearest = min(enemies, key=lambda b: self.box_distance(self.locked_target, b))

        if self.box_distance(self.locked_target, nearest) < 120:
            return nearest

        return self.locked_target

    # ---------------- CLASSIFY ----------------
    def classify(self, roi, name):
        if roi.size == 0:
            return "UNKNOWN", (255, 255, 0)

        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)

        red = cv2.inRange(hsv, (0, 120, 70), (10, 255, 255)) + \
              cv2.inRange(hsv, (170, 120, 70), (180, 255, 255))

        green = cv2.inRange(hsv, (40, 50, 50), (80, 255, 255))

        r = cv2.countNonZero(red) / (roi.shape[0] * roi.shape[1])
        g = cv2.countNonZero(green) / (roi.shape[0] * roi.shape[1])

        if r > 0.03:
            return "ENEMY", (0, 0, 255)

        if g > 0.03:
            return "SAFE", (0, 255, 0)

        return "UNKNOWN", (255, 255, 0)

    # ---------------- FIRE ----------------
    def fire(self):
        self.fire_until = time.time() + 0.8

    # ---------------- LOOP ----------------
    def loop(self):
        ret, frame = self.cap.read()
        if not ret:
            return

        self.frame = cv2.flip(frame, 1)
        now = time.time()

        # FPS
        if self.prev != 0:
            inst = 1 / (now - self.prev)
            self.fps = self.alpha * inst + (1 - self.alpha) * self.fps
        self.prev = now

        # YOLO
        if now - self.last_time > self.interval:
            self.last_time = now
            self.results = self.model(self.frame, verbose=False)[0]

        enemies = []
        detections = []

        if self.results:
            for box in self.results.boxes:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                name = self.model.names[int(box.cls[0])]

                roi = self.frame[y1:y2, x1:x2]
                label, color = self.classify(roi, name)

                detections.append((x1, y1, x2, y2, label, color, name))

                if label == "ENEMY":
                    enemies.append((x1, y1, x2, y2))

        # ---------------- TARGET TRACKING ----------------
        current_target = self.select_target(enemies)

        if current_target:
            self.locked_target = current_target
            self.lock_time = now
        else:
            if self.locked_target and (now - self.lock_time > self.target_timeout):
                self.locked_target = None

        # ---------------- DRAW ----------------
        for x1, y1, x2, y2, label, color, name in detections:
            thickness = 2

            if self.locked_target and (x1, y1, x2, y2) == self.locked_target:
                thickness = 4

                cv2.putText(
                    self.frame,
                    "LOCK",
                    (x1, y2 + 20),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 0, 255),
                    2
                )

                if not self.fire_lock:
                    self.fire()

            cv2.rectangle(self.frame, (x1, y1), (x2, y2), color, thickness)
            cv2.putText(
                self.frame,
                f"{label} ({name})",
                (x1, y1 - 8),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                color,
                2
            )

        # FIRE UI
        if now < self.fire_until:
            cv2.putText(
                self.frame,
                "SHOT!",
                (400, 200),
                cv2.FONT_HERSHEY_SIMPLEX,
                2,
                (0, 0, 255),
                4
            )

        # HUD
        hud = [
            f"FPS: {int(self.fps)}",
            "MODE: ACTIVE SCAN",
            f"FIRE: {'CLOSED' if self.fire_lock else 'READY'}",
            f"TARGETS: {len(enemies)}"
        ]

        y = 30
        for h in hud:
            cv2.putText(
                self.frame,
                h,
                (10, y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 200),
                2
            )
            y += 25

        # UI
        rgb = cv2.cvtColor(self.frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        img = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888)

        self.video.setPixmap(
            QPixmap.fromImage(img).scaled(
                1000, 650,
                Qt.KeepAspectRatio
            )
        )

    def run(self):
        self.win.show()
        sys.exit(self.app.exec_())


if __name__ == "__main__":
    VisionSystem().run()