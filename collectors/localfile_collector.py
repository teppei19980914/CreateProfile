# -*- coding: utf-8 -*-
"""
ローカルファイルコレクターモジュール - Excel/Word/PDF/テキストファイル読み込み

【機能要件】FR-011: ローカルファイル情報収集
【仕様】
- FR-011-01: Excelファイル(.xlsx, .xls)のテキスト抽出
- FR-011-02: Wordファイル(.docx, .doc)のテキスト抽出
- FR-011-03: PDFファイル(.pdf)のテキスト抽出
- FR-011-04: テキストファイル(.txt, .md, .csv)の読み込み

【外部連携】（設計書 7.2 参照）
- データソース: INPUT/LOCAL/ ディレクトリ配下のファイル
- 対応形式: Excel, Word, PDF, テキスト, CSV, Markdown

【出力データ構造】（仕様書 1.2.5 参照）
{
    "service": "localfiles",
    "success": true,
    "files": [...],
    "extracted_text": {...},
    "statistics": {...}
}
"""

# ファイルパス操作のための標準ライブラリをインポート
import os

# globパターンマッチングのための標準ライブラリをインポート
import glob

# 型ヒントのためのTypingモジュールをインポート
from typing import Dict, Any, List, Optional

# ベースコレクタークラスをインポート
from .base import BaseCollector

# ヘルパー関数をインポート
from utils.helpers import get_input_dir


