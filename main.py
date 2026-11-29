"""PDD Uzbekistan trainer: 4 modes, RU/UZ switch. Run: python main.py

Дизайн: светлая (белая) тема. При правильном ответе выбранная кнопка
загорается зелёным; при неправильном — выбранная красным, а правильный
ответ подсвечивается зелёным.
"""
import json
import random
import sys
from pathlib import Path

from PySide6.QtCore import QEasingCurve, QParallelAnimationGroup, QPropertyAnimation, Qt, QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QApplication, QGraphicsOpacityEffect, QGridLayout, QHBoxLayout, QLabel,
    QMainWindow, QMessageBox, QPushButton, QSizePolicy, QStackedWidget,
    QVBoxLayout, QWidget,
)

TEST_COUNT = 20
EXAM_COUNT = 33
EXAM_MINUTES = 30
EXAM_MAX_ERRORS = 2
MISTAKE_REPEAT = 3

APP_DIR = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent
STATE_FILE = Path.home() / ".pdd_trainer" / "state.json"

# ---- Палитра (светлая тема) ----
BG        = "#FFFFFF"   # фон окна
CARD      = "#F7F9FB"   # мягкие светло-серые панели
INK       = "#1F2A37"   # основной текст
MUTED     = "#6B7A8C"   # вторичный текст
LINE      = "#DDE3EA"   # границы
GREEN     = "#2FAE66"   # правильный ответ
GREEN_D   = "#279657"
RED       = "#E2574C"   # неправильный ответ
RED_D     = "#CB4A40"
ACCENT    = "#3B82F6"   # синяя кнопка «Далее»
ACCENT_D  = "#2E6CD6"


def load_questions():
    with open(APP_DIR / "questions.json", encoding="utf-8") as f:
        return json.load(f)["questions"]


class Store:
    def __init__(self):
        self.d = {}
        try:
            self.d = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass

    def save(self):
        STATE_FILE.parent.mkdir(exist_ok=True)
        STATE_FILE.write_text(json.dumps(self.d), encoding="utf-8")


def ans_style(bg, fg, border, hover=None):
    h = hover or bg
    return (
        "QPushButton{background:%s;color:%s;border:2px solid %s;border-radius:16px;"
        "padding:12px 16px;font-size:15px;min-height:26px;text-align:left;}"
        "QPushButton:hover{background:%s;border-color:%s;}"
        % (bg, fg, border, h, ACCENT)
    )


BASE_ANS = ans_style("#FFFFFF", INK, LINE, "#EEF3F8")

APP_QSS = """
QMainWindow, QWidget#page { background: %(bg)s; }
QWidget#card { background: %(card)s; border-radius: 20px; }
QLabel { color: %(ink)s; background: transparent; }
QLabel#title { font-size: 30px; font-weight: 700; color: %(ink)s; }
QLabel#subtitle { font-size: 15px; color: %(muted)s; }
QLabel#info { font-size: 14px; font-weight: 600; color: %(muted)s; }
QLabel#timer { font-size: 14px; font-weight: 700; color: %(accent)s; }
QLabel#lang { font-size: 13px; font-weight: 600; color: %(accent)s; padding: 4px 10px; }
QLabel#question { background: #FFFFFF; border: 1px solid %(line)s; border-radius: 18px;
    padding: 14px 18px; font-size: 18px; font-weight: 600; color: %(ink)s; }
QLabel#panel { background: #FFFFFF; border: 1px solid %(line)s; border-radius: 16px;
    padding: 12px 16px; font-size: 14px; color: %(muted)s; }
QPushButton#menu { background: #FFFFFF; color: %(ink)s; border: 1px solid %(line)s;
    border-radius: 18px; font-size: 17px; font-weight: 600;
    min-width: 240px; min-height: 64px; text-align: center; }
QPushButton#menu:hover { background: #F0F6FF; border-color: %(accent)s; color: %(accent)s; }
QPushButton#next { background: %(accent)s; color: white; border: none; border-radius: 16px;
    font-size: 15px; font-weight: 600; min-height: 42px; padding: 0 22px; }
QPushButton#next:hover { background: %(accent_d)s; }
QPushButton#next:disabled { background: #E4E9EF; color: #9AA6B2; }
QPushButton#small { background: #FFFFFF; border: 1px solid %(line)s; border-radius: 12px;
    padding: 6px 14px; color: %(muted)s; font-weight: 600; }
QPushButton#small:hover { background: #F0F6FF; border-color: %(accent)s; color: %(accent)s; }
QMessageBox { background: #FFFFFF; }
QMessageBox QLabel { color: %(ink)s; }
QPushButton { background: #FFFFFF; color: %(ink)s; border: 1px solid %(line)s;
    border-radius: 10px; padding: 6px 18px; }
QPushButton:hover { background: #F0F6FF; }
""" % dict(bg=BG, card=CARD, ink=INK, muted=MUTED, line=LINE, accent=ACCENT, accent_d=ACCENT_D)

