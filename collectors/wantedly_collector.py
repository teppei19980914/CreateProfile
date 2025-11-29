# -*- coding: utf-8 -*-
"""
Wantedlyコレクターモジュール - Webスクレイピング＆JSONファイル連携

【機能要件】FR-003: Wantedly情報収集
【仕様】
- FR-003-01: プロフィール基本情報を取得
- FR-003-02: 職歴・学歴（LifeStory）を取得
- FR-003-03: スキル・資格情報を取得
- FR-003-04: 価値観（What/Why/How）を取得
- FR-003-05: ストーリー記事情報を取得
- FR-003-06: Seleniumによる動的コンテンツ取得に対応

【外部連携】（設計書 7.1 参照）
- データソース: Wantedlyプロフィールページ
- 技術: Selenium + BeautifulSoup + JSONファイル
- 注意: パブリックAPIなし、サイト構造変更の影響を受ける可能性

【出力データ構造】（仕様書 1.2.3 参照）
{
    "service": "wantedly",
    "success": true,
    "profile": {...},
    "life_story": {"work_history": [...], "education": [...]},
    "skills": [...],
    "certifications": [...],
    "values": {...},
    "stories": [...]
}
"""

# ファイルパス操作のための標準ライブラリをインポート
import os

# JSONファイルを扱うための標準ライブラリをインポート
import json

# 時間操作用ライブラリをインポート
import time

# HTTPリクエストを行うためのライブラリをインポート
import requests

# HTMLパース用のライブラリをインポート
from bs4 import BeautifulSoup

# 型ヒントのためのTypingモジュールをインポート
from typing import Dict, Any, List, Optional

# Selenium関連のインポート
try:
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from webdriver_manager.chrome import ChromeDriverManager
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False

# ベースコレクタークラスをインポート
from .base import BaseCollector

# ヘルパー関数をインポート
from utils.helpers import get_input_dir


