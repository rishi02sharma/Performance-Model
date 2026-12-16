from functools import partial
import streamlit as st,plotly.graph_objects as go,re,io,hashlib
from engine import *
from export import files
st.set_page_config(page_title='Passage | Vessel performance',layout='wide')
st.caption('PASSAGE    /    FLEET PERFORMANCE                                      •    SPEED & FUEL')
st.title('Vessel speed and consumption')
s=st.sidebar
u=s.file_uploader('Noon reports',['csv','xlsx','xls'])
if not u:
 st.info('Upload noon reports in the sidebar to compare laden and ballast performance. Use report-period fuel quantities in metric tonnes.')
 st.stop()
key=hashlib.sha256(u.getvalue()).hexdigest()[:12]
if u.name.lower().endswith('csv'):D=pd.read_csv(u,sep=None,engine='python',encoding_errors='replace')
else:
 book=pd.ExcelFile(u);sheet=s.selectbox('Worksheet',book.sheet_names);D=book.parse(sheet)
 key+=':'+sheet
D.columns=D.columns.astype(str).str.strip()
empty=pd.Series(np.nan,index=D.index)
def num(a):return pd.to_numeric(a,errors='coerce').astype(float)
with s.expander('Column mapping and units'):
 def col(label,default):
  opts=['—']+list(D)
  k=st.selectbox(label,opts,index=opts.index(default) if default in opts else 0,key=key+label)
  return D[k] if k!='—' else empty
 d=pd.DataFrame(dict(Row=D.index+2,Vessel=col('Vessel','Vessel Name').fillna('Unknown'),Date=pd.to_datetime(col('Timestamp','Message date (GMT)'),format='mixed',dayfirst=st.checkbox('Day first',True),errors='coerce'),Voyage=col('Voyage','Voyage ID'),Condition=col('Condition','Condition').astype(str).str.strip().str.title(),Type=col('Report','ReportType').astype(str).str.strip(),Wind=num(col('Beaufort','Wind force (Bft)')),Sea=num(col('Douglas','Sea state (Douglas scale)'))))
 d['Hours']=num(col('Period steaming hours','Running Time (hrs)'))+num(col('Additional minutes','Running Time (mins)')).fillna(0)/60
 a=num(col('Aft m','SW AFT [m]'));b=num(col('Forward m','SW FWD [m]'))
 d['Draft']=num(col('Mean draft override','Draft')).fillna((a+b)/2)
 d['Trim']=num(col('Trim override m','Trim')).fillna(a-b)
 mcr=st.number_input('MCR kW (0 unknown)',0.)
 d['Load']=num(col('Load %','Engine Load')).fillna(num(col('Power','Average ME Power [kW]'))*100/(mcr or np.nan))
 sog=num(col('Reported SOG','Speed (knots)')).fillna(num(col('Ground distance NM','True distance(NM)'))/d.Hours)
 stw=num(col('Reported STW','STW')).fillna(num(col('Water distance NM','Distance through water(NM)'))/d.Hours)
 density=st.number_input('LNG tonnes/m³ (0 unknown)',0.)
 for k in ['ME','AE']:
  grades=st.multiselect(k+' period tonnes',list(D),[c for c in D if re.match(k+r' (OTHER )?(FO|VLSFO|ULSFO|GO|LSGO|MGO|HFO|MDO|Alternative)',c,re.I)],key=key+k)
  gas=num(col(k+' LNG m³',k+' LNG (m3)'))
  G=D[grades].apply(num)
  mass=G.sum(axis=1,min_count=1).fillna(pd.Series(np.where(gas>0,0,np.nan)))+gas.fillna(0)*density
  invalid=(G<0).any(axis=1)|(D[grades].notna()&G.isna()).any(axis=1)|(gas<0)|((gas>0)&(density==0))
  h=num(col(k+' elapsed operating hours (blank uses steaming)','')).fillna(d.Hours)
  d[k+' hours']=h;d[k+' tonnes']=mass.mask(invalid);d[k]=24*d[k+' tonnes']/h.where(h>0)
