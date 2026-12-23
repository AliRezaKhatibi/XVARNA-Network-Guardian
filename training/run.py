"""Train, compare, save and hash models. Academic subset, not operational validation."""
import argparse
import json
import platform
import time
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier,ExtraTreesClassifier,HistGradientBoostingClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import accuracy_score,balanced_accuracy_score
from research.benchmark import threshold_at_fpr,metrics
from training.data import prepare,sha256,FEATURES,VOLUME,BEHAVIOR
from training.fusionnet import FusionNet

NAMES=("rf5","random_forest","extra_trees","hist_gradient_boosting","mlp","fusionnet","fusionnet_no_gate")
CAPS=(.005,.01,.05)

def measures(y,s,threshold):
    d=metrics(y,s,threshold);pred=s>=threshold
    d.update(accuracy=float(accuracy_score(y,pred)),balanced_accuracy=float(balanced_accuracy_score(y,pred)))
    return d

def test_scores(model,kind,idx,x):
    if kind=="fusionnet":return model.predict_proba(x)
    return model.predict_proba(x[:,idx])[:,1]

def train_suite(data,out,models=NAMES,epochs=70,seed=42,width=48):
    if len(set(models))!=len(models) or any(m not in NAMES for m in models) or not models:raise ValueError("invalid model names")
    if not 4<=width<=256:raise ValueError("invalid width")
    partitions,prep,audit=prepare(data,seed)
    x,y=partitions["train"];xv,yv=partitions["validation"];xt,yt=partitions["test"]
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    (out/"preprocessor.json").write_text(json.dumps(prep,indent=2,allow_nan=False))
    result={"version":"xng-training-v1","status":"exploratory research only; no model deployed",
            "environment":{"python":platform.python_version(),"numpy":np.__version__,"pandas":pd.__version__,"sklearn":sklearn.__version__,
                           "joblib":joblib.__version__},"data_audit":audit,"seed":seed,"models":{},"feature_names":list(FEATURES),
            "selection":"maximum validation recall at a validation benign false-positive budget of 1%; ties by validation AP, then candidate name; test never selects",
            "limits":["balanced secondary UNSW-NB15 laboratory subset; no capture timestamps or site IDs",
                      "coarse group hash split, not truly capture-disjoint; reused known benchmark source, exploratory",
                      "extended source-specific features including TTL/timing may proxy lab conditions; not aligned with CIC or runtime collector",
                      "no guaranteed deployment accuracy or commercial model use"]}
    for name in models:
        idx=list(range(len(FEATURES)));kind="sklearn";training_history=None
        if name=="rf5":
            idx=list(range(5));model=RandomForestClassifier(n_estimators=180,min_samples_leaf=2,max_depth=16,n_jobs=2,random_state=seed)
        elif name=="random_forest":model=RandomForestClassifier(n_estimators=180,min_samples_leaf=2,max_depth=16,n_jobs=2,random_state=seed)
        elif name=="extra_trees":model=ExtraTreesClassifier(n_estimators=180,min_samples_leaf=2,max_depth=18,n_jobs=2,random_state=seed)
        elif name=="hist_gradient_boosting":model=HistGradientBoostingClassifier(max_iter=180,max_leaf_nodes=31,l2_regularization=.3,learning_rate=.07,random_state=seed)
        elif name=="mlp":model=MLPClassifier(hidden_layer_sizes=(64,32),max_iter=180,early_stopping=True,random_state=seed)
        else:
            kind="fusionnet";model=FusionNet(len(VOLUME),len(BEHAVIOR),width=width,seed=seed,gated=name!="fusionnet_no_gate")
        begin=time.perf_counter()
        if kind=="fusionnet":
            training_history=model.fit(x,y,xv,yv,epochs=epochs,seed=seed)
            path=out/(name+".npz");model.save(path)
            # Verify safe numeric archive round trip before accepting artifact.
            loaded=FusionNet.load(path,n_volume=len(VOLUME),n_behavior=len(BEHAVIOR),width=width,gated=model.gated)
            if not np.array_equal(model.predict_proba(xv[:128]),loaded.predict_proba(xv[:128])):raise ValueError("tensor round-trip mismatch")
        else:
            model.fit(x[:,idx],y);path=out/(name+".joblib")
            joblib.dump(model,path,compress=3)
            # Loading here is restricted to freshly trained, locally written artifacts.
            loaded=joblib.load(path)
            if not np.allclose(model.predict_proba(xv[:128,idx]),loaded.predict_proba(xv[:128,idx]),rtol=0,atol=1e-12):raise ValueError("local model round-trip mismatch")
        elapsed=time.perf_counter()-begin
        sv=test_scores(loaded,kind,idx,xv);st=test_scores(loaded,kind,idx,xt)
        thresholds={}
        for cap in CAPS:
            cut=threshold_at_fpr(sv,yv,cap)
            thresholds[str(cap)]={"threshold":cut,"validation":measures(yv,sv,cut),"test":measures(yt,st,cut)}
        row={"kind":kind,"feature_indices":idx,"file":path.name,"sha256":sha256(path),
             "bytes":path.stat().st_size,"training_seconds_including_save_reload":elapsed,
             "thresholds":thresholds}
        if kind=="fusionnet":
            row.update(architecture={"n_volume":len(VOLUME),"n_behavior":len(BEHAVIOR),"width":width,"gated":model.gated,"parameters":model.parameters},training=training_history)
        result["models"][name]=row
        print(name, "validation recall",round(thresholds["0.01"]["validation"]["recall"],4),"test F1",round(thresholds["0.01"]["test"]["f1"],4),flush=True)
    result["selected_by_validation"]=sorted(result["models"],key=lambda k:(-result["models"][k]["thresholds"]["0.01"]["validation"]["recall"],
                              -result["models"][k]["thresholds"]["0.01"]["validation"]["average_precision"],k))[0]
    result["preprocessor_sha256"]=sha256(out/"preprocessor.json")
    (out/"metrics.json").write_text(json.dumps(result,indent=2,allow_nan=False))
    manifest={"note":"academic research artifacts; source-specific, not operational. Joblib is executable serialization: load only self-trained trusted files; hash is identity not authenticity",
              "selected":result["selected_by_validation"],"files":{p.name:{"sha256":sha256(p),"bytes":p.stat().st_size} for p in out.iterdir() if p.is_file()}}
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2))
    print("Selected solely by validation:",result["selected_by_validation"],flush=True)
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",type=Path,required=True);parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--models",nargs="+",choices=NAMES,default=NAMES);parser.add_argument("--epochs",type=int,default=70)
    parser.add_argument("--seed",type=int,default=42);parser.add_argument("--width",type=int,default=48)
    args=parser.parse_args();train_suite(args.data,args.out,args.models,args.epochs,args.seed,args.width)
if __name__=="__main__":main()
