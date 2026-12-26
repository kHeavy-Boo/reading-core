# 汎用型 Reading Core V2 — 育てる辞書

Reading Coreは、開発者が既存のソフトウェアへ組み込むためのPython製の技術部品です。AIは必須ではなく、辞書だけで読み補正できます。完成アプリではありません。**特定のAI・TTS（音声合成エンジン）に依存しません。** 利用者は自身のAIと任意のTTSを選び、自由に組み込めます。 ご自身の利用環境に合わせてコードを修正し、ご利用ください。VOICEVOXは接続例であり、他のTTSとの実接続は未検証です。

## 育てる辞書 — Lv.0から始めよう

利用者は空のユーザー辞書（Lv.0）から始められます。同梱の `MISREAD_WORDS.md` は検証用の登録例を含むため、空の辞書を使う場合は後述の `Dictionary.initialize()` で別ファイルを作成してください。必要な語句と読み方を登録することで、自分の利用環境に合った辞書へと成長し、レベルが上がっていきます。

ニュースを読む人、小説を読む人、AIとの会話を楽しむ人では、登場する言葉や使われる言い回しが異なります。当然、使わない言葉もあれば、TTSが正しく読めるため登録する必要のない言葉もあります。

すべての語句を登録する必要はありません。基本辞書は必要な語句を探すための語句倉庫として活用し、読み補正が必要な語句だけをユーザー辞書に登録してください。

目指すのは登録数の多さではなく、自分にとって使いやすい辞書です。利用するAIやTTS、用途に合わせて、自分だけの辞書を育ててください。

※Lv.は辞書の成長を表す比喩であり、実際のレベル計測機能ではありません。

## 汎用読み補正

`reading_core.py` は特定のTTSに依存せず、登録辞書に従って音声合成用の文章を返します。原文は変更しません。

```python
from reading_core import correct_text

spoken = correct_text("夜の人気のない山道。", "MISREAD_WORDS.md")
# spoken を利用者のTTSへ渡す
```

辞書の適用条件は対象語を含む文字列、または全般適用の `*` です。複数出現、文脈条件、無効登録語に対応します。AIによる意味理解は行いません。

### 同じ漢字が連続していても読み替えが可能

| 表記 | 登録する読み | 適用条件 |
| --- | --- | --- |
| 空空空 | そらからくう | `*` |
| 空空空空空空 | そらからくうそらからくう | `*` |

**入力：** 空空空空空空

**補正後：** そらからくうそらからくう

同じ漢字が連続していても、文字列全体を一つの語句として辞書に登録すれば、それぞれ異なる読みを指定できます。AIは不要で、元の表示文章も変わりません。

2026年12月27日：3文字・6文字ともにテキスト補正の一致を確認。実音声での試聴も実施済みです（利用者による確認）。

### 同じ文章でも読み方が異なる例

「人気のないアイドルが人気のない場所に行った」

- 人気のないアイドル：にんき（評判・支持）
- 人気のない場所：ひとけ（人の気配）

同じ表記でも文脈によって読みが異なります。単語だけを一律に置換すると誤読につながります。Reading Coreでは対象語を含む文脈文字列を条件として登録できますが、あらゆる言い回しを事前に登録する必要はありません。利用者のAIによる文脈判断と組み合わせることも想定しています。

#### ユーザー辞書の登録例と実音声検証

| 表記 | 読み | 適用条件 |
| --- | --- | --- |
| 人気のないアイドル | にんきのないあいどる | 人気のないアイドル |
| 人気のない場所 | ひとけのないばしょ | 人気のない場所 |

**入力文：** 人気のないアイドルが人気のない場所に行った

**実際の読み：** にんきのないあいどるがひとけのないばしょにいった

**結果：成功**（2026年12月21日、利用者による試聴報告）。同一文内で異なる読みを適用できました。


