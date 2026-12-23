# PyInstaller 설정: 고양이 펫을 exe 한 파일로 묶는다.
# 만들기: week-03 폴더에서  .venv\Scripts\pyinstaller pet.spec --noconfirm
# 결과:   dist\CatPet.exe  (build\, dist\ 는 커밋하지 않는다)
import os

POSES = ("both", "right", "left", "sleep")

# 그림 네 장을 exe 안의 assets\ 폴더로 넣는다. pet.py 의 asset_dir() 가 여기서 찾는다.
datas = [(os.path.join(SPECPATH, "assets", f"cat_{p}.png"), "assets") for p in POSES]

a = Analysis(
    [os.path.join(SPECPATH, "pet.py")],
    pathex=[SPECPATH],
    datas=datas,
    excludes=["PIL", "tkinter"],      # 그림 자르기(Pillow)와 tkinter 는 펫에 필요 없다
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="CatPet",
    console=False,                    # 검은 콘솔 창을 띄우지 않는다
    upx=False,
)
