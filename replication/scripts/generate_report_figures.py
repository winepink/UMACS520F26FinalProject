from pathlib import Path
from csv import DictReader
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor

out = Path(__file__).resolve().parents[1] / 'results'
w=468
blue='#45769d'
orange='#df842a'
ink='#213747'
gray='#63717b'
light='#dfe5e8'
def text(c,x,y,s,size=9,align='left',color=ink,bold=False):
    c.setFillColor(HexColor(color))
    c.setFont('Helvetica-Bold' if bold else 'Helvetica',size)
    getattr(c,{'left':'drawString','right':'drawRightString','center':'drawCentredString'}[align])(x,y,s)
def line(c,x,y,x2,y2,color,width=.6):
    c.setStrokeColor(HexColor(color)); c.setLineWidth(width); c.line(x,y,x2,y2)
def dot(c,x,y,hex_,open_=False):
    c.setStrokeColor(HexColor(hex_));c.setLineWidth(1.5);c.setFillColor(HexColor('#ffffff' if open_ else hex_))
    c.circle(x,y,3.4,fill=1,stroke=1)
def replication():
    c=Canvas(str(out/'replication-top1.pdf'),pagesize=(w,124))
    c.setTitle('First-choice accuracy in the replication')
    dot(c,261,114,gray,True);text(c,269,111,'Before TypeCare')
    dot(c,363,114,blue);text(c,371,111,'After TypeCare')
    text(c,0,111,'Top-1 exact match (%)',9,bold=True)
    x=lambda a:127+(a-55)*10.8
    for a in range(55,86,5):
        line(c,x(a),17,x(a),100,light)
        text(c,x(a),4,str(a),8,'center',gray)
    with (out / 'replication.csv').open() as source:
        rows = list(DictReader(source))
    for i,row in enumerate(r for r in rows if r['metric']=='Top-1'):
        y=91-22*i;b,e=map(float,(row['our_before'],row['our_after']))
        text(c,0,y-3,row['model'],10);line(c,x(b),y,x(e),y,blue,1.4)
        dot(c,x(b),y,gray,True);dot(c,x(e),y,blue)
    c.save()
def grouped(name,groups,maximum,ticks):
    c=Canvas(str(out/(name+'.pdf')),pagesize=(w,161))
    c.setTitle(name.replace('-',' ').title())
    text(c,0,151,'Accuracy gain (percentage points)',9,bold=True)
    for x,color,label in [(249,blue,'Re-ranking'),(336,orange,'Re-ranking + augmentation')]:
        c.setFillColor(HexColor(color));c.rect(x,150,8,6,fill=1,stroke=0);text(c,x+12,149,label,8)
    floor=20
    for j,(title,d1,d2) in enumerate(groups):
        left=14+155*j
        text(c,left+72,130,title,10,'center',bold=True)
        for tick in ticks:
            y=floor+tick*95/maximum
            line(c,left,y,left+139,y,light)
            if j==0:text(c,left-3,y-2.5,str(tick),7.5,'right',gray)
        for k,(a,b) in enumerate(zip(d1,d2)):
            center=left+24+45*k
            for pos,v,color in [(center-9,a,blue),(center+9,b,orange)]:
                h=v*95/maximum
                c.setFillColor(HexColor(color));c.rect(pos-7.3,floor,14.6,h,fill=1,stroke=0)
                text(c,pos,floor+h+3,f'{v:.1f}',8,'center')
            text(c,center,6,['Top-1','Top-3','Top-5'][k],8,'center')
    c.save()
def gains(path, run):
    with (out / 'extension' / path / 'accuracy.csv').open() as source:
        rows = {row['Run']: row for row in DictReader(source)}
    def values(mode):
        row = rows[run + '_' + mode]
        return [float(row['Top-' + k + ' gain']) for k in ('1', '3', '5')]
    return values('rerank'), values('both')

if __name__ == '__main__':
    replication()
    model_runs = [('TIGER', 'tiger'), ('Qwen2.5-Coder 7B', 'llm_qwen2_5-coder_7b'),
                  ('Type4Py', 'type4py')]
    grouped('model-gains', [(label, *gains('rq1', run)) for label, run in model_runs],
            24, [0, 5, 10, 15, 20])
    checker_runs = [('Pyright', 'pyright'), ('mypy', 'mypy'), ('Pyrefly', 'pyrefly')]
    grouped('checker-gains', [(label, *gains('rq2', run)) for label, run in checker_runs],
            12, [0, 2, 4, 6, 8, 10, 12])
