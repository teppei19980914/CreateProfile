# -*- coding: utf-8 -*-
"""
Markdown出力モジュール - 分析レポート生成エンジン

【機能要件】FR-006: レポート生成
【仕様】（仕様書 1.4 参照）
- FR-006-01: 分析結果をMarkdown形式で出力
- FR-006-02: 各カテゴリのサマリー・詳細・根拠を含める
- FR-006-03: ビッグファイブのスコアを表形式で表示
- FR-006-04: タイムスタンプ付きファイル名で保存
- FR-006-05: 生データを含めるオプションを提供

【出力形式】（仕様書 1.4 参照）
- ファイルパス: OUTPUT/profile_analysis_YYYYMMDD_HHMMSS.md
- エンコーディング: UTF-8
- セクション構成:
  1. タイトル・生成日時
  2. 総合的な人物像
  3. ビッグファイブ性格特性
  4. 基本性格分析（思考スタイル、EQ）
  5. 対人関係・チーム特性
  6. 成長・適応特性
  7. 価値観・動機
  8. 統合分析
  9. データソース
  10. 注意事項・フッター
"""

# ファイルパス操作のための標準ライブラリをインポート
import os

# 型ヒントのためのTypingモジュールをインポート
from typing import Dict, Any, List, Optional

# 設定読み込み用のConfigLoaderをインポート
from utils.config import ConfigLoader

# ロガー取得用の関数をインポート
from utils.logger import get_logger

# ヘルパー関数をインポート
from utils.helpers import get_timestamp, get_formatted_datetime, get_output_dir, ensure_directory_exists