s.header('Operating conditions')
v=s.selectbox('Vessel',d.Vessel.unique());basis=s.radio('Speed basis',['SOG','STW'],horizontal=True)
d['Speed']=sog if basis=='SOG' else stw
d=d[d.Vessel==v].replace([np.inf,-np.inf],np.nan).copy()
if d.Date.isna().all():st.error('Map a valid timestamp column.');st.stop()
dates=s.date_input('Evaluation period',(d.Date.min().date(),d.Date.max().date()))
if len(dates)!=2:st.stop()
types=s.multiselect('Reports',d.Type.unique(),[x for x in d.Type.unique() if x.lower() in ['noon sea','arrival']])
conds=s.multiselect('Condition',['Laden','Ballast'],['Laden','Ballast'])
target=s.radio('Consumption · MT/day',['ME','AE'],horizontal=True)
hours=s.number_input('Steaming hours above',0.,value=20.)
mask=d.Date.dt.normalize().between(pd.Timestamp(dates[0]),pd.Timestamp(dates[1]))&d.Type.isin(types)&d.Condition.isin(conds)&(d.Hours>hours)
for k,default in [('Wind',4),('Sea',3),('Draft',None),('Trim',None),('Load',None)]:
 l,r=s.columns(2);low=l.number_input(k+' min',value=None,step=0.1);high=r.number_input(k+' max',value=float(default) if default else None,step=0.1)
 if low!=None:mask &= d[k]>=low
 if high!=None:mask &= d[k]<=high
s.caption('Clear a bound to disable it. Draft and trim in metres, trim aft minus forward. Load in % MCR.')
cap=s.number_input('Maximum permitted MT/day (0 unknown)',0.)
with s.expander('Custom power model'):
 free=st.checkbox('Fit exponent (0.05–9)')
 n=st.number_input('Fixed exponent',.05,10.,3.,disabled=free)
 offset=st.checkbox('Fit additive intercept',False)
st.subheader(str(v)+'   ·   '+basis+' / '+target)
st.caption('Check column mapping before use. Daily rates use report steaming hours unless separate elapsed hours are mapped. Blank individual fuel grades count as unused. Entirely missing totals stay unknown. Confirm alternative fuels are in tonnes.')
d['Flags']=''
for test,msg in [(d[['Speed','Date','Hours','ME','AE','Wind','Sea','Draft','Trim','Load']].isna().any(axis=1),'Missing field'),(d.duplicated(['Date','Type'],False),'Duplicate timestamp'),((d.Hours>26)|(d.Speed>35)|(d.Load>100)|(d.Load<0)|(d[target]<=0),'Check range')]:
 d.loc[test,'Flags']+=msg+' / '
d['Filtered']=mask
with st.expander('Data audit · all vessel reports'):
 st.dataframe(d,hide_index=True)
st.caption('Duplicate timestamps retain the first qualifying row. Missing optional fields are allowed when their filters are inactive. Positive speed and target consumption are required.')
d=d[mask&(d.Speed>0)&(d[target]>0)].drop_duplicates(['Date','Type']).sort_values('Date')
c=st.columns(3);lo=c[0].number_input('From · kn',.1,60.,10.);hi=c[1].number_input('To · kn',.1,60.,15.);step=c[2].number_input('Interval · kn',.01,10.,.5)
if hi<=lo:st.warning('Increase maximum speed.');st.stop()
grid=np.unique(np.r_[np.arange(lo,hi-1e-9,step),hi])
# Use source row IDs because filtering and sorting change chart positions.
def change(scope, remove=(), restore=()):
 state=st.session_state[scope]
 old=state['excluded']
 new=(old | set(remove))-set(restore)
 if new!=old:
  state['history'].append(old)
  state['pending'].difference_update(new)
  state['excluded']=new
  state['revision']+=1

def undo(scope):
 state=st.session_state[scope]
 if state['history']:
  state['excluded']=state['history'].pop()
  state['pending'].difference_update(state['excluded'])
  state['revision']+=1

def clear_selection(scope):
 state=st.session_state[scope]
 state['pending'].clear()
 state['revision']+=1

def unmark(scope,row):
 state=st.session_state[scope]
 state['pending'].discard(row)
 state['revision']+=1

