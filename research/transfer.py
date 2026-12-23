"""Exploratory cross-source test; fit/threshold strictly UNSW only."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier,IsolationForest
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from research.benchmark import read_dataset,threshold_at_fpr,metrics,SEED

FEATURES=["dur","spkts","dpkts"]
CIC_MAP={"Flow Duration":"dur","Total Fwd Packets":"spkts","Total Backward Packets":"dpkts","Label":"label"}

def external_frame(path):
    frame=pd.read_csv(path,usecols=lambda name:name.strip() in CIC_MAP)
    frame.columns=[c.strip() for c in frame.columns]
    frame=frame.rename(columns=CIC_MAP)
    labels=frame["label"].astype(str).str.strip()
    # This pinned sample is a binary benign/bot cohort; reject unknown labels.
    valid_labels=labels.isin(["BENIGN","Bot"])
    if not valid_labels.all():raise ValueError("unexpected external label")
    frame["label"]=labels.eq("Bot").astype(int)
    frame["dur"]=frame["dur"]/1e6
    valid=np.isfinite(frame[FEATURES]).all(axis=1)&(frame[FEATURES]>=0).all(axis=1)
    if not valid.all():raise ValueError("invalid external feature")
    if len(set(frame.label))!=2:raise ValueError("external set needs both classes")
    return frame

def run(unsw,cic):
    df,p,audit=read_dataset(unsw,FEATURES)
    x=np.log1p(df[FEATURES].to_numpy(dtype=float));y=df.label.to_numpy(dtype=int)
    xt,yt=x[p["train"]],y[p["train"]]
    ext=external_frame(cic); xe=np.log1p(ext[FEATURES].to_numpy(dtype=float));ye=ext.label.to_numpy(dtype=int)
    median=np.median(xt[yt==0],axis=0);mad=np.maximum(.1,1.4826*np.median(np.abs(xt[yt==0]-median),axis=0))
    candidates={"median_mad":None,"isolation_forest":IsolationForest(n_estimators=150,random_state=SEED,n_jobs=2),
                "logistic_regression":make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000,random_state=SEED)),
                "random_forest":RandomForestClassifier(n_estimators=150,max_depth=12,min_samples_leaf=3,random_state=SEED,n_jobs=2)}
    results={}
    for name,m in candidates.items():
        if m is None: predict=lambda z:np.max(np.abs(z-median)/mad,axis=1)
        elif name=="isolation_forest":
            m.fit(xt[yt==0]);predict=lambda z:-m.score_samples(z)
        else:
            m.fit(xt,yt);predict=lambda z:m.predict_proba(z)[:,1]
        cut=threshold_at_fpr(predict(x[p["validation"]]),y[p["validation"]],.05)
        results[name]={"threshold_from_unsw_validation":cut,
                       "unsw_internal_test":metrics(y[p["test"]],predict(x[p["test"]]),cut),
                       "cic_external_cohort":metrics(ye,predict(xe),cut)}
    return {"status":"exploratory cross-dataset shift test; not representative or production-ready",
            "features":["duration_seconds","forward_packets","backward_packets"],
            "unsw_sha256":hashlib.sha256(unsw.read_bytes()).hexdigest(),"cic_sample_sha256":hashlib.sha256(cic.read_bytes()).hexdigest(),
            "training_audit":audit,
            "external_audit":{"rows":len(ext),"benign":int((ye==0).sum()),"bot":int((ye==1).sum()),
                              "duplicate_feature_rows":int(ext.duplicated(FEATURES).sum()),
                              "ambiguous_feature_rows":int((ext.groupby(FEATURES).label.transform("nunique")>1).sum()),
                              "no_dedup_external":True},
            "models":results,
            "limitations":["UNSW balanced secondary subset; CIC original mirror, sampled 10 blocks from one Friday-morning file",
                           "only one external positive category and published CICIDS2017 quality issues",
                           "flow termination/direction/packet counting conventions may differ; no byte-feature equivalence assumed",
                           "three-feature dedup changes the source model relative to five-feature benchmark; compare within this experiment",
                           "external rows preserved including duplicates; only aggregate metrics reported; no external tuning",
                           "not the same runtime window model; no model export or deployment"]}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("unsw",type=Path);p.add_argument("cic",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args();r=run(a.unsw,a.cic)
    with a.out.open("x",encoding="utf-8") as f:json.dump(r,f,indent=2,allow_nan=False)
    print(json.dumps({k:v["cic_external_cohort"] for k,v in r["models"].items()},indent=2))
if __name__=="__main__":main()
