# CreateProfile

各種ソーシャルメディアやプロフェッショナルサービスから情報を収集し、AIを使用してプロフィール分析を行うツールです。

---

## 📚 ドキュメント

本プロジェクトの詳細なドキュメントは以下をご参照ください：

| ドキュメント | 説明 | 対象読者 |
|------------|------|---------|
| [📋 要件定義書](docs/要件定義書.md) | システムの機能要件・非機能要件、ユースケース | プロジェクト管理者、企画担当 |
| [📝 仕様書](docs/仕様書.md) | 機能詳細、入出力仕様、API仕様、エラーコード | 開発者、テスター |
| [🔧 設計書](docs/設計書.md) | システム構成、クラス設計、データ構造、処理フロー | 開発者、アーキテクト |

### ドキュメントの読み方

1. **概要を知りたい方** → このREADMEを読む
2. **何ができるか知りたい方** → [要件定義書](docs/要件定義書.md)のユースケースを確認
3. **詳しい機能を知りたい方** → [仕様書](docs/仕様書.md)の機能仕様を確認
4. **コードを理解したい方** → [設計書](docs/設計書.md)のクラス設計・処理フローを確認

---

## 🎯 目的

- **自己分析・自己理解**: 自分の性格や趣味、強みを客観的に把握
- **就職活動支援**: 自己PRや面接対策のインプット情報として活用
- **キャリアプラン策定**: 仕事観や価値観を明確化

---

## 📋 動作環境・前提条件

### 必須ソフトウェア

| ソフトウェア | バージョン | 確認コマンド |
|------------|----------|-------------|
| Python | 3.8以上 | `python --version` または `python3 --version` |
| pip | 最新推奨 | `pip --version` または `pip3 --version` |
| Git | 任意 | `git --version`（クローン時のみ必要） |

### Pythonがインストールされていない場合

<details>
<summary>Windows</summary>

