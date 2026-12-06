"""
Loupe - lentille de grossissement pour Windows 10 (32 et 64 bits)

- Une fenêtre carrée apparaît à côté du curseur et affiche en grand
  uniquement la zone située sous la souris.
- + / -  : augmenter / diminuer le grossissement
- F8      : figer / libérer la lentille (la touche fonctionne même si une autre fenêtre est active)
- Échap   : quitter
"""

import ctypes
import tkinter as tk

from PIL import Image, ImageDraw, ImageGrab, ImageTk

VK_F8 = 0x77
VK_ESCAPE = 0x1B


def enable_dpi_awareness():
    """Évite le décalage entre le curseur et la zone capturée sur les écrans à 125 % / 150 %."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def exclude_from_capture(root):
    """Empêche la lentille de se capturer elle-même (Windows 10 version 2004 et plus récentes)."""
    WDA_EXCLUDEFROMCAPTURE = 0x11
    try:
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
        return bool(ctypes.windll.user32.SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE))
    except Exception:
        return False


def key_pressed(vk):
    """Renvoie True une seule fois à chaque pression d'une touche, même si une autre fenêtre est active."""
    try:
        return bool(ctypes.windll.user32.GetAsyncKeyState(vk) & 0x0001)
    except Exception:
        return False


class Loupe:
    SIZE = 300              # taille de la lentille en pixels
    ZOOMS = [2, 3, 4, 6, 8, 12]
    OFFSET = 20             # distance entre le curseur et la lentille
    FRAME_MS = 30           # environ 33 images par seconde

    def __init__(self, root):
        self.root = root
        self.zoom_index = 1
        self.frozen = False
        self.photo = None

        root.title("Loupe")
        root.attributes("-topmost", True)
        root.resizable(False, False)
        root.configure(bg="#202020")

        self.label = tk.Label(root, bd=0, cursor="crosshair")
        self.label.pack()

        self.info = tk.Label(root, font=("Segoe UI", 9), bg="#202020", fg="#dddddd")
        self.info.pack(fill="x")

        root.bind_all("<plus>", lambda e: self.change_zoom(1))
        root.bind_all("<equal>", lambda e: self.change_zoom(1))
        root.bind_all("<KP_Add>", lambda e: self.change_zoom(1))
        root.bind_all("<minus>", lambda e: self.change_zoom(-1))
        root.bind_all("<KP_Subtract>", lambda e: self.change_zoom(-1))
        root.bind_all("<Escape>", lambda e: root.destroy())

        root.update()
        self.excluded = exclude_from_capture(root)
        self.update_frame()

    def change_zoom(self, step):
        self.zoom_index = max(0, min(len(self.ZOOMS) - 1, self.zoom_index + step))

    def capture(self, px, py, zoom):
        src = self.SIZE // zoom
        x0 = px - src // 2
        y0 = py - src // 2
        if not self.excluded:
            # Solution de secours : masquer la lentille le temps de la capture
            self.root.withdraw()
            self.root.update_idletasks()
        try:
            img = ImageGrab.grab(bbox=(x0, y0, x0 + src, y0 + src), all_screens=True)
        except Exception:
            img = None
        finally:
            if not self.excluded:
                self.root.deiconify()
        return img

    def place_window(self, px, py):
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        w = self.root.winfo_reqwidth()
        h = self.root.winfo_reqheight()
        x = px + self.OFFSET
        y = py + self.OFFSET
        if x + w > sw:
            x = px - self.OFFSET - w
        if y + h > sh:
            y = py - self.OFFSET - h
        self.root.geometry(f"+{x}+{y}")

    def update_frame(self):
        # Vérifier la touche F8 à chaque image
        if key_pressed(VK_F8):
            self.frozen = not self.frozen

        zoom = self.ZOOMS[self.zoom_index]

        if not self.frozen:
            px, py = self.root.winfo_pointerxy()

            img = self.capture(px, py, zoom)
            if img is None:
                img = Image.new("RGB", (self.SIZE, self.SIZE), (0, 0, 0))
            else:
                img = img.resize((self.SIZE, self.SIZE), Image.NEAREST)

            # Repère au centre : indique exactement le point sous le curseur
            draw = ImageDraw.Draw(img)
            c = self.SIZE // 2
            draw.line((c - 10, c, c + 10, c), fill=(255, 0, 0), width=1)
            draw.line((c, c - 10, c, c + 10), fill=(255, 0, 0), width=1)

            self.photo = ImageTk.PhotoImage(img)
            self.label.configure(image=self.photo)
            self.place_window(px, py)

        state = "  figé" if self.frozen else ""
        self.info.configure(text=f"x{zoom}{state}   +/- zoom  |  F8 : figer  |  Échap : quitter")

        self.root.after(self.FRAME_MS, self.update_frame)


def main():
    enable_dpi_awareness()
    root = tk.Tk()
    Loupe(root)
    root.mainloop()


if __name__ == "__main__":
    main()
