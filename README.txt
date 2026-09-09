QUADRAT — gallery canvas
========================

ファイル
  index.html          サイト本体（CSS/JS込みの1ファイル）
  build.command       ダブルクリック → 画像を取り込んで一覧を再生成
  build-manifest.py   build.command の中身（触らない）
  README.txt          このファイル
  assets/
    _originals/       フルサイズ原本を入れる場所（任意・下の階層で分類）
    works/            サイトが表示する画像（build が書き出す。手置きも可）
    works.js          自動生成の作品一覧＋色（触らない／毎回上書き）
    families.csv      自動生成の色マップ。直したい行だけ書き換えてOK
    meta.csv          任意。タイトル等の上書き（無くてよい）


■ 分類はフォルダの場所で決まる

  assets/works/<カテゴリ>/<年>/<ファイル>.jpg
  assets/works/mochimono/<1 or 2>/<ファイル>.jpg

  カテゴリ（フォルダ名）:
    postcards/        Postcards（メイン。中に年フォルダ）
    a4/              A4
    canvas/          Canvas
    digital-art/     Digital Art
    working-people/  働く人イラスト
    mochimono/1/  mochimono/2/   MOCHIMONO シリーズ（サイトでは1/2切替）
    kao/            KAO
    other/          その他

  例:
    assets/works/postcards/2023/sunrise.jpg
       → カテゴリ Postcards ／ 年 2023 ／ タイトル "Sunrise"
    assets/works/kao/kao-04.jpg
       → カテゴリ KAO ／ タイトル "Kao 04"

  ・タイトルはファイル名から自動（頭の日付 2023-03_ などは自動で除去）
  ・ファイル名に nobg / nonebg / cutout が入っていると、額装なしで浮かせて表示


■ 追加のしかた（新しいポストカードを足して公開するまで）

  1. 原本を assets/_originals/postcards/<年>/ に入れる
     （例: 2026年ぶんは _originals/postcards/2026/ 。フォルダが無ければ作る）
     ※ 他カテゴリも同様に _originals/<カテゴリ>/ へ

  2. build.command をダブルクリック
     → _originals/ の画像を長辺1000px・JPEG(q78) に変換して works/ へ
     → works/ を全スキャンして works.js を生成
     → 前回から増えたファイルに今日の日付が付き「NEW」バッジ対象になる
       （前回のNEWは自動で外れる。"N new file(s) stamped ..." と出れば成功）

  3. publish.command をダブルクリック
     → 公開用ファイルだけを _site/ に組み立てる

  4. FTPで _site/ の中身を kayo39.sakura.ne.jp/quadrat-gallery/ に上書きアップロード

  5. https://kayo39.sakura.ne.jp/quadrat-gallery/ で確認
     （新作に NEW バッジ／上のフィルターに「● New」）

  ローカル確認したいとき（任意）:
       cd ~/Desktop/deploy/quadrat-gallery
       python3 -m http.server 8000  →  http://localhost:8000

  ■ NEW バッジの仕様
    - build.command 実行時、前回の works.js に無かったファイル = 新規、として日付を記録
    - ギャラリーは「いちばん新しい日付のバッチ」にだけ NEW を表示
    - 次に追加して build すると NEW は自動でそちらへ移る
    - 追加なしで build を再実行しても NEW は消えない


■ タイトル・作家名などを付けたい（任意）

  assets/meta.csv を作る。1行=1枚。ヘッダーは固定:
     file,title,artist,year,medium,family,cutout
  file はフルパス（postcards/2023/sunrise.jpg）でもファイル名だけでも可。
  載せなかった画像も、works/ に入っていれば表示される。


■ 画像について（今回の取り込みメモ）

  ・861枚を取り込み済み（_originals 1.3GB → works 71MB、公開するのは works のみ）
  ・透過PNG（"nonebg" 等）は白背景のJPEGになる。白マット額装に載るので
    見た目は問題なし。切り抜きで浮かせたい場合は別途相談（要トリミング）
  ・digital-art に同じ作品の重複（元PNG＋リサイズ済JPEG）があると2枚出る。
    1作品につき1ファイルだけ _originals に置くときれい
  ・mochimono のファイル名に半角スペースがあると URL が %20 になる。
    動くが、気になるなら _ に置換して build.command を再実行



■ 透過画像（cutout）について

  背景が透過している画像（ポストカード等）は、build.command が
  「透明部分を自動トリミング → WebP化 → 額なしで浮かせて表示」する。
  写真（a4 / canvas / mochimono 等・透過なし）はこれまで通り額装JPEG。

  ・WebP変換には cwebp が必要（`brew install webp` 済み）
    入っていないと透過画像はスキップされ、注意が表示される
  ・works/ 合計サイズ ≈ 38MB（786枚がWebP・1枚 20〜50KB）
  ・index.html の works.js?v=... は build のたびに自動更新される
    （キャッシュ対策。再アップロード後に古い一覧が出ない）

■ 色分けについて

  下の色アークの色は build 時に確定して works.js に焼き込まれる。
  なので本番でもローカルでも file:// でも一瞬・同じ結果で動く。
  推定方法：白い余白と黒い輪郭を無視して、いちばん鮮やかな色に寄せる。
  だいたい8割は直感どおり。緑と青の中間（ターコイズ）、
  小さくて淡い被写体（もちもの等）、クラフト紙の作品（→orange寄り）は外れやすい。

  直し方（どちらでもOK。書いたら build.command を再実行）:
  ・かんたん  … assets/families.csv の該当行の色を書き換える
                例:  postcards/2024/postcard2024-nonebg_50.jpg,brown
  ・まとめて  … テキストエディタで families.csv を開き、
                「postcards/2024/」の orange を brown に一括置換、など
  ・meta.csv の family 列に書いた値は families.csv より優先される

  値: red / orange / yellow / green / blue / purple / pink / brown / grey / black


■ 操作

  ドラッグ / スクロール        移動
  上のカテゴリ                 種類で絞り込み（もう一度押す or All で解除）
  その下の年 / No.1・No.2      さらに絞り込み（Postcards選択時＝年、MOCHIMONO＝1/2）
  下の色アーク                 いま表示中のものを色で絞り込み
  作品クリック                 拡大＋情報
  ♡ / SAVED                    お気に入り登録・絞り込み

  ※ カテゴリ・年・色は自由に重ねがけできる。全部解除で「1枚の大きなキャンバス」に戻る。


■ QUADRATサイトへの組み込み・公開

  顔ページの「GALLERY（目）」のリンク先は既に
      https://kayo39.sakura.ne.jp/quadrat-gallery/
  なので、そのフォルダにこの中身を置けば顔サイト側の変更は不要。

  さくらに FTP でアップロードするもの（/quadrat-gallery/ の直下）:
      index.html
      assets/works/        （71MB。これが表示画像）
      assets/works.js
  不要（アップしなくてよい）:
      assets/_originals/ , build.command , build-manifest.py ,
      families.csv , meta.csv , README.txt

  ・パスは全部相対なので、置き場所（/quadrat-gallery/ でも別サブフォルダでも）を選ばない。
  ・顔ページに戻るリンクを出したいときは index.html 冒頭の
      const HOME = "";
    に顔サイトのURL（例 "https://kayo39.sakura.ne.jp/"）を入れると、
    左上の QUADRAT ロゴがそのリンクになる。
  ・画像が一瞬崩れて見えるのはローカルの python -m http.server が
    同時接続に弱いだけ。数回自動で読み直すので直る。本番サーバーでは起きない。
