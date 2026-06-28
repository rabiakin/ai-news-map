from pathlib import Path


MODEL_DIR = Path("trained_sentiment_model")
_pipeline = None
_load_error = None


def is_sentiment_model_available():
    return MODEL_DIR.exists() and (MODEL_DIR / "config.json").exists()


def get_sentiment_model_status():
    if is_sentiment_model_available():
        return {
            "name": "BERTurk fine-tuned sentiment classifier",
            "type": "transformer",
            "available": True,
            "path": str(MODEL_DIR),
            "error": _load_error,
        }

    return {
        "name": "Rule-based sentiment fallback",
        "type": "fallback",
        "available": False,
        "path": "",
        "error": _load_error,
    }


def predict_with_sentiment_model(text):
    global _pipeline, _load_error

    if not is_sentiment_model_available():
        return None

    try:
        if _pipeline is None:
            from transformers import pipeline

            _pipeline = pipeline(
                "text-classification",
                model=str(MODEL_DIR),
                tokenizer=str(MODEL_DIR),
                truncation=True,
                max_length=256,
            )

        result = _pipeline(text or "", top_k=1)[0]
        return {
            "label": result["label"],
            "confidence": round(float(result["score"]), 4),
            "model": "BERTurk Sentiment",
        }
    except Exception as exc:
        _load_error = str(exc)
        return None