T = {
    "ru": {
        "title": "Тесты ПДД Узбекистана",
        "modes": ["Тест", "Экзамен", "Работа над ошибками", "Марафон"],
        "hint": "Объяснение появится после ответа",
        "lang": "Язык", "back": "← В меню", "next": "Далее →", "finish": "Завершить",
        "q": "Вопрос", "errors": "Ошибок",
        "pick": "Выберите набор вопросов", "all": "Все вопросы", "ticket": "Билет",
        "no_mist": "Ошибок пока нет. Отличная работа!",
        "empty": "В базе нет вопросов. Проверьте questions.json",
        "res": "Результат", "right": "Правильно", "wrong": "Неправильно",
        "passed": "ЭКЗАМЕН СДАН", "failed": "ЭКЗАМЕН НЕ СДАН", "timeup": "Время вышло!",
        "stats": "Ошибок в работе над ошибками: {m} | Марафон: {p}/{t}",
    },
    "uz": {
        "title": "O'zbekiston YHQ testlari",
        "modes": ["Test", "Imtihon", "Xatolar ustida ishlash", "Marafon"],
        "hint": "Tushuntirish javobdan keyin chiqadi",
        "lang": "Til", "back": "← Menyuga", "next": "Keyingi →", "finish": "Yakunlash",
        "q": "Savol", "errors": "Xatolar",
        "pick": "Savollar to'plamini tanlang", "all": "Barcha savollar", "ticket": "Bilet",
        "no_mist": "Hozircha xato yo'q. Ajoyib!",
        "empty": "Bazada savollar yo'q. questions.json ni tekshiring",
        "res": "Natija", "right": "To'g'ri", "wrong": "Xato",
        "passed": "IMTIHON TOPSHIRILDI", "failed": "IMTIHON TOPSHIRILMADI",
        "timeup": "Vaqt tugadi!",
        "stats": "Xatolar ro'yxatida: {m} | Marafon: {p}/{t}",
    },
}


