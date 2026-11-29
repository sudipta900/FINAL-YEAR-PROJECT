"""Evaluate a trained model on the untouched test split and save real results."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix, classification_report, RocCurveDisplay
from download_dataset import CLASSES, ROOT, locate

def main():
    root=locate(ROOT)
    if root is None: raise SystemExit('Dataset not found; download and audit it first.')
    backend=Path(__file__).resolve().parents[1]/'Backend'/'models'; model_path=backend/'lumina_model.keras'
    if not model_path.exists(): raise SystemExit('Trained model is unavailable; no metrics were generated.')
    ds=tf.keras.utils.image_dataset_from_directory(root/'test',class_names=list(CLASSES),label_mode='binary',image_size=(224,224),batch_size=32,shuffle=False)
    ds=ds.map(lambda x,y:(tf.keras.applications.mobilenet_v2.preprocess_input(x),y))
    y=np.concatenate([y.numpy().reshape(-1).astype(int) for _,y in ds]); model=tf.keras.models.load_model(model_path,compile=False); probs=model.predict(ds,verbose=0).reshape(-1); pred=(probs>=.5).astype(int); cm=confusion_matrix(y,pred,labels=[0,1]); tn,fp,fn,tp=cm.ravel()
    metrics={'accuracy':float(accuracy_score(y,pred)),'precision':float(precision_score(y,pred,zero_division=0)),'recall':float(recall_score(y,pred,zero_division=0)),'f1':float(f1_score(y,pred,zero_division=0)),'roc_auc':float(roc_auc_score(y,probs)),'sensitivity':float(tp/(tp+fn)) if tp+fn else 0,'specificity':float(tn/(tn+fp)) if tn+fp else 0,'confusion_matrix':cm.tolist(),'class_names':list(CLASSES),'test_images':int(len(y))}
    out=Path(__file__).resolve().parent/'results'; out.mkdir(exist_ok=True); (backend/'metrics.json').write_text(json.dumps(metrics,indent=2)); (out/'classification_report.json').write_text(json.dumps(classification_report(y,pred,target_names=CLASSES,output_dict=True),indent=2))
    plt.figure(); RocCurveDisplay.from_predictions(y,probs); plt.savefig(out/'roc_curve.png',bbox_inches='tight'); plt.close()
    plt.figure(); plt.imshow(cm,cmap='Blues'); plt.xticks([0,1],CLASSES); plt.yticks([0,1],CLASSES); plt.xlabel('Predicted'); plt.ylabel('Actual'); plt.colorbar(); plt.savefig(out/'confusion_matrix.png',bbox_inches='tight'); plt.close()
    # Training curves and class distribution are generated from saved training artifacts when present.
    history_path=backend/'training_history.json'
    if history_path.exists():
        history=json.loads(history_path.read_text())
        for key, title, filename in [('accuracy','Accuracy','accuracy_curve.png'),('loss','Loss','loss_curve.png')]:
            plt.figure(); plt.plot(history.get(key,[]),label='training'); plt.plot(history.get('val_'+key,[]),label='validation'); plt.title(title); plt.legend(); plt.savefig(out/filename,bbox_inches='tight'); plt.close()
    plt.figure(); plt.bar(CLASSES,[len(list((root/'train'/c).glob('*'))) for c in CLASSES]); plt.title('Training class distribution'); plt.savefig(out/'class_distribution.png',bbox_inches='tight'); plt.close()
    print(json.dumps(metrics,indent=2))
if __name__=='__main__': main()
