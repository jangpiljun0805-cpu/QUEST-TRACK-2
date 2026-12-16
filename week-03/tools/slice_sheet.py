"""art/sheet.png (2x2 고양이 그림)를 네 장으로 잘라 assets/ 에 저장한다.

- 가운데에서 가로·세로로 반씩 잘라 네 칸으로 나눈다.
- 아주 옅은 점(투명도 64 이하)은 완전 투명으로 지운다.
- 칸마다 키보드 위치가 조금씩 달라서, 키보드 가운데와 아랫선이
  네 장 모두 같은 자리에 오도록 맞춘다. 그래야 포즈를 바꿔도
  고양이가 흔들리지 않는다.
- 네 장은 모두 같은 크기다.

실행: week-03 폴더에서  .venv\\Scripts\\python tools\\slice_sheet.py
"""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "art" / "sheet.png"
OUT_DIR = ROOT / "assets"

FAINT = 64        # 이 값 이하의 투명도는 지운다
KB_BAND = 20      # 그림 맨 아래 이만큼은 키보드만 있는 줄로 본다
PAD = 6           # 가장자리 여백

# (칸 위치, 저장 이름): 0=왼쪽, 1=오른쪽 / 0=위, 1=아래
CELLS = [
    ((0, 0), "cat_both.png"),    # 왼쪽 위: 두 발 번쩍
    ((1, 0), "cat_right.png"),   # 오른쪽 위: 화면 오른쪽 발 흔들기
    ((0, 1), "cat_left.png"),    # 왼쪽 아래: 화면 왼쪽 발 흔들기
    ((1, 1), "cat_sleep.png"),   # 오른쪽 아래: 졸기
]


def clean(img):
    """옅은 점을 완전 투명으로 만든다."""
    r, g, b, a = img.split()
    a = a.point(lambda v: 0 if v <= FAINT else v)
    return Image.merge("RGBA", (r, g, b, a))


def main():
    sheet = clean(Image.open(SRC).convert("RGBA"))
    half_w, half_h = sheet.width // 2, sheet.height // 2

    # 1) 칸마다 고양이 부분과 키보드 기준점(가운데 x, 아랫선 y)을 찾는다
    parts = []
    for (cx, cy), name in CELLS:
        cell = sheet.crop((cx * half_w, cy * half_h, (cx + 1) * half_w, (cy + 1) * half_h))
        alpha = cell.split()[3]
        x0, y0, x1, y1 = alpha.getbbox()
        kx0, _, kx1, _ = alpha.crop((0, y1 - KB_BAND, cell.width, y1)).getbbox()
        anchor_x = (kx0 + kx1) // 2
        parts.append((name, cell.crop((x0, y0, x1, y1)), anchor_x - x0, y1 - y0))

    # 2) 네 장이 모두 들어가는 크기를 정한다 (기준점에서 왼쪽·오른쪽·위로 얼마나 뻗는지)
    left = max(ax for _, _, ax, _ in parts)
    right = max(img.width - ax for _, img, ax, _ in parts)
    up = max(h for _, _, _, h in parts)
    size = (left + right + 2 * PAD, up + 2 * PAD)
    base_x, base_y = PAD + left, PAD + up      # 모든 장의 키보드 기준점

    # 3) 기준점을 맞춰 붙이고 저장한다
    OUT_DIR.mkdir(exist_ok=True)
    for name, img, ax, h in parts:
        canvas = Image.new("RGBA", size, (0, 0, 0, 0))
        canvas.paste(img, (base_x - ax, base_y - h))
        canvas.save(OUT_DIR / name)
        print(f"{name}  {size[0]}x{size[1]}")


if __name__ == "__main__":
    main()
