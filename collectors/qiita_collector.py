# -*- coding: utf-8 -*-
"""
Qiitaコレクターモジュール - Qiita API v2連携

【機能要件】FR-002: Qiita情報収集
【仕様】
- FR-002-01: ユーザープロフィール（名前、説明、フォロワー数等）を取得
- FR-002-02: 投稿記事一覧（タイトル、いいね数、タグ等）を取得
- FR-002-03: 記事本文を取得（オプション: collect_article_content）
- FR-002-04: 使用タグの統計情報を集計
- FR-002-05: APIトークンで認証

【外部API】（設計書 7.1 参照）
- サービス: Qiita API v2
- エンドポイント: qiita.com/api/v2
- 認証: Bearer Token

【出力データ構造】（仕様書 1.2.2 参照）
{
    "service": "qiita",
    "success": true,
    "profile": {...},
    "articles": [...],
    "tags": {...},
    "statistics": {...}
}
"""

# HTTPリクエストを行うためのrequestsライブラリをインポート
import requests

# 型ヒントのためのTypingモジュールをインポート
from typing import Dict, Any, List, Optional

# ベースコレクタークラスをインポート
from .base import BaseCollector


class QiitaCollector(BaseCollector):
    """
    Qiitaからデータを収集するコレクタークラス

    【機能要件】FR-002: Qiita情報収集
    【設計】（設計書 4.2 参照）
    - 継承: BaseCollector
    - データソース: Qiita REST API v2
    - 認証: Bearer Token

    【設定項目】（config.json services.qiita）
    - enabled: サービス有効/無効
    - api_base_url: APIエンドポイント
    - collect_articles: 記事収集の有効/無効
    - collect_article_content: 記事本文収集の有効/無効
    - max_articles: 取得記事最大数
    """

    def __init__(self) -> None:
        """
        QiitaCollectorの初期化

        【処理】
        - 親クラス(BaseCollector)の初期化
        - Qiita APIのベースURL設定
        - 認証情報（username, access_token）の取得
        - 収集オプションの設定
        """
        # 親クラスの初期化を呼び出す（サービス名として"qiita"を指定）
        super().__init__("qiita")

        # Qiita APIのベースURLを設定から取得
        self._api_base_url = self._config.get("api_base_url", "https://qiita.com/api/v2")

        # Qiitaユーザー名を認証情報から取得
        self._username = self._credentials.get("username", "")

        # Qiitaアクセストークンを認証情報から取得
        self._access_token = self._credentials.get("access_token", "")

        # 記事を収集するかどうかの設定を取得
        self._collect_articles = self._config.get("collect_articles", True)

        # プロフィール情報を収集するかどうかの設定を取得
        self._collect_profile = self._config.get("collect_profile", True)

        # 取得する記事の最大数を設定から取得
        self._max_articles = self._config.get("max_articles", 100)

        # 記事の本文を収集するかどうかの設定を取得
        self._collect_article_content = self._config.get("collect_article_content", False)

    def _get_headers(self) -> Dict[str, str]:
        """
        # APIリクエスト用のヘッダーを生成するプライベートメソッド
        # 認証トークンがある場合はAuthorizationヘッダーを追加する
        """
        # 基本的なヘッダーを設定
        headers = {
            # コンテンツタイプをJSONに設定
            "Content-Type": "application/json"
        }

        # アクセストークンがある場合は認証ヘッダーを追加
        if self._access_token:
            # Bearer認証トークンを追加
            headers["Authorization"] = f"Bearer {self._access_token}"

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
            self.log_error("# Qiitaユーザー名が設定されていません")
            # Falseを返す
            return False

        # 認証情報は有効
        return True

    def collect(self) -> Dict[str, Any]:
        """
        # Qiitaからデータを収集するメインメソッド
        # プロフィール、記事情報などを取得して返す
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
            "service": "qiita",
            # ユーザー名を設定
            "username": self._username,
            # プロフィール情報用の空辞書
            "profile": {},
            # 記事リスト用の空リスト
            "articles": [],
            # タグの集計用の空辞書
            "tags": {},
            # 収集に成功したかどうかのフラグ
            "success": False
        }

        # プロフィール情報の収集
        if self._collect_profile:
            # プロフィール情報を取得して保存
            self._collected_data["profile"] = self._fetch_profile()

        # 記事情報の収集
        if self._collect_articles:
            # 記事一覧を取得して保存
            self._collected_data["articles"] = self._fetch_articles()
            # タグを集計
            self._collected_data["tags"] = self._aggregate_tags()

        # 収集成功フラグを更新
        self._collected_data["success"] = True

        # 収集完了のログを出力
        self.log_info("# データ収集が完了しました")

        # 収集したデータを返す
        return self._collected_data

    def _fetch_profile(self) -> Dict[str, Any]:
        """
        # ユーザープロフィール情報を取得するプライベートメソッド
        # Qiita APIからユーザー情報を取得して返す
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
                "description": data.get("description", ""),
                # 所在地を取得
                "location": data.get("location", ""),
                # 所属組織を取得
                "organization": data.get("organization", ""),
                # フォロワー数を取得
                "followers_count": data.get("followers_count", 0),
                # フォロー数を取得
                "followees_count": data.get("followees_count", 0),
                # 投稿記事数を取得
                "items_count": data.get("items_count", 0),
                # GitHubユーザー名を取得
                "github_login_name": data.get("github_login_name", ""),
                # Twitterユーザー名を取得
                "twitter_screen_name": data.get("twitter_screen_name", ""),
                # WebサイトURLを取得
                "website_url": data.get("website_url", ""),
                # プロフィール画像URLを取得
                "profile_image_url": data.get("profile_image_url", "")
            }

        except requests.RequestException as e:
            # エラーが発生した場合はログを出力
            self.log_error(f"# プロフィール取得エラー: {str(e)}")
            # 空の辞書を返す
            return {}

    def _fetch_articles(self) -> List[Dict[str, Any]]:
        """
        # ユーザーの記事一覧を取得するプライベートメソッド
        # Qiita APIから記事情報を取得して返す
        """
        # 記事取得開始のログを出力
        self.log_info("# 記事情報を取得中...")

        # 記事リストを初期化
        articles = []

        # ページネーション用の変数を初期化
        page = 1

        # 1ページあたりの取得数
        per_page = 100

        # ページネーションで記事を取得
        while len(articles) < self._max_articles:
            # 記事APIのURLを構築
            url = f"{self._api_base_url}/users/{self._username}/items"

            # クエリパラメータを設定
            params = {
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

                # 各記事から必要な情報を抽出
                for article in data:
                    # 最大数に達した場合はループを終了
                    if len(articles) >= self._max_articles:
                        # これ以上取得しない
                        break

                    # タグ名のリストを作成
                    tags = [tag.get("name", "") for tag in article.get("tags", [])]

                    # 記事情報を追加
                    article_data = {
                        # 記事タイトルを取得
                        "title": article.get("title", ""),
                        # 記事URLを取得
                        "url": article.get("url", ""),
                        # いいね数を取得
                        "likes_count": article.get("likes_count", 0),
                        # ストック数を取得
                        "stocks_count": article.get("stocks_count", 0),
                        # コメント数を取得
                        "comments_count": article.get("comments_count", 0),
                        # タグリストを設定
                        "tags": tags,
                        # 作成日を取得
                        "created_at": article.get("created_at", ""),
                        # 更新日を取得
                        "updated_at": article.get("updated_at", ""),
                        # プライベート記事かどうかを取得
                        "private": article.get("private", False)
                    }

                    # 記事本文を収集する設定の場合はbodyを追加
                    if self._collect_article_content:
                        # Markdown形式の本文を取得
                        article_data["body"] = article.get("body", "")

                    # 記事情報をリストに追加
                    articles.append(article_data)

                # 次のページに進む
                page += 1

            except requests.RequestException as e:
                # エラーが発生した場合はログを出力
                self.log_error(f"# 記事取得エラー: {str(e)}")
                # ループを終了
                break

        # 取得した記事数をログに出力
        self.log_info(f"# {len(articles)}件の記事を取得しました")

        # 記事リストを返す
        return articles

    def _aggregate_tags(self) -> Dict[str, int]:
        """
        # 記事のタグを集計するプライベートメソッド
        # 各タグがいくつの記事で使用されているかをカウントする
        """
        # タグカウント用の辞書を初期化
        tag_counts = {}

        # 各記事のタグをカウント
        for article in self._collected_data.get("articles", []):
            # 記事のタグリストを取得
            tags = article.get("tags", [])
            # 各タグをカウント
            for tag in tags:
                # タグが有効な場合のみカウント
                if tag:
                    # タグのカウントをインクリメント
                    tag_counts[tag] = tag_counts.get(tag, 0) + 1

        # カウント数で降順にソート
        sorted_tags = dict(
            sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)
        )

        # ソートされたタグ辞書を返す
        return sorted_tags
