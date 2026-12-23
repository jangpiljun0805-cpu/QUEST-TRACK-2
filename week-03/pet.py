"""타자 치는 고양이 데스크톱 펫.

화면 오른쪽 아래에 테두리 없는 투명 창으로 고양이를 띄운다.
- 키를 누를 때마다 오른발·왼발을 번갈아 흔든다.
- 최근 1초 동안 5번 이상 누르면 두 발 번쩍과 발 흔들기를 번갈아 보여 준다.
- 5초 동안 안 누르면 졸기.
- 마우스 왼쪽 버튼으로 끌면 옮겨진다.
- 오른쪽 클릭 → "종료" 로 끈다.

개인정보: 어떤 키를 눌렀는지는 받자마자 버린다. "눌렸다"는 사실만 쓴다.

실행: week-03 폴더에서  .venv\\Scripts\\python pet.py
"""
import sys
import time
from collections import deque
from pathlib import Path

from pynput import keyboard
from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication, QLabel, QMenu, QVBoxLayout, QWidget

CAT_SIZE = 200      # 고양이 그림이 들어갈 네모 한 변(픽셀)
MARGIN = 16         # 화면 가장자리에서 띄울 거리

FAST_WINDOW = 1.0   # "빠르게"를 판단하는 시간(초)
FAST_COUNT = 5      # 그 시간 안에 이만큼 누르면 두 발 번쩍
SLEEP_AFTER = 5.0   # 이만큼(초) 안 누르면 졸기
CHECK_MS = 100      # 졸기로 바꿀지 확인하는 간격(밀리초)

POSES = ("both", "right", "left", "sleep")


class KeyWatcher(QObject):
    """키보드를 듣다가 키가 눌릴 때마다 pressed 신호만 보낸다.

    pynput 은 따로 된 실행 흐름(스레드)에서 돌기 때문에 창을 직접 건드리지 않고
    Qt 신호로 넘긴다. 신호에는 아무 값도 싣지 않는다.
    """
    pressed = Signal()

    def __init__(self):
        super().__init__()
        self._listener = keyboard.Listener(on_press=self._on_press)
        self._listener.daemon = True

    def _on_press(self, _key):
        # _key(어떤 키인지)는 쓰지 않고 그대로 버린다.
        self.pressed.emit()

    def start(self):
        self._listener.start()

    def stop(self):
        self._listener.stop()


def asset_dir():
    """그림 폴더. exe 로 묶였을 때는 PyInstaller 가 풀어 둔 폴더에서 찾는다."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / "assets"


class PetWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("고양이 펫")
        # 테두리 없음 + 항상 위 + Tool(작업 표시줄에 안 나옴)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)

        self.pixmaps = self._load_pixmaps()
        self.cat = QLabel(self)
        self.cat.setAlignment(Qt.AlignHCenter | Qt.AlignBottom)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.cat)

        self._drag_offset = None
        self.pose = None
        self.set_pose("sleep")
        self.adjustSize()
        self._move_to_corner()

        # 타자 반응
        self._recent = deque()          # 최근 누른 시각들 (FAST_WINDOW 안의 것만)
        self._last_press = None         # 마지막으로 누른 시각
        self._next_paw = "right"        # 다음에 흔들 발
        self._sleep_timer = QTimer(self)
        self._sleep_timer.timeout.connect(self._check_sleep)
        self._sleep_timer.start(CHECK_MS)

    def _load_pixmaps(self):
        """네 포즈 그림을 CAT_SIZE 안에 맞게 줄여 둔다. 고해상도 화면에서도 선명하게."""
        ratio = self.screen().devicePixelRatio()
        side = round(CAT_SIZE * ratio)
        pixmaps = {}
        for pose in POSES:
            pm = QPixmap(str(asset_dir() / f"cat_{pose}.png"))
            if pm.isNull():
                raise FileNotFoundError(f"그림을 못 찾았어요: cat_{pose}.png")
            pm = pm.scaled(side, side, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            pm.setDevicePixelRatio(ratio)
            pixmaps[pose] = pm
        return pixmaps

    def set_pose(self, pose):
        if pose != self.pose:
            self.pose = pose
            self.cat.setPixmap(self.pixmaps[pose])

    # ── 타자 반응 ──
    def on_key_pressed(self):
        now = time.monotonic()
        self._last_press = now
        self._recent.append(now)
        while self._recent and now - self._recent[0] > FAST_WINDOW:
            self._recent.popleft()

        # 빠를 때: 두 발 → 오른발 → 두 발 → 왼발 … (누를 때마다 바뀐다)
        # 느릴 때: 오른발 → 왼발 → 오른발 …
        if len(self._recent) >= FAST_COUNT and self.pose != "both":
            self.set_pose("both")
        else:
            self.set_pose(self._next_paw)
            self._next_paw = "left" if self._next_paw == "right" else "right"

    def _check_sleep(self):
        if self._last_press is not None and time.monotonic() - self._last_press >= SLEEP_AFTER:
            self.set_pose("sleep")

    def _move_to_corner(self):
        """작업 표시줄을 뺀 화면 영역의 오른쪽 아래에 놓는다."""
        area = self.screen().availableGeometry()
        self.move(area.right() - self.width() - MARGIN,
                  area.bottom() - self.height() - MARGIN)

    # ── 끌어서 옮기기 ──
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if self._drag_offset is not None and event.buttons() & Qt.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_offset)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_offset = None

    # ── 오른쪽 클릭 메뉴 ──
    def contextMenuEvent(self, event):
        menu = QMenu(self)
        menu.addAction("종료", QApplication.instance().quit)
        menu.exec(event.globalPos())


def main():
    app = QApplication(sys.argv)
    pet = PetWindow()
    watcher = KeyWatcher()
    watcher.pressed.connect(pet.on_key_pressed)
    app.aboutToQuit.connect(watcher.stop)
    pet.show()
    watcher.start()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
