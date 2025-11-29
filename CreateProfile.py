# -*- coding: utf-8 -*-
"""
CreateProfile - AI駆動プロフィール分析システム メインスクリプト

【機能要件】
- FR-010: コマンドライン操作 - CLIから各機能を操作
- FR-001〜FR-004: データ収集機能の統合制御
- FR-005: AI性格分析の実行制御
- FR-006: レポート生成の実行制御

【仕様】
- 各種ソーシャルメディア（GitHub、Qiita、Wantedly、サンカク）から情報を収集
- OpenAI APIを使用して13カテゴリの性格分析を実行
- Markdown形式でプロフィール分析レポートを生成

【設計】
- Presentation Layer（プレゼンテーション層）に位置
- コマンドライン引数の解析とアプリケーション全体の制御を担当
- 各Collectorとの連携によりデータ収集を実行

【入出力】
- 入力: コマンドライン引数（-s, --skip-analysis, --debug, --include-raw-data）
- 出力: OUTPUT/collected_data_*.json, OUTPUT/profile_analysis_*.md
"""

# システム関連のモジュールをインポート
import sys

# ファイルパス操作のための標準ライブラリをインポート
import os

# 引数パーサーをインポート
import argparse

# 型ヒントのためのTypingモジュールをインポート
from typing import Dict, Any, List

# プロジェクトルートをPythonパスに追加（モジュールインポート用）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 設定読み込み用のConfigLoaderをインポート
from utils.config import ConfigLoader

# ロガーセットアップ用の関数をインポート
from utils.logger import setup_logger

# ヘルパー関数をインポート
from utils.helpers import (
    get_output_dir,
    ensure_directory_exists,
    save_json_file,
    get_timestamp
)

# 各種コレクターをインポート
from collectors.github_collector import GitHubCollector
from collectors.qiita_collector import QiitaCollector
from collectors.twitter_collector import TwitterCollector
from collectors.linkedin_collector import LinkedInCollector
from collectors.wantedly_collector import WantedlyCollector
from collectors.sankak_collector import SankakCollector
from collectors.localfile_collector import LocalFileCollector

# 分析モジュールをインポート
from analyzers.openai_analyzer import OpenAIAnalyzer
from analyzers.markdown_output import MarkdownOutput


def parse_arguments() -> argparse.Namespace:
    """
    コマンドライン引数を解析する関数

    【機能要件】FR-010: コマンドライン操作
    【仕様】
    - -s, --services: 収集対象サービス指定（カンマ区切り）
    - --skip-analysis: AI分析をスキップしてデータ収集のみ実行
    - --include-raw-data: レポートに生データを含める
    - --debug: デバッグモードで実行（詳細ログ出力）

    Returns:
        argparse.Namespace: パースされた引数オブジェクト
    """
    # 引数パーサーを作成
    parser = argparse.ArgumentParser(
        description="各種サービスからプロフィール情報を収集し、AI分析を行うツール"
    )
    # サービス選択オプションを追加
    parser.add_argument(
        "-s", "--services", nargs="+",
        choices=["github", "qiita", "twitter", "linkedin", "wantedly", "sankak", "localfiles", "all"],
        default=["all"],
        help="データを収集するサービスを指定（デフォルト: all）"
    )
    # 分析スキップオプションを追加
    parser.add_argument(
        "--skip-analysis", action="store_true",
        help="AI分析をスキップしてデータ収集のみ行う"
    )
    # 生データ出力オプションを追加
    parser.add_argument(
        "--include-raw-data", action="store_true",
        help="レポートに生データを含める"
    )
    # デバッグモードオプションを追加
    parser.add_argument(
        "--debug", action="store_true",
        help="デバッグモードで実行（詳細なログを出力）"
    )
    # 引数をパースして返す
    return parser.parse_args()


def initialize_logger(debug: bool = False, timestamp: str = None) -> None:
    """
    ロガーを初期化する関数

    【機能要件】FR-009: ログ出力
    【仕様】
    - ログをファイルとコンソールに出力
    - タイムスタンプ付きログファイル名（create_profile_YYYYMMDD_HHMMSS.log）
    - デバッグモード時はDEBUGレベル、通常時はINFOレベル

    Args:
        debug: デバッグモードの有効/無効
        timestamp: ログファイル名に使用するタイムスタンプ
    """
    # 設定ローダーを取得
    config_loader = ConfigLoader()
    # ロギング設定を取得
    logging_config = config_loader.get_logging_config()
    # ログレベルを決定
    log_level = "DEBUG" if debug else logging_config.get("level", "INFO")
    # ログファイル名を取得（タイムスタンプ付き）
    log_file_prefix = logging_config.get("filename_prefix", "create_profile")
    if timestamp:
        log_file = f"{log_file_prefix}_{timestamp}.log"
    else:
        log_file = f"{log_file_prefix}.log"
    # ロガーをセットアップ
    setup_logger(name="CreateProfile", log_level=log_level, log_file=log_file)