class Quiz(QWidget):
    def __init__(self, app_ref):
        super().__init__()
        self.setObjectName("page")
        self.app = app_ref
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 18, 24, 18)
        lay.setSpacing(12)

        top = QHBoxLayout()
        self.back = QPushButton("←")
        self.back.setObjectName("small")
        self.back.clicked.connect(self.leave)
        self.info = QLabel("")
        self.info.setObjectName("info")
        self.timer_lbl = QLabel("")
        self.timer_lbl.setObjectName("timer")
        self.lang = QLabel("RU")
        self.lang.setObjectName("lang")
        self.lang.setCursor(Qt.PointingHandCursor)
        self.lang.setMinimumWidth(48)
        self.lang.setAlignment(Qt.AlignCenter)
        self.lang.mousePressEvent = lambda e: self.app.toggle_lang()
        top.addWidget(self.back)
        top.addStretch()
        top.addWidget(self.timer_lbl)
        top.addSpacing(10)
        top.addWidget(self.info)
        top.addSpacing(10)
        top.addWidget(self.lang)
        lay.addLayout(top)

        wrap = QWidget()
        wrap.setObjectName("card")
        wv = QVBoxLayout(wrap)
        wv.setContentsMargins(18, 18, 18, 18)
        wv.setSpacing(12)

        self.qtext = QLabel("")
        self.qtext.setObjectName("question")
        self.qtext.setWordWrap(True)
        wv.addWidget(self.qtext)

        self.img = QLabel()
        self.img.setAlignment(Qt.AlignCenter)
        self.img.setMinimumHeight(0)
        wv.addWidget(self.img)

        self.opts = []
        for k in range(6):
            b = QPushButton("")
            b.setStyleSheet(BASE_ANS)
            b.setCursor(Qt.PointingHandCursor)
            b.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)
            b.clicked.connect(lambda _, k=k: self.choose(k))
            b.setVisible(False)
            self.opts.append(b)
            wv.addWidget(b)
        lay.addWidget(wrap, 1)

        bottom = QHBoxLayout()
        self.expl = QLabel("")
        self.expl.setObjectName("panel")
        self.expl.setWordWrap(True)
        self.fx = QGraphicsOpacityEffect(self.expl)
        self.expl.setGraphicsEffect(self.fx)
        self.expl.hide()
        bottom.addWidget(self.expl, 1)
        self.nxt = QPushButton("→")
        self.nxt.setObjectName("next")
        self.nxt.clicked.connect(self.next)
        bottom.addWidget(self.nxt)
        lay.addLayout(bottom)

        self.anim = QParallelAnimationGroup(self)
        self.a_w = QPropertyAnimation(self.expl, b"maximumWidth", self)
        self.a_w.setDuration(260)
        self.a_w.setEasingCurve(QEasingCurve.OutCubic)
        self.a_o = QPropertyAnimation(self.fx, b"opacity", self)
        self.a_o.setDuration(260)
        self.a_o.setEasingCurve(QEasingCurve.OutCubic)
        self.anim.addAnimation(self.a_w)
        self.anim.addAnimation(self.a_o)

        self.tick = QTimer(self)
        self.tick.timeout.connect(self.on_tick)

    def start(self, mode, qs, pos=0):
        self.mode = mode
        self.qs = qs
        self.i = pos
        self.errors = 0
        self.correct = 0
        self.answered = False
        self.stopped = False
        self.prev_pos = None
        if mode == "exam":
            self.left = EXAM_MINUTES * 60
            self.timer_lbl.setText("%d:%02d" % divmod(self.left, 60))
            self.timer_lbl.setVisible(True)
            self.tick.start(1000)
        else:
            self.timer_lbl.setVisible(False)
            self.tick.stop()
        self.new_perm()
        self.render()

    def new_perm(self):
        q = self.qs[self.i]
        n = len(q["options"][self.app.lang]) if self.app.lang in q["options"] \
            else len(q["options"]["uz"])
        self.perm = list(range(n))
        random.shuffle(self.perm)
        if self.prev_pos is not None and len(self.perm) > 1:
            self.perm.insert(0, self.perm.pop(self.prev_pos))

    def on_tick(self):
        self.left -= 1
        self.timer_lbl.setText("%d:%02d" % divmod(max(self.left, 0), 60))
        if self.left <= 0:
            self.finish(timeup=True)

    def leave(self):
        self.tick.stop()
        self.app.store.save()
        self.app.show_menu()

    def retext(self):
        t = T[self.app.lang]
        self.back.setText(t["back"])
        self.nxt.setText(t["next"] if self.i < len(self.qs) - 1 and not self.stopped else t["finish"])
        self.info.setText("%s %d/%d  ·  %s: %d" % (t["q"], self.i + 1, len(self.qs), t["errors"], self.errors))

    def render(self):
        lang = self.app.lang
        q = self.qs[self.i]
        self.retext()
        texts = q["q"].get(lang) or q["q"]["uz"]
        self.qtext.setText(texts)

        img_name = q.get("image")
        path = APP_DIR / "images" / img_name if img_name else None
        if path and path.exists():
            pm = QPixmap(str(path)).scaledToHeight(260, Qt.SmoothTransformation)
            self.img.setPixmap(pm)
            self.img.show()
        else:
            self.img.clear()
            self.img.hide()

        opts = q["options"].get(lang) or q["options"]["uz"]
        for k, b in enumerate(self.opts):
            b.setVisible(k < len(self.perm))
            if k < len(self.perm):
                b.setStyleSheet(BASE_ANS)
                b.setText("%d.  %s" % (k + 1, opts[self.perm[k]]))
                b.setEnabled(True)
        self.answered = False
        self.nxt.setEnabled(False)
        self.expl.hide()

    def paint(self, q):
        """Подсветка после ответа: верно -> зелёный; неверно -> красное
        у выбранного и зелёное у правильного."""
        ans = q["answer"]
        for k, b in enumerate(self.opts):
            if not b.isVisible():
                continue
            if self.perm[k] == ans:
                b.setStyleSheet(ans_style(GREEN, "white", GREEN))
            elif self.answered == "wrong" and b.property("picked"):
                b.setStyleSheet(ans_style(RED, "white", RED))

    def refresh_lang(self):
        self.lang.setText(self.app.lang.upper())
        if hasattr(self, "qs") and self.qs:
            self.render()

    def show_expl(self, q, animated=True):
        txt = q.get("expl", {}).get(self.app.lang) if isinstance(q.get("expl"), dict) else None
        self.expl.setText(txt or T[self.app.lang]["hint"])
        if not animated or not self.expl.isVisible():
            self.fx.setOpacity(1.0)
            self.expl.setMaximumWidth(16777215)
            self.expl.show()
            return
        self.anim.stop()
        self.a_w.setStartValue(self.expl.width())
        self.a_w.setEndValue(16777215)
        self.a_o.setStartValue(0.0)
        self.a_o.setEndValue(1.0)
        self.expl.show()
        self.anim.start()

    def choose(self, k):
        if self.answered or self.stopped:
            return
        q = self.qs[self.i]
        picked = self.perm[k]
        correct = q["answer"]
        self.answered = "ok" if picked == correct else "wrong"
        self.opts[k].setProperty("picked", True)

        if picked != correct:
            self.errors += 1
            mist = self.app.store.d.setdefault("mistakes", {})
            ent = mist.setdefault(str(q["id"]), {"n": 0})
            ent["n"] = ent.get("n", 0) + 1
            if self.mode == "exam" and self.errors > EXAM_MAX_ERRORS:
                self.stopped = True
                self.tick.stop()
        else:
            self.correct += 1
            if self.mode == "marathon":
                st = self.app.store.d.setdefault("marathon", {})
                st[str(q["id"])] = st.get(str(q["id"]), 0) + 1
        self.app.store.save()

        self.paint(q)
        self.show_expl(q)
        self.retext()
        self.nxt.setEnabled(True)

    def next(self):
        if not self.answered or self.stopped:
            return
        if self.i >= len(self.qs) - 1:
            self.finish()
            return
        self.i += 1
        self.new_perm()
        self.render()

    def finish(self, timeup=False):
        self.tick.stop()
        self.stopped = True
        t = T[self.app.lang]
        total = len(self.qs)
        right = total - self.errors if not timeup else self.correct
        if self.mode == "exam":
            passed = (not timeup) and self.errors <= EXAM_MAX_ERRORS
            head = t["passed"] if passed else (t["timeup"] if timeup else t["failed"])
        else:
            head = t["res"]
        msg = "%s\n%s: %d / %d\n%s: %d" % (head, t["right"], self.correct, total, t["errors"], self.errors)
        QMessageBox.information(self, t["res"], msg)
        self.app.store.save()
        self.app.show_menu()


