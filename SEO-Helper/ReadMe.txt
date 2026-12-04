======================================================================
  SEO-Helper（統合ハブ＆HTML/SEO支援ツール群）
======================================================================
  【パッケージ名】 SEO-Helper
  【著  作  者】 Mustang (MustangTIS)
  【種      別】 フリーウェア
  【動作環境】 Python 3.x (tkinter)
               Windows 10 / 11（Linux / macOS 等でも HUB.bat を使わず
               Python 3 + tkinter 環境で実行可）
               ※ HUB.bat は Windows 環境向けの起動ランチャーです
======================================================================

1. 概要
----------------------------------------------------------------------
本パッケージは、Webサイトの文字コード統一、HTMLタグ・メタ情報の点検、
内部リンク構造の可視化、canonicalタグの挿入・更新、サイトマップ生成までを
段階的に進めるためのデスクトップツール群と、それらをまとめて起動・案内する
統合ランチャー（HUB.py / HUB.bat）です。

「01」から「06」までの処理順に沿って作業を進めることで、ローカルHTML資産の
整備から検索エンジン向け構造の確認・出力までをスムーズに行えます。

あわせて Hub 上から Google Search Console および Bing Webmaster Tools へ
アクセスでき、各ツールがどちらの検索エンジン管理・評価面でどの程度効くかの
目安を「◎ / ○ / △」で確認できます。

  凡例:
    ◎ = 特に重視・直結
    ○ = 有効・重要
    △ = 間接・下処理


2. フォルダ構成
----------------------------------------------------------------------
SEO-Helper/
  ├─ HUB.py                      統合ハブGUI（サイドバー一覧・影響度表示・起動）
  ├─ HUB.bat                     Windows向け起動バッチ（ライブラリ自動確認・導入）
  ├─ README.txt                  本ドキュメント
  └─ Scripts/
       ├─ UTF8-Converter.py            01. 文字コードUTF-8一括変換・正規化
       ├─ HTML-Tag-SEO-Checker.py      02. HTMLタグ・見出し構造のSEOチェック
       ├─ HTML-Meta-SEO-Checker.py     03. title / meta 等メタ情報の点検
       ├─ Link-MAP-Visualizer.py       04. 内部リンク構造可視化・重複/404診断
       ├─ Canonical-Injector.py        05. canonicalタグ一括挿入・更新
       └─ Automation-Sitemaps.py       06. sitemap.xml / robots.txt 生成


3. ツール一覧と検索エンジン影響度の目安
----------------------------------------------------------------------
[01] UTF8-Converter (Scripts/UTF8-Converter.py)
  ・概要: HTMLファイル等の文字コードをUTF-8へ一括変換・正規化し、
          charset表記や文字化けの土台を整えます。文字化け救済や
          事前バックアップ等のオプションを備えた前処理ツールです。
  ・Bing Webmaster Tools : △（文字コード不統一による読み取り不安定の防止）
  ・Google Search Console: △（パース安定性の確保・前提環境の整備）

[02] HTML-Tag-SEO-Checker (Scripts/HTML-Tag-SEO-Checker.py)
  ・概要: 見出し階層やHTMLタグの記述・構造を点検し、SEOやマークアップ
          観点での不備や警告を確認・整理します。
  ・Bing Webmaster Tools : ○（タグやHTML記述面の指摘・警告に備えやすい）
  ・Google Search Console: △（ページ全体の文脈・構造整理の間接補助）

[03] HTML-Meta-SEO-Checker (Scripts/HTML-Meta-SEO-Checker.py)
  ・概要: title や meta description などのメタ情報を点検・整理し、
          検索結果での見え方やページ内容の要約設計を整えます。
  ・Bing Webmaster Tools : ◎（メタタイトル文字数やメタ要素の扱いに直結）
  ・Google Search Console: ○（検索表示タイトル・スニペットや評価の整理に有効）

