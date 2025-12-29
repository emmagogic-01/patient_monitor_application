import sys, os
from PySide6 import QtWidgets
from ui.main_window import MainWindow
from data.db import init_db, get_session_maker
from seed import seed_defaults

def main():
    os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING","1")
    os.environ.setdefault("QT_SCALE_FACTOR","1")
    app = QtWidgets.QApplication(sys.argv)

    Session = get_session_maker()
    init_db()
    seed_defaults(Session)

    win = MainWindow(Session)
    win.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
