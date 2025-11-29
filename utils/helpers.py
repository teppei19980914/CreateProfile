# -*- coding: utf-8 -*-
"""
ヘルパー関数モジュール - 共通ユーティリティ関数群

【機能要件】各機能要件をサポートするユーティリティ
- FR-006: レポート生成 - ファイル保存、タイムスタンプ生成
- FR-007: 設定管理 - JSON読み書き、ディレクトリ管理

【設計】（設計書 4.4 参照）
- Utility Layer（ユーティリティ層）に属するモジュール
- 他のすべてのレイヤーから利用される共通機能を提供
- 純粋関数として実装（副作用を最小化）

【提供機能】
- タイムスタンプ生成: get_timestamp(), get_formatted_datetime()
- ディレクトリ管理: ensure_directory_exists(), get_project_root()
- JSON操作: save_json_file(), load_json_file()
- 文字列処理: sanitize_filename(), truncate_text()
- 辞書操作: merge_dicts()

【非機能要件】
- NFR-003: ファイル入出力 - UTF-8エンコーディング対応
- NFR-005: エラーハンドリング - 適切な例外処理
- NFR-017: コード品質 - 再利用可能な関数設計

【ディレクトリ構造】
- INPUT/: 設定ファイル、入力データ
- OUTPUT/: 分析結果、ログファイル
"""

# 日時操作のための標準ライブラリをインポート
from datetime import datetime

# ファイルパス操作のための標準ライブラリをインポート
import os

# JSONファイルを扱うための標準ライブラリをインポート
import json

# 型ヒントのためのTypingモジュールをインポート
from typing import Dict, Any, Optional


def get_timestamp(format_string: str = "%Y%m%d_%H%M%S") -> str:
    """
    タイムスタンプ生成関数

    【用途】FR-006（レポート生成）のファイル名生成
    - 出力ファイル名にタイムスタンプを付与
    - 例: profile_analysis_20240115_103045.md

    Args:
        format_string: 日時フォーマット（strftimeフォーマット）

    Returns:
        str: フォーマットされたタイムスタンプ文字列
    """
    # 現在の日時を取得
    now = datetime.now()
    # 指定されたフォーマットで文字列に変換して返す
    return now.strftime(format_string)


def get_formatted_datetime(format_string: str = "%Y年%m月%d日 %H:%M:%S") -> str:
    """
    人間可読日時フォーマット関数

    【用途】FR-006（レポート生成）のレポート内日時表示
    - レポートヘッダーの生成日時表示
    - 例: "2024年01月15日 10:30:45"

    Args:
        format_string: 日時フォーマット（日本語形式デフォルト）

    Returns:
        str: 人間が読みやすい形式の日時文字列
    """
    # 現在の日時を取得
    now = datetime.now()
    # 指定されたフォーマットで文字列に変換して返す
    return now.strftime(format_string)


def ensure_directory_exists(directory_path: str) -> bool:
    """
    ディレクトリ存在確認・作成関数

    【用途】
    - OUTPUT/ディレクトリの自動作成
    - ログファイル保存先の確保

    【非機能要件】NFR-005: エラーハンドリング
    - ディレクトリ作成失敗時も例外を投げずにFalseを返却

    Args:
        directory_path: 確認・作成するディレクトリパス

    Returns:
        bool: 成功時True、失敗時False
    """
    # ディレクトリが既に存在するかチェック
    if os.path.exists(directory_path):
        # 既に存在する場合はTrueを返す
        return True

    # ディレクトリを再帰的に作成を試みる
    try:
        # ディレクトリを作成（親ディレクトリも含めて）
        os.makedirs(directory_path)
        # 成功した場合はTrueを返す
        return True
    except OSError as e:
        # エラーが発生した場合はエラーメッセージを出力
        print(f"# エラー: ディレクトリの作成に失敗しました: {directory_path}")
        # エラーの詳細を出力
        print(f"# 詳細: {str(e)}")
        # 失敗した場合はFalseを返す
        return False


def save_json_file(data: Dict[str, Any], file_path: str, indent: int = 4) -> bool:
    """
    JSON保存関数

    【用途】
    - 収集データの中間保存
    - デバッグ用データ出力

    【非機能要件】
    - NFR-003: UTF-8エンコーディング使用
    - NFR-005: エラーハンドリング（失敗時False返却）

    Args:
        data: 保存するデータ（辞書形式）
        file_path: 保存先ファイルパス
        indent: インデント幅（デフォルト4）

    Returns:
        bool: 成功時True、失敗時False

    【注意】ensure_ascii=False で日本語を正しく保存
    """
    # ファイル保存を試みる
    try:
        # 親ディレクトリのパスを取得
        parent_dir = os.path.dirname(file_path)
        # 親ディレクトリが存在することを確認
        if parent_dir and not os.path.exists(parent_dir):
            # 親ディレクトリが存在しない場合は作成
            os.makedirs(parent_dir)
        # ファイルを開いて書き込む（UTF-8エンコーディングを指定）
        with open(file_path, 'w', encoding='utf-8') as file:
            # JSONとして書き込む（日本語を正しく表示するためにensure_ascii=False）
            json.dump(data, file, ensure_ascii=False, indent=indent)
        # 成功した場合はTrueを返す
        return True
    except (IOError, OSError) as e:
        # エラーが発生した場合はエラーメッセージを出力
        print(f"# エラー: JSONファイルの保存に失敗しました: {file_path}")
        # エラーの詳細を出力
        print(f"# 詳細: {str(e)}")
        # 失敗した場合はFalseを返す
        return False


