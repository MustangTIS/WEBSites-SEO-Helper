import os
import re
import webbrowser
from html.parser import HTMLParser
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

APP_TITLE = "HTML Tag SEO Checker (○/× & 重要度色分け)"

SKIP_DIRS = {".git", ".svn", "Templates", "_notes", "__pycache__"}
SKIP_FILES_PREFIX = ("google",)

# 行全体の重要度色分け（高:赤 / 中:黄 / 低:薄青 / すべてOK:薄緑）
ROW_COLORS = {
    "high": {"background": "#ffe6e6", "foreground": "#8a0000"},
    "mid": {"background": "#fff8d6", "foreground": "#735300"},
    "low": {"background": "#e6f2ff", "foreground": "#003d7a"},
    "ok": {"background": "#e8f8ee", "foreground": "#155724"},
}

SEVERITY_RANK = {
    "ok": 0,
    "low": 1,
    "mid": 2,
    "high": 3,
}


class TagAuditParser(HTMLParser):
    """h1数、imgのalt欠落、charset、html lang、robots(noindex)、canonicalを解析する。"""

    def __init__(self):
        super().__init__()
        self.h1_count = 0
        self.img_total = 0
        self.img_missing_alt = 0
        self.img_empty_alt = 0
        self.has_charset = False
        self.has_lang = False
        self.has_noindex = False
        self.has_canonical = False
        self.missing_alt_srcs: list[str] = []

    def handle_starttag(self, tag, attrs):
        t = tag.lower()
        attrs_dict = {k.lower(): v for k, v in attrs if k}

        if t == "html":
            lang_val = (attrs_dict.get("lang") or "").strip()
            if lang_val:
                self.has_lang = True

        elif t == "h1":
            self.h1_count += 1

        elif t == "img":
            self.img_total += 1
            if "alt" not in attrs_dict:
                self.img_missing_alt += 1
                src_val = (attrs_dict.get("src") or "(srcなし)").strip()
                self.missing_alt_srcs.append(src_val)
            else:
                if (attrs_dict.get("alt") or "").strip() == "":
                    self.img_empty_alt += 1

        elif t == "meta":
            if "charset" in attrs_dict and (attrs_dict.get("charset") or "").strip():
                self.has_charset = True

            http_equiv = (attrs_dict.get("http-equiv") or "").strip().lower()
            content = (attrs_dict.get("content") or "").strip()
            if http_equiv == "content-type" and "charset=" in content.lower():
                self.has_charset = True

            name = (attrs_dict.get("name") or "").strip().lower()
            if name == "robots" and "noindex" in content.lower():
                self.has_noindex = True

        elif t == "link":
            rel = (attrs_dict.get("rel") or "").strip().lower().split()
            href = (attrs_dict.get("href") or "").strip()
            if "canonical" in rel and href:
                self.has_canonical = True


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
            return raw.decode(enc), enc
        except UnicodeDecodeError:
            continue

    return raw.decode("utf-8", errors="replace"), "utf-8"


def evaluate_page(parser: TagAuditParser) -> dict:
    """各チェック項目の ○/× と重要度、詳細メッセージを返す。"""
    h1_ok = (parser.h1_count == 1)
    alt_ok = (parser.img_missing_alt == 0)
    charset_ok = parser.has_charset
    lang_ok = parser.has_lang
    noindex_ok = (not parser.has_noindex)
    canonical_ok = parser.has_canonical

    checks = [
        ("h1", h1_ok, "high"),
        ("noindex", noindex_ok, "high"),
        ("alt", alt_ok, "mid"),
        ("charset", charset_ok, "mid"),
        ("lang", lang_ok, "low"),
        ("canonical", canonical_ok, "low"),
    ]

    max_sev = "ok"
    details = []

    if not h1_ok:
        details.append(f"[高] h1が {parser.h1_count} 個です（1個が基準）")
    if not noindex_ok:
        details.append("[高] meta robots に noindex が指定されています")
    if not alt_ok:
        sample = ", ".join(parser.missing_alt_srcs[:3])
        more = f" ほか{len(parser.missing_alt_srcs) - 3}件" if len(parser.missing_alt_srcs) > 3 else ""
        details.append(f"[中] alt属性なし画像が {parser.img_missing_alt} 件 ({sample}{more})")
    if not charset_ok:
        details.append("[中] 文字コード（charset）指定が見つかりません")
    if not lang_ok:
        details.append("[低] <html lang=\"...\"> が指定されていません")
    if not canonical_ok:
        details.append("[低] <link rel=\"canonical\"> が見つかりません")

    for _key, ok_flag, sev in checks:
        if not ok_flag and SEVERITY_RANK[sev] > SEVERITY_RANK[max_sev]:
            max_sev = sev

    notes = []
    if parser.img_empty_alt > 0:
        notes.append(f'空alt(alt="") {parser.img_empty_alt}件')
    if parser.img_total > 0:
        notes.append(f"画像計{parser.img_total}件")

    if not details:
        detail_text = "全チェック項目クリア" + (f" ({', '.join(notes)})" if notes else "")
    else:
        detail_text = " / ".join(details) + (f" ({', '.join(notes)})" if notes else "")

    return {
        "h1": "○" if h1_ok else "×",
        "alt": "○" if alt_ok else "×",
        "charset": "○" if charset_ok else "×",
        "lang": "○" if lang_ok else "×",
        "noindex": "○" if noindex_ok else "×",
        "canonical": "○" if canonical_ok else "×",
        "severity": max_sev,
        "detail": detail_text,
    }


class TagSeoCheckerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("1280x740")
        self.records: dict[str, dict] = {}

        # 上部操作バー
        top = ttk.Frame(root, padding=8)
        top.pack(fill=tk.X)

        ttk.Label(top, text="対象フォルダ:").pack(side=tk.LEFT)
        self.dir_var = tk.StringVar()
        ttk.Entry(top, textvariable=self.dir_var, width=58).pack(side=tk.LEFT, padx=5)
        ttk.Button(top, text="参照...", command=self.browse_dir).pack(side=tk.LEFT, padx=2)
        ttk.Button(top, text="スキャン実行", command=self.scan_folder).pack(side=tk.LEFT, padx=6)
        ttk.Button(top, text="ブラウザで開く", command=self.open_in_browser).pack(side=tk.LEFT, padx=2)

        # 中央表（○ / × 一覧）
        mid = ttk.Frame(root, padding=(8, 0, 8, 6))
        mid.pack(fill=tk.BOTH, expand=True)

        cols = ("h1", "alt", "charset", "lang", "noindex", "canonical", "enc", "rel_path")
        self.tree = ttk.Treeview(mid, columns=cols, show="headings", selectmode="browse")

        headers = {
            "h1": "h1(1個)",
            "alt": "画像alt",
            "charset": "charset",
            "lang": "lang",
            "noindex": "非noindex",
            "canonical": "canonical",
            "enc": "文字コード",
            "rel_path": "ファイルパス",
        }
        widths = {
            "h1": 75,
            "alt": 75,
            "charset": 75,
            "lang": 65,
            "noindex": 85,
            "canonical": 85,
            "enc": 85,
            "rel_path": 680,
        }
        anchors = {
            "h1": "center",
            "alt": "center",
            "charset": "center",
            "lang": "center",
            "noindex": "center",
            "canonical": "center",
            "enc": "center",
            "rel_path": "w",
        }

        for col in cols:
            self.tree.heading(col, text=headers[col])
            self.tree.column(col, width=widths[col], anchor=anchors[col])

        for tag_name, style in ROW_COLORS.items():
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

        # 下部詳細パネル
        detail_box = ttk.LabelFrame(
            root,
            text="選択ファイルの指摘詳細（ダブルクリックでブラウザ表示 / noindex列は「noindex無し=○ / 有り=×」）",
            padding=8,
        )
        detail_box.pack(fill=tk.X, padx=8, pady=(0, 8))

        self.detail_var = tk.StringVar(value="フォルダを指定して「スキャン実行」を押してください。")
        ttk.Label(detail_box, textvariable=self.detail_var, wraplength=1220, justify=tk.LEFT).pack(anchor="w")

        # ステータスバー
        self.status_var = tk.StringVar(
            value="色分け: 赤=重要度高(h1/noindex) / 黄=重要度中(alt/charset) / 青=重要度低(lang/canonical) / 緑=全○"
        )
        ttk.Label(root, textvariable=self.status_var, relief=tk.SUNKEN, anchor="w").pack(fill=tk.X, padx=8, pady=(0, 6))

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

        sev_counts = {"high": 0, "mid": 0, "low": 0, "ok": 0}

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
                    parser = TagAuditParser()
                    parser.feed(html_text)
                    res = evaluate_page(parser)

                    iid = self.tree.insert(
                        "",
                        "end",
                        values=(
                            res["h1"],
                            res["alt"],
                            res["charset"],
                            res["lang"],
                            res["noindex"],
                            res["canonical"],
                            enc,
                            rel_path,
                        ),
                        tags=(res["severity"],),
                    )
                    self.records[iid] = {
                        "path": full_path,
                        "rel_path": rel_path,
                        "detail": res["detail"],
                    }
                    sev_counts[res["severity"]] += 1
                except Exception as e:
                    iid = self.tree.insert(
                        "",
                        "end",
                        values=("×", "×", "×", "×", "×", "×", "?", rel_path),
                        tags=("high",),
                    )
                    self.records[iid] = {
                        "path": full_path,
                        "rel_path": rel_path,
                        "detail": f"読込・解析エラー: {e}",
                    }
                    sev_counts["high"] += 1

        total = sum(sev_counts.values())
        self.status_var.set(
            f"スキャン完了: 全{total}件 [赤(高): {sev_counts['high']} / 黄(中): {sev_counts['mid']} / 青(低): {sev_counts['low']} / 緑(OK): {sev_counts['ok']}]"
        )
        if total > 0:
            self.detail_var.set("行をクリックすると指摘内容の詳細が表示されます。")

    def on_select_row(self, _event):
        sel = self.tree.selection()
        if not sel:
            return
        rec = self.records.get(sel[0])
        if rec:
            self.detail_var.set(f"{rec['rel_path']}  →  {rec['detail']}")

    def open_in_browser(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("案内", "一覧からHTMLファイルを選択してください。")
            return
        rec = self.records.get(sel[0])
        if rec and os.path.exists(rec["path"]):
            webbrowser.open(f"file:///{os.path.abspath(rec['path']).replace(os.sep, '/')}")


if __name__ == "__main__":
    root = tk.Tk()
    app = TagSeoCheckerApp(root)
    root.mainloop()