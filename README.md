# 원통형 배터리 셀 배치·연결도 생성기

<!-- generated-demo-preview -->
![실행 결과 미리보기](docs/preview.svg)

**실행 결과:** [예제 보고서](examples/demo/report.html) · **실행/EXE 빌드:** [BUILDING.md](BUILDING.md)

보고서는 저장소를 내려받은 뒤 브라우저로 열면 됩니다. 그림은 포함된 합성 데이터 또는 설계 예제의 실제 계산 결과입니다.
<!-- end-generated-demo-preview -->

직렬 수 S, 병렬 수 P, 셀 지름 d, 셀 사이 간격 g로 **실제 원 외곽을 포함한 배치 치수**와 중심 좌표를 생성합니다. 계산된 형상을 SVG, CSV, JSON, 간단한 DXF로 내보냅니다.

## 실행

Python 3.10 이상, 추가 패키지 없음.

```bash
python app.py --demo --output output
python app.py --config sample_data/6s6p_rectangular.json --output rectangular
python app.py --series 14 --parallel 14 --diameter-mm 21 --gap-mm 2 --layout staggered --output custom
python -m unittest discover -s tests -v
```

`output/report.html`을 브라우저로 열면 치수 배치도와 그룹 연결 개념도를 볼 수 있습니다. 기본값은 합성 설계 조건인 **14S14P, 지름 21 mm, 간격 2 mm, staggered**입니다. 특정 셀 모델의 실제 최대 치수는 적용하지 않았습니다. `--config` 뒤에 개별 CLI 인수를 주면 해당 값만 재정의합니다.

## 배치 규칙과 치수

한 행에 P개의 셀을 놓고 S개의 행을 생성합니다. 같은 행을 하나의 병렬 그룹으로 정의합니다. 셀 중심 피치는 `p = d + g`입니다.

| 배치 | 행 피치 | 교대 행 X 오프셋 |
|---|---|---|
| rectangular | p | 0 |
| staggered | p × √3 / 2 | 0 또는 p / 2 |

엇갈림 배치의 대각선 인접 셀 중심거리는 `sqrt((p/2)^2 + (p*sqrt(3)/2)^2) = p`이므로 지정한 외곽 간격 g가 유지됩니다. 폭과 높이는 `max(중심 + 반지름) - min(중심 - 반지름)`으로 계산합니다.

14S14P 데모의 셀 외곽 치수는 **331.500000 × 279.941596 mm**입니다. 정렬형으로 바꾸면 **320 × 320 mm**입니다. 단일 행은 교대 행이 없으므로 추가 반피치를 폭에 더하지 않습니다.

## 결과 파일

| 파일 | 내용 |
|---|---|
| `report.html` | 로컬 실행 결과와 설명 |
| `layout.svg` | 셀 식별번호와 외곽 치수가 있는 배치도 |
| `connection.svg` | S그룹 간 직렬 연결의 개념도 |
| `cell_coordinates.csv` | 모든 셀의 그룹·순서·중심 좌표·지름 |
| `layout.dxf` | 그룹별 레이어의 원 엔티티, ASCII R12 DXF |
| `results.json` | 입력·좌표·외곽·그룹 연결 관계 |
| `config.json` | 결과 재현을 위한 입력값 |

DXF 숫자는 mm 기준입니다. CAD 가져오기 단위는 mm로 지정하십시오. SVG 화면의 Y축은 아래 방향이고 CAD 화면은 보통 위 방향이지만 내보내는 수치 좌표는 같습니다. DXF는 원 도형만 포함하며 제작용 도면으로 승인된 자료가 아닙니다.

## 구현 범위

셀 원 외곽을 다룬 **기하 설계 시제품**입니다. 홀더·케이스·절연물·셀 공차·팽창 여유·열관리 공간은 포함하지 않습니다. 셀의 실제 극성, 버스바 경로·두께·용접부·허용전류는 설계하지 않습니다. 연결 개념도는 각 병렬 그룹이 직렬로 이어진다는 관계만 표현합니다.

테스트는 정렬형/엇갈림형의 경계 치수, 최근접 셀 간격, 전체 원 외곽 포함 여부, 단일 셀, 그룹 수, DXF 원 수와 SVG XML 구조를 검증합니다. 실제 셀/홀더 조립 검증은 수행하지 않았습니다.

## 자동 검증과 Windows 실행 파일

`main`에 push하면 [Linux 시험·데모](https://github.com/muralkong/battery-cell-layout-generator/actions/workflows/test.yml)와 [Windows EXE 빌드](https://github.com/muralkong/battery-cell-layout-generator/actions/workflows/windows-exe.yml)가 실행됩니다. Windows 워크플로는 단위시험 → EXE 빌드 → EXE 명령줄 데모 실행을 거칩니다. 실제 성공 여부는 해당 Actions 실행 결과에서 확인합니다.

성공한 Windows 실행의 **Artifacts**에서 `battery-cell-layout-generator-windows` ZIP을 내려받아 전체를 압축 해제하고 `dist/run_demo_windows.bat`을 실행합니다. 결과물 보관 기간은 14일이며, 소스 실행과 직접 재빌드 방법은 [BUILDING.md](BUILDING.md)에 있습니다.
