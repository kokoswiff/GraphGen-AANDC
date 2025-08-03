import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QThread, pyqtSignal
from app.ui.splash import SplashWidget

class LoaderThread(QThread):
    finished = pyqtSignal()
    def run(self):
        from app.core.provider.graph_manager.main_dashboard import preload_heavy_libs
        preload_heavy_libs()
        self.finished.emit()

if __name__ == "__main__":
    # --- (OPTIONNEL) Forcer la console sous Windows pour voir les prints ---
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.kernel32.AllocConsole()
    print("Lancement de l'application...")

    app = QApplication(sys.argv)
    splash = SplashWidget()
    splash.show()
    app.processEvents()
    loader = LoaderThread()

    def open_menu():
        print("Ouverture du menu principal")
        from app.ui.menu_accueil import MenuAccueil
        menu = MenuAccueil()
        menu.show()
        splash.close()
        app._menu = menu

    loader.finished.connect(open_menu)
    loader.start()
    sys.exit(app.exec_())
