from pathlib import Path
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox, ttk
import webbrowser


BASE_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = BASE_DIR / "Scripts"

SEARCH_CONSOLE_URL = "https://search.google.com/search-console"
BING_WEBMASTER_URL = "https://www.bing.com/webmasters"


TOOLS = [
    {
        "id": "01",
        "name": "01. UTF8-Converter",
        "filename": "UTF8-Converter.py",
        "summary": (
            "HTMLファイル等の文字コードをUTF-8へ一括変換し、charset表記や文字化けの土台を整えます。"
            "旧サイトや混在エンコーディングのHTMLを後続の解析・編集ツールに安全に渡すための前処理として使います。"
        ),
        "bing": "△",
        "gsc": "△",
        "bing_note": "文字コードの不統一や文字化けがあるとメタ要素やHTML構造の読み取りが不安定になりやすいため、下準備として有効。",
        "gsc_note": "UTF-8統一によりクロール後のパース安定性を高める間接効果がある。検索評価そのものより前提環境の整備が主目的。",
    },
    {
        "id": "02",
        "name": "02. HTML-Tag-SEO-Checker",
        "filename": "HTML-Tag-SEO-Checker.py",
        "summary": (
            "見出し階層やHTMLタグの記述・構造を点検し、SEOやマークアップ観点での不備や警告を洗い出します。"
            "HTMLの骨格を早めに整えることで、後工程のメタ確認やリンク解析の精度も上げやすくなります。"
        ),
        "bing": "○",
        "gsc": "△",
        "bing_note": "Bing側はタグやHTML記述面の指摘・警告がシビアになりやすいため、事前にタグ構造を確認・是正しておくメリットが大きい。",
        "gsc_note": "Google側はページ全体の文脈や構造を総合的に見る傾向が強く、タグの細部チェックは間接的な補助として機能。",
    },
    {
        "id": "03",
        "name": "03. HTML-Meta-SEO-Checker",
        "filename": "HTML-Meta-SEO-Checker.py",
        "summary": (
            "titleやmeta descriptionなどのメタ情報を点検・整理し、ページごとの検索表示や情報設計を揃えます。"
            "検索結果での見え方やページ内容の要約精度に直結する重要工程です。"
        ),
        "bing": "◎",
        "gsc": "○",
        "bing_note": "Bingはメタタイトルの文字数制限やメタ情報の扱いに特に厳しく出やすいため、最優先クラスで効いてくる。",
        "gsc_note": "検索結果のタイトル・スニペット生成やクリック率・評価の整理に直結する重要な要素。",
    },
    {
        "id": "04",
        "name": "04. Link-MAP-Visualizer",
        "filename": "Link-MAP-Visualizer.py",
        "summary": (
            "サイト内の内部リンク構造・外部リンク・自己ループ・404などのエラーや、ルート/既定ファイルの混在・重複を可視化します。"
            "リンクのつながりや構造上のムダを視覚的に把握し、修正箇所を特定しやすくなります。"
        ),
        "bing": "○",
        "gsc": "◎",
        "bing_note": "内部リンクのたどりやすさやリンク切れ・重複パスの把握に役立ち、サイト健全性の確認に有効。",
        "gsc_note": "クロール導線や内部リンク構造・重複URLの整理はGoogle側の巡回・評価構造と結びつきが強いため特に重要。",
    },
    {
        "id": "05",
        "name": "05. Canonical-Injector",
        "filename": "Canonical-Injector.py",
        "summary": (
            "重複しやすいURLや正規化すべきページに対して canonical タグの挿入・整理を行います。"
            "URLのバリエーションが増えやすいサイトで、評価の分散を防ぐために使います。"
        ),
        "bing": "○",
        "gsc": "◎",
        "bing_note": "正規URLの意図を伝えることで、重複ページの扱いやインデックス整理を助ける。",
        "gsc_note": "重複コンテンツ・正規URLの統合はGoogle Search Console運用で特に重視されるポイントのひとつ。",
    },
    {
        "id": "06",
        "name": "06. Automation-Sitemaps",
        "filename": "Automation-Sitemaps.py",
        "summary": (
            "サイト内の構成をもとにサイトマップ（sitemap.xml）を自動生成・更新します。"
            "更新したページや対象URLを漏れなく伝え、検索エンジン側の巡回・登録をスムーズにします。"
        ),
        "bing": "○",
        "gsc": "◎",
        "bing_note": "Bing Webmaster Toolsへのサイトマップ登録・更新反映に利用でき、巡回管理のベースになる。",
        "gsc_note": "Search Consoleでのサイトマップ送信・インデックス状況把握と相性が良く、運用面での効果がわかりやすい。",
    },
]


