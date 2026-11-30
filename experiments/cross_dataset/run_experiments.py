"""Reproducible offline experiments; never writes application DB or model catalog."""
import os
os.environ.setdefault('OMP_NUM_THREADS','1')
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import sys, json, hashlib, time, math, warnings, itertools
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
import numpy as np
import pandas as pd
from scipy.stats import norm
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from backend.app.models.registry import create_model, parameter_grid
from backend.app.features.feature_engineering import FeatureEngineer
from backend.app.models.supervised import SupervisedModel
from backend.app.evaluation.metrics import calculate_metrics
from backend.app.evaluation.probabilistic_metrics import ResidualCalibrator, probabilistic_metrics
from backend.app.data.diagnostics import diagnostics
from backend.app.schemas.inventory import InventoryInputs
from backend.app.inventory.recommendations import recommend
from backend.app.simulation.inventory_simulator import simulate_paths
OUT=ROOT/'experiments/cross_dataset'
H=28
SEED=20261124
SOURCES={'kaggle':ROOT/'data/imports/kaggle-store-item-sales.csv','retail':Path('/Users/ketan/Downloads/retail_store_inventory.csv')}
MODELS=['naive','seasonal_naive','moving_average','ets','arima','sarima','lightgbm','xgboost','nbeats','lgb_basic','lgb_external']
PARAMS={n:parameter_grid(n,False,12)[0] for n in ['lightgbm','xgboost','nbeats']}

def serial(x):
 if isinstance(x,dict):return {str(k):serial(v) for k,v in x.items()}
 if isinstance(x,(list,tuple)):return [serial(v) for v in x]
 if isinstance(x,np.ndarray):return serial(x.tolist())
 if isinstance(x,(np.integer,)):return int(x)
 if isinstance(x,(float,np.floating)):return float(x) if np.isfinite(x) else None
 if isinstance(x,(np.bool_,)):return bool(x)
 if isinstance(x,(pd.Timestamp,)):return x.isoformat()
 return x

def save(path,x):path.write_text(json.dumps(serial(x),indent=2,allow_nan=False))
def metric(y,p,train):return calculate_metrics(y,p,train).model_dump()

def load(dataset):
 raw=pd.read_csv(SOURCES[dataset])
 f=raw.rename(columns={'Date':'date','Store ID':'store_id','Product ID':'product_id','Units Sold':'units_sold','Price':'price','Discount':'discount_pct','Holiday/Promotion':'promo_flag','Competitor Pricing':'competitor_price'})
 f['date']=pd.to_datetime(f.date);f['store_id']=f.store_id.astype(str);f['product_id']=f.product_id.astype(str)
 if 'price' not in f:f['price']=np.nan
 return raw,f.sort_values(['store_id','product_id','date']).reset_index(drop=True)

class Features(FeatureEngineer):
 def __init__(self,variant):super().__init__();self.variant=variant
 def transform(self,frame):
  f=super().transform(frame)
  if self.variant=='external':
   for c in ['price','discount_pct','promo_flag','competitor_price']:
    if c in f:f['observed_'+c+'_lag1']=f[c].shift(1)
  return f
 def columns(self,frame):
  cols=[c for c in super().columns(frame) if not c.startswith('price') and c not in ['promotion','holiday','discount']]
  if self.variant=='basic':cols=[c for c in cols if not c.startswith('rolling_')]
  if self.variant=='external':cols += [c for c in frame if c.startswith('observed_')]
  return cols

class ExperimentalTree(SupervisedModel):
 def __init__(self,name,variant):super().__init__('D',7,H,**PARAMS[name]);self.name=name;self.variant=variant
 def estimator(self):
  if self.name=='lightgbm':
   from lightgbm import LGBMRegressor
   return LGBMRegressor(objective='regression',random_state=42,n_jobs=1,verbosity=-1,deterministic=True,force_col_wise=True,**self.params)
  from xgboost import XGBRegressor
  return XGBRegressor(objective='reg:squarederror',random_state=42,n_jobs=1,tree_method='hist',**self.params)
 def fit(self,history):
  from sklearn.impute import SimpleImputer
  self.history=history.copy().reset_index(drop=True);self.engineer=Features(self.variant)
  f=self.engineer.transform(self.history);self.features=self.engineer.columns(f);mask=f.sales_lag_28.notna()
  if mask.sum()<20:raise ValueError('Fewer than 20 supervised rows after lag warmup')
  self.imputer=SimpleImputer(strategy='median',keep_empty_features=True)
  x=self.imputer.fit_transform(f.loc[mask,self.features]);y=f.loc[mask,'units_sold'].to_numpy(float)
  self.regressor=self.estimator();self.regressor.fit(x,y)
  self.train_metrics=metric(y,np.maximum(0,self.regressor.predict(x)),history.units_sold)
  self.fitted_params=self.params.copy();return self
 def predict(self,horizon):
  hist=self.history.tail(28).copy();out=[];last=self.history.iloc[-1]
  for date in pd.date_range(last.date+pd.Timedelta(days=1),periods=horizon):
   row={'date':date,'units_sold':np.nan,'price':last.price,'store_id':last.store_id,'product_id':last.product_id}
   for c in ['discount_pct','promo_flag','competitor_price']:
    if c in hist:row[c]=last[c]
   hist=pd.concat([hist,pd.DataFrame([row])],ignore_index=True)
   x=self.imputer.transform(self.engineer.transform(hist).tail(1)[self.features]);p=max(0,float(self.regressor.predict(x)[0]));out.append(p)
   hist.loc[hist.index[-1],'units_sold']=p;hist=hist.tail(28).reset_index(drop=True)
  return np.array(out)

