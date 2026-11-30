"""Fixed retrospective multi-week comparison for S004/P0016."""
import sys,json,time,math
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R));sys.path.insert(0,str(R/'experiments/cross_dataset'))
from run_experiments import load,fit_predict,metric,save
from backend.app.evaluation.probabilistic_metrics import ResidualCalibrator,probabilistic_metrics
from backend.app.inventory.recommendations import recommend
from backend.app.schemas.inventory import InventoryInputs
from backend.app.simulation.inventory_simulator import simulate_paths
from scipy.stats import norm
O=R/'experiments/forecast_improvement'
NAMES=['naive','seasonal_naive','moving_average','ets','lightgbm','xgboost','lgb_basic','lgb_external'];WINDOWS=[90,180,365,0]
def worker(task):
 f,name,window=task;rows=[]
 for week,end in enumerate(range(len(f)-168,len(f),7),1):
  h=f.iloc[max(0,end-window) if window else 0:end];y=f.iloc[end:end+7]
  try:
   m,p,seconds=fit_predict(name,h,7)
   rows.append({'model':name,'window':window,'week':week,'stage':'development' if week<=12 else 'evaluation','training_rows':len(h),'training_end':str(h.date.iloc[-1].date()),'dates':y.date.dt.strftime('%Y-%m-%d').tolist(),'actual':y.units_sold.tolist(),'predicted':p.tolist(),'metrics':metric(y.units_sold,p,h.units_sold),'seconds':seconds,'train_metrics':getattr(m,'train_metrics',None)})
  except Exception as e:rows.append({'model':name,'window':window,'week':week,'error':str(e)})
 return rows

