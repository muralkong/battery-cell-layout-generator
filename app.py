#!/usr/bin/env python3
"""Generate cylindrical-cell coordinates, envelope dimensions and conceptual groups."""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

from reporting import cards, document, esc, table

DEFAULT_CONFIG={'series':14,'parallel':14,'diameter_mm':21.0,'gap_mm':2.0,'layout':'staggered'}
COLORS=['#196caf','#007d7e','#6f55a6','#b87818','#b14a67','#4a7c45']


def validate_config(config):
    allowed=set(DEFAULT_CONFIG)
    unknown=set(config)-allowed
    if unknown:
        raise ValueError('Unknown configuration keys: '+', '.join(sorted(unknown)))
    merged={**DEFAULT_CONFIG,**config}
    for key in ('series','parallel'):
        value=merged[key]
        if type(value) is not int or not 1<=value<=200:
            raise ValueError(f'{key} must be an integer from 1 to 200')
    if merged['series']*merged['parallel']>5000:
        raise ValueError('This visualization supports at most 5000 cells')
    for key in ('diameter_mm','gap_mm'):
        value=merged[key]
        if not isinstance(value,(int,float)) or isinstance(value,bool) or not math.isfinite(value):
            raise ValueError(f'{key} must be a finite number')
    if merged['diameter_mm']<=0 or merged['gap_mm']<0:
        raise ValueError('Diameter must be positive; gap cannot be negative')
    if merged['layout'] not in ('rectangular','staggered'):
        raise ValueError('layout must be rectangular or staggered')
    return merged


def generate_layout(config):
    config=validate_config(config)
    radius=config['diameter_mm']/2
    pitch=config['diameter_mm']+config['gap_mm']
    staggered=config['layout']=='staggered'
    row_pitch=pitch*math.sqrt(3)/2 if staggered else pitch
    cells=[]
    for row in range(config['series']):
        offset=pitch/2 if staggered and row%2 else 0
        for column in range(config['parallel']):
            cells.append({'cell_id':f'S{row+1:02d}-P{column+1:02d}',
                          'series_group':row+1,'parallel_position':column+1,
                          'x_mm':radius+column*pitch+offset,
                          'y_mm':radius+row*row_pitch,
                          'diameter_mm':config['diameter_mm']})
    xmin=min(c['x_mm']-radius for c in cells)
    xmax=max(c['x_mm']+radius for c in cells)
    ymin=min(c['y_mm']-radius for c in cells)
    ymax=max(c['y_mm']+radius for c in cells)
    return {'config':config,'cell_count':len(cells),'center_pitch_mm':pitch,'row_pitch_mm':row_pitch,
            'bounds_mm':{'min_x':xmin,'max_x':xmax,'min_y':ymin,'max_y':ymax,'width':xmax-xmin,'height':ymax-ymin},
            'cells':cells,
            'connection_model':{'parallel_groups':[[c['cell_id'] for c in cells if c['series_group']==group] for group in range(1,config['series']+1)],
                                'series_edges':[[f'S{group:02d}',f'S{group+1:02d}'] for group in range(1,config['series'])],
                                'note':'Each row is an equipotential parallel group. Series links are a schematic relationship; polarities, conductor paths, insulation and weld geometry are not designed.'}}


def layout_svg(result):
    config=result['config'];bounds=result['bounds_mm'];radius=config['diameter_mm']/2
    width,height=bounds['width'],bounds['height']
    margin=max(20,min(width,height)*.12)
    total_w=width+2*margin;total_h=height+2*margin
    font=max(2.4,min(config['diameter_mm']*.16,4.2))
    output=f'<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Cell layout" viewBox="{-margin} {-margin} {total_w} {total_h}"><title>{config["series"]}S{config["parallel"]}P cell layout; units mm</title><rect x="{-margin}" y="{-margin}" width="{total_w}" height="{total_h}" fill="white"/>'
    output+=f'<rect x="0" y="0" width="{width:.6f}" height="{height:.6f}" fill="none" stroke="#98aebd" stroke-width=".4" stroke-dasharray="2 2"/>'
    for cell in result['cells']:
        color=COLORS[(cell['series_group']-1)%len(COLORS)]
        x,y=cell['x_mm'],cell['y_mm']
        output+=f'<circle cx="{x:.6f}" cy="{y:.6f}" r="{radius:.6f}" fill="{color}" fill-opacity=".10" stroke="{color}" stroke-width=".5"/><text x="{x:.6f}" y="{y+font*.35:.6f}" text-anchor="middle" font-size="{font}" fill="{color}">{esc(cell["cell_id"])}</text>'
    y_dim=-margin*.45;x_dim=width+margin*.45
    output+=f'<path d="M 0 -2 V {y_dim-2} M {width} -2 V {y_dim-2} M 0 {y_dim} H {width} M 0 {y_dim-1.3} V {y_dim+1.3} M {width} {y_dim-1.3} V {y_dim+1.3}" stroke="#3b607b" stroke-width=".45" fill="none"/>'
    output+=f'<text x="{width/2}" y="{y_dim-2.5}" text-anchor="middle" font-size="{max(font*1.5,4)}" fill="#264c67">W = {width:.2f} mm</text>'
    output+=f'<path d="M {width+2} 0 H {x_dim+2} M {width+2} {height} H {x_dim+2} M {x_dim} 0 V {height} M {x_dim-1.3} 0 H {x_dim+1.3} M {x_dim-1.3} {height} H {x_dim+1.3}" stroke="#3b607b" stroke-width=".45" fill="none"/>'
    output+=f'<text x="{x_dim+5}" y="{height/2}" text-anchor="middle" transform="rotate(90 {x_dim+5} {height/2})" font-size="{max(font*1.5,4)}" fill="#264c67">H = {height:.2f} mm</text>'
    output+=f'<text x="0" y="{height+margin*.58}" font-size="{max(font*1.2,3.2)}" fill="#486b80">D {config["diameter_mm"]:g} mm | gap {config["gap_mm"]:g} mm | {config["layout"]} | cell envelopes only</text></svg>'
    return output


