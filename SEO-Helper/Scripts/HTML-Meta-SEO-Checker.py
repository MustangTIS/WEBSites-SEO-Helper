import os
import re
import webbrowser
from html.parser import HTMLParser
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

APP_TITLE = "HTML SEO Checker & Editor (Title / Description)"

# Bing Webmaster 推奨基準しきい値（必要に応じて調整）
TITLE_MIN_OK = 50
TITLE_MAX_OK = 60
DESC_MIN_OK = 120
DESC_MAX_OK = 160

SKIP_DIRS = {".git", ".svn", "Templates", "_notes", "__pycache__"}
SKIP_FILES_PREFIX = ("google",)

COLOR_TAGS = {
    "red": {"background": "#ffe6e6", "foreground": "#990000"},     # 警告（未設定）
    "yellow": {"background": "#fff8d6", "foreground": "#7a5a00"},  # 要修正（文字数範囲外）
    "blue": {"background": "#e6f2ff", "foreground": "#004080"},    # 正常（目標範囲内）
}


class SeoMetaParser(HTMLParser):
    """HTMLから <title> と <meta name="description"> を抽出する。"""

    def __init__(self):
        super().__init__()
        self.in_title = False
        self.title_parts = []
        self.description = None

    def handle_starttag(self, tag, attrs):
        t = tag.lower()
        attrs_dict = {k.lower(): (v or "") for k, v in attrs}
        if t == "title":
            self.in_title = True
        elif t == "meta":
            name = attrs_dict.get("name", "").strip().lower()
            if name == "description" and self.description is None:
                self.description = attrs_dict.get("content", "").strip()

    def handle_endtag(self, tag):
        if tag.lower() == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title_parts.append(data)

    @property
    def title(self) -> str:
        return re.sub(r"\s+", " ", "".join(self.title_parts)).strip()


def calc_text_metrics(text: str) -> dict[str, int]:
    """総文字数・スペース除外文字数・推定表示幅（全角=2, 半角/空白/記号=1）を返す。"""
    total_len = len(text)
    no_space_len = len(re.sub(r"\s+", "", text))
    est_width = 0
    for ch in text:
        if ord(ch) <= 0xFF or ("\uff61" <= ch <= "\uff9f"):
            est_width += 1
        else:
            est_width += 2
    return {
        "total": total_len,
        "no_space": no_space_len,
        "width": est_width,
    }


def read_html_with_encoding(filepath: str) -> tuple[str, str]:
    """文字コードを判定してテキストとエンコーディング名を返す。"""
    with open(filepath, "rb") as f:
        raw = f.read()

    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig"), "utf-8-sig"

    head_ascii = raw[:2048].decode("ascii", errors="ignore").lower()
    m = re.search(r"charset=[\"']?\s*([a-zA-Z0-9_-]+)", head_ascii)
    candidates = []
    if m:
        enc = m.group(1)
        if enc.lower() in ("shift_jis", "x-sjis", "cp932"):
            candidates.append("cp932")
        else:
            candidates.append(enc)

    for enc in ("utf-8", "cp932", "euc_jp"):
        if enc not in candidates:
            candidates.append(enc)

    for enc in candidates:
        try:
            text = raw.decode(enc)
            return text, enc
        except UnicodeDecodeError:
            continue

    return raw.decode("utf-8", errors="replace"), "utf-8"


def classify_seo_color(title: str, desc: str) -> tuple[str, str]:
    """Title (50-60字) / Description (120-160字) で色タグと判定文言を返す。"""
    t_len = len(title)
    d_len = len(desc)

    if t_len == 0 or d_len == 0:
        missing = []
        if t_len == 0:
            missing.append("Title未設定")
        if d_len == 0:
            missing.append("Desc未設定")
        return "red", " / ".join(missing)

    issues = []
    if t_len < TITLE_MIN_OK:
        issues.append(f"T短い({t_len}/{TITLE_MIN_OK}字)")
    elif t_len > TITLE_MAX_OK:
        issues.append(f"T長い({t_len}/{TITLE_MAX_OK}字)")

    if d_len < DESC_MIN_OK:
        issues.append(f"D短い({d_len}/{DESC_MIN_OK}字)")
    elif d_len > DESC_MAX_OK:
        issues.append(f"D長い({d_len}/{DESC_MAX_OK}字)")

    if issues:
        return "yellow", " / ".join(issues)

    return "blue", f"OK (T:{t_len} / D:{d_len})"


