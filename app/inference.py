import json
import pickle


class ModelArtifactsMissing(RuntimeError):
    pass


class EmailPredictor:
    def __init__(self, model_path, tokenizer_path, config_path):
        self.model_path = model_path
        self.tokenizer_path = tokenizer_path
        self.config_path = config_path
        self.model = None
        self.tokenizer = None
        self.config = None

    def load(self):
        from tensorflow.keras.models import load_model

        missing = [
            str(path)
            for path in [self.model_path, self.tokenizer_path, self.config_path]
            if not path.exists()
        ]
        if missing:
            raise ModelArtifactsMissing(
                "Artefak model belum lengkap: " + ", ".join(missing)
            )

        with self.config_path.open("r", encoding="utf-8") as file:
            self.config = json.load(file)

        with self.tokenizer_path.open("rb") as file:
            self.tokenizer = pickle.load(file)

        self.model = load_model(self.model_path)

    def predict(self, subject, body):
        from tensorflow.keras.preprocessing.sequence import pad_sequences

        if self.model is None or self.tokenizer is None or self.config is None:
            self.load()

        combined_text = f"{subject} {body}".strip()
        result = self.predict_texts([combined_text])[0]

        return result

    def predict_texts(self, texts):
        from tensorflow.keras.preprocessing.sequence import pad_sequences

        if self.model is None or self.tokenizer is None or self.config is None:
            self.load()

        threshold = float(self.config.get("threshold", 0.5))
        label_mapping = self.config.get(
            "label_mapping",
            {"0": "Legitimate", "1": "Spam/Phishing"},
        )

        sequence = self.tokenizer.texts_to_sequences(texts)
        padded = pad_sequences(
            sequence,
            maxlen=int(self.config.get("max_len", 500)),
            padding="post",
            truncating="post",
        )

        probabilities = self.model.predict(padded, verbose=0).ravel()
        results = []
        for probability_value in probabilities:
            probability = float(probability_value)
            label = 1 if probability >= threshold else 0
            predicted_name = label_mapping.get(str(label))

            if predicted_name in {"Kelas 0", "Kelas 1", None}:
                predicted_name = "Spam/Phishing" if label == 1 else "Legitimate"

            results.append(
                {
                    "label": label,
                    "predicted_name": predicted_name,
                    "probability": probability,
                    "threshold": threshold,
                }
            )

        return results