def get_enabled_collectors(services: List[str]) -> List:
    """
    有効なコレクターのリストを取得する関数

    【機能要件】FR-001〜FR-004: データ収集機能
    【仕様】
    - config.jsonのservices設定に基づいて有効なCollectorをインスタンス化
    - コマンドライン引数で指定されたサービスのみを対象とする
    - "all"指定時は全サービスを対象とする

    【設計】
    - Collection Layer（収集層）のCollectorを動的に生成
    - 各Collectorは共通インターフェース（BaseCollector）を実装

    Args:
        services: 収集対象サービス名のリスト

    Returns:
        List: 有効なCollectorインスタンスのリスト
    """
    # 設定ローダーを取得
    config_loader = ConfigLoader()
    # コレクターリストを初期化
    collectors = []
    # 全サービスが指定された場合
    if "all" in services:
        services = ["github", "qiita", "twitter", "linkedin", "wantedly", "sankak", "localfiles"]
    # 各サービスのコレクターを追加
    if "github" in services and config_loader.is_service_enabled("github"):
        collectors.append(GitHubCollector())
    if "qiita" in services and config_loader.is_service_enabled("qiita"):
        collectors.append(QiitaCollector())
    if "twitter" in services and config_loader.is_service_enabled("twitter"):
        collectors.append(TwitterCollector())
    if "linkedin" in services and config_loader.is_service_enabled("linkedin"):
        collectors.append(LinkedInCollector())
    if "wantedly" in services and config_loader.is_service_enabled("wantedly"):
        collectors.append(WantedlyCollector())
    if "sankak" in services and config_loader.is_service_enabled("sankak"):
        collectors.append(SankakCollector())
    if "localfiles" in services and config_loader.is_service_enabled("localfiles"):
        collectors.append(LocalFileCollector())
    # コレクターリストを返す
    return collectors


def collect_data(collectors: List) -> Dict[str, Any]:
    """
    各コレクターからデータを収集する関数

    【機能要件】FR-001〜FR-004: データ収集機能
    【仕様】
    - 各Collectorのcollect()メソッドを順次実行
    - エラー発生時は該当サービスをスキップして継続（NFR-005）
    - 収集結果をサービス名をキーとした辞書に格納

    【非機能要件】
    - NFR-005: 個別サービスのエラーが他サービスに影響しない
    - NFR-001: 全サービスのデータ収集時間は5分以内

    Args:
        collectors: Collectorインスタンスのリスト

    Returns:
        Dict[str, Any]: サービス名をキーとした収集データ辞書
    """
    from utils.logger import get_logger
    logger = get_logger()
    # 収集データを初期化
    collected_data = {}
    # コレクターがない場合
    if not collectors:
        logger.warning("# 有効なコレクターがありません。設定を確認してください。")
        return collected_data
    # データ収集開始
    logger.info(f"# {len(collectors)}個のサービスからデータを収集します")
    # 各コレクターを実行
    for collector in collectors:
        service_name = collector.service_name
        logger.info(f"# [{service_name}] データ収集を開始...")
        try:
            data = collector.collect()
            collected_data[service_name] = data
            logger.info(f"# [{service_name}] データ収集が完了しました")
        except Exception as e:
            logger.error(f"# [{service_name}] データ収集エラー: {str(e)}")
            collected_data[service_name] = {"success": False, "error": str(e)}
    return collected_data


def save_collected_data(collected_data: Dict[str, Any], timestamp: str) -> str:
    """
    収集したデータをJSONファイルとして保存する関数

    【機能要件】FR-001〜FR-004: データ収集機能（データ保存）
    【仕様】
    - 出力ファイル: OUTPUT/collected_data_YYYYMMDD_HHMMSS.json
    - エンコーディング: UTF-8
    - フォーマット: インデント付きJSON

    【非機能要件】
    - NFR-006: 収集データは必ずJSONファイルとして保存

    Args:
        collected_data: 収集されたデータの辞書
        timestamp: ファイル名に使用するタイムスタンプ

    Returns:
        str: 保存されたファイルのパス
    """
    output_dir = get_output_dir()
    ensure_directory_exists(output_dir)
    filename = f"collected_data_{timestamp}.json"
    file_path = os.path.join(output_dir, filename)
    save_json_file(collected_data, file_path)
    return file_path


