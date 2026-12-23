"""Generate static, self-contained SVG charts from the recorded benchmark JSON."""
from html import escape
from pathlib import Path
import json

NAMES={"median_mad":"Median / MAD","isolation_forest":"Isolation Forest","logistic_regression":"Logistic Regression","random_forest":"Random Forest","mlp":"MLP"}

def chart(path,title,subtitle,rows,series):
    width=1000;height=160+len(rows)*72
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">','<rect width="100%" height="100%" rx="18" fill="#0c2828"/>',
        '<g font-family="system-ui,Arial,sans-serif">',f'<text x="35" y="39" font-size="24" font-weight="700" fill="#f3f5ec">{escape(title)}</text>',f'<text x="35" y="65" font-size="15" fill="#bad9cc">{escape(subtitle)}</text>']
    x0=265;barw=610
    for tick in range(0,101,25):
        x=x0+barw*tick/100
        svg.append(f'<path d="M{x} 90V{height-50}" stroke="#325451" stroke-dasharray="4 4"/><text x="{x}" y="{height-30}" text-anchor="middle" fill="#bad9cc" font-size="13">{tick}%</text>')
    for i,(name,values) in enumerate(rows):
        y=105+i*72
        svg.append(f'<text x="35" y="{y+19}" fill="#f3f5ec" font-size="17">{escape(name)}</text>')
        for j,((label,color),value) in enumerate(zip(series,values)):
            if not 0<=value<=1:raise ValueError("metric outside [0,1]")
            yy=y+22*j
            svg.append(f'<rect x="{x0}" y="{yy}" width="{barw*value:.2f}" height="15" rx="3" fill="{color}"/><text x="{min(915,x0+barw*value+8):.1f}" y="{yy+13}" font-size="12" fill="#f3f5ec">{100*value:.2f}%</text>')
    for j,(label,color) in enumerate(series):
        x=35+j*225
        svg.append(f'<rect x="{x}" y="{height-25}" width="12" height="12" rx="2" fill="{color}"/><text x="{x+18}" y="{height-15}" font-size="12" fill="#bad9cc">{escape(label)}</text>')
    svg.append('</g></svg>')
    Path(path).write_text(''.join(svg),encoding='utf-8')

def main():
    r=json.load(open('evidence/unsw_30k_benchmark.json'))['models']
    rows=[(NAMES[k],[v['test']['f1'],v['test']['recall']]) for k,v in sorted(r.items(),key=lambda z:z[1]['test']['f1'],reverse=True)]
    chart('docs/assets/benchmark.svg','E01 | UNSW-NB15 source-internal test','4,681 held-out flow tuples · exploratory; not production accuracy',rows,[('F1','#6fe0b0'),('Recall','#dbc07c')])
    r=json.load(open('evidence/unsw_to_cic_transfer.json'))['models']
    rows=[(NAMES[k],[v['unsw_internal_test']['f1'],v['cic_external_cohort']['f1']]) for k,v in sorted(r.items(),key=lambda z:z[1]['unsw_internal_test']['f1'],reverse=True)]
    chart('docs/assets/transfer.svg','E02 | Cross-source transfer failure','3 shared approximate features · UNSW → CIC; threshold frozen at source',rows,[('UNSW internal F1','#6fe0b0'),('CIC external F1','#e6a47e')])
if __name__=="__main__":main()
