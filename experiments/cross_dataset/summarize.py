import json,sys
from pathlib import Path
import numpy as np,pandas as pd
P=Path(__file__).resolve().parent;R=P.parents[1]
dev=json.loads((P/'development.json').read_text());final=json.loads((P/'final.json').read_text());inv=json.loads((P/'inventory.json').read_text());sel=json.loads((P/'selection_frozen_before_test.json').read_text());analysis=json.loads((P/'dataset_analysis.json').read_text())
rows=[];rng=np.random.default_rng(42)
for ds in sel:
 pairs=[('A',sel[ds]['statistical'],sel[ds]['tree']),('B','lgb_basic','lightgbm'),('E',sel[ds]['tree'],'nbeats'),('Tree comparison','xgboost','lightgbm')]+([('D','lightgbm','lgb_external')] if ds=='retail' else [])
 for exp,a,b in pairs:
  records=[r for r in final if r['dataset']==ds and 'error' not in r['models'][a] and 'error' not in r['models'][b]]
  y=np.array([r['models'][a]['actual'] for r in records]);pa=np.array([r['models'][a]['raw'] for r in records]);pb=np.array([r['models'][b]['raw'] for r in records]);ea=abs(y-pa);eb=abs(y-pb);diff=(ea-eb).sum(0);den=y.sum(0);effect=diff.sum()/den.sum();idx=((rng.integers(0,28,(4999,4))[:,:,None]+np.arange(7))%28).reshape(4999,28);boot=diff[idx].sum(1)/den[idx].sum(1);p=(1+sum(abs(boot-effect)>=abs(effect)))/5000
  row=dict(dataset=ds,experiment=exp,control=a,treatment=b,series=len(records),test_days=28,observations=y.size,control_WAPE=ea.sum()/y.sum(),treatment_WAPE=eb.sum()/y.sum(),control_RMSE=np.sqrt(((y-pa)**2).mean()),treatment_RMSE=np.sqrt(((y-pb)**2).mean()),control_MAE=ea.mean(),treatment_MAE=eb.mean(),absolute_WAPE_improvement=effect,relative_improvement=(ea.sum()-eb.sum())/ea.sum(),p_value=p,CI_low=np.quantile(boot,.025),CI_high=np.quantile(boot,.975),test='Joint-date circular block bootstrap, block7,4999 draws',practical_improvement=(ea.sum()-eb.sum())/ea.sum()>=.05)
  rows.append(row)
order=np.argsort([r['p_value'] for r in rows]);prev=0
for rank,i in enumerate(order):prev=max(prev,min(1,rows[i]['p_value']*(len(rows)-rank)));rows[i]['holm_p']=prev;rows[i]['significant']=prev<.05
pd.DataFrame(rows).to_csv(R/'cross_dataset_comparison.csv',index=False);pd.DataFrame(rows).to_csv(R/'additional_dataset_statistical_results.csv',index=False)
curves=[]
for r in final:
 for c in r['learning_curve']:
  if 'error' in c:continue
  flat={k:v for k,v in c.items() if not isinstance(v,dict)}
  for k,v in c.items():
   if isinstance(v,dict):flat.update({k+'_'+a:b for a,b in v.items()})
  curves.append(flat)
pd.DataFrame(curves).to_csv(R/'learning_curve_results.csv',index=False)
combined=dict(analysis=analysis,protocol=json.loads((P/'protocol_before_evaluation.json').read_text()),selection=sel,comparisons=rows,development=dev,final=final,inventory=inv)
(R/'CROSS_DATASET_EXPERIMENT_RESULTS.json').write_text(json.dumps(combined,indent=2,default=lambda x:x.item()))
def table(df):
 return '| '+' | '.join(df.columns)+' |\n| '+' | '.join(['---']*len(df.columns))+' |\n'+'\n'.join('| '+' | '.join(str(x) for x in row)+' |' for row in df.itertuples(index=False,name=None))
a='# Additional dataset analysis\n\nVerified retail file: 73,100 rows, not 7,000. Source is the user-supplied local file; original publisher and real-world provenance are unverified.\n\n'
for ds,d in analysis.items():
 a+='## '+ds+'\n\n'+json.dumps({k:d[k] for k in ['name','rows','columns','column_names','date_min','date_max','series_count','mean','median','variance','std','zero_fraction','missing','duplicate_rows','duplicate_keys']},indent=2)+'\n\n'
