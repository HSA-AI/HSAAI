# -*- coding: utf-8 -*-
"""
سكربت تدريب نموذج المحادثة العربية «نور»
=========================================
منهجية تدريب احترافية لبيانات صغيرة:
1) تقييم موثوق بتقاطع 5-fold طبقي (Cross-Validation).
2) تدريب النموذج النهائي على 100% من البيانات (الممارسة القياسية
   بعد اختيار الإعدادات)، ثم حفظ الأوزان في models/.

الاستخدام:
    python train.py

ملاحظة: سجلات الطرفية بالإنجليزية لأن Termux لا يعرض النص
العربي بشكل صحيح داخل الطرفية (قيد في محاكي الطرفية نفسه)،
أما واجهة الويب فرائعة وعربية بالكامل.
"""

import json
import os
import random
from datetime import datetime

import numpy as np

from bot.preprocess import bag_of_words, build_vocab, featurize, load_dataset, tokenize
from bot.model import NeuralNetwork, Adam, cross_entropy, softmax

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data", "intents.json")
MODEL_DIR = os.path.join(BASE_DIR, "models")

# ---------------- الإعدادات (Hyperparameters) ----------------
EPOCHS = 300          # عدد دورات التدريب
BATCH_SIZE = 16       # حجم الدفعة
LEARNING_RATE = 1e-3  # معدل التعلم لمحسّن Adam
HIDDEN = (128, 64, 32)  # أحجام الطبقات المخفية
DROPOUT = 0.30        # نسبة التسريب لمنع فرط التخصيص
CV_FOLDS = 5          # عدد طيات التقاطع
SEED = 42             # بذرة عشوائية لضمان تكرار النتائج
CONF_THRESHOLD = 0.5  # حد الثقة؛ ما دونه يُرد ردًّا احتياطيًا


def build_dataset():
    """تحويل ملف النوايا إلى مصفوفات تدريب + القاموس + الأوسمة + الردود."""
    intents = load_dataset(DATA_FILE)
    docs, labels, tags, responses = [], [], [], {}
    for idx, intent in enumerate(intents):
        tags.append(intent["tag"])
        responses[intent["tag"]] = intent["responses"]
        for pattern in intent["patterns"]:
            docs.append(tokenize(pattern))
            labels.append(idx)
    vocab = build_vocab([f for doc in docs for f in featurize(doc)])
    vindex = {w: i for i, w in enumerate(vocab)}
    X = np.array([bag_of_words(doc, vindex) for doc in docs], dtype=np.float64)
    y = np.array(labels, dtype=np.int64)
    return X, y, vocab, tags, responses


def kfold_indices(y, folds, seed):
    """تقسيم طبقي إلى K طيات: كل طية تحافظ على نسب النوايا."""
    rng = random.Random(seed)
    per_class = []
    for c in np.unique(y):
        idx = list(np.where(y == c)[0])
        rng.shuffle(idx)
        per_class.append(idx)
    fold_ids = [[] for _ in range(folds)]
    for idx in per_class:
        for i, sample in enumerate(idx):
            fold_ids[i % folds].append(sample)
    return [np.array(f) for f in fold_ids]


def train_network(X, y, train_idx, sizes, seed, log_every=0, tag=""):
    """تدريب شبكة كاملة وإرجاع الأوزان النهائية."""
    np.random.seed(seed)
    net = NeuralNetwork(sizes, dropout=DROPOUT)
    optimizer = Adam(net, lr=LEARNING_RATE)
    rng = np.random.default_rng(seed)

    for epoch in range(1, EPOCHS + 1):
        order = rng.permutation(train_idx)
        losses = []
        for i in range(0, len(order), BATCH_SIZE):
            batch = order[i:i + BATCH_SIZE]
            probs = softmax(net.forward(X[batch], training=True))
            loss, grad = cross_entropy(probs, y[batch])
            net.backward(grad)
            optimizer.step()
            losses.append(loss)
        if log_every and (epoch == 1 or epoch % log_every == 0):
            acc = float((net.predict(X[train_idx]).argmax(1) == y[train_idx]).mean())
            print(f"  {tag} epoch {epoch:3d}/{EPOCHS} | loss {np.mean(losses):.4f} "
                  f"| acc {acc:6.1%}")
    return net