class WantedlyCollector(BaseCollector):
    """
    Wantedlyからデータを収集するコレクタークラス

    【機能要件】FR-003: Wantedly情報収集
    【設計】（設計書 4.2 参照）
    - 継承: BaseCollector
    - データソース: JSONファイル + Webスクレイピング
    - 技術スタック: Selenium, BeautifulSoup, requests

    【設定項目】（config.json services.wantedly）
    - enabled: サービス有効/無効
    - collect_profile: プロフィール収集の有効/無効
    - collect_experience: 職歴収集の有効/無効
    - collect_skills: スキル収集の有効/無効
    - collect_values: 価値観収集の有効/無効
    - collect_stories: ストーリー収集の有効/無効

    【制約】（要件定義書 CON-007 参照）
    - サイト構造変更時に動作不能の可能性あり
    """

    def __init__(self) -> None:
        """
        WantedlyCollectorの初期化

        【処理】
        - 親クラス(BaseCollector)の初期化
        - プロフィールURL・ユーザー名の取得
        - JSONデータファイルパスの設定
        - 収集オプションの設定
        """
        # 親クラスの初期化を呼び出す（サービス名として"wantedly"を指定）
        super().__init__("wantedly")

        # WantedlyプロフィールURLを認証情報から取得
        self._profile_url = self._credentials.get("profile_url", "")

        # Wantedlyユーザー名を認証情報から取得
        self._username = self._credentials.get("username", "")

        # Wantedlyデータファイルのパスを設定
        self._data_file_path = os.path.join(get_input_dir(), "wantedly_profile.json")

        # プロフィール情報を収集するかどうかの設定を取得
        self._collect_profile = self._config.get("collect_profile", True)

        # 職歴情報を収集するかどうかの設定を取得
        self._collect_experience = self._config.get("collect_experience", True)

        # スキル情報を収集するかどうかの設定を取得
        self._collect_skills = self._config.get("collect_skills", True)

        # 価値観情報を収集するかどうかの設定を取得
        self._collect_values = self._config.get("collect_values", True)

        # ストーリー記事を収集するかどうかの設定を取得
        self._collect_stories = self._config.get("collect_stories", True)

    def validate_credentials(self) -> bool:
        """
        # 認証情報が有効かどうかを検証するメソッド
        # データファイルが存在するかを確認する
        """
        # データファイルが存在するかチェック
        if not os.path.exists(self._data_file_path):
            # データファイルが存在しない場合は警告ログを出力
            self.log_warning(f"# Wantedlyデータファイルが見つかりません: {self._data_file_path}")
            # 警告メッセージを追加
            self.log_warning("# INPUT/wantedly_profile.jsonにプロフィール情報を配置してください")
            # Falseを返す
            return False

        # 認証情報は有効
        return True

    def collect(self) -> Dict[str, Any]:
        """
        # Wantedlyからデータを収集するメインメソッド
        # Webスクレイピングでプロフィール、職歴、スキル、価値観情報などを取得して返す
        """
        # 収集開始のログを出力
        self.log_info("# データ収集を開始します")

        # 収集データを初期化
        self._collected_data = {
            # サービス名を設定
            "service": "wantedly",
            # プロフィールURLを設定
            "profile_url": self._profile_url,
            # ユーザー名を設定
            "username": self._username,
            # プロフィール情報用の空辞書
            "profile": {},
            # 職歴リスト用の空リスト
            "experience": [],
            # 学歴リスト用の空リスト
            "education": [],
            # スキルリスト用の空リスト
            "skills": [],
            # 資格リスト用の空リスト
            "certifications": [],
            # 価値観情報用の空辞書
            "values": {},
            # 実績リスト用の空リスト
            "achievements": [],
            # ストーリー記事リスト用の空リスト
            "stories": [],
            # 収集に成功したかどうかのフラグ
            "success": False
        }

        # プロフィールURLがある場合はWebから取得
        if self._profile_url and SELENIUM_AVAILABLE:
            # LifeStoryセクションからデータを取得
            life_story_data = self._fetch_life_story_data()

            if life_story_data:
                # 職歴情報
                if self._collect_experience:
                    self._collected_data["experience"] = life_story_data.get("experience", [])
                    self._collected_data["education"] = life_story_data.get("education", [])

                # スキル・資格情報
                if self._collect_skills:
                    self._collected_data["skills"] = life_story_data.get("skills", [])
                    self._collected_data["certifications"] = life_story_data.get("certifications", [])

        # JSONファイルからの補完データを読み込む
        wantedly_data = {}
        if os.path.exists(self._data_file_path):
            wantedly_data = self._load_data_file() or {}

        # プロフィール情報の収集（JSONファイルから）
        if self._collect_profile and wantedly_data:
            self._collected_data["profile"] = self._extract_profile(wantedly_data)

        # 価値観情報の収集（JSONファイルから）
        if self._collect_values and wantedly_data:
            self._collected_data["values"] = self._extract_values(wantedly_data)

        # ストーリー記事の収集
        if self._collect_stories:
            # ストーリー記事を取得して保存
            self._collected_data["stories"] = self._extract_stories(wantedly_data)

        # 収集成功フラグを更新
        self._collected_data["success"] = True

        # 収集完了のログを出力
        self.log_info("# データ収集が完了しました")

        # 収集したデータを返す
        return self._collected_data

    def _load_data_file(self) -> Optional[Dict[str, Any]]:
        """
        # Wantedlyデータファイルを読み込むプライベートメソッド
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

    def _fetch_life_story_data(self) -> Dict[str, Any]:
        """
        # SeleniumでLifeStoryセクションから職歴・学歴・スキル・資格を取得
        """
        import re

        driver = None
        result = {
            "experience": [],
            "education": [],
            "skills": [],
            "certifications": []
        }

        try:
            self.log_info("# LifeStoryセクションからデータを取得中...")

            # Chromeオプションを設定
            chrome_options = Options()
            chrome_options.add_argument("--headless=new")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--window-size=1920,1080")
            chrome_options.add_argument("--log-level=3")

            # WebDriverを初期化
            service = Service(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=chrome_options)

            # プロフィールページを開く
            driver.get(self._profile_url)
            time.sleep(5)

            # 「すべて見る」「さらに表示」ボタンをクリック
            for xpath in ['//button[contains(text(), "をすべて見る")]', '//button[contains(text(), "さらに表示")]']:
                buttons = driver.find_elements(By.XPATH, xpath)
                for btn in buttons:
                    try:
                        driver.execute_script("arguments[0].click();", btn)
                        time.sleep(0.5)
                    except Exception:
                        pass
            time.sleep(2)

            # BeautifulSoupでパース
            soup = BeautifulSoup(driver.page_source, 'html.parser')

            # LifeStoryセクションを探す
            life_story = soup.find('section', class_=lambda x: x and 'LifeStory__Section' in x)

            if not life_story:
                self.log_warning("# LifeStoryセクションが見つかりません")
                return result

            # テキストを行ごとに取得
            text = life_story.get_text(separator='\n', strip=True)
            lines = [l.strip() for l in text.split('\n') if l.strip()]

            # 職歴を抽出
            experience = []
            i = 0
            while i < len(lines):
                line = lines[i]
                # 会社名を検出（株式会社、合同会社、または特定の会社名パターン）
                is_company = False
                if '株式会社' in line or '合同会社' in line:
                    is_company = True
                elif 'ACMOS' in line:
                    # ACMOSの場合、前の行が別の会社でないことを確認
                    is_company = True

                if is_company:
                    company_name = line
                    position = ""
                    period = ""
                    description = ""

                    # 次の数行から情報を取得
                    for j in range(i+1, min(i+10, len(lines))):
                        next_line = lines[j]
                        # 期間のパターン
                        if re.match(r'\d{4}年\d{1,2}月', next_line):
                            if not period:
                                period = next_line
                            elif ' - ' not in period:
                                period = f"{period} - {next_line}"
                        # 役職のパターン
                        elif next_line in ['システムエンジニア', 'プログラマー', 'エンジニア', 'マネージャー', 'Research ＆ Development DXソリューション']:
                            position = next_line
                        # 期間（○年間、○ヶ月）
                        elif re.match(r'^\d+年間$', next_line) or re.match(r'^\d+ヶ月$', next_line):
                            pass  # 勤続期間
                        # 説明文
                        elif next_line.startswith('・') or '紹介' in next_line:
                            description += next_line + " "
                        # 次の会社が始まったら終了
                        if ('株式会社' in next_line or '合同会社' in next_line) and next_line != company_name:
                            break

                    if company_name:
                        experience.append({
                            "company": company_name,
                            "title": position,
                            "period": period,
                            "description": description.strip()
                        })
                i += 1

            result["experience"] = experience
            self.log_info(f"# {len(experience)}件の職歴を抽出しました")

            # 資格を抽出
            certifications = []
            for i, line in enumerate(lines):
                # 資格・試験のパターン
                if re.search(r'(合格|取得|試験)', line) and len(line) < 80:
                    # 不要な行をスキップ
                    skip_patterns = [
                        '・',  # 説明文
                        '情報処理試験(IPA)',  # カテゴリタイトル
                        '資格・試験：',  # カテゴリタイトル
                        '資格/試験',  # カテゴリタイトル
                    ]
                    should_skip = any(pattern in line for pattern in skip_patterns)

                    if not should_skip:
                        # 日付を探す
                        date = ""
                        for j in range(max(0, i-2), min(len(lines), i+3)):
                            date_match = re.search(r'(\d{4}年\d{1,2}月)', lines[j])
                            if date_match:
                                date = date_match.group(1)
                                break

                        # 重複チェック
                        if not any(c["name"] == line for c in certifications):
                            certifications.append({
                                "name": line,
                                "date": date,
                                "status": "取得" if "取得" in line else "合格" if "合格" in line else "受験中"
                            })

            result["certifications"] = certifications
            self.log_info(f"# {len(certifications)}件の資格を抽出しました")

            # スキル（資格からスキルを抽出）
            skills = []
            skill_keywords = ['Java', 'Python', 'SQL', 'Linux', 'Azure', 'AWS', 'PostgreSQL', 'Oracle', 'Excel']
            for cert in certifications:
                for keyword in skill_keywords:
                    if keyword.lower() in cert["name"].lower():
                        if not any(s["name"] == keyword for s in skills):
                            skills.append({"name": keyword, "level": "", "years": 0})

            result["skills"] = skills
            self.log_info(f"# {len(skills)}件のスキルを抽出しました")

            return result

        except Exception as e:
            self.log_error(f"# LifeStoryデータ取得エラー: {str(e)}")
            return result
        finally:
            if driver:
                driver.quit()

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
            # カバー画像URLを取得
            "cover_image_url": profile.get("cover_image_url", ""),
            # フォロワー数を取得
            "followers": profile.get("followers", 0),
            # 「話を聞きたい」数を取得
            "want_to_visit": profile.get("want_to_visit", 0),
            # プロフィールURLを取得
            "profile_url": self._profile_url
        }

    def _extract_experience(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        # 職歴情報を抽出するプライベートメソッド
        # データファイルから職歴リストを取得して返す
        """
        # 職歴取得開始のログを出力
        self.log_info("# 職歴情報を抽出中...")

        # experienceセクションを取得
        experience_list = data.get("experience", [])

        # 職歴リストを初期化
        experiences = []

        # 各職歴から必要な情報を抽出
        for exp in experience_list:
            # 職歴情報を追加
            experiences.append({
                # 役職を取得
                "title": exp.get("title", ""),
                # 会社名を取得
                "company": exp.get("company", ""),
                # 会社の説明を取得
                "company_description": exp.get("company_description", ""),
                # 開始日を取得
                "start_date": exp.get("start_date", ""),
                # 終了日を取得
                "end_date": exp.get("end_date", ""),
                # 現在の職かどうかを取得
                "is_current": exp.get("is_current", False),
                # 職務内容を取得
                "description": exp.get("description", ""),
                # 実績を取得
                "highlights": exp.get("highlights", [])
            })

        # 職歴数をログに出力
        self.log_info(f"# {len(experiences)}件の職歴を抽出しました")

        # 職歴リストを返す
        return experiences

    def _extract_education(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        # 学歴情報を抽出するプライベートメソッド
        # データファイルから学歴リストを取得して返す
        """
        # 学歴取得開始のログを出力
        self.log_info("# 学歴情報を抽出中...")

        # educationセクションを取得
        education_list = data.get("education", [])

        # 学歴リストを初期化
        educations = []

        # 各学歴から必要な情報を抽出
        for edu in education_list:
            # 学歴情報を追加
            educations.append({
                # 学校名を取得
                "school": edu.get("school", ""),
                # 学部/学科を取得
                "faculty": edu.get("faculty", ""),
                # 入学年を取得
                "start_year": edu.get("start_year", ""),
                # 卒業年を取得
                "end_year": edu.get("end_year", ""),
                # 説明を取得
                "description": edu.get("description", "")
            })

        # 学歴数をログに出力
        self.log_info(f"# {len(educations)}件の学歴を抽出しました")

        # 学歴リストを返す
        return educations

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

    def _extract_values(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        # 価値観情報を抽出するプライベートメソッド
        # データファイルからWantedly特有の「価値観」情報を取得して返す
        """
        # 価値観取得開始のログを出力
        self.log_info("# 価値観情報を抽出中...")

        # valuesセクションを取得
        values = data.get("values", {})

        # 必要な情報を抽出して返す
        return {
            # 仕事で大切にしていることを取得
            "work_importance": values.get("work_importance", ""),
            # 将来やりたいことを取得
            "future_goals": values.get("future_goals", ""),
            # 仕事のスタイルを取得
            "work_style": values.get("work_style", ""),
            # 「この先やってみたいこと」を取得
            "want_to_do": values.get("want_to_do", ""),
            # 「現在の課題」を取得
            "current_challenges": values.get("current_challenges", ""),
            # 「大事にしていること」を取得
            "important_things": values.get("important_things", []),
            # 「職場環境の希望」を取得
            "workplace_preferences": values.get("workplace_preferences", [])
        }

    def _extract_achievements(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        # 実績情報を抽出するプライベートメソッド
        # データファイルから実績リストを取得して返す
        """
        # 実績取得開始のログを出力
        self.log_info("# 実績情報を抽出中...")

        # achievementsセクションを取得
        achievements_list = data.get("achievements", [])

        # 実績リストを初期化
        achievements = []

        # 各実績から必要な情報を抽出
        for achievement in achievements_list:
            # 実績情報を追加
            achievements.append({
                # タイトルを取得
                "title": achievement.get("title", ""),
                # 説明を取得
                "description": achievement.get("description", ""),
                # 日付を取得
                "date": achievement.get("date", ""),
                # カテゴリを取得
                "category": achievement.get("category", "")
            })

        # 実績数をログに出力
        self.log_info(f"# {len(achievements)}件の実績を抽出しました")

        # 実績リストを返す
        return achievements

    def _extract_stories(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        # ストーリー記事を抽出するプライベートメソッド
        # まずWebスクレイピングでストーリーを取得し、失敗した場合はデータファイルから取得
        """
        # ストーリー取得開始のログを出力
        self.log_info("# ストーリー記事を抽出中...")

        # Webスクレイピングでストーリーを取得
        stories = self._fetch_stories_from_web()

        # Webスクレイピングで取得できなかった場合、データファイルから取得
        if not stories:
            self.log_info("# Webからの取得に失敗、データファイルから取得を試みます...")
            stories = self._extract_stories_from_file(data)

        # ストーリー数をログに出力
        self.log_info(f"# {len(stories)}件のストーリー記事を抽出しました")

        # ストーリーリストを返す
        return stories

    def _fetch_stories_from_web(self) -> List[Dict[str, Any]]:
        """
        # Webスクレイピングでストーリーを取得するプライベートメソッド
        # Seleniumが利用可能な場合はSeleniumを使用し、全ストーリーを取得
        # Seleniumが利用できない場合はrequestsを使用（初期表示の10件のみ）
        """
        # プロフィールURLがない場合は空リストを返す
        if not self._profile_url:
            self.log_warning("# プロフィールURLが設定されていません")
            return []

        # プロフィールURLからユーザーIDまたはスラッグを取得
        # 例: https://www.wantedly.com/id/teppei_urata -> teppei_urata
        url_parts = self._profile_url.rstrip('/').split('/')
        user_slug = url_parts[-1] if url_parts else ""

        if not user_slug:
            self.log_warning("# ユーザースラッグを取得できません")
            return []

        # ストーリーページのURLを構築
        stories_url = f"https://www.wantedly.com/id/{user_slug}/post_articles"

        self.log_info(f"# ストーリーページからデータを取得中: {stories_url}")

        # Seleniumが利用可能な場合はSeleniumを使用
        if SELENIUM_AVAILABLE:
            stories = self._fetch_stories_with_selenium(stories_url)
            if stories:
                return stories
            self.log_warning("# Selenium取得に失敗、requestsにフォールバック")

        # requestsを使用してストーリーを取得
        return self._fetch_stories_with_requests(stories_url)

    def _fetch_stories_with_selenium(self, stories_url: str) -> List[Dict[str, Any]]:
        """
        # Seleniumを使用してストーリーを取得するプライベートメソッド
        # 「すべて見る」ボタンをクリックして全ストーリーを表示し、DOM要素から取得
        """
        driver = None
        try:
            self.log_info("# Seleniumを使用してストーリーを取得中...")

            # Chromeオプションを設定
            chrome_options = Options()
            # ヘッドレスモードで実行
            chrome_options.add_argument("--headless=new")
            # GPUを無効化
            chrome_options.add_argument("--disable-gpu")
            # サンドボックスを無効化（Windows対応）
            chrome_options.add_argument("--no-sandbox")
            # 共有メモリを無効化
            chrome_options.add_argument("--disable-dev-shm-usage")
            # ウィンドウサイズを設定
            chrome_options.add_argument("--window-size=1920,1080")
            # User-Agentを設定
            chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
            # ログレベルを設定
            chrome_options.add_argument("--log-level=3")

            # WebDriverを初期化
            service = Service(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=chrome_options)

            # ページを開く
            driver.get(stories_url)

            # ページの読み込みを待機
            time.sleep(3)

            # 「すべて見る」ボタンをクリックして全ストーリーを表示
            try:
                # 「をすべて見る」を含むボタンを探す
                show_all_buttons = driver.find_elements(By.XPATH, '//button[contains(text(), "をすべて見る")]')
                self.log_info(f"# {len(show_all_buttons)}個の「すべて見る」ボタンを検出")

                for btn in show_all_buttons:
                    try:
                        # JavaScriptでクリック（要素が他の要素に隠れている場合も対応）
                        driver.execute_script("arguments[0].click();", btn)
                        time.sleep(1)
                    except Exception:
                        pass
            except Exception as e:
                self.log_warning(f"# ボタンクリックエラー: {str(e)}")

            # 少し待機してコンテンツの読み込みを待つ
            time.sleep(2)

            # DOM要素からストーリーURLを取得
            story_links = driver.find_elements(By.CSS_SELECTOR, 'a[href*="/post_articles/"]')

            # ユニークなストーリーURLを抽出
            story_urls = set()
            for link in story_links:
                href = link.get_attribute("href")
                if href and "/post_articles/" in href and "/users/" in href:
                    story_urls.add(href)

            self.log_info(f"# Seleniumで{len(story_urls)}件のストーリーURLを取得しました")

            # 各URLからストーリー情報を取得
            stories = []
            for story_url in sorted(story_urls):
                # ストーリーIDを抽出
                story_id = story_url.split("/post_articles/")[-1]

                story_data = {
                    "title": "",
                    "url": story_url,
                    "cover_image_url": "",
                    "published_at": "",
                    "story_id": story_id,
                    "body": "",
                    "category": "",
                    "company": "",
                    "likes_count": 0,
                    "summary": ""
                }
                stories.append(story_data)

            # 各ストーリーの詳細情報（タイトル、本文）を取得
            for story in stories:
                story_url = story.get('url', '')
                if story_url:
                    title, body, published_at = self._fetch_story_details(story_url)
                    story['title'] = title
                    story['body'] = body
                    story['published_at'] = published_at

            # 公開日でソート（新しい順）
            stories.sort(key=lambda x: x.get('published_at', ''), reverse=True)

            return stories

        except Exception as e:
            self.log_error(f"# Selenium取得エラー: {str(e)}")
            return []
        finally:
            # WebDriverを終了
            if driver:
                driver.quit()

    def _fetch_story_details(self, story_url: str) -> tuple:
        """
        # ストーリーの詳細情報（タイトル、本文、公開日）を取得
        """
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'ja,en-US;q=0.7,en;q=0.3',
            }

            response = requests.get(story_url, headers=headers, timeout=30)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            # タイトルを取得
            title = ""
            title_elem = soup.find('h1') or soup.find('title')
            if title_elem:
                title = title_elem.get_text(strip=True)
                # Wantedlyのタイトルから不要な部分を除去
                if " | " in title:
                    title = title.split(" | ")[0]

            # 本文を取得
            body = ""
            article = soup.find('article')
            if article:
                body = article.get_text(separator='\n', strip=True)

            # 公開日を取得（metaタグまたはtime要素から）
            published_at = ""
            time_elem = soup.find('time')
            if time_elem:
                published_at = time_elem.get('datetime', '') or time_elem.get_text(strip=True)

            return title, body, published_at

        except Exception as e:
            self.log_warning(f"# ストーリー詳細取得エラー ({story_url}): {str(e)}")
            return "", "", ""

    def _fetch_stories_with_requests(self, stories_url: str) -> List[Dict[str, Any]]:
        """
        # requestsを使用してストーリーを取得するプライベートメソッド
        # 初期表示の10件のみ取得可能
        """
        try:
            # HTTPヘッダーを設定
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'ja,en-US;q=0.7,en;q=0.3',
            }

            # HTTPリクエストを送信
            response = requests.get(stories_url, headers=headers, timeout=30)
            response.raise_for_status()

            # HTMLをパース
            soup = BeautifulSoup(response.content, 'html.parser')

            # Next.jsの__NEXT_DATA__スクリプトを探す
            next_data_script = soup.find('script', id='__NEXT_DATA__')

            if not next_data_script:
                self.log_warning("# Next.jsデータが見つかりません")
                return []

            # JSONをパース
            next_data = json.loads(next_data_script.string)

            # Apollo Clientのキャッシュからストーリーデータを取得
            apollo = next_data.get('props', {}).get('pageProps', {}).get('__apollo', {})
            gateway = apollo.get('graphqlGatewayInitialState', {})

            # ProfilePageStoryエントリを抽出
            stories = []
            for key, value in gateway.items():
                if key.startswith('ProfilePageStory:'):
                    story_data = {
                        "title": value.get("title", ""),
                        "url": value.get("storyUrl", ""),
                        "cover_image_url": value.get("coverImageUrl", ""),
                        "published_at": value.get("publishedAt", ""),
                        "story_id": value.get("id", ""),
                        "body": "",
                        "category": "",
                        "company": "",
                        "likes_count": 0,
                        "summary": ""
                    }
                    stories.append(story_data)

            # 公開日でソート（新しい順）
            stories.sort(key=lambda x: x.get('published_at', ''), reverse=True)

            self.log_info(f"# requestsで{len(stories)}件のストーリーを取得しました")

            # 各ストーリーの本文を取得
            for story in stories:
                story_url = story.get('url', '')
                if story_url:
                    body = self._fetch_story_body(story_url)
                    story['body'] = body

            return stories

        except requests.RequestException as e:
            self.log_error(f"# ストーリー取得中にエラーが発生しました: {str(e)}")
            return []
        except json.JSONDecodeError as e:
            self.log_error(f"# JSONパースエラー: {str(e)}")
            return []
        except Exception as e:
            self.log_error(f"# 予期しないエラー: {str(e)}")
            return []

    def _fetch_story_body(self, story_url: str) -> str:
        """
        # 個別のストーリー記事の本文を取得するプライベートメソッド
        """
        try:
            # HTTPヘッダーを設定
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'ja,en-US;q=0.7,en;q=0.3',
            }

            # HTTPリクエストを送信
            response = requests.get(story_url, headers=headers, timeout=30)
            response.raise_for_status()

            # HTMLをパース
            soup = BeautifulSoup(response.content, 'html.parser')

            # Next.jsの__NEXT_DATA__スクリプトを探す
            next_data_script = soup.find('script', id='__NEXT_DATA__')

            if next_data_script:
                # JSONをパース
                next_data = json.loads(next_data_script.string)

                # Apollo Clientのキャッシュから記事データを取得
                apollo = next_data.get('props', {}).get('pageProps', {}).get('__apollo', {})
                gateway = apollo.get('graphqlGatewayInitialState', {})

                # PostArticleエントリを探す
                for key, value in gateway.items():
                    if key.startswith('PostArticle:'):
                        body = value.get('body', '')
                        if body:
                            return body

            # __NEXT_DATA__がない場合、またはbodyが取得できない場合
            # HTMLの<article>タグから本文を取得
            article = soup.find('article')
            if article:
                # 本文テキストを取得
                body_text = article.get_text(separator='\n', strip=True)
                return body_text

            return ""

        except Exception as e:
            self.log_warning(f"# ストーリー本文取得エラー: {str(e)}")
            return ""

    def _extract_stories_from_file(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        # データファイルからストーリー記事を抽出するプライベートメソッド
        # フォールバック用
        """
        # storiesセクションを取得
        stories_list = data.get("stories", [])

        # ストーリーリストを初期化
        stories = []

        # 各ストーリーから必要な情報を抽出
        for story in stories_list:
            # ストーリー情報を追加
            stories.append({
                # タイトルを取得
                "title": story.get("title", ""),
                # 記事URLを取得
                "url": story.get("url", ""),
                # 本文を取得
                "body": story.get("body", ""),
                # 公開日を取得
                "published_at": story.get("published_at", ""),
                # カテゴリを取得（募集、社員インタビューなど）
                "category": story.get("category", ""),
                # 関連会社を取得
                "company": story.get("company", ""),
                # いいね数を取得
                "likes_count": story.get("likes_count", 0),
                # 概要を取得
                "summary": story.get("summary", "")
            })

        # ストーリーリストを返す
        return stories

    def _create_template_file(self) -> None:
        """
        # テンプレートファイルを作成するプライベートメソッド
        # 初回実行時にサンプルのJSON構造を提供する
        """
        # テンプレートのログを出力
        self.log_info("# Wantedlyデータファイルのテンプレートを作成します")

        # テンプレートデータを定義
        template = {
            # プロフィールセクション
            "profile": {
                # 氏名
                "name": "山田 太郎",
                # 一言紹介
                "tagline": "世界をより良くするプロダクトを作りたい",
                # 自己紹介文
                "introduction": "ソフトウェアエンジニアとして5年以上の経験があります。チームで協力しながら、ユーザーに価値を届けることにやりがいを感じています。",
                # 現在の職種
                "current_position": "シニアエンジニア",
                # 現在の会社
                "current_company": "株式会社サンプル",
                # 所在地
                "location": "東京都",
                # フォロワー数
                "followers": 150,
                # 「話を聞きたい」数
                "want_to_visit": 30
            },
            # 職歴セクション
            "experience": [
                {
                    # 役職
                    "title": "シニアエンジニア",
                    # 会社名
                    "company": "株式会社サンプル",
                    # 会社の説明
                    "company_description": "SaaS企業",
                    # 開始日
                    "start_date": "2021年4月",
                    # 終了日
                    "end_date": "",
                    # 現在の職かどうか
                    "is_current": True,
                    # 職務内容
                    "description": "Webアプリケーションの設計・開発を担当。チームリーダーとして5名のメンバーをマネジメント。",
                    # 実績
                    "highlights": [
                        "新規サービス立ち上げで売上30%向上に貢献",
                        "開発プロセス改善でリリースサイクルを50%短縮"
                    ]
                }
            ],
            # 学歴セクション
            "education": [
                {
                    # 学校名
                    "school": "東京大学",
                    # 学部/学科
                    "faculty": "工学部 情報工学科",
                    # 入学年
                    "start_year": "2013",
                    # 卒業年
                    "end_year": "2017",
                    # 説明
                    "description": ""
                }
            ],
            # スキルセクション
            "skills": [
                {"name": "Python", "level": "上級", "years": 5},
                {"name": "JavaScript", "level": "上級", "years": 4},
                {"name": "AWS", "level": "中級", "years": 3},
                {"name": "チームマネジメント", "level": "中級", "years": 2}
            ],
            # 価値観セクション
            "values": {
                # 仕事で大切にしていること
                "work_importance": "ユーザーに本当に価値を届けること",
                # 将来やりたいこと
                "future_goals": "テックリードとしてチームを率いながら、社会課題を解決するプロダクトを作りたい",
                # 仕事のスタイル
                "work_style": "チームで協力しながら、スピード感を持って開発を進めることが好き",
                # この先やってみたいこと
                "want_to_do": "AIを活用したプロダクト開発、グローバル展開",
                # 現在の課題
                "current_challenges": "より大規模なシステム設計の経験を積みたい",
                # 大事にしていること
                "important_things": [
                    "ユーザーファースト",
                    "継続的な学習",
                    "チームワーク"
                ],
                # 職場環境の希望
                "workplace_preferences": [
                    "裁量が大きい",
                    "リモートワーク可",
                    "成長機会が多い"
                ]
            },
            # 実績セクション
            "achievements": [
                {
                    # タイトル
                    "title": "社内MVPエンジニア賞",
                    # 説明
                    "description": "年間で最も貢献したエンジニアとして表彰",
                    # 日付
                    "date": "2023年12月",
                    # カテゴリ
                    "category": "表彰"
                }
            ],
            # ストーリー記事セクション
            "stories": [
                {
                    # タイトル
                    "title": "エンジニアとして成長できた3つの理由",
                    # 記事URL
                    "url": "https://www.wantedly.com/companies/sample/post_articles/123456",
                    # 本文
                    "body": "私がエンジニアとして成長できた理由を振り返ってみました。\n\n## 1. 挑戦的な環境\n新しい技術に積極的にチャレンジできる環境があったことが大きかったです。\n\n## 2. 素晴らしいチームメンバー\n経験豊富な先輩エンジニアからのフィードバックが非常に有益でした。\n\n## 3. ユーザーファーストの文化\n常にユーザー価値を考える文化が、技術だけでなくプロダクト思考も養ってくれました。",
                    # 公開日
                    "published_at": "2024年3月15日",
                    # カテゴリ
                    "category": "社員インタビュー",
                    # 関連会社
                    "company": "株式会社サンプル",
                    # いいね数
                    "likes_count": 45,
                    # 概要
                    "summary": "エンジニアとしての成長を支えた3つの要素について語ります。"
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