def connection_svg(result):
    """A separate compact snake diagram of series-connected parallel groups."""
    series=result['config']['series'];parallel=result['config']['parallel']
    columns=min(series,4);rows=math.ceil(series/columns)
    width=920;height=rows*115+45
    positions={}
    for index in range(series):
        row=index//columns;column=index%columns
        if row%2:column=columns-1-column
        positions[index+1]=(45+column*220,25+row*115)
    result_svg=f'<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Conceptual series connections" viewBox="0 0 {width} {height}"><rect width="{width}" height="{height}" fill="white"/>'
    for group in range(1,series):
        x1,y1=positions[group];x2,y2=positions[group+1]
        if y1==y2:
            start_x=x1+170 if x2>x1 else x1
            end_x=x2 if x2>x1 else x2+170
            result_svg+=f'<path d="M {start_x} {y1+34} H {end_x}" stroke="#678499" stroke-width="3"/>'
        else:
            result_svg+=f'<path d="M {x1+85} {y1+68} V {y2}" stroke="#678499" stroke-width="3"/>'
    for group,(xx,yy) in positions.items():
        color=COLORS[(group-1)%len(COLORS)]
        result_svg+=f'<rect x="{xx}" y="{yy}" width="170" height="68" rx="10" fill="{color}" fill-opacity=".10" stroke="{color}"/><text x="{xx+85}" y="{yy+27}" text-anchor="middle" fill="{color}" font-size="18">S{group:02d}</text><text x="{xx+85}" y="{yy+49}" text-anchor="middle" fill="#42677f" font-size="13">{parallel} cells in parallel</text>'
    return result_svg+'</svg>'


def dxf_text(result):
    """ASCII R12 DXF with true circles, using millimetre numeric coordinates."""
    lines=['0','SECTION','2','HEADER','9','$ACADVER','1','AC1009','0','ENDSEC','0','SECTION','2','ENTITIES']
    for cell in result['cells']:
        lines.extend(['0','CIRCLE','8',f'S{cell["series_group"]:02d}','10',f'{cell["x_mm"]:.9f}','20',f'{cell["y_mm"]:.9f}','30','0','40',f'{cell["diameter_mm"]/2:.9f}'])
    lines.extend(['0','ENDSEC','0','EOF'])
    return '\n'.join(lines)+'\n'