[04] Link-MAP-Visualizer (Scripts/Link-MAP-Visualizer.py)
  ・概要: 指定URL以下の内部リンク構造・外部リンク・自己ループ・
          HTTP/接続エラー（404等）、同一ディレクトリ内でのルート(/)と
          既定ドキュメント名(index, default, home, top, main, start等)の
          混在・トップ相当ファイル名の重複を可視化・診断します。
  ・Bing Webmaster Tools : ○（内部リンク導線・リンク切れ・重複パスの把握）
  ・Google Search Console: ◎（クロール導線・内部リンク構造・重複整理に強く関連）

[05] Canonical-Injector (Scripts/Canonical-Injector.py)
  ・概要: ローカルの複数HTMLファイルに対して、正規URLを指定する
          canonicalタグを再帰的に一括挿入・更新します。
          末尾の index.html を省略してディレクトリURL(/)に寄せる
          オプション（初期ON）にも対応しています。
  ・Bing Webmaster Tools : ○（正規URLの意図伝達・重複ページの整理補助）
  ・Google Search Console: ◎（重複URLの正規化・評価集約で特に重要）

[06] Automation-Sitemaps (Scripts/Automation-Sitemaps.py)
  ・概要: 指定URLをクロールしてディレクトリ階層を反映したツリーを表示し、
          登録ON/OFF・Priority(0.0〜1.0)・robots.txt除外をGUI上で調整して
          「sitemap.xml」および必要に応じて「robots.txt」を出力します。
  ・Bing Webmaster Tools : ○（サイトマップ登録・更新反映のベース）
  ・Google Search Console: ◎（サイトマップ送信・インデックス状況管理と好相性）


4. 主な機能（各ツール詳細）
----------------------------------------------------------------------
■ HUB.py / HUB.bat
  ・Google Search Console / Bing Webmaster Tools へのワンクリック起動
  ・左サイドバーに6ツールを処理順で配置
  ・マウスオーバーまたはクリックで概要と Bing / Google 別の影響度
    （◎ / ○ / △）および解説を表示
  ・HUB.bat 実行時に Python 環境と主要ライブラリ（requests,
    beautifulsoup4, pyvis）を確認し、未導入時は自動インストールを試行

■ 01. UTF8-Converter.py
  ・対象フォルダ配下のHTMLファイル等をスキャンし、UTF-8へ一括変換
  ・HTML内の文字コード指定（charset）の整合や文字化け対策に対応
  ・実行前のバックアップ作成や確認（ドライラン）等、安全に作業を進める機能

■ 02. HTML-Tag-SEO-Checker.py
  ・見出しタグや主要HTMLタグの記述状態・構造上の注意点をチェック
  ・修正や見直しが必要な箇所を一覧・ログで確認

■ 03. HTML-Meta-SEO-Checker.py
  ・<title> や <meta name="description"> 等の設定状況・文字数や過不足を点検
  ・ページごとのメタ情報整備を効率化

■ 04. Link-MAP-Visualizer.py
  ・指定URL以下の内部リンク自動巡回（同一ドメイン・ルートスキーム統一／
    クエリパラメータ正規化／最大ページ数上限設定）
  ・HTTPエラー・接続エラーの検知（赤色ひし形ノード）
  ・ルート(/)と既定ドキュメント候補の混在、トップ相当ファイル名同士の
    重複検知（黄色三角ノード＋対象URLごとの理由生成＋警告レポート）
  ・自己ループの整理（矢印非表示・緑色ノード＋専用ラベル/注記、
    通常エッジは青系統一）
  ・相互リンクの1本化と両方向矢印・緑色強調表示
  ・pyvis によるインタラクティブHTMLマップ出力とブラウザ自動起動
    （出力先指定時はHTMLと同じ階層に lib/ フォルダを出力）
  ・生成HTMLへのノード検索バー組込み（ファイル/パス検索・次へジャンプ・
    非該当ノード減衰・クリア）
  ・ノードクリック時の「リンク先・リンク元ビューア」サイドパネル表示
    （ステータス・自己ループ・重複/混在理由・相互バッジ、
     「リンク先 [内部]」「リンク元 [内部]」「外部リンク」の折りたたみ、
     内部リンククリックでのフォーカス移動、外部リンク別タブ起動）