class Menu(QWidget):
    def __init__(self, app_ref):
        super().__init__()
        self.setObjectName("page")
        self.app = app_ref
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 24, 24, 24)
        lay.setSpacing(14)

        top = QHBoxLayout()
        top.addStretch()
        self.lang = QPushButton("RU")
        self.lang.setObjectName("small")
        self.lang.setCursor(Qt.PointingHandCursor)
        self.lang.setMinimumWidth(64)
        self.lang.clicked.connect(self.app.toggle_lang)
        top.addWidget(self.lang)
        lay.addLayout(top)

        self.title = QLabel("Тесты ПДД Узбекистана")
        self.title.setObjectName("title")
        self.title.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.title)

        self.subtitle = QLabel("")
        self.subtitle.setObjectName("subtitle")
        self.subtitle.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.subtitle)

        lay.addStretch()
        grid = QGridLayout()
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(16)
        self.btns = []
        self.items = ["test", "exam", "mistakes", "marathon"]
        for idx, m in enumerate(self.items):
            b = QPushButton("")
            b.setObjectName("menu")
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _, m=m: self.app.start_mode(m))
            self.btns.append(b)
            grid.addWidget(b, idx // 2, idx % 2)
        row = QHBoxLayout()
        row.addStretch()
        row.addLayout(grid)
        row.addStretch()
        lay.addLayout(row)
        lay.addStretch()

        self.stats = QLabel("")
        self.stats.setObjectName("info")
        self.stats.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.stats)

    def retext(self):
        t = T[self.app.lang]
        self.title.setText(t["title"])
        self.lang.setText(self.app.lang.upper())
        for b, name in zip(self.btns, t["modes"]):
            b.setText(name)
        d = self.app.store.d
        m = len(d.get("mistakes", {}))
        p = sum(1 for v in d.get("marathon", {}).values() if v >= MISTAKE_REPEAT)
        self.stats.setText(t["stats"].format(m=m, p=p, t=len(self.app.questions)))


