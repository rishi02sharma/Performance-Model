import numpy as np,pandas as pd
from scipy.optimize import minimize_scalar
from scipy.stats import t
from sklearn.model_selection import GroupKFold,TimeSeriesSplit
names=['Fixed cubic','Linear','Cubic + offset','Power','Exponential','Quadratic','Power + offset','Polynomial cubic','Custom power']
def fit(i,x,y,n,offset,free):
 m=x.mean()
 def solve(q):
  if i in [1,5,7]:
   A=lambda z:np.vander(np.atleast_1d(z),[1,5,7].index(i)+2,increasing=True)
  else:
   def A(z):
    z=np.atleast_1d(z)
    u=np.exp(q*(z-m)) if i==4 else (z/m)**q
    return np.column_stack([u,np.ones_like(u)]) if i in [2,6] or i==8 and offset else u[:,None]
  M=A(x);b,_,rank,_=np.linalg.lstsq(M,y,rcond=None)
  if rank<len(b):raise ValueError('Insufficient distinct speeds')
  return np.sum((M@b-y)**2),A,b
 nonlinear=i in [3,4,6] or i==8 and free
 bounds=(-1,1) if i==4 else (.05,9)
 q=minimize_scalar(lambda v:solve(v)[0],bounds=bounds,method='bounded').x if nonlinear else n if i==8 else 3
 _,A,b=solve(q)
 f=lambda z:A(z)@b
 def J(z):
  M=A(z)
  return np.c_[M,M[:,0]*b[0]*(z-m if i==4 else np.log(z/m))] if nonlinear else M
 if i in [1,5,7]:eq=' '.join(f'{v:+.9g} x^{k}' for k,v in enumerate(b))
 else:eq=(f'{b[0]:.8g} exp({q:.8g}(x-{m:.8g}))' if i==4 else f'{b[0]/m**q:.8g} x^{q:.8g}')+(f' {b[1]:+.8g}' if len(b)>1 else '')
 return f,J,eq,q,b
def evaluate(d,target,grid,cap,n,offset,free):
 x,y=d.Speed.to_numpy(float),d[target].to_numpy(float)
 N=len(x);lo,hi=x.min(),x.max();span=hi-lo
 z=np.linspace(min(lo,grid.min()),max(hi,grid.max()),501)
 groups=d.Voyage
 g=groups.nunique() if groups.notna().all() else 0
 if g>=3:folds=list(GroupKFold(min(5,g)).split(x,groups=groups));method='Held-out voyages'
 else:folds=list(TimeSeriesSplit(3).split(x));method='Expanding chronological windows'
 base=np.sqrt(np.mean(np.concatenate([y[j]-y[a].mean() for a,j in folds])**2))
 rows=[];models={}
 for i,name in enumerate(names):
  r=dict(Model=name);rows.append(r)
  try:
   f,J,eq,q,b=fit(i,x,y,n,offset,free)
   M=J(x);p=M.shape[1];df=N-p;e=f(x)-y;ss=e@e
   R=1-ss/np.sum((y-y.mean())**2) if np.ptp(y)>0 else np.nan
   r.update(Equation=eq,Parameters=p,R2=R,Adjusted=1-(1-R)*(N-1)/df if df>0 else np.nan,RMSE=np.sqrt(ss/N),MAE=np.mean(abs(e)),MAPE_pct=100*np.mean(abs(e/y)) if (y!=0).all() else np.nan,Bias=e.mean())
   bad=[];warn=[];v=f(z)
   slope=np.diff(v).min()
   if i in [1,5,7]:
    der=np.polynomial.Polynomial(b).deriv()
    slope=min(der(u) for u in [z[0],z[-1],*der.deriv().roots()] if z[0]<=u<=z[-1])
   if not np.isfinite(v).all() or v.min()<0 or slope < -1e-10:bad.append('Negative, decreasing or invalid curve')
   if cap and v.max()>cap:bad.append('Above consumption limit')
   if i in [3,6,8] and not 1.5<=q<=5:warn.append('Unusual exponent')
   if max(lo-z[0],z[-1]-hi)>.3*span:warn.append('Long extrapolation')
   cond=np.linalg.cond(M/np.maximum(np.linalg.norm(M,axis=0),1e-14))
   if cond>1e6 or df<=0:bad.append('Unstable coefficients')
   if N<12 or len(np.unique(x))<5 or span<.5:bad.append('Limited speed coverage or sample')
   cov=np.linalg.pinv(M) if df>0 and cond<=1e6 else None
   def predict(u,f=f,J=J,cov=cov,df=df,ss=ss):
    a=f(u);h=np.full(len(u),np.nan);k=h
    if cov is not None:
     w=np.sum((J(u)@cov)**2,axis=1);s=t.ppf(.975,df)*np.sqrt(ss/df)
     h=s*np.sqrt(w);k=s*np.sqrt(1+w)
    return pd.DataFrame(dict(kn=u,Estimate=a,CI_low=a-h,CI_high=a+h,PI_low=a-k,PI_high=a+k,Outside=(u<lo)|(u>hi)))
   models[name]=predict
   errors=[];drift=[]
   for a,j in folds:
    F=fit(i,x[a],y[a],n,offset,free)[0]
    errors.extend(F(x[j])-y[j]);drift.append(np.max(abs(F(z)-v))/y.mean())
   E=np.array(errors);cv=np.sqrt(np.mean(E**2))
   r.update(CV_RMSE=cv,CV_MAE=np.mean(abs(E)),Drift=max(drift))
   if not np.isfinite(cv) or cv>=base or cv>.25*y.mean():bad.append('Weak validation against mean or error above 25%')
   if max(drift)>.4:bad.append('Fold predictions unstable')
   if 'Long extrapolation' in warn and max(lo-z[0],z[-1]-hi)>span:bad.append('Beyond one observed span')
   r['Eligible']=not bad;r['Review']=' / '.join(bad+warn) or 'Passed'
  except (ValueError,np.linalg.LinAlgError,FloatingPointError) as ex:r.update(Eligible=False,Review=str(ex))
 T=pd.DataFrame(rows).set_index('Model');ok=T[T.Eligible]
 best=None
 if len(ok):
  pool=ok[ok.CV_RMSE<=ok.CV_RMSE.min()*1.05+1e-9]
  best=pool.sort_values(['Parameters','Drift','CV_MAE']).index[0]
 return T,models,best,f'{method}, {len(folds)} folds. Mean-only baseline RMSE {base:.3f} MT/day. Among eligible models within 5% of the lowest validation RMSE, fewer parameters win, followed by lower prediction drift and validation MAE.'