■ 05. Canonical-Injector.py
  ・フォルダ選択ダイアログによるターゲットディレクトリの指定
  ・配下HTMLファイルの再帰的自動スキャン
  ・末尾 index.html を省略してディレクトリURL(/)に寄せるオプション（初期ON）
  ・既存 canonical タグの置換、未設定時は </head> 直前に自動追加
  ・変更があったファイルのみ上書き保存し、ログを逐次表示

■ 06. Automation-Sitemaps.py
  ・指定URL以下の自動クロール（同一オリジン・上限件数指定／0で無制限）
  ・深いサブ階層にも対応したディレクトリ・ページツリー表示
  ・ルートURL末尾スラッシュ正規化やXMLエスケープ対応
  ・ルート Priority 1.0、サブディレクトリ index.html / index.htm 初期
    Priority 0.7、その他一般ページ 0.6 の自動設定
  ・ツリー列ダブルクリックによる「登録」切替、「Priority(0.0〜1.0)」変更、
    「robots除外」指定
  ・保存したXMLファイル名／URLに追従する「Sitemap:」行を含む
    robots.txt 出力（「robots.txt も出力する」ON時、初期OFF）
  ・robots除外指定時に登録を自動解除する「登録と連動する」（初期ON）


5. 使い方
----------------------------------------------------------------------
【統合ハブから使う場合】
1. Windows 環境の場合は、SEO-Helper フォルダ内の「HUB.bat」をダブルクリック
   します（Linux / macOS 等ではターミナルから「python3 HUB.py」を実行）。
2. HUB.bat 経由の場合は、必要に応じてライブラリ確認・導入が行われたあと、
   「SEO-Helper Hub」ウィンドウが開きます。
3. 画面上部のボタンから Google Search Console / Bing Webmaster Tools を
   開くことができます。
4. 左サイドバーのツールにカーソルを合わせると概要と影響度が表示され、
   クリックすると該当スクリプトが起動します。

【各スクリプトを個別に使う場合】
1. Python 3.x（tkinter 利用可能）環境で各 .py スクリプトを実行します。
2. 各ツールの画面指示に従って対象URLや対象フォルダ、出力先を指定し、
   処理を実行してください。
   ※ Link-MAP-Visualizer で出力先を指定した場合、生成される HTML と
      同じフォルダに「lib/」フォルダが出力されます。HTML を移動・配置
      する際は「lib/」フォルダもセットで扱ってください。


6. 依存ライブラリ
----------------------------------------------------------------------
・HUB.py / Canonical-Injector.py / Automation-Sitemaps.py:
  Python 標準ライブラリ（tkinter 等）のみで動作します。
・Link-MAP-Visualizer.py（および通信・HTML解析を伴うスクリプト）:
  以下の外部ライブラリを使用します。

  pip install requests beautifulsoup4 pyvis

  ※ HUB.bat 経由で起動する場合は未導入時に自動インストールを試みます。


7. 免責事項・注意事項
----------------------------------------------------------------------
・本ソフトウェアを使用したことによって生じたすべての損害・トラブルに
  ついて、作者は一切の責任を負いません。自己責任においてご利用ください。
・ファイルを直接書き換えるツール（UTF8-Converter、Canonical-Injector 等）を
  使用する際は、実行前に必ずバックアップを取ることをおすすめします。
・サイト運用方針やサーバー設定に合わせて、index.html の扱いや
  canonical / robots.txt / sitemap.xml の出力内容を確認してください。
・予告なく仕様の変更や配布の停止を行う場合があります。


8. 更新履歴
----------------------------------------------------------------------
v2.0.0  独立開発（1.x系）していた各ツールを Scripts/ 配下に統合し、
        影響度（◎/○/△）表示付き統合ハブ（HUB.py）、Windows向け起動
        バッチ（HUB.bat）、UTF-8変換・タグ/メタSEOチェッカーを追加。