class App(QMainWindow):
    def __init__(self):
        super().__init__()
        self.store = Store()
        self.lang = self.store.d.get("lang", "uz")
        self.questions = load_questions()
        self.stack = QStackedWidget()
        self.menu = Menu(self)
        self.quiz = Quiz(self)
        self.stack.addWidget(self.menu)
        self.stack.addWidget(self.quiz)
        self.setCentralWidget(self.stack)
        self.setStyleSheet(APP_QSS)
        self.resize(900, 700)
        self.show_menu()

    def toggle_lang(self):
        self.set_lang("ru" if self.lang == "uz" else "uz")

    def set_lang(self, lang):
        self.lang = lang
        self.store.d["lang"] = lang
        self.store.save()
        self.menu.retext()
        self.quiz.refresh_lang()

    def show_menu(self):
        self.menu.retext()
        self.stack.setCurrentWidget(self.menu)

    def start_mode(self, mode):
        t = T[self.lang]
        qs = list(self.questions)
        if not qs:
            QMessageBox.warning(self, t["res"], t["empty"])
            return
        if mode == "test":
            random.shuffle(qs)
            qs = qs[:TEST_COUNT]
        elif mode == "exam":
            random.shuffle(qs)
            qs = qs[:EXAM_COUNT]
        elif mode == "mistakes":
            ids = set(self.store.d.get("mistakes", {}).keys())
            qs = [q for q in qs if str(q["id"]) in ids]
            if not qs:
                QMessageBox.information(self, t["errors"], t["no_mist"])
                return
        elif mode == "marathon":
            done = {k for k, v in self.store.d.get("marathon", {}).items() if v >= MISTAKE_REPEAT}
            rest = [q for q in qs if str(q["id"]) not in done]
            qs = rest or qs
        self.quiz.refresh_lang()
        self.quiz.start(mode, qs)
        self.stack.setCurrentWidget(self.quiz)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = App()
    w.show()
    sys.exit(app.exec())
