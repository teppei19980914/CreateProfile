# -*- coding: utf-8 -*-
"""
サンカクコレクターモジュール - JSONファイル読み込み

【機能要件】FR-004: サンカク情報収集
【仕様】
- FR-004-01: プロフィール基本情報を読み込み
- FR-004-02: プロジェクト参加履歴を読み込み
- FR-004-03: スキル・興味分野を読み込み

【外部連携】（設計書 7.2 参照）
- データソース: INPUT/sankak_profile.json
- 注意: パブリックAPIなし、手動でJSONファイルを作成して使用

【出力データ構造】（仕様書 1.2.4 参照）
{
    "service": "sankak",
    "success": true,
    "profile": {...},
    "projects": [...],
    "skills": [...],
    "interests": [...],
    "activities": [...]
}

【テンプレート機能】
- 初回実行時にデータファイルが存在しない場合、サンプルテンプレートを自動生成
"""

# ファイルパス操作のための標準ライブラリをインポート
import os

# JSONファイルを扱うための標準ライブラリをインポート
import json

# 型ヒントのためのTypingモジュールをインポート
from typing import Dict, Any, List, Optional

# ベースコレクタークラスをインポート
from .base import BaseCollector

# ヘルパー関数をインポート
from utils.helpers import get_input_dir