def load_json_file(file_path: str) -> Optional[Dict[str, Any]]:
    """
    JSON読み込み関数

    【用途】
    - 保存済み収集データの読み込み
    - 中間ファイルの読み込み

    【非機能要件】
    - NFR-003: UTF-8エンコーディング使用
    - NFR-005: エラーハンドリング（失敗時None返却）

    Args:
        file_path: 読み込むJSONファイルパス

    Returns:
        Optional[Dict[str, Any]]: パースされたデータ（失敗時None）
    """
    # ファイルが存在するかチェック
    if not os.path.exists(file_path):
        # ファイルが存在しない場合はNoneを返す
        return None

    # ファイル読み込みを試みる
    try:
        # ファイルを開いて読み込む（UTF-8エンコーディングを指定）
        with open(file_path, 'r', encoding='utf-8') as file:
            # JSONをパースして辞書として返す
            return json.load(file)
    except (IOError, json.JSONDecodeError) as e:
        # エラーが発生した場合はエラーメッセージを出力
        print(f"# エラー: JSONファイルの読み込みに失敗しました: {file_path}")
        # エラーの詳細を出力
        print(f"# 詳細: {str(e)}")
        # 失敗した場合はNoneを返す
        return None


def sanitize_filename(filename: str) -> str:
    """
    ファイル名サニタイズ関数

    【用途】FR-006（レポート生成）
    - ユーザー名を含むファイル名の安全化
    - OS依存の無効文字を除去

    【処理】
    - 無効文字: < > : " / \\ | ? * をアンダースコアに置換
    - 先頭・末尾の空白を除去

    Args:
        filename: サニタイズ前のファイル名

    Returns:
        str: 安全なファイル名
    """
    # ファイル名として使用できない文字のリスト
    invalid_chars = ['<', '>', ':', '"', '/', '\\', '|', '?', '*']
    # 結果を格納する変数を初期化
    result = filename
    # 各無効文字をアンダースコアに置換
    for char in invalid_chars:
        # 無効文字をアンダースコアに置換
        result = result.replace(char, '_')
    # 先頭と末尾の空白を除去して返す
    return result.strip()


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    テキスト切り詰め関数

    【用途】
    - ログ出力時の長文省略
    - プレビュー表示

    Args:
        text: 切り詰め対象テキスト
        max_length: 最大文字数（デフォルト100）
        suffix: 切り詰め時の接尾辞（デフォルト"..."）

    Returns:
        str: 切り詰められたテキスト（max_length以下なら元のまま）
    """
    # テキストが最大長以下の場合はそのまま返す
    if len(text) <= max_length:
        # 元のテキストをそのまま返す
        return text
    # テキストを切り詰めて接尾辞を追加して返す
    return text[:max_length - len(suffix)] + suffix


def merge_dicts(dict1: Dict[str, Any], dict2: Dict[str, Any]) -> Dict[str, Any]:
    """
    辞書マージ関数

    【用途】
    - 複数サービスの収集データ統合
    - デフォルト設定とユーザー設定のマージ

    Args:
        dict1: ベース辞書
        dict2: 上書き用辞書（dict1の値を上書き）

    Returns:
        Dict[str, Any]: マージされた新しい辞書（元の辞書は変更しない）
    """
    # dict1のコピーを作成
    result = dict1.copy()
    # dict2の内容をマージ
    result.update(dict2)
    # マージ結果を返す
    return result


def get_project_root() -> str:
    """
    プロジェクトルート取得関数

    【用途】
    - 相対パス解決のベースディレクトリ取得
    - INPUT/, OUTPUT/ディレクトリパスの構築

    【算出方法】
    - このファイル(helpers.py)の親の親ディレクトリ
    - utils/ → CreateProfile/ (プロジェクトルート)

    Returns:
        str: プロジェクトルートの絶対パス
    """
    # このファイルの親の親ディレクトリ（プロジェクトルート）を取得
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def get_input_dir() -> str:
    """
    INPUTディレクトリパス取得関数

    【用途】FR-007, FR-008（設定管理、認証情報管理）
    - config.json の保存場所
    - credentials.json の保存場所

    Returns:
        str: INPUT/ディレクトリの絶対パス
    """
    # プロジェクトルートからINPUTディレクトリのパスを構築して返す
    return os.path.join(get_project_root(), "INPUT")


def get_output_dir() -> str:
    """
    OUTPUTディレクトリパス取得関数

    【用途】FR-006（レポート生成）、FR-009（ログ出力）
    - 分析レポート(Markdown)の保存先
    - ログファイルの保存先

    Returns:
        str: OUTPUT/ディレクトリの絶対パス
    """
    # プロジェクトルートからOUTPUTディレクトリのパスを構築して返す
    return os.path.join(get_project_root(), "OUTPUT")
