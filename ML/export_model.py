"""Validate and package an existing trained Keras artifact for Backend/models."""
import argparse, hashlib, json, shutil
from pathlib import Path
import tensorflow as tf

def main():
    p=argparse.ArgumentParser(); p.add_argument('model',type=Path); a=p.parse_args(); src=a.model.resolve()
    if not src.is_file(): raise SystemExit(f'Model not found: {src}')
    model=tf.keras.models.load_model(src,compile=False)
    if tuple(model.input_shape[1:]) != (224,224,3) or model.output_shape[-1] != 1: raise SystemExit('Expected (224,224,3) input and one sigmoid output.')
    dest=Path(__file__).resolve().parents[1]/'Backend'/'models'; dest.mkdir(parents=True,exist_ok=True); target=dest/'lumina_model.keras'; shutil.copy2(src,target)
    (dest/'class_names.json').write_text(json.dumps(['NORMAL','PNEUMONIA'],indent=2)); digest=hashlib.sha256(target.read_bytes()).hexdigest()
    (dest/'model_metadata.json').write_text(json.dumps({'architecture':'MobileNetV2','input_size':[224,224,3],'class_names':['NORMAL','PNEUMONIA'],'sha256':digest},indent=2)); print(f'Exported {target}\nSHA256: {digest}')
if __name__=='__main__': main()
