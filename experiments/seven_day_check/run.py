import sys,json
from pathlib import Path
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R))
from backend.app.services.advanced_training import train_advanced
from backend.app.schemas.advanced import TrainingRequest
from backend.app.evaluation.metrics import calculate_metrics
f=pd.read_csv('/Users/ketan/Downloads/retail_store_inventory.csv').rename(columns={'Date':'date','Store ID':'store_id','Product ID':'product_id','Units Sold':'units_sold','Price':'price'})
f.date=pd.to_datetime(f.date);f=f[(f.store_id=='S004')&(f.product_id=='P0016')].sort_values('date').reset_index(drop=True)
seed=20261126;start=int(np.random.default_rng(seed).integers(600,len(f)-6));train=f.iloc[:start].copy();actual=f.iloc[start:start+7]
print('Selected once:',train.date.iloc[-1],actual.date.tolist(),flush=True)
request=TrainingRequest(dataset_id='offline-retail',store_id='S004',product_id='P0016',horizon=7,folds=3,tuning_trials=4)
out=R/'experiments/seven_day_check';result=train_advanced(train,request,'random-seven-day',out/'artifacts')
table=pd.DataFrame(result['forecast']);table['actual']=actual.units_sold.to_numpy();table['absolute_error']=abs(table.actual-table.p50);table.to_csv(out/'predicted_vs_actual.csv',index=False)
metrics=calculate_metrics(table.actual.to_numpy(),table.p50.to_numpy(),train.units_sold.to_numpy()).model_dump()
report={'seed':seed,'sampling':'uniform start index from600 through n-7; first draw only','training_start':str(train.date.iloc[0].date()),'training_end':str(train.date.iloc[-1].date()),'training_rows':len(train),'champion':result['champion_model'],'metrics_on_random_week':metrics,'comparison':table.to_dict('records'),'internal_run':result}
(out/'results.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='internal_run'},indent=2))
