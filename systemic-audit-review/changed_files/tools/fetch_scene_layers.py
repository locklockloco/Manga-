"""Explicit optional research download. Never called from application startup."""
import argparse
import hashlib
import os
from pathlib import Path
import tempfile
import urllib.request
URL='https://huggingface.co/chiqui7/yolo11-manga-seg/resolve/7f5f5c0464f2eeb57282f16da760eb8828a8716a/yolo11s-seg.onnx'
SHA='d87389af4350954143a216bcfe40fd2ad93312cb136534e6073c9c740d98b646'
SIZE=41227478


def fetch(destination):
    path=Path(destination);path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        if hashlib.sha256(path.read_bytes()).hexdigest()!=SHA:raise ValueError('Existing model has different bytes; use a new path')
        return path
    fd,tmp=tempfile.mkstemp(prefix='model-',suffix='.tmp',dir=path.parent)
    try:
        size=0;digest=hashlib.sha256()
        with os.fdopen(fd,'wb') as output,urllib.request.urlopen(URL,timeout=60) as response:
            while block:=response.read(1024*1024):
                size+=len(block)
                if size>SIZE:raise ValueError('Unexpected model size')
                digest.update(block);output.write(block)
            output.flush();os.fsync(output.fileno())
        if size!=SIZE or digest.hexdigest()!=SHA:raise ValueError('Pinned model integrity check failed')
        os.replace(tmp,path)
    finally:Path(tmp).unlink(missing_ok=True)
    return path


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('destination',type=Path);args=parser.parse_args()
    print('Optional research weights: 41.2 MB. Model card declares MIT; training-data and downstream licensing not established.',flush=True)
    print(fetch(args.destination))
