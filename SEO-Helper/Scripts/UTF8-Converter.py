from datetime import datetime
from pathlib import Path
import queue
import re
import shutil
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

DEFAULT_EXTENSIONS = {
    ".html", ".htm", ".css", ".js", ".mjs",
    ".xml", ".json", ".txt", ".csv", ".svg", ".md"
}

EXCLUDE_DIRS = {".git", "node_modules", "__pycache__"}

CHARSET_PATTERN = re.compile(
    r"(charset\s*=\s*[\"']?)(?:shift_jis|shift-jis|x-sjis|cp932|windows-31j)([\"']?)",
    re.IGNORECASE,
)

TITLE_PATTERN = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)

# 日本語（ひらがな・カタカナ・漢字・全角句読点等）
JAPANESE_CHAR_PATTERN = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uff00-\uff60]")
# 誤デコードでよく現れる制御文字・不自然な記号の簡易チェック用
WEIRD_CTRL_PATTERN = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def is_excluded(path: Path, backup_root: Path | None) -> bool:
    if any(part in EXCLUDE_DIRS for part in path.parts):
        return True
    if backup_root is not None:
        try:
            path.relative_to(backup_root)
            return True
        except ValueError:
            pass
    return False


def make_backup_root(target_dir: Path, custom_backup: str) -> Path:
    custom = custom_backup.strip()
    if custom:
        return Path(custom)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return target_dir.parent / f"backup_{target_dir.name}_{timestamp}"


def backup_original(file_path: Path, target_dir: Path, backup_root: Path) -> Path:
    rel_path = file_path.relative_to(target_dir)
    dest_path = backup_root / rel_path
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    if not dest_path.exists():
        shutil.copyfile(file_path, dest_path)
    return dest_path


def update_charset_if_html(file_path: Path, text: str) -> tuple[str, bool]:
    if file_path.suffix.lower() not in {".html", ".htm"}:
        return text, False
    new_text, count = CHARSET_PATTERN.subn(r"\g<1>utf-8\g<2>", text)
    return new_text, count > 0


def count_japanese_chars(text: str) -> int:
    return len(JAPANESE_CHAR_PATTERN.findall(text))


def extract_preview(text: str) -> str:
    m = TITLE_PATTERN.search(text)
    if m:
        title = re.sub(r"\s+", " ", m.group(1)).strip()
        if title:
            return f"title={title[:40]}"
    plain = re.sub(r"<[^>]+>", " ", text)
    plain = re.sub(r"\s+", " ", plain).strip()
    return f"head={plain[:40]}"


def try_rescue_mojibake(text: str) -> tuple[str | None, str]:
    """
    UTF-8 として読める文字列に対し、逆エンコード→UTF-8デコードを試して
    文字化けが改善するか調べる。
    """
    before_jp = count_japanese_chars(text)

    # よく起きる順：CP932誤解釈保存 / Latin-1誤解釈保存
    candidates = [
        ("cp932->utf-8", "cp932"),
        ("latin1->utf-8", "latin-1"),
    ]

    for label, enc in candidates:
        try:
            recovered = text.encode(enc).decode("utf-8")
        except UnicodeError:
            continue

        if recovered == text:
            continue

        if "\ufffd" in recovered or WEIRD_CTRL_PATTERN.search(recovered):
            continue

        after_jp = count_japanese_chars(recovered)
        # 日本語文字が実際に増えているか、または元がほぼ日本語ゼロで復元後に日本語が出るケースを採用
        if after_jp > before_jp or (before_jp == 0 and after_jp >= 2):
            return recovered, label

    return None, ""


def write_output(
    file_path: Path,
    text: str,
    target_dir: Path,
    backup_root: Path,
    make_backup: bool,
) -> None:
    if make_backup:
        backup_original(file_path, target_dir, backup_root)
    file_path.write_text(text, encoding="utf-8", newline="")