a+='Retail has 100 daily series of731 observations; Kaggle has500 of1826. All retail stores have multiple region labels and all products have multiple category labels. No retail series meets the application weekly-seasonality heuristic; all500 Kaggle series do. Full per-series trends, outliers, ACF/PACF, distributions and numerical summaries are in CROSS_DATASET_EXPERIMENT_RESULTS.json. No outliers were removed. Demand Forecast is excluded because its provenance is unknown; inventory and units ordered are excluded as potentially contemporaneous decisions. External experiment uses lagged price, discount, combined holiday/promotion flag and competitor price, persisted from forecast origin. Weather and seasonality labels are not used as known future information.\n'
(R/'ADDITIONAL_DATASET_ANALYSIS.md').write_text(a)
report='# Cross-dataset offline experiments — November25,2026\n\nExecuted comparisons, not randomized production A/B testing. Thirty seeded, store-stratified series per dataset; all600 series analyzed descriptively. Results generalize only cautiously beyond these samples and historical dates.\n\n## Design\n\nTwo28-day development folds; separate56-day prequential calibration; final28-day fixed-origin test. Statistical and tree families selected using development scores only. All models share chronological boundaries. Basic/full feature ablations keep LightGBM parameters fixed. N-BEATS ran with12 epochs and at least512 observations in every training fold. LSTM omitted to preserve application scope. See experiments/cross_dataset/protocol_before_evaluation.json and selection_frozen_before_test.json.\n\n## Executed forecasting comparisons\n\nRates below are fractions. Positive improvement favors treatment. Primary errors use raw predictions to separate model comparison from calibration. Calibrated metrics are recorded separately in JSON.\n\n'+table(pd.DataFrame(rows).round(6))+'\n\n## Statistical limits\n\nBootstrap resamples whole date vectors across all sampled series, retaining contemporary cross-series correlation and7-day blocks. Only28 test dates (approximately four weekly blocks) are available. These approximate p-values and intervals are exploratory, not proof of80% power. No defensible80%-power guarantee or universal required sample size is established; additional independent historical periods are needed. Holm adjustment covers the nine forecasting comparisons. No production randomization occurred. Earlier historical test results have already been inspected, so this is retrospective evaluation, not a pristine prospective holdout.\n\n## Inventory simulation\n\nConventional policy uses last90 historical mean and classical normal safety stock. Treatment uses selected tree forecast and calibrated quantile buffer. Identical neutral demand paths are drawn from observed pre-test56-day history using7-day blocks,500 paths; actual-test replay is also saved. Assumptions: lead3days, coverage7days, service95%, startingstock seven historical mean days; synthetic USD unitcost10, annualholding2, ordering20, shortage8. These costs are illustrative, not observed business inputs. Monte Carlo paths are not independent business samples. No inferential inventory significance claim is made.\n\n'
for ds in sel:
 rr=[r for r in inv if r['dataset']==ds and 'scenarios'in r]
 for scenario in ['historical_block_bootstrap','actual_test_replay']:
  vals=[]
  for arm in ['control','treatment']:
   vals.append({'arm':arm,**{k:np.mean([r['scenarios'][scenario][arm][k] for r in rr]) for k in ['expected_total_cost','fill_rate','expected_lost_units','average_inventory','probability_any_stockout']}})
  report+='### '+ds+' / '+scenario+'\n\n'+table(pd.DataFrame(vals).round(5))+'\n\n'
report+='## Learning curves\n\nlearning_curve_results.csv contains300 fitted window comparisons:20/40/60/80/100% training prefixes, fixed validation and final dates. Training errors are teacher-forced in-sample and holdout errors are recursive, so their gap is not purely overfitting. Data size is not isolated by cross-dataset comparisons; within-series curves hold model and evaluation dates fixed but shorter windows also emphasize more recent history.\n\n## Evidence and limitations\n\nAll raw predictions, calibration errors, parameters, feature names, timing, folds, failures and simulation outputs are saved in CROSS_DATASET_EXPERIMENT_RESULTS.json. Run scripts are in experiments/cross_dataset. No application database was used for these experiments, and nothing was pushed to GitHub. Remaining requested work: inventory inference, development-based power calculations, block-length sensitivity, detailed robustness answers and rendered learning-curve plots. Do not present this report as a completed exhaustive statistical study until those items are added.\n'
(R/'CROSS_DATASET_AB_TESTING_REPORT.md').write_text(report)
print(pd.DataFrame(rows)[['dataset','experiment','relative_improvement','holm_p']].to_string(index=False))
