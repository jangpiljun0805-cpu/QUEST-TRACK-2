"""타자 치는 고양이 데스크톱 펫.

화면 오른쪽 아래에 테두리 없는 투명 창으로 고양이를 띄운다.
- 마우스 왼쪽 버튼으로 끌면 옮겨진다.
- 오른쪽 클릭 → "종료" 로 끈다.

실행: week-03 폴더에서  .venv\\Scripts\\python pet.py
"""
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication, QLabel, QMenu, QVBoxLayout, QWidget

CAT_SIZE = 200      # 고양이 그림이 들어갈 네모 한 변(픽셀)
MARGIN = 16         # 화면 가장자리에서 띄울 거리

POSES = ("both", "right", "left", "sleep")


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
        self.set_pose("sleep")
        self.adjustSize()
        self._move_to_corner()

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
        self.cat.setPixmap(self.pixmaps[pose])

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
    pet.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