class MarkdownOutput:
    """
    分析結果をMarkdownファイルとして出力するクラス

    【機能要件】FR-006: レポート生成
    【設計】
    - 13カテゴリの分析結果を読みやすいMarkdown形式に変換
    - ビッグファイブスコアの視覚化（■/□バー表示）
    - 各セクションごとの要約・詳細・根拠の表示

    【設定項目】（config.json output）
    - filename_prefix: ファイル名接頭辞（デフォルト: profile_analysis）
    - include_timestamp: タイムスタンプ含有（デフォルト: true）
    - include_raw_data: 生データ含有（デフォルト: false）
    """

    def __init__(self) -> None:
        """
        MarkdownOutputの初期化

        【処理】
        - ConfigLoaderから出力設定を取得
        - ファイル名プレフィックス・オプション設定
        - 出力ディレクトリの設定
        """
        # 設定ローダーのインスタンスを取得
        self._config_loader = ConfigLoader()

        # 出力設定を取得
        self._output_config = self._config_loader.get_output_config()

        # 出力ファイル名のプレフィックスを設定から取得
        self._filename_prefix = self._output_config.get("filename_prefix", "profile_analysis")

        # タイムスタンプを含めるかどうかを設定から取得
        self._include_timestamp = self._output_config.get("include_timestamp", True)

        # 生データを含めるかどうかを設定から取得
        self._include_raw_data = self._output_config.get("include_raw_data", False)

        # ロガーを取得
        self._logger = get_logger()

        # 出力ディレクトリを取得
        self._output_dir = get_output_dir()

    def generate(
        self,
        analysis_result: Dict[str, Any],
        collected_data: Dict[str, Any],
        timestamp: Optional[str] = None
    ) -> str:
        """
        # Markdownファイルを生成するメインメソッド
        # 分析結果と収集データを基にMarkdownを作成して保存する
        """
        # 生成開始のログを出力
        self._logger.info("# Markdownレポートを生成中...")

        # 出力ディレクトリが存在することを確認
        ensure_directory_exists(self._output_dir)

        # Markdownコンテンツを生成
        markdown_content = self._build_markdown(analysis_result, collected_data)

        # 出力ファイルパスを生成
        output_file_path = self._generate_file_path(timestamp)

        # ファイルに書き込む
        self._write_file(output_file_path, markdown_content)

        # 生成完了のログを出力
        self._logger.info(f"# Markdownレポートを保存しました: {output_file_path}")

        # 出力ファイルパスを返す
        return output_file_path

    def _generate_file_path(self, timestamp: Optional[str] = None) -> str:
        """
        # 出力ファイルパスを生成するプライベートメソッド
        # タイムスタンプを含めた一意のファイル名を生成する
        """
        # タイムスタンプを含める場合
        if self._include_timestamp:
            # タイムスタンプを取得（引数で渡されていない場合は新規生成）
            if timestamp is None:
                timestamp = get_timestamp()
            # ファイル名を生成
            filename = f"{self._filename_prefix}_{timestamp}.md"
        else:
            # タイムスタンプなしのファイル名を生成
            filename = f"{self._filename_prefix}.md"

        # フルパスを構築して返す
        return os.path.join(self._output_dir, filename)

    def _write_file(self, file_path: str, content: str) -> bool:
        """
        # ファイルに書き込むプライベートメソッド
        # Markdownコンテンツをファイルに保存する
        """
        # ファイル書き込みを試みる
        try:
            # ファイルを開いて書き込む（UTF-8エンコーディングを指定）
            with open(file_path, 'w', encoding='utf-8') as file:
                # コンテンツを書き込む
                file.write(content)
            # 成功を返す
            return True
        except IOError as e:
            # エラーが発生した場合はログを出力
            self._logger.error(f"# ファイル書き込みエラー: {str(e)}")
            # 失敗を返す
            return False

    def _build_markdown(
        self,
        analysis_result: Dict[str, Any],
        collected_data: Dict[str, Any]
    ) -> str:
        """
        # Markdownコンテンツを構築するプライベートメソッド
        # 各セクションを組み合わせて完全なMarkdownを生成する
        """
        # Markdownパーツを初期化
        parts = []

        # タイトルセクションを追加
        parts.append(self._build_title_section())

        # 総合的な人物像セクションを追加（最初に配置）
        parts.append(self._build_overall_profile_section(analysis_result))

        # ビッグファイブセクションを追加
        parts.append(self._build_big_five_section(analysis_result))

        # === 基本性格分析 ===
        parts.append("---\n\n# 基本性格分析")

        # 思考・意思決定スタイルセクションを追加
        parts.append(self._build_thinking_style_section(analysis_result))

        # 感情知性セクションを追加
        parts.append(self._build_emotional_intelligence_section(analysis_result))

        # === 対人関係・チーム特性 ===
        parts.append("---\n\n# 対人関係・チーム特性")

        # コミュニケーションスタイルセクションを追加
        parts.append(self._build_communication_section(analysis_result))

        # リーダーシップスタイルセクションを追加
        parts.append(self._build_leadership_section(analysis_result))

        # チームワーク傾向セクションを追加
        parts.append(self._build_teamwork_section(analysis_result))

        # === 成長・適応特性 ===
        parts.append("---\n\n# 成長・適応特性")

        # 成長マインドセットセクションを追加
        parts.append(self._build_growth_mindset_section(analysis_result))

        # レジリエンスセクションを追加
        parts.append(self._build_resilience_section(analysis_result))

        # === 価値観・動機 ===
        parts.append("---\n\n# 価値観・動機")

        # 興味・趣味セクションを追加
        parts.append(self._build_interests_section(analysis_result))

        # キャリア志向セクションを追加
        parts.append(self._build_career_section(analysis_result))

        # 仕事観セクションを追加
        parts.append(self._build_values_section(analysis_result))

        # === 統合分析 ===
        parts.append("---\n\n# 統合分析")

        # 性格の複雑性セクションを追加
        parts.append(self._build_complexity_section(analysis_result))

        # === 履歴書・実績・スキル ===
        parts.append("---\n\n# 履歴書・実績・スキル")

        # 履歴書フィールドを追加（学歴・職歴・資格を時系列で）
        parts.append(self._build_resume_section(collected_data))

        # 実績フィールドを追加（学歴・職歴単位の実績）
        parts.append(self._build_achievements_section(collected_data))

        # スキルフィールドを追加（プログラミング言語、ツール、クラウド、OS等）
        parts.append(self._build_skills_summary_section(collected_data))

        # データソースセクションを追加
        parts.append(self._build_data_sources_section(collected_data))

        # 生データを含める場合
        if self._include_raw_data:
            # 生データセクションを追加
            parts.append(self._build_raw_data_section(collected_data))

        # フッターセクションを追加
        parts.append(self._build_footer_section())

        # 全パーツを改行2つで結合して返す
        return "\n\n".join(parts)

    def _build_title_section(self) -> str:
        """
        # タイトルセクションを構築するプライベートメソッド
        # レポートのヘッダー部分を生成する
        """
        # 現在の日時を取得
        current_datetime = get_formatted_datetime()

        # タイトルセクションを返す
        return f"""# プロフィール分析レポート

**生成日時**: {current_datetime}

---

このレポートは、各種ソーシャルメディアやプロフェッショナルプロフィールから収集した情報を基に、AI分析によって生成されました。"""

    def _build_overall_profile_section(self, analysis_result: Dict[str, Any]) -> str:
        """
        # 総合的な人物像セクションを構築するプライベートメソッド
        # 最初に表示される最も重要なセクション
        """
        # 総合プロファイルデータを取得
        overall = analysis_result.get("overall_profile", {})

        # 要約を取得
        summary = overall.get("summary", "分析データなし")

        # 詳細を取得
        details = overall.get("details", "")

        # 根拠を取得
        evidence = overall.get("evidence", [])

        # 根拠セクションを構築
        evidence_section = ""
        if evidence:
            evidence_items = "\n".join([f"- {e}" for e in evidence])
            evidence_section = f"""

### この人物を特徴づける要素

{evidence_items}"""

        # セクションを構築して返す
        return f"""# 総合的な人物像

> この人物の全体像と最も際立つ特徴についての分析です。

## キーワード

**{summary}**

## 人物像

{details if details else "詳細な分析データがありません。"}{evidence_section}"""

    def _build_big_five_section(self, analysis_result: Dict[str, Any]) -> str:
        """
        # ビッグファイブ性格特性セクションを構築するプライベートメソッド
        # 心理学的に最も信頼性の高い性格モデル
        """
        # ビッグファイブデータを取得
        big_five = analysis_result.get("big_five", {})

        # スコアを取得
        scores = big_five.get("scores", {})

        # スコアの視覚化を構築
        traits = [
            ("openness", "開放性", "新しい経験への好奇心、創造性"),
            ("conscientiousness", "誠実性", "計画性、責任感、自己規律"),
            ("extraversion", "外向性", "社交性、活動性、ポジティブ感情"),
            ("agreeableness", "協調性", "協力性、思いやり、信頼性"),
            ("neuroticism", "神経症傾向", "感情の安定性（低いほど安定）")
        ]

        # スコアバーを構築
        score_bars = []
        for trait_key, trait_name, trait_desc in traits:
            score = scores.get(trait_key, 0)
            # スコアをバーで表示（■=あり、□=なし）
            filled = "■" * score
            empty = "□" * (5 - score)
            score_bars.append(f"| {trait_name} | {filled}{empty} | {score}/5 | {trait_desc} |")

        score_table = "\n".join(score_bars)

        # 詳細を取得
        details = big_five.get("details", "")

        # 根拠を取得
        evidence = big_five.get("evidence", [])
        evidence_section = ""
        if evidence:
            evidence_items = "\n".join([f"- {e}" for e in evidence])
            evidence_section = f"""

### 根拠となるデータ

{evidence_items}"""

        # セクションを構築して返す
        return f"""# ビッグファイブ性格特性

> 心理学で最も信頼性の高い性格モデルに基づいた分析です。

### 性格特性スコア

| 特性 | スコア | 値 | 説明 |
|:-----|:-------|:---|:-----|
{score_table}

### 詳細分析

{details if details else "詳細な分析データがありません。"}{evidence_section}"""

    def _build_thinking_style_section(self, analysis_result: Dict[str, Any]) -> str:
        """
        # 思考・意思決定スタイルセクションを構築するプライベートメソッド
        """
        thinking = analysis_result.get("thinking_style", {})

        return self._build_analysis_section(
            "思考・意思決定スタイル",
            "論理的思考と直感的思考のバランス、情報処理パターン、意思決定の傾向についての分析です。",
            thinking
        )

    def _build_emotional_intelligence_section(self, analysis_result: Dict[str, Any]) -> str:
        """
        # 感情知性セクションを構築するプライベートメソッド
        """
        eq = analysis_result.get("emotional_intelligence", {})

        return self._build_analysis_section(
            "感情知性（EQ）",
            "自己認識、自己管理、社会的認識、関係管理の4つの観点からの分析です。",
            eq
        )

    def _build_leadership_section(self, analysis_result: Dict[str, Any]) -> str:
        """
        # リーダーシップスタイルセクションを構築するプライベートメソッド
        """
        leadership = analysis_result.get("leadership_style", {})

        return self._build_analysis_section(
            "リーダーシップスタイル",
            "影響力の発揮方法、チームを動かす際のアプローチについての分析です。",
            leadership
        )

    def _build_teamwork_section(self, analysis_result: Dict[str, Any]) -> str:
        """
        # チームワーク傾向セクションを構築するプライベートメソッド
        """
        teamwork = analysis_result.get("teamwork_tendency", {})

        return self._build_analysis_section(
            "チームワーク傾向",
            "チーム内での役割、協働スタイル、他者との関係性についての分析です。",
            teamwork
        )

    def _build_growth_mindset_section(self, analysis_result: Dict[str, Any]) -> str:
        """
        # 成長マインドセットセクションを構築するプライベートメソッド
        """
        growth = analysis_result.get("growth_mindset", {})

        return self._build_analysis_section(
            "成長マインドセット",
            "学習への姿勢、失敗への向き合い方、挑戦への姿勢についての分析です。",
            growth
        )

    def _build_resilience_section(self, analysis_result: Dict[str, Any]) -> str:
        """
        # レジリエンスセクションを構築するプライベートメソッド
        """
        resilience = analysis_result.get("resilience", {})

        return self._build_analysis_section(
            "ストレス対処・レジリエンス",
            "ストレス対処パターン、逆境からの回復力、プレッシャー下でのパフォーマンスについての分析です。",
            resilience
        )

    def _build_complexity_section(self, analysis_result: Dict[str, Any]) -> str:
        """
        # 性格の複雑性セクションを構築するプライベートメソッド
        """
        complexity = analysis_result.get("personality_complexity", {})

        return self._build_analysis_section(
            "性格の複雑性と矛盾",
            "一見矛盾するように見える特性、状況による変化、強みと弱みの表裏一体性についての分析です。",
            complexity
        )

    def _build_personality_section(self, analysis_result: Dict[str, Any]) -> str:
        """
        # 性格特性セクションを構築するプライベートメソッド
        # 性格分析の詳細を表示する
        """
        # 性格データを取得
        personality = analysis_result.get("personality", {})

        # セクションを返す
        return self._build_analysis_section(
            "性格特性",
            "あなたの性格的な特徴やコミュニケーションスタイル、思考パターンについての分析です。",
            personality
        )

    def _build_interests_section(self, analysis_result: Dict[str, Any]) -> str:
        """
        # 興味・趣味セクションを構築するプライベートメソッド
        # 興味関心の詳細を表示する
        """
        # 興味データを取得
        interests = analysis_result.get("interests", {})

        # セクションを返す
        return self._build_analysis_section(
            "興味・趣味",
            "技術的な興味関心やプライベートでの趣味・活動についての分析です。",
            interests
        )

    def _build_skills_section(self, analysis_result: Dict[str, Any]) -> str:
        """
        # スキルセクションを構築するプライベートメソッド
        # スキルと強みの詳細を表示する
        """
        # スキルデータを取得
        skills = analysis_result.get("skills", {})

        # セクションを返す
        return self._build_analysis_section(
            "スキル・強み",
            "技術的なスキルセットやソフトスキル、特筆すべき強みについての分析です。",
            skills
        )

    def _build_career_section(self, analysis_result: Dict[str, Any]) -> str:
        """
        # キャリア志向セクションを構築するプライベートメソッド
        # キャリアプランの詳細を表示する
        """
        # キャリアデータを取得（新形式のcareer_motivationを優先）
        career = analysis_result.get("career_motivation", {})
        # 旧形式にフォールバック
        if not career.get("summary"):
            career = analysis_result.get("career_goals", {})

        # セクションを返す
        return self._build_analysis_section(
            "キャリア志向と動機",
            "内発的・外発的動機、キャリアの方向性、仕事を通じて実現したいことについての分析です。",
            career
        )

    def _build_values_section(self, analysis_result: Dict[str, Any]) -> str:
        """
        # 仕事観セクションを構築するプライベートメソッド
        # 仕事に対する価値観の詳細を表示する
        """
        # 価値観データを取得
        values = analysis_result.get("work_values", {})

        # セクションを返す
        return self._build_analysis_section(
            "仕事観・価値観",
            "仕事に求めることや大切にしている価値観、モチベーションの源泉についての分析です。",
            values
        )

    def _build_communication_section(self, analysis_result: Dict[str, Any]) -> str:
        """
        # コミュニケーションスタイルセクションを構築するプライベートメソッド
        # コミュニケーション傾向の詳細を表示する
        """
        # コミュニケーションデータを取得
        communication = analysis_result.get("communication_style", {})

        # セクションを返す
        return self._build_analysis_section(
            "コミュニケーションスタイル",
            "情報発信の傾向や対人関係の築き方、表現の特徴についての分析です。",
            communication
        )

    def _build_analysis_section(
        self,
        title: str,
        description: str,
        data: Dict[str, Any]
    ) -> str:
        """
        # 分析セクションの共通テンプレートを構築するプライベートメソッド
        # タイトル、説明、詳細、根拠を含むセクションを生成する
        """
        # 要約を取得
        summary = data.get("summary", "分析データなし")

        # 詳細を取得
        details = data.get("details", "")

        # 根拠を取得
        evidence = data.get("evidence", [])

        # 根拠セクションを構築
        evidence_section = ""
        # 根拠がある場合
        if evidence:
            # 根拠リストを構築
            evidence_items = "\n".join([f"- {e}" for e in evidence])
            # 根拠セクションを設定
            evidence_section = f"""

### 根拠となるデータ

{evidence_items}"""

        # セクションを構築して返す
        return f"""## {title}

> {description}

### 要約

**{summary}**

### 詳細分析

{details if details else "詳細な分析データがありません。"}{evidence_section}"""

    def _build_resume_section(self, collected_data: Dict[str, Any]) -> str:
        """
        履歴書セクションを構築するプライベートメソッド
        学歴、職歴、資格/免許を時系列で表示する
        """
        # 履歴情報を収集
        education_list = []
        work_history_list = []
        certifications_list = []

        # 各サービスからデータを抽出
        for service_name, service_data in collected_data.items():
            if not isinstance(service_data, dict) or not service_data.get("success", False):
                continue

            # Wantedlyからの抽出
            if service_name == "wantedly":
                # 学歴
                education = service_data.get("education", [])
                for edu in education:
                    education_list.append({
                        "period": f"{edu.get('start_year', '')}〜{edu.get('end_year', '')}",
                        "name": edu.get("school", ""),
                        "detail": edu.get("faculty", ""),
                        "source": "Wantedly"
                    })

                # 職歴
                experience = service_data.get("experience", [])
                for exp in experience:
                    period = f"{exp.get('start_date', '')}〜"
                    if exp.get("is_current"):
                        period += "現在"
                    else:
                        period += exp.get('end_date', '')
                    work_history_list.append({
                        "period": period,
                        "company": exp.get("company", ""),
                        "title": exp.get("title", ""),
                        "description": exp.get("description", ""),
                        "highlights": exp.get("highlights", []),
                        "source": "Wantedly"
                    })

                # 資格
                certs = service_data.get("certifications", [])
                for cert in certs:
                    if isinstance(cert, str):
                        certifications_list.append({"name": cert, "date": "", "source": "Wantedly"})
                    elif isinstance(cert, dict):
                        certifications_list.append({
                            "name": cert.get("name", ""),
                            "date": cert.get("date", ""),
                            "source": "Wantedly"
                        })

            # LinkedInからの抽出
            elif service_name == "linkedin":
                # 学歴
                education = service_data.get("education", [])
                for edu in education:
                    education_list.append({
                        "period": edu.get("years", ""),
                        "name": edu.get("school", ""),
                        "detail": f"{edu.get('degree', '')} {edu.get('field', '')}".strip(),
                        "source": "LinkedIn"
                    })

                # 職歴
                experience = service_data.get("experience", [])
                for exp in experience:
                    work_history_list.append({
                        "period": exp.get("duration", ""),
                        "company": exp.get("company", ""),
                        "title": exp.get("title", ""),
                        "description": exp.get("description", ""),
                        "highlights": [],
                        "source": "LinkedIn"
                    })

            # サンカクからの抽出
            elif service_name == "sankak":
                # プロジェクト参加履歴を職歴として追加
                projects = service_data.get("projects", [])
                for proj in projects:
                    period = f"{proj.get('start_date', '')}〜"
                    if proj.get("is_ongoing"):
                        period += "現在"
                    else:
                        period += proj.get('end_date', '')
                    work_history_list.append({
                        "period": period,
                        "company": proj.get("company", ""),
                        "title": f"{proj.get('role', '')} ({proj.get('project_type', '')})",
                        "description": proj.get("description", ""),
                        "highlights": proj.get("achievements", []),
                        "source": "サンカク"
                    })

            # ローカルファイルからの抽出（抽出テキストから解析は難しいため、ファイル名のみ表示）
            elif service_name == "localfiles":
                files = service_data.get("files", [])
                for f in files:
                    if f.get("success") and "履歴書" in f.get("file_name", ""):
                        # 履歴書ファイルがあることを記録
                        pass

        # Markdown構築
        parts = ["## 履歴書\n\n> 学歴・職歴・資格/免許を時系列で表示します。"]

        # 学歴セクション
        parts.append("\n### 学歴\n")
        if education_list:
            parts.append("| 期間 | 学校名 | 学部・学科等 | ソース |")
            parts.append("|:-----|:-------|:------------|:-------|")
            for edu in education_list:
                parts.append(f"| {edu['period']} | {edu['name']} | {edu['detail']} | {edu['source']} |")
        else:
            parts.append("学歴情報がありません。")

        # 職歴セクション
        parts.append("\n### 職歴\n")
        if work_history_list:
            parts.append("| 期間 | 会社名 | 役職・職種 | ソース |")
            parts.append("|:-----|:-------|:----------|:-------|")
            for work in work_history_list:
                parts.append(f"| {work['period']} | {work['company']} | {work['title']} | {work['source']} |")
        else:
            parts.append("職歴情報がありません。")

        # 資格・免許セクション
        parts.append("\n### 資格・免許\n")
        if certifications_list:
            parts.append("| 取得時期 | 資格・免許名 | ソース |")
            parts.append("|:---------|:------------|:-------|")
            for cert in certifications_list:
                parts.append(f"| {cert['date']} | {cert['name']} | {cert['source']} |")
        else:
            parts.append("資格・免許情報がありません。")

        return "\n".join(parts)

    def _build_achievements_section(self, collected_data: Dict[str, Any]) -> str:
        """
        実績セクションを構築するプライベートメソッド
        学歴・職歴単位に実績を表示する
        """
        # 実績情報を収集
        achievements_by_org = []

        # 各サービスからデータを抽出
        for service_name, service_data in collected_data.items():
            if not isinstance(service_data, dict) or not service_data.get("success", False):
                continue

            # Wantedlyからの抽出
            if service_name == "wantedly":
                # 職歴ごとの実績
                experience = service_data.get("experience", [])
                for exp in experience:
                    highlights = exp.get("highlights", [])
                    if highlights:
                        achievements_by_org.append({
                            "org_type": "職歴",
                            "org_name": exp.get("company", "不明"),
                            "title": exp.get("title", ""),
                            "achievements": highlights,
                            "source": "Wantedly"
                        })

                # 実績（achievements）
                achievements = service_data.get("achievements", [])
                if achievements:
                    for ach in achievements:
                        achievements_by_org.append({
                            "org_type": "その他実績",
                            "org_name": ach.get("category", "その他"),
                            "title": ach.get("title", ""),
                            "achievements": [ach.get("description", "")],
                            "source": "Wantedly"
                        })

            # サンカクからの抽出
            elif service_name == "sankak":
                projects = service_data.get("projects", [])
                for proj in projects:
                    achievements = proj.get("achievements", [])
                    if achievements:
                        achievements_by_org.append({
                            "org_type": proj.get("project_type", "プロジェクト"),
                            "org_name": proj.get("company", "不明"),
                            "title": proj.get("title", ""),
                            "achievements": achievements,
                            "source": "サンカク"
                        })

                # 活動実績
                activities = service_data.get("activities", [])
                for act in activities:
                    achievements_by_org.append({
                        "org_type": act.get("category", "活動"),
                        "org_name": "",
                        "title": act.get("title", ""),
                        "achievements": [act.get("description", "")],
                        "source": "サンカク"
                    })

            # GitHubからの抽出（スター数が多いリポジトリを実績として）
            elif service_name == "github":
                repos = service_data.get("repositories", [])
                starred_repos = [r for r in repos if r.get("stargazers_count", 0) >= 5]
                if starred_repos:
                    repo_achievements = []
                    for repo in starred_repos[:5]:
                        desc = repo.get("description", "") or "説明なし"
                        repo_achievements.append(
                            f"{repo.get('name', '')} - {desc} (★{repo.get('stargazers_count', 0)})"
                        )
                    if repo_achievements:
                        achievements_by_org.append({
                            "org_type": "OSS活動",
                            "org_name": "GitHub",
                            "title": "注目リポジトリ",
                            "achievements": repo_achievements,
                            "source": "GitHub"
                        })

            # Qiitaからの抽出（いいね数が多い記事を実績として）
            elif service_name == "qiita":
                articles = service_data.get("articles", [])
                popular_articles = [a for a in articles if a.get("likes_count", 0) >= 10]
                if popular_articles:
                    article_achievements = []
                    for article in popular_articles[:5]:
                        article_achievements.append(
                            f"{article.get('title', '')} (いいね: {article.get('likes_count', 0)})"
                        )
                    if article_achievements:
                        achievements_by_org.append({
                            "org_type": "技術発信",
                            "org_name": "Qiita",
                            "title": "人気記事",
                            "achievements": article_achievements,
                            "source": "Qiita"
                        })

        # Markdown構築
        parts = ["## 実績\n\n> 学歴・職歴単位での実績を表示します。"]

        if achievements_by_org:
            for ach_group in achievements_by_org:
                org_header = f"{ach_group['org_type']}"
                if ach_group['org_name']:
                    org_header += f" - {ach_group['org_name']}"
                if ach_group['title']:
                    org_header += f" ({ach_group['title']})"

                parts.append(f"\n### {org_header}\n")
                parts.append(f"*ソース: {ach_group['source']}*\n")

                for achievement in ach_group['achievements']:
                    if achievement:
                        parts.append(f"- {achievement}")
        else:
            parts.append("\n実績情報がありません。")

        return "\n".join(parts)

    def _build_skills_summary_section(self, collected_data: Dict[str, Any]) -> str:
        """
        スキルセクションを構築するプライベートメソッド
        プログラミング言語、ツール、クラウド、OS等を表示する
        """
        # スキル情報を収集
        programming_languages = set()
        frameworks_libraries = set()
        cloud_platforms = set()
        databases = set()
        tools = set()
        os_systems = set()
        other_skills = set()

        # スキルのカテゴリ分類用キーワード
        lang_keywords = ['python', 'javascript', 'typescript', 'java', 'c#', 'c++', 'c', 'ruby', 'go', 'rust', 'php', 'swift', 'kotlin', 'scala', 'perl', 'r', 'sql', 'html', 'css', 'shell', 'bash', 'powershell', 'vba', 'matlab', 'objective-c']
        framework_keywords = ['react', 'vue', 'angular', 'django', 'flask', 'rails', 'spring', 'node', 'express', 'next', 'nuxt', 'laravel', 'asp.net', '.net', 'jquery', 'bootstrap', 'tailwind', 'tensorflow', 'pytorch', 'keras', 'pandas', 'numpy', 'scikit']
        cloud_keywords = ['aws', 'azure', 'gcp', 'google cloud', 'heroku', 'vercel', 'netlify', 'cloudflare', 'firebase', 'lambda', 'ec2', 's3', 'ecs', 'eks', 'fargate']
        db_keywords = ['mysql', 'postgresql', 'mongodb', 'redis', 'oracle', 'sql server', 'sqlite', 'dynamodb', 'elasticsearch', 'cassandra', 'mariadb', 'firestore']
        tool_keywords = ['git', 'docker', 'kubernetes', 'jenkins', 'terraform', 'ansible', 'nginx', 'apache', 'vscode', 'vim', 'emacs', 'jira', 'confluence', 'slack', 'figma', 'photoshop', 'illustrator']
        os_keywords = ['linux', 'ubuntu', 'centos', 'debian', 'windows', 'macos', 'unix', 'rhel', 'amazon linux']

        def categorize_skill(skill_name: str):
            """スキル名をカテゴリ分類する"""
            skill_lower = skill_name.lower()

            for keyword in lang_keywords:
                if keyword in skill_lower:
                    programming_languages.add(skill_name)
                    return

            for keyword in framework_keywords:
                if keyword in skill_lower:
                    frameworks_libraries.add(skill_name)
                    return

            for keyword in cloud_keywords:
                if keyword in skill_lower:
                    cloud_platforms.add(skill_name)
                    return

            for keyword in db_keywords:
                if keyword in skill_lower:
                    databases.add(skill_name)
                    return

            for keyword in tool_keywords:
                if keyword in skill_lower:
                    tools.add(skill_name)
                    return

            for keyword in os_keywords:
                if keyword in skill_lower:
                    os_systems.add(skill_name)
                    return

            other_skills.add(skill_name)

        # 各サービスからスキルを抽出
        for service_name, service_data in collected_data.items():
            if not isinstance(service_data, dict) or not service_data.get("success", False):
                continue

            # GitHubからの言語抽出
            if service_name == "github":
                languages = service_data.get("languages", {})
                for lang in languages.keys():
                    programming_languages.add(lang)

                # リポジトリトピックスからも抽出
                repos = service_data.get("repositories", [])
                for repo in repos:
                    topics = repo.get("topics", [])
                    for topic in topics:
                        categorize_skill(topic)

            # Qiitaからのタグ抽出
            elif service_name == "qiita":
                tags = service_data.get("tags", {})
                for tag in tags.keys():
                    categorize_skill(tag)

            # Wantedly/LinkedIn/サンカクからのスキル抽出
            elif service_name in ["wantedly", "linkedin", "sankak"]:
                skills = service_data.get("skills", [])
                for skill in skills:
                    if isinstance(skill, str):
                        categorize_skill(skill)
                    elif isinstance(skill, dict):
                        skill_name = skill.get("name", "")
                        if skill_name:
                            categorize_skill(skill_name)

        # Markdown構築
        parts = ["## スキル\n\n> プログラミング言語、フレームワーク、ツール、クラウド、OS等を表示します。"]

        # プログラミング言語
        parts.append("\n### プログラミング言語\n")
        if programming_languages:
            parts.append(", ".join(sorted(programming_languages)))
        else:
            parts.append("情報がありません。")

        # フレームワーク・ライブラリ
        parts.append("\n### フレームワーク・ライブラリ\n")
        if frameworks_libraries:
            parts.append(", ".join(sorted(frameworks_libraries)))
        else:
            parts.append("情報がありません。")

        # クラウドプラットフォーム
        parts.append("\n### クラウドプラットフォーム\n")
        if cloud_platforms:
            parts.append(", ".join(sorted(cloud_platforms)))
        else:
            parts.append("情報がありません。")

        # データベース
        parts.append("\n### データベース\n")
        if databases:
            parts.append(", ".join(sorted(databases)))
        else:
            parts.append("情報がありません。")

        # 開発ツール
        parts.append("\n### 開発ツール\n")
        if tools:
            parts.append(", ".join(sorted(tools)))
        else:
            parts.append("情報がありません。")

        # OS
        parts.append("\n### OS\n")
        if os_systems:
            parts.append(", ".join(sorted(os_systems)))
        else:
            parts.append("情報がありません。")

        # その他スキル
        if other_skills:
            parts.append("\n### その他\n")
            parts.append(", ".join(sorted(other_skills)))

        return "\n".join(parts)

    def _build_data_sources_section(self, collected_data: Dict[str, Any]) -> str:
        """
        # データソースセクションを構築するプライベートメソッド
        # 分析に使用したデータソースの一覧を表示する
        """
        # ソースリストを初期化
        sources = []

        # 各サービスのデータを確認
        for service_name, service_data in collected_data.items():
            # サービスデータが辞書でない場合はスキップ
            if not isinstance(service_data, dict):
                # 次に進む
                continue

            # 収集に成功している場合
            if service_data.get("success", False):
                # ソースを追加
                sources.append(f"- **{service_name.upper()}**: データ収集成功")
            else:
                # 収集失敗を追加
                sources.append(f"- **{service_name.upper()}**: データ収集スキップまたは失敗")

        # データソースセクションを構築して返す
        return f"""## データソース

このレポートは以下のデータソースから収集した情報を基に作成されています。

{chr(10).join(sources) if sources else "データソースなし"}"""

    def _build_raw_data_section(self, collected_data: Dict[str, Any]) -> str:
        """
        # 生データセクションを構築するプライベートメソッド
        # 収集した生データをJSON形式で表示する
        """
        # JSONを文字列に変換
        import json
        raw_json = json.dumps(collected_data, ensure_ascii=False, indent=2)

        # 生データセクションを構築して返す
        return f"""## 収集データ（生データ）

<details>
<summary>クリックして展開</summary>

```json
{raw_json}
```

</details>"""

    def _build_footer_section(self) -> str:
        """
        # フッターセクションを構築するプライベートメソッド
        # レポートの末尾に免責事項などを表示する
        """
        # フッターセクションを返す
        return """---

## 注意事項

- このレポートはAI（OpenAI）による分析結果であり、100%正確であることを保証するものではありません。
- 分析結果は参考情報としてご活用ください。
- 自己分析や就職活動の際のインプット情報としてお役立てください。

---

*Generated by CreateProfile*"""
