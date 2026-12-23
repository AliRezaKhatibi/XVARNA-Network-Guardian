"""Reproducible, offline flow-level benchmark. Never deploy these models."""
import argparse
import hashlib
import json
import platform
import time
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = ["dur", "spkts", "dpkts", "sbytes", "dbytes"]
SEED = 42

def read_dataset(path,features=FEATURES):
    frame = pd.read_csv(path, usecols=features + ["label"])
    raw = len(frame)
    # Strictly nonnegative finite numeric data, labels 0/1 only.
    valid = np.isfinite(frame[features]).all(axis=1) & (frame[features] >= 0).all(axis=1) & frame.label.isin([0,1])
    frame = frame.loc[valid].copy()
    valid_rows = len(frame)
    # One row per exact feature vector. Contradictory label groups cannot supervise.
    inconsistent = frame.groupby(features, dropna=False).label.transform("nunique") > 1
    conflicting_rows = int(inconsistent.sum())
    frame = frame.loc[~inconsistent].drop_duplicates(features).reset_index(drop=True)
    split = np.array([int.from_bytes(hashlib.sha256(("xng-v1|"+"|".join(format(float(v),".17g") for v in obs)).encode()).digest()[:8],"big")%100
                      for obs in frame[features].to_numpy()])
    partitions = {"train":split<60,"validation":(split>=60)&(split<80),"test":split>=80}
    audit = {"raw_rows":raw,"invalid_rows_removed":raw-valid_rows,"conflicting_rows_removed":conflicting_rows,
             "duplicate_rows_removed":valid_rows-conflicting_rows-len(frame),"retained_rows":len(frame),
             "split_method":"deterministic exact-feature hash; no chronology/site/session metadata in sample",
             "partitions":{k:{"rows":int(mask.sum()),"benign":int((frame.loc[mask,"label"]==0).sum()),"anomaly":int((frame.loc[mask,"label"]==1).sum())} for k,mask in partitions.items()}}
    for k,mask in partitions.items():
        if len(set(frame.loc[mask,"label"]))!=2:
            raise ValueError(f"{k} needs both classes")
    return frame, partitions, audit

def threshold_at_fpr(scores,y,cap):
    # For threshold >= cut, choose smallest cut meeting empirical cap, ties handled.
    benign=np.sort(scores[y==0])
    n=len(benign)
    rank=n-int(np.floor(n*cap))-1
    return float(np.nextafter(benign[max(rank,0)],np.inf))

def metrics(y,scores,threshold):
    pred=scores>=threshold
    tn,fp,fn,tp=confusion_matrix(y,pred,labels=[0,1]).ravel()
    return {"average_precision":float(average_precision_score(y,scores)),"roc_auc":float(roc_auc_score(y,scores)),
            "precision":float(precision_score(y,pred,zero_division=0)),"recall":float(recall_score(y,pred,zero_division=0)),
            "f1":float(f1_score(y,pred,zero_division=0)),"false_positive_rate":float(fp/(fp+tn)),
            "tn":int(tn),"fp":int(fp),"fn":int(fn),"tp":int(tp)}

def benchmark(path, cap=.05):
    if not 0<cap<1: raise ValueError("cap must be between zero and one")
    df, p, audit=read_dataset(path)
    x=np.log1p(df[FEATURES].to_numpy(dtype=float))
    y=df.label.to_numpy(dtype=int)
    xt,yt=x[p["train"]],y[p["train"]]
    benign=xt[yt==0]
    med=np.median(benign,axis=0)
    mad=np.maximum(.1,1.4826*np.median(np.abs(benign-med),axis=0))
    models={
        "median_mad": (None, lambda v: np.max(np.abs(v-med)/mad,axis=1), True),
        "isolation_forest": (IsolationForest(n_estimators=150,random_state=SEED,n_jobs=2), None, True),
        "logistic_regression": (make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000,random_state=SEED)), None, False),
        "random_forest": (RandomForestClassifier(n_estimators=150,max_depth=12,min_samples_leaf=3,random_state=SEED,n_jobs=2), None, False),
        "mlp": (make_pipeline(StandardScaler(),MLPClassifier(hidden_layer_sizes=(32,16),max_iter=150,early_stopping=True,random_state=SEED)),None,False),
    }
    out={}
    for name,(model,predict,normal_only) in models.items():
        start=time.perf_counter()
        if model is not None:
            if normal_only:
                model.fit(benign)
                predict=lambda v,m=model: -m.score_samples(v)
            else:
                model.fit(xt,yt)
                predict=lambda v,m=model:m.predict_proba(v)[:,1]
        fit_seconds=time.perf_counter()-start
        val=predict(x[p["validation"]])
        cut=threshold_at_fpr(val,y[p["validation"]],cap)
        start=time.perf_counter()
        test=predict(x[p["test"]])
        prediction_seconds=time.perf_counter()-start
        out[name]={"threshold":cut,"training":"benign-only" if normal_only else "labeled supervised",
                   "validation":metrics(y[p["validation"]],val,cut),"test":metrics(y[p["test"]],test,cut),
                   "fit_seconds":round(fit_seconds,6),"test_score_seconds":round(prediction_seconds,6)}
    return {"status":"exploratory research benchmark; not operational validation",
            "source_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"feature_names":FEATURES,
            "seed":SEED,"target_validation_fpr":cap,"audit":audit,
            "environment":{"python":platform.python_version(),"numpy":np.__version__,"pandas":pd.__version__,"scikit_learn":sklearn.__version__},
            "models":out,
            "limitations":["single balanced secondary academic sample","no original time/site/session grouping; cannot rule out near-duplicate leakage or source bias",
                           "only exact feature duplicates removed; no unseen-source test","flow-level benchmark not the deployed window baseline",
                           "source dataset is laboratory traffic, not production network","threshold goal is on validation only; test FPR may exceed cap",
                           "no models exported or used for commercial deployment"]}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv",type=Path);parser.add_argument("output",type=Path)
    args=parser.parse_args()
    result=benchmark(args.csv)
    with args.output.open("x",encoding="utf-8") as f: json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({k:v["test"] for k,v in result["models"].items()},indent=2))
if __name__=="__main__": main()
