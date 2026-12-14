import io,pandas as pd,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.platypus import SimpleDocTemplate,Paragraph,Image,LongTable,PageBreak,Spacer
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.colors import HexColor
from xml.sax.saxutils import escape
def files(out):
 x=io.BytesIO();p=io.BytesIO();story=[];styles=getSampleStyleSheet();small=ParagraphStyle('cell',fontSize=7,leading=9)
 with pd.ExcelWriter(x,engine='xlsxwriter',engine_kwargs={'options':{'strings_to_formulas':False,'strings_to_urls':False}}) as w:
  for name,(summary,table,T,z,lines,target) in out.items():
   fig,ax=plt.subplots(figsize=(9,4.6));a=z[~z.Exclude]
   ax.scatter(a.Speed,a[target],s=15,alpha=.6,color='#355375',label='Reports')
   for m,b,d,c in lines:ax.plot(b.kn,b.Estimate,color=c,ls='-' if d=='solid' else '--',label=m if d=='solid' else None)
   ax.set(xlabel='Speed (kn)',ylabel=target+' (MT/day)',title=name);ax.grid(alpha=.15);ax.legend(fontsize=7);fig.tight_layout()
   img=io.BytesIO();fig.savefig(img,format='png',dpi=145);plt.close(fig);img.seek(0)
   ws=w.book.add_worksheet(name);ws.set_column(0,0,115);ws.set_row(0,85);ws.write(0,0,summary,w.book.add_format({'text_wrap':True,'valign':'top'}));ws.insert_image('A3','plot.png',{'image_data':img,'x_scale':.75,'y_scale':.75})
   if story:story.append(PageBreak())
   story.extend([Paragraph(name,styles['Title']),Paragraph(escape(summary),styles['Normal']),Image(img,640,327),Paragraph('Dashed lines indicate extrapolation. Outside = True marks extrapolated table rows.',styles['Normal'])])
   for title,data in [('Predictions',table),('Models',T),('Reports',z[['Row']+[k for k in z if k!='Row']])]:
    sheet=name+' '+title;data.to_excel(w,sheet_name=sheet,index=False);ws=w.sheets[sheet];ws.freeze_panes(1,1);ws.autofilter(0,0,len(data),len(data.columns)-1);ws.set_column(0,len(data.columns)-1,19)
    for j,k in enumerate(data):
     if k in ['Review','Equation','Flags']:ws.set_column(j,j,72)
    for start in range(1,len(data.columns),8):
     part=data.iloc[:,[0]+list(range(start,min(start+8,len(data.columns))))]
     rows=[list(part.columns)]+part.round(5).fillna('').values.tolist()
     story.extend([PageBreak(),Paragraph(sheet,styles['Heading2']),LongTable([[Paragraph(escape(str(v)),small) for v in row] for row in rows],colWidths=[740/len(part.columns)]*len(part.columns),repeatRows=1,style=[('ROWBACKGROUNDS',(0,0),(-1,-1),[HexColor('#edf4f6'),HexColor('#ffffff')]),('BACKGROUND',(0,0),(-1,0),HexColor('#a8dcd7')),('VALIGN',(0,0),(-1,-1),'TOP')])])
 SimpleDocTemplate(p,pagesize=(842,595),leftMargin=38,rightMargin=38,topMargin=30,bottomMargin=30).build(story)
 return x.getvalue(),p.getvalue()