class SankakCollector(BaseCollector):
    """
    サンカクからデータを収集するコレクタークラス

    【機能要件】FR-004: サンカク情報収集
    【設計】（設計書 4.2 参照）
    - 継承: BaseCollector
    - データソース: JSONファイル（INPUT/sankak_profile.json）
    - 特徴: ファイルベースの読み込みのみ（パブリックAPIなし）

    【設定項目】（config.json services.sankak）
    - enabled: サービス有効/無効
    - collect_profile: プロフィール収集の有効/無効
    - collect_projects: プロジェクト履歴収集の有効/無効
    - collect_skills: スキル収集の有効/無効
    - collect_interests: 興味分野収集の有効/無効
    - collect_activities: 活動実績収集の有効/無効
    """

    def __init__(self) -> None:
        """
        SankakCollectorの初期化

        【処理】
        - 親クラス(BaseCollector)の初期化
        - プロフィールURL・ユーザー名の取得
        - JSONデータファイルパスの設定
        - 収集オプションの設定
        """
        # 親クラスの初期化を呼び出す（サービス名として"sankak"を指定）
        super().__init__("sankak")

        # サンカクプロフィールURLを認証情報から取得
        self._profile_url = self._credentials.get("profile_url", "")

        # サンカクユーザー名を認証情報から取得
        self._username = self._credentials.get("username", "")

        # サンカクデータファイルのパスを設定
        self._data_file_path = os.path.join(get_input_dir(), "sankak_profile.json")

        # プロフィール情報を収集するかどうかの設定を取得
        self._collect_profile = self._config.get("collect_profile", True)

        # プロジェクト参加履歴を収集するかどうかの設定を取得
        self._collect_projects = self._config.get("collect_projects", True)

        # スキル情報を収集するかどうかの設定を取得
        self._collect_skills = self._config.get("collect_skills", True)

        # 興味分野を収集するかどうかの設定を取得
        self._collect_interests = self._config.get("collect_interests", True)

        # 活動実績を収集するかどうかの設定を取得
        self._collect_activities = self._config.get("collect_activities", True)

    def validate_credentials(self) -> bool:
        """
        # 認証情報が有効かどうかを検証するメソッド
        # データファイルが存在するかを確認する
        """
        # データファイルが存在するかチェック
        if not os.path.exists(self._data_file_path):
            # データファイルが存在しない場合は警告ログを出力
            self.log_warning(f"# サンカクデータファイルが見つかりません: {self._data_file_path}")
            # 警告メッセージを追加
            self.log_warning("# INPUT/sankak_profile.jsonにプロフィール情報を配置してください")
            # Falseを返す
            return False

        # 認証情報は有効
        return True

    def collect(self) -> Dict[str, Any]:
        """
        # サンカクからデータを収集するメインメソッド
        # ファイルからプロフィール、プロジェクト、スキル、興味分野、活動実績などを取得して返す
        """
        # 収集開始のログを出力
        self.log_info("# データ収集を開始します")

        # 収集データを初期化
        self._collected_data = {
            # サービス名を設定
            "service": "sankak",
            # プロフィールURLを設定
            "profile_url": self._profile_url,
            # ユーザー名を設定
            "username": self._username,
            # プロフィール情報用の空辞書
            "profile": {},
            # プロジェクト参加履歴用の空リスト
            "projects": [],
            # スキルリスト用の空リスト
            "skills": [],
            # 興味分野用の空リスト
            "interests": [],
            # 活動実績用の空リスト
            "activities": [],
            # 収集に成功したかどうかのフラグ
            "success": False
        }

        # 認証情報を検証
        if not self.validate_credentials():
            # データファイルがない場合はサンプルテンプレートを作成
            self._create_template_file()
            # 空のデータを返す
            return self._collected_data

        # データファイルを読み込む
        sankak_data = self._load_data_file()

        # データが読み込めなかった場合
        if not sankak_data:
            # エラーログを出力
            self.log_error("# サンカクデータファイルの読み込みに失敗しました")
            # 空のデータを返す
            return self._collected_data

        # プロフィール情報の収集
        if self._collect_profile:
            # プロフィール情報を取得して保存
            self._collected_data["profile"] = self._extract_profile(sankak_data)

        # プロジェクト参加履歴の収集
        if self._collect_projects:
            # プロジェクト参加履歴を取得して保存
            self._collected_data["projects"] = self._extract_projects(sankak_data)

        # スキル情報の収集
        if self._collect_skills:
            # スキル情報を取得して保存
            self._collected_data["skills"] = self._extract_skills(sankak_data)

        # 興味分野の収集
        if self._collect_interests:
            # 興味分野を取得して保存
            self._collected_data["interests"] = self._extract_interests(sankak_data)

        # 活動実績の収集
        if self._collect_activities:
            # 活動実績を取得して保存
            self._collected_data["activities"] = self._extract_activities(sankak_data)

        # 収集成功フラグを更新
        self._collected_data["success"] = True

        # 収集完了のログを出力
        self.log_info("# データ収集が完了しました")

        # 収集したデータを返す
        return self._collected_data

    def _load_data_file(self) -> Optional[Dict[str, Any]]:
        """
        # サンカクデータファイルを読み込むプライベートメソッド
        # JSONファイルをパースして辞書として返す
        """
        # ファイル読み込みを試みる
        try:
            # ファイルを開いて読み込む（UTF-8エンコーディングを指定）
            with open(self._data_file_path, 'r', encoding='utf-8') as file:
                # JSONをパースして辞書として返す
                return json.load(file)
        except (IOError, json.JSONDecodeError) as e:
            # エラーが発生した場合はログを出力
            self.log_error(f"# データファイル読み込みエラー: {str(e)}")
            # Noneを返す
            return None

    def _extract_profile(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        # プロフィール情報を抽出するプライベートメソッド
        # データファイルからプロフィール情報を取得して返す
        """
        # プロフィール取得開始のログを出力
        self.log_info("# プロフィール情報を抽出中...")

        # profileセクションを取得
        profile = data.get("profile", {})

        # 必要な情報を抽出して返す
        return {
            # 氏名を取得
            "name": profile.get("name", ""),
            # 一言紹介を取得
            "tagline": profile.get("tagline", ""),
            # 自己紹介文を取得
            "introduction": profile.get("introduction", ""),
            # 現在の職種を取得
            "current_position": profile.get("current_position", ""),
            # 現在の会社を取得
            "current_company": profile.get("current_company", ""),
            # 所在地を取得
            "location": profile.get("location", ""),
            # プロフィール画像URLを取得
            "profile_image_url": profile.get("profile_image_url", ""),
            # 副業・プロボノへの意欲を取得
            "motivation": profile.get("motivation", ""),
            # 稼働可能時間を取得
            "available_hours": profile.get("available_hours", ""),
            # プロフィールURLを取得
            "profile_url": self._profile_url
        }

    def _extract_projects(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        # プロジェクト参加履歴を抽出するプライベートメソッド
        # データファイルからプロジェクト参加履歴リストを取得して返す
        """
        # プロジェクト取得開始のログを出力
        self.log_info("# プロジェクト参加履歴を抽出中...")

        # projectsセクションを取得
        projects_list = data.get("projects", [])

        # プロジェクトリストを初期化
        projects = []

        # 各プロジェクトから必要な情報を抽出
        for project in projects_list:
            # プロジェクト情報を追加
            projects.append({
                # プロジェクト名を取得
                "title": project.get("title", ""),
                # 企業名を取得
                "company": project.get("company", ""),
                # プロジェクト概要を取得
                "description": project.get("description", ""),
                # 担当した役割を取得
                "role": project.get("role", ""),
                # 参加期間（開始）を取得
                "start_date": project.get("start_date", ""),
                # 参加期間（終了）を取得
                "end_date": project.get("end_date", ""),
                # 現在進行中かどうかを取得
                "is_ongoing": project.get("is_ongoing", False),
                # 成果・実績を取得
                "achievements": project.get("achievements", []),
                # 使用したスキルを取得
                "skills_used": project.get("skills_used", []),
                # プロジェクトの種類（副業/プロボノ/社会人インターン）を取得
                "project_type": project.get("project_type", ""),
                # 活動内容の詳細を取得
                "details": project.get("details", "")
            })

        # プロジェクト数をログに出力
        self.log_info(f"# {len(projects)}件のプロジェクト参加履歴を抽出しました")

        # プロジェクトリストを返す
        return projects

    def _extract_skills(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        # スキル情報を抽出するプライベートメソッド
        # データファイルからスキルリストを取得して返す
        """
        # スキル取得開始のログを出力
        self.log_info("# スキル情報を抽出中...")

        # skillsセクションを取得
        skills_list = data.get("skills", [])

        # スキルリストを初期化
        skills = []

        # 各スキルから必要な情報を抽出
        for skill in skills_list:
            # スキルが文字列の場合
            if isinstance(skill, str):
                # スキル名のみを追加
                skills.append({
                    # スキル名を設定
                    "name": skill,
                    # レベルは不明
                    "level": "",
                    # 経験年数は不明
                    "years": 0
                })
            # スキルが辞書の場合
            elif isinstance(skill, dict):
                # スキル情報を追加
                skills.append({
                    # スキル名を取得
                    "name": skill.get("name", ""),
                    # レベルを取得
                    "level": skill.get("level", ""),
                    # 経験年数を取得
                    "years": skill.get("years", 0)
                })

        # スキル数をログに出力
        self.log_info(f"# {len(skills)}件のスキルを抽出しました")

        # スキルリストを返す
        return skills

    def _extract_interests(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        # 興味分野を抽出するプライベートメソッド
        # データファイルから興味分野リストを取得して返す
        """
        # 興味分野取得開始のログを出力
        self.log_info("# 興味分野を抽出中...")

        # interestsセクションを取得
        interests_list = data.get("interests", [])

        # 興味分野リストを初期化
        interests = []

        # 各興味分野から必要な情報を抽出
        for interest in interests_list:
            # 興味分野が文字列の場合
            if isinstance(interest, str):
                # 分野名のみを追加
                interests.append({
                    # 分野名を設定
                    "name": interest,
                    # 説明は空
                    "description": ""
                })
            # 興味分野が辞書の場合
            elif isinstance(interest, dict):
                # 興味分野情報を追加
                interests.append({
                    # 分野名を取得
                    "name": interest.get("name", ""),
                    # 説明を取得
                    "description": interest.get("description", "")
                })

        # 興味分野数をログに出力
        self.log_info(f"# {len(interests)}件の興味分野を抽出しました")

        # 興味分野リストを返す
        return interests

    def _extract_activities(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        # 活動実績を抽出するプライベートメソッド
        # データファイルから活動実績リストを取得して返す
        """
        # 活動実績取得開始のログを出力
        self.log_info("# 活動実績を抽出中...")

        # activitiesセクションを取得
        activities_list = data.get("activities", [])

        # 活動実績リストを初期化
        activities = []

        # 各活動実績から必要な情報を抽出
        for activity in activities_list:
            # 活動実績情報を追加
            activities.append({
                # タイトルを取得
                "title": activity.get("title", ""),
                # 説明を取得
                "description": activity.get("description", ""),
                # 活動日を取得
                "date": activity.get("date", ""),
                # カテゴリを取得
                "category": activity.get("category", ""),
                # 関連URLを取得
                "url": activity.get("url", "")
            })

        # 活動実績数をログに出力
        self.log_info(f"# {len(activities)}件の活動実績を抽出しました")

        # 活動実績リストを返す
        return activities

    def _create_template_file(self) -> None:
        """
        # テンプレートファイルを作成するプライベートメソッド
        # 初回実行時にサンプルのJSON構造を提供する
        """
        # テンプレートのログを出力
        self.log_info("# サンカクデータファイルのテンプレートを作成します")

        # テンプレートデータを定義
        template = {
            # プロフィールセクション
            "profile": {
                # 氏名
                "name": "山田 太郎",
                # 一言紹介
                "tagline": "本業の経験を活かして社会課題解決に貢献したい",
                # 自己紹介文
                "introduction": "大手IT企業でプロダクトマネージャーとして働いています。本業で培ったスキルを活かして、スタートアップや社会課題に取り組む企業のお手伝いをしたいと考えています。",
                # 現在の職種
                "current_position": "プロダクトマネージャー",
                # 現在の会社
                "current_company": "株式会社サンプルテック",
                # 所在地
                "location": "東京都",
                # 副業・プロボノへの意欲
                "motivation": "新しい領域への挑戦と社会貢献を両立したい",
                # 稼働可能時間
                "available_hours": "週5〜10時間程度"
            },
            # プロジェクト参加履歴セクション
            "projects": [
                {
                    # プロジェクト名
                    "title": "地方創生プロジェクトのPM支援",
                    # 企業名
                    "company": "地方自治体A",
                    # プロジェクト概要
                    "description": "地方自治体のDX推進プロジェクトにおいて、プロダクトマネジメントの知見を活かした支援を実施",
                    # 担当した役割
                    "role": "プロジェクトマネージャー（副業）",
                    # 参加期間（開始）
                    "start_date": "2023年6月",
                    # 参加期間（終了）
                    "end_date": "2024年3月",
                    # 現在進行中かどうか
                    "is_ongoing": False,
                    # 成果・実績
                    "achievements": [
                        "住民向けサービスのUI/UX改善提案",
                        "開発チームのアジャイル導入支援",
                        "KPI設計と効果測定の仕組み構築"
                    ],
                    # 使用したスキル
                    "skills_used": ["プロダクトマネジメント", "アジャイル", "UI/UXデザイン"],
                    # プロジェクトの種類
                    "project_type": "プロボノ",
                    # 活動内容の詳細
                    "details": "月2回のオンラインミーティングと、現地でのワークショップ開催を通じて、地方自治体のDX推進を支援しました。特に住民向けポータルサイトのリニューアルプロジェクトでは、ユーザーリサーチから要件定義、開発チームとの連携まで幅広く関わりました。"
                },
                {
                    # プロジェクト名
                    "title": "スタートアップの事業開発支援",
                    # 企業名
                    "company": "株式会社スタートアップB",
                    # プロジェクト概要
                    "description": "シード期スタートアップの事業計画策定とプロダクト戦略立案を支援",
                    # 担当した役割
                    "role": "事業開発アドバイザー（副業）",
                    # 参加期間（開始）
                    "start_date": "2024年1月",
                    # 参加期間（終了）
                    "end_date": "",
                    # 現在進行中かどうか
                    "is_ongoing": True,
                    # 成果・実績
                    "achievements": [
                        "事業計画書の作成支援",
                        "投資家向けピッチ資料のレビュー"
                    ],
                    # 使用したスキル
                    "skills_used": ["事業開発", "戦略立案", "プレゼンテーション"],
                    # プロジェクトの種類
                    "project_type": "副業",
                    # 活動内容の詳細
                    "details": "週1回のオンラインミーティングで事業の方向性を議論し、必要に応じてドキュメント作成や資料レビューを行っています。"
                }
            ],
            # スキルセクション
            "skills": [
                {"name": "プロダクトマネジメント", "level": "上級", "years": 7},
                {"name": "プロジェクトマネジメント", "level": "上級", "years": 5},
                {"name": "アジャイル/スクラム", "level": "中級", "years": 4},
                {"name": "UI/UXデザイン", "level": "中級", "years": 3},
                {"name": "データ分析", "level": "中級", "years": 3}
            ],
            # 興味分野セクション
            "interests": [
                {
                    "name": "地方創生",
                    "description": "地方自治体のDX推進や地域活性化に興味があります"
                },
                {
                    "name": "教育",
                    "description": "次世代の人材育成に貢献したい"
                },
                {
                    "name": "サステナビリティ",
                    "description": "環境問題や社会課題の解決に取り組む企業を支援したい"
                }
            ],
            # 活動実績セクション
            "activities": [
                {
                    # タイトル
                    "title": "プロボノフォーラム2023登壇",
                    # 説明
                    "description": "副業・プロボノ経験者として、本業との両立方法についてパネルディスカッションに参加",
                    # 活動日
                    "date": "2023年11月",
                    # カテゴリ
                    "category": "登壇",
                    # 関連URL
                    "url": ""
                },
                {
                    # タイトル
                    "title": "社会人インターン体験記の執筆",
                    # 説明
                    "description": "サンカクでの活動を通じて学んだことをブログにまとめて公開",
                    # 活動日
                    "date": "2024年2月",
                    # カテゴリ
                    "category": "執筆",
                    # 関連URL
                    "url": ""
                }
            ]
        }

        # テンプレートファイルを保存
        try:
            # ファイルを開いて書き込む（UTF-8エンコーディングを指定）
            with open(self._data_file_path, 'w', encoding='utf-8') as file:
                # JSONとして書き込む
                json.dump(template, file, ensure_ascii=False, indent=4)
            # 成功ログを出力
            self.log_info(f"# テンプレートファイルを作成しました: {self._data_file_path}")
        except IOError as e:
            # エラーが発生した場合はログを出力
            self.log_error(f"# テンプレートファイル作成エラー: {str(e)}")
