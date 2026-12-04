# WEBSites-SEO-Helper

![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-blue)
![Python](https://img.shields.io/badge/Python-3.x-%233776AB?logo=python&logoColor=white)
![Language](https://img.shields.io/badge/Language-Japanese-green)
![License](https://img.shields.io/badge/License-MIT-lightgrey)

WEBサイトのSEO対策補助ツールセットと、それらをまとめて起動・確認できる統合ハブ（`HUB.py` / `HUB.bat`）です。  
文字コードのUTF-8統一、HTMLタグ・メタ情報の点検、内部リンク構造の可視化・警告確認、`<link rel="canonical">` の一括挿入・更新、および `sitemap.xml`（必要に応じて `robots.txt` も）の生成までを段階的に扱えるように構成しています。

---

## ダウンロード・マニュアル

最新版アーカイブは GitHub Releases から取得できます。各ツールの詳しい操作解説はマニュアルページを参照してください。

- **最新リリース（Releases / Latest）:** https://github.com/MustangTIS/WEBSites-SEO-Helper/releases/latest
- **オンラインマニュアル:** https://mustangtis.wjg.jp/apps-manual/WEBSites-SEO-Helper/

---

## 動作環境

- **OS:** Windows 10 / Windows 11（`HUB.bat` による起動を想定。Linux / macOS 等でも `HUB.bat` を使わず Python 3 + tkinter 環境で実行可）
- **実行環境:** Python 3.x（`tkinter` 利用可能。リンクマップ可視化等で `requests`、`beautifulsoup4`、`pyvis` を使用。`HUB.bat` 経由の場合は未導入時に自動インストールを試行）
- **ブラウザ:** リンクマップHTML等の閲覧、および Hub からの Google Search Console / Bing Webmaster Tools 起動用

---

## 統合ハブ（HUB.py / HUB.bat）と影響度の目安

`HUB.bat`（Windows）または `HUB.py` を起動すると、左サイドバーから6つのツールを処理順に起動できます。カーソルを合わせると処理概要と、Bing Webmaster Tools / Google Search Console それぞれへの影響度（`◎` / `○` / `△`）が表示されます。

- **`◎`:** 特に重視・直結
- **`○`:** 有効・重要
- **`△`:** 間接・下処理

---

## 基本的な実行順序

1. **文字コードのUTF-8統一（`UTF8-Converter`）**
   - HTMLファイル等の文字コードをUTF-8へ一括変換し、`charset` 表記や文字化けの土台を整えます。
2. **HTMLタグ・見出し構造の点検（`HTML-Tag-SEO-Checker`）**
   - 見出し階層やHTMLタグ・属性・文字コード等の状態を一覧で確認し、修正が必要な箇所を洗い出します。
3. **メタ情報の点検・整理（`HTML-Meta-SEO-Checker`）**
   - `title` や `meta description` などのメタ要素を点検・整理し、検索結果での表示や情報設計を整えます。
4. **リンク構造の確認・修正（`Link-MAP-Visualizer`）**
   - リンクマップや警告レポート、サイドパネルの「リンク先・リンク元ビューア」で、重複URL・ルート混在・自己ループ・リンク切れ（404）などの不整合を確認し、HTML側のリンクや構成を修正します。
5. **Canonicalタグの挿入・更新（`Canonical-Injector`）**
   - ターゲットフォルダとベースURLを指定し、`index.html` を省略してディレクトリURL（`/`）に寄せるオプションなどを活用して正規URLをHTMLへ反映します。
6. **サイトマップの生成（`Automation-Sitemaps`）**
   - サイトをスキャンして対象URLや `Priority`・`robots除外` などを確認しながら `sitemap.xml`（必要に応じて `robots.txt` も）を出力します。

---

## 収録ツールと役割

本リポジトリは `SEO-Helper/` 配下に統合ハブと6つのスクリプトを収録しています。

1. **UTF8-Converter**（`SEO-Helper/Scripts/UTF8-Converter.py`）
   - HTMLファイル等の文字コードをUTF-8へ一括変換・正規化し、文字化け対策や事前バックアップ等のオプションを備えた前処理ツールです。
2. **HTML-Tag-SEO-Checker**（`SEO-Helper/Scripts/HTML-Tag-SEO-Checker.py`）
   - HTMLタグや見出し構造、文字コード等のチェック結果を一覧・重要度色分けで確認するためのツールです。
3. **HTML-Meta-SEO-Checker**（`SEO-Helper/Scripts/HTML-Meta-SEO-Checker.py`）
   - `title` や `meta description` などのメタ情報を点検・整理するためのツールです。
4. **Link-MAP-Visualizer**（`SEO-Helper/Scripts/Link-MAP-Visualizer.py`）
   - サイト内のリンク構造の可視化（自己ループの緑色ノード表示・矢印非表示、通常エッジの青系統一）、ルート（`/`）と `index.html`（や `top.cgi`・`start.htm` などのトップ相当ファイル）の混在・重複検知、リンク切れ（404）警告、およびノード選択時の「リンク先・リンク元ビューア」（内部リンク先/元・外部リンクの折りたたみ表示、警告理由表示）を確認するためのツールです。出力先指定時はHTMLと同じ階層に `lib/` フォルダを出力します。
5. **Canonical-Injector**（`SEO-Helper/Scripts/Canonical-Injector.py`）
   - 対象フォルダ内のHTMLファイルに対して `<link rel="canonical">` を再帰的に一括挿入・更新するツールです（`index.html` を省略してディレクトリURL（`/`）に寄せるオプション対応）。
6. **Automation-Sitemaps**（`SEO-Helper/Scripts/Automation-Sitemaps.py`）
   - 対象URLをスキャンしてディレクトリ階層ツリーを表示し、URLごとの登録対象・ `Priority`・`robots除外` などを調整しながら `sitemap.xml`（必要に応じて `robots.txt` も）を生成するツールです。

---

## ディレクトリ構成

```text
WEBSites-SEO-Helper/
├─ SEO-Helper/
│  ├─ HUB.py
│  ├─ HUB.bat
│  ├─ README.txt
│  └─ Scripts/
│     ├─ UTF8-Converter.py
│     ├─ HTML-Tag-SEO-Checker.py
│     ├─ HTML-Meta-SEO-Checker.py
│     ├─ Link-MAP-Visualizer.py
│     ├─ Canonical-Injector.py
│     └─ Automation-Sitemaps.py
├─ LICENSE
└─ README.md

```

---

## 使い方・詳細

各ツールの具体的な操作方法やオプション、注意点、更新履歴については、`SEO-Helper/README.txt` および [オンラインマニュアル](https://mustangtis.wjg.jp/apps-manual/WEBSites-SEO-Helper/) を参照してください。

---

## ライセンス

MIT License（詳細は `LICENSE` ファイルを参照してください）。