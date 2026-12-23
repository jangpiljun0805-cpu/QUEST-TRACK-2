"""타자 치는 고양이 데스크톱 펫.

화면 오른쪽 아래에 테두리 없는 투명 창으로 고양이를 띄운다.
- 키를 누를 때마다 오른발·왼발을 번갈아 흔든다.
- 최근 1초 동안 5번 이상 누르면 두 발 번쩍과 발 흔들기를 번갈아 보여 준다.
- 5초 동안 안 누르면 졸기.
- 마우스 왼쪽 버튼으로 끌면 옮겨진다.
- 오른쪽 클릭 → "종료" 로 끈다.
- 고양이 아래에 오늘 누른 횟수와 전체 누른 횟수를 보여 주고 저장한다.
- 오른쪽 클릭 → "컴퓨터 켤 때 자동 실행" 을 체크하면 로그인할 때 저절로 켜진다.

개인정보: 어떤 키를 눌렀는지는 받자마자 버린다. "눌렸다"는 사실만 쓴다.
저장 파일(%APPDATA%\\cat-pet\\count.json)에는 날짜·오늘 횟수·전체 횟수만 들어간다.

실행: week-03 폴더에서  .venv\\Scripts\\python pet.py
"""
import datetime
import json
import os
import sys
import time
import winreg
from collections import deque
from pathlib import Path

from pynput import keyboard
from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication, QLabel, QMenu, QMessageBox, QVBoxLayout, QWidget

CAT_SIZE = 200      # 고양이 그림이 들어갈 네모 한 변(픽셀)
MARGIN = 16         # 화면 가장자리에서 띄울 거리

FAST_WINDOW = 1.0   # "빠르게"를 판단하는 시간(초)
FAST_COUNT = 5      # 그 시간 안에 이만큼 누르면 두 발 번쩍
SLEEP_AFTER = 5.0   # 이만큼(초) 안 누르면 졸기
CHECK_MS = 100      # 졸기로 바꿀지 확인하는 간격(밀리초)
SAVE_MS = 10_000    # 횟수를 저장하는 간격(밀리초)

POSES = ("both", "right", "left", "sleep")


def count_file():
    """횟수 저장 파일 위치: %APPDATA%\\cat-pet\\count.json"""
    base = os.environ.get("APPDATA") or Path.home()
    return Path(base) / "cat-pet" / "count.json"


def today_str():
    return datetime.date.today().isoformat()


class Counter:
    """오늘 횟수와 전체 횟수를 세고, 파일에 읽고 쓴다.

    파일 내용은 {"date": "2026-12-23", "today": 12, "total": 345} 세 값뿐이다.
    """

    def __init__(self, path):
        self.path = path
        self.date, self.today, self.total = today_str(), 0, 0
        self._dirty = False
        self._load()
        self.roll_date()

    def _load(self):
        """파일이 없거나 깨져 있으면 0부터 시작한다."""
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            date, today, total = data["date"], data["today"], data["total"]
            datetime.date.fromisoformat(date)
            if not all(type(v) is int and v >= 0 for v in (today, total)):
                raise ValueError
        except (OSError, ValueError, KeyError, TypeError):
            return
        self.date, self.today, self.total = date, today, total

    def roll_date(self):
        """날짜가 바뀌었으면 오늘 횟수만 0으로 돌린다. 바뀌었으면 True."""
        now = today_str()
        if now == self.date:
            return False
        self.date, self.today = now, 0
        self._dirty = True
        return True

    def add(self):
        self.roll_date()
        self.today += 1
        self.total += 1
        self._dirty = True

    def save(self):
        """바뀐 게 있을 때만 저장한다. 임시 파일에 먼저 쓰고 바꿔치기해서 파일이 반쯤 깨지지 않게 한다."""
        if not self._dirty:
            return
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps({"date": self.date, "today": self.today,
                                       "total": self.total}), encoding="utf-8")
            tmp.replace(self.path)
            self._dirty = False
        except OSError:
            pass    # 저장에 실패해도 펫은 계속 돈다. 다음 저장 때 다시 시도한다.

    def text(self):
        return f"오늘 {self.today:,} · 전체 {self.total:,}"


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


