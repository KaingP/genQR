"""genQR – nhập nhiều mã, xem QR có nhãn, tải tất cả thành ZIP."""
import csv
import io
import os
import threading
import tkinter as tk
from collections import OrderedDict
from tkinter import filedialog, messagebox, ttk

from PIL import ImageTk

import core

PAGE_SIZE = 60
TILE = 170          # chiều rộng ô QR trong lưới (px)
BIG = 480           # chiều rộng QR khi phóng to (px)
CACHE_MAX = 400


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("genQR – Tạo mã QR hàng loạt")
        root.geometry("1200x760")
        root.minsize(800, 500)

        self.codes = []          # danh sách mã hợp lệ (đã bỏ dòng trống / quá dài)
        self.view = []           # [(số thứ tự, mã)] sau khi lọc tìm kiếm
        self.page = 0
        self.cache = OrderedDict()   # (mã, ec) -> PhotoImage
        self.tiles = []
        self.render_job = None
        self.search_job = None
        self.cols = 0
        self.export_state = None

        self.blank = tk.PhotoImage(width=TILE, height=TILE)
        self._build_ui()

    # ---------------- giao diện ----------------
    def _build_ui(self):
        pw = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        pw.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

        # --- trái: nhập liệu
        left = ttk.Frame(pw, padding=4)
        pw.add(left, weight=1)
        top = ttk.Frame(left)
        top.pack(fill=tk.X)
        ttk.Button(top, text="Mở file (.txt/.csv)", command=self.open_file).pack(side=tk.LEFT)
        ttk.Label(top, text="  Sửa lỗi:").pack(side=tk.LEFT)
        self.ec = tk.StringVar(value="M")
        cb = ttk.Combobox(top, textvariable=self.ec, values=["L", "M", "Q", "H"],
                          width=3, state="readonly")
        cb.pack(side=tk.LEFT)
        cb.bind("<<ComboboxSelected>>", lambda e: self.generate())

        ttk.Label(left, text="Mỗi dòng một mã / chữ:").pack(anchor=tk.W, pady=(8, 2))
        tf = ttk.Frame(left)
        tf.pack(fill=tk.BOTH, expand=True)
        self.text = tk.Text(tf, wrap=tk.NONE, undo=True, font=("Consolas", 11))
        ys = ttk.Scrollbar(tf, orient=tk.VERTICAL, command=self.text.yview)
        xs = ttk.Scrollbar(tf, orient=tk.HORIZONTAL, command=self.text.xview)
        self.text.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
        self.text.grid(row=0, column=0, sticky="nsew")
        ys.grid(row=0, column=1, sticky="ns")
        xs.grid(row=1, column=0, sticky="ew")
        tf.rowconfigure(0, weight=1)
        tf.columnconfigure(0, weight=1)

        btns = ttk.Frame(left)
        btns.pack(fill=tk.X, pady=(6, 0))
        ttk.Button(btns, text="Tạo QR  (Ctrl+Enter)", command=self.generate).pack(side=tk.LEFT)
        ttk.Button(btns, text="Xoá", command=self.clear).pack(side=tk.LEFT, padx=6)
        self.status = ttk.Label(left, text="Chưa có mã nào.", foreground="#555")
        self.status.pack(anchor=tk.W, pady=(6, 0))
        self.text.bind("<Control-Return>", lambda e: (self.generate(), "break")[1])

        # --- phải: lưới QR
        right = ttk.Frame(pw, padding=4)
        pw.add(right, weight=3)
        bar = ttk.Frame(right)
        bar.pack(fill=tk.X)
        ttk.Label(bar, text="Tìm:").pack(side=tk.LEFT)
        self.search = tk.StringVar()
        self.search.trace_add("write", lambda *a: self._schedule_search())
        ttk.Entry(bar, textvariable=self.search, width=28).pack(side=tk.LEFT, padx=4)
        self.next_btn = ttk.Button(bar, text="▶", width=3, command=lambda: self.goto(self.page + 1))
        self.next_btn.pack(side=tk.RIGHT)
        self.page_lbl = ttk.Label(bar, text="Trang 0/0")
        self.page_lbl.pack(side=tk.RIGHT, padx=6)
        self.prev_btn = ttk.Button(bar, text="◀", width=3, command=lambda: self.goto(self.page - 1))
        self.prev_btn.pack(side=tk.RIGHT)

        gf = ttk.Frame(right)
        gf.pack(fill=tk.BOTH, expand=True, pady=6)
        self.canvas = tk.Canvas(gf, background="#f3f3f3", highlightthickness=0)
        vs = ttk.Scrollbar(gf, orient=tk.VERTICAL, command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=vs.set)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vs.pack(side=tk.RIGHT, fill=tk.Y)
        self.grid_frame = tk.Frame(self.canvas, background="#f3f3f3")
        self.canvas.create_window((0, 0), window=self.grid_frame, anchor="nw")
        self.grid_frame.bind("<Configure>",
                             lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", self._on_resize)
        self.root.bind_all("<MouseWheel>", self._on_wheel)
        # Linux
        self.canvas.bind_all("<Button-4>", lambda e: self.canvas.yview_scroll(-3, "units"))
        self.canvas.bind_all("<Button-5>", lambda e: self.canvas.yview_scroll(3, "units"))

        bottom = ttk.Frame(right)
        bottom.pack(fill=tk.X)
        self.export_btn = ttk.Button(bottom, text="Tải tất cả (.zip)", command=self.export)
        self.export_btn.pack(side=tk.LEFT)
        self.cancel_btn = ttk.Button(bottom, text="Huỷ", command=self.cancel_export, state=tk.DISABLED)
        self.cancel_btn.pack(side=tk.LEFT, padx=6)
        self.progress = ttk.Progressbar(bottom, mode="determinate")
        self.progress.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)
        self.progress_lbl = ttk.Label(bottom, text="")
        self.progress_lbl.pack(side=tk.LEFT)
        ttk.Label(right, text="Bấm vào một mã để phóng to.", foreground="#777").pack(anchor=tk.W)

    def _on_wheel(self, e):
        # chỉ cuộn khi con trỏ nằm trên vùng lưới QR (canvas hoặc ô con của nó)
        if not str(e.widget).startswith(str(self.canvas)) or not e.delta:
            return
        self.canvas.yview_scroll(-3 if e.delta > 0 else 3, "units")

    def _on_resize(self, e):
        cols = max(1, e.width // (TILE + 16))
        if cols != self.cols:
            self.cols = cols
            self._layout_tiles()

    # ---------------- dữ liệu ----------------
    def open_file(self):
        path = filedialog.askopenfilename(
            filetypes=[("Văn bản / CSV", "*.txt *.csv"), ("Tất cả", "*.*")])
        if not path:
            return
        try:
            with open(path, "rb") as f:
                text = core.decode_bytes(f.read())
            if path.lower().endswith(".csv"):
                rows = csv.reader(io.StringIO(text))
                text = "\n".join(r[0] for r in rows if r)
        except Exception as ex:  # noqa: BLE001
            messagebox.showerror("Không đọc được file", str(ex))
            return
        self.text.delete("1.0", tk.END)
        self.text.insert("1.0", text)
        self.generate()

    def clear(self):
        self.text.delete("1.0", tk.END)
        self.search.set("")
        self.codes = []
        self.generate()

    def generate(self):
        ec = self.ec.get()
        lines = core.parse_lines(self.text.get("1.0", tk.END))
        long_ = [c for c in lines if core.too_long(c, ec)]
        self.codes = [c for c in lines if not core.too_long(c, ec)]
        dup = len(self.codes) - len(set(self.codes))
        msg = f"Tổng: {len(self.codes)} mã"
        if dup:
            msg += f" ({dup} dòng trùng)"
        if long_:
            msg += f" – bỏ qua {len(long_)} dòng quá dài"
        self.status.configure(text=msg if lines else "Chưa có mã nào.")
        if long_:
            messagebox.showwarning(
                "Dòng quá dài",
                f"{len(long_)} dòng quá dài để chứa trong một mã QR (mức sửa lỗi {ec}) "
                "và đã bị bỏ qua.\nThử chọn mức sửa lỗi L hoặc rút ngắn nội dung.")
        self.apply_search(reset_page=True)

    def _schedule_search(self):
        if self.search_job:
            self.root.after_cancel(self.search_job)
        self.search_job = self.root.after(250, lambda: self.apply_search(True))

    def apply_search(self, reset_page=False):
        q = self.search.get().strip().casefold()
        items = list(enumerate(self.codes, 1))
        self.view = [(i, c) for i, c in items if q in c.casefold()] if q else items
        if reset_page:
            self.page = 0
        self.goto(self.page)

    # ---------------- lưới & phân trang ----------------
    def pages(self):
        return max(1, -(-len(self.view) // PAGE_SIZE))

    def goto(self, page):
        page = max(0, min(page, self.pages() - 1))
        self.page = page
        total = self.pages() if self.view else 0
        self.page_lbl.configure(text=f"Trang {page + 1 if self.view else 0}/{total}")
        self.prev_btn.configure(state=tk.NORMAL if page > 0 else tk.DISABLED)
        self.next_btn.configure(state=tk.NORMAL if page < self.pages() - 1 else tk.DISABLED)
        self._render_page()

    def _render_page(self):
        if self.render_job:
            self.root.after_cancel(self.render_job)
            self.render_job = None
        for t in self.tiles:
            t.destroy()
        self.tiles = []
        self.canvas.yview_moveto(0)
        start = self.page * PAGE_SIZE
        items = self.view[start:start + PAGE_SIZE]
        if not items:
            msg = "Không tìm thấy mã phù hợp." if self.codes else "Dán mã vào ô bên trái rồi bấm “Tạo QR”."
            lbl = tk.Label(self.grid_frame, text=msg, background="#f3f3f3", foreground="#777", pady=40)
            lbl.grid(row=0, column=0, padx=20)
            self.tiles.append(lbl)
            return
        for idx, code in items:
            tile = tk.Label(self.grid_frame, image=self.blank, background="white",
                            relief=tk.SOLID, borderwidth=1, cursor="hand2", compound=tk.CENTER)
            tile.bind("<Button-1>", lambda e, c=code, n=idx: self.zoom(n, c))
            self.tiles.append(tile)
        self._layout_tiles()
        self._render_batch(items, 0, self.ec.get())

    def _layout_tiles(self):
        cols = max(1, self.cols)
        for k, t in enumerate(self.tiles):
            t.grid(row=k // cols, column=k % cols, padx=6, pady=6, sticky="n")

    def _render_batch(self, items, pos, ec):
        for k in range(pos, min(pos + 8, len(items))):
            _, code = items[k]
            tile = self.tiles[k]
            try:
                img = self._thumb(code, ec)
                tile.configure(image=img, text="")
                tile.image = img
            except Exception as ex:  # noqa: BLE001
                tile.configure(text=f"Lỗi: {ex}", wraplength=TILE - 10)
        if pos + 8 < len(items):
            self.render_job = self.root.after(1, lambda: self._render_batch(items, pos + 8, ec))
        else:
            self.render_job = None

    def _sized(self, code, ec, width, max_lines):
        return core.render_qr(code, label=True, ec=ec, max_lines=max_lines, target_width=width)

    def _thumb(self, code, ec):
        key = (code, ec)
        if key in self.cache:
            self.cache.move_to_end(key)
            return self.cache[key]
        img = ImageTk.PhotoImage(self._sized(code, ec, TILE, 2))
        self.cache[key] = img
        if len(self.cache) > CACHE_MAX:
            self.cache.popitem(last=False)
        return img

    def zoom(self, idx, code):
        top = tk.Toplevel(self.root)
        top.title(f"#{idx} – {code[:60]}")
        top.configure(background="white")
        img = ImageTk.PhotoImage(self._sized(code, self.ec.get(), BIG, None))
        lbl = tk.Label(top, image=img, background="white")
        lbl.image = img
        lbl.pack(padx=10, pady=10)
        top.bind("<Escape>", lambda e: top.destroy())
        top.focus_set()

    # ---------------- xuất ZIP ----------------
    def export(self):
        if not self.codes:
            messagebox.showinfo("genQR", "Chưa có mã nào để tải.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".zip", initialfile="qr_codes.zip",
                                            filetypes=[("ZIP", "*.zip")])
        if not path:
            return
        codes = list(self.codes)
        ec = self.ec.get()
        st = {"done": 0, "total": len(codes), "cancel": threading.Event(),
              "result": None, "error": None, "path": path}
        self.export_state = st

        def work():
            try:
                st["result"] = core.export_zip(
                    codes, path,
                    progress=lambda d, t: st.update(done=d),
                    cancel=st["cancel"].is_set, ec=ec)
            except Exception as ex:  # noqa: BLE001
                st["error"] = ex

        self.export_btn.configure(state=tk.DISABLED)
        self.cancel_btn.configure(state=tk.NORMAL)
        self.progress.configure(maximum=len(codes), value=0)
        threading.Thread(target=work, daemon=True).start()
        self._poll_export(st)

    def cancel_export(self):
        if self.export_state:
            self.export_state["cancel"].set()

    def _poll_export(self, st):
        self.progress.configure(value=st["done"])
        self.progress_lbl.configure(text=f"{st['done']}/{st['total']}")
        if st["result"] is None and st["error"] is None:
            self.root.after(100, lambda: self._poll_export(st))
            return
        self.export_btn.configure(state=tk.NORMAL)
        self.cancel_btn.configure(state=tk.DISABLED)
        self.export_state = None
        if st["error"]:
            messagebox.showerror("Lỗi khi tải", str(st["error"]))
        elif st["result"] == 0:
            self.progress_lbl.configure(text="Đã huỷ")
            self.progress.configure(value=0)
        else:
            self.progress_lbl.configure(text=f"Xong {st['result']} mã")
            if messagebox.askyesno("genQR", f"Đã lưu {st['result']} ảnh QR vào:\n{st['path']}\n\n"
                                            "Mở thư mục chứa file?"):
                try:
                    os.startfile(os.path.dirname(st["path"]))  # Windows
                except (AttributeError, OSError):
                    pass


def main():
    try:  # hiển thị sắc nét trên màn hình Windows độ phân giải cao
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:  # noqa: BLE001
        pass
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
