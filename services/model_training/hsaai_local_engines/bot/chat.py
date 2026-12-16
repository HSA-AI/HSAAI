# -*- coding: utf-8 -*-
"""
محرك المحادثة العربية «نور»
============================
يحمّل النموذج المدرَّب، يصنّف نية المستخدم عبر الشبكة العصبية،
ثم يبني الرد النهائي:
- ردود ثابتة من قاعدة البيانات، أو
- ردود ديناميكية: الوقت، التاريخ، الحساب الذهني، وذاكرة الاسم.

الاستخدام البرمجي:
    from bot.chat import ArabicChatbot
    bot = ArabicChatbot()
    out = bot.get_response("كم الساعة", {})
    # out = {"reply": ..., "intent": ..., "confidence": ..., "memory": {...}}
"""

import json
import os
import random
import re
from datetime import datetime

import numpy as np

from bot.model import NeuralNetwork
from bot.preprocess import bag_of_words, tokenize

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_MODEL_DIR = os.path.join(BASE_DIR, "models")

# أسماء الأيام والشهور بالعربية (دون الاعتماد على locale النظام)
_WEEKDAYS = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]
_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
           "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]

# ردود الاحتياط عند انخفاض الثقة أو غياب كلمات معروفة
_FALLBACK = [
    "عذرًا، لم أفهم قصدك تمامًا. جرّب صياغة أخرى أو اكتب «مساعدة» لرؤية ما أجيده.",
    "هذا خارج معرفتي الحالية... أنا بارع في الوقت والتاريخ والحساب والنكات والأسئلة التقنية!",
    "لم أتدرّب على هذا السؤال بعد. هل نجرّب شيئًا آخر؟",
]

# تحويل الأرقام العربية-الهندية إلى لاتينية لحسابها
_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
# مرادفات العمليات الحسابية بالعربية
_MATH_WORDS = [
    ("زائد", "+"), ("جمع", "+"),
    ("ناقص", "-"), ("طرح", "-"),
    ("ضرب", "*"),
    ("قسمة", "/"),
    ("في", "*"), ("على", "/"),
]
_MATH_RE = re.compile(r"(-?\d+(?:\.\d+)?)\s*([+\-*/])\s*(-?\d+(?:\.\d+)?)")

# استخراج الاسم — قاعدة صريحة تُطبَّق قبل التصنيف لأنها قاطعة
_NAME_RE = re.compile(
    r"(?:اسمي|يدعوني|يسمونني)\s+"
    r"([\u0621-\u064A]{2,15}(?:\s+[\u0621-\u064A]{2,15}){0,1})"
)
_NOT_NAMES = {"ما", "هو", "هي", "هل", "هلا", "كيف", "لماذا", "متى",
              "أين", "اين", "بالضبط", "يا", "اليوم", "الآن", "وكم"}


