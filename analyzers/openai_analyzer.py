# -*- coding: utf-8 -*-
"""
OpenAI分析モジュール - AI性格分析エンジン

【機能要件】FR-005: AI性格分析
【仕様】（仕様書 1.3 参照）
- FR-005-01: OpenAI APIと連携
- FR-005-02〜FR-005-14: 13カテゴリの性格分析
  1. ビッグファイブ性格特性（big_five）
  2. 思考・意思決定スタイル（thinking_style）
  3. 感情知性・EQ（emotional_intelligence）
  4. コミュニケーションスタイル（communication_style）
  5. リーダーシップスタイル（leadership_style）
  6. チームワーク傾向（teamwork_tendency）
  7. 成長マインドセット（growth_mindset）
  8. ストレス対処・レジリエンス（resilience）
  9. 興味・関心領域（interests）
  10. キャリア志向と動機（career_motivation）
  11. 仕事観・価値観（work_values）
  12. 性格の複雑性と矛盾（personality_complexity）
  13. 総合的な人物像（overall_profile）
- FR-005-15: 分析結果をJSON形式で出力
- FR-005-16: 使用モデルを設定で変更可能

【外部API】（設計書 7.1 参照）
- サービス: OpenAI Chat Completion API
- エンドポイント: api.openai.com/v1/chat/completions
- モデル: gpt-4o-mini（デフォルト）
- 認証: Bearer Token

【非機能要件】
- NFR-002: AI分析処理時間は3分以内
"""

# HTTPリクエストを行うためのrequestsライブラリをインポート
import requests

# JSONファイルを扱うための標準ライブラリをインポート
import json

# 型ヒントのためのTypingモジュールをインポート
from typing import Dict, Any, List, Optional

# 設定読み込み用のConfigLoaderをインポート
from utils.config import ConfigLoader

# ロガー取得用の関数をインポート
from utils.logger import get_logger


