# -*- coding: utf-8 -*-
"""
شبكة عصبية عميقة مكتوبة من الصفر باستخدام NumPy فقط
=====================================================
لماذا التنفيذ اليدوي بدلًا من PyTorch أو TensorFlow؟
لأن Termux (طرفية أندرويد) لا تتوفر فيه مكتبات التعلم العميق رسميًا،
بينما NumPy يعمل فيه بثبات تام — وكل ما تحتاجه شبكة صغيرة كهذه.

البنية:
    مدخل (Bag-of-Words)
      → طبقة كثيفة 128 + ReLU + Dropout
      → طبقة كثيفة 64  + ReLU + Dropout
      → طبقة كثيفة 32  + ReLU
      → طبقة إخراج بعدد النوايا (Softmax)
الخسارة: Cross-Entropy متعددة الفئات | المحسّن: Adam
"""

import numpy as np


class Dense:
    """طبقة كثيفة (Fully-Connected) مع تهيئة He المناسبة لـ ReLU."""

    def __init__(self, n_in, n_out, name):
        limit = np.sqrt(2.0 / n_in)
        self.W = np.random.randn(n_in, n_out) * limit
        self.b = np.zeros(n_out)
        self.name = name
        self._x = None
        self.dW = None
        self.db = None

    def forward(self, x, training=True):
        self._x = x
        return x @ self.W + self.b

    def backward(self, grad):
        self.dW = self._x.T @ grad
        self.db = grad.sum(axis=0)
        return grad @ self.W.T

    def params(self):
        """يُعيد قائمة: (اسم_الوسيط، القيمة، التدرج)."""
        return [(f"{self.name}_W", self.W, self.dW),
                (f"{self.name}_b", self.b, self.db)]


class ReLU:
    """وحدة التوصيل الخطي المُصحَّح."""

    def __init__(self):
        self._mask = None

    def forward(self, x, training=True):
        self._mask = x > 0
        return x * self._mask

    def backward(self, grad):
        return grad * self._mask


class Dropout:
    """تسريب عشوائي (Inverted Dropout) للحد من فرط التخصيص."""

    def __init__(self, rate):
        self.rate = rate
        self._mask = None

    def forward(self, x, training=True):
        if training and self.rate > 0:
            keep = 1.0 - self.rate
            self._mask = (np.random.rand(*x.shape) < keep) / keep
            return x * self._mask
        self._mask = None
        return x

    def backward(self, grad):
        if self._mask is None:
            return grad
        return grad * self._mask


def softmax(z):
    """تحويل مخرجات الشبكة إلى توزيع احتمالي (مع خدعة الاستقرار العددي)."""
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def cross_entropy(probs, y_true):
    """خسارة الإنتروبيا المتقاطعة + تدرجُّها بالنسبة للمخرجات."""
    n = len(y_true)
    eps = 1e-12
    clipped = np.clip(probs, eps, 1.0)
    loss = float(-np.log(clipped[np.arange(n), y_true]).mean())
    grad = probs.copy()
    grad[np.arange(n), y_true] -= 1.0
    grad /= n
    return loss, grad


class Adam:
    """محسّن Adam (تقدير العزوم التكيفي) مع تصحيح الانحياز."""

    def __init__(self, network, lr=1e-3, beta1=0.9, beta2=0.999, eps=1e-8):
        self.network = network
        self.lr = lr
        self.beta1 = beta1
        self.beta2 = beta2
        self.eps = eps
        self.t = 0
        self._m = {}
        self._v = {}

    def step(self):
        self.t += 1
        for name, param, grad in self.network.parameters():
            if name not in self._m:
                self._m[name] = np.zeros_like(param)
                self._v[name] = np.zeros_like(param)
            self._m[name] = self.beta1 * self._m[name] + (1 - self.beta1) * grad
            self._v[name] = self.beta2 * self._v[name] + (1 - self.beta2) * (grad * grad)
            m_hat = self._m[name] / (1 - self.beta1 ** self.t)
            v_hat = self._v[name] / (1 - self.beta2 ** self.t)
            # التحديث في الموضع نفسه (param مرجع مباشر لمصفوفة الطبقة)
            param -= self.lr * m_hat / (np.sqrt(v_hat) + self.eps)


class NeuralNetwork:
    """شبكة تغذية أمامية: طبقات كثيفة + ReLU + Dropout ثم إخراج خام (logits)."""

    def __init__(self, layer_sizes, dropout=0.3):
        # مثال: layer_sizes = [حجم_القاموس, 128, 64, 32, عدد_النوايا]
        self.layer_sizes = list(layer_sizes)
        self.layers = []
        for i in range(len(layer_sizes) - 2):
            self.layers.append(Dense(layer_sizes[i], layer_sizes[i + 1], f"fc{i + 1}"))
            self.layers.append(ReLU())
            self.layers.append(Dropout(dropout))
        # طبقة الإخراج بلا تفعيل؛ الـ Softmax تُطبَّق داخل الخسارة/التنبؤ
        self.layers.append(Dense(layer_sizes[-2], layer_sizes[-1], "out"))

    def forward(self, x, training=True):
        for layer in self.layers:
            x = layer.forward(x, training)
        return x

    def backward(self, grad):
        for layer in reversed(self.layers):
            grad = layer.backward(grad)
        return grad

    def parameters(self):
        for layer in self.layers:
            if isinstance(layer, Dense):
                yield from layer.params()

    def predict(self, x):
        """احتمالات النوايا (وضع الاستدلال: بدون Dropout)."""
        return softmax(self.forward(x, training=False))

    def save(self, path):
        arrays = {name: param for name, param, _ in self.parameters()}
        np.savez(path, **arrays)

    def load(self, path):
        data = np.load(path)
        for layer in self.layers:
            if isinstance(layer, Dense):
                layer.W = data[f"{layer.name}_W"]
                layer.b = data[f"{layer.name}_b"]