class LocalFileCollector(BaseCollector):
    """
    ローカルファイルからデータを収集するコレクタークラス

    【機能要件】FR-011: ローカルファイル情報収集
    【設計】（設計書 4.2 参照）
    - 継承: BaseCollector
    - データソース: INPUT/LOCAL/ ディレクトリ配下のファイル
    - 特徴: 複数形式のファイルからテキストを抽出

    【設定項目】（config.json services.localfiles）
    - enabled: サービス有効/無効
    - collect_excel: Excelファイル収集の有効/無効
    - collect_word: Wordファイル収集の有効/無効
    - collect_pdf: PDFファイル収集の有効/無効
    - collect_text: テキストファイル収集の有効/無効
    - max_file_size_mb: 読み込み可能な最大ファイルサイズ（MB）
    """

    # 対応するファイル拡張子を定義
    EXCEL_EXTENSIONS = ['.xlsx', '.xls']
    WORD_EXTENSIONS = ['.docx', '.doc']
    PDF_EXTENSIONS = ['.pdf']
    TEXT_EXTENSIONS = ['.txt', '.md', '.csv', '.json']

    def __init__(self) -> None:
        """
        LocalFileCollectorの初期化

        【処理】
        - 親クラス(BaseCollector)の初期化
        - ローカルファイルディレクトリのパス設定
        - 収集オプションの設定
        """
        # 親クラスの初期化を呼び出す（サービス名として"localfiles"を指定）
        super().__init__("localfiles")

        # ローカルファイルディレクトリのパスを設定
        self._local_dir = os.path.join(get_input_dir(), "LOCAL")

        # Excelファイルを収集するかどうかの設定を取得
        self._collect_excel = self._config.get("collect_excel", True)

        # Wordファイルを収集するかどうかの設定を取得
        self._collect_word = self._config.get("collect_word", True)

        # PDFファイルを収集するかどうかの設定を取得
        self._collect_pdf = self._config.get("collect_pdf", True)

        # テキストファイルを収集するかどうかの設定を取得
        self._collect_text = self._config.get("collect_text", True)

        # 最大ファイルサイズ（MB）の設定を取得
        self._max_file_size_mb = self._config.get("max_file_size_mb", 10)

        # ライブラリのインポート状態を追跡
        self._openpyxl_available = False
        self._docx_available = False
        self._pypdf2_available = False

        # ライブラリの可用性をチェック
        self._check_library_availability()

    def _check_library_availability(self) -> None:
        """
        必要なライブラリの可用性をチェックするプライベートメソッド
        """
        # openpyxlの可用性をチェック
        try:
            import openpyxl
            self._openpyxl_available = True
        except ImportError:
            self._openpyxl_available = False
            self.log_warning("openpyxlがインストールされていません。Excelファイルの読み込みは制限されます。")

        # python-docxの可用性をチェック
        try:
            import docx
            self._docx_available = True
        except ImportError:
            self._docx_available = False
            self.log_warning("python-docxがインストールされていません。Wordファイルの読み込みは制限されます。")

        # PyPDF2の可用性をチェック
        try:
            import PyPDF2
            self._pypdf2_available = True
        except ImportError:
            self._pypdf2_available = False
            self.log_warning("PyPDF2がインストールされていません。PDFファイルの読み込みは制限されます。")

    def validate_credentials(self) -> bool:
        """
        認証情報が有効かどうかを検証するメソッド
        ローカルファイルディレクトリが存在するかを確認する
        """
        # ディレクトリが存在するかチェック
        if not os.path.exists(self._local_dir):
            # ディレクトリが存在しない場合は作成を試みる
            try:
                os.makedirs(self._local_dir)
                self.log_info(f"ローカルファイルディレクトリを作成しました: {self._local_dir}")
            except OSError as e:
                self.log_error(f"ローカルファイルディレクトリの作成に失敗しました: {str(e)}")
                return False

        # ディレクトリ内にファイルがあるかチェック
        files = self._get_all_files()
        if not files:
            self.log_warning(f"ローカルファイルディレクトリにファイルがありません: {self._local_dir}")
            self.log_warning("INPUT/LOCAL/ディレクトリにプロフィール関連のファイルを配置してください")
            return False

        return True

    def _get_all_files(self) -> List[str]:
        """
        対応するすべてのファイルを取得するプライベートメソッド
        """
        # すべてのファイルパスを格納するリスト
        all_files = []

        # 対応する拡張子をすべて収集
        extensions = []
        if self._collect_excel:
            extensions.extend(self.EXCEL_EXTENSIONS)
        if self._collect_word:
            extensions.extend(self.WORD_EXTENSIONS)
        if self._collect_pdf:
            extensions.extend(self.PDF_EXTENSIONS)
        if self._collect_text:
            extensions.extend(self.TEXT_EXTENSIONS)

        # 各拡張子に対してファイルを検索
        for ext in extensions:
            # ディレクトリ配下のファイルを再帰的に検索
            pattern = os.path.join(self._local_dir, "**", f"*{ext}")
            files = glob.glob(pattern, recursive=True)
            all_files.extend(files)

        return all_files

    def collect(self) -> Dict[str, Any]:
        """
        ローカルファイルからデータを収集するメインメソッド
        """
        # 収集開始のログを出力
        self.log_info("データ収集を開始します")

        # 収集データを初期化
        self._collected_data = {
            "service": "localfiles",
            "local_dir": self._local_dir,
            "files": [],
            "extracted_text": {},
            "statistics": {
                "total_files": 0,
                "excel_files": 0,
                "word_files": 0,
                "pdf_files": 0,
                "text_files": 0,
                "success_count": 0,
                "error_count": 0,
                "total_characters": 0
            },
            "success": False
        }

        # 認証情報を検証（ディレクトリ存在チェック）
        if not self.validate_credentials():
            # ファイルがない場合はサンプルファイル作成の案内
            self._create_sample_readme()
            return self._collected_data

        # すべてのファイルを取得
        all_files = self._get_all_files()
        self._collected_data["statistics"]["total_files"] = len(all_files)

        # 各ファイルを処理
        for file_path in all_files:
            # ファイルサイズをチェック
            file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
            if file_size_mb > self._max_file_size_mb:
                self.log_warning(f"ファイルサイズが制限を超えています（{file_size_mb:.2f}MB）: {file_path}")
                continue

            # ファイル情報を取得
            file_info = self._process_file(file_path)
            if file_info:
                self._collected_data["files"].append(file_info)

        # 収集成功フラグを更新
        if self._collected_data["statistics"]["success_count"] > 0:
            self._collected_data["success"] = True

        # 収集完了のログを出力
        self.log_info(f"データ収集が完了しました: {self._collected_data['statistics']['success_count']}ファイル成功")

        return self._collected_data

    def _process_file(self, file_path: str) -> Optional[Dict[str, Any]]:
        """
        個別のファイルを処理するプライベートメソッド
        """
        # ファイル名と拡張子を取得
        file_name = os.path.basename(file_path)
        _, ext = os.path.splitext(file_path)
        ext = ext.lower()

        # ファイル情報を初期化
        file_info = {
            "file_name": file_name,
            "file_path": file_path,
            "file_type": self._get_file_type(ext),
            "file_size_bytes": os.path.getsize(file_path),
            "extracted_text": "",
            "success": False,
            "error": None
        }

        try:
            # ファイル種別に応じてテキストを抽出
            if ext in self.EXCEL_EXTENSIONS:
                file_info["extracted_text"] = self._extract_excel_text(file_path)
                self._collected_data["statistics"]["excel_files"] += 1

            elif ext in self.WORD_EXTENSIONS:
                file_info["extracted_text"] = self._extract_word_text(file_path)
                self._collected_data["statistics"]["word_files"] += 1

            elif ext in self.PDF_EXTENSIONS:
                file_info["extracted_text"] = self._extract_pdf_text(file_path)
                self._collected_data["statistics"]["pdf_files"] += 1

            elif ext in self.TEXT_EXTENSIONS:
                file_info["extracted_text"] = self._extract_text_file(file_path)
                self._collected_data["statistics"]["text_files"] += 1

            # 成功フラグを更新
            file_info["success"] = True
            self._collected_data["statistics"]["success_count"] += 1
            self._collected_data["statistics"]["total_characters"] += len(file_info["extracted_text"])

            # 抽出テキストを保存
            self._collected_data["extracted_text"][file_name] = file_info["extracted_text"]

            self.log_info(f"ファイル処理成功: {file_name}")

        except Exception as e:
            # エラーハンドリング
            file_info["error"] = str(e)
            self._collected_data["statistics"]["error_count"] += 1
            self.log_error(f"ファイル処理エラー: {file_name} - {str(e)}")

        return file_info

    def _get_file_type(self, ext: str) -> str:
        """
        拡張子からファイルタイプを取得するプライベートメソッド
        """
        if ext in self.EXCEL_EXTENSIONS:
            return "excel"
        elif ext in self.WORD_EXTENSIONS:
            return "word"
        elif ext in self.PDF_EXTENSIONS:
            return "pdf"
        elif ext in self.TEXT_EXTENSIONS:
            return "text"
        else:
            return "unknown"

    def _extract_excel_text(self, file_path: str) -> str:
        """
        Excelファイルからテキストを抽出するプライベートメソッド
        """
        if not self._openpyxl_available:
            raise ImportError("openpyxlがインストールされていません")

        import openpyxl

        self.log_info(f"Excelファイルを読み込み中: {os.path.basename(file_path)}")

        # Excelファイルを開く
        workbook = openpyxl.load_workbook(file_path, data_only=True)

        # すべてのシートからテキストを抽出
        extracted_texts = []

        for sheet_name in workbook.sheetnames:
            sheet = workbook[sheet_name]
            sheet_text = [f"【シート: {sheet_name}】"]

            for row in sheet.iter_rows():
                row_values = []
                for cell in row:
                    if cell.value is not None:
                        row_values.append(str(cell.value))
                if row_values:
                    sheet_text.append(" | ".join(row_values))

            if len(sheet_text) > 1:  # ヘッダー以外のデータがある場合
                extracted_texts.append("\n".join(sheet_text))

        workbook.close()

        return "\n\n".join(extracted_texts)

    def _extract_word_text(self, file_path: str) -> str:
        """
        Wordファイルからテキストを抽出するプライベートメソッド
        """
        _, ext = os.path.splitext(file_path)

        # .docxファイルの場合
        if ext.lower() == '.docx':
            if not self._docx_available:
                raise ImportError("python-docxがインストールされていません")

            import docx

            self.log_info(f"Wordファイルを読み込み中: {os.path.basename(file_path)}")

            # Wordファイルを開く
            document = docx.Document(file_path)

            # すべての段落からテキストを抽出
            paragraphs = []
            for paragraph in document.paragraphs:
                if paragraph.text.strip():
                    paragraphs.append(paragraph.text)

            # テーブルからもテキストを抽出
            for table in document.tables:
                table_text = []
                for row in table.rows:
                    row_values = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_values.append(cell.text.strip())
                    if row_values:
                        table_text.append(" | ".join(row_values))
                if table_text:
                    paragraphs.append("\n".join(table_text))

            return "\n\n".join(paragraphs)

        # .docファイルの場合（サポート外）
        else:
            raise ValueError(".doc形式はサポートされていません。.docx形式に変換してください。")

    def _extract_pdf_text(self, file_path: str) -> str:
        """
        PDFファイルからテキストを抽出するプライベートメソッド
        """
        if not self._pypdf2_available:
            raise ImportError("PyPDF2がインストールされていません")

        import PyPDF2

        self.log_info(f"PDFファイルを読み込み中: {os.path.basename(file_path)}")

        # PDFファイルを開く
        with open(file_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)

            # すべてのページからテキストを抽出
            extracted_texts = []
            for page_num, page in enumerate(reader.pages, 1):
                text = page.extract_text()
                if text and text.strip():
                    extracted_texts.append(f"【ページ {page_num}】\n{text}")

        return "\n\n".join(extracted_texts)

    def _extract_text_file(self, file_path: str) -> str:
        """
        テキストファイルからテキストを抽出するプライベートメソッド
        """
        self.log_info(f"テキストファイルを読み込み中: {os.path.basename(file_path)}")

        # エンコーディングを試行
        encodings = ['utf-8', 'utf-8-sig', 'shift_jis', 'cp932', 'euc-jp']

        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as file:
                    return file.read()
            except UnicodeDecodeError:
                continue

        # すべてのエンコーディングで失敗した場合
        raise ValueError("ファイルのエンコーディングを特定できませんでした")

    def _create_sample_readme(self) -> None:
        """
        サンプルのREADMEファイルを作成するプライベートメソッド
        """
        # ディレクトリがなければ作成
        if not os.path.exists(self._local_dir):
            try:
                os.makedirs(self._local_dir)
            except OSError:
                return

        readme_path = os.path.join(self._local_dir, "README.txt")

        # READMEが既に存在する場合はスキップ
        if os.path.exists(readme_path):
            return

        readme_content = """=== ローカルファイル収集機能について ===

このディレクトリにプロフィール関連のファイルを配置してください。
配置されたファイルからテキストを抽出し、プロフィール分析のインプットとして使用します。

【対応ファイル形式】
- Excel: .xlsx, .xls
- Word: .docx (.docは非対応)
- PDF: .pdf
- テキスト: .txt, .md, .csv, .json

【配置例】
INPUT/LOCAL/
├── 職務経歴書.docx
├── スキルシート.xlsx
├── 自己PR.pdf
├── 資格一覧.txt
└── プロジェクト履歴/
    ├── プロジェクトA.docx
    └── プロジェクトB.xlsx

【注意事項】
- ファイルサイズは10MB以下を推奨します
- サブディレクトリ内のファイルも自動的に読み込まれます
- 個人情報を含むファイルの取り扱いにはご注意ください

【必要なライブラリ】
Excelファイルを読み込むには: pip install openpyxl
Wordファイルを読み込むには: pip install python-docx
PDFファイルを読み込むには: pip install PyPDF2
"""

        try:
            with open(readme_path, 'w', encoding='utf-8') as file:
                file.write(readme_content)
            self.log_info(f"READMEファイルを作成しました: {readme_path}")
        except IOError as e:
            self.log_error(f"READMEファイル作成エラー: {str(e)}")