def model(name,n):
 if name in ['lightgbm','xgboost','lgb_basic','lgb_external']:
  return ExperimentalTree('xgboost' if name=='xgboost' else 'lightgbm',{'lgb_basic':'basic','lgb_external':'external'}.get(name,'full'))
 return create_model(name,'D',7,H,PARAMS.get(name,{}),n)

def fit_predict(name,hist,h=H):
 start=time.perf_counter();m=model(name,len(hist));m.fit(hist);pred=m.predict(h)
 if not np.isfinite(pred).all():raise ValueError('Non-finite prediction')
 return m,pred,time.perf_counter()-start

def development(task):
 dataset,store,sku,f=task;results={}
 for name in MODELS:
  if name=='lgb_external' and dataset!='retail':continue
  folds=[]
  for end in [len(f)-5*H,len(f)-4*H]:
   hist=f.iloc[:end];val=f.iloc[end:end+H]
   try:
    m,p,t=fit_predict(name,hist)
    folds.append({'end':end,'train_end':str(hist.date.iloc[-1].date()),'validation_start':str(val.date.iloc[0].date()),'validation_end':str(val.date.iloc[-1].date()),'actual':val.units_sold.tolist(),'predicted':p.tolist(),'metrics':metric(val.units_sold,p,hist.units_sold),'seconds':t,'params':m.fitted_params,'features':m.features})
   except Exception as ex:folds.append({'error':str(ex),'end':end})
  results[name]=folds
 return {'dataset':dataset,'store':store,'sku':sku,'models':results}

def final(task):
 dataset,store,sku,f=task;results={};test=f.iloc[-H:];prefix=f.iloc[:-H]
 for name in MODELS:
  if name=='lgb_external' and dataset!='retail':continue
  try:
   residual=[]
   for end in [len(f)-3*H,len(f)-2*H]:
    _,p,_=fit_predict(name,f.iloc[:end]);residual.extend(f.iloc[end:end+H].units_sold.to_numpy()-p)
   m,p,t=fit_predict(name,prefix);cal=ResidualCalibrator().fit(np.array(residual));q=cal.predict(p)
   results[name]={'raw':p.tolist(),'actual':test.units_sold.tolist(),'dates':test.date.dt.strftime('%Y-%m-%d').tolist(),'quantiles':q.tolist(),'residuals':residual,'offsets':cal.offsets.tolist(),'raw_metrics':metric(test.units_sold,p,prefix.units_sold),'calibrated_metrics':metric(test.units_sold,q[:,1],prefix.units_sold),'probabilistic_metrics':probabilistic_metrics(test.units_sold,q),'seconds':t,'params':m.fitted_params,'features':m.features,'train_metrics':getattr(m,'train_metrics',None)}
  except Exception as ex:results[name]={'error':str(ex)}
 curves=[]
 for frac in [.2,.4,.6,.8,1.]:
  try:
   end=len(f)-5*H;n=max(48,int(end*frac));hist=f.iloc[end-n:end]
   m,p,t=fit_predict('lightgbm',hist);v=metric(f.iloc[end:end+H].units_sold,p,hist.units_sold)
   ntest=max(48,int(len(prefix)*frac));m2,p2,t2=fit_predict('lightgbm',prefix.iloc[-ntest:]);tm=metric(test.units_sold,p2,prefix.iloc[-ntest:].units_sold)
   curves.append({'dataset':dataset,'store':store,'sku':sku,'fraction':frac,'development_training_observations':n,'final_training_observations':ntest,'training_metrics':m.train_metrics,'validation_metrics':v,'final_metrics':tm,'training_seconds':t,'final_fit_seconds':t2})
  except Exception as ex:curves.append({'fraction':frac,'error':str(ex)})
 return {'dataset':dataset,'store':store,'sku':sku,'models':results,'learning_curve':curves}

