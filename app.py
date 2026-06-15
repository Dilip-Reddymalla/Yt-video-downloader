import ttkbootstrap as tb

from ui import YTDLPApp
from controller import AppController

def main():
    root = tb.Window(themename="darkly")
    controller = AppController()
    app = YTDLPApp(root, controller)
    controller.set_view(app)
    controller.initialize()
    root.mainloop()


if __name__ == "__main__":
    main()