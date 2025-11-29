# -*- coding: utf-8 -*-
"""
設定管理モジュール - アプリケーション設定と認証情報の一元管理

【機能要件】
- FR-007: 設定管理 - config.jsonから各種設定を読み込み・管理
- FR-008: 認証情報管理 - credentials.jsonからAPI認証情報を安全に読み込み

【仕様】（仕様書 1.4 参照）
- FR-007-01: 設定ファイル(config.json)の読み込み
- FR-007-02: サービスごとの有効/無効設定の管理
- FR-007-03: 分析設定（モデル、カテゴリ）の管理
- FR-007-04: 出力設定（フォーマット、保存先）の管理
- FR-008-01: 認証情報ファイル(credentials.json)の読み込み
- FR-008-02: サービスごとの認証情報（APIキー、トークン）の提供

【設計】（設計書 4.4 参照）
- デザインパターン: シングルトンパターン
- 目的: アプリケーション全体で同一の設定インスタンスを共有
- 設定ディレクトリ: INPUT/

【非機能要件】
- NFR-006: 設定外部化 - 設定値のハードコーディング禁止
- NFR-012: 認証情報保護 - credentials.jsonは.gitignoreで管理

【入力ファイル】
- config.json: アプリケーション設定（サービス、分析、出力）
- credentials.json: 認証情報（APIキー、トークン、ユーザー名）
"""

# JSONファイルを扱うための標準ライブラリをインポート
import json

# ファイルパス操作のための標準ライブラリをインポート
import os

# 型ヒントのためのTypingモジュールをインポート
from typing import Dict, Any, Optional


