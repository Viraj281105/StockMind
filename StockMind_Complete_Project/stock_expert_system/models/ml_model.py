"""
ML Confidence Model for Stock Market Expert System
Uses a Random Forest classifier trained on synthetic data to produce
probabilistic confidence scores that complement the rule-based engine.

This is the "bonus tier" feature that elevates the project.
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

FEATURE_COLS = ["rsi", "macd_cross", "trend", "volatility", "volume_spike", "price_vs_sma", "bb_position"]
LABEL_MAP = {"BUY": 0, "HOLD": 1, "SELL": 2}
REVERSE_LABEL_MAP = {v: k for k, v in LABEL_MAP.items()}


class MLConfidenceModel:
    """
    Random Forest classifier that outputs:
    - Predicted label (BUY/SELL/HOLD)
    - Probability distribution across all three classes
    - Feature importances for explainability
    """

    def __init__(self):
        self.model = RandomForestClassifier(
            n_estimators=200,
            max_depth=8,
            min_samples_leaf=5,
            random_state=42,
            n_jobs=-1,
        )
        self.is_trained = False
        self.feature_importances_: dict = {}
        self.train_accuracy: float = 0.0
        self.test_accuracy: float = 0.0

    def train(self, df: pd.DataFrame) -> dict:
        """Train on a labeled dataset. Returns training metrics."""
        X = df[FEATURE_COLS].values
        y = df["label"].map(LABEL_MAP).values

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )

        self.model.fit(X_train, y_train)
        self.is_trained = True

        self.train_accuracy = self.model.score(X_train, y_train)
        self.test_accuracy = self.model.score(X_test, y_test)

        self.feature_importances_ = dict(
            zip(FEATURE_COLS, self.model.feature_importances_.tolist())
        )

        y_pred = self.model.predict(X_test)
        report = classification_report(y_test, y_pred,
                                       target_names=["BUY", "HOLD", "SELL"],
                                       output_dict=True)

        return {
            "train_accuracy": round(self.train_accuracy, 4),
            "test_accuracy": round(self.test_accuracy, 4),
            "classification_report": report,
            "feature_importances": self.feature_importances_,
        }

    def predict(self, indicators: dict) -> dict:
        """
        Given a dict of indicators, return:
        - ml_decision: predicted class
        - probabilities: {BUY: x, HOLD: y, SELL: z}
        - confidence: probability of the predicted class
        """
        if not self.is_trained:
            # Return uniform distribution if model not ready
            return {
                "ml_decision": "HOLD",
                "probabilities": {"BUY": 0.33, "HOLD": 0.34, "SELL": 0.33},
                "confidence": 0.34,
            }

        features = np.array([[
            indicators.get("rsi", 50),
            indicators.get("macd_cross", 0),
            indicators.get("trend", 0),
            indicators.get("volatility", 0.02),
            indicators.get("volume_spike", 0),
            indicators.get("price_vs_sma", 0),
            indicators.get("bb_position", 0.5),
        ]])

        proba = self.model.predict_proba(features)[0]
        # proba order follows model.classes_
        classes = self.model.classes_
        prob_dict = {REVERSE_LABEL_MAP[c]: round(float(p), 4) for c, p in zip(classes, proba)}

        ml_decision = max(prob_dict, key=prob_dict.get)
        confidence = prob_dict[ml_decision]

        return {
            "ml_decision": ml_decision,
            "probabilities": prob_dict,
            "confidence": confidence,
        }

    def get_feature_importances(self) -> dict:
        return self.feature_importances_


def fuse_confidence(rule_result, ml_result: dict, rule_weight: float = 0.55) -> dict:
    """
    Combine rule-based and ML confidence scores.
    Rule engine gets higher weight since it is the 'expert' component.

    Returns a fused probability dict and final decision.
    """
    ml_weight = 1.0 - rule_weight

    # Build rule-based probability distribution
    rule_decision = rule_result.decision
    rule_conf = rule_result.rule_confidence
    rule_probs = {"BUY": 0.0, "HOLD": 0.0, "SELL": 0.0}
    rule_probs[rule_decision] = rule_conf
    remaining = (1.0 - rule_conf) / 2.0
    for k in rule_probs:
        if k != rule_decision:
            rule_probs[k] = remaining

    # ML probabilities
    ml_probs = ml_result["probabilities"]

    # Weighted fusion
    fused = {}
    for label in ["BUY", "HOLD", "SELL"]:
        fused[label] = round(
            rule_weight * rule_probs.get(label, 0.0) +
            ml_weight * ml_probs.get(label, 0.0),
            4
        )

    final_decision = max(fused, key=fused.get)
    final_confidence = fused[final_decision]

    return {
        "final_decision": final_decision,
        "final_confidence": round(final_confidence * 100, 1),
        "fused_probabilities": fused,
        "rule_contribution": round(rule_weight * 100),
        "ml_contribution": round(ml_weight * 100),
    }