def write_outputs(result,output):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    result['data_origin']='Calculated geometry from explicitly supplied or demonstration dimensions; no physical measurement.'
    (output/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    (output/'config.json').write_text(json.dumps(result['config'],indent=2),encoding='utf-8')
    with (output/'cell_coordinates.csv').open('w',encoding='utf-8-sig',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=['cell_id','series_group','parallel_position','x_mm','y_mm','diameter_mm'])
        writer.writeheader();writer.writerows(result['cells'])
    drawing=layout_svg(result);connections=connection_svg(result)
    (output/'layout.svg').write_text(drawing,encoding='utf-8')
    (output/'connection.svg').write_text(connections,encoding='utf-8')
    (output/'layout.dxf').write_text(dxf_text(result),encoding='ascii')
    cfg=result['config'];bounds=result['bounds_mm']
    body='<p class="note">입력 치수로 계산한 셀 외곽·중심 좌표입니다. 홀더·버스바·케이스·절연·조립 공차가 차지하는 공간은 포함하지 않습니다.</p>'
    body+=cards([('전기적 구성',f'{cfg["series"]}S{cfg["parallel"]}P','한 행 = 한 병렬 그룹'),('전체 셀 수',result['cell_count'],'S × P'),('셀 외곽 폭',f'{bounds["width"]:.2f} mm','원 지름을 포함한 실제 외곽'),('셀 외곽 높이',f'{bounds["height"]:.2f} mm','중심 간격만 합한 값이 아님')])
    body+='<section><h2>치수가 있는 셀 배치</h2><div class="chart">'+drawing+'</div><p class="small">같은 색 계열·S번호가 같은 병렬 그룹입니다. 그룹 색상은 6개마다 반복되므로 식별번호를 기준으로 확인하십시오.</p></section>'
    body+='<section><h2>구성 조건과 계산</h2>'+table(['항목','값'],[('배치',cfg['layout']),('셀 지름',f'{cfg["diameter_mm"]:g} mm'),('인접 셀 외곽 최소 간격',f'{cfg["gap_mm"]:g} mm'),('중심 피치 d + g',f'{result["center_pitch_mm"]:.6f} mm'),('행 피치',f'{result["row_pitch_mm"]:.6f} mm'),('홀수 인덱스 행 오프셋',f'{result["center_pitch_mm"]/2:.6f} mm' if cfg['layout']=='staggered' else '0 mm')])
    body+='<p class="small">정렬형 행 피치 = d + g. 엇갈림형 행 피치 = (d + g) × √3 / 2, 교대 행 X 오프셋 = (d + g) / 2. 폭과 높이는 모든 셀의 중심 ± 반지름에서 계산합니다.</p></section>'
    body+='<section><h2>병렬 그룹의 직렬 연결 개념</h2>'+connections+'<p class="note warn">실제 극성 방향, 양면 버스바 형상, 용접부, 허용전류, 발열, 절연거리 및 공정성은 지정하지 않은 연결 개념도입니다.</p></section>'
    body+='<section><h2>좌표 미리보기</h2>'+table(['셀','직렬 그룹','병렬 위치','X (mm)','Y (mm)'],[(c['cell_id'],c['series_group'],c['parallel_position'],f'{c["x_mm"]:.4f}',f'{c["y_mm"]:.4f}') for c in result['cells'][:28]])+'<p class="small">처음 28개만 표시합니다. 전체 좌표는 CSV와 JSON에 포함됩니다.</p></section>'
    body+='<section><h2>도면과 데이터</h2><p><a href="layout.svg">셀 배치 SVG</a> · <a href="connection.svg">연결 개념 SVG</a> · <a href="layout.dxf">셀 원형 DXF</a> · <a href="cell_coordinates.csv">전체 좌표 CSV</a> · <a href="results.json">결과 JSON</a> · <a href="config.json">입력 설정</a></p><p class="small">DXF는 R12 형식의 원 엔티티입니다. 값은 mm이며 CAD 가져오기 단위를 mm로 지정해야 합니다. SVG는 화면상 Y가 아래로, CAD는 일반적으로 위로 표시되지만 좌표값은 동일합니다.</p></section>'
    (output/'report.html').write_text(document('원통형 배터리 셀 배치 생성',f'{cfg["series"]}S{cfg["parallel"]}P · {cfg["layout"]} · 치수와 좌표를 재현하는 설계 도구',body),encoding='utf-8')


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--demo',action='store_true',help='Use the default 14S14P, 21 mm cell, 2 mm gap demonstration')
    parser.add_argument('--config',type=Path,help='JSON configuration file')
    parser.add_argument('--series',type=int)
    parser.add_argument('--parallel',type=int)
    parser.add_argument('--diameter-mm',type=float)
    parser.add_argument('--gap-mm',type=float)
    parser.add_argument('--layout',choices=['rectangular','staggered'])
    parser.add_argument('--output',type=Path,default=Path('output'))
    args=parser.parse_args(argv)
    if args.demo and (args.config or any(getattr(args,key) is not None for key in DEFAULT_CONFIG)):
        parser.error('--demo cannot be combined with custom geometry options')
    try:
        cfg=json.loads(args.config.read_text(encoding='utf-8-sig')) if args.config else {}
        if not isinstance(cfg,dict):raise ValueError('Configuration must be a JSON object')
        cfg.update({key:getattr(args,key) for key in DEFAULT_CONFIG if getattr(args,key) is not None})
        result=generate_layout(cfg)
        write_outputs(result,args.output)
    except (OSError,ValueError,TypeError) as exc:
        parser.exit(2,f'Error: {exc}\n')
    print(f'Report: {(args.output/"report.html").resolve()}')
    print(f'{result["cell_count"]} cells, envelope {result["bounds_mm"]["width"]:.6f} x {result["bounds_mm"]["height"]:.6f} mm')
    return 0


if __name__=='__main__':raise SystemExit(main())
