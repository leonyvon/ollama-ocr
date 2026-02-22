#!/usr/bin/env python3
"""
OCR 识别桌面小程序
依赖安装: pip install requests pillow
运行: python ocr_app.py
"""

import tkinter as tk
from tkinter import filedialog
import threading
import base64
import io
import sys
import os
import requests

try:
    from PIL import Image, ImageTk, ImageGrab
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

# ── 配置 ──────────────────────────────────────────
MODEL_NAME = "deepseek-ocr:3b"          # ← 建议改成你本地存在的视觉模型，如 llama3.2-vision 或 minicpm-v
OLLAMA_URL = "http://localhost:11434/api/generate"
WIN_W, WIN_H = 620, 560
# ──────────────────────────────────────────────────

# 配色方案
C = {
    "bg":      "#F4F2EE",
    "surface": "#FFFFFF",
    "border":  "#DDD9D0",
    "text":    "#1A1814",
    "dim":     "#9A9285",
    "accent":  "#2D5A27",
    "acc_l":   "#E8F0E7",
    "err":     "#B03020",
    "err_bg":  "#FDF2F1",
}

IS_MAC = sys.platform == "darwin"
MONO   = ("Menlo", 13)    if IS_MAC else ("Consolas", 12)
SANS   = ("Helvetica", 13)
SANS_S = ("Helvetica", 11)
SANS_L = ("Helvetica", 16, "bold")


class OCRApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("文字识别")
        self.root.geometry(f"{WIN_W}x{WIN_H}")
        self.root.minsize(480, 440)
        self.root.configure(bg=C["bg"])
        if IS_MAC:
            self.root.createcommand("tk::mac::Quit", root.destroy)

        # 移除原先 3.10+ 的类型注解 (Image.Image | None) 以兼容老版本 Python
        self._img_pil = None
        self._img_b64 = None
        self._tk_thumb = None   # 保持引用避免被垃圾回收

        self._build()
        self._bind_events()

    # ── 构建界面 ─────────────────────────────────────────────────# ── 构建界面 ─────────────────────────────────────────────────
    def _build(self):
        # ── 1. 顶部标题栏 (锚定在顶部)
        top = tk.Frame(self.root, bg=C["bg"])
        top.pack(side="top", fill="x", padx=28, pady=(22, 0))
        tk.Label(top, text="文字识别", bg=C["bg"], fg=C["text"],
                 font=SANS_L).pack(side="left")
        tk.Label(top, text=f"  Ollama · {MODEL_NAME}", bg=C["bg"], fg=C["dim"],
                 font=SANS_S).pack(side="left", pady=(4, 0))

        # ========================================================
        # 布局优化：先将底部的控件自下而上进行 Pack 锚定，避免被中间区域挤出
        # ========================================================

        # ── 2. 最底部的提示 (锚定在底部)
        tk.Label(self.root,
                 text="Ctrl+V 粘贴截图  ·  或点击 🖼 选择文件  ·  Enter 识别",
                 bg=C["bg"], fg=C["dim"], font=("Helvetica", 10)
                 ).pack(side="bottom", pady=(5, 16))

        # ── 3. 底部输入区 (锚定在底部，位于提示上方)
        bot_wrap = tk.Frame(self.root, bg=C["border"])
        bot_wrap.pack(side="bottom", padx=24, pady=(8, 0), fill="x")
        bot = tk.Frame(bot_wrap, bg=C["surface"])
        bot.pack(fill="x", padx=1, pady=1)
        row = tk.Frame(bot, bg=C["surface"])
        row.pack(fill="x", padx=10, pady=10)

        # 选文件按钮
        self.up_btn = tk.Button(
            row, text="🖼", relief="solid", bd=1, padx=5, pady=3,
            bg=C["surface"], fg=C["dim"], cursor="hand2",
            font=("Helvetica", 15),
            activebackground=C["acc_l"], activeforeground=C["accent"],
            command=self.pick_file,
        )
        self.up_btn.pack(side="left")

        # Prompt 输入
        self.prompt_var = tk.StringVar(value="识别并输出markdown")
        self.entry = tk.Entry(
            row, textvariable=self.prompt_var,
            bg=C["bg"], fg=C["text"], insertbackground=C["text"],
            relief="solid", bd=1, font=SANS, width=26,
        )
        self.entry.pack(side="left", fill="x", expand=True, padx=8, ipady=5)

        # 识别按钮
        self.send_btn = tk.Button(
            row, text="识 别", bg=C["accent"], fg="white",
            relief="flat", bd=0, padx=14, pady=5,
            font=SANS, cursor="hand2",
            activebackground="#1F3F1B", activeforeground="white",
            command=self.send,
        )
        self.send_btn.pack(side="left")

        # ── 4. 图片预览栏 (默认隐藏，若显示则在输入区上方)
        self.prev_frame = tk.Frame(self.root, bg=C["bg"])
        self.prev_frame.pack(side="bottom", padx=24, pady=(8, 0), fill="x")
        self._thumb_lbl = tk.Label(self.prev_frame, bg=C["bg"])
        self._file_lbl  = tk.Label(self.prev_frame, bg=C["bg"],
                                   fg=C["dim"], font=SANS_S, anchor="w")
        self._clr_btn   = tk.Button(
            self.prev_frame, text="✕", bg=C["bg"], fg=C["dim"],
            relief="flat", bd=0, font=("Helvetica", 14, "bold"),
            activebackground=C["bg"], activeforeground=C["err"],
            cursor="hand2", command=self.clear_image,
        )

        # ========================================================
        # ── 5. 中间结果区（最后 Pack，它会自动占满所有剩余的中间空间）
        # ========================================================
        wrap = tk.Frame(self.root, bg=C["border"], bd=0)
        wrap.pack(side="top", padx=24, pady=(14, 0), fill="both", expand=True)

        inner = tk.Frame(wrap, bg=C["surface"])
        inner.pack(fill="both", expand=True, padx=1, pady=1)

        self.txt = tk.Text(
            inner, bg=C["surface"], fg=C["text"],
            font=MONO, relief="flat", bd=0,
            wrap="word", padx=18, pady=16,
            cursor="arrow", state="disabled",
            selectbackground=C["acc_l"], selectforeground=C["text"],
            width=1, height=1  # <--- 核心修复：重置默认的巨大宽高，将其交给父容器去拉伸
        )
        sb = tk.Scrollbar(inner, command=self.txt.yview, bg=C["bg"],
                          troughcolor=C["bg"], relief="flat")
        self.txt.configure(yscrollcommand=sb.set)
        self.txt.tag_configure("hint",   foreground=C["dim"],  font=SANS_S, justify="center")
        self.txt.tag_configure("label",  foreground=C["dim"],  font=SANS_S)
        self.txt.tag_configure("result", foreground=C["text"], font=MONO)
        self.txt.tag_configure("err",    foreground=C["err"],  font=SANS)
        
        sb.pack(side="right", fill="y")
        self.txt.pack(side="left", fill="both", expand=True)
        
        self._set_txt_placeholder()

    # ── 事件绑定 ─────────────────────────────────────────────────
    def _bind_events(self):
        self.entry.bind("<Return>", lambda _: self.send())
        self.root.bind("<Control-v>", self._on_paste)
        if IS_MAC:
            self.root.bind("<Command-v>", self._on_paste)

    # ── 图片操作 ─────────────────────────────────────────────────
    def _load_pil_image(self, img, name: str = "图片"):
        # 修复: 处理带透明通道的图片，避免 convert("RGB") 后变纯黑影响 OCR
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            bg = Image.new("RGB", img.size, (255, 255, 255))
            rgba = img.convert("RGBA")
            bg.paste(rgba, mask=rgba.split()[3])
            self._img_pil = bg
        else:
            self._img_pil = img.convert("RGB")
            
        buf = io.BytesIO()
        self._img_pil.save(buf, format="PNG")
        self._img_b64 = base64.b64encode(buf.getvalue()).decode('utf-8')
        self._show_preview(name)

    def _show_preview(self, name: str):
        for w in (self._thumb_lbl, self._file_lbl, self._clr_btn):
            w.pack_forget()

        thumb = self._img_pil.copy()
        thumb.thumbnail((60, 46))
        self._tk_thumb = ImageTk.PhotoImage(thumb)
        self._thumb_lbl.configure(image=self._tk_thumb)
        self._thumb_lbl.pack(side="left", padx=(0, 8))
        self._file_lbl.configure(text=name)
        self._file_lbl.pack(side="left", fill="x", expand=True)
        self._clr_btn.pack(side="right")

    def clear_image(self):
        self._img_pil = None
        self._img_b64 = None
        self._tk_thumb = None
        for w in (self._thumb_lbl, self._file_lbl, self._clr_btn):
            w.pack_forget()

    def pick_file(self):
        if not PIL_AVAILABLE:
            self._txt_show_err("请先安装 Pillow：\npip install pillow")
            return
        path = filedialog.askopenfilename(
            title="选择图片文件",
            filetypes=[
                ("图片", "*.png *.jpg *.jpeg *.bmp *.gif *.webp *.tiff"),
                ("所有文件", "*.*"),
            ],
        )
        if not path:
            return
        try:
            img = Image.open(path)
            img.load()
            self._load_pil_image(img, os.path.basename(path))
        except Exception as e:
            self._txt_show_err(f"无法打开图片：\n{e}")

    def _on_paste(self, _event=None):
        if not PIL_AVAILABLE:
            return
        
        # 1. 尝试从系统剪贴板读取图像实例对象
        try:
            img = ImageGrab.grabclipboard()
            if isinstance(img, Image.Image):
                self._load_pil_image(img, "剪切板图片")
                self._flash()
                return
            elif isinstance(img, list) and img:
                loaded = Image.open(img[0])
                self._load_pil_image(loaded, os.path.basename(img[0]))
                self._flash()
                return
        except Exception:
            pass
            
        # 2. 备用策略：尝试获取剪贴板的文本(可能是复制的文件路径)
        try:
            text = self.root.clipboard_get()
            if text and os.path.isfile(text):
                loaded = Image.open(text)
                self._load_pil_image(loaded, os.path.basename(text))
                self._flash()
        except Exception:
            pass

    def _flash(self):
        """短暂改变窗口背景提示粘贴成功"""
        self.root.configure(bg=C["acc_l"])
        self.root.after(160, lambda: self.root.configure(bg=C["bg"]))

    # ── 识别 ─────────────────────────────────────────────────────
    def send(self):
        if not self._img_b64:
            self._txt_show_err("请先选择或粘贴一张图片 🖼")
            return
        prompt = self.prompt_var.get().strip() or "识别图中的文字"
        self._set_busy(True)
        self._txt_show_loading()
        threading.Thread(target=self._do_ocr, args=(prompt,), daemon=True).start()

    def _do_ocr(self, prompt: str):
        payload = {
            "model": MODEL_NAME,
            "prompt": prompt,
            "images": [self._img_b64],
            "stream": False,
        }
        try:
            resp = requests.post(OLLAMA_URL, json=payload, timeout=120)
            resp.raise_for_status()
            text = resp.json().get("response", "（无返回内容）")
            self.root.after(0, self._txt_show_result, text)
        except requests.exceptions.ConnectionError:
            self.root.after(0, self._txt_show_err,
                "无法连接 Ollama\n请确认已在终端启动服务：ollama serve")
        except requests.exceptions.HTTPError as e:
            # 捕获并解析具体的 API 错误 (如"模型不存在"或"不支持视觉")
            err_msg = str(e)
            try:
                err_json = e.response.json()
                if "error" in err_json:
                    err_msg = err_json["error"]
            except Exception:
                pass
            self.root.after(0, self._txt_show_err, f"API返回错误：\n{err_msg}")
        except requests.exceptions.Timeout:
            self.root.after(0, self._txt_show_err, "模型响应超时，请稍后再试")
        except Exception as e:
            self.root.after(0, self._txt_show_err, f"发生异常错误：\n{str(e)}")
        finally:
            self.root.after(0, self._set_busy, False)

    def _set_busy(self, busy: bool):
        state = "disabled" if busy else "normal"
        self.send_btn.configure(state=state)
        self.up_btn.configure(state=state)

    # ── 文本区辅助 ────────────────────────────────────────────────
    def _txt_write(self, *segments):
        """segments: list of (text, tag)"""
        self.txt.configure(state="normal")
        self.txt.delete("1.0", "end")
        for text, tag in segments:
            self.txt.insert("end", text, tag)
        self.txt.configure(state="disabled")

    def _set_txt_placeholder(self):
        self._txt_write(("\n\n识别结果将显示在这里", "hint"))

    def _txt_show_loading(self):
        self._txt_write(("\n\n  识别中，请稍候…", "hint"))

    def _txt_show_result(self, text: str):
        self._txt_write(("识别结果\n\n", "label"), (text, "result"))

    def _txt_show_err(self, msg: str):
        self._txt_write(("错误\n\n", "label"), (msg, "err"))


# ── 入口 ──────────────────────────────────────────
if __name__ == "__main__":
    if not PIL_AVAILABLE:
        print("[警告] 未检测到 Pillow，图片处理功能不可用。")
        print("       请运行终端命令安装：pip install pillow")

    root = tk.Tk()
    OCRApp(root)
    root.mainloop()