"""
LensSnip - Screen snipping tool for Google Lens.

Sits in the system tray and listens for Ctrl+Alt+0.
When triggered, freezes the screen, lets you draw a selection rectangle,
copies the captured region to the clipboard, and opens Google Lens.

Press Esc during selection to cancel.
Right-click the tray icon to Snip, open Lens, or Quit.
"""

import ctypes
import io
import threading
import webbrowser

import keyboard
import pystray
import win32clipboard
from PIL import Image, ImageDraw, ImageGrab, ImageTk
import tkinter as tk

# ---------------------------------------------------------------------------
# Enable per-monitor DPI awareness so coordinates match real pixels.
# ---------------------------------------------------------------------------
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    ctypes.windll.user32.SetProcessDPIAware()


# ---------------------------------------------------------------------------
# Tray icon (generated at runtime — no external asset needed)
# ---------------------------------------------------------------------------
def _create_tray_icon() -> Image.Image:
    """Return a 64x64 PIL image used as the system-tray icon."""
    img = Image.new("RGBA", (64, 64), (0, 120, 215, 255))
    draw = ImageDraw.Draw(img)
    # Magnifying-glass circle
    draw.ellipse((10, 6, 38, 34), outline="white", width=3)
    # Handle
    draw.line((34, 30, 52, 48), fill="white", width=4)
    return img


# ---------------------------------------------------------------------------
# Clipboard helper
# ---------------------------------------------------------------------------
def copy_image_to_clipboard(image: Image.Image):
    """Copy a PIL Image to the Windows clipboard as a Device-Independent Bitmap."""
    buf = io.BytesIO()
    image.convert("RGB").save(buf, "BMP")
    dib_data = buf.getvalue()[14:]  # strip the 14-byte BMP file header
    buf.close()

    win32clipboard.OpenClipboard()
    win32clipboard.EmptyClipboard()
    win32clipboard.SetClipboardData(win32clipboard.CF_DIB, dib_data)
    win32clipboard.CloseClipboard()