`basic_dictionary.py` は別途用意したSQLite基本辞書を読み取り専用で検索し、登録候補を選択する部品です。基本辞書は同梱しておらず、検索結果は自動適用されません。辞書管理は `dictionary.py` の `Dictionary` を利用できます。画面やHTTP APIは利用者側で組み込みます。

## 検証

```powershell
python -m unittest discover -v
```

- 単体・回帰テスト：47件成功（2026年12月27日、ローカル、模擬VOICEVOXを含む）。従来39件の [GitHub Actions](https://github.com/kHeavy-Boo/reading-core/actions/runs/50797020238) は過去の結果です。今回の実音声試験は未実施です。
- VOICEVOX実機検証（Windows、2026年12月21日）：誤読補正3件すべてでWAV生成・JSONレポート・利用者による試聴結果が一致しました。

| 対象語 | 補正前 | 補正後 | 実機試聴 |
| --- | --- | --- | --- |
| 人気 | にんき | ひとけ | 成功 |
| 生物 | せいぶつ | なまもの | 成功 |
| 市場 | しじょう | いちば | 成功 |

通常読み上げ（補正なし）の実機試聴結果は未確認です。他のTTSとの実機接続も未検証です。

## 辞書管理

```python
from dictionary import Dictionary

d = Dictionary("my_words.md")
d.initialize()  # 空の辞書を新規作成。既存ファイルは変更しない。
d.register("試験", "しけん")
rules = d.list()
# d.search("試験")
# d.preview("試験を受ける")
# d.edit(target, word, reading, condition)
# d.toggle(target)
# d.delete(target)
# d.import_text(markdown_text)
# d.export()
# d.register_selected([("実験", "じっけん")])
```

対象行は list() が返す4項目のタプルで指定します。インポートは競合時に中止し、インポートで新規行を追加する場合はバックアップを作成します。保存は原子的に置換します。

### 基本辞書の候補検索と選択登録

```python
# 外部SQLite辞書を読み取り専用で検索する
results, more = d.search_basic("basic_dictionary.sqlite3", "誤")
# 全選択の例：未登録・登録可能・読みが一意のものだけ
selected = [(item["word"], item["reading"]) for item in results
            if item["registerable"] and not item["registered"] and not item["ambiguous"]]
# 内容を利用者が確認してから実行
# d.register_selected(selected)
```

`registered` は無効・条件付きの登録も含み、`registerable` は登録形式の適合性、`ambiguous` は複数読みの存在を示します。複数読みは利用者が個別に選択してください。検索・プレビューは辞書を書き換えません。`search_basic` は既存のページング（200表記/ページ）と並び順を再利用します。

再生時に辞書エラーで中断させたくない場合は `reading_core.correct_text_or_original(text, path, on_error=callback)` を選べます。エラー時は原文を返し、任意のコールバックに例外を通知します。従来の `correct_text` は変更せず、辞書の読み込み・補正エラーを伝えます。

以下は汎用読み補正を利用するVOICEVOX接続例です。VOICEVOXは汎用部品の必須条件ではありません。

---

## 既存のVOICEVOX接続例

**Reading Coreは、開発者が自分のソフトに組み込むためのPython製の部品です。** 動画ナレーションや日本語読み上げで、指定された漢字の読み方をVOICEVOXの音声合成に反映します。

**完成した読み上げアプリではありません。** インストールするだけで、ゆっくりMovieMaker 4、AviUtl、ChatGPT、NVDAなどの音声が自動で直るものではありません。これらは**用途をイメージするための例**であり、対応済みソフトの一覧ではありません。

> **まず何をすればいい？** PythonとVOICEVOXを準備し、このページの「最初の音声を作る」まで進んでください。自分のAIや動画制作ソフトにつなぎたい人向けに、その後の道筋とChatGPTへの依頼文も載せています。

## どんな場面で役立つ？

たとえば、YouTubeのAIアニメ、ゆっくり解説、VOICEVOX実況、動画のナレーション。読み上げ音声が「夜の人気のない山道」の「人気」を「にんき」と読んでしまうと、音声を作り直す手間がかかります。

Reading Coreは、外部から渡された **「人気 → ひとけ」** という指定を音声合成に反映します。

| ソフト・用途の例 | どう使うイメージ？ | 現在の対応 |
| --- | --- | --- |
| [VOICEVOX](https://voicevox.hiroshiba.jp/) を使った自作ナレーション生成 | 指定した読みでWAVを作り、動画に取り込む | **付属テストでWAV生成可能** |
| [ゆっくりMovieMaker 4](https://manjubox.net/ymm4/) | ナレーション生成経路に読み補正を組み込む | 連携プログラムが必要 |
| [AviUtl](https://spring-fragrance.mints.ne.jp/aviutl/) | 補正済みWAVを動画編集に使用する | WAVの取り込みは利用者側 |
| [Ollama](https://ollama.com/) を使う自作AI | AIが文脈から読み方を決め、Reading Coreに渡す | AI連携プログラムが必要 |
| ChatGPT・Web記事読み上げ・スクリーンリーダー | 取得した文章と読み指定を受け渡す | 専用の接続開発が必要 |

**注意：Reading Core自身は文脈を理解して読み方を決めません。** 読み方は人間、外部AI、または別のプログラムが指定します。特定の動画生成AIが音声まで一体生成する場合、その音声を直接修正する機能もありません。

## 仕組みを簡単に

```text
文章（台本・記事など）
       ↓
人間または外部AIが読みを指定（例：人気 → ひとけ）
       ↓
Reading Core（指定された読みを音声合成用に反映）
       ↓
VOICEVOX（WAV音声を生成）
       ↓
音声ファイルを再生・動画編集ソフトに取り込む
```

元の表示文章は変更せず、音声合成用の文章だけを補正します。VOICEVOXの辞書も変更しません。内部では補正した文章で `/audio_query` を作り直し、アクセントやモーラの解析結果を直接書き換えない方式です。

## 最初の音声を作る：Windowsでの導入手順

**ゴール：** 4つのサンプル文章をVOICEVOXで合成し、WAVファイルを再生する。**ここまではOllamaもChatGPT APIも不要です。**

### 1. 必要なソフトを用意する

- **Python 3.10以上**：[Python公式サイト](https://www.python.org/downloads/)から導入。Windowsではインストール時にPATHへの追加を選ぶと便利です。
- **VOICEVOX**：[公式サイト](https://voicevox.hiroshiba.jp/)から導入。起動しておいてください。
- **Reading Core**：このGitHubリポジトリのファイルを取得します。

この部品はPython標準ライブラリだけで動くため、追加の `pip install` は不要です。VOICEVOXエンジンの標準接続先は `http://127.0.0.1:50021` です。

### 2. Reading Coreを入手する

**Gitを使わない場合（初心者向け）：** GitHubで `main` ブランチを選択し、緑色の **Code** → **Download ZIP** → ZIPを展開。展開した `reading-core-main` フォルダを開き、エクスプローラーのアドレス欄に `powershell` と入力してEnterを押してください。そのフォルダを開いたPowerShellが起動します。

**Gitを使う場合：** PowerShellで次を実行します。

```powershell
git clone https://github.com/kHeavy-Boo/reading-core.git
cd reading-core
```

### 3. Pythonが使えるか確認する

```powershell
python --version
```

**成功の目安：** `Python 3.10.x`、`Python 3.11.x` など、3.10以上が表示されます。見つからない場合は `py --version` も試してください。以下の `python` コマンドも、環境に応じて `py` に置き換えられます。

### 4. コードの基本テストを実行する

```powershell
python -m unittest discover -v
```

**成功の目安：** 最後に `OK` が表示されます。これは模擬VOICEVOXによるプログラムのテストで、**まだ音声は生成しません**。

### 5. VOICEVOXを起動し、実際にWAVを作る

VOICEVOXを起動した状態で、同じPowerShellから実行します。

```powershell
python bridge_handoff_test.py
```

このサンプルは次の4例を合成します。読み指定はコードに重複登録せず、`MISREAD_WORDS.md` の登録語から取得します。

| 文章 | 指定する読み |
| --- | --- |
| 夜の人気のない山道を歩いた。 | MD登録語：人気 → ひとけ |
| 生物は冷蔵庫に入れてください。 | MD登録語：生物 → なまもの |
| 市場で魚を買いました。 | MD登録語：市場 → いちば |
| 今日の天気は晴れです。 | 登録語なし |

**成功の目安：** PowerShellに `結果: 4/4 件合成` と表示され、補正結果とWAVの音声データが検証され、`reading_bridge_audio_test` フォルダにWAVファイルとJSONレポートが生成されます。

Windowsで出力フォルダを開くには：

```powershell
explorer .\reading_bridge_audio_test
```

WAVファイルをダブルクリックして、読みが期待どおりか耳で確認してください。**ここまでできれば、Reading CoreからVOICEVOXへ読み指定を渡して音声を作る最初の実験は成功です。**

音声が自動再生されないのは仕様です。サンプルはファイル保存まで行います。

## 次に何を作る？ 自作AI・動画制作への応用

### A. まずは動画で使いたい

上の手順で作ったWAVを、普段使っている動画編集ソフトに取り込んでください。これが最短の活用方法です。動画制作ソフト内の音声生成を自動で置き換えたい場合は、そのソフト向けの連携プログラムを別途開発します。

### B. 自分の文章を指定した読みで合成したい（Python）

`reading_engine.py` の `ReadingEngine` を使います。以下を `my_voice.py` として同じフォルダに保存してください。

```python
from reading_engine import ReadingEngine, ReadingCorrection

engine = ReadingEngine()
text_for_voice, query = engine.corrected_query(
    original_text="夜の人気のない山道を歩いた。",
    correction=ReadingCorrection(word="人気", reading="ひとけ"),
    speaker=47,
)
wav = engine.synthesize(query, speaker=47)
with open("my_voice.wav", "wb") as f:
    f.write(wav)
print("完成: my_voice.wav")
```

VOICEVOXを起動してから：

```powershell
python my_voice.py
```

**成功の目安：** `完成: my_voice.wav` と表示され、ファイルが生成されます。`speaker=47` はサンプルの話者IDなので、使用中のVOICEVOXで有効なIDに変更できます。

### C. Ollamaを使って読み方を自動で判断させたい

[Ollama公式サイト](https://ollama.com/)でローカルAIを動かし、AIが出した読み指定をReading Coreに渡す構成が考えられます。

```text
台本 → OllamaのAIモデル（文脈を判断）
     → 読み指定（例：{"word":"人気","reading":"ひとけ"}）
     → Reading Core → VOICEVOX → WAV
```

**Ollamaをインストールするだけでは接続されません。** AIモデルの導入、AIへの問い合わせ、出力の検証、Reading Coreへの受け渡し、WAVの再生は追加開発が必要です。モデルによっては読みの判断を間違えることもあります。

#### ChatGPTに開発を手伝ってもらう場合

次の依頼文をコピーして、ChatGPTに貼り付けてください。

> Windowsで動く日本語読み上げアプリを作りたいです。私はプログラミング初心者です。
>
> 使用するもの：
> - Reading Core：https://github.com/kHeavy-Boo/reading-core
> - VOICEVOX：https://voicevox.hiroshiba.jp/
> - Ollama：https://ollama.com/
>
> まずReading CoreのREADMEと実際のコードを確認してください。最初はOllamaを使わず、文章と読み指定を入力してVOICEVOXでWAVを作り、再生できる最小構成を完成させてください。
>
> 動作確認後に、OllamaのローカルAIが文脈を判断して `word` と `reading` を返す機能を追加してください。読み指定の妥当性を確認してからReading Coreへ渡してください。
>
> Windows PowerShellで実行するコマンドを**一つずつ**示し、各段階で成功の目安とエラー時の対処方法を教えてください。実際の接続先の制約（付属HTTP実験例の外部指定は1リクエスト1件、対象語は1回だけ）を守り、勝手に対応済みとみなさないでください。

これは開発の**出発点**です。環境やモデルのダウンロード状況によって所要時間は変わり、短時間での完成を保証するものではありません。

## 開発者向け：アプリとの接続方法

### Pythonから直接呼ぶ

上記 `my_voice.py` の例を参考に、`ReadingEngine.corrected_query()` で補正済みの音声クエリを作り、`ReadingEngine.synthesize()` でWAVを取得します。

### JSONで受け渡す

`ReadingBridgeLab` が受け取るJSONの例：

```json
{
  "text": "夜の人気のない山道を歩いた。",
  "speaker": 47,
  "speed": 1.0,
  "readings": [
    {"word": "人気", "reading": "ひとけ"}
  ]
}
```

`reading_bridge_lab.py` は実験用の `POST /preview` 受信機能を提供しますが、**そのファイルを直接実行するだけではサーバーは起動しません**。

以下を `run_preview.py` として保存すれば、ローカルの受信サーバーを起動できます。

```python
from reading_bridge_lab import ReadingBridgeLab, make_server

server = make_server(ReadingBridgeLab())
print(f"http://127.0.0.1:{server.server_port}/preview")
try:
    server.serve_forever()
except KeyboardInterrupt:
    pass
finally:
    server.server_close()
```

```powershell
python run_preview.py
```

表示されたURLへ、上記JSONを `Content-Type: application/json` でPOSTします。返るのは**JSONレポート**で、WAV自体ではありません。WAVは `reading_bridge_audio_test` に保存されます。ポート番号は起動ごとに変わります。この受信口は**127.0.0.1限定の開発テスト用**で、認証付きの公開APIではありません。

## 困ったときは

| 症状 | 確認すること |
| --- | --- |
| `python` が見つからない | Python 3.10以上を導入。Windowsでは `py` も試す |
| `git` が見つからない | Gitを使わず **Code → Download ZIP** で取得 |
| `test_stage2_bridge.py` が見つからない | PowerShellをReading Coreのファイルがあるフォルダで開いているか確認 |
| `OK` が出ない | エラーメッセージを確認。テストはVOICEVOX不要 |
| VOICEVOXに接続できない | VOICEVOXを起動し、エンジンの `127.0.0.1:50021` を確認 |
| 話者IDのエラー | 指定した `speaker` がVOICEVOXで利用可能か確認 |
| `fallback_original` と表示される | 読み指定が1件か、対象語が文章中に1回だけあるか、読みがひらがなか確認 |
| WAVが作られたのに音が出ない | サンプルは自動再生しない。出力フォルダのWAVを開く |
| WAVの読み方が違う | 指定した読みと生成WAVを確認。Reading Core自身は正解を判断しない |
| `reading_bridge_lab.py` を実行しても待ち受けない | 上記 `run_preview.py` から起動する |

## 誤読MDで読みを増やす（独立テスト版）

`MISREAD_WORDS.md` の「再生に適用する登録語」へ1行追加すると、Reading Bridge Labの次回読み上げリクエストから自動参照されます。PythonコードやVOICEVOX辞書の変更は不要です。

| 表記 | 読み | 適用条件 | 登録根拠・メモ |
| --- | --- | --- | --- |
| 安定性 | あんていせい | * | 常に同じ読みでよいと確認した場合 |
| 人気 | ひとけ | 人気のない | この文字列が文章に含まれる場合だけ |

`*` は文脈条件なし。指定文字列がある行は**対象語が条件の文字列の範囲内にあるか**で判断します。AIによる意味の理解ではありません。誤読を未確認のものは「要確認の候補」に追加し、確認できてから登録表へ移してください。

読み上げ時の優先順位は **登録済みMD → 外部からの読み指定 → VOICEVOX標準解析** です。複数の異なる登録語に一致した場合は一度の音声合成クエリへまとめます。同じ語が複数回出現する場合も安全な位置を補正します。複数文字の漢字語が別の漢字語に埋め込まれる場合は見送り、重なる登録語は長い語を優先します。報告JSONの `mode` と `md_matched` でMD適用状況を確認できます。

`ReadingBridgeLab` の合成テストに適用されるほか、Ver.6.1側には外部登録語を参照する接続処理があります。ただし、Reading Coreを置くだけで他のアプリの音声が自動変更されるわけではありません。

## 現在の制約と公開範囲

- 公開 `main` は**汎用型Reading Core V2**です。SKULLYNET Ver.6.1本体のコードは含みませんが、Ver.6.1側の `server/reading_core.py` がこのリポジトリの登録語を外部参照する接続処理を備えています。接続先が見つからない場合は通常のVOICEVOX読み上げに戻ります。
- `ReadingBridgeLab` が外部から受け取る `readings` は**1リクエストにつき読み指定1件**。複数指定は元の文章での合成へ戻します。ただし、登録済みMDから一致する複数語は同時補正できます。
- 付属HTTP実験例の外部指定では対象語は文章中に**ちょうど1回**出現する必要があります。汎用コアとPythonから直接呼ぶ `corrected_query_many` は複数指定・複数出現に対応します。
- 指定できる読みは**ひらがなと長音記号（ー）**です。
- `ReadingBridgeLab` は文章**400文字以下**、速度**0.5〜2.0**、話者ID**0〜999の整数**に制限します。話者IDが実際に存在するかは別問題です。
- 読み指定が不正な場合は元の文章での合成に戻しますが、VOICEVOXの通信エラーまで自動復旧するわけではありません。
- AIによる文脈判断、ChatGPT・Ollamaとの自動接続、Chrome拡張、動画編集ソフトへのプラグイン、自動音声再生は含みません。
- このコードだけで、既存ソフトの音声を直接置換できるわけではありません。

## ライセンス

このリポジトリのPythonコードと文書は [MIT License](LICENSE) で公開しています。VOICEVOX本体・各音声ライブラリには、それぞれ別の利用条件が適用されます。

## ファイル一覧

| ファイル | 内容 |
| --- | --- |
| `reading_core.py` | TTS非依存の読み補正 |
| `dictionary.py` | 利用者辞書の登録・編集・削除・ON/OFF・入出力 |
| `basic_dictionary.py` | 基本辞書の読み取り専用検索・登録候補選択 |
| `reading_engine.py` | VOICEVOX接続・音声合成 |
| `reading_bridge_lab.py` | 入力検証、ローカルHTTP受信、WAV・JSON保存 |
| `bridge_handoff_test.py` | 4つの文章で実際の音声合成を試す |
| `test_*.py` | 汎用読み補正・辞書管理・VOICEVOX接続例の単体テスト |
| `MISREAD_WORDS.md` | 誤読の確定登録と要確認候補を管理する追記式リスト |


## 開発の背景

日本語の漢字は文脈によって読み方が変わります。辞書へ一つの読みを固定登録するだけでは対応できない場合があるため、**外部で判断した読みを、音声合成時だけ適用する**方式を検証しています。

開発記事：[VOICEVOXの誤読を激減させた「Reading Core」の開発](https://skullynetproject.com/2026/10/21/voicevox%e3%81%ae%e8%aa%a4%e8%aa%ad%e3%82%92%e6%bf%80%e6%b8%9b%e3%81%95%e3%81%9b%e3%81%9f%e3%80%8creading-core%e3%80%8d%e3%81%ae%e9%96%8b%e7%99%ba/)

---

個人開発による実験的なソフトウェアです。すべての文章で正しい読みや自然な発音を保証するものではありません。VOICEVOXおよび各音声ライブラリの利用規約をご確認ください。
