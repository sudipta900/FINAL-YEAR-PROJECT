"""Optionally fetch a model artifact at build time and verify SHA-256 before use."""
import hashlib
import os
from pathlib import Path
import tempfile
from urllib.request import Request, urlopen
from config import MODEL_PATH

def main():
    url=os.getenv('MODEL_ARTIFACT_URL','').strip(); expected=os.getenv('MODEL_SHA256','').strip().lower()
    if not url:
        print('MODEL_ARTIFACT_URL is unset; backend will start without a model.')
        return
    if not url.startswith('https://') or len(expected)!=64:
        raise SystemExit('Set an HTTPS MODEL_ARTIFACT_URL and its 64-character MODEL_SHA256 checksum.')
    MODEL_PATH.parent.mkdir(parents=True,exist_ok=True)
    digest=hashlib.sha256(); size=0
    with tempfile.NamedTemporaryFile(dir=MODEL_PATH.parent,delete=False,suffix='.part') as tmp:
        temp=Path(tmp.name)
        try:
            with urlopen(Request(url,headers={'User-Agent':'Lumina-XAI-model-fetch/1.0'}),timeout=60) as response:
                while True:
                    block=response.read(1024*1024)
                    if not block: break
                    size+=len(block)
                    if size > 1024*1024*1024: raise SystemExit('Model artifact exceeds the 1 GiB safety limit.')
                    digest.update(block); tmp.write(block)
            actual=digest.hexdigest()
            if actual != expected: raise SystemExit(f'Model SHA-256 verification failed (received {actual}).')
            temp.replace(MODEL_PATH)
            print(f'Model artifact verified and installed ({size} bytes, SHA-256 {actual}).')
        finally:
            if temp.exists(): temp.unlink()

if __name__=='__main__': main()