class ConfigLoader:
    """
    設定ファイル管理クラス - シングルトンパターン実装

    【機能要件】
    - FR-007: 設定管理
    - FR-008: 認証情報管理

    【設計】（設計書 4.4.1 参照）
    - デザインパターン: シングルトン
    - 責務: 設定ファイルの読み込み・キャッシュ・提供
    - インスタンス: アプリケーション全体で1つのみ

    【設定ファイル構造】
    config.json:
    {
        "services": {"github": {...}, "qiita": {...}, ...},
        "analysis": {"model": "gpt-4", ...},
        "output": {"format": "markdown", ...},
        "logging": {"level": "INFO", ...}
    }

    credentials.json:
    {
        "github": {"access_token": "..."},
        "qiita": {"username": "...", "access_token": "..."},
        "openai": {"api_key": "..."}
    }

    【使用例】
        config = ConfigLoader()
        github_config = config.get_service_config("github")
        api_key = config.get_openai_api_key()
    """

    # クラス変数としてシングルトンインスタンスを保持
    _instance: Optional['ConfigLoader'] = None

    # クラス変数として設定データを保持
    _config: Optional[Dict[str, Any]] = None

    # クラス変数として認証情報を保持
    _credentials: Optional[Dict[str, Any]] = None

    def __new__(cls, config_dir: str = None) -> 'ConfigLoader':
        """
        シングルトンインスタンス生成メソッド

        【設計】シングルトンパターンの実装
        - 初回呼び出し時のみインスタンスを生成
        - 2回目以降は既存インスタンスを返却

        Args:
            config_dir: 設定ディレクトリパス（省略時はINPUT/）

        Returns:
            ConfigLoader: 唯一のConfigLoaderインスタンス
        """
        # インスタンスがまだ存在しない場合のみ新規作成
        if cls._instance is None:
            # 親クラスの__new__メソッドを呼び出してインスタンスを作成
            cls._instance = super().__new__(cls)
        # 既存または新規のインスタンスを返す
        return cls._instance

    def __init__(self, config_dir: str = None) -> None:
        """
        ConfigLoader初期化 - 設定ファイル読み込み

        【処理フロー】
        1. 設定ディレクトリの決定（引数 or デフォルト: INPUT/）
        2. config.jsonの読み込み（FR-007-01）
        3. credentials.jsonの読み込み（FR-008-01）

        Args:
            config_dir: 設定ディレクトリパス（省略時はプロジェクトルート/INPUT/）

        【エラー処理】
        - ファイルが存在しない場合: 警告を出力し、空の辞書で初期化
        """
        # 既に設定が読み込まれている場合は、再読み込みをスキップ
        if self._config is not None and config_dir is None:
            # 初期化済みの場合は何もしない
            return

        # 設定ディレクトリが指定されていない場合はデフォルトパスを使用
        if config_dir is None:
            # 現在のスクリプトのディレクトリを取得
            current_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            # INPUTディレクトリをデフォルトの設定ディレクトリとして設定
            config_dir = os.path.join(current_dir, "INPUT")

        # 設定ディレクトリのパスをインスタンス変数に保存
        self._config_dir = config_dir

        # 設定ファイルのフルパスを構築
        config_path = os.path.join(config_dir, "config.json")

        # 認証情報ファイルのフルパスを構築
        credentials_path = os.path.join(config_dir, "credentials.json")

        # 設定ファイルを読み込む
        self._config = self._load_json_file(config_path)

        # 認証情報ファイルを読み込む
        self._credentials = self._load_json_file(credentials_path)

    def _load_json_file(self, file_path: str) -> Dict[str, Any]:
        """
        JSONファイル読み込み処理

        【非機能要件】NFR-003: ファイル入出力
        - エンコーディング: UTF-8
        - エラー時: 空の辞書を返却（処理継続）

        Args:
            file_path: 読み込むJSONファイルのパス

        Returns:
            Dict[str, Any]: パースされたJSON（失敗時は空の辞書）
        """
        # ファイルが存在するかチェック
        if not os.path.exists(file_path):
            # ファイルが存在しない場合は警告メッセージを出力
            print(f"# 警告: 設定ファイルが見つかりません: {file_path}")
            # 空の辞書を返す
            return {}

        # ファイルを開いて読み込む（UTF-8エンコーディングを指定）
        with open(file_path, 'r', encoding='utf-8') as file:
            # JSONファイルをパースして辞書として返す
            return json.load(file)

    def get_config(self) -> Dict[str, Any]:
        """
        # 全体の設定を取得するメソッド
        # config.jsonの内容を辞書として返す
        """
        # 設定辞書を返す（Noneの場合は空の辞書を返す）
        return self._config or {}

    def get_credentials(self) -> Dict[str, Any]:
        """
        # 全体の認証情報を取得するメソッド
        # credentials.jsonの内容を辞書として返す
        """
        # 認証情報辞書を返す（Noneの場合は空の辞書を返す）
        return self._credentials or {}

    def get_service_config(self, service_name: str) -> Dict[str, Any]:
        """
        サービス別設定取得（FR-007-02）

        Args:
            service_name: サービス名（"github", "qiita", "wantedly", "sankak"）

        Returns:
            Dict[str, Any]: サービス設定（enabled, api_base_url等）
        """
        # 設定からservicesセクションを取得し、指定されたサービスの設定を返す
        return self._config.get("services", {}).get(service_name, {})

    def get_service_credentials(self, service_name: str) -> Dict[str, Any]:
        """
        サービス別認証情報取得（FR-008-02）

        Args:
            service_name: サービス名（"github", "qiita", "wantedly", "sankak", "openai"）

        Returns:
            Dict[str, Any]: 認証情報（access_token, api_key, username等）
        """
        # 認証情報から指定されたサービスの認証情報を返す
        return self._credentials.get(service_name, {})

    def get_analysis_config(self) -> Dict[str, Any]:
        """
        AI分析設定取得（FR-007-03）

        【設定項目】
        - model: 使用するOpenAIモデル（gpt-4, gpt-4-turbo等）
        - categories: 分析カテゴリのリスト
        - language: 出力言語

        Returns:
            Dict[str, Any]: 分析設定
        """
        # 設定からanalysisセクションを取得して返す
        return self._config.get("analysis", {})

    def get_output_config(self) -> Dict[str, Any]:
        """
        出力設定取得（FR-007-04）

        【設定項目】
        - format: 出力フォーマット（markdown）
        - directory: 出力先ディレクトリ（OUTPUT/）
        - include_raw_data: 生データ含有フラグ

        Returns:
            Dict[str, Any]: 出力設定
        """
        # 設定からoutputセクションを取得して返す
        return self._config.get("output", {})

    def get_logging_config(self) -> Dict[str, Any]:
        """
        # ロギング設定を取得するメソッド
        # ログ出力に関する設定を辞書として返す
        """
        # 設定からloggingセクションを取得して返す
        return self._config.get("logging", {})

    def is_service_enabled(self, service_name: str) -> bool:
        """
        # 特定のサービスが有効かどうかを確認するメソッド
        # サービス名を指定して、有効/無効の真偽値を返す
        """
        # サービス設定を取得
        service_config = self.get_service_config(service_name)
        # enabledフラグを取得して返す（デフォルトはFalse）
        return service_config.get("enabled", False)

    def get_openai_api_key(self) -> str:
        """
        OpenAI APIキー取得（FR-008-02）

        【非機能要件】NFR-012: 認証情報保護
        - APIキーは credentials.json から読み込み
        - ソースコードへのハードコーディング禁止

        Returns:
            str: OpenAI APIキー（未設定時は空文字列）
        """
        # OpenAIの認証情報からapi_keyを取得して返す
        return self._credentials.get("openai", {}).get("api_key", "")

    def reload(self) -> None:
        """
        # 設定を再読み込みするメソッド
        # 設定ファイルの変更を反映させたい場合に使用する
        """
        # 設定をリセット
        self._config = None
        # 認証情報をリセット
        self._credentials = None
        # 再度初期化を実行
        self.__init__(self._config_dir)