class ArabicChatbot:
    """محرك المحادثة: تحميل النموذج + التصنيف + توليد الرد."""

    def __init__(self, model_dir=None):
        self.model_dir = model_dir or DEFAULT_MODEL_DIR
        meta_path = os.path.join(self.model_dir, "meta.json")
        if not os.path.exists(meta_path):
            raise FileNotFoundError(
                "لم يتم العثور على النموذج المدرَّب. شغّل أولًا: python train.py")
        with open(meta_path, encoding="utf-8") as f:
            self.meta = json.load(f)
        self.vocab_index = {w: i for i, w in enumerate(self.meta["vocab"])}
        self.tags = self.meta["tags"]
        self.responses = self.meta["responses"]
        self.threshold = float(self.meta.get("threshold", 0.5))
        self.net = NeuralNetwork(self.meta["sizes"], dropout=0.0)
        self.net.load(os.path.join(self.model_dir, "chatbot_model.npz"))

    # ------------------------------------------------------------------ #
    # الواجهة الرئيسية                                                    #
    # ------------------------------------------------------------------ #
    def get_response(self, text, memory=None):
        """يُعيد قاموسًا: reply / intent / confidence / memory."""
        memory = dict(memory or {})
        raw = (text or "").strip()

        # 1) التنبؤ بالنية عبر الشبكة العصبية
        tokens = tokenize(raw)
        bow = np.array([bag_of_words(tokens, self.vocab_index)], dtype=np.float64)
        if not bow.any():  # لا كلمة معروفة إطلاقًا
            return self._pack(random.choice(_FALLBACK), "غير_مفهوم", 0.0, memory)
        probs = self.net.predict(bow)[0]
        k = int(np.argmax(probs))
        conf = float(probs[k])
        tag = self.tags[k]

        # 2) قاعدة صريحة: إدخال اسم جديد (تسبق التصنيف لأنها قاطعة)
        name = self._extract_name(raw)
        if name:
            memory["name"] = name
            template = random.choice([
                "تشرفت بمعرفتك يا {n}! سأتذكر اسمك خلال هذه المحادثة.",
                "اسم جميل يا {n}! كيف يمكنني خدمتك اليوم؟",
                "أهلًا {n}، يسعدني أن أتحاور معك!",
            ])
            return self._pack(template.format(n=name), "اسم_إدخال", conf, memory)

        # 3) قاعدة صريحة: عملية حسابية ظاهرة في النص
        result = self._solve_math(raw)
        if result is not None:
            return self._pack(f"الناتج هو {result}.", "رياضيات", conf, memory)

        # 4) ثقة منخفضة → رد احتياطي (مع إظهار أقرب نية للشفافية)
        if conf < self.threshold:
            return self._pack(random.choice(_FALLBACK), tag, conf, memory)

        # 5) ردود ديناميكية حسب النية
        if tag == "اسم_إدخال":
            # توقعنا الإدخال لكن لم نعثر على صيغة صريحة
            return self._pack("وما اسمك تحديدًا؟ اكتب مثلًا: اسمي أحمد", tag, conf, memory)

        if tag == "اسم_استعلام":
            saved = memory.get("name")
            if saved:
                return self._pack(f"اسمك {saved}، أليس كذلك؟", tag, conf, memory)
            return self._pack("لم تخبرني باسمك بعد... ما اسمك؟", tag, conf, memory)

        if tag == "وقت":
            return self._pack(self._time_reply(), tag, conf, memory)

        if tag == "تاريخ":
            return self._pack(self._date_reply(), tag, conf, memory)

        if tag == "رياضيات":
            # وصلنا لهذه النية دون نمط حسابي واضح
            return self._pack("يمكنني الحساب بصيغة مثل: احسب 8 زائد 7", tag, conf, memory)

        # 6) رد ثابت من قاعدة البيانات
        options = self.responses.get(tag) or _FALLBACK
        return self._pack(random.choice(options), tag, conf, memory)

    # ------------------------------------------------------------------ #
    # الردود الديناميكية                                                  #
    # ------------------------------------------------------------------ #
    @staticmethod
    def _time_reply():
        now = datetime.now()
        h12 = now.hour % 12 or 12
        period = "صباحًا" if now.hour < 12 else "مساءً"
        return f"الساعة الآن {h12}:{now.minute:02d} {period} حسب توقيت جهازك."

    @staticmethod
    def _date_reply():
        now = datetime.now()
        return (f"اليوم هو {_WEEKDAYS[now.weekday()]}، "
                f"{now.day} {_MONTHS[now.month - 1]} {now.year}.")

    @staticmethod
    def _solve_math(text):
        """حل عملية حسابية بسيطة من النص (رقم عملية رقم)."""
        t = (text or "").translate(_AR_DIGITS)
        t = t.replace("×", "*").replace("x", "*").replace("X", "*").replace("÷", "/")
        for word, symbol in _MATH_WORDS:
            t = t.replace(word, f" {symbol} ")
        m = _MATH_RE.search(t)
        if not m:
            return None
        a, op, b = float(m.group(1)), m.group(2), float(m.group(3))
        if op == "+":
            r = a + b
        elif op == "-":
            r = a - b
        elif op == "*":
            r = a * b
        else:
            if b == 0:
                return "لا يمكن القسمة على صفر"
            r = a / b
        if abs(r - round(r)) < 1e-9:
            return int(round(r))
        return round(r, 4)

    @staticmethod
    def _extract_name(text):
        """استخراج الاسم من عبارات مثل: اسمي أحمد / يدعوني خالد."""
        m = _NAME_RE.search(text or "")
        if not m:
            return None
        words = [w for w in m.group(1).split() if w not in _NOT_NAMES]
        name = " ".join(words).strip()
        return name or None

    # ------------------------------------------------------------------ #
    @staticmethod
    def _pack(reply, intent, confidence, memory):
        return {
            "reply": reply,
            "intent": intent,
            "confidence": round(confidence, 3),
            "memory": memory,
        }


if __name__ == "__main__":
    # وضع الدردشة السريع عبر الطرفية (دون متصفح)
    print("=" * 52)
    print("نور — وضع الدردشة عبر الطرفية (اكتب «خروج» للإنهاء)")
    print("=" * 52)
    engine = ArabicChatbot()
    mem = {}
    while True:
        try:
            message = input("\nأنت: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not message or message in {"خروج", "exit", "quit"}:
            print("نور: مع السلامة!")
            break
        out = engine.get_response(message, mem)
        mem = out["memory"]
        print(f"نور: {out['reply']}")
        print(f"      [النية: {out['intent']} | الثقة: {out['confidence']:.0%}]")
