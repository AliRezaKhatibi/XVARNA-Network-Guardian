"""Fictional, deterministic software sanity check; not a security benchmark."""
import random
from .core import train,evaluate

def demo():
    rng=random.Random(42)
    def row(minute, label):
        n=rng.randint(35,65)
        if label=="anomaly":
            # Fictional unusual burst, deliberately separable.
            n *= 50
        return {"schema":1,"site":"demo","minute":minute,
                "flows":n,"orig_bytes":n*rng.randint(500,900),
                "resp_bytes":n*rng.randint(900,1600),"label":label}
    fit=[row(i,"benign") for i in range(120)]
    test=[row(i,"anomaly" if i%7==0 else "benign") for i in range(200,280)]
    model=train(fit)
    return {"data":"fictional aggregate windows; not measured security accuracy",
            "seed":42,"training_windows":len(fit),"test":evaluate(model,test)}
