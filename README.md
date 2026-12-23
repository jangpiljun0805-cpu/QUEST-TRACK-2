# QUEST-TRACK-2

AI 에게 정확하게 부탁하며 한 주에 하나씩 만드는 웹 게임 모음입니다.
모든 게임은 GitHub Pages 로 공개되어 있어, 아래 주소를 누르면 바로 해 볼 수 있습니다.

| 주차 | 게임 | 바로 하기 |
| --- | --- | --- |
| week-01 | **점 전쟁** — 코인으로 파란 점을 소환하고 강화해서, 레벨마다 강해지는 빨간 점의 기지를 무너뜨리는 전략 게임 | [열기](https://jangpiljun0805-cpu.github.io/QUEST-TRACK-2/week-01/) |
| week-02 | **용어 서바이벌** — 밤의 숲에서 괴물을 피하며 문제 수정 5개를 찾아 Git · AI · 부탁 용어 퀴즈를 푸는 3D 서바이벌 게임 | [열기](https://jangpiljun0805-cpu.github.io/QUEST-TRACK-2/week-02/) |
| week-03 | **타자 치는 고양이** — 화면 구석에서 내가 키보드를 칠 때마다 발을 흔드는 Windows 데스크톱 펫 (웹 게임 아님) | 아래 "해 보는 법" |

## 해 보는 법

- **week-01 점 전쟁**: 난이도를 고르고, `1·2·3` 키로 파란 점을 소환, `4·5` 키로 공격·체력을 강화합니다.
- **week-02 용어 서바이벌**: Part 를 고르고, `WASD`·방향키(휴대폰은 화면 끌기)로 움직여 빛나는 수정에 닿으면 문제가 나옵니다.
- **week-03 타자 치는 고양이** (Windows): `week-03` 폴더에서 아래처럼 exe 를 만든 뒤 `dist\CatPet.exe` 를 더블클릭합니다. exe 하나에 그림까지 다 들어 있어서 Python 이 없는 컴퓨터에 복사해도 켜집니다. 고양이는 끌어서 옮기고, 오른쪽 클릭 메뉴에서 자동 실행을 켜거나 종료합니다. 어떤 키를 눌렀는지는 저장하지 않고 횟수만 셉니다.
  ```
  python -m venv .venv
  .venv\Scripts\pip install -r requirements.txt
  .venv\Scripts\pyinstaller pet.spec --noconfirm
  ```

## 폴더

```
week-01/index.html   점 전쟁
week-02/index.html   용어 서바이벌 (문제 50개 · Part 3개)
week-02/CLAUDE.md    week-02 목표와 완성 기준
week-03/pet.py       타자 치는 고양이 펫
week-03/pet.spec     exe 묶기 설정
week-03/plan.md      week-03 계획서
```