# ---------------------------------------------------------------------------
# Overlay / selection UI
# ---------------------------------------------------------------------------
class SnipOverlay:
    """Full-screen overlay that lets the user rubber-band a screen region."""

    def __init__(self, on_complete=None):
        self.on_complete = on_complete

        # Virtual screen bounds — covers every monitor.
        _sm = ctypes.windll.user32.GetSystemMetrics
        self.vx = _sm(76)   # SM_XVIRTUALSCREEN
        self.vy = _sm(77)   # SM_YVIRTUALSCREEN
        self.vw = _sm(78)   # SM_CXVIRTUALSCREEN
        self.vh = _sm(79)   # SM_CYVIRTUALSCREEN

        # Capture the entire virtual screen (all monitors).
        self.screenshot = ImageGrab.grab(
            bbox=(self.vx, self.vy, self.vx + self.vw, self.vy + self.vh),
            all_screens=True,
        )

        # ---- Build the overlay window ----
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.overrideredirect(True)
        self.root.geometry(f"{self.vw}x{self.vh}+{self.vx}+{self.vy}")
        self.root.attributes("-topmost", True)
        self.root.configure(cursor="crosshair")

        self.canvas = tk.Canvas(
            self.root,
            width=self.vw,
            height=self.vh,
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack(fill="both", expand=True)

        # Frozen screenshot as the background.
        self.tk_img = ImageTk.PhotoImage(self.screenshot)
        self.canvas.create_image(0, 0, anchor="nw", image=self.tk_img)

        # Four dim rectangles surround the (yet-to-be-made) selection.
        self._dim_ids = self._make_dim_rects()

        # Selection border (hidden until the user starts dragging).
        self.sel_rect = self.canvas.create_rectangle(
            0, 0, 0, 0, outline="#00aaff", width=2, state="hidden",
        )

        # Drag state.
        self.start_x = self.start_y = 0
        self.dragging = False

        # Event bindings.
        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.root.bind("<Escape>", self._on_cancel)

        # Show the overlay and enter the local event loop.
        self.root.deiconify()
        self.root.focus_force()
        self.root.mainloop()

    # ---- dim-layer helpers ------------------------------------------------

    def _make_dim_rects(self):
        kw = dict(fill="black", stipple="gray25", outline="")
        return [
            self.canvas.create_rectangle(0, 0, self.vw, 0, **kw),
            self.canvas.create_rectangle(0, self.vh, self.vw, self.vh, **kw),
            self.canvas.create_rectangle(0, 0, 0, 0, **kw),
            self.canvas.create_rectangle(self.vw, 0, self.vw, 0, **kw),
        ]

    def _update_dim(self, left, top, right, bottom):
        coords_list = [
            (0, 0, self.vw, top),
            (0, bottom, self.vw, self.vh),
            (0, top, left, bottom),
            (right, top, self.vw, bottom),
        ]
        for rect_id, coords in zip(self._dim_ids, coords_list):
            self.canvas.coords(rect_id, *coords)

    # ---- mouse events -----------------------------------------------------

    def _on_press(self, event):
        self.start_x, self.start_y = event.x, event.y
        self.dragging = True
        self.canvas.itemconfigure(self.sel_rect, state="normal")

    def _on_drag(self, event):
        if not self.dragging:
            return
        left, right = sorted((self.start_x, event.x))
        top, bottom = sorted((self.start_y, event.y))
        self.canvas.coords(self.sel_rect, left, top, right, bottom)
        self._update_dim(left, top, right, bottom)
        self.canvas.tag_raise(self.sel_rect)

    def _on_release(self, event):
        if not self.dragging:
            return
        self.dragging = False

        left, right = sorted((self.start_x, event.x))
        top, bottom = sorted((self.start_y, event.y))

        if (right - left) < 5 or (bottom - top) < 5:
            return

        cropped = self.screenshot.crop((left, top, right, bottom))
        self.root.destroy()

        copy_image_to_clipboard(cropped)
        webbrowser.open("https://lens.google.com/")

        if self.on_complete:
            self.on_complete()

    def _on_cancel(self, event):
        self.root.destroy()
        if self.on_complete:
            self.on_complete()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------
def main():
    trigger = threading.Event()   # "user wants to snip"
    active = threading.Event()    # guards against double-trigger
    quit_event = threading.Event()

    # ---- Keyboard hotkey ----
    def _hotkey_cb():
        if not active.is_set():
            trigger.set()

    try:
        keyboard.add_hotkey("ctrl+alt+0", _hotkey_cb, suppress=True)
    except Exception:
        keyboard.add_hotkey("ctrl+alt+0", _hotkey_cb)

    # ---- System-tray icon ----
    def _on_snip(icon, item):
        if not active.is_set():
            trigger.set()

    def _on_open_lens(icon, item):
        webbrowser.open("https://lens.google.com/")

    def _on_quit(icon, item):
        quit_event.set()
        trigger.set()  # wake the main loop so it can exit
        icon.stop()

    icon = pystray.Icon(
        "LensSnip",
        icon=_create_tray_icon(),
        title="LensSnip  (Ctrl+Alt+0)",
        menu=pystray.Menu(
            pystray.MenuItem("Snip Now   (Ctrl+Alt+0)", _on_snip, default=True),
            pystray.MenuItem("Open Google Lens", _on_open_lens),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quit", _on_quit),
        ),
    )

    tray_thread = threading.Thread(target=icon.run, daemon=True)
    tray_thread.start()

    # ---- Main loop (tkinter runs here) ----
    try:
        while not quit_event.is_set():
            trigger.wait(timeout=0.5)
            if quit_event.is_set():
                break
            if trigger.is_set():
                trigger.clear()
                active.set()
                SnipOverlay(on_complete=lambda: active.clear())
                active.clear()
    except KeyboardInterrupt:
        pass
    finally:
        icon.stop()


if __name__ == "__main__":
    main()
