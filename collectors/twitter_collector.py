# -*- coding: utf-8 -*-
"""
# Twitter/Xコレクターモジュール
# Twitter/X APIを使用してユーザープロフィールとツイート情報を収集する
"""

# HTTPリクエストを行うためのrequestsライブラリをインポート
import requests

# 型ヒントのためのTypingモジュールをインポート
from typing import Dict, Any, List, Optional

# ベースコレクタークラスをインポート
from .base import BaseCollector


class TwitterCollector(BaseCollector):
    """
    # Twitter/Xからデータを収集するコレクタークラス
    # Twitter API v2を使用してプロフィール、ツイート情報を取得する
    """

    def __init__(self) -> None:
        """
        # TwitterCollectorの初期化メソッド
        # 親クラスを初期化し、Twitter固有の設定を行う
        """
        # 親クラスの初期化を呼び出す（サービス名として"twitter"を指定）
        super().__init__("twitter")

        # Twitter APIのベースURLを設定から取得
        self._api_base_url = self._config.get("api_base_url", "https://api.twitter.com/2")

        # Twitterユーザー名を認証情報から取得
        self._username = self._credentials.get("username", "")

        # Twitter Bearer Tokenを認証情報から取得
        self._bearer_token = self._credentials.get("bearer_token", "")

        # ツイートを収集するかどうかの設定を取得
        self._collect_tweets = self._config.get("collect_tweets", True)

        # プロフィール情報を収集するかどうかの設定を取得
        self._collect_profile = self._config.get("collect_profile", True)

        # 取得するツイートの最大数を設定から取得
        self._max_tweets = self._config.get("max_tweets", 100)

    def _get_headers(self) -> Dict[str, str]:
        """
        # APIリクエスト用のヘッダーを生成するプライベートメソッド
        # Bearer Tokenを使用した認証ヘッダーを設定する
        """
        # ヘッダーを設定
        headers = {
            # コンテンツタイプをJSONに設定
            "Content-Type": "application/json"
        }

        # Bearer Tokenがある場合は認証ヘッダーを追加
        if self._bearer_token:
            # Bearer認証トークンを追加
            headers["Authorization"] = f"Bearer {self._bearer_token}"

        # ヘッダー辞書を返す
        return headers

    def validate_credentials(self) -> bool:
        """
        # 認証情報が有効かどうかを検証するメソッド
        # ユーザー名とBearer Tokenが設定されているかを確認する
        """
        # ユーザー名が設定されているかチェック
        if not self._username:
            # ユーザー名が設定されていない場合はエラーログを出力
            self.log_error("# Twitterユーザー名が設定されていません")
            # Falseを返す
            return False

        # Bearer Tokenが設定されているかチェック
        if not self._bearer_token:
            # Bearer Tokenが設定されていない場合はエラーログを出力
            self.log_error("# Twitter Bearer Tokenが設定されていません")
            # Falseを返す
            return False

        # 認証情報は有効
        return True

    def collect(self) -> Dict[str, Any]:
        """
        # Twitter/Xからデータを収集するメインメソッド
        # プロフィール、ツイート情報などを取得して返す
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
            "service": "twitter",
            # ユーザー名を設定
            "username": self._username,
            # プロフィール情報用の空辞書
            "profile": {},
            # ツイートリスト用の空リスト
            "tweets": [],
            # ハッシュタグの集計用の空辞書
            "hashtags": {},
            # 収集に成功したかどうかのフラグ
            "success": False
        }

        # ユーザーIDを取得（ツイート取得に必要）
        user_id = self._get_user_id()

        # ユーザーIDが取得できなかった場合
        if not user_id:
            # エラーログを出力
            self.log_error("# ユーザーIDの取得に失敗しました")
            # 収集失敗としてデータを返す
            return self._collected_data

        # プロフィール情報の収集
        if self._collect_profile:
            # プロフィール情報を取得して保存
            self._collected_data["profile"] = self._fetch_profile(user_id)

        # ツイート情報の収集
        if self._collect_tweets:
            # ツイート一覧を取得して保存
            self._collected_data["tweets"] = self._fetch_tweets(user_id)
            # ハッシュタグを集計
            self._collected_data["hashtags"] = self._aggregate_hashtags()

        # 収集成功フラグを更新
        self._collected_data["success"] = True

        # 収集完了のログを出力
        self.log_info("# データ収集が完了しました")

        # 収集したデータを返す
        return self._collected_data

    def _get_user_id(self) -> Optional[str]:
        """
        # ユーザー名からユーザーIDを取得するプライベートメソッド
        # Twitter API v2ではユーザーIDが必要なため最初に取得する
        """
        # ユーザー検索APIのURLを構築
        url = f"{self._api_base_url}/users/by/username/{self._username}"

        # APIリクエストを実行
        try:
            # GETリクエストを送信
            response = requests.get(url, headers=self._get_headers(), timeout=30)
            # ステータスコードをチェック
            response.raise_for_status()
            # JSONレスポンスをパース
            data = response.json()
            # ユーザーIDを返す
            return data.get("data", {}).get("id")

        except requests.RequestException as e:
            # エラーが発生した場合はログを出力
            self.log_error(f"# ユーザーID取得エラー: {str(e)}")
            # Noneを返す
            return None

    def _fetch_profile(self, user_id: str) -> Dict[str, Any]:
        """
        # ユーザープロフィール情報を取得するプライベートメソッド
        # Twitter API v2からユーザー情報を取得して返す
        """
        # プロフィール取得開始のログを出力
        self.log_info("# プロフィール情報を取得中...")

        # プロフィールAPIのURLを構築
        url = f"{self._api_base_url}/users/{user_id}"

        # 取得するフィールドを指定
        params = {
            # ユーザーフィールドを指定
            "user.fields": "created_at,description,location,name,profile_image_url,public_metrics,url,verified"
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
            data = response.json().get("data", {})

            # パブリックメトリクスを取得
            metrics = data.get("public_metrics", {})

            # 必要な情報を抽出して返す
            return {
                # 表示名を取得
                "name": data.get("name", ""),
                # ユーザー名を取得
                "username": data.get("username", ""),
                # 自己紹介文を取得
                "description": data.get("description", ""),
                # 所在地を取得
                "location": data.get("location", ""),
                # URLを取得
                "url": data.get("url", ""),
                # 認証済みかどうかを取得
                "verified": data.get("verified", False),
                # アカウント作成日を取得
                "created_at": data.get("created_at", ""),
                # プロフィール画像URLを取得
                "profile_image_url": data.get("profile_image_url", ""),
                # フォロワー数を取得
                "followers_count": metrics.get("followers_count", 0),
                # フォロー数を取得
                "following_count": metrics.get("following_count", 0),
                # ツイート数を取得
                "tweet_count": metrics.get("tweet_count", 0),
                # リスト登録数を取得
                "listed_count": metrics.get("listed_count", 0)
            }

        except requests.RequestException as e:
            # エラーが発生した場合はログを出力
            self.log_error(f"# プロフィール取得エラー: {str(e)}")
            # 空の辞書を返す
            return {}

    def _fetch_tweets(self, user_id: str) -> List[Dict[str, Any]]:
        """
        # ユーザーのツイート一覧を取得するプライベートメソッド
        # Twitter API v2からツイート情報を取得して返す
        """
        # ツイート取得開始のログを出力
        self.log_info("# ツイート情報を取得中...")

        # ツイートリストを初期化
        tweets = []

        # ツイートAPIのURLを構築
        url = f"{self._api_base_url}/users/{user_id}/tweets"

        # クエリパラメータを設定
        params = {
            # ツイートフィールドを指定
            "tweet.fields": "created_at,public_metrics,entities,text",
            # 取得するツイートの最大数を指定（最大100）
            "max_results": min(self._max_tweets, 100)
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
            data = response.json().get("data", [])

            # 各ツイートから必要な情報を抽出
            for tweet in data:
                # パブリックメトリクスを取得
                metrics = tweet.get("public_metrics", {})
                # エンティティからハッシュタグを取得
                entities = tweet.get("entities", {})
                # ハッシュタグリストを作成
                hashtags = [
                    tag.get("tag", "")
                    for tag in entities.get("hashtags", [])
                ]

                # ツイート情報を追加
                tweets.append({
                    # ツイートIDを取得
                    "id": tweet.get("id", ""),
                    # ツイート本文を取得
                    "text": tweet.get("text", ""),
                    # 作成日を取得
                    "created_at": tweet.get("created_at", ""),
                    # いいね数を取得
                    "like_count": metrics.get("like_count", 0),
                    # リツイート数を取得
                    "retweet_count": metrics.get("retweet_count", 0),
                    # リプライ数を取得
                    "reply_count": metrics.get("reply_count", 0),
                    # 引用ツイート数を取得
                    "quote_count": metrics.get("quote_count", 0),
                    # ハッシュタグリストを設定
                    "hashtags": hashtags
                })

        except requests.RequestException as e:
            # エラーが発生した場合はログを出力
            self.log_error(f"# ツイート取得エラー: {str(e)}")

        # 取得したツイート数をログに出力
        self.log_info(f"# {len(tweets)}件のツイートを取得しました")

        # ツイートリストを返す
        return tweets

    def _aggregate_hashtags(self) -> Dict[str, int]:
        """
        # ツイートのハッシュタグを集計するプライベートメソッド
        # 各ハッシュタグがいくつのツイートで使用されているかをカウントする
        """
        # ハッシュタグカウント用の辞書を初期化
        hashtag_counts = {}

        # 各ツイートのハッシュタグをカウント
        for tweet in self._collected_data.get("tweets", []):
            # ツイートのハッシュタグリストを取得
            hashtags = tweet.get("hashtags", [])
            # 各ハッシュタグをカウント
            for hashtag in hashtags:
                # ハッシュタグが有効な場合のみカウント
                if hashtag:
                    # ハッシュタグのカウントをインクリメント
                    hashtag_counts[hashtag] = hashtag_counts.get(hashtag, 0) + 1

        # カウント数で降順にソート
        sorted_hashtags = dict(
            sorted(hashtag_counts.items(), key=lambda x: x[1], reverse=True)
        )

        # ソートされたハッシュタグ辞書を返す
        return sorted_hashtags
