import sys, time, asyncio, aiohttp, requests
from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QTextEdit,
    QLineEdit,
    QLabel,
    QProgressBar,
)
from PySide6.QtCore import QTimer
from qasync import QEventLoop

URLS = [
    "https://www.python.org",
    "https://httpbin.org/get",
    "https://fastapi.tiangolo.com",
]


# ---------------------------
# Sync: blockiert die UI
# ---------------------------
def run_sync_blocking(output: QTextEdit):
    t0 = time.perf_counter()
    results = []
    for u in URLS:
        r = requests.get(u, timeout=10)
        results.append({"url": u, "status": r.status_code, "size": len(r.text)})
    dt = time.perf_counter() - t0
    output.append(f"SYNC fertig in {dt:.2f}s: {results}")


# ---------------------------
# Async: UI bleibt responsiv
# ---------------------------
async def fetch(session: aiohttp.ClientSession, url: str):
    async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as r:
        text = await r.text()
        return {"url": url, "status": r.status, "size": len(text)}


async def run_async_nonblocking(output: QTextEdit):
    t0 = time.perf_counter()
    async with aiohttp.ClientSession() as s:
        results = await asyncio.gather(*(fetch(s, u) for u in URLS))
    dt = time.perf_counter() - t0
    output.append(f"ASYNC fertig in {dt:.2f}s: {results}")


# ---------------------------
# GUI
# ---------------------------
class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("UI-Responsiveness: Sync vs. Async (Qt + asyncio)")
        layout = QVBoxLayout(self)

        layout.addWidget(
            QLabel(
                "Während ASYNC läuft, bleibt die UI bedienbar (Counter läuft, Tippen möglich)."
            )
        )
        self.counter = 0
        self.counter_label = QLabel("Counter: 0")
        layout.addWidget(self.counter_label)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)  # unbestimmt, „Spinner“-ähnlich
        self.progress.setVisible(False)
        layout.addWidget(self.progress)

        self.input = QLineEdit()
        self.input.setPlaceholderText(
            "Hier tippen – sollte während ASYNC weiter reagieren."
        )
        layout.addWidget(self.input)

        btns = QHBoxLayout()
        self.btn_sync = QPushButton("Sync (UI blockiert)")
        self.btn_async = QPushButton("Async (UI bleibt responsiv)")
        btns.addWidget(self.btn_sync)
        btns.addWidget(self.btn_async)
        layout.addLayout(btns)

        self.output = QTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output)

        # Events
        self.btn_sync.clicked.connect(self.on_sync_clicked)
        self.btn_async.clicked.connect(self.on_async_clicked)

        # Timer: zeigt UI-Responsiveness (läuft nur, wenn Event-Loop frei ist)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.on_tick)
        self.timer.start(100)  # 10 Hz

    def on_tick(self):
        self.counter += 1
        self.counter_label.setText(f"Counter: {self.counter}")

    def on_sync_clicked(self):
        self.progress.setVisible(True)
        self.output.append("Starte SYNC...")
        # Achtung: blockiert die Qt-Eventloop – Counter/Animation frieren ein
        run_sync_blocking(self.output)
        self.progress.setVisible(False)

    def on_async_clicked(self):
        self.progress.setVisible(True)
        self.output.append("Starte ASYNC...")
        # Nicht blockierend: startet Coroutine in integrierter asyncio-Loop
        asyncio.create_task(self._run_async())

    async def _run_async(self):
        await run_async_nonblocking(self.output)
        self.progress.setVisible(False)


def main():
    app = QApplication(sys.argv)
    loop = QEventLoop(app)  # integriert asyncio in Qt
    asyncio.set_event_loop(loop)
    w = MainWindow()
    w.resize(800, 520)
    w.show()
    with loop:
        loop.run_forever()


if __name__ == "__main__":
    main()
