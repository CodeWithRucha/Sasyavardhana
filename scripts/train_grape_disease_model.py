"""Train the grape leaf disease model used by /disease-grape.

Dataset: PlantVillage grape leaves (https://github.com/spMohanty/PlantVillage-Dataset, folder raw/color/Grape___*).
Output:  ml_models/grape_disease_model.h5

The website sends 224x224 RGB images scaled to 0-1 and expects 4 outputs in this order:
    0 Black Rot, 1 Leaf Blight, 2 Healthy, 3 ESCA

Usage:
    python scripts/train_grape_disease_model.py --data /path/to/PlantVillage-Dataset/raw/color
"""
import argparse
import json
from pathlib import Path

import numpy as np
import tensorflow as tf

# Order must match app/ml/disease_info.py -> class_names
CLASSES = [
    ("Black Rot", "Grape___Black_rot"),
    ("Leaf Blight", "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)"),
    ("Healthy", "Grape___healthy"),
    ("ESCA", "Grape___Esca_(Black_Measles)"),
]
IMG_SIZE = (224, 224)
BATCH = 32
SEED = 42


def load_datasets(data_dir):
    common = dict(
        directory=data_dir, labels="inferred", label_mode="int", class_names=[folder for _, folder in CLASSES],
        image_size=IMG_SIZE, batch_size=BATCH, validation_split=0.2, seed=SEED,
    )
    # Both subsets must use shuffle=True with the same seed, otherwise the split differs and leaks.
    train = tf.keras.utils.image_dataset_from_directory(subset="training", shuffle=True, **common)
    val = tf.keras.utils.image_dataset_from_directory(subset="validation", shuffle=True, **common)

    augment = tf.keras.Sequential([
        tf.keras.layers.RandomFlip("horizontal_and_vertical"),
        tf.keras.layers.RandomRotation(0.15),
        tf.keras.layers.RandomZoom(0.15),
        tf.keras.layers.RandomContrast(0.2),
        tf.keras.layers.RandomBrightness(0.2, value_range=(0, 1)),
    ])
    scale = lambda x, y: (x / 255.0, y)  # same scaling as app/ml/image_checks.preprocess_image
    train = train.map(scale).map(lambda x, y: (augment(x, training=True), y)).prefetch(tf.data.AUTOTUNE)
    val = val.map(scale).prefetch(tf.data.AUTOTUNE)
    return train, val


def build_model():
    inputs = tf.keras.Input(shape=IMG_SIZE + (3,))
    x = tf.keras.layers.Rescaling(2.0, offset=-1.0)(inputs)  # 0..1 -> -1..1 for MobileNetV2
    base = tf.keras.applications.MobileNetV2(include_top=False, weights="imagenet", input_shape=IMG_SIZE + (3,), pooling="avg")
    base.trainable = False
    x = base(x, training=False)
    x = tf.keras.layers.Dropout(0.3)(x)
    outputs = tf.keras.layers.Dense(len(CLASSES), activation="softmax")(x)
    return tf.keras.Model(inputs, outputs), base


def class_weights(data_dir):
    counts = np.array([len(list((Path(data_dir) / folder).glob("*"))) for _, folder in CLASSES], dtype=float)
    weights = counts.sum() / (len(counts) * counts)
    return {i: float(w) for i, w in enumerate(weights)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True, help="Folder containing the Grape___* class folders")
    parser.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "ml_models" / "grape_disease_model.h5"))
    parser.add_argument("--epochs", type=int, default=6)
    parser.add_argument("--fine-tune-epochs", type=int, default=3)
    args = parser.parse_args()

    train, val = load_datasets(args.data)
    model, base = build_model()
    cw = class_weights(args.data)
    print("class weights:", cw)

    model.compile(optimizer=tf.keras.optimizers.Adam(1e-3), loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    model.fit(train, validation_data=val, epochs=args.epochs, class_weight=cw)

    # Fine-tune the last layers of the base model
    base.trainable = True
    for layer in base.layers[:-30]:
        layer.trainable = False
    model.compile(optimizer=tf.keras.optimizers.Adam(1e-5), loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    model.fit(train, validation_data=val, epochs=args.fine_tune_epochs, class_weight=cw)

    # Evaluate
    y_true, y_pred = [], []
    for x, y in val:  # predict batch by batch so labels and predictions stay aligned
        y_true.append(y.numpy())
        y_pred.append(np.argmax(model.predict_on_batch(x), axis=1))
    y_true, y_pred = np.concatenate(y_true), np.concatenate(y_pred)
    acc = float((y_true == y_pred).mean())
    matrix = tf.math.confusion_matrix(y_true, y_pred, num_classes=len(CLASSES)).numpy().tolist()
    print(f"validation accuracy: {acc:.4f}")
    print("confusion matrix (rows = true, cols = predicted):", [name for name, _ in CLASSES])
    for name, row in zip([n for n, _ in CLASSES], matrix):
        print(f"  {name:<12} {row}")

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    model.save(args.out)
    Path(args.out).with_suffix(".json").write_text(json.dumps(
        {"classes": [n for n, _ in CLASSES], "input": "224x224 RGB scaled to 0-1", "val_accuracy": acc,
         "confusion_matrix": matrix, "dataset": "PlantVillage grape leaves"}, indent=2))
    print("saved:", args.out)


if __name__ == "__main__":
    main()