def dataset_analysis(raw,f,dataset):
 rows=[]
 for (store,sku),g in f.groupby(['store_id','product_id']):
  y=g.units_sold;diag=diagnostics(g,'D');rows.append({'store':store,'sku':sku,'n':len(g),'start':str(g.date.min().date()),'end':str(g.date.max().date()),'mean':y.mean(),'median':y.median(),'variance':y.var(),'std':y.std(),'cv':y.std()/y.mean(),'zero_fraction':(y==0).mean(),'missing_dates':len(pd.date_range(g.date.min(),g.date.max()))-g.date.nunique(),**diag})
 info={'name':SOURCES[dataset].name,'path':str(SOURCES[dataset]),'sha256':hashlib.sha256(SOURCES[dataset].read_bytes()).hexdigest(),'rows':len(raw),'columns':len(raw.columns),'column_names':list(raw.columns),'dtypes':raw.dtypes.astype(str).to_dict(),'missing':raw.isna().sum().to_dict(),'duplicate_rows':int(raw.duplicated().sum()),'duplicate_keys':int(f.duplicated(['date','store_id','product_id']).sum()),'stores':sorted(f.store_id.unique()),'products':sorted(f.product_id.unique()),'series_count':len(rows),'date_min':str(f.date.min().date()),'date_max':str(f.date.max().date()),'frequency':'D (verified per-series calendar gaps)','mean':f.units_sold.mean(),'median':f.units_sold.median(),'variance':f.units_sold.var(),'std':f.units_sold.std(),'demand_quantiles':f.units_sold.quantile([0,.01,.1,.25,.5,.75,.9,.99,1]).to_dict(),'zero_fraction':(f.units_sold==0).mean(),'negative_demand':int((f.units_sold<0).sum()),'numeric_summary':raw.select_dtypes('number').describe().to_dict(),'categorical_values':{c:raw[c].unique().tolist() for c in raw.select_dtypes('object') if raw[c].nunique()<100},'per_series':rows}
 if dataset=='retail':
  info['metadata_consistency']={'stores_with_multiple_regions':int((f.groupby('store_id').Region.nunique()>1).sum()),'products_with_multiple_categories':int((f.groupby('product_id').Category.nunique()>1).sum())}
  info['provided_forecast_minus_actual']=(raw['Demand Forecast']-raw['Units Sold']).describe().to_dict()
 return info

def inventory(task):
 dataset,store,sku,f,record,winner=task
 if winner not in record['models'] or 'error' in record['models'][winner]:return {'dataset':dataset,'store':store,'sku':sku,'error':'Missing selected forecast'}
 r=record['models'][winner];hist=f.iloc[:-H];mean=float(hist.units_sold.tail(90).mean());sigma=float(hist.units_sold.tail(90).std())
 inputs=InventoryInputs(on_hand_inventory=math.ceil(mean*7),lead_time=3,service_level=.95,target_coverage_periods=7,unit_cost=10,holding_cost_per_unit_per_year=2,ordering_cost=20,stockout_cost=8,currency='USD',uncertainty_samples=1000,block_size=7,seed=42)
 dates=r['dates'];forecast={'run_id':'offline','dataset_id':dataset,'store_id':store,'product_id':sku,'frequency':'D','history':[{'actual':float(x)} for x in hist.units_sold],'calibration':{'records':[{'residual':x} for x in r['residuals']]},'forecast':[{'date':d,'p10':q[0],'p50':q[1],'p90':q[2]} for d,q in zip(dates,r['quantiles'])]}
 treat=recommend(forecast,inputs)
 safety=float(norm.ppf(.95)*sigma*np.sqrt(3));control={'reorder_point':mean*3+safety,'target_inventory_position':mean*7+safety,'eoq':None,'safety_stock':safety}
 # Neutral generator: resample observed pre-test demand, not either policy's forecast.
 rng=np.random.default_rng(SEED);source=hist.units_sold.tail(56).to_numpy();starts=rng.integers(0,len(source),(500,4));idx=((starts[:,:,None]+np.arange(7))%len(source)).reshape(500,H);paths=source[idx]
 results={}
 for scen,demand in [('historical_block_bootstrap',paths),('actual_test_replay',np.array(r['actual'])[None,:])]:
  delays=np.full(demand.shape,3,int);a=simulate_paths(demand,delays,inputs,control,'D',dates,'lost_sales');b=simulate_paths(demand,delays,inputs,treat,'D',dates,'lost_sales');results[scen]={'control':{k:v for k,v in a.items() if k not in ['trajectory','example_path']},'treatment':{k:v for k,v in b.items() if k not in ['trajectory','example_path']}}
 return {'dataset':dataset,'store':store,'sku':sku,'inputs':inputs.model_dump(),'control_policy':control,'treatment_policy':{k:treat[k] for k in ['safety_stock','reorder_point','target_inventory_position','eoq']},'scenarios':results}

