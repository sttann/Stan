import tkinter as tk
root = tk.Tk()
root.title("Tk OK")
root.geometry("200x100")
root.after(800, root.destroy)
root.mainloop()
