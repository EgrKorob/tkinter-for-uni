import sys
import os
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk, ImageOps

PADDING = 12
BACKGROUND_NAME = "img_1.png"
FACE_NAME = "img.png"
AVATAR_MAX_SIZE = (300, 300)


class BusinessCardApp(tk.Tk):
    def __init__(self, images_dir=None, profile=None):
        super().__init__()
        self.title("Визитка")
        self.minsize(380, 220)

        self.profile = profile or {
            "name": "Коробов Егор",
            "title": "Аналитик данных",
            "description": (
                "Навыки:\n"
                "- Python, NumPy, Pandas\n"
                "- SQl\n"
                "- Визуализация данных\n\n"
                "Контакт: e.koroboff2006@yandex.ru"
            ),
        }

        if images_dir:
            self.images_dir = images_dir
        else:
            self.images_dir = os.path.join(os.path.dirname(__file__), "images")

        self._bg_orig = None   # фон (PIL.Image) или None
        self._face_orig = None  # лицо (PIL.Image) или None
        self._composite_tk = None  # ImageTk.PhotoImage текущей композитной картинки

        self._build_ui()
        self._load_images()
        self._render_contents()

        self.bind("<Configure>", self._on_resize)

    def _build_ui(self):
        container = ttk.Frame(self, padding=PADDING)
        container.pack(fill="both", expand=True)

        container.columnconfigure(1, weight=1)

        self.avatar_label = ttk.Label(container, anchor="center")
        self.avatar_label.grid(row=0, column=0, rowspan=3, sticky="nsew", padx=(0, PADDING))

        self.name_label = ttk.Label(container, text=self.profile.get("name", ""), font=("TkDefaultFont", 14, "bold"))
        self.name_label.grid(row=0, column=1, sticky="nw")

        self.title_label = ttk.Label(container, text=self.profile.get("title", ""), font=("TkDefaultFont", 10, "italic"))
        self.title_label.grid(row=1, column=1, sticky="nw", pady=(4, 8))

        text_frame = ttk.Frame(container)
        text_frame.grid(row=2, column=1, sticky="nsew")
        text_frame.columnconfigure(0, weight=1)
        text_frame.rowconfigure(0, weight=1)

        self.desc_text = tk.Text(text_frame, wrap="word", height=8, relief="flat", bg=self.cget("background"))
        self.desc_text.grid(row=0, column=0, sticky="nsew")
        self.desc_text.insert("1.0", self.profile.get("description", ""))
        self.desc_text.config(state="disabled")  # без редактирования

        vsb = ttk.Scrollbar(text_frame, orient="vertical", command=self.desc_text.yview)
        vsb.grid(row=0, column=1, sticky="ns")
        self.desc_text.config(yscrollcommand=vsb.set)

    def _load_images(self):
        """Загрузить фон и лицо из папки images, если файлы доступны."""
        bg_path = os.path.join(self.images_dir, BACKGROUND_NAME)
        face_path = os.path.join(self.images_dir, FACE_NAME)

        # фон
        if os.path.isfile(bg_path):
            try:
                bg = Image.open(bg_path).convert("RGBA")
                self._bg_orig = bg
            except Exception:
                self._bg_orig = None
        else:
            self._bg_orig = None

        # лицо
        if os.path.isfile(face_path):
            try:
                face = Image.open(face_path).convert("RGBA")
                self._face_orig = face
            except Exception:
                self._face_orig = None
        else:
            self._face_orig = None

        # Если ничего не найдено — создаём нейтральный фон-заглушку
        if self._bg_orig is None and self._face_orig is None:
            self._bg_orig = Image.new("RGBA", (400, 300), (235, 235, 235, 255))

    def _make_composite(self, target_size):
        """
        Создаёт композицию: фон, заполненный по size (center-crop / cover),
        затем лицо масштабируется и располагается по центру поверх фона.
        target_size: (width, height)
        Возвращает PIL.Image RGBA.
        """
        w, h = target_size
        # подготовим фон: если есть — подогнать методом cover (ImageOps.fit), иначе пустой
        if self._bg_orig:
            bg = ImageOps.fit(self._bg_orig, (w, h), method=Image.Resampling.LANCZOS if hasattr(Image, "Resampling") else Image.ANTIALIAS)
        else:
            bg = Image.new("RGBA", (w, h), (240, 240, 240, 255))

        # если есть лицо — масштабируем его до разумного размера относительно фона
        if self._face_orig:
            # face occupies about 40-60% of height (choose 55%)
            face_target_h = int(h * 0.55)
            # keep aspect ratio: compute width accordingly
            face = self._face_orig.copy()
            # compute scale preserving aspect ratio
            face.thumbnail((w, face_target_h), Image.Resampling.LANCZOS if hasattr(Image, "Resampling") else Image.ANTIALIAS)
            fw, fh = face.size
            # position centered
            pos = ((w - fw) // 2, (h - fh) // 2)
            # paste with alpha mask
            bg.paste(face, pos, face)
        return bg

    def _render_composite(self):
        """Создать и отобразить композицию в левой колонке."""
        # Рассчитать доступный размер: используем ширину левой колонки ~ 35% ширины окна
        total_h = max(80, self.winfo_height() - 2 * PADDING)
        left_w = min(AVATAR_MAX_SIZE[0], int(self.winfo_width() * 0.35))
        max_w = max(80, left_w)
        max_h = max(80, total_h)

        # Создаём композицию нужного размера
        comp = self._make_composite((max_w, max_h))
        self._composite_tk = ImageTk.PhotoImage(comp)
        self.avatar_label.config(image=self._composite_tk)

    def _render_contents(self):
        # Обновить текстовые поля (на случай, если профиль поменяется)
        self.name_label.config(text=self.profile.get("name", ""))
        self.title_label.config(text=self.profile.get("title", ""))
        # desc_text уже заполнён в _build_ui
        self._render_composite()

    def _on_resize(self, event):
        # Отложенная перерисовка, чтобы не перегружать при быстром изменении размера
        if hasattr(self, "_resize_after_id") and self._resize_after_id:
            self.after_cancel(self._resize_after_id)
        self._resize_after_id = self.after(80, self._render_composite)


if __name__ == "__main__":
    # Опционально пользователь может передать путь к папке images в argv[1]
    images_dir = sys.argv[1] if len(sys.argv) > 1 else None
    app = BusinessCardApp(images_dir=images_dir)
    app.geometry("720x360")
    app.mainloop()