def update_html_seo(html_text: str, new_title: str, new_desc: str) -> str:
    """<title> と <meta name="description"> を更新する。"""
    if re.search(r"<title\b[^>]*>.*?</title>", html_text, flags=re.IGNORECASE | re.DOTALL):
        html_text = re.sub(
            r"(<title\b[^>]*>).*?(</title>)",
            lambda m: f"{m.group(1)}{new_title}{m.group(2)}",
            html_text,
            count=1,
            flags=re.IGNORECASE | re.DOTALL,
        )
    elif re.search(r"</head>", html_text, flags=re.IGNORECASE):
        html_text = re.sub(
            r"(</head>)",
            f"<title>{new_title}</title>\n\\1",
            html_text,
            count=1,
            flags=re.IGNORECASE,
        )

    escaped_desc = new_desc.replace('"', "&quot;")
    desc_tag = f'<meta name="description" content="{escaped_desc}" />'

    desc_pattern = re.compile(
        r'<meta\b[^>]*\bname\s*=\s*["\']?description["\']?[^>]*>',
        flags=re.IGNORECASE,
    )
    if desc_pattern.search(html_text):
        html_text = desc_pattern.sub(desc_tag, html_text, count=1)
    elif re.search(r"</head>", html_text, flags=re.IGNORECASE):
        html_text = re.sub(
            r"(</head>)",
            f"{desc_tag}\n\\1",
            html_text,
            count=1,
            flags=re.IGNORECASE,
        )

    return html_text


class SeoCheckerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("1320x760")
        self.records: dict[str, dict] = {}

        # 上部操作バー
        top = ttk.Frame(root, padding=8)
        top.pack(fill=tk.X)

        ttk.Label(top, text="対象フォルダ:").pack(side=tk.LEFT)
        self.dir_var = tk.StringVar()
        ttk.Entry(top, textvariable=self.dir_var, width=60).pack(side=tk.LEFT, padx=5)
        ttk.Button(top, text="参照...", command=self.browse_dir).pack(side=tk.LEFT, padx=2)
        ttk.Button(top, text="スキャン実行", command=self.scan_folder).pack(side=tk.LEFT, padx=6)
        ttk.Button(top, text="ブラウザで開く", command=self.open_in_browser).pack(side=tk.LEFT, padx=2)

        # 中央一覧（Treeview + スクロールバー）
        mid = ttk.Frame(root, padding=(8, 0, 8, 6))
        mid.pack(fill=tk.BOTH, expand=True)

        cols = ("encoding", "status", "title", "description", "rel_path")
        self.tree = ttk.Treeview(mid, columns=cols, show="headings", selectmode="browse")
        self.tree.heading("encoding", text="文字コード")
        self.tree.heading("status", text="判定・文字数")
        self.tree.heading("title", text="Title（目標 50〜60字）")
        self.tree.heading("description", text="Meta description（目標 120〜160字）")
        self.tree.heading("rel_path", text="ファイルパス")

        self.tree.column("encoding", width=85, anchor="center")
        self.tree.column("status", width=215, anchor="w")
        self.tree.column("title", width=260, anchor="w")
        self.tree.column("description", width=420, anchor="w")
        self.tree.column("rel_path", width=280, anchor="w")

        for tag_name, style in COLOR_TAGS.items():
            self.tree.tag_configure(tag_name, **style)

        y_scroll = ttk.Scrollbar(mid, orient=tk.VERTICAL, command=self.tree.yview)
        x_scroll = ttk.Scrollbar(mid, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")
        mid.rowconfigure(0, weight=1)
        mid.columnconfigure(0, weight=1)

        self.tree.bind("<<TreeviewSelect>>", self.on_select_row)
        self.tree.bind("<Double-1>", lambda _e: self.open_in_browser())

        # 下部編集パネル
        edit_box = ttk.LabelFrame(
            root,
            text="選択ファイルの Title / Meta description 編集（ダブルクリックでブラウザ表示）",
            padding=8,
        )
        edit_box.pack(fill=tk.X, padx=8, pady=(0, 8))

        ttk.Label(edit_box, text="Title:").grid(row=0, column=0, sticky="w", padx=(0, 6), pady=3)
        self.title_var = tk.StringVar()
        self.title_var.trace_add("write", lambda *_: self.update_live_counters())
        ttk.Entry(edit_box, textvariable=self.title_var).grid(row=0, column=1, sticky="ew", pady=3)

        self.title_count_lbl = ttk.Label(edit_box, text="0字 / 空白除0字 / 幅0", width=38, anchor="w")
        self.title_count_lbl.grid(row=0, column=2, sticky="w", padx=(8, 0), pady=3)

        ttk.Label(edit_box, text="Description:").grid(row=1, column=0, sticky="w", padx=(0, 6), pady=3)
        self.desc_var = tk.StringVar()
        self.desc_var.trace_add("write", lambda *_: self.update_live_counters())
        ttk.Entry(edit_box, textvariable=self.desc_var).grid(row=1, column=1, sticky="ew", pady=3)

        self.desc_count_lbl = ttk.Label(edit_box, text="0字 / 空白除0字 / 幅0", width=38, anchor="w")
        self.desc_count_lbl.grid(row=1, column=2, sticky="w", padx=(8, 0), pady=3)

        edit_box.columnconfigure(1, weight=1)

        btn_row = ttk.Frame(edit_box)
        btn_row.grid(row=2, column=0, columnspan=3, sticky="e", pady=(6, 0))
        ttk.Button(btn_row, text="このHTMLに反映・保存", command=self.save_selected_html).pack(side=tk.RIGHT)

        # ステータスバー
        self.status_var = tk.StringVar(
            value="基準: Title 50〜60字 / Description 120〜160字（赤:未設定 / 黄:範囲外 / 青:適正）"
        )
        ttk.Label(root, textvariable=self.status_var, relief=tk.SUNKEN, anchor="w").pack(fill=tk.X, padx=8, pady=(0, 6))

    def update_live_counters(self):
        t_text = self.title_var.get()
        d_text = self.desc_var.get()
        t_m = calc_text_metrics(t_text)
        d_m = calc_text_metrics(d_text)

        t_len = t_m["total"]
        d_len = d_m["total"]

        if t_len == 0:
            t_state = "未設定"
            t_color = "#990000"
        elif t_len < TITLE_MIN_OK:
            t_state = f"あと{TITLE_MIN_OK - t_len}字"
            t_color = "#9a6700"
        elif t_len > TITLE_MAX_OK:
            t_state = f"{t_len - TITLE_MAX_OK}字超過"
            t_color = "#9a6700"
        else:
            t_state = "OK"
            t_color = "#0055aa"

        self.title_count_lbl.config(
            text=f"{t_len}字(空白除{t_m['no_space']} / 幅{t_m['width']}) [{t_state}]",
            foreground=t_color,
        )

        if d_len == 0:
            d_state = "未設定"
            d_color = "#990000"
        elif d_len < DESC_MIN_OK:
            d_state = f"あと{DESC_MIN_OK - d_len}字"
            d_color = "#9a6700"
        elif d_len > DESC_MAX_OK:
            d_state = f"{d_len - DESC_MAX_OK}字超過"
            d_color = "#9a6700"
        else:
            d_state = "OK"
            d_color = "#0055aa"

        self.desc_count_lbl.config(
            text=f"{d_len}字(空白除{d_m['no_space']} / 幅{d_m['width']}) [{d_state}]",
            foreground=d_color,
        )

    def browse_dir(self):
        selected = filedialog.askdirectory(title="HTMLフォルダを選択")
        if selected:
            self.dir_var.set(selected)

    def scan_folder(self):
        base_dir = self.dir_var.get().strip()
        if not base_dir or not os.path.isdir(base_dir):
            messagebox.showwarning("確認", "有効なフォルダを指定してください。")
            return

        for iid in self.tree.get_children():
            self.tree.delete(iid)
        self.records.clear()

        counts = {"red": 0, "yellow": 0, "blue": 0}

        for root_path, dirs, files in os.walk(base_dir):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for fname in sorted(files):
                lower_name = fname.lower()
                if not lower_name.endswith((".html", ".htm")):
                    continue
                if lower_name.startswith(SKIP_FILES_PREFIX):
                    continue
                full_path = os.path.join(root_path, fname)
                rel_path = os.path.relpath(full_path, base_dir)
                try:
                    html_text, enc = read_html_with_encoding(full_path)
                    parser = SeoMetaParser()
                    parser.feed(html_text)
                    raw_title = parser.title
                    raw_desc = (parser.description or "").strip()

                    color_tag, status_text = classify_seo_color(raw_title, raw_desc)
                    disp_title = raw_title if raw_title else "（未設定）"
                    disp_desc = raw_desc if raw_desc else "（未設定）"

                    iid = self.tree.insert(
                        "",
                        "end",
                        values=(enc, status_text, disp_title, disp_desc, rel_path),
                        tags=(color_tag,),
                    )
                    self.records[iid] = {
                        "path": full_path,
                        "rel_path": rel_path,
                        "encoding": enc,
                        "html": html_text,
                        "title": raw_title,
                        "description": raw_desc,
                    }
                    counts[color_tag] += 1
                except Exception as e:
                    self.tree.insert(
                        "",
                        "end",
                        values=("?", "読込エラー", str(e), "", rel_path),
                        tags=("red",),
                    )
                    counts["red"] += 1

        total = sum(counts.values())
        self.status_var.set(
            f"スキャン完了: 全{total}件 [赤(未設定): {counts['red']} / 黄(範囲外): {counts['yellow']} / 青(適正): {counts['blue']}]"
        )

    def on_select_row(self, _event):
        sel = self.tree.selection()
        if not sel:
            return
        rec = self.records.get(sel[0])
        if not rec:
            return
        self.title_var.set(rec["title"])
        self.desc_var.set(rec["description"])

    def open_in_browser(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("案内", "一覧からHTMLファイルを選択してください。")
            return
        rec = self.records.get(sel[0])
        if rec and os.path.exists(rec["path"]):
            webbrowser.open(f"file:///{os.path.abspath(rec['path']).replace(os.sep, '/')}")

    def save_selected_html(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("案内", "保存対象の行を選択してください。")
            return
        iid = sel[0]
        rec = self.records.get(iid)
        if not rec:
            return

        new_title = self.title_var.get().strip()
        new_desc = self.desc_var.get().strip()

        try:
            updated_html = update_html_seo(rec["html"], new_title, new_desc)
            with open(rec["path"], "w", encoding=rec["encoding"], errors="strict") as f:
                f.write(updated_html)

            color_tag, status_text = classify_seo_color(new_title, new_desc)
            disp_title = new_title if new_title else "（未設定）"
            disp_desc = new_desc if new_desc else "（未設定）"

            rec["html"] = updated_html
            rec["title"] = new_title
            rec["description"] = new_desc
            self.tree.item(
                iid,
                values=(rec["encoding"], status_text, disp_title, disp_desc, rec["rel_path"]),
                tags=(color_tag,),
            )
            self.status_var.set(f"保存完了: {rec['rel_path']} ({rec['encoding']}) -> {status_text}")
        except Exception as e:
            messagebox.showerror("保存エラー", f"HTMLの書き戻しに失敗しました:\n{e}")


if __name__ == "__main__":
    root = tk.Tk()
    app = SeoCheckerApp(root)
    root.mainloop()