def main():
    print("=" * 62)
    print("  NOOR Arabic Chatbot | Deep Neural Network (pure NumPy)")
    print("=" * 62)

    # 1) تجهيز البيانات
    X, y, vocab, tags, responses = build_dataset()
    sizes = [len(vocab), *HIDDEN, len(tags)]
    n_params = (len(vocab) * HIDDEN[0] + HIDDEN[0]
                + HIDDEN[0] * HIDDEN[1] + HIDDEN[1]
                + HIDDEN[1] * HIDDEN[2] + HIDDEN[2]
                + HIDDEN[2] * len(tags) + len(tags))
    print(f"[data]   samples={len(y)}  vocab={len(vocab)}  classes={len(tags)}")
    print(f"[model]  layers={sizes}  params={n_params:,}  dropout={DROPOUT}")
    print(f"[train]  epochs={EPOCHS}  batch={BATCH_SIZE}  lr={LEARNING_RATE}  adam")

    # 2) تقييم موثوق بتقاطع 5-fold طبقي (اخياري: CV_FOLDS = 1 للتدريب السريع)
    cv_mean, cv_std = 0.0, 0.0
    if CV_FOLDS > 1:
        print("-" * 62)
        print(f"[cv]     {CV_FOLDS}-fold stratified cross-validation:")
        folds = kfold_indices(y, CV_FOLDS, SEED)
        accs = []
        for k, fold in enumerate(folds, 1):
            test_idx = fold
            train_idx = np.concatenate([f for i, f in enumerate(folds) if i != k - 1])
            net = train_network(X, y, train_idx, sizes, seed=SEED + k)
            acc = float((net.predict(X[test_idx]).argmax(1) == y[test_idx]).mean())
            accs.append(acc)
            print(f"  fold {k}/{CV_FOLDS}: acc = {acc:6.1%}  "
                  f"(train {len(train_idx)} / test {len(test_idx)})")
        cv_mean = float(np.mean(accs))
        cv_std = float(np.std(accs))
        print(f"  => CV accuracy = {cv_mean:.1%} +/- {cv_std:.1%}")

    # 3) التدريب النهائي على كامل البيانات (الممارسة القياسية للنشر)
    print("-" * 62)
    print("[final]  training the deployment model on 100% of data ...")
    all_idx = np.arange(len(y))
    net = train_network(X, y, all_idx, sizes, seed=SEED, log_every=100, tag="fit")
    train_acc = float((net.predict(X[all_idx]).argmax(1) == y[all_idx]).mean())
    print(f"[done]   train acc (full data) = {train_acc:.1%} | cv = {cv_mean:.1%}")

    # 4) حفظ النموذج + البيانات الوصفية
    os.makedirs(MODEL_DIR, exist_ok=True)
    net.save(os.path.join(MODEL_DIR, "chatbot_model.npz"))
    meta = {
        "bot_name": "نور",
        "sizes": sizes,
        "vocab": vocab,
        "tags": tags,
        "responses": responses,
        "threshold": CONF_THRESHOLD,
        "cv_accuracy": round(cv_mean, 4),
        "cv_std": round(cv_std, 4),
        "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "hyperparams": {
            "epochs": EPOCHS, "batch": BATCH_SIZE, "lr": LEARNING_RATE,
            "hidden": list(HIDDEN), "dropout": DROPOUT, "seed": SEED,
        },
    }
    with open(os.path.join(MODEL_DIR, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    print(f"[saved]  {MODEL_DIR}/chatbot_model.npz")
    print(f"[saved]  {MODEL_DIR}/meta.json")
    print("=" * 62)

    # 5) تحقق شامل بعد الحفظ عبر محرك المحادثة نفسه (End-to-End)
    from bot.chat import ArabicChatbot
    bot = ArabicChatbot()
    demos = ["السلام عليكم", "كم الساعة", "اسمي أحمد", "ما اسمي",
             "احسب 12 ضرب 4", "أنا حزين اليوم", "ما هو الذكاء الاصطناعي"]
    print("[demo] end-to-end check:")
    for msg in demos:
        out = bot.get_response(msg, {"name": "أحمد"} if msg == "ما اسمي" else {})
        print(f"  you  : {msg}")
        print(f"  noor : {out['reply']}")
        print(f"          [{out['intent']} | {out['confidence']:.0%}]")


if __name__ == "__main__":
    main()
