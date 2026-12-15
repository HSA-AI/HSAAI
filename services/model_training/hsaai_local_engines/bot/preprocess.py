# -*- coding: utf-8 -*-
"""
وحدة المعالجة المسبقة للنصوص العربية
====================================
تتضمن:
- تطبيع النص العربي: إزالة التشكيل والتطويل، توحيد الهمزات والألف،
  التاء المربوطة، والألف المقصورة (حتى تتطابق الصيغ المختلفة للكلمة الواحدة).
- التقطيع إلى كلمات (Tokenization).
- بناء القاموس ومتجهات Bag-of-Words الثنائية.
"""

import json
import re

# حركات التشكيل وعلاماته في اليونيكود
_DIACRITICS = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]")
# علامة التطويل ــــ
_TATWEEL = re.compile(r"\u0640")
# نُبقي فقط: الحروف العربية الأساسية والأرقام العربية واللاتينية
_CLEAN = re.compile(r"[^\u0621-\u064A\u0660-\u0669a-z0-9\s]")


def normalize_text(text: str) -> str:
    """تطبيع النص العربي لتوحيد الصيغ المختلفة للكلمة الواحدة.

    أمثلة: «أحمد» و«احمد» → احمد ، «مدرسة» و«مدرسه» → مدرسه
    """
    t = (text or "").strip().lower()
    t = _DIACRITICS.sub("", t)          # إزالة التشكيل
    t = _TATWEEL.sub("", t)             # إزالة التطويل
    t = t.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ٱ", "ا")
    t = t.replace("ة", "ه").replace("ى", "ي").replace("ؤ", "و").replace("ئ", "ي")
    t = t.replace("ء", "")              # الهمزة المنفصلة لا تغير المعنى هنا
    t = _CLEAN.sub(" ", t)              # حذف علامات الترقيم والرموز
    t = re.sub(r"\s+", " ", t).strip()
    return t


def tokenize(text: str) -> list:
    """تقسيم النص المُطبَّع إلى قائمة كلمات."""
    return normalize_text(text).split()


# أحجام المقاطع الحرفية: تلتقط الجذور العربية المشتركة بين
# الصيغ المختلفة («حزين» و«بالحزن» و«حزن» تتشارك مقاطع حرفية)
_CHAR_NGRAMS = (2, 3, 4)


def featurize(tokens: list) -> list:
    """سمات هجينة: الكلمات كاملة + مقاطع حرفية (Character N-grams).

    هذا ضروري للعربية تحديدًا: كلمة واحدة تتخذ صيغًا كثيرة بسبب
    السوابق واللواحق والاشتقاق، والمقاطع الحرفية تجسر الفجوة بينها
    حتى مع كلمات لم ترد في بيانات التدريب (Out-of-Vocabulary).
    """
    feats = list(tokens)
    for tok in tokens:
        for n in _CHAR_NGRAMS:
            if len(tok) > n:  # المقطع يساوي الكلمة نفسها بلا فائدة
                for i in range(len(tok) - n + 1):
                    feats.append(f"c{n}:{tok[i:i + n]}")
    return feats


def load_dataset(path: str) -> list:
    """تحميل بيانات النوايا (أنماط + ردود) من ملف JSON."""
    with open(path, encoding="utf-8") as f:
        return json.load(f)["intents"]


def build_vocab(all_tokens: list) -> list:
    """بناء قاموس المفردات مرتبًا أبجديًا (سلوك حتمي قابل لإعادة الإنتاج)."""
    return sorted(set(all_tokens))


def bag_of_words(tokens: list, vocab_index: dict) -> list:
    """تحويل الكلمات إلى متجه ثنائي (كلمات + مقاطع حرفية من القاموس)."""
    vec = [0] * len(vocab_index)
    for feature in featurize(tokens):
        idx = vocab_index.get(feature)
        if idx is not None:
            vec[idx] = 1
    return vec
