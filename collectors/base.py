# -*- coding: utf-8 -*-
"""
ベースコレクターモジュール - 全Collectorの抽象基底クラス

【設計】
- Collection Layer（収集層）の基盤となる抽象基底クラス
- 設計原則: 開放閉鎖原則(OCP) - 新規Collectorの追加が容易
- 設計原則: 依存性逆転原則(DIP) - 具象クラスではなく抽象に依存

【責務】
- 全Collectorに共通のインターフェースを定義
- 設定ファイル・認証情報の読み込み機能を提供
- ログ出力のヘルパーメソッドを提供

【拡張方法】（設計書 10.1 参照）
1. このクラスを継承した新規Collectorクラスを作成
2. collect()とvalidate_credentials()を実装
3. config.jsonにサービス設定を追加
4. CreateProfile.pyにインポートを追加
"""

# 抽象基底クラスを使用するためのabcモジュールをインポート
from abc import ABC, abstractmethod

# 型ヒントのためのTypingモジュールをインポート
from typing import Dict, Any, Optional

# ロギング機能を使用するためのloggingモジュールをインポート
import logging

# 設定読み込み用のConfigLoaderをインポート
from utils.config import ConfigLoader

# ロガー取得用の関数をインポート
from utils.logger import get_logger


class BaseCollector(ABC):
    """
    全Collectorの抽象基底クラス

    【設計】（設計書 4.1 参照）
    - プロパティ: service_name, config, credentials, logger
    - 抽象メソッド: collect(), validate_credentials()
    - 具象メソッド: is_enabled(), log_info(), log_error(), log_warning(), log_debug()

    【継承クラス】
    - GitHubCollector: GitHub API連携
    - QiitaCollector: Qiita API連携
    - WantedlyCollector: Wantedly スクレイピング
    - SankakCollector: サンカク ファイル読込
    """

    def __init__(self, service_name: str) -> None:
        """
        ベースコレクターの初期化

        【処理】
        - サービス名の設定
        - ConfigLoaderからサービス設定を取得
        - ConfigLoaderから認証情報を取得
        - ロガーの初期化

        Args:
            service_name: サービス識別名（github, qiita, wantedly, sankak等）
        """
        # サービス名をインスタンス変数に保存
        self._service_name = service_name

        # 設定ローダーのインスタンスを取得
        self._config_loader = ConfigLoader()

        # このサービス用の設定を取得
        self._config = self._config_loader.get_service_config(service_name)

        # このサービス用の認証情報を取得
        self._credentials = self._config_loader.get_service_credentials(service_name)

        # ロガーを取得
        self._logger = get_logger()

        # 収集したデータを保存する辞書を初期化
        self._collected_data: Dict[str, Any] = {}

    @property
    def service_name(self) -> str:
        """
        # サービス名を取得するプロパティ
        # このコレクターが担当するサービスの名前を返す
        """
        # サービス名を返す
        return self._service_name

    @property
    def is_enabled(self) -> bool:
        """
        # サービスが有効かどうかを確認するプロパティ
        # config.jsonで有効に設定されているかを返す
        """
        # 設定からenabledフラグを取得して返す
        return self._config.get("enabled", False)

    @abstractmethod
    def collect(self) -> Dict[str, Any]:
        """
        データを収集する抽象メソッド（サブクラスで実装必須）

        【機能要件】FR-001〜FR-004: データ収集機能
        【仕様】
        - 各サービスのAPIまたはスクレイピングでデータを取得
        - 取得データをサービス固有の構造化された辞書で返却
        - 成功時: {"service": "xxx", "success": True, ...data}
        - 失敗時: {"service": "xxx", "success": False, "error": "..."}

        Returns:
            Dict[str, Any]: 収集データの辞書
        """
        pass

    @abstractmethod
    def validate_credentials(self) -> bool:
        """
        認証情報の有効性を検証する抽象メソッド（サブクラスで実装必須）

        【仕様】
        - 必須の認証情報が設定されているかチェック
        - 可能であればAPI疎通テストを実行
        - 無効な場合はエラーログを出力

        Returns:
            bool: 認証情報が有効な場合True
        """
        pass

    def get_collected_data(self) -> Dict[str, Any]:
        """
        # 収集したデータを取得するメソッド
        # collectメソッド実行後に収集されたデータを返す
        """
        # 収集したデータを返す
        return self._collected_data

    def log_info(self, message: str) -> None:
        """
        # 情報レベルのログを出力するヘルパーメソッド
        # サービス名をプレフィックスとして追加する
        """
        # サービス名付きのログメッセージを出力
        self._logger.info(f"[{self._service_name}] {message}")

    def log_error(self, message: str) -> None:
        """
        # エラーレベルのログを出力するヘルパーメソッド
        # サービス名をプレフィックスとして追加する
        """
        # サービス名付きのエラーログメッセージを出力
        self._logger.error(f"[{self._service_name}] {message}")

    def log_warning(self, message: str) -> None:
        """
        # 警告レベルのログを出力するヘルパーメソッド
        # サービス名をプレフィックスとして追加する
        """
        # サービス名付きの警告ログメッセージを出力
        self._logger.warning(f"[{self._service_name}] {message}")

    def log_debug(self, message: str) -> None:
        """
        # デバッグレベルのログを出力するヘルパーメソッド
        # サービス名をプレフィックスとして追加する
        """
        # サービス名付きのデバッグログメッセージを出力
        self._logger.debug(f"[{self._service_name}] {message}")