def chart_changed(scope, widget, visible, instant):
 points=st.session_state[widget]['selection']['points']
 ids={str(row):row for row in visible}
 selected=set()
 for point in points:
  data=point.get('customdata')
  if isinstance(data,list) and data and str(data[0]) in ids:
   selected.add(ids[str(data[0])])
 if not selected:return
 state=st.session_state[scope]
 restore=selected & state['excluded']
 active=selected - restore
 if instant:
  change(scope,active,restore)
 else:
  state['pending'].symmetric_difference_update(active)
  if restore:change(scope,restore=restore)
  else:state['revision']+=1

def table_changed(scope,widget,rows):
 edits=st.session_state[widget]['edited_rows']
 updates={rows[int(i)]:edit['Exclude'] for i,edit in edits.items() if 'Exclude' in edit}
 change(scope,[r for r in updates if updates[r]],[r for r in updates if not updates[r]])

def reports_chart(fig,z,widget,scope):
 state=st.session_state[scope]
 pending=state['pending']
 c1,c2,c3,c4=st.columns([2.1,1.6,1,1.4])
 c1.button(f'Remove selected ({len(pending)})',type='primary',key=scope+'apply',disabled=not pending,
           on_click=change,args=(scope,tuple(pending)),use_container_width=True)
 c2.button('Deselect all',key=scope+'clear',disabled=not pending,on_click=clear_selection,args=(scope,),use_container_width=True)
 c3.button('Undo',key=scope+'undo',on_click=undo,args=(scope,),disabled=not state['history'],use_container_width=True)
 c4.button('Restore all',key=scope+'reset',on_click=change,args=(scope,(),tuple(z.Row)),disabled=not z.Exclude.any(),use_container_width=True)
 instant=st.checkbox('Remove immediately on click',key=scope+'instant',disabled=bool(pending))
 if instant:
  st.caption('Click a blue dot to remove it and refit. Click an orange × to restore it.')
 else:
  st.caption('Click a blue dot to select it. Click a purple diamond to deselect it. Click an orange × to restore it. Only removed points leave the fit.')
 if pending:
  with st.container(horizontal=True):
   for row in sorted(pending):
    st.button(f'× Row {row}',key=scope+'unmark'+str(row),on_click=unmark,args=(scope,row),help='Deselect this report')
 marked=z.Row.isin(pending)
 for mask,label,color,symbol,size,action in [
   (marked,'Selected','#8634d2','diamond',13,'Deselect'),
   (z.Exclude,'Excluded','#c56827','x',12,'Restore'),
   (~z.Exclude & ~marked,'Reports','#355375','circle',9,'Remove' if instant else 'Select')]:
  pts=z[mask]
  if pts.empty:continue
  fig.add_scatter(x=pts.Speed,y=pts[target],mode='markers',
   customdata=[[str(r)] for r in pts.Row],text=pts.Date.astype(str),
   hovertemplate='%{text} · row %{customdata[0]}<br>%{x:.2f} kn · %{y:.2f} MT/day<extra>Click to '+action.lower()+'</extra>',
   name=label,marker=dict(color=color,symbol=symbol,opacity=.9,size=size))
 fig.update_layout(xaxis_title=basis+' · knots',yaxis_title=target+' · MT/day',height=490,legend_orientation='h',hovermode='closest',clickmode='event+select')
 st.plotly_chart(fig,config={'scrollZoom':True},key=widget,on_select=partial(chart_changed,
                 scope,widget,tuple(z.Row),instant),selection_mode='points')