def run_pool(fn,tasks,stage):
 results=[]
 with ProcessPoolExecutor(max_workers=4,mp_context=mp.get_context('spawn')) as pool:
  for i,r in enumerate(pool.map(fn,tasks),1):
   results.append(r);save(OUT/f'{stage}.json',results)
   print(stage,i,'/',len(tasks),r['dataset'],r['store'],r['sku'],flush=True)
 return results

def main():
 OUT.mkdir(exist_ok=True,parents=True);tasks=[];analyses={};rng=np.random.default_rng(SEED)
 for dataset in SOURCES:
  raw,f=load(dataset);analyses[dataset]=dataset_analysis(raw,f,dataset)
  for store,g in f.groupby('store_id',sort=True):
   count=3 if dataset=='kaggle' else 6
   skus=sorted(rng.choice(sorted(g.product_id.unique()),count,replace=False))
   for sku in skus:tasks.append((dataset,store,sku,g[g.product_id==sku].reset_index(drop=True)))
 save(OUT/'dataset_analysis.json',analyses)
 protocol={'seed':SEED,'horizon':H,'cohort':[(d,s,k,len(f)) for d,s,k,f in tasks],'validation':'two disjoint 28-day folds preceding calibration','calibration':'56 observations, two prequential 28-day blocks','test':'last 28 observations, fixed-origin forecast','selection':'lowest pooled validation WAPE within statistical and tree families; no final test selection','hypotheses':'two-sided H0 paired expected loss difference = 0; H1 nonzero; positive control-minus-treatment is improvement','primary_metric':'pooled WAPE for forecasting; mean simulated operating cost for inventory','alpha':.05,'practical_forecast_threshold':'at least 5% relative WAPE reduction; RMSE cannot worsen >5%; interval coverage >=70% as exploratory guardrail, nominal80%','inventory_threshold':'at least5% cost reduction; fill rate drop <=1 percentage point','inference':'joint-date circular block bootstrap, block7 primary and14 sensitivity, 4999 replicates; keeps all sampled series together; Holm across planned comparisons; C store-cluster exact sign-flip','power':'80% target, development-based block variance approximation for5% relative error improvement; not guaranteed and no post-hoc observed power','scope':'30 stratified series per dataset, descriptive full-catalog analysis; retrospective offline evaluation, not production A/B','features':{'basic':'7 calendar +6 shifted demand lags; no external','full':'basic +7/14/28 shifted rolling means and stds; no external','external':'full +lag1 observed price, discount percent, combined holiday/promotion flag, competitor price; future values persisted from forecast origin; no realized holdout predictors'},'parameters':PARAMS,'inventory_assumptions':'synthetic USD unit10 holding2/unit/year ordering20/order shortage8/unit; lead3 coverage7 startingstock=ceil(7*last90mean), service95%; noEOQ annual demand unknown; neutral500pretest56day circularblock7 paths shared exactly by policies; actualtest replay secondary','learning_curve':'same LightGBM params, last20/40/60/80/100% prefix, fixed validation and final dates; training error teacher-forced in-sample; not directly comparable to recursive holdout','limitations':'Existing archived tests have already been inspected; results are retrospective. No preregistration with external registry. Short28day test; only4weekly blocks; cross-series/time joint dependence retained conditional on sampled catalog.'}
 save(OUT/'protocol_before_evaluation.json',protocol)
 dev=run_pool(development,tasks,'development')
 selection={}
 for dataset in SOURCES:
  scores={}
  for name in MODELS:
   folds=[fold for r in dev if r['dataset']==dataset for fold in r['models'].get(name,[])];ok=[f for f in folds if 'error' not in f]
   scores[name]={'successful_folds':len(ok),'total_folds':len(folds),'pooled_wape':sum(sum(abs(np.array(f['actual'])-np.array(f['predicted']))) for f in ok)/sum(sum(f['actual']) for f in ok) if ok else None}
  def select(names):
   eligible=[n for n in names if scores[n]['successful_folds']==60]
   if not eligible:raise RuntimeError('No complete candidate '+dataset+str(names))
   return min(eligible,key=lambda n:(scores[n]['pooled_wape'],n))
  selection[dataset]={'statistical':select(['arima','sarima','ets']),'tree':select(['lightgbm','xgboost']),'scores':scores}
 save(OUT/'selection_frozen_before_test.json',selection)
 end=run_pool(final,tasks,'final')
 invtasks=[(*t,next(r for r in end if (r['dataset'],r['store'],r['sku'])==t[:3]),selection[t[0]]['tree']) for t in tasks]
 run_pool(inventory,invtasks,'inventory')
 print('ALL EXPERIMENT FITS COMPLETE',flush=True)
if __name__=='__main__':main()
