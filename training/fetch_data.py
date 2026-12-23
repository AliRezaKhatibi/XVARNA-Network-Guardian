"""Acquire or verify exact research CSVs; never silently accept changed data."""
import argparse
import hashlib
import shutil
import tempfile
import urllib.request
from pathlib import Path
from training.data import sha256, REQUIRED_SHA256
from research.extract_cic_sample import extract, EXPECTED

UNSW="UNSW_NB15_balanced_30k.csv"
CIC="cic_friday_morning_sample.csv"
UNSW_URL="https://raw.githubusercontent.com/NYU-AI-IN-CYBER-SECURITY/Random-Forest-Assignment/b961c8e40d9920c17a3a89dbcaaa275ce9176a59/UNSW_NB15_balanced_30k.csv"
CIC_URL="https://raw.githubusercontent.com/zignago/RL4IPS/40a8d0b0d4661ed4e3f3271d40265e825aa9ecbd/CICIDS2017/Friday-WorkingHours-Morning.pcap_ISCX.csv"
CIC_BLOB="fe09ab649e044d79685b26f8648809b3f59baac4"
EXPECTED_FILES={UNSW:REQUIRED_SHA256,CIC:EXPECTED}

def download(url,dest,max_bytes):
    with urllib.request.urlopen(url,timeout=60) as response,dest.open("xb") as out:
        size=0
        for chunk in iter(lambda:response.read(1024*1024),b""):
            size+=len(chunk)
            if size>max_bytes:raise ValueError("download exceeded expected size bound")
            out.write(chunk)

def git_blob_sha1(path):
    h=hashlib.sha1(f"blob {path.stat().st_size}\0".encode())
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()

def verify(path):
    if not path.is_file() or sha256(path)!=EXPECTED_FILES[path.name]:
        raise ValueError(f"{path}: missing or checksum mismatch; use the documented exact file")
    return str(path)

def ensure(data_dir=Path("data"),dataset="all",offline=False,source_dir=None):
    if dataset not in ("all","unsw","cic"):raise ValueError("invalid dataset")
    data_dir=Path(data_dir);data_dir.mkdir(parents=True,exist_ok=True)
    names=[UNSW,CIC] if dataset=="all" else [UNSW if dataset=="unsw" else CIC]
    for name in names:
        dest=data_dir/name
        if dest.exists() or (offline and source_dir is None):
            print("Verified",verify(dest));continue
        with tempfile.TemporaryDirectory(dir=data_dir) as work:
            temp=Path(work)/name
            if source_dir is not None:
                shutil.copyfile(verify(Path(source_dir)/name),temp)
            elif name==UNSW:download(UNSW_URL,temp,8*1024*1024)
            else:
                full=Path(work)/"source.csv";download(CIC_URL,full,128*1024*1024)
                if git_blob_sha1(full)!=CIC_BLOB:raise ValueError("CIC source blob mismatch")
                extract(full,temp)
            verify(temp)
            # Atomic publication without overwriting an existing file.
            import os
            os.link(temp,dest)
            print("Verified",verify(dest))
    return {name:data_dir/name for name in names}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",choices=["all","unsw","cic"],default="all")
    p.add_argument("--data-dir",type=Path,default=Path("data"));p.add_argument("--offline",action="store_true")
    p.add_argument("--source-dir",type=Path);a=p.parse_args()
    ensure(a.data_dir,a.dataset,a.offline,a.source_dir)
if __name__=="__main__":main()
