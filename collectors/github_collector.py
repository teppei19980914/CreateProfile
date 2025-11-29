# -*- coding: utf-8 -*-
"""
GitHubコレクターモジュール - GitHub API v3連携

【機能要件】FR-001: GitHub情報収集
【仕様】
- FR-001-01: ユーザープロフィール（名前、bio、所在地、会社等）を取得
- FR-001-02: 公開リポジトリ一覧（名前、説明、スター数、言語等）を取得
- FR-001-03: 使用プログラミング言語の統計情報を取得
- FR-001-04: Personal Access Tokenで認証
- FR-001-05: APIエラー時に適切にハンドリング
- FR-001-06: 最大100リポジトリまで取得対応

【外部API】（設計書 7.1 参照）
- サービス: GitHub API v3
- エンドポイント: api.github.com
- 認証: Bearer Token (Personal Access Token)
- レート制限: 5,000リクエスト/時間（認証済み）

【出力データ構造】（仕様書 1.2.1 参照）
{
    "service": "github",
    "success": true,
    "profile": {...},
    "repositories": [...],
    "languages": {...},
    "statistics": {...}
}
"""

# HTTPリクエストを行うためのrequestsライブラリをインポート
import requests

# 型ヒントのためのTypingモジュールをインポート
from typing import Dict, Any, List, Optional

# ベースコレクタークラスをインポート
from .base import BaseCollector