1. [Python公式サイト](https://www.python.org/downloads/)からインストーラをダウンロード
2. インストール時に **「Add Python to PATH」にチェック** を入れる
3. インストール完了後、コマンドプロンプトを**再起動**

```cmd
# インストール確認
python --version
pip --version
```
</details>

<details>
<summary>macOS</summary>

```bash
# Homebrewを使用（推奨）
brew install python

# または公式インストーラを使用
# https://www.python.org/downloads/macos/

# インストール確認
python3 --version
pip3 --version
```
</details>

<details>
<summary>Linux (Ubuntu/Debian)</summary>

```bash
sudo apt update
sudo apt install python3 python3-pip python3-venv

# インストール確認
python3 --version
pip3 --version
```
</details>

---

## 🚀 クイックスタート

```bash
# 1. リポジトリをクローン
git clone https://github.com/teppei19980914/CreateProfile.git
cd CreateProfile

# 2. 仮想環境を作成・有効化（推奨）
# Windows (コマンドプロンプト)
python -m venv venv
venv\Scripts\activate

# Windows (PowerShell)
python -m venv venv
.\venv\Scripts\Activate.ps1

# macOS / Linux
python3 -m venv venv
source venv/bin/activate

# 3. 依存パッケージをインストール
pip install -r requirements.txt

# 4. 認証情報を設定（INPUT/credentials.jsonを編集）

# 5. 実行
python CreateProfile.py
```

> **Note**: 環境によって `python` → `python3`、`pip` → `pip3` に読み替えてください。

詳細なセットアップ手順は[セットアップ](#️-セットアップ)セクションをご覧ください。

---

## 🏗️ アーキテクチャ概要

```
┌─────────────────────────────────────────────────────────────┐
│                    CreateProfile.py (CLI)                    │
│                      Presentation Layer                      │
└─────────────────────────────────────────────────────────────┘
                              │
          ┌───────────────────┴───────────────────┐
          ▼                                       ▼
┌─────────────────────┐             ┌─────────────────────────┐
│   Collection Layer  │             │    Analysis Layer       │
│   (collectors/)     │             │    (analyzers/)         │
├─────────────────────┤             ├─────────────────────────┤
│ • GitHubCollector   │             │ • OpenAIAnalyzer        │
│ • QiitaCollector    │ ─────────▶  │ • MarkdownOutput        │
│ • WantedlyCollector │  収集データ │                         │
│ • SankakCollector   │             │  13カテゴリの性格分析   │
│ • LocalFileCollector│             │                         │
└─────────────────────┘             └─────────────────────────┘
          │                                       │
          └───────────────────┬───────────────────┘
                              ▼
                ┌─────────────────────────┐
                │    Utility Layer        │
                │    (utils/)             │
                ├─────────────────────────┤
                │ • ConfigLoader          │
                │ • Logger                │
                │ • Helpers               │
                └─────────────────────────┘
```

詳細なアーキテクチャは[設計書](docs/設計書.md)をご参照ください。

---

## 🔌 対応サービス

| サービス | 状態 | 説明 |
|---------|------|------|
| GitHub | 有効 | プロフィール、リポジトリ、使用言語を収集 |
| Qiita | 有効 | プロフィール、記事（本文含む）、タグ情報を収集 |
| Twitter/X | 無効（要設定） | プロフィール、ツイート、ハッシュタグを収集 |
| LinkedIn | 無効（要設定） | JSONファイルからプロフィール情報を読込 |
| Wantedly | 有効 | JSONファイルからプロフィール・価値観・ストーリー記事を読込 |
| サンカク | 有効 | JSONファイルから副業・プロボノ活動情報を読込 |
| ローカルファイル | 有効 | Excel/Word/PDF/テキストファイルからテキストを抽出 |

詳細な収集データの構造は[仕様書](docs/仕様書.md)をご参照ください。

---

## ⚙️ セットアップ

### 0. 仮想環境の作成（推奨）

プロジェクト専用の仮想環境を作成することで、他のプロジェクトとの依存関係の競合を防げます。

<details>
<summary>Windows (コマンドプロンプト)</summary>

```cmd
cd CreateProfile
python -m venv venv
venv\Scripts\activate

# 仮想環境を終了する場合
deactivate
```
</details>

<details>
<summary>Windows (PowerShell)</summary>

```powershell
cd CreateProfile
python -m venv venv
.\venv\Scripts\Activate.ps1

# 実行ポリシーエラーが出る場合
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# 仮想環境を終了する場合
deactivate
```
</details>

<details>
<summary>macOS / Linux</summary>

```bash
cd CreateProfile
python3 -m venv venv
source venv/bin/activate

# 仮想環境を終了する場合
deactivate
```
</details>

### 1. 依存パッケージのインストール

```bash
# Windows
pip install -r requirements.txt

# macOS / Linux
pip3 install -r requirements.txt

# または、pythonコマンド経由で実行
python -m pip install -r requirements.txt
```

> **エラーが出る場合**: pipをアップグレードしてください
> ```bash
> python -m pip install --upgrade pip
> ```

### 2. 認証情報の設定

`INPUT/credentials.json` を編集して、各サービスの認証情報を設定します：

```json
{
    "openai": {
        "api_key": "sk-xxxx..."
    },
    "github": {
        "username": "your-github-username",
        "access_token": "ghp_xxxx..."
    },
    "qiita": {
        "username": "your-qiita-username",
        "access_token": "xxxx..."
    },
    "wantedly": {
        "username": "your-wantedly-username",
        "profile_url": "https://www.wantedly.com/id/your-id"
    },
    "sankak": {
        "username": "your-sankak-username",
        "profile_url": "https://sankak.jp/users/your-id"
    }
}
```

### 3. サービスの有効化

`INPUT/config.json` で使用するサービスを有効/無効に設定できます：

```json
{
    "services": {
        "github": {
            "enabled": true,
            "collect_repos": true,
            "collect_contributions": true,
            "collect_profile": true
        },
        "qiita": {
            "enabled": true,
            "collect_articles": true,
            "collect_article_content": true,
            "collect_profile": true
        },
        "wantedly": {
            "enabled": true,
            "collect_profile": true,
            "collect_experience": true,
            "collect_skills": true,
            "collect_values": true,
            "collect_stories": true
        },
        "sankak": {
            "enabled": true,
            "collect_profile": true,
            "collect_projects": true,
            "collect_skills": true,
            "collect_interests": true,
            "collect_activities": true
        },
        "localfiles": {
            "enabled": true,
            "collect_excel": true,
            "collect_word": true,
            "collect_pdf": true,
            "collect_text": true,
            "max_file_size_mb": 10
        }
    }
}
```

### 4. ローカルファイル用ライブラリのインストール（オプション）

ローカルファイル（Excel/Word/PDF）を読み込むには、追加のライブラリが必要です。

```bash
# Excelファイル（.xlsx）を読み込む場合
pip install openpyxl

# Wordファイル（.docx）を読み込む場合
pip install python-docx

# PDFファイル（.pdf）を読み込む場合
pip install PyPDF2

# すべてまとめてインストール
pip install openpyxl python-docx PyPDF2
```

> **Note**: これらのライブラリがインストールされていなくても、対応するファイル形式がスキップされるだけでエラーにはなりません。

### 5. ローカルファイルの配置

`INPUT/LOCAL/` ディレクトリに、職務経歴書やスキルシートなどのファイルを配置します。

```
INPUT/LOCAL/
├── 職務経歴書.docx
├── スキルシート.xlsx
├── 自己PR.pdf
├── 資格一覧.txt
└── プロジェクト履歴/
    ├── プロジェクトA.docx
    └── プロジェクトB.xlsx
```

対応ファイル形式:
- **Excel**: `.xlsx`, `.xls`
- **Word**: `.docx`（`.doc`は非対応）
- **PDF**: `.pdf`
- **テキスト**: `.txt`, `.md`, `.csv`, `.json`

> **Note**: サブディレクトリ内のファイルも自動的に読み込まれます。

### 6. データファイルの準備

LinkedIn、Wantedly、サンカクは公開APIがないため、JSONファイルからデータを読み込みます。

#### LinkedIn (`INPUT/linkedin_profile.json`)

```json
{
    "profile": {
        "name": "あなたの名前",
        "headline": "職種・肩書き",
        "summary": "自己紹介文",
        "location": "所在地"
    },
    "experience": [
        {
            "title": "役職",
            "company": "会社名",
            "duration": "期間",
            "description": "業務内容"
        }
    ],
    "education": [
        {
            "school": "学校名",
            "degree": "学位",
            "field": "専攻",
            "years": "在籍期間"
        }
    ],
    "skills": ["スキル1", "スキル2", "スキル3"]
}
```

#### Wantedly (`INPUT/wantedly_profile.json`)

```json
{
    "profile": {
        "name": "あなたの名前",
        "tagline": "一言紹介",
        "introduction": "自己紹介文",
        "current_position": "現在の職種",
        "current_company": "現在の会社",
        "location": "所在地"
    },
    "experience": [
        {
            "title": "役職",
            "company": "会社名",
            "start_date": "開始日",
            "end_date": "終了日",
            "is_current": true,
            "description": "業務内容",
            "highlights": ["実績1", "実績2"]
        }
    ],
    "education": [
        {
            "school": "学校名",
            "faculty": "学部・学科",
            "start_year": "入学年",
            "end_year": "卒業年"
        }
    ],
    "skills": [
        {"name": "スキル名", "level": "上級", "years": 5}
    ],
    "values": {
        "work_importance": "仕事で大切にしていること",
        "future_goals": "将来やりたいこと",
        "work_style": "仕事のスタイル",
        "want_to_do": "この先やってみたいこと",
        "important_things": ["大事にしていること1", "大事にしていること2"],
        "workplace_preferences": ["職場環境の希望1", "職場環境の希望2"]
    },
    "achievements": [
        {
            "title": "実績タイトル",
            "description": "説明",
            "date": "日付",
            "category": "カテゴリ"
        }
    ],
    "stories": [
        {
            "title": "ストーリー記事タイトル",
            "url": "記事URL",
            "body": "記事本文（Markdown形式可）",
            "published_at": "公開日",
            "category": "社員インタビュー",
            "company": "関連会社名",
            "likes_count": 45,
            "summary": "記事の概要"
        }
    ]
}
```

#### サンカク (`INPUT/sankak_profile.json`)

```json
{
    "profile": {
        "name": "あなたの名前",
        "tagline": "一言紹介",
        "introduction": "自己紹介文",
        "current_position": "現在の職種",
        "current_company": "現在の会社",
        "location": "所在地",
        "motivation": "副業・プロボノへの意欲",
        "available_hours": "週5〜10時間程度"
    },
    "projects": [
        {
            "title": "プロジェクト名",
            "company": "企業名",
            "description": "プロジェクト概要",
            "role": "担当した役割",
            "start_date": "開始日",
            "end_date": "終了日",
            "is_ongoing": false,
            "achievements": ["成果1", "成果2"],
            "skills_used": ["使用スキル1", "使用スキル2"],
            "project_type": "副業/プロボノ/社会人インターン",
            "details": "活動内容の詳細"
        }
    ],
    "skills": [
        {"name": "スキル名", "level": "上級", "years": 5}
    ],
    "interests": [
        {
            "name": "興味分野",
            "description": "説明"
        }
    ],
    "activities": [
        {
            "title": "活動タイトル",
            "description": "説明",
            "date": "日付",
            "category": "登壇/執筆など",
            "url": "関連URL"
        }
    ]
}
```

---

## 💻 使い方

### 基本的な実行

```bash
# Windows
python CreateProfile.py

# macOS / Linux
python3 CreateProfile.py
```

> **Note**: 仮想環境を有効化している場合は、どの環境でも `python CreateProfile.py` で実行できます。

### オプション

```bash
# 特定のサービスのみ収集
python CreateProfile.py -s github qiita

# Wantedlyのみ収集
python CreateProfile.py -s wantedly

# サンカクのみ収集
python CreateProfile.py -s sankak

# 複数サービスを指定
python CreateProfile.py -s github qiita wantedly sankak

# ローカルファイルのみ収集
python CreateProfile.py -s localfiles

# ローカルファイルと他サービスを組み合わせ
python CreateProfile.py -s github qiita localfiles

# AI分析をスキップしてデータ収集のみ
python CreateProfile.py --skip-analysis

# レポートに生データを含める
python CreateProfile.py --include-raw-data

# デバッグモード
python CreateProfile.py --debug

# ヘルプを表示
python CreateProfile.py --help
```

---

## 📁 出力ファイル

実行後、`OUTPUT` ディレクトリに以下のファイルが生成されます：

- `profile_analysis_YYYYMMDD_HHMMSS.md` - Markdownレポート
- `collected_data_YYYYMMDD_HHMMSS.json` - 収集した生データ
- `create_profile_YYYYMMDD_HHMMSS.log` - 実行ログ

---

## 📂 プロジェクト構造

```
CreateProfile/
├── CreateProfile.py          # メインスクリプト
├── requirements.txt          # 依存パッケージ
├── INPUT/
│   ├── config.json          # 設定ファイル
│   ├── credentials.json     # 認証情報
│   ├── linkedin_profile.json # LinkedIn用データ（オプション）
│   ├── wantedly_profile.json # Wantedly用データ（オプション）
│   ├── sankak_profile.json  # サンカク用データ（オプション）
│   └── LOCAL/               # ローカルファイル配置ディレクトリ
│       ├── 職務経歴書.docx   # Wordファイル（オプション）
│       ├── スキルシート.xlsx # Excelファイル（オプション）
│       └── README.txt       # 使い方説明
├── OUTPUT/                   # 出力ディレクトリ
├── collectors/               # データ収集モジュール
│   ├── base.py              # ベースクラス
│   ├── github_collector.py  # GitHub API
│   ├── qiita_collector.py   # Qiita API（記事本文対応）
│   ├── twitter_collector.py # Twitter API
│   ├── linkedin_collector.py # LinkedIn（ファイル読込）
│   ├── wantedly_collector.py # Wantedly（ファイル読込、ストーリー対応）
│   ├── sankak_collector.py  # サンカク（ファイル読込）
│   └── localfile_collector.py # ローカルファイル（Excel/Word/PDF/テキスト）
├── analyzers/                # 分析モジュール
│   ├── openai_analyzer.py   # OpenAI API分析
│   └── markdown_output.py   # Markdownレポート生成
├── utils/                    # ユーティリティ
│   ├── config.py            # 設定読込
│   ├── logger.py            # ロギング
│   └── helpers.py           # ヘルパー関数
└── docs/                     # ドキュメント
    ├── 要件定義書.md         # 機能要件・非機能要件
    ├── 仕様書.md             # 機能仕様・API仕様
    └── 設計書.md             # システム設計・クラス設計
```

---

## 📊 収集データの詳細

### Qiita
- プロフィール情報（名前、所属、フォロワー数など）
- 記事一覧（タイトル、URL、いいね数、タグ）
- **記事本文**（`collect_article_content: true`で有効）
- タグの使用頻度集計

### Wantedly
- プロフィール情報
- 職歴・学歴
- スキル
- 価値観（仕事で大切にしていること、将来の目標など）
- 実績
- **ストーリー記事**（`collect_stories: true`で有効）

### サンカク
- プロフィール情報（副業への意欲、稼働可能時間含む）
- プロジェクト参加履歴（副業/プロボノ/社会人インターン）
- スキル
- 興味分野
- 活動実績

### ローカルファイル
- **Excel** (`.xlsx`, `.xls`): 全シートからテキストを抽出
- **Word** (`.docx`): 段落・テーブルからテキストを抽出
- **PDF** (`.pdf`): 全ページからテキストを抽出
- **テキスト** (`.txt`, `.md`, `.csv`, `.json`): ファイル内容をそのまま読み込み

> **活用例**: 職務経歴書、スキルシート、自己PR文、資格一覧などをINPUT/LOCAL/に配置することで、より詳細なプロフィール分析が可能になります。

---

## 🧠 分析カテゴリ

AIによる分析では、以下の13カテゴリについて詳細な分析結果が出力されます：

| # | カテゴリ | 説明 |
|---|---------|------|
| 1 | ビッグファイブ性格特性 | 開放性、誠実性、外向性、協調性、神経症的傾向 |
| 2 | 思考スタイル | 論理的/直感的、分析的/創造的 |
| 3 | EQ（感情知性） | 自己認識、自己管理、共感力 |
| 4 | コミュニケーションスタイル | 表現方法、対人関係の傾向 |
| 5 | リーダーシップ傾向 | リーダーシップスタイル、意思決定パターン |
| 6 | チームワーク適性 | 協働スタイル、チーム内での役割 |
| 7 | 成長マインドセット | 学習意欲、挑戦への姿勢 |
| 8 | レジリエンス | ストレス耐性、回復力 |
| 9 | 興味・趣味 | 技術的関心、プライベートでの活動 |
| 10 | キャリアモチベーション | 動機づけ要因、キャリア目標 |
| 11 | 仕事観・価値観 | 仕事で大切にしていること |
| 12 | 性格の複雑性 | 多面的な性格特性 |
| 13 | 総合プロフィール | 全体的な人物像 |

詳細な分析仕様は[仕様書](docs/仕様書.md)の「1.3 AI性格分析」をご参照ください。

---

## ⚠️ 注意事項

- OpenAI APIの利用には料金が発生します
- 各サービスのAPIには利用制限があります
- 認証情報は厳重に管理してください（`credentials.json`は`.gitignore`に追加済み）
- 分析結果はAIによる推測であり、100%の正確性を保証するものではありません
- LinkedIn、Wantedly、サンカクのデータはAPIがないため手動でJSONファイルを作成する必要があります

---

## 🔧 トラブルシューティング

### `python` コマンドが見つからない

<details>
<summary>エラー: 'python' は、内部コマンドまたは外部コマンド...として認識されていません</summary>

**原因**: PythonがインストールされていないかPATHが通っていない

**対処法**:
1. Pythonがインストールされているか確認
2. インストール済みの場合、環境変数PATHにPythonのパスを追加
3. Windowsの場合、Pythonインストーラを再実行し「Add Python to PATH」にチェック

```cmd
# Pythonのインストール場所を確認（Windows）
where python

# macOS / Linux
which python3
```
</details>

### `pip` コマンドが見つからない

<details>
<summary>エラー: 'pip' は、内部コマンドまたは外部コマンド...として認識されていません</summary>

**対処法**: pythonモジュールとして実行

```bash
# pipの代わりにこちらを使用
python -m pip install -r requirements.txt

# macOS / Linux
python3 -m pip install -r requirements.txt
```
</details>

### パッケージのインストールエラー

<details>
<summary>エラー: Could not find a version that satisfies the requirement...</summary>

**対処法**:

```bash
# pipを最新版にアップグレード
python -m pip install --upgrade pip

# 再度インストールを試行
pip install -r requirements.txt
```
</details>

### PowerShellでの実行ポリシーエラー

<details>
<summary>エラー: このシステムではスクリプトの実行が無効になっているため...</summary>

**対処法**:

```powershell
# 現在のユーザーに対してスクリプト実行を許可
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# 確認
Get-ExecutionPolicy -List
```
</details>

### ModuleNotFoundError

<details>
<summary>エラー: ModuleNotFoundError: No module named 'xxx'</summary>

**原因**: 依存パッケージがインストールされていない

**対処法**:

```bash
# 依存パッケージを再インストール
pip install -r requirements.txt

# 仮想環境を使用している場合、有効化されているか確認
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

# 有効化後に再インストール
pip install -r requirements.txt
```
</details>

### 認証エラー（API）

<details>
<summary>エラー: 401 Unauthorized / 403 Forbidden</summary>

**原因**: APIキーやアクセストークンが無効

**対処法**:
1. `INPUT/credentials.json` の認証情報を確認
2. トークンの有効期限を確認
3. 必要な権限（スコープ）が付与されているか確認

```json
// credentials.json の例
{
    "github": {
        "access_token": "ghp_xxxx..."  // 有効なトークンか確認
    }
}
```
</details>

### OpenAI APIエラー

<details>
<summary>エラー: openai.error.AuthenticationError</summary>

**対処法**:
1. `INPUT/credentials.json` の `openai.api_key` を確認
2. APIキーが有効か [OpenAI Dashboard](https://platform.openai.com/api-keys) で確認
3. 利用制限に達していないか確認

```json
{
    "openai": {
        "api_key": "sk-..."  // "sk-" で始まる有効なキー
    }
}
```
</details>

### その他の問題

問題が解決しない場合:
1. `--debug` オプションで詳細ログを確認
   ```bash
   python CreateProfile.py --debug
   ```
2. `OUTPUT/` ディレクトリのログファイルを確認
3. [仕様書](docs/仕様書.md)のエラーコード一覧を参照

---

## 🔗 関連リンク

- [要件定義書](docs/要件定義書.md) - 機能要件 FR-001〜FR-010、非機能要件 NFR-001〜NFR-024
- [仕様書](docs/仕様書.md) - 詳細な機能仕様、入出力仕様
- [設計書](docs/設計書.md) - システム構成、クラス図、シーケンス図
