import argparse
import sys

from PySide6.QtWidgets import QApplication

from ui.main_window import MainWindow


def main():
    parser = argparse.ArgumentParser(description="Rubik's Cube visualizer")
    parser.add_argument("--size", type=int, choices=(2, 3), default=3,
                        help="cube size: 2 for a 2x2, 3 for a 3x3 (default: %(default)s)")
    args = parser.parse_args()
    app = QApplication(sys.argv[:1])
    win = MainWindow(args.size)
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