def main():
 _,allf=load('retail');f=allf[(allf.store_id=='S004')&(allf.product_id=='P0016')].reset_index(drop=True)
 protocol={'series':'S004/P0016','seed':20261126,'development':'first12 of last24 nonoverlapping7-day windows','evaluation':'last12 nonoverlapping7-day windows','candidates':NAMES,'training_windows':WINDOWS,'selection':'pooled development WAPE, ties name/window; evaluate frozen choice on later12 weeks','guardrails':'report RMSE, weeklytotal error, pairedweek uncertainty; no promise of guaranteed improvement','caveat':'Retrospective: some dates inspected in earlier work. No clean prospective confirmation claim.'}
 save(O/'protocol.json',protocol);rows=[]
 with ProcessPoolExecutor(max_workers=4,mp_context=mp.get_context('spawn')) as pool:
  for i,r in enumerate(pool.map(worker,[(f,n,w) for n in NAMES for w in WINDOWS]),1):
   rows+=r;save(O/'raw_results.json',rows);print('configs',i,'/32',flush=True)
 summary=[]
 for n in NAMES:
  for w in WINDOWS:
   for stage in ['development','evaluation']:
    rs=[r for r in rows if r['model']==n and r['window']==w and r.get('stage')==stage and 'error'not in r]
    if not rs:continue
    y=np.array([r['actual'] for r in rs]);p=np.array([r['predicted'] for r in rs]);e=abs(y-p)
    summary.append({'model':n,'window':w,'stage':stage,'weeks':len(rs),'WAPE':e.sum()/y.sum(),'MAE':e.mean(),'RMSE':np.sqrt(((y-p)**2).mean()),'weekly_total_WAPE':abs(y.sum(1)-p.sum(1)).sum()/y.sum(),'bias_units_per_day':(p-y).mean(),'worst_week_WAPE':max(r['metrics']['wape'] for r in rs),'median_week_WAPE':np.median([r['metrics']['wape'] for r in rs]),'seconds':sum(r['seconds'] for r in rs)})
 best=min([s for s in summary if s['stage']=='development' and s['weeks']==12],key=lambda s:(s['WAPE'],s['model'],s['window']))
 save(O/'frozen_selection.json',best);pd.DataFrame(summary).to_csv(O/'model_window_summary.csv',index=False)
 chosen=[r for r in rows if r['model']==best['model'] and r['window']==best['window'] and r.get('stage')=='evaluation'];details=[];inv=[]
 for r in chosen:
  end=int(f.index[f.date==pd.Timestamp(r['dates'][0])][0]);window=best['window'];res=[]
  for ce in range(end-28,end,7):
   hist=f.iloc[max(0,ce-window) if window else 0:ce];_,p,_=fit_predict(best['model'],hist,7);res.extend(f.iloc[ce:ce+7].units_sold.to_numpy()-p)
  q=ResidualCalibrator().fit(np.array(res)).predict(np.array(r['predicted']));prefix=f.iloc[:end];y=np.array(r['actual'])
  for d,a,p,qq in zip(r['dates'],y,r['predicted'],q):details.append({'date':d,'week':r['week'],'actual':a,'raw_prediction':p,'p10':qq[0],'p50':qq[1],'p90':qq[2],'raw_absolute_error':abs(a-p),'p50_absolute_error':abs(a-qq[1])})
  mean=float(prefix.units_sold.tail(90).mean());sd=float(prefix.units_sold.tail(90).std());inputs=InventoryInputs(on_hand_inventory=math.ceil(mean*7),lead_time=3,target_coverage_periods=7,service_level=.95,unit_cost=10,holding_cost_per_unit_per_year=2,ordering_cost=20,stockout_cost=8,block_size=7)
  forecast={'run_id':'offline','dataset_id':'retail','store_id':'S004','product_id':'P0016','frequency':'D','history':[{'actual':float(a)}for a in prefix.units_sold],'forecast':[{'date':d,'p10':v[0],'p50':v[1],'p90':v[2]}for d,v in zip(r['dates'],q)],'calibration':{'records':[{'residual':v}for v in res]}}
  treatment=recommend(forecast,inputs);ss=norm.ppf(.95)*sd*np.sqrt(3);control={'reorder_point':mean*3+ss,'target_inventory_position':mean*7+ss,'eoq':None,'safety_stock':ss}
  result={'week':r['week'],'inputs':inputs.model_dump()}
  for arm,policy in [('control',control),('treatment',treatment)]:
   sim=simulate_paths(y[None,:],np.full((1,7),3),inputs,policy,'D',r['dates'],'lost_sales');result[arm]={k:sim[k]for k in ['expected_total_cost','fill_rate','expected_lost_units','average_inventory','probability_any_stockout']}
  inv.append(result)
 pd.DataFrame(details).to_csv(O/'selected_model_daily_predictions.csv',index=False);save(O/'inventory_replay.json',inv)
 # Three planned evaluation contrasts: selected vs naive/all, movingaverage/all and ETS/all.
 comparisons=[];rng=np.random.default_rng(20261126)
 for baseline in ['naive','moving_average','ets']:
  refs=[r for r in rows if r['model']==baseline and r['window']==0 and r.get('stage')=='evaluation'];y=np.array([r['actual']for r in refs]);a=np.array([r['predicted']for r in refs]);b=np.array([r['predicted']for r in chosen]);diff=(abs(y-a)-abs(y-b)).sum(1);den=y.sum(1);effect=diff.sum()/den.sum();idx=((rng.integers(0,12,(9999,6))[:,:,None]+np.arange(2))%12).reshape(9999,12);boot=diff[idx].sum(1)/den[idx].sum(1);p=(1+sum(abs(boot-effect)>=abs(effect)))/10000
  comparisons.append({'control':baseline+'/all','treatment':best['model']+'/'+str(best['window']),'absolute_WAPE_improvement':effect,'relative_improvement':diff.sum()/abs(y-a).sum(),'CI_low':np.quantile(boot,.025),'CI_high':np.quantile(boot,.975),'p':p})
 prev=0
 for rank,i in enumerate(np.argsort([x['p']for x in comparisons])):prev=max(prev,min(1,comparisons[i]['p']*(3-rank)));comparisons[i]['holm_p']=prev
 save(O/'paired_comparisons.json',comparisons);print('SELECTED',best,flush=True);print('DONE',flush=True)
if __name__=='__main__':main()