def analyze_data(collected_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    収集したデータをOpenAI APIで分析する関数

    【機能要件】FR-005: AI性格分析
    【仕様】
    - OpenAI API (gpt-4o-mini) を使用して性格分析を実行
    - 13カテゴリの分析（ビッグファイブ、思考スタイル、EQ、コミュニケーション等）
    - 各カテゴリでsummary, details, evidence, scoresを出力

    【非機能要件】
    - NFR-002: AI分析処理時間は3分以内

    Args:
        collected_data: 収集されたデータの辞書

    Returns:
        Dict[str, Any]: 13カテゴリの分析結果
    """
    from utils.logger import get_logger
    logger = get_logger()
    logger.info("# AI分析を開始します...")
    analyzer = OpenAIAnalyzer()
    analysis_result = analyzer.analyze(collected_data)
    logger.info("# AI分析が完了しました")
    return analysis_result


def generate_report(
    analysis_result: Dict[str, Any],
    collected_data: Dict[str, Any],
    timestamp: str,
    include_raw_data: bool = False
) -> str:
    """
    分析結果からMarkdownレポートを生成する関数

    【機能要件】FR-006: レポート生成
    【仕様】
    - 出力ファイル: OUTPUT/profile_analysis_YYYYMMDD_HHMMSS.md
    - 13カテゴリの分析結果をセクション形式で表示
    - ビッグファイブのスコアを表形式で可視化
    - オプションで生データを付録として追加

    Args:
        analysis_result: AI分析結果の辞書
        collected_data: 収集データの辞書（生データ表示用）
        timestamp: ファイル名に使用するタイムスタンプ
        include_raw_data: 生データを含めるかどうか

    Returns:
        str: 生成されたレポートファイルのパス
    """
    from utils.logger import get_logger
    logger = get_logger()
    logger.info("# レポートを生成します...")
    config_loader = ConfigLoader()
    output_config = config_loader.get_output_config()
    if include_raw_data:
        output_config["include_raw_data"] = True
    markdown_output = MarkdownOutput()
    report_path = markdown_output.generate(analysis_result, collected_data, timestamp)
    logger.info(f"# レポートを保存しました: {report_path}")
    return report_path


def main() -> int:
    """
    アプリケーションのエントリーポイント（メイン関数）

    【処理フロー】（設計書 6.1 メイン処理フロー参照）
    1. コマンドライン引数解析
    2. ロガー初期化
    3. 有効なCollector取得
    4. データ収集実行
    5. 収集データJSON保存
    6. AI分析実行（--skip-analysisでスキップ可能）
    7. Markdownレポート生成
    8. 完了ログ出力

    【ユースケース】
    - UC-001: 基本的なプロフィール分析
    - UC-002: 特定サービスのみ収集
    - UC-003: データ収集のみ実行

    Returns:
        int: 終了コード（0: 成功, 1: エラー）
    """
    args = parse_arguments()
    # セッション共通のタイムスタンプを生成（全出力ファイルで統一）
    session_timestamp = get_timestamp()
    initialize_logger(debug=args.debug, timestamp=session_timestamp)
    from utils.logger import get_logger
    logger = get_logger()
    
    logger.info("=" * 60)
    logger.info("# CreateProfile - プロフィール分析ツール")
    logger.info("=" * 60)
    
    collectors = get_enabled_collectors(args.services)
    if not collectors:
        logger.error("# 有効なサービスがありません。")
        logger.error("# INPUT/config.jsonでサービスを有効にしてください。")
        logger.error("# INPUT/credentials.jsonに認証情報を設定してください。")
        return 1
    
    enabled_services = [c.service_name for c in collectors]
    logger.info(f"# 有効なサービス: {", ".join(enabled_services)}")

    collected_data = collect_data(collectors)
    data_file_path = save_collected_data(collected_data, session_timestamp)
    logger.info(f"# 収集データを保存しました: {data_file_path}")
    
    if args.skip_analysis:
        logger.info("# AI分析をスキップしました")
        logger.info("# 収集したデータはOUTPUTディレクトリに保存されています")
        return 0
    
    has_data = any(
        isinstance(data, dict) and data.get("success", False)
        for data in collected_data.values()
    )
    if not has_data:
        logger.warning("# 分析に使用できるデータがありません")
        logger.warning("# 各サービスの認証情報を確認してください")
        return 1
    
    analysis_result = analyze_data(collected_data)
    report_path = generate_report(
        analysis_result,
        collected_data,
        session_timestamp,
        include_raw_data=args.include_raw_data
    )
    
    logger.info("=" * 60)
    logger.info("# プロフィール分析が完了しました！")
    logger.info(f"# レポート: {report_path}")
    logger.info("=" * 60)
    
    return 0


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
