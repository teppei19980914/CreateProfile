# -*- coding: utf-8 -*-
"""
# コレクターモジュールの初期化ファイル
# このファイルはcollectorsディレクトリをPythonパッケージとして認識させる
"""

# ベースコレクタークラスをインポート
from .base import BaseCollector

# GitHubコレクタークラスをインポート
from .github_collector import GitHubCollector

# Qiitaコレクタークラスをインポート
from .qiita_collector import QiitaCollector

# Twitter/Xコレクタークラスをインポート
from .twitter_collector import TwitterCollector

# LinkedInコレクタークラスをインポート
from .linkedin_collector import LinkedInCollector

# Wantedlyコレクタークラスをインポート
from .wantedly_collector import WantedlyCollector

# サンカクコレクタークラスをインポート
from .sankak_collector import SankakCollector

# ローカルファイルコレクタークラスをインポート
from .localfile_collector import LocalFileCollector
