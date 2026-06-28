import json
from pathlib import Path

import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split


DATASET_PATH = Path("data/news_training_dataset.csv")
MODEL_DIR = Path("trained_model")
METRICS_PATH = MODEL_DIR / "model_metrics.json"
BASE_MODEL = "dbmdz/bert-base-turkish-cased"


def check_dependencies():
    missing = []
    try:
        import torch  # noqa: F401
    except ImportError:
        missing.append("torch")
    try:
        import transformers  # noqa: F401
    except ImportError:
        missing.append("transformers")
    try:
        import datasets  # noqa: F401
    except ImportError:
        missing.append("datasets")

    if missing:
        packages = " ".join(missing + ["accelerate"])
        raise SystemExit(
            "BERTurk eğitimi için eksik paketler var: "
            + ", ".join(missing)
            + "\nKurulum komutu:\n"
            + f"pip install {packages}"
        )


def load_dataset():
    if not DATASET_PATH.exists():
        raise SystemExit(
            f"{DATASET_PATH} bulunamadı. Önce şu komutu çalıştır:\n"
            "python dataset_export.py"
        )

    df = pd.read_csv(DATASET_PATH)
    df = df.dropna(subset=["text", "category"])

    label_names = sorted(df["category"].unique().tolist())
    label_to_id = {label: index for index, label in enumerate(label_names)}
    id_to_label = {index: label for label, index in label_to_id.items()}
    df["label"] = df["category"].map(label_to_id)

    return df, label_names, label_to_id, id_to_label


def main():
    check_dependencies()

    from datasets import Dataset
    from transformers import (
        AutoModelForSequenceClassification,
        AutoTokenizer,
        DataCollatorWithPadding,
        Trainer,
        TrainingArguments,
    )

    df, label_names, label_to_id, id_to_label = load_dataset()

    if len(df) < 40:
        raise SystemExit("Model eğitimi için veri az. En az 40 haber örneği önerilir.")

    train_df, test_df = train_test_split(
        df,
        test_size=0.2,
        random_state=42,
        stratify=df["label"] if df["label"].value_counts().min() > 1 else None,
    )

    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL)

    def tokenize(batch):
        return tokenizer(batch["text"], truncation=True, max_length=256)

    train_dataset = Dataset.from_pandas(train_df[["text", "label"]], preserve_index=False).map(tokenize, batched=True)
    test_dataset = Dataset.from_pandas(test_df[["text", "label"]], preserve_index=False).map(tokenize, batched=True)

    model = AutoModelForSequenceClassification.from_pretrained(
        BASE_MODEL,
        num_labels=len(label_names),
        id2label={str(key): value for key, value in id_to_label.items()},
        label2id=label_to_id,
    )

    training_args = TrainingArguments(
        output_dir="training_output",
        learning_rate=2e-5,
        per_device_train_batch_size=4,
        per_device_eval_batch_size=4,
        num_train_epochs=2,
        weight_decay=0.01,
        eval_strategy="epoch",
        save_strategy="epoch",
        logging_steps=10,
        load_best_model_at_end=True,
        metric_for_best_model="accuracy",
        report_to="none",
    )

    def compute_metrics(eval_pred):
        logits, labels = eval_pred
        predictions = logits.argmax(axis=-1)
        return {"accuracy": accuracy_score(labels, predictions)}

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=test_dataset,
        processing_class=tokenizer,
        data_collator=DataCollatorWithPadding(tokenizer=tokenizer),
        compute_metrics=compute_metrics,
    )

    trainer.train()

    predictions = trainer.predict(test_dataset)
    y_pred = predictions.predictions.argmax(axis=-1)
    y_true = predictions.label_ids

    MODEL_DIR.mkdir(exist_ok=True)
    trainer.save_model(MODEL_DIR)
    tokenizer.save_pretrained(MODEL_DIR)

    metrics = {
        "base_model": BASE_MODEL,
        "dataset_path": str(DATASET_PATH),
        "total_examples": int(len(df)),
        "train_examples": int(len(train_df)),
        "test_examples": int(len(test_df)),
        "labels": label_names,
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "classification_report": classification_report(y_true, y_pred, target_names=label_names, output_dict=True),
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
    }

    METRICS_PATH.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Model kaydedildi: {MODEL_DIR}")
    print(f"Metrikler kaydedildi: {METRICS_PATH}")
    print(f"Doğruluk: %{metrics['accuracy'] * 100:.2f}")


if __name__ == "__main__":
    main()
