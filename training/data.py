"""Strict, source-specific numeric feature contracts and leakage-aware partitioning."""
import hashlib
from pathlib import Path
import numpy as np
import pandas as pd

VOLUME=("dur","spkts","dpkts","sbytes","dbytes","rate","smean","dmean","sload","dload")
BEHAVIOR=("sttl","dttl","sloss","dloss","sinpkt","dinpkt","sjit","djit","swin","dwin","tcprtt","synack","ackdat")
FEATURES=VOLUME+BEHAVIOR
GROUP=("dur","spkts","dpkts")
REQUIRED_SHA256="a7c1ea2b3f77d40bedc9c421bf95a369999d4e517a20a4dfa51c926fed509214"

def sha256(path):
    digest=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):digest.update(chunk)
    return digest.hexdigest()

def prepare(path,seed=42,verify=True):
    path=Path(path);digest=sha256(path)
    if verify and digest!=REQUIRED_SHA256:
        raise ValueError("input does not match pinned academic dataset; verify provenance")
    df=pd.read_csv(path,usecols=[*FEATURES,"label"])
    raw=len(df)
    x=df[list(FEATURES)].to_numpy(dtype=np.float64)
    valid=np.isfinite(x).all(axis=1)&(x>=0).all(axis=1)&df.label.isin([0,1]).to_numpy()
    df=df.loc[valid].copy()
    valid_rows=len(df)
    # Drop exact extended-feature groups with inconsistent labels; retain the
    # differences within coarse flow groups rather than allowing split leakage.
    bad=df.groupby(list(FEATURES),dropna=False).label.transform("nunique")>1
    conflict=int(bad.sum())
    df=df.loc[~bad].drop_duplicates(list(FEATURES)).reset_index(drop=True)
    coarse=df[list(GROUP)].to_numpy(dtype=np.float64)
    group_ids=np.asarray([hashlib.sha256(("xng-group-v2|"+str(seed)+"|"+"|".join(format(float(v),".17g") for v in obs)).encode()).hexdigest() for obs in coarse])
    bins=np.asarray([int(g[:16],16)%100 for g in group_ids])
    masks={"train":bins<60,"validation":(bins>=60)&(bins<80),"test":bins>=80}
    groups={k:set(group_ids[m].tolist()) for k,m in masks.items()}
    for k,m in masks.items():
        if set(df.loc[m,"label"])!={0,1}:raise ValueError("partition requires both classes")
    assert not (groups["train"]&groups["validation"] or groups["train"]&groups["test"] or groups["validation"]&groups["test"])
    x=np.log1p(df[list(FEATURES)].to_numpy(dtype=np.float64))
    y=df.label.to_numpy(dtype=np.int64)
    # All preprocessing is fitted solely on training rows.
    mu=x[masks["train"]].mean(axis=0)
    sigma=x[masks["train"]].std(axis=0)
    sigma=np.maximum(sigma,1e-6)
    x=np.clip((x-mu)/sigma,-10,10).astype(np.float32)
    prep={"schema":"xng.extended-flow-v1","feature_names":list(FEATURES),"volume_count":len(VOLUME),"behavior_count":len(BEHAVIOR),
          "transform":"log1p then standardize train-only then clip [-10,10]",
          "mean":mu.tolist(),"scale":sigma.tolist(),"clip":10.0}
    audit={"input_sha256":digest,"raw_rows":raw,"invalid_rows_removed":raw-valid_rows,"conflicting_rows_removed":conflict,
           "duplicate_rows_removed":valid_rows-conflict-len(df),"retained_rows":len(df),"group_features":list(GROUP),
           "group_split_seed":seed,"coarse_group_overlap":False,"split_method":"SHA256 exact coarse feature group; not capture/time/site disjoint",
           "partitions":{k:{"rows":int(m.sum()),"groups":len(groups[k]),"benign":int((y[m]==0).sum()),"positive":int((y[m]==1).sum())} for k,m in masks.items()}}
    return {k:(x[m],y[m]) for k,m in masks.items()},prep,audit

def transform_rows(values,preprocessor):
    if preprocessor.get("schema")!="xng.extended-flow-v1" or preprocessor.get("feature_names")!=list(FEATURES):
        raise ValueError("wrong feature schema")
    x=np.asarray(values,dtype=np.float64)
    if x.ndim!=2 or x.shape[1]!=len(FEATURES) or not np.isfinite(x).all() or (x<0).any():
        raise ValueError("expected finite nonnegative values in documented feature order")
    mu=np.asarray(preprocessor["mean"],dtype=float);scale=np.asarray(preprocessor["scale"],dtype=float)
    if mu.shape!=(len(FEATURES),) or scale.shape!=mu.shape or not np.isfinite(mu).all() or not np.isfinite(scale).all() or (scale<=0).any():
        raise ValueError("invalid preprocessing parameters")
    return np.clip((np.log1p(x)-mu)/scale,-10,10).astype(np.float32)
