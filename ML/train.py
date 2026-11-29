"""Train MobileNetV2 on an audited, split Kaggle chest X-ray dataset."""
import argparse, json, os, random
from pathlib import Path
import numpy as np
import tensorflow as tf
from sklearn.utils.class_weight import compute_class_weight
from download_dataset import CLASSES, ROOT, audit, locate

SEED = 42
tf.keras.utils.set_random_seed(SEED)
AUTOTUNE = tf.data.AUTOTUNE

def dataset(root, split, batch, subset=None, validation_split=None):
    ds = tf.keras.utils.image_dataset_from_directory(root / split, class_names=list(CLASSES), label_mode="binary", image_size=(224,224), batch_size=batch, shuffle=(subset == "training" or (subset is None and split == "train")), seed=SEED, subset=subset, validation_split=validation_split)
    def prep(images, labels): return tf.keras.applications.mobilenet_v2.preprocess_input(images), labels
    return ds.map(prep, num_parallel_calls=AUTOTUNE).prefetch(AUTOTUNE)

def main():
    p=argparse.ArgumentParser(); p.add_argument('--data-dir',type=Path,default=ROOT); p.add_argument('--epochs',type=int,default=10); p.add_argument('--fine-tune',action='store_true'); p.add_argument('--batch-size',type=int,default=16); a=p.parse_args()
    root=locate(a.data_dir) or a.data_dir; audit(root)
    val_count=sum(len(list((root/'val'/c).glob('*'))) for c in CLASSES)
    train_count=sum(len(list((root/'train'/c).glob('*'))) for c in CLASSES)
    split_from_train=val_count < max(100, int(train_count * .1))
    validation_split=.2 if split_from_train else None
    train=dataset(root,'train',a.batch_size,'training' if split_from_train else None,validation_split)
    val=dataset(root,'train' if split_from_train else 'val',a.batch_size,'validation' if split_from_train else None,validation_split)
    labels=np.concatenate([y.numpy().reshape(-1).astype(int) for _,y in train])
    weights=compute_class_weight(class_weight='balanced', classes=np.array([0,1]), y=labels); class_weights={i:float(v) for i,v in enumerate(weights)}
    inputs=tf.keras.Input((224,224,3)); x=tf.keras.layers.RandomRotation(.04,seed=SEED)(inputs); x=tf.keras.layers.RandomTranslation(.04,.04,seed=SEED)(x); x=tf.keras.layers.RandomZoom(.08,seed=SEED)(x)
    base=tf.keras.applications.MobileNetV2(input_shape=(224,224,3),include_top=False,weights='imagenet',name='mobilenetv2_base'); base.trainable=False
    features=base(x,training=False)
    head_input=tf.keras.Input(shape=base.output_shape[1:]); h=tf.keras.layers.GlobalAveragePooling2D()(head_input); h=tf.keras.layers.Dense(128,activation='relu')(h); h=tf.keras.layers.Dropout(.3,seed=SEED)(h); head_output=tf.keras.layers.Dense(1,activation='sigmoid')(h)
    classifier=tf.keras.Model(head_input,head_output,name='classifier_head'); outputs=classifier(features)
    model=tf.keras.Model(inputs,outputs); model.compile(optimizer=tf.keras.optimizers.Adam(1e-4),loss='binary_crossentropy',metrics=['accuracy',tf.keras.metrics.Precision(name='precision'),tf.keras.metrics.Recall(name='recall')])
    dest=Path(__file__).resolve().parents[1]/'Backend'/'models'; dest.mkdir(parents=True,exist_ok=True); best=dest/'lumina_model.keras'
    callbacks=[tf.keras.callbacks.EarlyStopping(patience=3,restore_best_weights=True,monitor='val_loss'),tf.keras.callbacks.ModelCheckpoint(best,save_best_only=True,monitor='val_loss'),tf.keras.callbacks.ReduceLROnPlateau(patience=2,factor=.3,monitor='val_loss')]
    hist=model.fit(train,validation_data=val,epochs=a.epochs,class_weight=class_weights,callbacks=callbacks)
    if a.fine_tune:
        base.trainable=True
        for layer in base.layers[:-30]: layer.trainable=False
        model.compile(optimizer=tf.keras.optimizers.Adam(1e-5),loss='binary_crossentropy',metrics=['accuracy'])
        model.fit(train,validation_data=val,epochs=5,class_weight=class_weights,callbacks=callbacks)
    (dest/'class_names.json').write_text(json.dumps(list(CLASSES),indent=2))
    (dest/'training_history.json').write_text(json.dumps(hist.history,indent=2))
    (dest/'model_metadata.json').write_text(json.dumps({'architecture':'MobileNetV2','input_size':[224,224,3],'class_names':list(CLASSES),'seed':SEED,'training_epochs':len(hist.history['loss']),'validation_source':'training split (20%)' if split_from_train else 'provided validation split','dataset': 'paultimothymooney/chest-xray-pneumonia'},indent=2))
    print(f'Best model saved to {best}. Run ML/evaluate.py to calculate held-out test metrics.')

if __name__=='__main__': main()