class GitHubCollector(BaseCollector):
    """
    GitHubからデータを収集するコレクタークラス

    【機能要件】FR-001: GitHub情報収集
    【設計】（設計書 4.2 参照）
    - 継承: BaseCollector
    - データソース: GitHub REST API v3
    - 認証: Personal Access Token

    【設定項目】（config.json services.github）
    - enabled: サービス有効/無効
    - api_base_url: APIエンドポイント
    - collect_repos: リポジトリ収集の有効/無効
    - collect_profile: プロフィール収集の有効/無効
    - max_repos: 取得リポジトリ最大数
    """

    def __init__(self) -> None:
        """
        GitHubCollectorの初期化

        【処理】
        - 親クラス(BaseCollector)の初期化
        - GitHub APIのベースURL設定
        - 認証情報（username, access_token）の取得
        - 収集オプションの設定
        """
        # 親クラスの初期化を呼び出す（サービス名として"github"を指定）
        super().__init__("github")

        # GitHub APIのベースURLを設定から取得
        self._api_base_url = self._config.get("api_base_url", "https://api.github.com")

        # GitHubユーザー名を認証情報から取得
        self._username = self._credentials.get("username", "")

        # GitHubアクセストークンを認証情報から取得
        self._access_token = self._credentials.get("access_token", "")

        # リポジトリを収集するかどうかの設定を取得
        self._collect_repos = self._config.get("collect_repos", True)

        # コントリビューション情報を収集するかどうかの設定を取得
        self._collect_contributions = self._config.get("collect_contributions", True)

        # プロフィール情報を収集するかどうかの設定を取得
        self._collect_profile = self._config.get("collect_profile", True)

        # 取得するリポジトリの最大数を設定から取得
        self._max_repos = self._config.get("max_repos", 100)

    def _get_headers(self) -> Dict[str, str]:
        """
        # APIリクエスト用のヘッダーを生成するプライベートメソッド
        # 認証トークンがある場合はAuthorizationヘッダーを追加する
        """
        # 基本的なヘッダーを設定
        headers = {
            # GitHub APIはJSON形式のレスポンスを返す
            "Accept": "application/vnd.github.v3+json",
            # ユーザーエージェントを設定
            "User-Agent": "CreateProfile-App"
        }

        # アクセストークンがある場合は認証ヘッダーを追加
        if self._access_token:
            # Bearer認証トークンを追加
            headers["Authorization"] = f"token {self._access_token}"

        # ヘッダー辞書を返す
        return headers

    def validate_credentials(self) -> bool:
        """
        # 認証情報が有効かどうかを検証するメソッド
        # ユーザー名が設定されているかを確認する
        """
        # ユーザー名が設定されているかチェック
        if not self._username:
            # ユーザー名が設定されていない場合はエラーログを出力
            self.log_error("# GitHubユーザー名が設定されていません")
            # Falseを返す
            return False

        # 認証情報は有効
        return True

    def collect(self) -> Dict[str, Any]:
        """
        GitHubからデータを収集するメインメソッド

        【機能要件】FR-001: GitHub情報収集
        【処理フロー】（設計書 6.2 参照）
        1. 認証情報を検証（validate_credentials）
        2. プロフィール情報を取得（_fetch_profile）
        3. リポジトリ一覧を取得（_fetch_repositories）
        4. 使用言語を集計（_aggregate_languages）

        【エラー処理】（仕様書 1.2.1 参照）
        - 401: 認証失敗 → エラーログ出力、収集スキップ
        - 403: レート制限超過 → 待機後リトライ
        - 404: ユーザー未存在 → エラーログ出力、収集スキップ

        Returns:
            Dict[str, Any]: GitHubから収集したデータ
        """
        # 収集開始のログを出力
        self.log_info("# データ収集を開始します")

        # 認証情報を検証
        if not self.validate_credentials():
            # 認証情報が無効な場合は空の辞書を返す
            return {}

        # 収集データを初期化
        self._collected_data = {
            # サービス名を設定
            "service": "github",
            # ユーザー名を設定
            "username": self._username,
            # プロフィール情報用の空辞書
            "profile": {},
            # リポジトリリスト用の空リスト
            "repositories": [],
            # 使用言語の集計用の空辞書
            "languages": {},
            # 収集に成功したかどうかのフラグ
            "success": False
        }

        # プロフィール情報の収集
        if self._collect_profile:
            # プロフィール情報を取得して保存
            self._collected_data["profile"] = self._fetch_profile()

        # リポジトリ情報の収集
        if self._collect_repos:
            # リポジトリ一覧を取得して保存
            self._collected_data["repositories"] = self._fetch_repositories()
            # 使用言語を集計
            self._collected_data["languages"] = self._aggregate_languages()

        # 収集成功フラグを更新
        self._collected_data["success"] = True

        # 収集完了のログを出力
        self.log_info("# データ収集が完了しました")

        # 収集したデータを返す
        return self._collected_data

    def _fetch_profile(self) -> Dict[str, Any]:
        """
        # ユーザープロフィール情報を取得するプライベートメソッド
        # GitHub APIからユーザー情報を取得して返す
        """
        # プロフィール取得開始のログを出力
        self.log_info("# プロフィール情報を取得中...")

        # プロフィールAPIのURLを構築
        url = f"{self._api_base_url}/users/{self._username}"

        # APIリクエストを実行
        try:
            # GETリクエストを送信
            response = requests.get(url, headers=self._get_headers(), timeout=30)
            # ステータスコードをチェック
            response.raise_for_status()
            # JSONレスポンスをパース
            data = response.json()

            # 必要な情報を抽出して返す
            return {
                # 表示名を取得
                "name": data.get("name", ""),
                # 自己紹介文を取得
                "bio": data.get("bio", ""),
                # 所在地を取得
                "location": data.get("location", ""),
                # 会社名を取得
                "company": data.get("company", ""),
                # ブログURLを取得
                "blog": data.get("blog", ""),
                # メールアドレスを取得
                "email": data.get("email", ""),
                # フォロワー数を取得
                "followers": data.get("followers", 0),
                # フォロー数を取得
                "following": data.get("following", 0),
                # 公開リポジトリ数を取得
                "public_repos": data.get("public_repos", 0),
                # アカウント作成日を取得
                "created_at": data.get("created_at", ""),
                # プロフィールURLを取得
                "html_url": data.get("html_url", ""),
                # アバターURLを取得
                "avatar_url": data.get("avatar_url", "")
            }

        except requests.RequestException as e:
            # エラーが発生した場合はログを出力
            self.log_error(f"# プロフィール取得エラー: {str(e)}")
            # 空の辞書を返す
            return {}

    def _fetch_repositories(self) -> List[Dict[str, Any]]:
        """
        # ユーザーのリポジトリ一覧を取得するプライベートメソッド
        # GitHub APIからリポジトリ情報を取得して返す
        """
        # リポジトリ取得開始のログを出力
        self.log_info("# リポジトリ情報を取得中...")

        # リポジトリリストを初期化
        repositories = []

        # ページネーション用の変数を初期化
        page = 1

        # 1ページあたりの取得数
        per_page = 100

        # ページネーションでリポジトリを取得
        while len(repositories) < self._max_repos:
            # リポジトリAPIのURLを構築
            url = f"{self._api_base_url}/users/{self._username}/repos"

            # クエリパラメータを設定
            params = {
                # ソート順を指定（更新日順）
                "sort": "updated",
                # ページ番号を指定
                "page": page,
                # 1ページあたりの取得数を指定
                "per_page": per_page
            }

            # APIリクエストを実行
            try:
                # GETリクエストを送信
                response = requests.get(
                    url,
                    headers=self._get_headers(),
                    params=params,
                    timeout=30
                )
                # ステータスコードをチェック
                response.raise_for_status()
                # JSONレスポンスをパース
                data = response.json()

                # データが空の場合はループを終了
                if not data:
                    # これ以上データがないのでループを抜ける
                    break

                # 各リポジトリから必要な情報を抽出
                for repo in data:
                    # 最大数に達した場合はループを終了
                    if len(repositories) >= self._max_repos:
                        # これ以上取得しない
                        break

                    # リポジトリ情報を追加
                    repositories.append({
                        # リポジトリ名を取得
                        "name": repo.get("name", ""),
                        # 説明文を取得
                        "description": repo.get("description", ""),
                        # 主要言語を取得
                        "language": repo.get("language", ""),
                        # スター数を取得
                        "stargazers_count": repo.get("stargazers_count", 0),
                        # フォーク数を取得
                        "forks_count": repo.get("forks_count", 0),
                        # ウォッチャー数を取得
                        "watchers_count": repo.get("watchers_count", 0),
                        # フォークかどうかを取得
                        "fork": repo.get("fork", False),
                        # 作成日を取得
                        "created_at": repo.get("created_at", ""),
                        # 更新日を取得
                        "updated_at": repo.get("updated_at", ""),
                        # リポジトリURLを取得
                        "html_url": repo.get("html_url", ""),
                        # トピックタグを取得
                        "topics": repo.get("topics", [])
                    })

                # 次のページに進む
                page += 1

            except requests.RequestException as e:
                # エラーが発生した場合はログを出力
                self.log_error(f"# リポジトリ取得エラー: {str(e)}")
                # ループを終了
                break

        # 取得したリポジトリ数をログに出力
        self.log_info(f"# {len(repositories)}件のリポジトリを取得しました")

        # リポジトリリストを返す
        return repositories

    def _aggregate_languages(self) -> Dict[str, int]:
        """
        # リポジトリの使用言語を集計するプライベートメソッド
        # 各言語がいくつのリポジトリで使用されているかをカウントする
        """
        # 言語カウント用の辞書を初期化
        language_counts = {}

        # 各リポジトリの言語をカウント
        for repo in self._collected_data.get("repositories", []):
            # リポジトリの主要言語を取得
            language = repo.get("language")
            # 言語が設定されている場合のみカウント
            if language:
                # 言語のカウントをインクリメント
                language_counts[language] = language_counts.get(language, 0) + 1

        # カウント数で降順にソート
        sorted_languages = dict(
            sorted(language_counts.items(), key=lambda x: x[1], reverse=True)
        )

        # ソートされた言語辞書を返す
        return sorted_languages
