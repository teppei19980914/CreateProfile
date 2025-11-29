# -*- coding: utf-8 -*-
"""
ログ出力モジュール - アプリケーションログの設定と管理

【機能要件】FR-009: ログ出力
【仕様】（仕様書 1.4 参照）
- FR-009-01: 処理開始・終了のログ出力
- FR-009-02: エラー発生時の詳細ログ出力
- FR-009-03: ログレベルの設定（DEBUG/INFO/WARNING/ERROR/CRITICAL）
- FR-009-04: ファイルへのログ保存（オプション）

【設計】（設計書 4.4 参照）
- Utility Layer（ユーティリティ層）に属するモジュール
- Python標準のloggingモジュールをラップ
- コンソール出力とファイル出力の両方に対応

【非機能要件】
- NFR-019: デバッグログ - トラブルシューティング用の詳細ログ
- NFR-020: エラーログ - エラー発生時の完全な情報記録

【ログフォーマット】
- 形式: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
- 例: "2024-01-15 10:30:45,123 - CreateProfile - INFO - データ収集を開始します"

【出力先】
- コンソール: 標準出力（StreamHandler）
- ファイル: OUTPUT/ディレクトリ（FileHandler、オプション）
"""

# Python標準のロギングライブラリをインポート
import logging

# ファイルパス操作のための標準ライブラリをインポート
import os

# 日時操作のための標準ライブラリをインポート
from datetime import datetime

# 型ヒントのためのTypingモジュールをインポート
from typing import Optional


def setup_logger(
    name: str = "CreateProfile",
    log_level: str = "INFO",
    log_file: Optional[str] = None,
    output_dir: Optional[str] = None
) -> logging.Logger:
    """
    ロガーセットアップ関数 - ログ出力環境を構築

    【機能要件】FR-009: ログ出力
    - FR-009-01: 処理開始・終了のログ
    - FR-009-02: エラー詳細ログ
    - FR-009-03: ログレベル設定
    - FR-009-04: ファイル保存

    【処理フロー】
    1. ロガーインスタンス取得（既存があれば再利用）
    2. ログレベル設定
    3. コンソールハンドラ追加（StreamHandler）
    4. ファイルハンドラ追加（オプション: FileHandler）

    Args:
        name: ロガー名（デフォルト: "CreateProfile"）
        log_level: ログレベル（DEBUG/INFO/WARNING/ERROR/CRITICAL）
        log_file: ログファイル名（省略時はファイル出力なし）
        output_dir: 出力ディレクトリ（省略時はOUTPUT/）

    Returns:
        logging.Logger: 設定済みロガーインスタンス

    【使用例】
        logger = setup_logger("CreateProfile", "DEBUG", "app.log")
        logger.info("処理を開始します")
    """
    # ロガーインスタンスを取得（既存のロガーがあればそれを返す）
    logger = logging.getLogger(name)

    # 既にハンドラが設定されている場合は、そのまま返す（重複設定を防ぐ）
    if logger.handlers:
        # 既存のロガーをそのまま返す
        return logger

    # ログレベル文字列を対応するログレベル定数に変換するマッピング
    log_level_mapping = {
        # DEBUGレベル：詳細なデバッグ情報
        "DEBUG": logging.DEBUG,
        # INFOレベル：一般的な情報
        "INFO": logging.INFO,
        # WARNINGレベル：警告情報
        "WARNING": logging.WARNING,
        # ERRORレベル：エラー情報
        "ERROR": logging.ERROR,
        # CRITICALレベル：重大なエラー情報
        "CRITICAL": logging.CRITICAL
    }

    # 指定されたログレベルを取得（無効な場合はINFOをデフォルトとして使用）
    level = log_level_mapping.get(log_level.upper(), logging.INFO)

    # ロガーのログレベルを設定
    logger.setLevel(level)

    # ログフォーマットを定義（タイムスタンプ、ロガー名、レベル、メッセージ）
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    # ログフォーマッターを作成
    formatter = logging.Formatter(log_format)

    # コンソール出力用のハンドラを作成
    console_handler = logging.StreamHandler()

    # コンソールハンドラのログレベルを設定
    console_handler.setLevel(level)

    # コンソールハンドラにフォーマッターを設定
    console_handler.setFormatter(formatter)

    # ロガーにコンソールハンドラを追加
    logger.addHandler(console_handler)

    # ログファイルが指定されている場合は、ファイルハンドラも追加
    if log_file:
        # 出力ディレクトリが指定されていない場合はデフォルトパスを使用
        if output_dir is None:
            # 現在のスクリプトのディレクトリを取得
            current_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            # OUTPUTディレクトリをデフォルトの出力ディレクトリとして設定
            output_dir = os.path.join(current_dir, "OUTPUT")

        # 出力ディレクトリが存在しない場合は作成
        if not os.path.exists(output_dir):
            # ディレクトリを再帰的に作成
            os.makedirs(output_dir)

        # ログファイルのフルパスを構築
        log_file_path = os.path.join(output_dir, log_file)

        # ファイル出力用のハンドラを作成（UTF-8エンコーディングを指定）
        file_handler = logging.FileHandler(log_file_path, encoding='utf-8')

        # ファイルハンドラのログレベルを設定
        file_handler.setLevel(level)

        # ファイルハンドラにフォーマッターを設定
        file_handler.setFormatter(formatter)

        # ロガーにファイルハンドラを追加
        logger.addHandler(file_handler)

        # ログファイルパスをログに出力
        logger.info(f"# ログファイルを作成しました: {log_file_path}")

    # 設定済みのロガーを返す
    return logger


def get_logger(name: str = "CreateProfile") -> logging.Logger:
    """
    既存ロガー取得関数

    【用途】
    - setup_logger()で作成済みのロガーを取得
    - 各モジュールからのログ出力に使用

    Args:
        name: ロガー名（setup_logger()で指定した名前と同じにする）

    Returns:
        logging.Logger: ロガーインスタンス
    """
    # 指定された名前のロガーを取得して返す
    return logging.getLogger(name)