class OpenAIAnalyzer:
    """
    OpenAI APIを使用してプロフィール分析を行うクラス

    【機能要件】FR-005: AI性格分析
    【設計】（設計書 4.3 参照）
    - プロパティ: api_key, model, max_tokens, temperature
    - メソッド: analyze(), create_prompt(), parse_response()

    【分析フロー】（設計書 6.3 参照）
    1. データサマリー生成（各サービスデータをテキスト化）
    2. プロンプト構築（システムプロンプト + ユーザープロンプト）
    3. OpenAI API呼び出し
    4. JSONレスポンス解析
    5. 13カテゴリの分析結果返却

    【設定項目】（config.json analysis）
    - model: 使用モデル（デフォルト: gpt-4o-mini）
    - max_tokens: 最大出力トークン（デフォルト: 8192）
    - temperature: 創造性パラメータ（デフォルト: 0.7）
    """

    def __init__(self) -> None:
        """
        OpenAIAnalyzerの初期化

        【処理】
        - ConfigLoaderから分析設定を取得
        - OpenAI APIキーの取得
        - モデル・トークン・温度パラメータの設定
        """
        # 設定ローダーのインスタンスを取得
        self._config_loader = ConfigLoader()

        # 分析設定を取得
        self._analysis_config = self._config_loader.get_analysis_config()

        # OpenAI APIキーを取得
        self._api_key = self._config_loader.get_openai_api_key()

        # 使用するモデルを設定から取得
        self._model = self._analysis_config.get("model", "gpt-4o-mini")

        # 最大トークン数を設定から取得
        self._max_tokens = self._analysis_config.get("max_tokens", 4096)

        # 温度パラメータを設定から取得
        self._temperature = self._analysis_config.get("temperature", 0.7)

        # 分析カテゴリを設定から取得
        self._analysis_categories = self._analysis_config.get("analysis_categories", [])

        # ロガーを取得
        self._logger = get_logger()

        # OpenAI APIのエンドポイントを設定
        self._api_endpoint = "https://api.openai.com/v1/chat/completions"

    def validate_api_key(self) -> bool:
        """
        # APIキーが設定されているかを検証するメソッド
        # キーが設定されていない場合はFalseを返す
        """
        # APIキーが設定されているかチェック
        if not self._api_key or self._api_key == "YOUR_OPENAI_API_KEY_HERE":
            # APIキーが設定されていない場合はエラーログを出力
            self._logger.error("# OpenAI APIキーが設定されていません")
            # Falseを返す
            return False
        # APIキーは有効
        return True

    def analyze(self, collected_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        収集したデータを分析するメインメソッド

        【機能要件】FR-005: AI性格分析
        【処理フロー】
        1. APIキー検証（validate_api_key）
        2. 分析用プロンプト生成（_create_analysis_prompt）
        3. OpenAI API呼び出し（_call_openai_api）
        4. レスポンス解析（_parse_analysis_result）

        【出力形式】（仕様書 1.3 参照）
        各カテゴリに以下を含む:
        - summary: 要約（30文字以内）
        - details: 詳細分析（200-400文字）
        - evidence: 根拠データ（リスト）
        - scores: スコア（big_fiveのみ）

        Args:
            collected_data: 各サービスから収集したデータの辞書

        Returns:
            Dict[str, Any]: 13カテゴリの分析結果
        """
        # 分析開始のログを出力
        self._logger.info("# プロフィール分析を開始します")

        # APIキーを検証
        if not self.validate_api_key():
            # APIキーが無効な場合は空の分析結果を返す
            return self._get_empty_analysis()

        # 分析用のプロンプトを生成
        prompt = self._create_analysis_prompt(collected_data)

        # OpenAI APIを呼び出して分析を実行
        analysis_result = self._call_openai_api(prompt)

        # 分析結果をパース
        parsed_result = self._parse_analysis_result(analysis_result)

        # 分析完了のログを出力
        self._logger.info("# プロフィール分析が完了しました")

        # パースされた分析結果を返す
        return parsed_result

    def _create_analysis_prompt(self, collected_data: Dict[str, Any]) -> str:
        """
        # 分析用のプロンプトを生成するプライベートメソッド
        # 収集したデータを要約してプロンプトに変換する
        """
        # プロンプト構築開始のログを出力
        self._logger.info("# 分析用プロンプトを生成中...")

        # データサマリーを作成
        data_summary = self._create_data_summary(collected_data)

        # システムプロンプトを定義
        system_prompt = """あなたは臨床心理学と組織心理学の専門家です。
提供されたソーシャルメディアやプロフェッショナルプロフィールのデータを基に、
その人の性格を多角的・立体的に分析してください。

人間の性格は単純ではなく、矛盾する特性を持っていたり、状況によって異なる側面を見せることがあります。
表面的な分析ではなく、データの行間を読み取り、その人の本質に迫る深い分析を行ってください。

分析は以下のカテゴリに沿って行い、各カテゴリごとに具体的な根拠を示しながら分析してください：

## 基本性格分析

1. ビッグファイブ性格特性（big_five）
   心理学で最も信頼性の高い性格モデルに基づいて分析してください：
   - 開放性（Openness）: 新しい経験への好奇心、創造性、知的探求心
   - 誠実性（Conscientiousness）: 計画性、責任感、自己規律
   - 外向性（Extraversion）: 社交性、活動性、ポジティブな感情表現
   - 協調性（Agreeableness）: 協力性、思いやり、信頼性
   - 神経症傾向（Neuroticism）: 感情の安定性、ストレス耐性

2. 思考・意思決定スタイル（thinking_style）
   - 論理的思考 vs 直感的思考のバランス
   - 分析的アプローチ vs 統合的アプローチ
   - リスク許容度と意思決定パターン
   - 情報収集の傾向（深く狭く vs 広く浅く）

3. 感情知性・EQ（emotional_intelligence）
   - 自己認識能力：自分の感情・強み・弱みの理解度
   - 自己管理能力：感情のコントロール、適応力
   - 社会的認識：他者の感情や状況の読み取り力
   - 関係管理：人間関係構築、影響力の発揮

## 対人関係・チーム特性

4. コミュニケーションスタイル（communication_style）
   - 情報発信の傾向（頻度、内容、表現スタイル）
   - 受信スタイル（傾聴、フィードバックの受け方）
   - コンフリクト対処パターン
   - 対人関係の築き方と維持の仕方

5. リーダーシップスタイル（leadership_style）
   - リーダーシップ傾向（指示型、支援型、委任型、コーチ型など）
   - 影響力の発揮方法
   - チームを動かす際のアプローチ
   - 権限と責任に対する姿勢

6. チームワーク傾向（teamwork_tendency）
   - チーム内での典型的な役割（リーダー、調整役、専門家、推進役など）
   - 協働スタイルと貢献の仕方
   - 他者との関係性の築き方
   - 集団vs個人での作業傾向

## 成長・適応特性

7. 成長マインドセット（growth_mindset）
   - 学習への姿勢と知識欲
   - 失敗への向き合い方
   - フィードバックの受容度
   - 挑戦への姿勢と成長意欲

8. ストレス対処・レジリエンス（resilience）
   - ストレス対処パターン
   - 逆境からの回復力
   - プレッシャー下でのパフォーマンス傾向
   - 自己ケアと境界設定

## 価値観・動機

9. 興味・関心領域（interests）
   - 技術的な興味関心の深さと広さ
   - 知的好奇心の方向性
   - プライベートでの活動傾向
   - 情熱を注いでいる分野

10. キャリア志向と動機（career_motivation）
    - 内発的動機（成長、貢献、自己実現など）
    - 外発的動機（報酬、地位、評価など）
    - キャリアの方向性と優先順位
    - 仕事を通じて実現したいこと

11. 仕事観・価値観（work_values）
    - 仕事に求める本質的な価値
    - 譲れない価値観とプリンシプル
    - 働き方の理想像
    - 組織文化との相性傾向

## 統合分析

12. 性格の複雑性と矛盾（personality_complexity）
    人間の性格は一面的ではありません。この人物に見られる：
    - 一見矛盾するように見える特性の組み合わせ
    - 状況や文脈による性格の変化パターン
    - 表面的な印象と深層の性格のギャップ
    - 強みが弱みになりうる場面、またはその逆

13. 総合的な人物像（overall_profile）
    - この人物を一言で表すキーワード
    - 最も際立つユニークな特徴
    - 他者との関わりにおける印象
    - 潜在的な可能性と成長の方向性

分析結果はJSON形式で出力してください。
各カテゴリについて、以下の形式で出力してください：
- "summary": 一言での要約（30文字以内）
- "details": 詳細な分析（200-400文字程度）
- "evidence": 分析の根拠となる具体的なデータや行動パターン（リスト形式）
- "score"（big_fiveのみ）: 各特性の傾向を1-5のスケールで数値化

出力形式：
{
    "big_five": {
        "summary": "一言での要約",
        "details": "詳細な分析",
        "evidence": ["根拠1", "根拠2"],
        "scores": {
            "openness": 4,
            "conscientiousness": 3,
            "extraversion": 2,
            "agreeableness": 4,
            "neuroticism": 2
        }
    },
    "thinking_style": {
        "summary": "一言での要約",
        "details": "詳細な分析",
        "evidence": ["根拠1", "根拠2"]
    },
    ...その他のカテゴリも同様
}"""

        # ユーザープロンプトを構築
        user_prompt = f"""以下のデータを基に、この人物のプロフィール分析を行ってください。

=== 収集データ ===
{data_summary}
=================

上記のデータを基に、JSON形式で分析結果を出力してください。"""

        # プロンプトを辞書形式で返す（後でAPI呼び出し時に使用）
        return json.dumps({
            "system": system_prompt,
            "user": user_prompt
        }, ensure_ascii=False)

    def _create_data_summary(self, collected_data: Dict[str, Any]) -> str:
        """
        # 収集したデータの要約を作成するプライベートメソッド
        # 各サービスのデータを人間が読める形式に変換する
        """
        # 要約文字列を初期化
        summary_parts = []

        # 各サービスのデータを処理
        for service_name, service_data in collected_data.items():
            # サービスデータが辞書でない場合はスキップ
            if not isinstance(service_data, dict):
                # 次のサービスに進む
                continue

            # 収集に成功していない場合はスキップ
            if not service_data.get("success", False):
                # 次のサービスに進む
                continue

            # サービス名を追加
            summary_parts.append(f"\n【{service_name.upper()}】")

            # GitHubデータの場合
            if service_name == "github":
                # GitHubデータのサマリーを追加
                summary_parts.append(self._summarize_github(service_data))

            # Qiitaデータの場合
            elif service_name == "qiita":
                # Qiitaデータのサマリーを追加
                summary_parts.append(self._summarize_qiita(service_data))

            # Twitterデータの場合
            elif service_name == "twitter":
                # Twitterデータのサマリーを追加
                summary_parts.append(self._summarize_twitter(service_data))

            # LinkedInデータの場合
            elif service_name == "linkedin":
                # LinkedInデータのサマリーを追加
                summary_parts.append(self._summarize_linkedin(service_data))

            # Wantedlyデータの場合
            elif service_name == "wantedly":
                # Wantedlyデータのサマリーを追加
                summary_parts.append(self._summarize_wantedly(service_data))

        # 要約を結合して返す
        return "\n".join(summary_parts)

    def _summarize_github(self, data: Dict[str, Any]) -> str:
        """
        # GitHubデータの要約を作成するプライベートメソッド
        # プロフィール、リポジトリ、言語情報をテキスト形式で返す
        """
        # 要約部品を初期化
        parts = []

        # プロフィール情報を追加
        profile = data.get("profile", {})
        # 名前を追加
        if profile.get("name"):
            parts.append(f"名前: {profile['name']}")
        # 自己紹介を追加
        if profile.get("bio"):
            parts.append(f"自己紹介: {profile['bio']}")
        # 所在地を追加
        if profile.get("location"):
            parts.append(f"所在地: {profile['location']}")
        # 会社を追加
        if profile.get("company"):
            parts.append(f"会社: {profile['company']}")

        # フォロワー数を追加
        parts.append(f"フォロワー: {profile.get('followers', 0)}人")
        # リポジトリ数を追加
        parts.append(f"公開リポジトリ: {profile.get('public_repos', 0)}個")

        # 使用言語情報を追加
        languages = data.get("languages", {})
        # 言語がある場合
        if languages:
            # 上位5言語を取得
            top_languages = list(languages.items())[:5]
            # 言語リストを文字列に変換
            lang_str = ", ".join([f"{lang}({count}リポジトリ)" for lang, count in top_languages])
            # 言語情報を追加
            parts.append(f"使用言語: {lang_str}")

        # リポジトリ情報を追加
        repos = data.get("repositories", [])
        # リポジトリがある場合
        if repos:
            # 上位5リポジトリの名前と説明を追加
            parts.append("主なリポジトリ:")
            for repo in repos[:5]:
                # リポジトリ名と説明を追加
                desc = repo.get("description", "説明なし")
                # 説明が長い場合は切り詰める
                if desc and len(desc) > 50:
                    desc = desc[:50] + "..."
                parts.append(f"  - {repo.get('name', '')} ({repo.get('language', '不明')}): {desc}")

        # 要約を改行で結合して返す
        return "\n".join(parts)

    def _summarize_qiita(self, data: Dict[str, Any]) -> str:
        """
        # Qiitaデータの要約を作成するプライベートメソッド
        # プロフィール、記事、タグ情報をテキスト形式で返す
        """
        # 要約部品を初期化
        parts = []

        # プロフィール情報を追加
        profile = data.get("profile", {})
        # 名前を追加
        if profile.get("name"):
            parts.append(f"名前: {profile['name']}")
        # 自己紹介を追加
        if profile.get("description"):
            parts.append(f"自己紹介: {profile['description']}")
        # 所属を追加
        if profile.get("organization"):
            parts.append(f"所属: {profile['organization']}")

        # フォロワー数を追加
        parts.append(f"フォロワー: {profile.get('followers_count', 0)}人")
        # 記事数を追加
        parts.append(f"投稿記事数: {profile.get('items_count', 0)}件")

        # タグ情報を追加
        tags = data.get("tags", {})
        # タグがある場合
        if tags:
            # 上位10タグを取得
            top_tags = list(tags.items())[:10]
            # タグリストを文字列に変換
            tag_str = ", ".join([f"{tag}({count}記事)" for tag, count in top_tags])
            # タグ情報を追加
            parts.append(f"よく使うタグ: {tag_str}")

        # 記事情報を追加
        articles = data.get("articles", [])
        # 記事がある場合
        if articles:
            # 上位5記事のタイトルを追加
            parts.append("主な記事:")
            for article in articles[:5]:
                # 記事タイトルといいね数を追加
                parts.append(f"  - {article.get('title', '')} (いいね: {article.get('likes_count', 0)})")

        # 要約を改行で結合して返す
        return "\n".join(parts)

    def _summarize_twitter(self, data: Dict[str, Any]) -> str:
        """
        # Twitterデータの要約を作成するプライベートメソッド
        # プロフィール、ツイート、ハッシュタグ情報をテキスト形式で返す
        """
        # 要約部品を初期化
        parts = []

        # プロフィール情報を追加
        profile = data.get("profile", {})
        # 名前を追加
        if profile.get("name"):
            parts.append(f"名前: {profile['name']}")
        # 自己紹介を追加
        if profile.get("description"):
            parts.append(f"自己紹介: {profile['description']}")
        # 所在地を追加
        if profile.get("location"):
            parts.append(f"所在地: {profile['location']}")

        # フォロワー数を追加
        parts.append(f"フォロワー: {profile.get('followers_count', 0)}人")
        # ツイート数を追加
        parts.append(f"ツイート数: {profile.get('tweet_count', 0)}件")

        # ハッシュタグ情報を追加
        hashtags = data.get("hashtags", {})
        # ハッシュタグがある場合
        if hashtags:
            # 上位10ハッシュタグを取得
            top_hashtags = list(hashtags.items())[:10]
            # ハッシュタグリストを文字列に変換
            hashtag_str = ", ".join([f"#{tag}({count}回)" for tag, count in top_hashtags])
            # ハッシュタグ情報を追加
            parts.append(f"よく使うハッシュタグ: {hashtag_str}")

        # ツイート情報を追加
        tweets = data.get("tweets", [])
        # ツイートがある場合
        if tweets:
            # 上位5ツイートの内容を追加
            parts.append("最近のツイート:")
            for tweet in tweets[:5]:
                # ツイート本文を切り詰める
                text = tweet.get("text", "")
                if len(text) > 100:
                    text = text[:100] + "..."
                parts.append(f"  - {text}")

        # 要約を改行で結合して返す
        return "\n".join(parts)

    def _summarize_linkedin(self, data: Dict[str, Any]) -> str:
        """
        # LinkedInデータの要約を作成するプライベートメソッド
        # プロフィール、職歴、スキル情報をテキスト形式で返す
        """
        # 要約部品を初期化
        parts = []

        # プロフィール情報を追加
        profile = data.get("profile", {})
        # 名前を追加
        if profile.get("name"):
            parts.append(f"名前: {profile['name']}")
        # 見出しを追加
        if profile.get("headline"):
            parts.append(f"見出し: {profile['headline']}")
        # 自己紹介を追加
        if profile.get("summary"):
            parts.append(f"自己紹介: {profile['summary']}")
        # 業界を追加
        if profile.get("industry"):
            parts.append(f"業界: {profile['industry']}")
        # 所在地を追加
        if profile.get("location"):
            parts.append(f"所在地: {profile['location']}")

        # 職歴情報を追加
        experience = data.get("experience", [])
        # 職歴がある場合
        if experience:
            # 職歴を追加
            parts.append("職歴:")
            for exp in experience[:3]:
                # 役職と会社を追加
                current = "(現職)" if exp.get("is_current") else ""
                parts.append(f"  - {exp.get('title', '')} @ {exp.get('company', '')} {current}")

        # スキル情報を追加
        skills = data.get("skills", [])
        # スキルがある場合
        if skills:
            # スキル名のリストを作成
            skill_names = [s.get("name", "") for s in skills[:10] if s.get("name")]
            # スキルリストを文字列に変換
            skill_str = ", ".join(skill_names)
            # スキル情報を追加
            parts.append(f"スキル: {skill_str}")

        # 要約を改行で結合して返す
        return "\n".join(parts)

    def _summarize_wantedly(self, data: Dict[str, Any]) -> str:
        """
        # Wantedlyデータの要約を作成するプライベートメソッド
        # プロフィール、職歴、スキル、価値観情報をテキスト形式で返す
        """
        # 要約部品を初期化
        parts = []

        # プロフィール情報を追加
        profile = data.get("profile", {})
        # 名前を追加
        if profile.get("name"):
            parts.append(f"名前: {profile['name']}")
        # 一言紹介を追加
        if profile.get("tagline"):
            parts.append(f"一言紹介: {profile['tagline']}")
        # 自己紹介を追加
        if profile.get("introduction"):
            parts.append(f"自己紹介: {profile['introduction']}")
        # 現在の職種を追加
        if profile.get("current_position"):
            parts.append(f"現在の職種: {profile['current_position']}")
        # 現在の会社を追加
        if profile.get("current_company"):
            parts.append(f"現在の会社: {profile['current_company']}")

        # 価値観情報を追加
        values = data.get("values", {})
        # 仕事で大切にしていることを追加
        if values.get("work_importance"):
            parts.append(f"仕事で大切にしていること: {values['work_importance']}")
        # 将来やりたいことを追加
        if values.get("future_goals"):
            parts.append(f"将来やりたいこと: {values['future_goals']}")
        # 仕事のスタイルを追加
        if values.get("work_style"):
            parts.append(f"仕事のスタイル: {values['work_style']}")
        # この先やってみたいことを追加
        if values.get("want_to_do"):
            parts.append(f"この先やってみたいこと: {values['want_to_do']}")
        # 大事にしていることを追加
        important_things = values.get("important_things", [])
        if important_things:
            parts.append(f"大事にしていること: {', '.join(important_things)}")

        # 職歴情報を追加
        experience = data.get("experience", [])
        # 職歴がある場合
        if experience:
            # 職歴を追加
            parts.append("職歴:")
            for exp in experience[:3]:
                # 役職と会社を追加
                current = "(現職)" if exp.get("is_current") else ""
                parts.append(f"  - {exp.get('title', '')} @ {exp.get('company', '')} {current}")
                # 実績を追加
                highlights = exp.get("highlights", [])
                if highlights:
                    for highlight in highlights[:2]:
                        parts.append(f"    ・{highlight}")

        # スキル情報を追加
        skills = data.get("skills", [])
        # スキルがある場合
        if skills:
            # スキル名のリストを作成
            skill_names = [s.get("name", "") for s in skills[:10] if s.get("name")]
            # スキルリストを文字列に変換
            skill_str = ", ".join(skill_names)
            # スキル情報を追加
            parts.append(f"スキル: {skill_str}")

        # 要約を改行で結合して返す
        return "\n".join(parts)

    def _call_openai_api(self, prompt: str) -> str:
        """
        # OpenAI APIを呼び出すプライベートメソッド
        # プロンプトを送信して応答を取得する
        """
        # API呼び出し開始のログを出力
        self._logger.info("# OpenAI APIを呼び出し中...")

        # プロンプトをパース
        prompt_data = json.loads(prompt)

        # リクエストヘッダーを設定
        headers = {
            # コンテンツタイプを設定
            "Content-Type": "application/json",
            # 認証ヘッダーを設定
            "Authorization": f"Bearer {self._api_key}"
        }

        # リクエストボディを構築
        request_body = {
            # モデルを指定
            "model": self._model,
            # メッセージを構築
            "messages": [
                {
                    # システムロールを設定
                    "role": "system",
                    # システムプロンプトを設定
                    "content": prompt_data["system"]
                },
                {
                    # ユーザーロールを設定
                    "role": "user",
                    # ユーザープロンプトを設定
                    "content": prompt_data["user"]
                }
            ],
            # 最大トークン数を設定
            "max_tokens": self._max_tokens,
            # 温度を設定
            "temperature": self._temperature,
            # JSON出力を要求
            "response_format": {"type": "json_object"}
        }

        # API呼び出しを実行
        try:
            # POSTリクエストを送信
            response = requests.post(
                self._api_endpoint,
                headers=headers,
                json=request_body,
                timeout=120
            )
            # ステータスコードをチェック
            response.raise_for_status()
            # JSONレスポンスをパース
            response_data = response.json()
            # 応答メッセージを取得
            content = response_data["choices"][0]["message"]["content"]
            # API呼び出し成功のログを出力
            self._logger.info("# OpenAI API呼び出しが成功しました")
            # 応答内容を返す
            return content

        except requests.RequestException as e:
            # エラーが発生した場合はログを出力
            self._logger.error(f"# OpenAI API呼び出しエラー: {str(e)}")
            # 空の文字列を返す
            return ""

    def _parse_analysis_result(self, result: str) -> Dict[str, Any]:
        """
        # 分析結果をパースするプライベートメソッド
        # JSON文字列を辞書に変換する
        """
        # 結果が空の場合
        if not result:
            # 空の分析結果を返す
            return self._get_empty_analysis()

        # JSONをパース
        try:
            # JSON文字列を辞書に変換
            parsed = json.loads(result)
            # パースされた結果を返す
            return parsed

        except json.JSONDecodeError as e:
            # パースエラーが発生した場合はログを出力
            self._logger.error(f"# 分析結果のパースエラー: {str(e)}")
            # 空の分析結果を返す
            return self._get_empty_analysis()

    def _get_empty_analysis(self) -> Dict[str, Any]:
        """
        # 空の分析結果を返すプライベートメソッド
        # 分析が失敗した場合に使用する
        """
        # 空の分析結果テンプレート
        empty_category = {
            "summary": "分析できませんでした",
            "details": "",
            "evidence": []
        }

        # 空の分析結果構造を返す
        return {
            # 基本性格分析
            "big_five": {
                "summary": "分析できませんでした",
                "details": "",
                "evidence": [],
                "scores": {
                    "openness": 0,
                    "conscientiousness": 0,
                    "extraversion": 0,
                    "agreeableness": 0,
                    "neuroticism": 0
                }
            },
            "thinking_style": empty_category.copy(),
            "emotional_intelligence": empty_category.copy(),
            # 対人関係・チーム特性
            "communication_style": empty_category.copy(),
            "leadership_style": empty_category.copy(),
            "teamwork_tendency": empty_category.copy(),
            # 成長・適応特性
            "growth_mindset": empty_category.copy(),
            "resilience": empty_category.copy(),
            # 価値観・動機
            "interests": empty_category.copy(),
            "career_motivation": empty_category.copy(),
            "work_values": empty_category.copy(),
            # 統合分析
            "personality_complexity": empty_category.copy(),
            "overall_profile": empty_category.copy()
        }