class SEOHelperHub:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("SEO-Helper Hub")
        self.root.geometry("920x620")
        self.root.minsize(800, 540)

        self._selected_tool: dict | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        outer = ttk.Frame(self.root, padding=14)
        outer.pack(fill=tk.BOTH, expand=True)

        # 上部：検索エンジン管理ツールへのクイックリンク
        top_bar = ttk.Labelframe(outer, text="検索エンジン管理ツール", padding=10)
        top_bar.pack(fill=tk.X, pady=(0, 12))

        ttk.Button(
            top_bar,
            text="Google Search Console を開く",
            command=lambda: webbrowser.open(SEARCH_CONSOLE_URL),
        ).pack(side=tk.LEFT, padx=(0, 8))

        ttk.Button(
            top_bar,
            text="Bing Webmaster Tools を開く",
            command=lambda: webbrowser.open(BING_WEBMASTER_URL),
        ).pack(side=tk.LEFT, padx=(0, 14))

        ttk.Label(
            top_bar,
            text="凡例:  ◎ = 特に重視・直結   ○ = 有効・重要   △ = 間接・下処理",
            foreground="#444444",
        ).pack(side=tk.LEFT, fill=tk.X, expand=True)

        # メイン領域：左サイドバー（ツール一覧）＋ 右詳細ペイン
        body = ttk.Frame(outer)
        body.pack(fill=tk.BOTH, expand=True)

        sidebar = ttk.Labelframe(body, text="ツール一覧（処理順）", padding=10, width=250)
        sidebar.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 12))
        sidebar.pack_propagate(False)

        detail = ttk.Labelframe(body, text="ツール詳細・影響度ガイド", padding=16)
        detail.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.title_var = tk.StringVar(
            value="ツールにカーソルを合わせるか、クリックしてください"
        )
        self.file_var = tk.StringVar(value="")
        self.summary_var = tk.StringVar(
            value=(
                "左のサイドバーから各スクリプトを起動できます。"
                "カーソルを合わせると、処理内容と Bing Webmaster / Google Search Console への影響度が表示されます。"
            )
        )
        self.bing_badge_var = tk.StringVar(value="Bing Webmaster Tools : -")
        self.bing_note_var = tk.StringVar(value="")
        self.gsc_badge_var = tk.StringVar(value="Google Search Console : -")
        self.gsc_note_var = tk.StringVar(value="")
        self.status_var = tk.StringVar(value=f"Scripts フォルダ: {SCRIPTS_DIR}")

        ttk.Label(
            detail,
            textvariable=self.title_var,
            font=("", 14, "bold"),
        ).pack(anchor=tk.W, pady=(0, 2))

        ttk.Label(
            detail,
            textvariable=self.file_var,
            foreground="#666666",
        ).pack(anchor=tk.W, pady=(0, 14))

        ttk.Label(
            detail,
            text="処理内容・役割",
            font=("", 10, "bold"),
        ).pack(anchor=tk.W)
        ttk.Label(
            detail,
            textvariable=self.summary_var,
            wraplength=560,
            justify=tk.LEFT,
        ).pack(anchor=tk.W, pady=(4, 16))

        # Bing 影響度カード
        bing_box = ttk.Labelframe(detail, text="Bing Webmaster Tools への影響", padding=10)
        bing_box.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(
            bing_box,
            textvariable=self.bing_badge_var,
            font=("", 11, "bold"),
        ).pack(anchor=tk.W, pady=(0, 4))
        ttk.Label(
            bing_box,
            textvariable=self.bing_note_var,
            wraplength=540,
            justify=tk.LEFT,
            foreground="#333333",
        ).pack(anchor=tk.W)

        # Google Search Console 影響度カード
        gsc_box = ttk.Labelframe(detail, text="Google Search Console への影響", padding=10)
        gsc_box.pack(fill=tk.X, pady=(0, 16))

        ttk.Label(
            gsc_box,
            textvariable=self.gsc_badge_var,
            font=("", 11, "bold"),
        ).pack(anchor=tk.W, pady=(0, 4))
        ttk.Label(
            gsc_box,
            textvariable=self.gsc_note_var,
            wraplength=540,
            justify=tk.LEFT,
            foreground="#333333",
        ).pack(anchor=tk.W)

        self.launch_btn = ttk.Button(
            detail,
            text="選択中のツールを起動",
            state=tk.DISABLED,
            command=self._launch_selected,
        )
        self.launch_btn.pack(anchor=tk.W, ipadx=12, ipady=5)

        # サイドバーのボタン生成
        for tool in TOOLS:
            btn = ttk.Button(
                sidebar,
                text=tool["name"],
                command=lambda t=tool: self.launch_tool(t),
            )
            btn.pack(fill=tk.X, pady=4, ipady=4)

            def handle_enter(_event, t=tool):
                self._selected_tool = t
                self.update_preview(t)
                self.launch_btn.configure(state=tk.NORMAL)

            btn.bind("<Enter>", handle_enter)

        # 下部ステータス
        ttk.Separator(outer, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=(12, 6))
        ttk.Label(
            outer,
            textvariable=self.status_var,
            foreground="#555555",
        ).pack(anchor=tk.W)

    def update_preview(self, tool: dict) -> None:
        self.title_var.set(tool["name"])
        self.file_var.set(f"Scripts/{tool['filename']}")
        self.summary_var.set(tool["summary"])
        self.bing_badge_var.set(f"影響度: {tool['bing']}")
        self.bing_note_var.set(tool["bing_note"])
        self.gsc_badge_var.set(f"影響度: {tool['gsc']}")
        self.gsc_note_var.set(tool["gsc_note"])

    def _launch_selected(self) -> None:
        if self._selected_tool:
            self.launch_tool(self._selected_tool)

    def launch_tool(self, tool: dict) -> None:
        self._selected_tool = tool
        self.update_preview(tool)
        self.launch_btn.configure(state=tk.NORMAL)

        script_path = SCRIPTS_DIR / tool["filename"]
        if not script_path.exists():
            messagebox.showerror(
                "スクリプトが見つかりません",
                f"次のファイルが見つかりません:\n{script_path}",
            )
            self.status_var.set(f"エラー: {tool['filename']} が見つかりません")
            return

        try:
            subprocess.Popen(
                [sys.executable, str(script_path)],
                cwd=str(SCRIPTS_DIR),
            )
            self.status_var.set(f"起動しました: {tool['filename']}")
        except Exception as exc:
            messagebox.showerror(
                "起動エラー",
                f"{tool['filename']} の起動中にエラーが発生しました:\n{exc}",
            )
            self.status_var.set(f"起動失敗: {tool['filename']}")


def main() -> None:
    root = tk.Tk()
    app = SEOHelperHub(root)
    root.mainloop()


if __name__ == "__main__":
    main()