def detect_and_convert(
    file_path: Path,
    target_dir: Path,
    backup_root: Path,
    dry_run: bool,
    make_backup: bool,
    update_charset: bool,
    rescue_mojibake: bool,
) -> str:
    raw = file_path.read_bytes()

    if len(raw) == 0:
        return "SKIP_EMPTY"

    if raw.startswith(b"\xef\xbb\xbf"):
        return "SKIP_UTF8_BOM"

    try:
        utf8_text = raw.decode("utf-8")
        rescued_text, rescue_label = (None, "")
        if rescue_mojibake:
            rescued_text, rescue_label = try_rescue_mojibake(utf8_text)

        target_text = rescued_text if rescued_text is not None else utf8_text
        charset_changed = False
        if update_charset:
            target_text, charset_changed = update_charset_if_html(file_path, target_text)

        if rescued_text is not None:
            suffix = " + META_CHARSET" if charset_changed else ""
            preview = f" [{extract_preview(target_text)}]" if dry_run else ""
            if dry_run:
                return f"WOULD_RESCUE ({rescue_label}{suffix}){preview}"
            write_output(file_path, target_text, target_dir, backup_root, make_backup)
            return f"RESCUED ({rescue_label}{suffix})"

        if charset_changed:
            if dry_run:
                return "WOULD_UPDATE_CHARSET (UTF-8)"
            write_output(file_path, target_text, target_dir, backup_root, make_backup)
            return "UPDATED_CHARSET (UTF-8)"

        return "SKIP_UTF8"
    except UnicodeDecodeError:
        pass

    try:
        text = raw.decode("cp932")
    except UnicodeDecodeError as e:
        return f"ERR_DECODE ({e.reason})"

    charset_changed = False
    if update_charset:
        text, charset_changed = update_charset_if_html(file_path, text)

    suffix_note = " + META_CHARSET" if charset_changed else ""

    if dry_run:
        return f"WOULD_CONVERT (CP932 -> UTF-8{suffix_note})"

    write_output(file_path, text, target_dir, backup_root, make_backup)
    return f"CONVERTED (CP932 -> UTF-8{suffix_note})"


class ConverterApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("CP932 → UTF-8 一括変換ツール")
        self.geometry("820x580")
        self.minsize(680, 480)

        self.log_queue: queue.Queue[str] = queue.Queue()
        self.worker_thread: threading.Thread | None = None

        self.target_var = tk.StringVar()
        self.backup_var = tk.StringVar()
        self.dry_run_var = tk.BooleanVar(value=True)
        self.make_backup_var = tk.BooleanVar(value=True)
        self.update_charset_var = tk.BooleanVar(value=True)
        self.rescue_mojibake_var = tk.BooleanVar(value=True)
        self.show_skipped_var = tk.BooleanVar(value=False)

        self._build_ui()
        self.after(100, self._poll_log_queue)

    def _build_ui(self) -> None:
        pad = {"padx": 10, "pady": 6}

        folder_frame = ttk.LabelFrame(self, text="フォルダ指定", padding=8)
        folder_frame.pack(fill="x", **pad)
        folder_frame.columnconfigure(1, weight=1)

        ttk.Label(folder_frame, text="対象フォルダ:").grid(row=0, column=0, sticky="w", padx=(0, 6))
        ttk.Entry(folder_frame, textvariable=self.target_var).grid(row=0, column=1, sticky="ew", padx=(0, 6))
        ttk.Button(folder_frame, text="参照...", command=self._choose_target_dir).grid(row=0, column=2)

        ttk.Label(folder_frame, text="バックアップ先:").grid(row=1, column=0, sticky="w", padx=(0, 6), pady=(6, 0))
        ttk.Entry(folder_frame, textvariable=self.backup_var).grid(row=1, column=1, sticky="ew", padx=(0, 6), pady=(6, 0))
        ttk.Button(folder_frame, text="参照...", command=self._choose_backup_dir).grid(row=1, column=2, pady=(6, 0))

        ttk.Label(
            folder_frame,
            text="※バックアップ先が空欄の場合は、対象フォルダの親ディレクトリに「backup_フォルダ名_日時」を構造維持で作成します。",
            foreground="#555555",
        ).grid(row=2, column=0, columnspan=3, sticky="w", pady=(4, 0))

        opt_frame = ttk.LabelFrame(self, text="変換オプション", padding=8)
        opt_frame.pack(fill="x", **pad)

        ttk.Checkbutton(
            opt_frame,
            text="ドライラン（書き換え・バックアップを行わず対象のみ確認）",
            variable=self.dry_run_var,
        ).grid(row=0, column=0, sticky="w", padx=(0, 16))

        ttk.Checkbutton(
            opt_frame,
            text="変更対象のみバックアップする",
            variable=self.make_backup_var,
        ).grid(row=0, column=1, sticky="w")

        ttk.Checkbutton(
            opt_frame,
            text="HTML内の charset を utf-8 に書き換える",
            variable=self.update_charset_var,
        ).grid(row=1, column=0, sticky="w", padx=(0, 16), pady=(4, 0))

        ttk.Checkbutton(
            opt_frame,
            text="誤デコード保存された文字化けの救済を試す",
            variable=self.rescue_mojibake_var,
        ).grid(row=1, column=1, sticky="w", pady=(4, 0))

        ttk.Checkbutton(
            opt_frame,
            text="SKIP系もログに表示する",
            variable=self.show_skipped_var,
        ).grid(row=2, column=0, sticky="w", pady=(4, 0))

        btn_frame = ttk.Frame(self, padding=(10, 2, 10, 2))
        btn_frame.pack(fill="x")

        self.run_btn = ttk.Button(btn_frame, text="実行", command=self._start_process)
        self.run_btn.pack(side="left")

        ttk.Button(btn_frame, text="ログクリア", command=self._clear_log).pack(side="left", padx=(8, 0))

        self.status_label = ttk.Label(btn_frame, text="待機中")
        self.status_label.pack(side="right")

        log_frame = ttk.LabelFrame(self, text="実行ログ", padding=6)
        log_frame.pack(fill="both", expand=True, **pad)

        self.log_text = scrolledtext.ScrolledText(log_frame, wrap=tk.WORD, font=("Consolas", 9))
        self.log_text.pack(fill="both", expand=True)

    def _choose_target_dir(self) -> None:
        selected = filedialog.askdirectory(title="変換対象のフォルダを選択")
        if selected:
            self.target_var.set(selected)

    def _choose_backup_dir(self) -> None:
        selected = filedialog.askdirectory(title="バックアップ先フォルダを選択（任意）")
        if selected:
            self.backup_var.set(selected)

    def _clear_log(self) -> None:
        self.log_text.delete("1.0", tk.END)

    def _append_log(self, message: str) -> None:
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)

    def _poll_log_queue(self) -> None:
        try:
            while True:
                msg = self.log_queue.get_nowait()
                if msg == "__DONE__":
                    self.run_btn.state(["!disabled"])
                    self.status_label.config(text="完了")
                elif msg.startswith("__STATUS__"):
                    self.status_label.config(text=msg[len("__STATUS__"):])
                else:
                    self._append_log(msg)
        except queue.Empty:
            pass
        self.after(100, self._poll_log_queue)

    def _start_process(self) -> None:
        if self.worker_thread and self.worker_thread.is_alive():
            return

        target_str = self.target_var.get().strip()
        if not target_str:
            messagebox.showwarning("入力不足", "対象フォルダを指定してください。")
            return

        target_dir = Path(target_str)
        if not target_dir.exists() or not target_dir.is_dir():
            messagebox.showerror("エラー", f"フォルダが見つかりません:\n{target_dir}")
            return

        dry_run = self.dry_run_var.get()
        if not dry_run:
            ok = messagebox.askyesno(
                "実行確認",
                "ドライランがOFFになっています。\n対象ファイルを実際に書き換えますがよろしいですか？",
            )
            if not ok:
                return

        self.run_btn.state(["disabled"])
        self.log_queue.put("__STATUS__処理中...")
        self.log_queue.put(f"=== 開始: {target_dir} (DRY_RUN={dry_run}) ===")

        options = {
            "target_dir": target_dir,
            "custom_backup": self.backup_var.get(),
            "dry_run": dry_run,
            "make_backup": self.make_backup_var.get(),
            "update_charset": self.update_charset_var.get(),
            "rescue_mojibake": self.rescue_mojibake_var.get(),
            "show_skipped": self.show_skipped_var.get(),
        }

        self.worker_thread = threading.Thread(target=self._run_worker, args=(options,), daemon=True)
        self.worker_thread.start()

    def _run_worker(self, opts: dict) -> None:
        target_dir: Path = opts["target_dir"]
        backup_root = make_backup_root(target_dir, opts["custom_backup"])
        counts: dict[str, int] = {}

        try:
            for path in target_dir.rglob("*"):
                if not path.is_file() or is_excluded(path, backup_root):
                    continue
                if path.suffix.lower() not in DEFAULT_EXTENSIONS:
                    continue

                try:
                    status = detect_and_convert(
                        file_path=path,
                        target_dir=target_dir,
                        backup_root=backup_root,
                        dry_run=opts["dry_run"],
                        make_backup=opts["make_backup"],
                        update_charset=opts["update_charset"],
                        rescue_mojibake=opts["rescue_mojibake"],
                    )
                except PermissionError as exc:
                    status = f"ERR_PERMISSION ({exc.strerror or 'Permission denied'})"
                except OSError as exc:
                    status = f"ERR_OS ({exc.strerror or exc})"

                counts[status] = counts.get(status, 0) + 1

                if not status.startswith("SKIP_") or opts["show_skipped"]:
                    self.log_queue.put(f"[{status}] {path}")

            self.log_queue.put("\n--- 集計 ---")
            for k, v in sorted(counts.items()):
                self.log_queue.put(f"{k}: {v}")

            changed_any = any(
                k.startswith(("CONVERTED", "RESCUED", "UPDATED_CHARSET"))
                for k in counts
            )
            if not opts["dry_run"] and opts["make_backup"]:
                if not changed_any and backup_root.exists() and not opts["custom_backup"].strip():
                    shutil.rmtree(backup_root, ignore_errors=True)
                elif changed_any:
                    self.log_queue.put(f"\nバックアップ先: {backup_root}")

        except Exception as exc:
            self.log_queue.put(f"[FATAL_ERROR] {exc}")
        finally:
            self.log_queue.put("__DONE__")


if __name__ == "__main__":
    app = ConverterApp()
    app.mainloop()