out={}
for tab,condition in zip(st.tabs(conds or ['Select condition']),conds):
 with tab:
  z=d[d.Condition==condition].copy()
  if z.empty:st.warning('No qualifying observations. Check filters and mappings.');continue
  med=z[target].median();mad=(z[target]-med).abs().median()
  z.loc[(z[target]-med).abs()>max(5*mad,.4*med),'Flags']+='Review consumption'
  scope='review:'+repr((key,v,condition,target,basis))
  state=st.session_state.setdefault(scope,dict(excluded=set(),history=[],revision=0))
  rows=tuple(z.Row)
  state.setdefault("pending",set()).intersection_update(rows)
  version=scope+':'+str(state['revision'])+':'+hashlib.sha256(repr(rows).encode()).hexdigest()[:12]
  z.insert(0,'Exclude',z.Row.isin(state['excluded']))
  a=z[~z.Exclude]
  st.markdown(f'**{len(a)} in fit** · {len(z)-len(a)} excluded · {len(z)} qualifying reports')
  with st.expander('Observations · tick Exclude to remove, untick to restore'):
   st.data_editor(z,disabled=list(z.columns[1:]),hide_index=True,key=version+'table',
                  on_change=table_changed,args=(scope,version+'table',rows))
  if len(a)<5 or a.Speed.nunique()<2:
   st.warning('Fit paused. Keep at least five reports and two distinct speeds. Restore points to resume.')
   reports_chart(go.Figure(),z,version+'plot',scope)
   continue
  T,M,best,why=evaluate(a,target,grid,cap,n,offset,free)
  L,H=a.Speed.min(),a.Speed.max()
  rating='Low'
  if best:
   r=T.loc[best];rating='Moderate' if r.Review=='Passed' else 'Low'
   if rating=='Moderate' and len(a)>=50 and r.Drift<.15 and r.CV_RMSE<.1*a[target].mean() and L<=lo<hi<=H:rating='High'
   st.success('Recommended · '+best+'   |   '+r.Equation)
  else:st.warning('No reliable recommendation. Review the diagnostics before using a manual fit.')
  cols=st.columns(4)
  for colu,label,value in zip(cols,['Reports','Observed · kn','CV RMSE · MT/day','Confidence'],[len(a),f'{L:.2f}–{H:.2f}',round(T.loc[best,'CV_RMSE'],3) if best else '—',rating]):colu.metric(label,value)
  st.write(why)
  if lo<L or hi>H:st.warning('Dashed sections extend beyond observed speeds. Treat these estimates as exploratory.')
  pick=st.selectbox('Displayed model',['Automatic']+list(M),key=condition+'pick')
  chosen=best if pick=='Automatic' else pick
  if chosen:st.write(T.loc[chosen,'Equation'],' · ',T.loc[chosen,'Review'])
  compare=st.multiselect('Overlay models',[m for m in M if m!=chosen],key=condition+'compare')
  bands=st.checkbox('Approximate 95% intervals',True,key=condition+'bands')
  fig=go.Figure();lines=[]
  for j,m in enumerate(([chosen] if chosen else [])+compare):
   p=M[m](np.unique(np.r_[np.linspace(min(lo,L),max(hi,H),350),L,H]))
   color=['#007f83','#e58632','#875ac3','#bf435d','#658937','#365395','#876441','#887788','#224444'][j]
   if bands and m==chosen:
    for k in ['PI','CI']:
     fig.add_scatter(x=list(p.kn)+list(p.kn[::-1]),y=list(p[k+'_low'])+list(p[k+'_high'][::-1]),fill='toself',fillcolor='rgba(0,144,150,.12)',line_width=0,name=k+' 95%',hoverinfo='skip')
   for seg,dash in [(p[~p.Outside],'solid'),(p[p.kn<=L],'dash'),(p[p.kn>=H],'dash')]:
    if len(seg)<2:continue
    fig.add_scatter(x=seg.kn,y=seg.Estimate,name=m,legendgroup=m,showlegend=dash=='solid',mode='lines',line=dict(color=color,dash=dash,width=3))
    lines.append((m,seg,dash,color))
  reports_chart(fig,z,version+'plot',scope)
  table=M[chosen](grid) if chosen else pd.DataFrame({'kn':grid})
  st.dataframe(table,hide_index=True)
  st.subheader('Model comparison')
  st.dataframe(T)
  st.caption('Bias is predicted minus actual. MAPE is a percentage. Drift is the largest fold change relative to mean consumption. Intervals use local regression uncertainty with independent, constant-variance errors and exclude model selection uncertainty. Confidence is a screening judgement.')
  summary=f'{v} | {condition} | {basis} | {target} MT/day | {dates} | n={len(a)} | manually excluded={len(z)-len(a)} | observed {L:.2f}-{H:.2f} kn | recommended {best} | confidence {rating} | displayed {chosen} ({pick}) | '+why
  out[condition]=(summary,table,T.reset_index(),z,lines,target)
if out:
 if st.button('Prepare Excel and PDF',type='primary'):
  excel,pdf=files(out)
  st.download_button('Download Excel',excel,'Performance.xlsx',on_click='ignore')
  st.download_button('Download PDF',pdf,'Performance.pdf',on_click='ignore')