# ── 컴퓨터 켤 때 자동 실행 ──
# 내 계정의 시작 프로그램 목록(HKCU\...\Run)에 CatPet 이라는 이름으로 명령을 적는다.
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_NAME = "CatPet"


def autostart_command():
    """지금 켜져 있는 펫을 다시 켜는 명령. exe 면 exe 경로, 아니면 pythonw + pet.py."""
    if getattr(sys, "frozen", False):
        return f'"{Path(sys.executable).resolve()}"'
    exe = Path(sys.executable).resolve()
    pythonw = exe.with_name("pythonw.exe")      # 콘솔 창 없는 python
    if pythonw.exists():
        exe = pythonw
    return f'"{exe}" "{Path(__file__).resolve()}"'


def autostart_enabled():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.QueryValueEx(key, RUN_NAME)
        return True
    except OSError:
        return False


def set_autostart(on):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
        if on:
            winreg.SetValueEx(key, RUN_NAME, 0, winreg.REG_SZ, autostart_command())
        else:
            try:
                winreg.DeleteValue(key, RUN_NAME)
            except FileNotFoundError:
                pass


def asset_dir():
    """그림 폴더. exe 로 묶였을 때는 PyInstaller 가 풀어 둔 폴더에서 찾는다."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / "assets"


class PetWindow(QWidget):
    def __init__(self, counter):
        super().__init__()
        self.counter = counter
        self.setWindowTitle("고양이 펫")
        # 테두리 없음 + 항상 위 + Tool(작업 표시줄에 안 나옴)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)

        self.pixmaps = self._load_pixmaps()
        self.cat = QLabel(self)
        self.cat.setAlignment(Qt.AlignHCenter | Qt.AlignBottom)

        # 횟수 표시: 어떤 바탕화면 위에서도 읽히게 반투명 어두운 바탕에 흰 글씨
        self.count_label = QLabel(self)
        self.count_label.setStyleSheet(
            "QLabel { color: white; background: rgba(0, 0, 0, 150);"
            " border-radius: 9px; padding: 2px 6px; font-size: 12px; font-weight: bold; }")
        # 숫자가 길어져도 창 크기가 바뀌지 않도록 폭을 고양이 폭에 고정
        self.count_label.setFixedWidth(CAT_SIZE)
        self.count_label.setAlignment(Qt.AlignCenter)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        layout.addWidget(self.cat)
        layout.addWidget(self.count_label, 0, Qt.AlignHCenter)
        self._update_count()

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

        # 횟수 저장 (바뀐 게 있을 때만) + 켜 둔 채 날짜가 바뀌었는지 확인
        self._save_timer = QTimer(self)
        self._save_timer.timeout.connect(self._periodic_save)
        self._save_timer.start(SAVE_MS)

    def _update_count(self):
        self.count_label.setText(self.counter.text())

    def _periodic_save(self):
        if self.counter.roll_date():
            self._update_count()
        self.counter.save()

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
        self.counter.add()
        self._update_count()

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
        auto = menu.addAction("컴퓨터 켤 때 자동 실행")
        auto.setCheckable(True)
        auto.setChecked(autostart_enabled())     # 열 때마다 실제 등록 상태로 맞춘다
        auto.toggled.connect(self._toggle_autostart)
        menu.addSeparator()
        menu.addAction("종료", QApplication.instance().quit)
        menu.exec(event.globalPos())

    def _toggle_autostart(self, on):
        try:
            set_autostart(on)
        except OSError as e:
            QMessageBox.warning(self, "고양이 펫", f"자동 실행 설정을 못 바꿨어요.\n{e}")


def main():
    app = QApplication(sys.argv)
    counter = Counter(count_file())
    pet = PetWindow(counter)
    watcher = KeyWatcher()
    watcher.pressed.connect(pet.on_key_pressed)
    app.aboutToQuit.connect(watcher.stop)
    app.aboutToQuit.connect(counter.save)       # 끌 때 마지막으로 저장
    pet.show()
    watcher.start()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
